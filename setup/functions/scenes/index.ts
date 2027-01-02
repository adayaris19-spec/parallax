// PARALLAX scenes — Supabase Edge Function named `scenes`. Per-goal update stories (the circles at the
// top of the feed), made only when something story-worthy happened on that goal.
//
// For each goal, on its own timeline:
//   1. Trigger (code, no AI): in its last 14 days of posts, a promise post, 3+ setbacks or advances on
//      different problems, a "first"/record/milestone, a big counted number, or two rivals.
//   2. Judge (one short call): story-worthy or not, which trigger, which posts, which scene.
//   3. Writer (one call, fixed shape): the story as data, every beat tied to a post: a quick hit
//      (2-3 beats, one striking event) or a full story (3-4 beats), as the judge chose.
//   4. Checks (code): every number appears in a chosen post or a cited abstract; dates match posts;
//      places come from the coordinate table; photos are the posts' own checked photos; lengths fit.
//      No lab terms in headlines or labels; every beat changes the scene. Any failure: status
//      'failed', kept with the reasons, never shown.
//   5. Render gate (with RENDER_TOKEN set): a passing story waits as 'checking' until the GitHub job
//      tools/story-gate has played it on phone and iPad; only then does it become 'pending'.
// Review mode (default): a story waits as 'pending' and the owner gets an email with a review link
// (#/review-story/<id>/<sig>), where the page, not the link, approves. SCENES_AUTO=1 publishes after
// the checks instead. A story lives 7 days; a goal gets at most one story a week.
//
//   POST {}                                  admin header: hourly run, up to 4 goals with new posts
//   POST {"slug":"x","force":true}           admin header: try one goal now ("notify":false: no email;
//                                            "hold":true: save as 'draft', no gate, no email;
//                                            "dry":true: save nothing, return the story it would save)
//   POST {"archive":true}                    admin header: one archive story now (a past promise, where it
//                                            stands; "slug", "dry", "hold" as above). The hourly run adds one
//                                            itself when fewer than 4 stories are live (at most 2 a day).
//   POST {"refresh":id}                      admin header: a new version of story id from the same posts
//                                            and facts, under today's rules ("dry"/"hold" to look first)
//   POST {"action":"save_edit","refresh":id|"slug":goal,"spec"}  admin: a reviewer's edited story, all hard checks, no AI
//   POST {"action":"notify","id"}            admin header: (re)send the review email, fresh link (returned)
//   POST {"action":"gate_list"|"gate_result"} render header: the render gate
//   POST {"action":"get","id","sig"}         a story, for the review page
//   POST {"action":"approve"|"reject","id","sig"}
//
// Secrets: ANTHROPIC_API_KEY, ADMIN_TOKEN, RESEND_API_KEY; REVIEW_EMAIL (else CONTACT_EMAIL); DIGEST_FROM.
// Optional: SCENES_MODEL (default Sonnet), SCENES_AUTO, RENDER_TOKEN (the render gate; shared with reels). Deploy with verify_jwt false (the review page
// calls it without a login; the admin header or a signed id guards every action).

import Anthropic from "npm:@anthropic-ai/sdk@1.3.0";
import { betaZodOutputFormat } from "npm:@anthropic-ai/sdk@1.3.0/helpers/beta/zod";
import { z } from "npm:zod@4.6.7";

const SB = Deno.env.get("SUPABASE_URL")!;
const SRK = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const ADMIN = Deno.env.get("ADMIN_TOKEN") ?? "";
const RESEND = Deno.env.get("RESEND_API_KEY") ?? "";
const TO = Deno.env.get("REVIEW_EMAIL") ?? Deno.env.get("CONTACT_EMAIL") ?? "";
const FROM = Deno.env.get("DIGEST_FROM") ?? "Parallax <onboarding@resend.dev>";
const SITE = (Deno.env.get("SITE_URL") ?? "https://adayaris19-spec.github.io/parallax/").replace(/\/?$/, "/");
const MODEL = Deno.env.get("SCENES_MODEL") ?? "claude-sonnet-5-5";
const AUTO = Deno.env.get("SCENES_AUTO") === "1";
// The render gate (tools/story-gate, a GitHub Actions job) signs in with RENDER_TOKEN. With it set, a story
// that passes the checks waits as 'checking' until the gate has played it; without it, the gate is skipped.
const RENDER = Deno.env.get("RENDER_TOKEN") ?? "";
// Dec 31: GitHub runs story-gate.yml's hourly schedule only about every 8 hours, so with SCENES_AUTO=1 a passing
// story waited for the 50-minute fallback (pending, with the email). Saving a story as "checking" now starts the
// gate at once through workflow_dispatch. GH_DISPATCH_TOKEN is a fine-grained token with Actions write on this
// repository only, set by the owner; without it nothing is sent and the schedule and fallback work as before.
const GH_DISPATCH = (Deno.env.get("GH_DISPATCH_TOKEN") ?? "").trim(), GH_REPO = Deno.env.get("GH_REPO") || "adayaris19-spec/parallax";
let gateStarted = 0; // at most one dispatch a minute per worker; the workflow's concurrency group queues the rest
// Returns what happened, so the story's checks can say it (Dec 31: the first dispatch failed with no visible reason)
export async function startGate(): Promise<string> {
  if (!GH_DISPATCH) return "";
  if (Date.now() - gateStarted < 60e3) return "already started this minute";
  gateStarted = Date.now();
  try {
    const r = await fetch(`https://api.github.com/repos/${GH_REPO}/actions/workflows/story-gate.yml/dispatches`, { method: "POST",
      headers: { Authorization: `Bearer ${GH_DISPATCH}`, Accept: "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "parallax-scenes", "Content-Type": "application/json" },
      body: JSON.stringify({ ref: "main" }) });
    const note = r.ok ? `started (HTTP ${r.status})` : `GitHub said HTTP ${r.status}: ${(await r.text().catch(() => "")).slice(0, 120)}`;
    if (!r.ok) console.log(`story gate dispatch: ${note}`);
    return note;
  } catch (e) { const note = `could not reach GitHub: ${e instanceof Error ? e.message.slice(0, 120) : String(e)}`; console.log(`story gate dispatch: ${note}`); return note; }
}
const claude = new Anthropic({ apiKey: Deno.env.get("ANTHROPIC_API_KEY") ?? "" });
const DAY = 86400_000, LIFE_DAYS = 7, WINDOW_DAYS = 14, PER_RUN = 4;
// archive stories (Dec 28): when fewer than ARCHIVE_BELOW stories are live, one past promise a run, at most ARCHIVE_PER_DAY a day.
const ARCHIVE_BELOW = 6, ARCHIVE_PER_DAY = 3, ARCHIVE_REPEAT_DAYS = 60;
// Jan 1: with SCENES_TEMPLATE_ARCHIVE=1 the hourly archive story comes from the cheap templates (one small-model call)
const TEMPLATE_ARCHIVE = Deno.env.get("SCENES_TEMPLATE_ARCHIVE") === "1";
// spotlight quick hits (Dec 28): when the judge says "not now", its single strongest post can still be a quick hit
// RECHECK_HOURS is 23, not 24: a goal checked at :53 would otherwise miss the next day's :53 run by seconds and slip an hour a day
// Dec 31 (the owner): free stories don't compete with the paid daily stack. A story uses only posts at least
// MIN_AGE_DAYS old, ties together at least MIN_POSTS of them (or is an archive promise arc), and shows no Plus
// extras (who is working on it, costs or funding, crossovers). No single-post spotlights any more.
const MIN_AGE_DAYS = 7, MIN_POSTS = 3;
const SPOTLIGHT_PER_DAY = 0, RECHECK_HOURS = 23, RECHECK_DAYS = 7;
// Dec 28 (volume): the hourly run stops making new stories once scenes has spent this much AI today (UTC+1 day),
// so steadier volume stays inside the approved budget. Caps count only the pipeline's own stories that are still in
// play (checking, pending, live): a rejected story or a reviewer's edit (cost 0) leaves room for another.
const DAY_USD = Number(Deno.env.get("SCENES_DAY_USD") || "0.5");
// Dec 29 (the Manager): a story starts only if the dearest recent story (3 days: median $0.046, max $0.073) still
// fits under DAY_USD, so the last story of the day can no longer pass the cap (Dec 29: $0.548 of $0.50)
const STORY_USD = 0.075;
// 110 once GH_DISPATCH_TOKEN starts the gate on save, so the next hourly run starts it again before any fallback
const GATE_WAIT_MIN = (Deno.env.get("GH_DISPATCH_TOKEN") ?? "").trim() ? 110 : 50;
const IN_PLAY = "status=in.(checking,pending,live)&cost_usd=gt.0";
const dayStartUtc1 = () => { const d = new Date(Date.now() + 3600e3); d.setUTCHours(0, 0, 0, 0); d.setTime(d.getTime() - 3600e3); return d; };
// Dec 28 only: our test runs spent ~$3 earlier today, so the count starts when this fix went live
const GUARD_FROM = Date.parse("2026-12-28T21:00:00Z");
async function spentToday() { const rows = (await db(`ai_usage?job=eq.scenes&at=gte.${new Date(Math.max(dayStartUtc1().getTime(), GUARD_FROM)).toISOString()}&select=cost_usd`).catch(() => [])) as Any[]; return rows.reduce((t, r) => t + Number(r.cost_usd || 0), 0); }
async function spotlightsLeft() { const today = (await db(`goal_stories?created_at=gte.${dayStartUtc1().toISOString()}&spec->spotlight=not.is.null&${IN_PLAY}&select=id`).catch(() => [])) as Any[]; return SPOTLIGHT_PER_DAY - today.length; }
const PRIORITY_AREAS = ["space", "frontier_science", "future_tech", "energy_climate"]; // the owner's priorities (Dec 27); health goals still come, later
// Dec 28: a broken promise is "not kept" (what the record shows), never "still not met" (a claim about today)
const IS_VIDEO = /\.(mp4|webm|mov|m4v|m3u8)(\?|#|$)/i;
const PSTATUS: Record<string, string> = { kept: "kept", partly: "partly kept", broken: "not kept" };

const CORS = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type, x-parallax-admin", "Access-Control-Allow-Methods": "POST, OPTIONS" };
const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { ...CORS, "Content-Type": "application/json" } });
// deno-lint-ignore no-explicit-any
type Any = any;

async function db1(path: string, init: { method?: string; body?: unknown; prefer?: string } = {}) {
  const r = await fetch(`${SB}/rest/v1/${path}`, {
    method: init.method ?? "GET",
    headers: { apikey: SRK, Authorization: `Bearer ${SRK}`, "Content-Type": "application/json", ...(init.prefer ? { Prefer: init.prefer } : {}) },
    body: init.body === undefined ? undefined : JSON.stringify(init.body),
  });
  const text = await r.text();
  if (!r.ok) throw new Error(`database ${r.status} on ${path.split("?")[0]}: ${text.slice(0, 200)}`);
  return text ? JSON.parse(text) : null;
}
// The database answers at most 1,000 rows per read, whatever limit= says (Dec 31: 1,000 of 9,905 research rows
// came back). A GET that fills a first page of 1,000 is read again in pages of 1,000, ordered by the path's own
// order and then the table's key, until a short page or the path's own limit. Writes, rpc calls, reads with a limit
// of 1,000 or less and reads that fit in one page are sent as before. The same helper is in every function in
// setup/functions; tools/row-cap-test checks it against the database's own counts.
const DB_PAGE = 1000;
const DB_KEYS: Record<string, string> = {
  ai_usage: "id", budget_fact_reviews: "id", budget_facts: "id", claims: "id", contributions: "id",
  crossovers: "goal_a,key_a,goal_b,key_b", daily_stories: "goal_id,day", goal_snapshots: "goal_id,day", ideas: "id",
  measurements: "id", node_costs: "goal_id,node_key", node_evidence: "goal_id,node_key,source", node_evidence_checks: "goal_id,node_key",
  node_field_years: "goal_id,node_key,year", node_links: "goal_id,a,b", node_papers: "goal_id,node_key,paper_id",
  node_years: "goal_id,node_key,year", nodes: "id", observations: "id", papers: "id", post_claim_checks: "post_id", posts: "id",
  promises: "id", pulse_jobs: "batch_id", push_subscriptions: "endpoint", records: "id", trial_pipeline: "goal_id,nct", visuals: "id",
};
// deno-lint-ignore no-explicit-any
async function db(path: string, init: { method?: string; body?: unknown; prefer?: string } = {}): Promise<any> {
  const want = Number(/[?&]limit=(\d+)/.exec(path)?.[1] ?? Infinity);
  if ((init.method ?? "GET") !== "GET" || want <= DB_PAGE || /[?&]offset=/.test(path) || path.startsWith("rpc/")) return db1(path, init);
  let base = path.replace(/([?&])limit=\d+(&|$)/, "$1").replace(/[?&]$/, "");
  const sep = () => (base.includes("?") ? "&" : "?");
  const first = await db1(`${base}${sep()}limit=${Math.min(DB_PAGE, want)}`, init);
  if (!Array.isArray(first) || first.length < Math.min(DB_PAGE, want)) return first;
  // The table's key goes last in the order, so rows that tie on the path's own order can't move between pages.
  const key = DB_KEYS[base.split("?")[0]], ko = key ? key.split(",").map((k) => `${k}.asc`).join(",") : "";
  if (ko) base = /[?&]order=/.test(base) ? base.replace(/([?&]order=)([^&]*)/, `$1$2,${ko}`) : `${base}${sep()}order=${ko}`;
  // deno-lint-ignore no-explicit-any
  const out: any[] = [];
  for (let o = 0; o < want; o += DB_PAGE) {
    const n = Math.min(DB_PAGE, want - o);
    const page = await db1(`${base}${sep()}limit=${n}&offset=${o}`, init);
    if (!Array.isArray(page)) return page;
    out.push(...page);
    if (page.length < n) break;
  }
  return out;
}

// ---- cost: every call is logged in ai_usage (job 'scenes') and summed onto the story
const PRICE: Record<string, [number, number]> = { "claude-opus-5-5": [4, 20], "claude-sonnet-5-5": [2, 10], "claude-haiku-5-5": [0.1, 0.5] };
let spent = 0;
function track(m: Any) {
  const u = m?.usage ?? {}, [pi, po] = PRICE[String(m?.model ?? "").replace(/-\d{8}$/, "")] ?? PRICE["claude-sonnet-5-5"];
  const cost = ((u.input_tokens ?? 0) * pi + (u.output_tokens ?? 0) * po) / 1e6;
  spent += cost;
  db("ai_usage", { method: "POST", prefer: "return=minimal", body: { job: "scenes", model: m?.model ?? null, input_tokens: u.input_tokens ?? 0, output_tokens: u.output_tokens ?? 0, cache_read: 0, cache_write: 0, searches: 0, batch: false, cost_usd: Number(cost.toFixed(5)) } }).catch(() => {});
  return m;
}

// ---- places the map scene can show (approximate centres). A story may only use these names.
const PLACES: Record<string, [number, number]> = {
  "Afghanistan": [33.9, 67.7], "Algeria": [28, 2.6], "Angola": [-12.3, 17.5], "Argentina": [-38.4, -63.6], "Australia": [-25.3, 133.8], "Bangladesh": [23.7, 90.4], "Benin": [9.3, 2.3], "Bolivia": [-16.3, -63.6], "Botswana": [-22.3, 24.7], "Brazil": [-14.2, -51.9], "Burkina Faso": [12.2, -1.6], "Burundi": [-3.4, 29.9], "Cambodia": [12.6, 104.9], "Cameroon": [7.4, 12.4], "Canada": [56.1, -106.3], "Central African Republic": [6.6, 20.9], "Chad": [15.5, 18.7], "Chile": [-35.7, -71.5], "China": [35.9, 104.2], "Colombia": [4.6, -74.3], "DR Congo": [-4, 21.8], "Côte d'Ivoire": [7.5, -5.5], "Egypt": [26.8, 30.8], "Eritrea": [15.2, 39.8], "Ethiopia": [9.1, 40.5], "France": [46.2, 2.2], "Gabon": [-0.8, 11.6], "Germany": [51.2, 10.5], "Ghana": [7.9, -1], "Guinea": [9.9, -9.7], "Haiti": [19, -72.3], "India": [21, 78], "Indonesia": [-0.8, 113.9], "Iran": [32.4, 53.7], "Iraq": [33.2, 43.7], "Israel": [31, 34.9], "Italy": [41.9, 12.6], "Japan": [36.2, 138.3], "Jordan": [30.6, 36.2], "Kenya": [0, 37.9], "Laos": [19.9, 102.5], "Liberia": [6.4, -9.4], "Madagascar": [-18.8, 46.9], "Malawi": [-13.3, 34.3], "Malaysia": [4.2, 101.9], "Mali": [17.6, -4], "Mexico": [23.6, -102.6], "Morocco": [31.8, -7.1], "Mozambique": [-18.7, 35.5], "Myanmar": [21.9, 95.9], "Nepal": [28.4, 84.1], "Netherlands": [52.1, 5.3], "Niger": [17.6, 8.1], "Nigeria": [9.1, 8.7], "Pakistan": [30.4, 69.3], "Papua New Guinea": [-6.3, 143.9], "Peru": [-9.2, -75], "Philippines": [12.9, 121.8], "Rwanda": [-1.95, 29.9], "Saudi Arabia": [23.9, 45.1], "Senegal": [14.5, -14.5], "Sierra Leone": [8.5, -11.8], "Somalia": [5.2, 46.2], "South Africa": [-30.6, 22.9], "South Korea": [35.9, 127.8], "South Sudan": [6.9, 31.3], "Spain": [40.5, -3.7], "Sri Lanka": [7.9, 80.8], "Sudan": [12.9, 30.2], "Tanzania": [-6.4, 34.9], "Thailand": [15.9, 101], "Tunisia": [34, 9.5], "Turkey": [39, 35.2], "Uganda": [1.4, 32.3], "United Kingdom": [55.4, -3.4], "United States": [37.1, -95.7], "Venezuela": [6.4, -66.6], "Vietnam": [14.1, 108.3], "Wales": [52.1, -3.8], "Yemen": [15.6, 48.5], "Zambia": [-13.1, 27.8], "Zimbabwe": [-19, 29.2],
};

// ---- 1. trigger (code)
const TZ = "Europe/Paris"; // UTC+1 in winter, the owner's time
export const dayLabel = (iso: string) => new Date(iso).toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: TZ });
// Dec 30 (QA, story 48): a beat is dated by its study, not by when Parallax posted it: the source's stored date
// (published_on or its Crossref date, as the feed's srcWhen since #298), else OpenAlex's publication_date
export const PUBDATE = new Map<string, string>();
const doiOf = (u: string) => String(u || "").replace(/^https?:\/\/(dx\.)?doi\.org\//i, "").toLowerCase();
export function postDay(p: Any) {
  const at = Date.parse(p.created_at);
  const pub = (p.sources || []).map((x: Any) => [x.published_on, x.date].find((d) => /^\d{4}-\d\d-\d\d/.test(String(d || "")))?.slice(0, 10) || PUBDATE.get(doiOf(x.url))).filter(Boolean).map((d: string) => Date.parse(`${d}T12:00:00Z`)).filter((t: number) => t <= at);
  const near = pub.filter((t: number) => t >= at - 60 * 864e5);
  if (near.length) return dayLabel(new Date(Math.min(...near)).toISOString());
  // Dec 30 (the Manager, QA on story 51): a paper more than 60 days older than the post shows its year, as archive
  // beats do ("2025", not the post's "Dec 28"); the post's day only when no source has a date
  // (a promise post keeps its day: archive beats carry their own years and labels, and its sources are old by nature)
  if (pub.length && !p.meta?.made_year && p.kind !== "promise") return String(new Date(Math.max(...pub)).getUTCFullYear());
  return dayLabel(new Date(at).toISOString());
}
function triggers(posts: Any[]) {
  const why: string[] = [];
  const text = (p: Any) => `${p.headline} ${p.body ?? ""}`;
  if (posts.some((p) => p.kind === "promise")) why.push("promise: a promise post (due, missed or kept)");
  const byKind = (k: string) => new Set(posts.filter((p) => p.kind === k).map((p) => p.node_key || p.id)).size;
  if (byKind("setback") >= 3) why.push(`cluster: ${byKind("setback")} setbacks on different problems`);
  if (byKind("advance") >= 3) why.push(`cluster: ${byKind("advance")} advances on different problems`);
  if (posts.some((p) => /\b(first|record|milestone|for the first time|largest|biggest|below threshold)\b/i.test(text(p)))) why.push("milestone: a first, record or milestone");
  if (posts.some((p) => /\b\d{1,3}(,\d{3})+\b|\b\d{4,}\b(?!\s*(?:-|–)?\s*\d{4})/.test(String(p.body ?? "").replace(/\b(19|20)\d{2}\b/g, "")) && /\b(cases|deaths|people|patients|households|children|families)\b/i.test(text(p)))) why.push("setback: a big counted number");
  if (posts.some((p) => /\b(beats?|outperform\w*|overtak\w*|faster than|rival\w*|versus|vs\.?|catch(es)? up|lead)\b/i.test(text(p)))) why.push("race: rivals or a lead");
  return why;
}

// ---- abstracts for the chosen posts' papers (OpenAlex, free)
export async function abstract(doiUrl: string) {
  const doi = String(doiUrl || "").replace(/^https?:\/\/(dx\.)?doi\.org\//i, "");
  if (!doi || !/^10\./.test(doi)) return "";
  try {
    const r = await fetch(`https://api.openalex.org/works/doi:${encodeURIComponent(doi)}?select=abstract_inverted_index,publication_date`, { headers: { "User-Agent": "parallax-scenes" } });
    if (!r.ok) return "";
    const js = await r.json(); if (/^\d{4}-\d\d-\d\d$/.test(js?.publication_date || "")) PUBDATE.set(doi.toLowerCase(), js.publication_date);
    const ix = js?.abstract_inverted_index || {}, w: string[] = [];
    for (const [k, ps] of Object.entries(ix)) for (const p of ps as number[]) w[p] = k;
    return w.join(" ").slice(0, 3000);
  } catch { return ""; }
}

// ---- 1b. visuals: the goal's own Parallax data as story cards (Dec 28). Code, not AI: the problem map,
// the last 12 weeks of posts, and crossovers to other goals' problems.
const weekOf = (t: string | number) => { const d = new Date(new Date(t).getTime() + 3600e3); const w = (d.getUTCDay() + 6) % 7; return Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate() - w); };
export function buildVisuals(nodes: Any[], posts: Any[], cross: Any[], goals: Any[], chosen: Any[], goalId: number, now = Date.now()) {
  const v: Any = {};
  const sub = nodes.filter((n) => n.parent_key), top = nodes.filter((n) => !n.parent_key).sort((a, b) => String(a.key).localeCompare(String(b.key), undefined, { numeric: true }));
  if (sub.length) {
    const n = (k: string) => sub.filter((x) => (x.status || "open") === k).length;
    v.problems = { total: sub.length, solved: n("solved"), moving: n("in_progress"), blocked: n("blocked"), open: n("open"),
      branches: top.map((b) => ({ title: b.title, items: sub.filter((x) => x.parent_key === b.key).sort((a, c) => String(a.key).localeCompare(String(c.key), undefined, { numeric: true })).map((x) => ({ key: x.key, status: x.status || "open" })) })).filter((b) => b.items.length),
      items: Object.fromEntries(sub.map((x) => [x.key, { title: x.title, status: x.status || "open" }])) };
  }
  const cur = weekOf(now), weeks = Array.from({ length: 12 }, (_, i) => cur - (11 - i) * 7 * DAY), mine = new Set(chosen.map((p) => weekOf(p.created_at)));
  const W = weeks.map((w) => { const ps = posts.filter((p) => weekOf(p.created_at) === w); return { w: new Date(w).toISOString().slice(0, 10), label: new Date(w).toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" }), a: ps.filter((p) => p.kind === "advance" || p.kind === "solved").length, s: ps.filter((p) => p.kind === "setback").length, hl: mine.has(w) }; });
  if (W.reduce((t, x) => t + x.a + x.s, 0) >= 3) v.weeks = W;
  const gname = new Map(goals.map((x) => [Number(x.id), x])), title = (gid: number, key: string) => (gid === goalId ? v.problems?.items?.[key]?.title : null);
  const ripples: Any = {};
  for (const p of chosen) {
    if (!p.node_key) continue;
    const to = cross.flatMap((c) => Number(c.goal_a) === goalId && c.key_a === p.node_key ? [[c.goal_b, c.key_b, c.title_b]] : Number(c.goal_b) === goalId && c.key_b === p.node_key ? [[c.goal_a, c.key_a, c.title_a]] : [])
      .filter(([gid, , t]) => gname.has(Number(gid)) && t).map(([gid, , t]) => ({ handle: gname.get(Number(gid)).handle, goal: gname.get(Number(gid)).name, title: t }));
    const uniq = [...new Map(to.map((x) => [x.handle, x])).values()].slice(0, 3);
    if (uniq.length && title(goalId, p.node_key)) ripples[p.id] = { from: { title: title(goalId, p.node_key) }, to: uniq };
  }
  // Dec 31: crossovers are a Plus extra, so stories show no ripple card
  void ripples;
  return v;
}
// The writer's view of the visuals: what each card would show, and for which posts.
export function visualsText(v: Any, chosen: Any[]) {
  const out: string[] = [];
  if (v.problems) out.push(`problems: the goal's ${v.problems.total} problems (${v.problems.solved} solved, ${v.problems.moving} moving, ${v.problems.blocked} blocked), ringing the beat's own problem: ${chosen.filter((p) => v.problems.items[p.node_key]).map((p) => `post #${p.id} = "${v.problems.items[p.node_key].title}"`).join("; ")}`);
  if (v.weeks) out.push(`weeks: posts in the last 12 weeks, ${v.weeks.reduce((t: number, x: Any) => t + x.a, 0)} advances and ${v.weeks.reduce((t: number, x: Any) => t + x.s, 0)} setbacks, this story's weeks lit`);
  for (const [id, r] of Object.entries(v.ripples || {}) as Any) out.push(`ripple (post #${id} only): "${r.from.title}" is shared with ${r.to.map((x: Any) => `@${x.handle} ("${x.title}")`).join(", ")}`);
  return out.length ? out.join("\n") : "none";
}
async function loadVisuals(g: Any, chosen: Any[]) {
  const since = new Date(Date.now() - 84 * DAY).toISOString(), keys = [...new Set(chosen.map((p) => p.node_key).filter(Boolean))];
  const [nodes, posts, cross, goals] = await Promise.all([
    db(`nodes?goal_id=eq.${g.id}&select=key,parent_key,title:plain_title,raw:title,status`),
    db(`posts?goal_id=eq.${g.id}&kind=neq.mapped&created_at=gte.${since}&select=id,kind,created_at&limit=1000`),
    keys.length ? db(`crossovers?source=neq.rejected&or=(and(goal_a.eq.${g.id},key_a.in.(${keys.map((k) => `"${k}"`).join(",")})),and(goal_b.eq.${g.id},key_b.in.(${keys.map((k) => `"${k}"`).join(",")})))&select=goal_a,key_a,goal_b,key_b`) : Promise.resolve([]),
    db("goals?status=eq.ready&select=id,handle,name"),
  ]) as Any[][];
  for (const n of nodes) n.title = n.title || n.raw;
  // the other side's problem titles
  const other = cross.map((c) => (Number(c.goal_a) === g.id ? [c.goal_b, c.key_b] : [c.goal_a, c.key_a]));
  const names = other.length ? await db(`nodes?or=(${other.map(([gid, k]) => `and(goal_id.eq.${gid},key.eq."${k}")`).join(",")})&select=goal_id,key,title:plain_title,raw:title`).catch(() => []) as Any[] : [];
  const nm = new Map(names.map((x) => [`${x.goal_id}|${x.key}`, x.title || x.raw]));
  for (const c of cross) { c.title_a = nm.get(`${c.goal_a}|${c.key_a}`); c.title_b = nm.get(`${c.goal_b}|${c.key_b}`); }
  return buildVisuals(nodes, posts, cross, goals, chosen, g.id);
}

// ---- 2. judge
const Judge = z.object({
  worthy: z.boolean().describe("true only if these posts carry a real update story: an event people would want to hear about now, with tension and a next step. Separate lab findings are not a story together; but if ONE of them stands out on its own (a record, a first, a big number from a strong source), that one post is worthy as a quick hit: worthy true, length quick, post_ids just that post."),
  trigger: z.enum(["promise", "cluster", "race", "milestone", "setback", "beforeafter"]),
  scene: z.enum(["map", "board", "timeline", "counter"]).describe("map: events in several named places. board: rivals or methods compared on one measure, or a lead changing. timeline: a promise or deadline. counter: only for a QUICK hit about one big number; never for a race, a cluster or a promise."),
  length: z.enum(["quick", "full"]).describe("quick: ONE striking event from ONE post (a record, a first, a big number, a sharp setback) told in 2 or 3 beats, about 10 to 15 seconds: what happened, why it matters, what's next. Never a bundle of unrelated findings; if there is no single strong event and no real cluster, race or promise, the goal is not worthy now. full: a cluster, a race or a promise that needs 3 or 4 beats. Let the material decide."),
  post_ids: z.array(z.number()).describe("3 to 5 post ids (at least 3, or worthy is false) that tell ONE storyline (one race, one promise, one place story or one setback), the lead post first. Leave out posts that are a different thread, even if interesting."),
  reason: z.string().describe("One sentence: why this is (or is not) a story now."),
  spotlight_post_id: z.number().describe("Only when worthy is false: the ONE post that could still stand alone as a short, striking quick hit (a record, a first, a big number, a sharp setback, from a real study), or 0 if none does. Prefer a post a non-expert grasps without lab terms (what it means for people, a clear number); never a background piece, a review, an old retrospective, or a finding that only makes sense in technical terms."),
});

// ---- 3. writer: the story as data. Highlights in headlines go in [[double brackets]]; bold in **stars**.
const Bar = z.object({ label: z.string(), value: z.number(), note: z.string().describe("Short, e.g. 11/61 or $32. Empty if none.") });
const Row = z.object({ name: z.string(), sub: z.string(), value: z.number().nullable(), badge: z.string().describe("Short, e.g. 'Below threshold'. Empty if none."), color: z.enum(["a1", "a2", "a3", "a4", "ink"]) });
const Beat = z.object({
  post_id: z.number().describe("The post this beat comes from"),
  date: z.string().describe("The date of THIS beat's post_id as given (e.g. Dec 23), or a year that appears in the material (e.g. 2019). A beat that sums up several posts cites the one it mostly rests on."),
  kicker: z.string().describe("At most 3 words after the date, e.g. 'new study', 'the promise', 'what to watch'"),
  headline: z.string().describe("HARD LIMIT 55 characters, not counting [[ ]] (longer is rejected). It carries the point. The update itself, plain and concrete. Put the key phrase in [[double brackets]]."),
  line: z.string().describe("Optional. HARD LIMIT 85 characters, not counting ** (about 14 words): ONE short sentence that adds the meaning; never repeat the card's number; empty when the visual says it. Put 3-7 key words in **double stars**."),
  color: z.enum(["a1", "a2", "a3", "a4", "ink", "red"]).describe("The accent of the player or place this beat is about; red for the opening"),
  tracker_on: z.array(z.number()).describe("Indexes of tracker items lit by now (cumulative); empty if no tracker"),
  place: z.string().describe("map scene: one name from the PLACES list for this beat, or empty for a wide view"),
  card: z.enum(["none", "stat", "bars", "quote", "photo", "text", "problems", "weeks", "ripple"]).describe("What appears in the scene for this beat. problems, weeks and ripple are Parallax's own visuals (see VISUALS); use one only where VISUALS offers it, with a short card_title and empty card_value"),
  card_title: z.string(), card_value: z.string().describe("A number exactly as in the material, e.g. 1,176 or 87%. It must also appear in this beat's headline or line: the card shows what the sentence says."), card_label: z.string(),
  card_quote: z.string().describe("An exact quote from the material, or empty"), card_by: z.string(),
  bars: z.array(Bar).describe("card 'bars': 2-4 bars with values from the material; the same comparison the beat's line talks about"),
  board_title: z.string().describe("board scene: what the board ranks, e.g. 'Signal-to-noise on Willow's own test'"), board_mode: z.enum(["none", "list", "bars"]), board_max: z.number().describe("bars: the axis maximum"),
  rows: z.array(Row).describe("board scene: the rows shown at this beat, in rank order"),
  focus_year: z.number().describe("timeline scene: the year the camera looks at (decimal ok, e.g. 2019.9); 0 if not a timeline"),
});
const Story = z.object({
  title: z.string().describe("At most 60 characters"),
  tracker: z.array(z.object({ label: z.string().describe("HARD LIMIT 10 characters, e.g. 'Drug', 'Quantinuum', 'Classical'"), color: z.enum(["a1", "a2", "a3", "a4"]) })).describe("0 to 4 items: the tools, players or fronts this story counts off. Empty if none."),
  timeline: z.object({ start: z.number(), end: z.number(), promise_year: z.number(), deadline: z.number(), deadline_label: z.string() }).describe("timeline scene only; zeros otherwise"),
  photo_post_id: z.number().describe("A post id from PHOTOS for a striking opening photo, or 0"),
  beats: z.array(Beat).describe("As many beats as the LENGTH says. Full (3 or 4): one beat per point, the thread first. Quick (2 or 3): the striking fact first, then why it matters"),
  watch: z.array(z.object({ bold: z.string().describe("At most 3 words, e.g. 'Bangladesh.'"), text: z.string().describe("HARD LIMIT 65 characters, plain words. Only a next step the material itself names; never guess what someone will do."), color: z.enum(["a1", "a2", "a3", "a4", "next"]) })).describe("2 to 4 (quick: 1 or 2) 'what to watch next' items, each a plain-words version of the papers' own next steps"),
});

const SYSTEM = `You write update stories for Parallax, a feed that follows humanity's biggest goals. A story is an UPDATE, not an introduction: lead with what just happened and its date, then the tension (why it matters now, what it threatens or changes), then the details, then what to watch next. One line of goal background at most.
It plays as one continuous scene (a map, a race board, a promise timeline or a big counter) that changes beat by beat. Write the beats as data for that scene.
Use ONLY the material given: posts and abstracts. Never invent numbers, names, places, dates or events; every number you write must appear in the material exactly. Never compute a number (no ratios, differences, sums, "x times" or rounding of your own); on a board use exactly the plan's row values. Labels and titles say only what the material says: never add "and counting", "so far", "still", "record" or "first" unless the material says it. Prefer exact figures from the abstracts. Plain words; explain technical terms in a few words.
Tell ONE storyline. Use the scene in most beats (a board story shows the board in at least 3 beats, always ranking the same measure; a map story names a place in most beats). Write numbers the way a newspaper would (0.016%, 1 in 6,000, about twice), never scientific notation (×10^, e-4) and never symbols like Λ. Plain words for everyone: name genes, codes or methods only with a few words saying what they are, and skip lab details that don't change the story. Short and spoken. No hype words (revolutionary, game-changer, unlock, journey, imagine). No questions as headlines.
CLARITY COMES FIRST (Dec 28): write for a smart 14-year-old who has never seen Parallax. A reader will check every beat and reject the story if any beat fails these rules:
- The goal is shown above beat 1 (code adds it to the kicker): never open with "The goal is…". Beat 1's headline states the thread and why it matters.
- ONE idea per beat. If a beat needs "and" or a second sentence for a second fact, give that fact its own beat or leave it out.
- Name a thing only with what it is: a device, study, chip, code, mission or place name the reader can't know (an implant's trial name, a chip's code, a spacecraft, an asteroid) comes with a few words saying what it is, or is left out. Prefer the plain description to the name.
- Every number has its unit and a sense of scale in words, built only from the material's own numbers ("more than half of the patients", "about a thousand sentences, a short book's worth"), never a new number.
- Keep each number's qualifier exactly (up to, on average, at most, median): "up to 16 years early", never just "16 years early".
- Never refer to earlier news the reader hasn't seen ("the 2021 promise", "the new record") without saying what it was.
- Beat 1 also states the one thread that ties every beat together (for a map: what the places have in common, e.g. "parasites are finding ways around our drugs, tests and vaccines").
- Each beat adds something new: never retell an earlier beat's fact; two beats about the same thing become one. Keep dates in order and leave out side dates that blur the timeline.
- Name an organisation at first mention with what it is ("the NRC, the US nuclear safety regulator").
- Never the same kind of card twice in a row (a stat, then bars, then a quote, or a visual).
- SHORT (Dec 28): a headline under 55 characters, plus at most ONE line under 85 characters (about 14 words) that adds the meaning; no line when the visual says it. About 25 words or fewer on screen per beat, the card included. The card carries the number: never repeat it in the line.
- Never claim the state of things today ("still not met", "no one has yet", "not yet", "remains unsolved") unless a source from the last six months says so; say what the sources show instead.
- Write "carbon dioxide", not "CO2", in headlines, lines and card titles; "CO2" only in a card value or card label.
- Count the card in the word budget: at most 30 words per beat across the headline, line, card title, card value, card label and card quote (the check counts all of them).
- A plan, an award with options, a target or a contract option is not a done deal: write "may", "plans to" or "is set to", never "will" or "is to", unless the source says it is confirmed (Dec 28: NASA's VIPER landing award is an option).
- Don't write "never flew", "never happened" or "nothing since" unless a source dated after the deadline says so; say what the sources show instead ("ended in 2014", "replaced by a ground project", "cancelled in 2018").
- A beat never repeats another beat's quote or line.
- A card shows what its own line is about. The weeks card shows how much news this goal had; use it only under a line about that, never under a line with its own number.
- Tie together at least 3 of the posts into one storyline. Never a story from one post.
- Nothing that belongs to Parallax Plus: no costs, prices, funding, budgets or investment; no list of who is working on the goal (name only who did the thing in each post); no links to other goals.
- Call a study "new", "recent" or "latest" only if it came out in the last six months; otherwise give its year ("a 2025 study").
- When a finding comes from a model or simulation, say so ("a model suggests…", "simulations show…").
- A percentage keeps what it is a share of, as the material says it: "under 0.1% of the chamber's methane", never "<0.1%" alone.
- Never explain a lab code with a comparison the material doesn't make ("more silver", "stronger mix"): name it plainly ("silver mix A") or use the material's own words.
- A quote card quotes a source's own words (its abstract or text), never the post's summary.
- Never quote text with a glitch from the source (a stray space as in "2060 s" or "word ,"); pick another quote or another card.
- A model, simulation or scenario result is an estimate: say "a model estimates" in the title or the first beat, and never "saves lives" or "saves N people"; say "N fewer early deaths (estimated)" instead.
- Never do arithmetic for the reader: no "N years late", "N times more" or differences you worked out from two dates or two numbers, unless the material states that number itself. Show the sourced facts instead ("due by 2015", "ran to July 2020").
- A share from a small or hand-picked group says so in the card title, with its size: "Of 22 hand-picked samples, missing both genes", never just "Samples missing both genes" (that reads as a share of everyone).
EXAMPLES OF THE STYLE (made-up facts, never use them): unclear "Helios halved T-gate errors at distance 5" / clear "Quantum computers make constant mistakes. This one made about half as many." Unclear "DART shifted Dimorphos's orbit" / clear "NASA crashed a spacecraft into a small asteroid to see if it could be pushed. It could."`;

// The material the writer gets and the checks compare against: the chosen posts, then their abstracts.
export function buildMaterial(chosen: Any[], srcs: Any[], abs: string[]) {
  return chosen.map((p: Any) => `POST #${p.id} · ${postDay(p)} · ${p.kind}${p.meta?.made_year ? ` · promise made ${p.meta.made_year}, due ${p.meta.due_year}${p.meta.quote ? `, quote: "${p.meta.quote}"` : ""}` : ""}\n${p.headline}\n${p.body ?? ""}`).join("\n\n")
    + "\n\nABSTRACTS:\n" + srcs.map((s: Any, i: number) => `[${i}] ${s.title} (${s.first_author ?? ""}, ${s.venue ?? ""}, ${s.year ?? ""}) for post #${s.post_id}:\n${abs[i] || "(no abstract)"}`).join("\n\n");
}

// ---- 2c. the plain brief (Dec 28): the material translated into everyday words before the writer sees it.
// The writer writes only from the brief; every check still runs against the original material.
const Brief = z.object({ posts: z.array(z.object({
  post_id: z.number(),
  happened: z.string().describe("What happened, in 1 or 2 everyday sentences a 14-year-old understands. No lab terms, codes or unexplained names."),
  matters: z.string().describe("Why it matters for the goal, in 1 sentence, saying only what the material itself says (never a stronger claim, e.g. 'could not be built' when it says 'took longer')"),
  numbers: z.array(z.object({ value: z.string().describe("Exactly as written in the material"), unit: z.string().describe("The unit, with the number's qualifier from the material: up to, at most, on average, median, about"), scale: z.string().describe("A sense of scale in words, using only numbers from the material (more than half, about a third), or empty") })),
  names: z.array(z.object({ name: z.string(), plain: z.string().describe("3 to 5 plain words saying what it is, e.g. 'the US nuclear safety regulator'") })).describe("Names a reader can't know that the story may need (a trial, device, agency, mission), each explained"),
  drop: z.array(z.string()).describe("Technical terms to leave out of the story entirely: gene and mutation codes, lab methods, code names that add nothing for a lay reader"),
  quotes: z.array(z.string()).describe("Up to 2 short sentences copied word for word from the material that are already plain; empty if none"),
  now: z.string().describe("For a promise post with WHERE IT STANDS NOW: its current-status sentence copied word for word; else empty"),
})) });
export function checkBrief(brief: Any, material: string) {
  const M = squash(material), have = new Set(nums(material).map((x) => String(parseFloat(x)))), ok = (t: string) => nums(t).every((x) => have.has(String(parseFloat(x))) || smallOk(t, x, material));
  const dropped: string[] = [];
  for (const p of brief?.posts ?? []) {
    p.numbers = (p.numbers || []).filter((n: Any) => { const k = !!nums(n.value).length && ok(n.value); if (!k) dropped.push(`number ${n.value}`); else if (!ok(n.scale)) { n.scale = ""; dropped.push(`scale of ${n.value}`); } return k; });
    p.quotes = (p.quotes || []).filter((q: string) => { const k = M.includes(squash(q)); if (!k) dropped.push("a quote not word for word"); return k; }).slice(0, 2);
    p.names = (p.names || []).filter((x: Any) => x.name && x.plain && x.plain.length <= 60);
    if (p.now && !M.includes(squash(p.now))) { p.now = ""; dropped.push("a Now sentence not word for word"); }
    // a sentence with a number not in the material is dropped whole (never patched into something half-true)
    for (const f of ["happened", "matters"]) if (!ok(p[f])) { p[f] = String(p[f]).split(/(?<=[.!?])\s+/).filter((x: string) => ok(x)).join(" "); dropped.push(`a sentence in ${f} with a number not in the material`); }
  }
  return dropped;
}
export function briefText(brief: Any, chosen: Any[]) {
  return (brief?.posts ?? []).map((p: Any) => { const post = chosen.find((x) => Number(x.id) === Number(p.post_id));
    return [`POST #${p.post_id}${post ? ` · ${postDay(post)} · ${post.kind}${post.meta?.made_year ? ` · promise made ${post.meta.made_year}, due ${post.meta.due_year}` : ""}` : ""}`,
      `WHAT HAPPENED: ${p.happened}`, `WHY IT MATTERS: ${p.matters}`,
      p.numbers?.length ? `NUMBERS: ${p.numbers.map((n: Any) => `${n.value} ${n.unit}${n.scale ? ` (${n.scale})` : ""}`).join("; ")}` : "",
      p.names?.length ? `NAMES (use only with their plain words, or leave out): ${p.names.map((n: Any) => `${n.name} = ${n.plain}`).join("; ")}` : "",
      p.drop?.length ? `NEVER USE: ${p.drop.join(", ")}` : "",
      p.quotes?.length ? `PLAIN QUOTES (exact): ${p.quotes.map((q: string) => `"${q}"`).join(" ")}` : "",
      p.now ? `WHERE IT STANDS NOW (exact): ${p.now}` : ""].filter(Boolean).join("\n"); }).join("\n\n");
}

// ---- 3b. the reader: clarity as a check
const Reader = z.object({
  beats: z.array(z.object({ beat: z.number(), clear: z.boolean(), why: z.string().describe("If not clear: the word, the missing unit or comparison, or the second idea. Empty if clear.") })),
  goal_first: z.boolean().describe("Beat 1 makes clear what this story is about and why it matters (the goal is named in its kicker)"), why_goal: z.string(),
});
const READER = `You are a smart 14-year-old who has never seen Parallax or its goal pages. Read each beat of a short story (a headline and one line) and say whether you understand it on its own.
A beat is NOT clear if: it uses a code, abbreviation or name you would not know and does not explain it; it makes two separate points; a number has no unit, or no sense of scale in words (more than half, a third, about twice the size); or it assumes you already know the goal or earlier news.
These PASS: everyday words even if a little technical (implant, vaccine, reactor, asteroid); a term explained in the same beat ("the NRC, the US nuclear safety regulator"); two closely linked facts that make one point (a result and its size, a cause and its effect).
Also say whether beat 1 makes clear what the story is about and why it matters (its kicker names the goal). Short beats are good: a headline with a clear card needs no extra line. Be fair: plain, concrete sentences pass.`;

// ---- 2b. scene plan: one cheap call proposes how each scene type could carry this material; code checks
// the plans and picks the judge's scene if its plan holds, else a counter, else no story. Nothing is forced.
const Plan = z.object({
  board: z.object({
    measure: z.string().describe("The ONE measure every row is ranked on, e.g. 'signal-to-noise on the second-order test'"),
    keywords: z.array(z.string()).describe("1 to 3 words that appear in every row's snippet and name that measure, e.g. ['SNR']"),
    rows: z.array(z.object({ name: z.string(), value: z.number(), snippet: z.string().describe("An exact passage from the material, at most 25 words, containing this row's value and the measure"), post_id: z.number() })),
  }).describe("Rivals or methods on the same measure. Leave rows empty if the material has no such comparison."),
  map: z.object({ places: z.array(z.object({ name: z.string().describe("A name from the PLACES list"), post_id: z.number() })) }).describe("Places this story happens in; empty if none"),
  timeline: z.object({ promise_year: z.number(), deadline: z.number(), snippet: z.string().describe("An exact passage with the promise and its deadline") }).describe("Zeros and empty if there is no promise with a deadline"),
  counter: z.object({ value: z.string().describe("One striking number exactly as in the material"), label: z.string(), snippet: z.string().describe("An exact passage containing it"), post_id: z.number().describe("The post this number and event belong to") }).describe("Empty if none"),
});
type PlanT = z.infer<typeof Plan>;
const squash = (s: string) => String(s).toLowerCase().replace(/[“”"]/g, "").replace(/\s+/g, " ").trim();
const hasNum = (snippet: string, v: number | string) => nums(snippet).some((x) => parseFloat(x) === parseFloat(String(v).replace(/,/g, "")));
// Does this scene's plan hold up against the material? Returns a reason when it doesn't.
export function planProblem(scene: string, p: PlanT, material: string): string {
  const M = squash(material), inM = (s: string) => !!s && M.includes(squash(s));
  if (scene === "board") {
    const rows = p.board.rows || [], kw = (p.board.keywords || []).map((k) => k.toLowerCase()).filter(Boolean);
    if (rows.length < 2) return "fewer than 2 rows";
    if (!kw.length) return "no measure keywords";
    const bad = rows.filter((x) => !inM(x.snippet) || !hasNum(x.snippet, x.value) || !kw.some((k) => squash(x.snippet).includes(k)));
    return bad.length ? `rows not on one sourced measure: ${bad.map((x) => x.name).join(", ")}` : "";
  }
  if (scene === "map") { const ok = [...new Set((p.map.places || []).map((x) => x.name))].filter((n) => PLACES[n] && M.includes(n.toLowerCase())); return ok.length >= 3 ? "" : `only ${ok.length} sourced places`; }
  if (scene === "timeline") { const tl = p.timeline; return tl.promise_year && tl.deadline && inM(tl.snippet) && hasNum(tl.snippet, tl.deadline) ? "" : "no sourced promise and deadline"; }
  if (scene === "counter") { const c = p.counter; return c.value && inM(c.snippet) && hasNum(c.snippet, c.value) ? "" : "no sourced headline number"; }
  return "unknown scene";
}
// The judge's scene if its plan holds, else a counter if its plan holds, else none (no story now).
// Jan 1 (the owner: "always the timeline"): `later` scenes (the last 2 live stories' and this goal's last live one)
// are tried only after every other scene; a `banned` scene (the last 2 live stories both used it) never: no scene
// three times in a row site-wide. A story whose only fitting scene is banned waits ("not now").
export function pickScene(judged: string, p: PlanT, material: string, length = "full", later: string[] = [], banned: string[] = []) {
  const tried: string[] = [], late = new Set(later), ban = new Set(banned);
  const ok = (s: string) => { if (ban.has(s)) { const why = planProblem(s, p, material); tried.push(`${s}: ${why || "fits, but the last 2 stories used it"}`); return false; } return true; };
  // map, board and timeline carry a story best; a counter only for a quick hit about one number
  // (when no other scene holds for a full story but one striking number does, it becomes a quick hit)
  const base = length === "quick" ? [judged, "board", "map", "timeline", "counter"] : [judged, "board", "map", "timeline"].filter((s) => s !== "counter");
  const order = [...base.filter((s) => !late.has(s)), ...base.filter((s) => late.has(s))];
  for (const s of [...new Set(order)].filter(Boolean)) { if (!ok(s)) continue; const why = planProblem(s, p, material); if (!why) return { scene: s, tried, length }; tried.push(`${s}: ${why}`); }
  if (length !== "quick" && ok("counter")) { const why = planProblem("counter", p, material); if (!why) return { scene: "counter", tried, length: "quick" }; tried.push(`counter: ${why}`); }
  return { scene: null, tried, length };
}
const planText = (scene: string, p: PlanT) => scene === "board" ? `Board ranks "${p.board.measure}". Rows (use exactly these, in at least 3 beats): ${p.board.rows.map((x) => `${x.name} = ${x.value}`).join("; ")}`
  : scene === "map" ? `Places (one per beat in at least 3 beats): ${p.map.places.map((x) => x.name).join(", ")}`
  : scene === "timeline" ? `Promise ${p.timeline.promise_year}, deadline ${p.timeline.deadline}`
  : `Headline number: ${p.counter.value} (${p.counter.label})`;

// A beat's date is its post's date (UTC+1), set in code rather than written by the AI; a year
// (e.g. 2019, for a promise) is kept and still checked against the material.
export function fixDates(st: Any, posts: Any[]) {
  let n = 0;
  for (const b of st?.beats ?? []) { if (/^\d{4}$/.test(String(b.date).trim())) continue; const p = posts.find((x) => x.id === b.post_id); if (p) { const d = postDay(p); if (b.date !== d) { b.date = d; n++; } } }
  return n;
}

// One series, each story different: same visual system, but the opening and the lead accent differ from
// the latest stories (other goals), and the scene type differs from neighbours in the row (client).
export const opening = (st: Any) => { const b = st?.beats?.[0]; if (!b) return ""; return st.photo_post_id && (!b.card || b.card === "none") ? "photo" : (b.card || "none"); };
const ROT: Record<string, string> = { a1: "a2", a2: "a3", a3: "a4", a4: "a1" };
// Rotate every accent in the story by one step (a1→a2→a3→a4→a1); the story stays coherent inside.
export function rotateAccents(st: Any) {
  const rot = (c: string) => ROT[c] ?? c;
  for (const b of st.beats ?? []) { b.color = rot(b.color); for (const x of b.rows ?? []) x.color = rot(x.color); }
  for (const x of st.tracker ?? []) x.color = rot(x.color);
  for (const w of st.watch ?? []) w.color = rot(w.color);
}

// ---- 4. checks (code)
const JARGON_SRC = String.raw`\b(?!\d+-[a-z]+\b)(?=[A-Za-z-]*\d)(?=[\d-]*[A-Za-z])[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*\b|\b(infidelity|Clifford|Hadamard|OTOCs?|out-of-time-order|genotypes?|phenotyp\w*|isogenic|entanglement|T gates?|transversal|bivariate|bicycle codes?|colou?r codes?|surface codes?|syndromes?|magic states?|ancillas?|stabili[sz]ers?|lattice surgery|logical rotations?|Raman|code distances?|distance[- ]\d+|MEMS)\b|\b\d+(?:\.\d+){2,}\b`;
// Lab codes and terms in a text, skipping ordinals, years and terms explained in the same sentence
// ("the pfhrp2 gene", "R561H (a mutation)", "HRP2-based tests").
const EXPLAINS = /^\s*(\(|genes?\b|mutations?\b|proteins?\b|drugs?\b|tests?\b|codes?\b|chips?\b|virus\b|strains?\b|vaccines?\b|deletions?\b)/i;
const NOTATION = /×\s*10|10\^|\^-?\d|\de-\d|Λ|λ/;
const CLAIMS = /\b(and counting|so far|still|ever|all-time|record|first|already|never|unprecedented|breakthrough|historic|world's)\b/g;
// Strict: every lab term counts, explained or not. Used for headlines and on-screen labels, which must have none.
const DATED = /^((mid|early|late|pre|post|end|start)-(19|20)\d\ds?|COVID-19)$/i; // "mid-2019" is a date and COVID-19 a household word, not lab terms
export function strictTerms(text: string) { return [...String(text).matchAll(new RegExp(JARGON_SRC, "g"))].map((m) => m[0]).filter((w) => !/^\d+(st|nd|rd|th|s)(-\w+)?$/i.test(w) && !/^(19|20)\d\ds?$/.test(w) && !DATED.test(w)); }
// Dec 29 (the Manager): lines and headlines say "carbon dioxide"; "CO2" only in a card value or label. Quotes stay
// word for word, so they keep it.
const CO2 = /\bCO(?:2|₂)(?![\w-])/g;
// Dec 29 (story 46, the Manager): a quote with a text glitch from its source ("by the 2060 s", "word ,") is dropped,
// never repaired, since a repaired quote is no longer word for word
export const GLITCH = /\d\s+s\b|\s[,.;:!?%)]|\(\s|\s{2,}/;
export function dropGlitchQuotes(st: Any) { let n = 0; for (const b of st.beats ?? []) if (b.card_quote && GLITCH.test(String(b.card_quote))) { b.card_quote = ""; if (b.card === "quote") b.card = "none"; n++; } return n; }
// a model or scenario result is an estimate: "a model estimates", never "saves lives"
export const MODELLED = /\b(modell?ed (estimates?|deaths|benefits|impacts?)|models? (show|suggest|estimate|project|predict)s?|model(ling|ing)? (simulations?|studies|study)|scenarios?|projections?)\b/i; // not "classical simulation" (a quantum benchmark)
export const SAVES = /\b(sav(e|es|ed|ing)|spar(e|es|ed|ing))\s+(up to\s+|about\s+|around\s+|over\s+|nearly\s+)?(\d[\d,.]*\s*(million\s+|thousand\s+)?)?(lives|people)\b/i;
// Dec 30 (story 51): "a new study" about a 20-month-old paper. "new", "recent", "latest" about a study need a source
// from the last six months.
export const NEWSTUDY = /\b(new|newly published|recent|latest)\s+((?:re-?)?analys[ie]s|study|studies|paper|papers|research|report|review|trial|survey|work)\b/i;
export function srcRecent(p: Any, evidence: string) {
  const dates = (p?.sources || []).map((x: Any) => [x.published_on, x.date].find((d) => /^\d{4}-\d\d-\d\d/.test(String(d || "")))?.slice(0, 10) || PUBDATE.get(doiOf(x.url))).filter(Boolean);
  if (dates.length) return dates.some((d: string) => Date.parse(`${d}T12:00:00Z`) >= Date.now() - 183 * DAY);
  const yrs = [...evidence.matchAll(new RegExp(`, (\\d{4})\\) for post #${Number(p?.id)}:`, "g"))].map((m) => +m[1]);
  return yrs.some((y) => y >= new Date(Date.now() - 183 * DAY).getUTCFullYear());
}
// a model result in the abstract itself ("we develop a model to simulate", "our model"), not "classical simulation"
export const MODEL_ABS = /\b(develop(?:ed|s)? an? (?:\w+ )?model|our model|an? (?:\w+ )?model to (?:simulate|estimate|predict)|model simulations?|modell?ed (?:estimates?|scenarios?)|exposure-response functions?)\b/i;
// Dec 31 (the owner): costs and funding are a Plus extra. Jan 1 (the Manager): "low-cost" describing a thing is not
// money ("low-cost sensors"): only "low(-)cost" before a noun passes (QA); "the low cost of…", "low costs", "at low cost",
// "costs", "cost of", prices, spending and funding are still money. "cheap" was never in the list.
// a problem whose subject is price (cheap, expensive, affordable) is a cost story (a Plus extra): archive stories skip it (QA, #80)
export const PRICE_SUBJECT = /\b(cheap\w*|expensive|inexpensive|affordab\w*|low[- ]cost|costly)\b/i;
const priced = (x: Any) => MONEY.test(String(x.plain_why || x.why || "")) || PRICE_SUBJECT.test([x.plain_title, x.title, x.plain_why, x.why].map((v) => String(v || "")).join(" "));
export const MONEY = /[$€£¥]\s?\d|\b\d[\d,.]*\s*(?:million|billion|bn|m)?\s*(?:dollars|euros|pounds|yuan|usd|eur|gbp|cny)\b|\b(funding|funded|funds?|budgets?|grants?|invest(?:ment|ments|ed|ors?)|financ(?:e|ed|ing)|subsid(?:y|ies|ised|ized)|costs|costing|(?<!low[- ])cost|(?<=\bat low )cost|(?<=low[- ])cost(?=\s+of\b|\s*[.,;:)]|\s*$)|price[sd]?|pricing|revenues?|profits?|paid|pay|pays)\b|\b(?:spend(?:s|ing)?|spent)\s+(?:\$|€|£|\d[\d,.]*\s*(?:million|billion|bn)|(?:about|over|nearly|more than|up to)\s+\$)/i; // QA: not "spent nuclear fuel" or "spent a month in orbit"
export const END_POINTER = (handle: string) => `Follow @${handle} in Your Parallax to see each new post on it the day it’s published.`;
export function plainChem(st: Any) {
  const f = (v: unknown) => typeof v === "string" ? v.replace(CO2, "carbon dioxide") : v;
  st.title = f(st.title);
  for (const b of st.beats ?? []) { for (const k of ["headline", "line", "card_title", "board_title"]) b[k] = f(b[k]); for (const x of b.bars ?? []) x.label = f(x.label); for (const x of b.rows ?? []) { x.name = f(x.name); x.sub = f(x.sub); } }
  for (const w of st.watch ?? []) { w.bold = f(w.bold); w.text = f(w.text); }
}
// The texts that show big on screen: headlines, card titles and labels, chart labels, board rows, tracker, watch.
export function labels(st: Any) {
  const out: { k: string; max: number; v: string; set: (v: string) => void }[] = [];
  st.beats.forEach((b: Any, i: number) => {
    out.push({ k: `beat ${i} headline`, max: 55, v: b.headline, set: (v) => { b.headline = v; } });
    if (b.card_title) out.push({ k: `beat ${i} card_title`, max: 40, v: b.card_title, set: (v) => { b.card_title = v; } });
    if (b.card_label || b.card_value) out.push({ k: `beat ${i} card_label`, max: 60, v: b.card_label || "", set: (v) => { b.card_label = v.replace(/\s*\[start with[^\]]*\]/g, ""); } });
    if (b.board_title) out.push({ k: `beat ${i} board_title`, max: 40, v: b.board_title, set: (v) => { b.board_title = v; } });
    (b.bars || []).forEach((x: Any, k: number) => out.push({ k: `beat ${i} bar ${k}`, max: 24, v: x.label, set: (v) => { x.label = v; } }));
    (b.rows || []).forEach((x: Any, k: number) => { out.push({ k: `beat ${i} row ${k} name`, max: 28, v: x.name, set: (v) => { x.name = v; } }); if (x.sub) out.push({ k: `beat ${i} row ${k} sub`, max: 28, v: x.sub, set: (v) => { x.sub = v; } }); });
  });
  (st.tracker || []).forEach((x: Any, i: number) => out.push({ k: `tracker ${i}`, max: 10, v: x.label, set: (v) => { x.label = v; } }));
  (st.watch || []).forEach((w: Any, i: number) => out.push({ k: `watch ${i} bold`, max: 24, v: w.bold, set: (v) => { w.bold = v; } }));
  out.push({ k: "title", max: 40, v: st.title, set: (v) => { st.title = v; } });
  return out;
}
export function labTerms(text: string) {
  const out: string[] = [];
  for (const sent of String(text).split(/(?<=[.!?])\s+/)) {
    const re = new RegExp(JARGON_SRC, "g"); let m: RegExpExecArray | null;
    while ((m = re.exec(sent))) {
      const w = m[0];
      if (/^\d+(st|nd|rd|th|s)(-\w+)?$/i.test(w) || /^(19|20)\d\ds?$/.test(w) || DATED.test(w)) continue;
      if (EXPLAINS.test(sent.slice(m.index + w.length))) continue;
      out.push(w);
    }
  }
  return out;
}
// Small counts (<= 12) need no source ("two genes"), but a small span or multiple ("5 years", "3 times") does:
// it must be in the material as a digit or a word, never our own arithmetic (Dec 28, the Manager)
const WORDN = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"];
const smallOk = (t: string, n: string, evidence: string) => { const v = parseFloat(n); if (!Number.isInteger(v) || v > 12) return false;
  if (!new RegExp(`(?<![\\d.])${v}\\s*(?:-\\s*)?(?:years?|months?|weeks?|days?|decades?|hours?|times|fold|x\\b)`, "i").test(String(t))) return true;
  return new RegExp(`\\b(?:${v}|${WORDN[v]})\\s*(?:-\\s*)?(?:years?|months?|weeks?|days?|decades?|hours?|times|fold)`, "i").test(evidence); };
// digits inside a name (AGR-5/6/7, COVID-19, HPV16, E6) are not numbers: they can neither prove nor need a source
const nums = (s: string) => (String(s).replace(/\b[A-Z][A-Za-z]*-\d[\d/]*|(?<=[A-Z])\d+/g, " ").match(/\d[\d,]*(?:\.\d+)?/g) || []).map((x) => x.replace(/,/g, "")).filter((x) => x !== "");
export function checkStory(st: Any, posts: Any[], evidence: string, scene: string, length = "full", visuals: Any = {}, archive: string | false = false, quals: { value: string; q: string }[] = [], perPost: Record<string, string> = {}) {
  const out: { check: string; ok: boolean; note: string }[] = [];
  const add = (check: string, ok: boolean, note = "") => out.push({ check, ok, note });
  // compare numbers by value, so 8.20 in an abstract matches 8.2 in the story (and 1,176 matches 1176)
  const have = new Set(nums(evidence).map((x) => String(parseFloat(x))));
  // numbers written as words are not checked; small counts (<= 12) are allowed, small spans only when sourced (smallOk)
  const unsourced: string[] = [];
  const texts: string[] = [st.title];
  for (const b of st.beats) texts.push(b.headline, b.line, b.card_title, b.card_value, b.card_label, b.card_quote, b.board_title, ...b.bars.flatMap((x: Any) => [x.label, String(x.value), x.note]), ...b.rows.flatMap((r: Any) => [r.name, r.sub, r.value == null ? "" : String(r.value), r.badge]));
  for (const w of st.watch) texts.push(w.bold, w.text);
  for (const t of texts) for (const n of nums(t)) { const v = parseFloat(n); if (have.has(String(v)) || smallOk(t, n, evidence)) continue; unsourced.push(n); }
  add("every number is in the material", unsourced.length === 0, unsourced.length ? `not found: ${[...new Set(unsourced)].join(", ")}` : "");
  const ids = new Set(posts.map((p) => p.id));
  const badPost = st.beats.filter((b: Any) => !ids.has(b.post_id));
  add("every beat comes from a chosen post", badPost.length === 0, badPost.length ? `${badPost.length} beat(s) cite another post` : "");
  // an archive story's labels are set by code (From the archive, Due YYYY, Now): save_edit checks them as they are
  const badDate = st.beats.filter((b: Any) => { const p = posts.find((x) => x.id === b.post_id); if (archive && /^(From the archive|Due \d{4}|Now|On the map)$/.test(String(b.date).trim())) return false; if (/^\d{4}$/.test(b.date)) return !have.has(b.date); return !p || postDay(p) !== b.date.trim(); });
  add("dates match the posts (or their study)", badDate.length === 0, badDate.map((b: Any) => b.date).join(", "));
  const badPlace = st.beats.filter((b: Any) => b.place && !PLACES[b.place]);
  add("places are known", badPlace.length === 0, badPlace.map((b: Any) => b.place).join(", "));
  const photo = st.photo_post_id ? posts.find((p) => p.id === st.photo_post_id) : null;
  // a video is never a photo: the photo card shows an image (Dec 28: story 27 showed an empty frame for an .mp4)
  add("the photo is the post's own checked photo", !st.photo_post_id || !!(photo?.media?.url && !photo.media.none && !IS_VIDEO.test(photo.media.url) && (photo.media.score ?? 0) >= 7), photo?.media?.url && IS_VIDEO.test(photo.media.url) ? "the post's media is a video" : "");
  const quotes = st.beats.filter((b: Any) => b.card_quote && !evidence.toLowerCase().includes(b.card_quote.toLowerCase().replace(/[“”"]/g, "").trim()));
  add("quotes are exact", quotes.length === 0, quotes.length ? `${quotes.length} quote(s) not found word for word` : "");
  // Dec 30 (story 48): a quote card quotes a source, never our own post: the quote must be in the beat's sources
  // (their abstracts), not only in the post's headline or body ("Voids at the lithium–electrolyte interface cause
  // contact loss…" was post 374's own sentence)
  const q0 = (t: string) => t.toLowerCase().replace(/[“”"]/g, "").trim();
  const ours = st.beats.filter((b: Any) => { if (!b.card_quote) return false; const own = perPost[String(b.post_id)]; const p = posts.find((x: Any) => Number(x.id) === Number(b.post_id)); if (own === undefined || !p) return false;
    const mine = `${p.headline ?? ""} ${p.body ?? ""}`; const theirs = own.startsWith(mine) ? own.slice(mine.length) : own; return !theirs.toLowerCase().includes(q0(b.card_quote)); });
  add("quotes come from a source, not the post", ours.length === 0, ours.map((b: Any) => `"${String(b.card_quote).slice(0, 60)}"`).join(", "));
  const notation = texts.filter((x) => /×\s*10|10\^|\^-?\d|\de-\d|Λ|λ/.test(String(x)));
  add("plain numbers (no scientific notation or symbols)", notation.length === 0, notation.slice(0, 2).join(" | ").slice(0, 120));
  // the scene carries the story: used in at least 3 beats (counter: 2)
  const used = st.beats.filter((b: Any) => scene === "map" ? !!b.place : scene === "board" ? b.board_mode !== "none" && b.rows.length >= 2 : scene === "timeline" ? b.focus_year > 0 : !!b.card_value).length;
  const quick = length === "quick", need = scene === "counter" ? 1 : 2;
  add("the scene carries the story", used >= need, `${scene} used in ${used} of ${st.beats.length} beats (needs ${need})`);
  // the length the judge chose: a quick hit is 2 or 3 beats, a full story 3 or 4 (Dec 28: shorter)
  const [lo, hi] = quick ? [2, 3] : [3, 4];
  if (quick) { const ids = new Set(st.beats.map((b: Any) => Number(b.post_id))); add("a quick hit is one event from one post", ids.size === 1, ids.size === 1 ? "" : `beats use ${ids.size} posts`); }
  // Parallax's own visuals: each card has its data (a ripple only on a post with crossovers), at most 2, never two in a row
  const vis = st.beats.map((b: Any) => ["problems", "weeks", "ripple"].includes(b.card));
  const noData = st.beats.filter((b: Any) => (b.card === "problems" && !(b.visual && visuals.problems)) || (b.card === "weeks" && !visuals.weeks) || (b.card === "ripple" && !visuals.ripples?.[b.post_id]));
  const twice = vis.some((x: boolean, i: number) => x && vis[i + 1]), many = vis.filter(Boolean).length > 2;
  add("visual cards have their data", noData.length === 0 && !twice && !many, [noData.length ? `${noData.map((b: Any) => b.card).join(", ")} without data` : "", twice ? "two visual cards in a row" : "", many ? "more than 2 visual cards" : ""].filter(Boolean).join("; "));
  if (archive) { const news = st.beats.flatMap((b: Any, i: number) => [...`${b.headline} ${b.line}`.matchAll(/\b(just|today|this week|yesterday|breaking|latest|newly)\b/gi)].map((m) => `beat ${i + 1}: "${m[0]}"`));
    add("an archive story doesn't read as news", news.length === 0, news.slice(0, 3).join(", "));
    // keep the verdict's time qualifiers: a dated finding ("no landing by 2020") never becomes a present-tense
    // absolute ("no one has returned yet") unless the verdict itself says so
    const V = archive.toLowerCase(), ABS = /\b(yet|still|ever|never|to date|so far|no one has|nobody has|has not been|have not been|remains? un\w+)\b/gi;
    const wider = st.beats.flatMap((b: Any, i: number) => [...`${b.headline} ${b.line}`.replace(/still not met|partly kept/gi, "").matchAll(ABS)].map((m) => m[0]).filter((w) => !V.includes(w.toLowerCase())).map((w) => `beat ${i + 1}: "${w}"`));
    add("an archive story keeps the verdict's time qualifiers", wider.length === 0, wider.slice(0, 3).join(", "));
    // the last beat (Now) says what the verdict says about today, close to word for word
    const words = (x: string) => (x.toLowerCase().match(/[a-z0-9]{4,}/g) || []), last = st.beats[st.beats.length - 1];
    const lw = words(`${last?.line ?? ""}`), best = Math.max(0, ...archive.split(/(?<=[.!?])\s+/).map((sent) => { const sw = new Set(words(sent)); return lw.length ? lw.filter((w) => sw.has(w)).length / lw.length : 0; }));
    add("the Now beat follows the verdict", best >= 0.6, `${Math.round(best * 100)}% of its words come from one verdict sentence (needs 60%)`); }
  add("the length fits", st.beats.length >= lo && st.beats.length <= hi, `${st.beats.length} beats for a ${quick ? "quick hit (2-3)" : "full story (3-4)"}`);
  // nothing blank on screen: a map, board or timeline stays on screen between beats, but a counter beat
  // needs its own number or a card with content (a text card needs its body)
  const shows = (b: Any) => scene !== "counter" || !!b.card_value || ["problems", "weeks", "ripple"].includes(b.card) || (b.card === "stat" && !!b.card_value) || (b.card === "bars" && b.bars.length > 0) || (b.card === "quote" && !!b.card_quote) || (b.card === "text" && !!b.card_label) || b.card === "photo";
  const blank = st.beats.filter((b: Any) => !shows(b));
  add("every beat shows something", blank.length === 0, blank.map((b: Any) => `${b.date} ${b.kicker}`).join(", ").slice(0, 120));
  // a card shows what its own sentence says: at least one of its numbers appears in the beat's text
  const mismatch = st.beats.filter((b: Any) => { if (["problems", "weeks", "ripple"].includes(b.card)) return false;
    // Dec 28 (shorter stories): the card carries the number and the line need not repeat it; the card's numbers
    // must then come from the beat's own post and its sources
    const own = perPost[String(b.post_id)]; if (own !== undefined) { const have = new Set(nums(own).map((x) => String(parseFloat(x)))); const cn = [...nums(b.card_value), ...(b.bars || []).flatMap((x: Any) => [String(x.value), ...nums(x.note)])].map((x) => String(parseFloat(x))); return cn.length > 0 && !cn.every((x) => have.has(x) || smallOk(b.card_value, x, own)); }
    // a bars card shows only what its sentence says: every bar's value is in the headline or line
    if (b.card === "bars" && b.bars?.length) { const tn = new Set(nums(`${b.headline} ${b.line}`).map((x) => String(parseFloat(x)))); return !b.bars.every((x: Any) => tn.has(String(parseFloat(String(x.value))))); } const cn = [...nums(b.card_value), ...b.bars.flatMap((x: Any) => [String(x.value), ...nums(x.note)])].map((x) => String(parseFloat(x))); if (!cn.length || b.card === "none") return false; const tn = new Set(nums(`${b.headline} ${b.line}`).map((x) => String(parseFloat(x)))); return !cn.some((x) => tn.has(x)); });
  // a number keeps its qualifier from the brief (up to, on average, median...) wherever it appears, headlines included
  const lost = quals.flatMap((qn) => st.beats.flatMap((b: Any, i: number) => [["headline", b.headline], ["line", b.line], ["card", `${b.card_value} ${b.card_label}`]].filter(([, t]) => hasNum(String(t), qn.value) && !qualNear(String(t), qn.value, qn.q)).map(([k]) => `beat ${i + 1} ${k}: "${qn.q} ${qn.value}"`)));
  add("numbers keep their qualifier", lost.length === 0, lost.slice(0, 3).join(", "));
  // Dec 28 (the Manager): "still not met", "no one has yet", "not yet"... is a claim about today. It needs a source
  // dated within about six months (the material lists each source with its year), or the line drops it.
  const NOWABS = /\b(still (?:not|un\w+|no)|not yet|(?:has|have) yet to|no (?:one|\w+) (?:has|have) (?:yet|ever)|nobody has|none (?:has|have) yet|has never|have never|remains? un\w+|to date|so far)\b/i;
  const recentYear = new Date(Date.now() - 183 * DAY).getUTCFullYear(), srcYears = [...evidence.matchAll(/, (\d{4})\) for post #\d+:/g)].map((m) => +m[1]);
  const nowClaims = srcYears.some((y) => y >= recentYear) ? [] : [st.title, ...st.beats.flatMap((b: Any) => [b.headline, b.line, b.card_title, b.card_label, b.card_quote]), ...st.watch.flatMap((w: Any) => [w.bold, w.text])].filter((t) => NOWABS.test(String(t || ""))).map((t) => `"${String(t).replace(/\[\[|\]\]|\*\*/g, "").slice(0, 60)}"`);
  add("claims about today have a recent source", nowClaims.length === 0, nowClaims.length ? `no source from ${recentYear} or later for ${nowClaims.slice(0, 2).join(", ")}: drop the claim` : "");
  // Dec 28 (the Manager, story 35): "never flew", "never happened", "nothing since" needs a source dated after the
  // deadline (the material says "due YYYY"); otherwise say what the sources show (ended, replaced, cancelled in YEAR)
  const NEVER = /\b(never (?:flew|happened|launched|took place|got off the ground|came)|nothing (?:since|came of it|flew))\b/i;
  const dues = [...evidence.matchAll(/\bdue (\d{4})\b/g)].map((m) => +m[1]), dueYear = dues.length ? Math.max(...dues) : recentYear - 1;
  const neverClaims = srcYears.some((y) => y > dueYear) ? [] : [st.title, ...st.beats.flatMap((b: Any) => [b.headline, b.line, b.card_title, b.card_label, b.card_quote]), ...st.watch.flatMap((w: Any) => [w.bold, w.text])].filter((t) => NEVER.test(String(t || ""))).map((t) => `"${String(t).replace(/\[\[|\]\]|\*\*/g, "").slice(0, 60)}"`);
  add("\"never\" claims have a source after the deadline", neverClaims.length === 0, neverClaims.length ? `no source dated after ${dueYear} for ${neverClaims.slice(0, 2).join(", ")}: say what the sources show (ended, replaced, cancelled in YEAR)` : "");
  // a beat never repeats another beat's quote or line
  const norm = (t: string) => String(t || "").toLowerCase().replace(/\[\[|\]\]|\*\*|[^a-z0-9 ]/g, "").replace(/\s+/g, " ").trim();
  const said = st.beats.map((b: Any) => [norm(b.line), norm(b.card_quote)]);
  const repeats = st.beats.map((b: Any, i: number) => [i, [norm(b.line), norm(b.card_quote)].filter((x) => x.length > 12 && said.some((o: string[], k: number) => k !== i && o.includes(x)) )]).filter(([, r]: Any) => r.length).map(([i]: Any) => `beat ${i + 1}`);
  add("no beat repeats another beat's quote or line", repeats.length === 0, repeats.join(", "));
  // Dec 28 (the Manager): a lone bar from a counted group (note "20/22") says how many in its title
  // ("Of 22 hand-picked samples, missing both genes"), or 91% reads as a share of everyone
  const noBase = st.beats.map((b: Any, i: number) => [b, i + 1]).filter(([b]: Any) => { if (b.card !== "bars" || (b.bars || []).length !== 1) return false; const m = String(b.bars[0].note || "").match(/(\d[\d,]*)\s*(?:\/|of)\s*(\d[\d,]*)/); return !!m && !nums(b.card_title).includes(m[2].replace(/,/g, "")); });
  add("a lone bar names its sample", noBase.length === 0, noBase.map(([b, n]: Any) => `beat ${n}: say "of ${String(b.bars[0].note).split(/\/|of/).pop()!.trim()} …" in the card title`).join(", "));
  add("each card matches its beat", mismatch.length === 0, mismatch.map((b: Any) => b.date).join(", "));
  // Dec 29 (story 46): the weeks card shows how much news the goal had; it never sits under a beat with a number of
  // its own (beat 3 said "91,800 by the 2060s" over "Posts in the last 12 weeks")
  const offCard = st.beats.map((b: Any, i: number) => [b, i + 1]).filter(([b]: Any) => b.card === "weeks" && nums(`${b.headline} ${b.line}`).some((x) => !/^(19|20)\d\d$/.test(x) && parseFloat(x.replace(/,/g, "")) > 12));
  add("each card relates to its line", offCard.length === 0, offCard.map(([b, n]: Any) => `beat ${n}: the weeks card shows news activity, not "${String(b.headline).replace(/\[\[|\]\]/g, "").slice(0, 50)}"`).join(", "));
  // Dec 30 (QA, story 48): a label compares only as the material does; "lithium with more silver" glossed a lab
  // code (Li20Ag) the abstract never explains
  const cmpLabels = st.beats.flatMap((b: Any, i: number) => [b.card_title, b.card_label, b.board_title, ...(b.bars || []).map((x: Any) => x.label), ...(b.rows || []).flatMap((x: Any) => [x.name, x.sub])].map((v) => [i + 1, String(v || "")])).flatMap(([n, v]: Any) => [...v.toLowerCase().matchAll(/\b(more|less|fewer|higher|lower|stronger|weaker|bigger|smaller|better|worse|some|most|least)\s+([a-z][a-z-]+)/g)].map((m) => [n, m[0]])).filter(([, ph]: Any) => !evidence.toLowerCase().includes(ph));
  add("labels compare only as the material does", cmpLabels.length === 0, cmpLabels.slice(0, 3).map(([n, ph]: Any) => `beat ${n}: "${ph}"`).join(", "));
  // "new study": the beat's own source must be from the last six months
  const staleNew = st.beats.map((b: Any, i: number) => [b, i + 1]).filter(([b]: Any) => NEWSTUDY.test(`${b.kicker ?? ""} ${b.headline} ${b.line} ${b.card_title} ${b.card_label}`.replace(/\[\[|\]\]|\*\*/g, "")) && !srcRecent(posts.find((x: Any) => Number(x.id) === Number(b.post_id)), evidence));
  add("\"new\" studies have a recent source", staleNew.length === 0, staleNew.map(([b, n]: Any) => `beat ${n}: "${String(`${b.kicker ?? ""} ${b.headline} ${b.line} ${b.card_title} ${b.card_label}`.replace(/\[\[|\]\]|\*\*/g, "").match(NEWSTUDY)?.[0])}" (the source is older than six months: say its year)`).join(", "));
  // Dec 30 (story 51): a share keeps its base: when the material says "N% of X", the beat says "of" with it
  const bases = new Map([...evidence.matchAll(/(\d[\d.,]*)\s*%\s+of\s+(?:the\s+)?([A-Za-z][\w-]*)/g)].map((m) => [String(parseFloat(m[1].replace(/,/g, ""))), m[2]]));
  const pct = (v: string) => new RegExp(`${v.replace(".", "\\.")}\\s*%\\s+(of|among|for)\\b`, "i");
  const noBaseShare = st.beats.map((b: Any, i: number) => [b, i + 1]).flatMap(([b, n]: Any) => { const clean = (t: unknown) => String(t || "").replace(/\[\[|\]\]|\*\*/g, "");
    const inText = [b.headline, b.line].map(clean).flatMap((t) => [...t.matchAll(/(\d[\d.,]*)\s*%/g)].map((m) => [String(parseFloat(m[1].replace(/,/g, ""))), t]));
    const inCard = [...clean(b.card_value).matchAll(/(\d[\d.,]*)\s*%/g)].map((m) => [String(parseFloat(m[1].replace(/,/g, ""))), `${clean(b.card_value)} ${clean(b.card_label)}`, clean(b.card_label), clean(b.card_title)]);
    return [...inText.filter(([v, t]) => bases.has(v) && !pct(v).test(t)), ...inCard.filter(([v, t, l, ti]) => bases.has(v) && !pct(v).test(t) && !/^(of|among)\b/i.test(l) && !/\b(of|among)\b/i.test(ti))].map(([v]) => `beat ${n}: ${v}% of ${bases.get(v)}`); });
  add("a share says what it is a share of", noBaseShare.length === 0, [...new Set(noBaseShare)].slice(0, 3).join(", "));
  // Dec 31: at least 3 posts, each a week or more old (an archive arc is one promise, and old by nature)
  const usedPosts = new Set(st.beats.map((b: Any) => Number(b.post_id)).filter(Boolean));
  add("a story ties together at least 3 posts", !!archive || usedPosts.size >= MIN_POSTS, `${usedPosts.size} post(s)`);
  const young = archive ? [] : posts.filter((p: Any) => usedPosts.has(Number(p.id)) && Date.parse(p.created_at) > Date.now() - MIN_AGE_DAYS * DAY);
  add("posts are at least a week old", young.length === 0, young.map((p: Any) => `post #${p.id} (${dayLabel(p.created_at)})`).join(", "));
  const paid = [st.title, ...st.beats.flatMap((b: Any) => [b.kicker, b.headline, b.line, b.card_title, b.card_value, b.card_label, b.card_quote, b.board_title, ...(b.bars || []).map((x: Any) => x.label), ...(b.rows || []).flatMap((x: Any) => [x.name, x.sub])]), ...(st.watch || []).flatMap((w: Any) => [w.bold, w.text])].map((t) => String(t || "").replace(/\[\[|\]\]|\*\*/g, "")).filter((t) => MONEY.test(t));
  add("no costs or funding (a Plus extra)", paid.length === 0, paid.slice(0, 2).map((t) => `"${t.match(MONEY)?.[0]}" in "${t.slice(0, 50)}"`).join(", "));
  const ripple = st.beats.filter((b: Any) => b.card === "ripple");
  add("no crossovers (a Plus extra)", ripple.length === 0, ripple.length ? `${ripple.length} ripple card(s)` : "");
  const glitched = st.beats.filter((b: Any) => b.card_quote && GLITCH.test(String(b.card_quote)));
  add("quotes have no text glitches", glitched.length === 0, glitched.map((b: Any) => `"${String(b.card_quote).slice(0, 60)}"`).join(", "));
  // model or scenario results: worded as an estimate up front, never "saves lives"
  const modelled = MODELLED.test(posts.map((p: Any) => `${p.headline ?? ""} ${p.body ?? ""}`).join(" ")) || MODEL_ABS.test(Object.values(perPost || {}).join(" ")); // the posts, not the abstracts: many papers mention simulations
  const top = [st.title, ...st.beats.flatMap((b: Any) => [b.headline, b.line, b.card_title, b.card_label])].map((x) => String(x || "").replace(/\[\[|\]\]|\*\*/g, ""));
  const saves = modelled ? top.filter((x) => SAVES.test(x)) : [];
  const first = `${st.title} ${st.beats[0]?.headline ?? ""} ${st.beats[0]?.line ?? ""} ${st.beats[0]?.card_title ?? ""}`;
  add("model results are worded as estimates", !modelled || (saves.length === 0 && /\b(models?|modell?ed|estimat\w*|simulat\w*|projected|scenarios?)\b/i.test(first)), saves.length ? `"${saves[0].slice(0, 60)}": say what the model estimates (e.g. "a model estimates 40,600 fewer early deaths")` : "say \"a model estimates\" in the title or the first beat");
  // plain words: lab codes (kelch13, R561H-K189T, pfhrp2, distance-5) and lab terms, at most 3 in the whole story
  const jargon = [...new Set([...st.beats.map((b: Any) => b.line), ...(st.watch || []).map((w: Any) => w.text)].flatMap((x) => labTerms(String(x))))];
  add("plain words (at most 2 lab terms in the lines)", jargon.length <= 2, jargon.slice(0, 6).join(", "));
  const loud = labels(st).flatMap((x) => strictTerms(x.v).filter((t) => !(x.k.endsWith("card_label") && /^CO(2|₂)$/.test(t))).map((t) => `${x.k}: ${t}`));
  add("no lab terms in headlines or labels", loud.length === 0, loud.slice(0, 4).join(" | ").slice(0, 160));
  // headlines and labels add no claims of their own: "and counting", "so far", "still", "record", "first"...
  // only when the material says it too
  const ev = evidence.toLowerCase();
  const claims = labels(st).flatMap((x) => [...String(x.v).toLowerCase().matchAll(CLAIMS)].map((m) => m[0]).filter((w) => !ev.includes(w) && !(/ (bar|row) \d/.test(x.k) && ["first", "only", "still"].includes(w))).map((w) => `${x.k}: "${w}"`));
  add("labels add no claims", claims.length === 0, claims.slice(0, 4).join(" | ").slice(0, 160));
  // every beat changes what you see: the scene moves (a new place, board, year or number) or a different
  // kind of card shows; a counter never shows two number cards in a row
  const state = (b: Any) => scene === "map" ? b.place || "*wide" : scene === "board" ? `${b.board_mode}|${(b.rows || []).map((r: Any) => `${r.name}=${r.value}`).join(",")}` : scene === "timeline" ? String(b.focus_year || "") : "";
  const card = (b: Any) => `${b.card}|${b.card_value}|${b.card_quote}|${(b.bars || []).map((x: Any) => x.value).join(",")}`;
  const still = st.beats.slice(1).map((b: Any, i: number) => [st.beats[i], b, i + 2]).filter(([a, b]: Any) => (state(a) === state(b) && (a.card === b.card || card(a) === card(b))) || (scene === "counter" && a.card === "stat" && b.card === "stat"));
  add("every beat changes the scene", still.length === 0, still.map(([a, b, n]: Any) => `beat ${n} repeats beat ${n - 1} (${b.card})`).join(", ").slice(0, 160));
  const words = (b: Any) => `${b.headline} ${b.line} ${b.card_title} ${b.card_value} ${b.card_label} ${b.card_quote}`.replace(/\[\[|\]\]|\*\*/g, "").split(/\s+/).filter(Boolean).length;
  const long = st.beats.filter((b: Any) => b.headline.replace(/\[\[|\]\]/g, "").length > 60 || b.line.replace(/\*\*/g, "").length > 90 || words(b) > 30);
  const longWatch = [...st.watch.filter((w: Any) => `${w.bold} ${w.text}`.length > 90), ...st.tracker.filter((x: Any) => x.label.length > 12)];
  add("text fits", long.length === 0 && longWatch.length === 0 && st.watch.length <= 2, long.length || longWatch.length ? `${long.length} beat(s), ${longWatch.length} watch item(s) too long` : `${st.beats.length} beats, ${st.watch.length} watch items`);
  return out;
}

// After the reader's rewrite: trim what grew too long, then keep the rewrite only if no hard check fails.
// Returns the new checks, or null after putting the beats back as they were.
export function guardRewrite(st: Any, before: string, recheck: () => Any[]) {
  let c = recheck();
  if (c.some((x: Any) => !x.ok && x.check === "text fits")) { trimLong(st); c = recheck(); }
  if (c.every((x: Any) => x.ok)) return c;
  st.beats = JSON.parse(before); return null;
}
// qualifiers: the brief's word, or one meaning the same, must come just before the number
const QGROUPS = [["up to", "at the earliest", "as much as", "as many as", "at most"], ["on average", "average", "typical", "typically"], ["median"], ["about", "around", "roughly", "nearly", "almost", "some"], ["more than", "over", "at least"], ["less than", "under", "fewer than"]];
// Dec 30 (story 47): "under", "over" and "some" count only alone in a part of the unit or leading it; "under an
// optimistic assumption, 54.4%" is a condition ("under 54.4%" would say less than 54.4%), "children under 5" an age
const LOOSE = new Set(["under", "over", "some"]);
export function qualOf(unit: string) { const u = String(unit).toLowerCase(); const parts = u.split(/[(),;]/).map((x) => x.trim()); return QGROUPS.flat().find((w) => LOOSE.has(w) ? parts.some((x) => x === w) || new RegExp(`^${w} (?!(a|an|the|this|these|current|optimistic|\\d)\\b)`).test(u) : new RegExp(`\\b${w}\\b`).test(u)) ?? ""; }
export function qualNear(text: string, value: string, q: string) {
  const g = QGROUPS.find((x) => x.includes(q)) ?? [q], t = String(text).toLowerCase().replace(/\[\[|\]\]|\*\*/g, ""), v = String(parseFloat(String(value).replace(/,/g, "")));
  for (const m of t.matchAll(/\d[\d,]*(?:\.\d+)?/g)) if (String(parseFloat(m[0].replace(/,/g, ""))) === v) { const pre = t.slice(Math.max(0, m.index! - 22), m.index!); if (g.includes("at least") && t[m.index! + m[0].length] === "+") continue; /* "20+" says "at least 20" */ if (!g.some((w) => pre.includes(w))) return false; }
  return true;
}
// A preprint is said to be one, in code: the first beat that uses a post whose source is a preprint gets
// "not yet peer-reviewed" in its kicker (shown on screen above the headline).
const PREPRINT = /medrxiv|biorxiv|arxiv|ssrn|research ?square|preprints\.org|chemrxiv|\bpreprint/i;
// Dec 28 (the owner): the source chip names the source the beat's claim comes from. Among the beat's own post's
// sources, the one whose title and abstract share the most of the beat's numbers and words wins; a tie keeps the
// post's first source. A reviewer's beat.source_idx is kept when it names one of the post's sources.
export function pickSources(st: Any, srcs: Any[], abs: string[]) {
  const toks = (t: string) => new Set((String(t).replace(/\[\[|\]\]|\*\*/g, "").match(/\d[\d,.]*\d|\d|[A-Za-z][A-Za-z-]{3,}/g) || []).map((x) => x.toLowerCase().replace(/,/g, "")).filter((x) => !STOPW.has(x)));
  // indexes are into the story's own source list (what the player shows); abstracts are found by url
  const list: Any[] = st.sources?.length ? st.sources : srcs, absOf = (x: Any) => abs[srcs.findIndex((y: Any) => y.url === x.url)] || "";
  for (const b of st.beats || []) {
    const own = list.map((x, i) => [x, i]).filter(([x]: Any) => Number(x.post_id) === Number(b.post_id));
    if (Number.isInteger(b.source_idx) && own.some(([, i]: Any) => i === b.source_idx)) continue;
    // the archive's promise beat keeps the promise's own source (the post's first)
    delete b.source_idx; if (own.length < 2 || String(b.date).trim() === "From the archive") continue;
    const want = toks(`${b.headline} ${b.line} ${b.card_title} ${b.card_value} ${b.card_label} ${b.card_quote}`);
    // a shared number counts three times a shared word
    const score = own.map(([x, i]: Any) => { const have = toks(`${x.title} ${absOf(x)}`); return [[...want].filter((w) => have.has(w)).reduce((t, w) => t + (/^\d/.test(w) ? 3 : 1), 0), i]; });
    const best = score.reduce((a: Any, c: Any) => (c[0] > a[0] ? c : a));
    if (best[1] !== own[0][1] && best[0] > score[0][0]) b.source_idx = best[1];
  }
}
const STOPW = new Set(["that", "this", "with", "from", "were", "have", "than", "they", "their", "into", "about", "after", "before", "more", "most", "only", "over", "some", "such", "when", "which", "while", "would", "could", "years", "year", "what", "been", "will", "also"]);
export function labelPreprints(st: Any, srcs: Any[]) {
  const pre = new Set(srcs.filter((x) => PREPRINT.test(`${x.venue ?? ""} ${x.url ?? ""} ${x.title ?? ""}`)).map((x) => Number(x.post_id))), seen = new Set<number>();
  for (const b of st.beats ?? []) { const id = Number(b.post_id); if (pre.has(id) && !seen.has(id)) { seen.add(id); if (!/peer-review/i.test(b.kicker)) b.kicker = b.kicker ? `${b.kicker} · not yet peer-reviewed` : "not yet peer-reviewed"; } }
  return seen.size;
}
// each post's own text and the abstracts of its sources: a card's numbers must come from its beat's post
export function postTexts(posts: Any[], srcs: Any[], abs: (string | null)[]) {
  return Object.fromEntries(posts.map((p: Any) => [String(p.id), `${p.headline ?? ""} ${p.body ?? ""} ${srcs.map((x, i) => (Number(x.post_id) === Number(p.id) ? abs[i] ?? "" : "")).join(" ")}`]));
}
const plainLen = (t: string) => String(t).replace(/\[\[|\]\]|\*\*/g, "").length;
// The last resort for a line still too long: drop its last sentence(s) while another sentence remains, so
// nothing is reworded; the caller keeps it only if every check still passes.
export function trimLong(st: Any) {
  let n = 0;
  for (const b of st.beats ?? []) {
    if (plainLen(b.line) > 90) { const parts = String(b.line).split(/(?<=[.!?])\s+/); while (parts.length > 1 && plainLen(parts.join(" ")) > 90) parts.pop(); if (parts.join(" ") !== b.line) { b.line = parts.join(" "); n++; } }
    // Dec 29 (story 37): a beat over 30 words with a quote card keeps the quote's first clause (still word for word)
    const words = () => `${b.headline} ${b.line} ${b.card_title} ${b.card_value} ${b.card_label} ${b.card_quote}`.replace(/\[\[|\]\]|\*\*/g, "").split(/\s+/).filter(Boolean).length;
    if (words() > 30) { const parts = String(b.line).split(/(?<=[.!?])\s+/); while (parts.length > 1 && words() > 30) { parts.pop(); b.line = parts.join(" "); n++; } }
    // Dec 30 (story 53): a 21-word quote with no clause to cut; the quote card carries the beat, so the short line goes
    if (b.card === "quote" && b.card_quote && words() > 30 && words() - String(b.line).split(/\s+/).filter(Boolean).length <= 30) { b.line = ""; n++; }
    if (b.card_quote && words() > 30) { const m = String(b.card_quote).match(/^(.+?)[:;,]\s/); if (m && m[1].split(/\s+/).length >= 5) { b.card_quote = m[1]; n++; } }
  }
  return n;
}
// The lines the one-time retry rewrites: too long, or with lab terms that aren't explained.
export function retryItems(st: Any, quals: Any[] = []) {
  // Dec 28: a beat over 30 words (the card counts) gets its card title and line shortened, each by its share of the excess
  const wordsOf = (b: Any) => `${b.headline} ${b.line} ${b.card_title} ${b.card_value} ${b.card_label} ${b.card_quote}`.replace(/\[\[|\]\]|\*\*/g, "").split(/\s+/).filter(Boolean).length;
  const wc = (t: unknown) => String(t || "").replace(/\[\[|\]\]|\*\*/g, "").split(/\s+/).filter(Boolean).length;
  const wordy = st.beats.flatMap((b: Any, i: number) => { const over = wordsOf(b) - 30; if (over <= 0) return [];
    const out: Any[] = [], tw = wc(b.card_title), lw = wc(b.card_label);
    let rest = over + 1; // one spare word, so a rewrite that lands one word long still fits
    if (tw > 5) { const cut = Math.min(rest, tw - 3); out.push({ k: `beat ${i} card_title`, max: Math.max(18, b.card_title.length - 6 * cut - 2), w: tw - cut, v: b.card_title }); rest -= cut; }
    if (rest > 0 && lw > 4 && (b.card_value || b.card === "text")) { const cut = Math.min(rest, lw - 3); out.push({ k: `beat ${i} card_label`, max: Math.max(16, b.card_label.length - 6 * cut - 2), w: lw - cut, v: b.card_label }); rest -= cut; }
    if (rest > 0) { const ln = String(b.line).replace(/\*\*/g, "").length, w = wc(b.line); out.push({ k: `beat ${i} line`, max: Math.max(30, ln - 6 * rest - 4), w: Math.max(5, w - rest), v: b.line }); }
    return out; });
  const all = [
      ...st.beats.flatMap((b: Any, i: number) => [b.headline.replace(/\[\[|\]\]/g, "").length > 60 || labTerms(b.headline).length > 0 ? { k: `beat ${i} headline`, max: 55, v: b.headline } : null, b.line.replace(/\*\*/g, "").length > 90 || labTerms(b.line).length > 0 || NOTATION.test(b.line) ? { k: `beat ${i} line`, max: 85, v: b.line } : null]),
      ...st.watch.map((w: Any, i: number) => (`${w.bold} ${w.text}`.length > 90 || labTerms(w.text).length > 0 ? { k: `watch ${i}`, max: 65, v: w.text } : null)),
      ...st.tracker.map((x: Any, i: number) => (x.label.length > 12 ? { k: `tracker ${i}`, max: 10, v: x.label } : null)),
      ...st.beats.flatMap((b: Any, i: number) => (quals || []).filter((qn: Any) => hasNum(b.headline, qn.value) && !qualNear(b.headline, qn.value, qn.q)).map((qn: Any) => ({ k: `beat ${i} headline`, max: 70, v: `${b.headline} [also say ${qn.q} before ${qn.value}]` }))),
      ...st.beats.flatMap((b: Any, i: number) => (quals || []).filter((qn: Any) => hasNum(b.line, qn.value) && !qualNear(b.line, qn.value, qn.q)).map((qn: Any) => ({ k: `beat ${i} line`, max: 85, v: `${b.line} [also say ${qn.q} before ${qn.value}]` }))),
      ...st.beats.flatMap((b: Any, i: number) => (quals || []).filter((qn: Any) => hasNum(`${b.card_value} ${b.card_label}`, qn.value) && !qualNear(`${b.card_value} ${b.card_label}`, qn.value, qn.q)).map((qn: Any) => ({ k: `beat ${i} card_label`, max: 40, v: `${b.card_label || ""} [start with "${qn.q} ${qn.value}"]`.trim() }))),
      // (Dec 29: no more "the line gets the card's number": the card carries the number, and that item mangled lines)
      ...labels(st).filter((x) => !x.k.startsWith("tracker") && (strictTerms(x.v).length || (x.v.toLowerCase().match(CLAIMS) || []).length || NOTATION.test(x.v)) && !(x.k.endsWith("headline") && labTerms(x.v).length)).map((x) => ({ k: x.k, max: x.max, v: x.v })),
    ...wordy,
  ].filter(Boolean) as { k: string; max: number; w?: number; v: string }[];
  // one item per text, with the tightest limit
  const by = new Map<string, { k: string; max: number; w?: number; v: string }>(); for (const x of all) { const o = by.get(x.k); if (!o || x.max < o.max) by.set(x.k, o ? { ...x, w: x.w ?? o.w, v: o.v.length > x.v.length ? o.v : x.v } : x); else if (x.w && !o.w) o.w = x.w; }
  return [...by.values()];
}

async function sign(id: number) {
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(ADMIN), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const mac = new Uint8Array(await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(`scene-review:${id}`)));
  return [...mac].map((b) => b.toString(16).padStart(2, "0")).join("").slice(0, 32);
}
function same(a: string, b: string) { if (a.length !== b.length) return false; let d = 0; for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i); return d === 0; }
const esc = (s: unknown) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]!));

// Dec 31 (the owner): with SCENES_AUTO=1 the owner gets no story emails. A story the render gate never reached waits
// in pending for the Manager's daily review (QA's source check, then approval); only the explicit {"action":"notify"}
// still sends one.
export async function notify(made: Any[], force = false) {
  if (AUTO && !force) return;
  if (!RESEND || !TO || !made.length) return;
  const rows = await Promise.all(made.map(async (m) => `<li style="margin:0 0 10px"><b>@${esc(m.handle)}</b>: ${esc(m.title)}<br><a href="${SITE}#/review-story/${m.id}/${await sign(m.id)}">Open and approve or reject</a></li>`));
  await fetch("https://api.resend.com/emails", {
    method: "POST", headers: { Authorization: `Bearer ${RESEND}`, "Content-Type": "application/json" },
    body: JSON.stringify({ from: FROM, to: [TO], subject: made.length === 1 ? `New story for @${made[0].handle}. Approve?` : `${made.length} new stories. Approve?`, html: `<div style="font:15px/1.5 -apple-system,Segoe UI,sans-serif;color:#0B1220"><p>New update stories passed the checks and are waiting for you. Each stays hidden until you approve it on its page.</p><ul style="padding-left:18px">${rows.join("")}</ul><p style="font-size:12px;color:#687084">Anyone with these links can approve or reject, so don’t forward this email.</p></div>` }),
  }).catch(() => {});
}

// One goal: trigger, judge, writer, checks, save. Returns a summary line.
async function makeFor(g: Any, force = false, retry = false, hold = false, dry = false, arc: Any = null, ref: Any = null) {
  const since = new Date(Date.now() - (WINDOW_DAYS + MIN_AGE_DAYS) * DAY).toISOString(), aged = new Date(Date.now() - MIN_AGE_DAYS * DAY).toISOString();
  const [posts, recent, fails] = await Promise.all([
    db(`posts?goal_id=eq.${g.id}&kind=neq.mapped&created_at=gte.${since}&created_at=lte.${aged}&select=id,kind,node_key,headline,body,sources,media,meta,created_at&order=created_at.desc&limit=12`),
    db(`goal_stories?goal_id=eq.${g.id}&status=in.(pending,live)&created_at=gte.${new Date(Date.now() - LIFE_DAYS * DAY).toISOString()}&select=id&limit=1`),
    db(`goal_stories?goal_id=eq.${g.id}&status=eq.failed&created_at=gte.${new Date(Date.now() - DAY).toISOString()}&select=id`),
  ]);
  // a dry run ({"dry":true}) writes nothing: no check time, no story; it returns the story it would save
  const dbg: Any = {}; // dry runs also return what the judge and the planner decided
  const mark = (result: string) => dry ? Promise.resolve({ slug: g.slug, result, ...dbg }) : db("goal_story_checks?on_conflict=goal_id", { method: "POST", prefer: "resolution=merge-duplicates,return=minimal", body: { goal_id: g.id, checked_at: new Date().toISOString(), result } }).then(() => ({ slug: g.slug, result }));
  if (!force && recent.length && !arc && !ref) return mark("has a story this week");
  // Two failed tries in a day are enough: stop and report instead of paying for more ({"retry": true} overrides).
  if (!retry && fails.length >= 2) return mark(`stopped after ${fails.length} failed tries today`);
  const why = arc ? ["archive"] : ref ? ["refresh"] : triggers(posts);
  // no trigger: the judge may still pick one strong post as a spotlight (a quick hit), while slots remain today
  const noTrig = !why.length;
  if (!arc && !ref && posts.length < MIN_POSTS) return mark(`not now: fewer than ${MIN_POSTS} posts a week or more old`);
  if (noTrig && (!posts.length || (await spotlightsLeft()) <= 0)) return mark("no trigger");
  if (noTrig) why.push("none (only a spotlight is possible: one strong, well-sourced post)");
  // the recent mix of lengths, so quick hits and full stories come out about half and half over time
  const mixRows = (await db(`goal_stories?status=in.(pending,live)&created_at=gte.${new Date(Date.now() - 14 * DAY).toISOString()}&select=len:spec->>length`).catch(() => [])) as Any[];
  const nQuick = mixRows.filter((x: Any) => x.len === "quick").length, nFull = mixRows.length - nQuick;
  const mix = `\nRECENT MIX (14 days): ${nQuick} quick, ${nFull} full. Aim for about half of each over time: when the material fits both, pick the one that is behind (${nQuick < nFull ? "quick" : nFull < nQuick ? "full" : "either"}). Never stretch one fact into a full story or squeeze a race or a promise into a quick hit.`;
  const list = posts.map((p: Any) => `#${p.id} · ${dayLabel(p.created_at)} · ${p.kind}${p.meta?.made_year ? ` (promise made ${p.meta.made_year}, due ${p.meta.due_year})` : ""}\n${p.headline}\n${p.body ?? ""}`).join("\n\n");
  // an archive story skips the judge: one past promise, told as a quick hit, with where it stands now
  // a refresh ({"refresh": id}) retells a story from its own posts, trigger and scene, under today's rules
  const j = ref ? { worthy: true, trigger: ref.trigger, scene: ref.scene, length: ref.length, post_ids: ref.posts.map((p: Any) => p.id), reason: `Refresh of story ${ref.id} to today's standards: the same posts and facts. Its thread: "${ref.title}"`, spotlight_post_id: 0 } as z.infer<typeof Judge> : arc ? { worthy: true, trigger: "promise", scene: "timeline", length: "quick", post_ids: [arc.post.id], reason: `From the archive: promised in ${arc.promise.made_year}, due ${arc.promise.due_year}, now ${PSTATUS[arc.promise.status] ?? arc.promise.status}` } as z.infer<typeof Judge> : (await claude.beta.messages.stream({ model: MODEL, max_tokens: 1500, output_config: { effort: "low", format: betaZodOutputFormat(Judge) },
    system: "You decide whether a goal on Parallax has an update story right now. Be strict: most weeks don't. A story needs an event worth telling now, tension, and something to watch next.",
    messages: [{ role: "user", content: `GOAL: ${g.name} (@${g.handle})\nTRIGGERS FOUND: ${why.join("; ")}${mix}\n\nLAST ${WINDOW_DAYS} DAYS OF POSTS:\n${list}` }] }).finalMessage().then(track)).parsed_output as z.infer<typeof Judge> | null;
  if (j && noTrig) j.worthy = false; // without a trigger only the spotlight path can make a story (no spotlights since Dec 31)
  // Dec 31: a story ties together at least 3 posts, as a full story (a quick hit is one post); archive arcs excepted
  if (j && !arc && !ref && j.worthy && new Set((j.post_ids || []).map(Number)).size < MIN_POSTS) { j.worthy = false; j.reason = `fewer than ${MIN_POSTS} posts tie together (${j.reason})`; }
  if (j && !arc && j.worthy) j.length = "full";
  if (dry && j) dbg.judge = { worthy: j.worthy, trigger: j.trigger, scene: j.scene, length: j.length, post_ids: j.post_ids, reason: j.reason, spotlight_post_id: j.spotlight_post_id };
  // a spotlight: the judge's strongest single post becomes a quick hit (at most SPOTLIGHT_PER_DAY a day, all checks apply)
  let spot = false;
  if (j && !j.worthy && j.spotlight_post_id && posts.some((p: Any) => Number(p.id) === Number(j.spotlight_post_id))) {
    if ((await spotlightsLeft()) > 0) { spot = true; Object.assign(j, { worthy: true, length: "quick", trigger: "milestone", post_ids: [Number(j.spotlight_post_id)], reason: `Spotlight: ${j.reason}` }); }
  }
  if (!j || !j.worthy) return mark(`judge: not now${j?.reason ? ` (${j.reason.slice(0, 120)})` : ""}`);
  let chosen: Any[] = ref ? ref.posts : arc ? [arc.post] : j.post_ids.map((id) => posts.find((p: Any) => p.id === id)).filter(Boolean).slice(0, 5);
  if (!chosen.length) return mark("judge picked no known posts");
  let srcs: Any[] = chosen.flatMap((p: Any) => (p.sources || []).slice(0, 3).map((s: Any) => ({ ...s, post_id: p.id }))).slice(0, 8);
  if (arc) srcs = [...srcs, ...(arc.promise.verdict_sources || []).slice(0, 4).map((s: Any) => ({ ...s, post_id: arc.post.id }))].filter((x, i, a) => a.findIndex((y) => y.url === x.url) === i).slice(0, 6);
  let abs: string[] = await Promise.all(srcs.map((s: Any) => abstract(s.url)));
  let material = buildMaterial(chosen, srcs, abs);
  // a spotlight must be well sourced: its paper's abstract is found, so every number is checked against the paper itself
  if (spot && !abs.some(Boolean)) return mark("spotlight: not now (no abstract found for its source)");
  const plan = (await claude.beta.messages.stream({ model: MODEL, max_tokens: 2000, output_config: { effort: "low", format: betaZodOutputFormat(Plan) },
    system: "You plan how a short update story could be shown. Use ONLY the material; snippets must be copied exactly. A board compares rivals on ONE measure; if the material has no such comparison, leave its rows empty." + (arc ? " This is a past promise. Plan every view the material supports: a timeline (the promise year and the deadline); a counter (the one number that tells how it turned out, e.g. the year it was met, or what was delivered against what was promised); a board with two rows on one measure, 'Promised' and 'Delivered', only when the material gives both numbers." : ""),
    messages: [{ role: "user", content: `PLACES list: ${Object.keys(PLACES).join(", ")}\n\nMATERIAL:\n${material}` }] }).finalMessage().then(track)).parsed_output as PlanT | null;
  if (!plan) return mark("planner returned nothing");
  // scene variety: the last 2 stories site-wide (queued or live) and this goal's own last live story (refreshes keep theirs)
  const [lastLive, lastMine] = ref ? [[], []] : await Promise.all([
    lastTwo(),
    db(`goal_stories?goal_id=eq.${g.id}&status=eq.live&ends_at=gt.${new Date().toISOString()}&select=scene&order=starts_at.desc.nullslast&limit=1`).catch(() => []),
  ]) as Any[][];
  const later = [...new Set([...lastLive, ...lastMine].map((x: Any) => x.scene).filter(Boolean))] as string[];
  const banned = lastLive.length === 2 && lastLive[0].scene === lastLive[1].scene ? [lastLive[0].scene] : [];
  if (dry) Object.assign(dbg, { later, banned });
  const picked = pickScene(arc ? "" : j.scene, plan, material, j.length, later, banned);
  if (dry) Object.assign(dbg, { plan, tried: picked.tried });
  if (!picked.scene) return mark(`not now: no scene fits (${picked.tried.join("; ").slice(0, 160)})`);
  if (picked.length !== j.length) { picked.tried.push(`full story became a quick hit`); j.length = picked.length as "quick" | "full"; }
  let scene = picked.scene;
  // one storyline: a board or map story is told from the posts its rows or places come from, not padded
  // with other threads; when that is a single post, it is a quick hit on that scene
  const own = new Set((scene === "board" ? plan.board.rows : scene === "map" ? plan.map.places : []).map((x: Any) => Number(x.post_id)));
  const mine = chosen.filter((p: Any) => own.has(Number(p.id)));
  if (mine.length && mine.length < chosen.length) {
    const keep = srcs.map((x: Any, i: number) => [x, abs[i]] as const).filter(([x]) => own.has(Number(x.post_id)));
    chosen = mine; srcs = keep.map(([x]) => x); abs = keep.map(([, a]) => a); material = buildMaterial(chosen, srcs, abs);
    picked.tried.push(`kept the ${scene}'s own posts: ${mine.map((p: Any) => p.id).join(", ")}`);
  }
  if (mine.length === 1 && j.length === "full") { j.length = "quick"; picked.tried.push(`one post carries the ${scene}: a quick hit`); }
  if (j.length === "quick") {
    // a quick hit is ONE event from ONE post: the post with the striking number (else the judge's lead post),
    // told from that post and its own sources only; if its scene doesn't hold on that post alone, not now
    const lead = (mine.length === 1 ? mine[0] : null) ?? chosen.find((p: Any) => Number(p.id) === Number(plan.counter?.post_id)) ?? chosen[0];
    const keep = srcs.map((x: Any, i: number) => [x, abs[i]] as const).filter(([x]) => Number(x.post_id) === Number(lead.id));
    chosen = [lead]; srcs = keep.map(([x]) => x); abs = keep.map(([, a]) => a); material = buildMaterial(chosen, srcs, abs);
    const again = pickScene(scene, plan, material, "quick");
    if (dry) Object.assign(dbg, { quick_post: lead.id, quick_tried: again.tried });
    if (!again.scene) return mark(`not now: no single strong event for a quick hit (${again.tried.join("; ").slice(0, 140)})`);
    scene = again.scene;
  }
  const brief = (await claude.beta.messages.stream({ model: MODEL, max_tokens: 2500, output_config: { effort: "low", format: betaZodOutputFormat(Brief) },
    system: "You translate research material into a plain brief for a 14-year-old who has never seen this site. Everyday words only. Copy every number exactly as written and add none; give each its unit and, where it helps, a sense of scale in words built only from the material's numbers. Replace each technical term with plain words, or list it under drop; explain any name the story may need in 3 to 5 words. Never add a fact.",
    messages: [{ role: "user", content: `GOAL: ${g.name}\nTHE POSTS TO BRIEF: ${chosen.map((p: Any) => `#${p.id}`).join(", ")}\n\nMATERIAL:\n${material}` }] }).finalMessage().then(track)).parsed_output as Any;
  if (!brief?.posts?.length) return mark("brief returned nothing");
  const briefDropped = checkBrief(brief, material), plain = briefText(brief, chosen);
  const quals = (brief.posts || []).flatMap((p: Any) => (p.numbers || []).map((n: Any) => ({ value: n.value, q: qualOf(n.unit) })).filter((x: Any) => x.q && nums(x.value).length === 1));
  if (dry) Object.assign(dbg, { brief: plain, brief_dropped: briefDropped });
  const visuals = await loadVisuals(g, chosen).catch(() => ({} as Any));
  const photos = chosen.filter((p: Any) => p.media?.url && !p.media.none && !IS_VIDEO.test(p.media.url) && (p.media.score ?? 0) >= 7).map((p: Any) => `#${p.id}: ${p.media.shot ?? "photo"}, ${p.media.credit ?? ""}`);
  const others = (await db(`goal_stories?status=in.(pending,live)&goal_id=neq.${g.id}&created_at=gte.${new Date(Date.now() - WINDOW_DAYS * DAY).toISOString()}&select=scene,created_at,spec&order=created_at.desc&limit=3`).catch(() => [])) as Any[];
  const lastOpen = others[0] ? opening(others[0].spec) : "", lastAccent = others[0]?.spec?.beats?.[0]?.color ?? "";
  const mustNot = others.length && (j.length !== "quick" || (others[1] && opening(others[1].spec) === opening(others[0].spec))) ? opening(others[0].spec) : "";
  const variety = (mustNot ? `\nOPENER: this story must NOT open with a ${mustNot} (the latest stories did); open with another kind of first card.` : "") + (others.length ? `\nRECENT STORIES ON OTHER GOALS (this one must feel like the same series but clearly different): ${others.map((x: Any) => `"${x.spec?.title}" (${x.scene}, opens with ${opening(x.spec)})`).join("; ")}. Open with a different first card than "${lastOpen}", and don't reuse their title pattern or story shape.` : "");
  const prompt = `GOAL: ${g.name} (@${g.handle})\nTRIGGER: ${j.trigger}\nLENGTH: ${j.length === "quick" ? "QUICK HIT: exactly 2 or 3 beats, about 10 to 15 seconds, all about the ONE event in the material: what happened (with its striking number), why it matters, what's next. A concrete title naming the event. 1 or 2 watch items" : "FULL: 3 or 4 beats, one per point"}\nSCENE: ${scene}\nSCENE PLAN (checked against the material; follow it): ${planText(scene, plan)}\nWHY NOW: ${j.reason}\nPHOTOS: ${photos.join("; ") || "none"}${scene === "map" ? `\nPLACES (map scene, use only these names): ${Object.keys(PLACES).join(", ")}` : ""}${arc ? `\nARCHIVE STORY (not news): this promise was made in ${arc.promise.made_year} and due in ${arc.promise.due_year}. Write exactly 3 beats: 1) what was promised, by whom, for when; 2) the deadline and what happened; 3) where it stands now, from WHERE IT STANDS NOW and its sources (Parallax's verdict: ${PSTATUS[arc.promise.status] ?? arc.promise.status}). Never write it as fresh news: no 'just', 'today', 'this week' or 'latest'. Keep every time qualifier the verdict uses ('by 2020', 'as of 2025', 'no landing so far'): never turn a dated finding into a present-tense absolute ('yet', 'still', 'ever', 'never', 'no one has') unless the verdict itself says it that way. Beat 3's line is the verdict's own sentence about where things stand now, close to word for word.` : ""}\nVISUALS (Parallax's own data, optional cards; at most 2 in a story, never two in a row, and only where they add to the beat):\n${visualsText(visuals, chosen)}${variety}\n\nPLAIN BRIEF (write ONLY from this; every fact and number in it is checked against the sources; use no fact, name or number that is not in it):\n${plain}`;
  const write = (extra = "") => claude.beta.messages.stream({ model: MODEL, max_tokens: 6000, output_config: { effort: j.length === "quick" ? "low" : "medium", format: betaZodOutputFormat(Story) }, system: SYSTEM,
    messages: [{ role: "user", content: prompt + extra }] }).finalMessage().then(track).then((m: Any) => m.parsed_output as z.infer<typeof Story> | null);
  let st = await write();
  if (!st?.beats?.length) return mark("writer returned nothing");
  let redated = fixDates(st, chosen);
  const vary = (s: Any) => { if (lastAccent && lastAccent !== "red" && lastAccent !== "ink") for (let k = 0; k < 3 && s.beats?.[0]?.color === lastAccent; k++) rotateAccents(s); };
  vary(st);
  const evidence = `${material} ${chosen.map((p: Any) => postDay(p)).join(" ")} ${visualsText(visuals, chosen)}`;
  const perPost = postTexts(chosen, srcs, abs);
  // visual cards: the problem map rings the beat's own problem; a card without its data fails the check
  const fitVisuals = (s: Any) => { for (const b of s.beats || []) if (["problems", "weeks", "ripple"].includes(b.card)) { b.card_value = ""; b.bars = []; } for (const b of s.beats || []) if (b.card === "problems") { const p = chosen.find((x: Any) => Number(x.id) === Number(b.post_id)); b.visual = p?.node_key && visuals.problems?.items?.[p.node_key] ? p.node_key : ""; } };
  fitVisuals(st); plainChem(st); dropGlitchQuotes(st);
  let checks = checkStory(st, chosen, evidence, scene, j.length, visuals, arc ? String(arc.promise.verdict ?? "") : false, quals, perPost);
  // one structural retry: when the scene doesn't carry the story or a card doesn't match its beat,
  // the writer gets the failed checks and rewrites the whole story once
  // a full story opens differently from the latest story; a quick hit (often a number) only when the last two both opened that way
  const prevOpen = others[1] ? opening(others[1].spec) : "";
  const openCheck = () => { const o = opening(st); if (lastOpen && o === lastOpen && (j.length !== "quick" || o === prevOpen)) checks.push({ check: "opens differently from the latest story", ok: false, note: j.length === "quick" ? `the last two stories also open with ${o}` : `both open with ${lastOpen}` }); };
  openCheck();
  const STRUCT = new Set(["a story ties together at least 3 posts", "no costs or funding (a Plus extra)", "no crossovers (a Plus extra)", "\"new\" studies have a recent source", "a share says what it is a share of", "labels compare only as the material does", "quotes come from a source, not the post", "each card relates to its line", "model results are worded as estimates", "the scene carries the story", "opens differently from the latest story", "every beat shows something", "the length fits", "every beat changes the scene", "a quick hit is one event from one post", "every number is in the material", "visual cards have their data", "an archive story doesn't read as news", "an archive story keeps the verdict's time qualifiers", "the Now beat follows the verdict"]);
  if (checks.some((c) => !c.ok && STRUCT.has(c.check))) {
    const failed = checks.filter((c) => !c.ok).map((c) => `- ${c.check}${c.note ? ` (${c.note})` : ""}`).join("\n");
    const again = await write(`\n\nYOUR FIRST DRAFT FAILED THESE CHECKS. Rewrite the whole story so it passes them:\n${failed}\nThis is a ${j.length === "quick" ? "QUICK HIT: 2 or 3 beats" : "FULL story: 3 or 4 beats"}. The ${scene} must carry at least ${scene === "counter" ? 1 : 2} beats${scene === "board" ? " (board_mode list or bars, the same measure, 2 or more rows each time)" : scene === "map" ? " (a place each time)" : scene === "timeline" ? " (a focus_year each time)" : ""}. Every card shows a number from its own beat's sentence. Every beat shows something: its scene change or a card with content (a text card needs card_label as its body). Every beat must change what you see: a new place, board, year or number, or a different kind of card than the beat before. No lab terms at all in headlines, card titles, card labels, chart labels or board rows. Remove or replace every number the checks did not find: copy numbers exactly from the material, and never compute new ones (no ratios, differences, sums or rounding).`);
    if (again?.beats?.length) { st = again; redated = fixDates(st, chosen); vary(st); fitVisuals(st); plainChem(st); dropGlitchQuotes(st); checks = checkStory(st, chosen, evidence, scene, j.length, visuals, arc ? String(arc.promise.verdict ?? "") : false, quals, perPost); openCheck(); checks.push({ check: "rewritten for structure", ok: true, note: "" }); }
  }
  const bad = checks.filter((c) => !c.ok);
  const fixable = new Set(["numbers keep their qualifier", "a lone bar names its sample", "claims about today have a recent source", "\"never\" claims have a source after the deadline", "no beat repeats another beat's quote or line", "each card matches its beat", "text fits", "plain words (at most 2 lab terms in the lines)", "no lab terms in headlines or labels", "labels add no claims", "plain numbers (no scientific notation or symbols)"]);
  if (bad.length && bad.every((c) => fixable.has(c.check))) {
    // one cheap retry: rewrite only the lines that are too long or use lab terms, keeping every fact and number
    const items = retryItems(st, quals);
    if (items.length) {
      const Short = z.object({ items: z.array(z.object({ k: z.string(), v: z.string() })) });
      const fix = (await claude.beta.messages.stream({ model: MODEL, max_tokens: 1200, output_config: { effort: "low", format: betaZodOutputFormat(Short) },
        system: "Rewrite each text within its character limit, in plain words a 14-year-old understands: replace every lab code and term (gene names, mutation codes, code names like 4.8.8, code distances, gate and code types, technical measures) with a few plain words saying what it is or does, or leave it out. Headlines, titles and labels must have no lab terms at all, and add no claim the facts don't make (no 'and counting', 'so far', 'still', 'record', 'first' unless the text itself says so). Keep every fact and every number exactly; keep [[brackets]] and **stars** markup. Return the same keys.",
        messages: [{ role: "user", content: items.map((x) => { const n = plainLen(x.v); return `${x.k} (max ${x.max} characters${x.w ? ` and at most ${x.w} words` : ""}; now ${n}${n > x.max ? `, cut at least ${n - x.max + 5}` : ""}): ${x.v}`; }).join("\n") }] }).finalMessage().then(track)).parsed_output as z.infer<typeof Short> | null;
      const L = new Map(labels(st).map((l) => [l.k, l]));
      for (const x of fix?.items ?? []) {
        if (L.has(x.k) && !/^(beat \d+ (headline|line)|watch \d+|tracker \d+)$/.test(x.k)) { L.get(x.k)!.set(x.v); continue; }
        const m = x.k.match(/^(beat|watch|tracker) (\d+)\s*(headline|line)?/); if (!m) continue;
        const i = Number(m[2]);
        if (m[1] === "watch" && st.watch[i]) st.watch[i].text = x.v;
        if (m[1] === "tracker" && st.tracker[i]) st.tracker[i].label = x.v;
        if (m[1] === "beat" && st.beats[i] && (m[3] === "headline" || m[3] === "line")) st.beats[i][m[3]] = x.v.replace(/\s*\[also say[^\]]*\]/g, "");
      }
      checks = checkStory(st, chosen, evidence, scene, j.length, visuals, arc ? String(arc.promise.verdict ?? "") : false, quals, perPost); openCheck();
      checks.push({ check: "rewritten once", ok: true, note: `${items.length} line(s)` });
      if (checks.some((c) => !c.ok && c.check === "text fits")) {
        const before = JSON.stringify(st.beats);
        const trimmed = trimLong(st);
        if (trimmed) { const again = checkStory(st, chosen, evidence, scene, j.length, visuals, arc ? String(arc.promise.verdict ?? "") : false, quals, perPost);
          // kept only if it adds no failing check (a cut sentence never loses a card's number, a date or the verdict's words)
          if (!again.some((c) => !c.ok && !checks.some((d) => !d.ok && d.check === c.check))) { checks = [...again, ...checks.filter((c) => c.check === "rewritten once")]; openCheck(); checks.push({ check: "trimmed to fit", ok: true, note: `${trimmed} line(s) cut at a sentence end` }); }
          else st.beats = JSON.parse(before); }
      }
    }
  }
  // the reader (Dec 28): a smart 14-year-old who has never seen Parallax reads each beat; unclear beats get one
  // rewrite with the reasons, then one more read. Only when the code checks pass, so a failing story costs nothing more.
  if (checks.every((c) => c.ok)) {
    const read = () => claude.beta.messages.stream({ model: MODEL, max_tokens: 1200, output_config: { effort: "low", format: betaZodOutputFormat(Reader) },
      system: READER, messages: [{ role: "user", content: `GOAL: ${g.name}\n\n${st.beats.map((b: Any, i: number) => `BEAT ${i + 1}\n${b.headline.replace(/\[\[|\]\]/g, "")}\n${b.line.replace(/\*\*/g, "")}${b.card_value ? `\n(card: ${b.card_value} ${b.card_label})` : ""}`).join("\n\n")}` }] }).finalMessage().then(track).then((m: Any) => m.parsed_output as z.infer<typeof Reader> | null);
    let r = await read(), rewrote = 0, rewroteNote = "";
    const unclear = (x: typeof r) => (x?.beats ?? []).filter((b) => !b.clear && st.beats[b.beat - 1]);
    for (let round = 0; round < 1 && r && (unclear(r).length || !r.goal_first); round++) { // one rewrite, then one more read
      const todo = unclear(r).map((b) => b.beat - 1); if (!r.goal_first && !todo.includes(0)) todo.unshift(0);
      const before = JSON.stringify(st.beats);
      const keepNow = arc ? st.beats.length - 1 : -1; // an archive story's Now line is the verdict's own words: the rewrite leaves it
      const Short = z.object({ items: z.array(z.object({ k: z.string(), v: z.string() })) });
      const fix = (await claude.beta.messages.stream({ model: MODEL, max_tokens: 1500, output_config: { effort: "low", format: betaZodOutputFormat(Short) },
        system: "Headlines stay under 55 characters and lines under 85, and keep every number they have. Rewrite each beat so a smart 14-year-old who has never seen this site understands it. Keep every fact and every number exactly, and add no number. One idea per beat (move a second idea out or drop it); plain words; name anything unnamed using the material (which telescope, which drug, which country); each number with its unit and a comparison in words built only from the given numbers; never refer to earlier news the reader has not seen. Beat 1 makes clear what the story is about (never 'The goal is…'). Headline under 55 characters, keeping its one [[highlight]]; line under 85, keeping **bold** around numbers. Return keys 'beat N headline' and 'beat N line'.",
        messages: [{ role: "user", content: `GOAL: ${g.name}\nPLAIN BRIEF (the only facts you may use):\n${plain}\n\n${todo.map((i) => `beat ${i + 1} (unclear because: ${i === 0 && !r!.goal_first ? `${r!.why_goal} ` : ""}${r!.beats.find((b) => b.beat === i + 1)?.why ?? ""})\nbeat ${i + 1} headline: ${st.beats[i].headline}\nbeat ${i + 1} line: ${st.beats[i].line}`).join("\n\n")}` }] }).finalMessage().then(track)).parsed_output as z.infer<typeof Short> | null;
      for (const x of fix?.items ?? []) { const m = x.k.match(/^beat (\d+) (headline|line)$/); if (m && st.beats[+m[1] - 1] && !(+m[1] - 1 === keepNow && m[2] === "line")) { (st.beats[+m[1] - 1] as Any)[m[2]] = x.v; rewrote++; } }
      if (!fix?.items?.length) break;
      // the rewrite comes last, after the card and length fixes: keep it only if every hard check still passes
      // (a reworded line that drops a card's number or grows too long is trimmed, else the rewrite is undone)
      const keep = guardRewrite(st, before, () => { const c = checkStory(st, chosen, evidence, scene, j.length, visuals, arc ? String(arc.promise.verdict ?? "") : false, quals, perPost); return c; });
      if (keep) { checks = keep; openCheck(); r = await read(); rewroteNote = "rewritten for clarity"; } else { rewroteNote = "clarity rewrite undone: it broke a hard check"; }
    }
    const still = unclear(r);
    const clear = !!r && !still.length && r.goal_first;
    const notes = !r ? "reader returned nothing" : [still.map((b) => `beat ${b.beat}: ${b.why}`).join("; "), r.goal_first ? "" : `beat 1: ${r.why_goal}`, rewroteNote].filter(Boolean).join(" ");
    checks.push({ check: "a 14-year-old understands every beat (advisory)", ok: true, warn: !clear, note: `${clear ? "" : "WARNING for the reviewer: "}${notes}`.slice(0, 300) } as Any);
  }
  if (redated) checks.push({ check: "dates set from the posts", ok: true, note: `${redated} beat(s) re-dated` });
  checks.unshift({ check: "the scene plan holds", ok: true, note: picked.tried.length ? `${scene} (fallback: ${picked.tried.join('; ')})`.slice(0, 200) : scene });
  const ok = checks.every((c) => c.ok);
  labelPreprints(st, srcs); pickSources(st, srcs, abs);
  if (st.beats[0] && !String(st.beats[0].kicker).startsWith("@")) st.beats[0].kicker = `@${g.handle}${st.beats[0].kicker ? ` · ${st.beats[0].kicker}` : ""}`; // the goal, named where the story starts
  if (arc) { // labelled in code so it is never mistaken for news: the original years, and "From the archive"
    const P = arc.promise, n = st.beats.length;
    st.beats.forEach((b: Any, i: number) => { b.date = i === 0 ? "From the archive" : i === n - 1 ? "Now" : `Due ${P.due_year}`; });
    if (st.beats[0]) st.beats[0].kicker = `promised in ${P.made_year}`;
    if (st.beats[n - 1]) st.beats[n - 1].kicker = PSTATUS[P.status] ?? P.status;
  }
  const used = new Set(st.beats.map((b: Any) => b.card)), keep: Any = {};
  if (used.has("problems")) keep.problems = visuals.problems; if (used.has("weeks")) keep.weeks = visuals.weeks;
  if (used.has("ripple")) keep.ripples = Object.fromEntries(st.beats.filter((b: Any) => b.card === "ripple").map((b: Any) => [b.post_id, visuals.ripples?.[b.post_id]]));
  const spec = { ...st, visuals: keep, ...(spot ? { spotlight: { post_id: chosen[0]?.id } } : {}), ...(arc ? { archive: { v: TEMPLATE_V, promise_id: arc.promise.id, made_year: arc.promise.made_year, due_year: arc.promise.due_year, status: arc.promise.status, checked_at: arc.promise.checked_at } } : {}), goal: { slug: g.slug, handle: g.handle, name: g.name }, trigger: j.trigger, scene, length: j.length,
    posts: chosen.map((p: Any) => ({ id: p.id, date: postDay(p), kind: p.kind, media: p.media?.url && !p.media.none && !IS_VIDEO.test(p.media.url) && (p.media.score ?? 0) >= 7 ? { url: p.media.url, credit: p.media.credit, license: p.media.license, focal_y: p.media.focal_y } : null })),
    sources: srcs.map((s: Any) => ({ title: s.title, meta: [s.first_author ? `${String(s.first_author).trim().split(/\s+/).pop()} et al.` : "", s.venue, s.year].filter(Boolean).join(" · "), url: s.url, post_id: s.post_id })) };
  const now = new Date();
  const row = { goal_id: g.id, trigger: j.trigger, scene, spec, post_ids: chosen.map((p: Any) => p.id), checks, cost_usd: Number(spent.toFixed(4)),
    status: !ok ? "failed" : hold ? "draft" : RENDER ? "checking" : AUTO ? "live" : "pending" };
  if (row.status === "live") Object.assign(row, { starts_at: now.toISOString(), ends_at: new Date(now.getTime() + LIFE_DAYS * DAY).toISOString() });
  if (dry) return { slug: g.slug, dry: true, would_be: row.status, scene, length: j.length, cost: row.cost_usd, checks, spec, ...dbg };
  const [saved] = await db("goal_stories", { method: "POST", prefer: "return=representation", body: row });
  await mark(`${row.status}: ${j.trigger}/${scene}`);
  if (row.status === "checking") { const note = await startGate(); if (note) await db(`goal_stories?id=eq.${saved.id}`, { method: "PATCH", prefer: "return=minimal", body: { checks: [...checks, { check: "render gate started", ok: note.startsWith("started") || note.startsWith("already"), note }] } }).catch(() => {}); }
  return { slug: g.slug, handle: g.handle, id: saved.id, status: row.status, title: st.title, trigger: j.trigger, scene, cost: row.cost_usd, failed: checks.filter((c) => !c.ok) };
}

// Pick a past promise for an archive story: resolved (kept, partly kept or still not met) with sources for
// its verdict, on a goal with no story showing or waiting, not used in the last 60 days. Goals whose last
// story is oldest come first, the owner's priority areas before the rest; within that, setbacks and partial
// promises before kept ones.
async function pickArchive(slug?: string, skipIds: Set<number> = new Set()) {
  const [proms, active, used, last, goals] = await Promise.all([
    db("promises?status=in.(broken,partly,kept)&select=id,goal_id,node_key,claim,quote,made_year,due_year,status,verdict,verdict_sources,source,checked_at"),
    db(`goal_stories?or=(status.in.(pending,checking,draft),and(status.eq.live,ends_at.gt.${new Date().toISOString()}))&select=goal_id`),
    db(`goal_stories?created_at=gte.${new Date(Date.now() - ARCHIVE_REPEAT_DAYS * DAY).toISOString()}&select=status,created_at,v:spec->archive->>v,pid:spec->archive->>promise_id`), // a failed story does not use up its promise (within limits)
    db("goal_stories?select=goal_id,created_at&order=created_at.desc&limit=500"),
    db(`goals?status=eq.ready&select=id,slug,handle,name,area${slug ? `&slug=eq.${encodeURIComponent(slug)}` : ""}`),
  ]) as Any[][];
  const busy = new Set(active.map((x) => x.goal_id)), done = new Set([...used.filter((x) => x.status !== "failed").map((x) => Number(x.pid)), ...[...failedOut(used, (x) => [String(x.pid)])].map(Number)].filter(Boolean));
  const lastAt = new Map<number, string>(); for (const x of last) if (!lastAt.has(x.goal_id)) lastAt.set(x.goal_id, x.created_at);
  const gById = new Map(goals.map((x) => [x.id, x]));
  const rank = { broken: 0, partly: 1, kept: 2 } as Record<string, number>, prio = (p: Any) => (PRIORITY_AREAS.includes(gById.get(p.goal_id)?.area) ? 0 : 1);
  const cands = proms.filter((p) => gById.has(p.goal_id) && (slug || !busy.has(p.goal_id)) && !done.has(p.id) && !skipIds.has(Number(p.id)) && (p.verdict_sources || []).length && p.verdict && !MONEY.test(`${p.claim} ${p.verdict}`) && !PRICE_SUBJECT.test(`${p.claim} ${p.quote ?? ""}`))
    .sort((a, b) => prio(a) - prio(b) || String(lastAt.get(a.goal_id) ?? "").localeCompare(String(lastAt.get(b.goal_id) ?? "")) || rank[a.status] - rank[b.status] || Math.random() - .5);
  for (const pr of cands) {
    const posts = await db(`posts?goal_id=eq.${pr.goal_id}&kind=eq.promise&select=id,kind,node_key,headline,body,sources,media,meta,created_at`) as Any[];
    const post = posts.find((x) => x.meta?.paper?.id && x.meta.paper.id === pr.source?.id);
    if (!post) continue;
    // where it stands now, from Parallax's promise check: part of the material, so the writer can only say what it says
    post.body = `${post.body ?? ""}\n\nWHERE IT STANDS NOW (Parallax promise check, ${String(pr.checked_at ?? "").slice(0, 10)}): ${PSTATUS[pr.status] ?? pr.status}. ${pr.verdict}`;
    return { g: gById.get(pr.goal_id), arc: { promise: pr, post } };
  }
  return null;
}
// ---- 7. the cheap archive stream (Jan 1, the owner: "many more stories, really cheap"; stories needn't be news).
// Template-first: each story is built in code from stored, sourced rows (a promise and its verdict, a solved problem
// and its evidence, a dated paper from a problem's evidence). One small-model call writes only the headlines and the
// title; every other word comes from the rows. The usual hard checks run, the variety rule applies, and each story
// is labelled "From the archive" with its real dates. Kinds: promise, solved, thisweek.
const WORD_MODEL = Deno.env.get("SCENES_WORD_MODEL") ?? "claude-haiku-5-5";
const TPL_KINDS = ["promise", "solved", "thisweek"] as const;
const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const lastName = (a: unknown) => String(a ?? "").trim().split(/\s+/).pop() ?? "";
const sentences = (t: string) => String(t ?? "").split(/(?<=[.!?])\s+/).map((x) => x.trim()).filter(Boolean);
const nWords = (t: string) => String(t ?? "").split(/\s+/).filter(Boolean).length;
// QA (Jan 1): a claim is cut to its first clause only when what follows isn't a condition or a limit
export function firstClause(t: string) { const m = String(t).match(/^(.+?)[,;:]\s/); if (!m) return String(t); const rest = String(t).slice(m[0].length); return /^(if|unless|provided|assuming|only|but|except|as long as|so long as|when|once)\b/i.test(rest) ? String(t) : m[1]; }
// a paper whose title hedges ("towards…", "can…", a question) is not used: its line would have to say what it found
export const TENTATIVE = /\b(towards?|can|could|may|might)\b|\?/i;
// a paper's own title as its line, in quotes, when it fits the screen and has at most 2 lab terms; else "" (written)
// a title that states or hypes a result (a number, a banned word, a finding verb) is never quoted as the line: the subject is written instead
const FINDING = /\b(reduces?|reduced|improves?|improved|increases?|increased|decreases?|decreased|prevents?|prevented|cures?|cured|reverses?|reversed|enables?|enabled|shows?|showed|reveals?|revealed|demonstrates?|demonstrated|boosts?|boosted|cuts?|bounds?|bounded|limits?|limited)\b/i;
// a theory term as the subject ("Linear criterion for an upper bound on the BCS critical temperature", #84) needs plain words
export const THEORY = /\b(criterion|criteria|theorems?|lemmas?|conjectures?|(?<!(?:upper|lower) )bounds?|inequalit(?:y|ies))\b/i; // "an upper bound on" is plain enough (QA's #84 title)
export const titleStates = (t: string) => /[0-9%]/.test(t) || ARCHIVE_BANNED.test(t) || FINDING.test(t) || THEORY.test(t);
export const titleLine = (t: unknown) => { const raw = String(t ?? "").trim().replace(/\.$/, ""), q = `“${raw}”`; return !titleStates(raw) && plainLen(q) <= 90 && labTerms(q).length <= 2 ? q : ""; };
// a failed story's material gets another try, but not if it failed in the last 7 days or twice in the last 60 (no endless retries).
// Only failures from this template version count: material that failed on the earlier, fixed templates gets one fresh try.
export const TEMPLATE_V = 2;
export function failedOut(past: Any[], key: (x: Any) => string[]) {
  const n = new Map<string, number>(), recent = new Set<string>(), wk = Date.now() - 7 * DAY;
  for (const x of past) if (x.status === "failed" && Number(x.v ?? x.spec?.archive?.v ?? 0) >= TEMPLATE_V) for (const k of key(x)) { n.set(k, (n.get(k) || 0) + 1); if (new Date(x.created_at).getTime() >= wk) recent.add(k); }
  return new Set([...n].filter(([k, c]) => c >= 2 || recent.has(k)).map(([k]) => k));
}
const STATUS_WORD: Record<string, string> = { solved: "solved", in_progress: "moving", blocked: "blocked", open: "open" };
const Words = z.object({ title: z.string(), headlines: z.array(z.string()), lines: z.array(z.string()) });
// What the wording model sees: the facts of each beat, and which line (if any) it may write.
const WORDING = `You write the headlines of a short story from Parallax's archive, in plain words a 14-year-old understands.
For each beat you get its facts. Write:
- title: a statement (never a question) of what the whole story is about, within the LIMITS given.
- headlines: one per beat, at most 55 characters, with the key 2-4 words in [[double brackets]].
- lines: one per beat. If the beat says "LINE: keep", return its line exactly. If it says "LINE: write", write one sentence of at most 90 characters that says only what the facts say, reusing their own words (a shortened verdict keeps most of its words).
- A percentage keeps what it is a share of ("50-100% of Australia's electricity"), as the facts say it.
A line about a paper says what the paper was about, never what it found, showed or proved.
Rules: use only words and numbers that appear in the facts; never add a number; never compute a difference or a gap; no lab terms or codes; never "new", "recent", "latest", "just", "today", "this week", "breakthrough", "record", "first"; past tense for the past.`;

// the one wording call, swappable in tests
// Jan 1 (rerun of 6): 700 tokens cut an answer mid-string ("Unterminated string in JSON"), and a parse failure threw
const WORD_FALLBACK = Deno.env.get("SCENES_WORD_FALLBACK") ?? MODEL;
export const TPL = { word: async (content: string, model = WORD_MODEL) => { try { return (await claude.beta.messages.stream({ model, max_tokens: 1500, output_config: { effort: "low", format: betaZodOutputFormat(Words) },
  system: WORDING, messages: [{ role: "user", content }] }).finalMessage().then(track)).parsed_output as z.infer<typeof Words> | null; } catch { return null; } } };
// known lab terms said in plain words before the wording call (add more as QA finds them); plainChem does CO2
export const PLAIN_TERMS: [RegExp, string][] = [[/\bAPOE4\b/g, "a gene variant linked to Alzheimer's"], [/\bAPOE\b/g, "a gene linked to Alzheimer's"]];
const plainTerms = (t: string) => PLAIN_TERMS.reduce((x, [re, w]) => x.replace(re, w), String(t ?? ""));
type Tpl = { kind: string; g: Any; st: Any; srcs: Any[]; verdict: string; facts: string[]; write: boolean[]; scene: string; ref: Any };

// the last 2 stories in the queue, for the variety rule: stories waiting to go live (draft, pending, checking; newest first) come
// after the live ones, so a batch approved at once can't put 3 of one scene in a row (Jan 2: #62, #81, #82, #83 were all counters)
// A held draft counts only while fresh (48 h): one left unreviewed must not block its goal or skew the variety rule for good (QA).
const QUEUED = () => `or=(status.in.(pending,checking),and(status.eq.draft,created_at.gt.${new Date(Date.now() - 48 * 3600e3).toISOString()}))`;
async function lastTwo(): Promise<Any[]> {
  const [queued, live] = await Promise.all([
    db(`goal_stories?${QUEUED()}&select=scene&order=created_at.desc&limit=2`).catch(() => []),
    db(`goal_stories?status=eq.live&ends_at=gt.${new Date().toISOString()}&select=scene&order=starts_at.desc.nullslast&limit=2`).catch(() => []),
  ]) as Any[][];
  return [...queued, ...live].slice(0, 2);
}
// goals with a live story, or one waiting to go live: archive stories skip them (one story per goal at a time)
async function busyGoals() {
  const [q, live] = await Promise.all([
    db(`goal_stories?${QUEUED()}&select=goal_id`).catch(() => []),
    db(`goal_stories?status=eq.live&ends_at=gt.${new Date().toISOString()}&select=goal_id`).catch(() => []),
  ]) as Any[][];
  return new Set([...q, ...live].map((x) => Number(x.goal_id)));
}
async function pickTemplate(kind: string, goals: Any[], used: Set<string>): Promise<Tpl | null> {
  const ready = new Map(goals.map((g) => [Number(g.id), g]));
  const now = new Date(), year = now.getUTCFullYear();
  if (kind === "promise") {
    const pick = await pickArchive(undefined, new Set([...used].filter((x) => x.startsWith("promise:")).map((x) => Number(x.slice(8)))));
    if (!pick || !ready.has(Number(pick.g.id))) return null;
    const P = pick.arc.promise, post = pick.arc.post, vs = sentences(P.verdict);
    const srcs = [P.source, ...(P.verdict_sources || []).slice(0, 4)].filter((s: Any) => s?.url).map((s: Any) => ({ ...s, post_id: 0 })).filter((x: Any, i: number, a: Any[]) => a.findIndex((y: Any) => y.url === x.url) === i).slice(0, 5);
    const quoteFits = P.quote && nWords(P.quote) <= 20;
    // a long claim keeps its first clause on the card (the rest is Parallax's own summary of the same promise)
    const claim = nWords(P.claim) > 16 ? firstClause(P.claim) : String(P.claim);
    const due = Number(P.due_year), made = Number(P.made_year);
    const nowYear = Math.max(due, ...[...String(P.verdict).matchAll(/\b(19|20)\d\d\b/g)].map((m) => Number(m[0])).filter((y) => y <= year));
    const beats = [
      { date: "From the archive", kicker: `promised in ${made}`, card: quoteFits ? "quote" : "text", card_quote: quoteFits ? P.quote : "", card_by: quoteFits ? `${lastName(P.source?.first_author) || "Source"}, ${made}` : "", card_title: quoteFits ? "" : "The promise", card_label: quoteFits ? "" : claim, line: "", focus_year: made, source_idx: 0 },
      { date: `Due ${due}`, kicker: "the deadline", card: "none", line: vs[0] ?? "", focus_year: due },
      { date: "Now", kicker: PSTATUS[P.status] ?? P.status, card: "text", card_title: "Where it stands", card_label: PSTATUS[P.status] ?? P.status, line: vs[1] ?? vs[0] ?? "", focus_year: nowYear },
    ];
    const st = { scene: "timeline", length: "quick", title: "", beats, watch: [], tracker: [], timeline: { start: made, end: nowYear, deadline: due, promise_year: made, deadline_label: `Due ${due}` }, archive: { v: TEMPLATE_V, kind: "promise", promise_id: P.id, made_year: made, due_year: due, status: P.status, checked_at: P.checked_at } };
    const facts = [`The promise, made in ${made}: ${P.claim}${quoteFits ? ` Quote: "${P.quote}"` : ""}`, `By the deadline, ${due}: ${vs[0] ?? ""}`, `Where it stands now (${PSTATUS[P.status] ?? P.status}): ${vs[1] ?? vs[0] ?? ""}`];
    // a verdict sentence too long for a line goes to the wording model to shorten, in the verdict's own words
    const long = (t: string) => plainLen(t) > 90 || nWords(t) > 16;
    return { kind, g: pick.g, st, srcs, verdict: P.verdict, facts, write: [false, long(beats[1].line), long(beats[2].line)], scene: "timeline", ref: { promise: P, post } };
  }
  if (kind === "solved") {
    const nodes = await db(`nodes?status=eq.solved&select=goal_id,key,plain_title,title,plain_why,why,evidence,independent_sources&order=independent_sources.desc.nullslast&limit=60`) as Any[];
    let n: Any = null, first: Any = null, ev: Any[] = [];
    for (const x of nodes) {
      if (!ready.has(Number(x.goal_id)) || priced(x) || used.has(`solved:${x.goal_id}:${x.key}`) || !(x.plain_why || x.why)) continue;
      const e = [...(x.evidence || [])].filter((p: Any) => p?.url && p?.year).sort((a: Any, b: Any) => Number(a.year) - Number(b.year));
      for (const p of e.filter((q: Any) => !TENTATIVE.test(String(q.title ?? "")) && !/\b(model|modell?ing|simulat\w*|scenarios?)\b/i.test(String(q.title ?? ""))).slice(0, 3)) {
        const a = await abstract(p.url); if (MODEL_ABS.test(a) || MODELLED.test(a)) continue;
        n = x; first = p; ev = e; break;
      }
      if (n) break;
    }
    if (!n) return null;
    const g = ready.get(Number(n.goal_id)), indep = Number(n.independent_sources) > 0, k = indep ? Number(n.independent_sources) : ev.length;
    const srcs = [{ ...first, post_id: 0 }];
    const verdict = `Parallax's map marks this problem solved, with ${k} ${indep ? "independent sources" : "sources on Parallax's map"}.`;
    const beats = [
      { date: "From the archive", kicker: "the problem", card: "problems", visual: n.key, line: n.plain_why || n.why },
      { date: String(first.year), kicker: "early work", card: "text", card_title: `${lastName(first.first_author)} et al., ${first.year}`, card_label: String(first.venue || "").length <= 40 && first.venue ? String(first.venue) : `Published ${first.year}`, line: titleLine(first.title), source_idx: 0 },
      { date: "Now", kicker: "solved", card: "stat", card_value: String(k), card_title: indep ? "independent sources" : "sources", card_label: "on Parallax's map", line: verdict },
    ];
    const st = { scene: "counter", length: "quick", title: "", beats, watch: [], tracker: [], archive: { v: TEMPLATE_V, kind: "solved", node_key: n.key } };
    const facts = [`The problem: ${n.plain_title || n.title}. Why it was hard: ${n.plain_why || n.why}`, `Early work, ${first.year}: a paper titled "${first.title}" by ${lastName(first.first_author)} et al.${first.venue ? ` in ${first.venue}` : ""}. LINE says what the paper was about (its subject), using only words from its title; never what it found, showed or proved.`, `Now: ${verdict}`];
    return { kind, g, st, srcs, verdict, facts, write: [false, !titleLine(first.title), false], scene: "counter", ref: { node: n, paper: first } };
  }
  if (kind === "thisweek") {
    // a paper from a problem's evidence, published (to the day) in this calendar week in an earlier year
    const md = (d: Date) => `${String(d.getUTCMonth() + 1).padStart(2, "0")}-${String(d.getUTCDate()).padStart(2, "0")}`;
    const days = Array.from({ length: 7 }, (_, i) => md(new Date(now.getTime() + (i - 3) * DAY)));
    const nodes = await db(`nodes?select=goal_id,key,plain_title,title,plain_why,why,status,evidence&evidence=not.is.null&limit=2000`) as Any[];
    const ids = [...new Set(nodes.filter((x) => ready.has(Number(x.goal_id)) && !priced(x)).flatMap((x) => (x.evidence || []).map((e: Any) => e?.id).filter(Boolean)))];
    let best: Any = null;
    for (let i = 0; i < ids.length && !best; i += 150) {
      const ps = await db(`papers?id=in.(${ids.slice(i, i + 150).map((x) => `"${x}"`).join(",")})&date_precision=eq.day&select=id,title,venue,url,first_author,published_on,cites&order=cites.desc.nullslast`) as Any[];
      best = ps.find((p) => p.published_on && days.includes(String(p.published_on).slice(5, 10)) && Number(String(p.published_on).slice(0, 4)) < year && !used.has(`thisweek:${p.id}`) && !TENTATIVE.test(String(p.title ?? "")) && !PRICE_SUBJECT.test(String(p.title ?? "")) && !MONEY.test(String(p.title ?? ""))) ?? null;
    }
    if (!best) return null;
    const n = nodes.find((x) => ready.has(Number(x.goal_id)) && !priced(x) && (x.evidence || []).some((e: Any) => e?.id === best.id))!;
    const g = ready.get(Number(n.goal_id)), d = new Date(`${best.published_on}T12:00:00Z`), when = `${MON[d.getUTCMonth()]} ${d.getUTCDate()}, ${d.getUTCFullYear()}`;
    const status = STATUS_WORD[n.status || "open"] ?? n.status, verdict = `On Parallax's map, this problem is ${status}.`;
    const srcs = [{ id: best.id, url: best.url, title: best.title, venue: best.venue, year: d.getUTCFullYear(), first_author: best.first_author, post_id: 0 }];
    const beats = [
      { date: "From the archive", kicker: `published ${when}`, card: "stat", card_value: String(d.getUTCFullYear()), card_title: `${lastName(best.first_author)} et al.`, card_label: String(best.venue || "").length <= 40 ? String(best.venue || "") : "", line: titleLine(best.title), source_idx: 0 },
      { date: "On the map", kicker: "the problem", card: "problems", visual: n.key, line: n.plain_why || n.why },
      { date: "Now", kicker: status, card: "text", card_title: "On Parallax's map", card_label: status, line: verdict },
    ];
    const st = { scene: "counter", length: "quick", title: "", beats, watch: [], tracker: [], archive: { v: TEMPLATE_V, kind: "thisweek", paper_id: best.id, published_on: best.published_on, node_key: n.key } };
    const facts = [`TITLE: the subject of this paper, not the problem below. Published ${when}: a paper titled "${best.title}" by ${lastName(best.first_author)} et al.${best.venue ? ` in ${best.venue}` : ""}. LINE says what the paper was about (its subject), using only words from its title; never what it found, showed or proved.`, `The problem it belongs to: ${n.plain_title || n.title}. Why it is hard: ${n.plain_why || n.why}`, `Now: ${verdict}`];
    return { kind, g, st, srcs, verdict, facts, write: [!titleLine(best.title), false, false], scene: "counter", ref: { paper: best, node: n, year: d.getUTCFullYear() } };
  }
  return null;
}

// What the code can see is wrong in a wording answer: lengths, a question title, words an archive story can't use
// "now" is banned in titles and headlines ("Problem now moving", #84) but allowed in a written line: verdicts use it to date a fact ("NASA now plans ... 2028")
const ARCHIVE_BANNED = /\b(today|still|yet|just|new|newly|latest|recent|this week|yesterday|ever|breakthrough|record|first|breaking|everyone|global|now)\b/i;
// a headline that says an open problem's aim is done ("Capture run by electricity, not heat", #83)
const DONE = /\b(run|runs|powered|driven|achieved|solved|built|works|proven|cured|fixed|done|delivers?|makes?|made)\b/i, AIM = /\b(aims?|goal|needs?|must|would|could|should|hopes?|wants?|seeks?|tries|trying|if)\b|\b(?:aims?|needs?|has|have|is|are) to\b|\bto be\b/i; // no bare "to": "Sensors made to detect quakes" still reads as done (QA)
export function wordingIssues(w: { title: string; headlines: string[]; lines: string[] }, write: boolean[], n: number, titleMax = 60, open = false) {
  const out: string[] = [];
  if (!String(w.title ?? "").trim()) out.push("there is no title: write one");
  if (/\?/.test(w.title) || /^(can|could|may|might|will|is|are|does|do|how|why|what)\b/i.test(w.title.trim())) out.push(`title "${w.title}" is a question: write it as a statement`);
  if (plainLen(w.title) > titleMax) out.push(`title is ${plainLen(w.title)} characters: at most ${titleMax}`);
  const bt = w.title.match(ARCHIVE_BANNED); if (bt) out.push(`title uses "${bt[0]}": an archive story never does`);
  const th = w.title.match(THEORY); if (th) out.push(`title uses the theory term "${th[0]}": say in plain words what the paper is about`);
  const lt = strictTerms(w.title); if (lt.length) out.push(`title uses lab terms (${lt.slice(0, 3).join(", ")}): say what they are in plain words`);
  for (let i = 0; i < n; i++) {
    const h = w.headlines[i] ?? "", l = w.lines[i] ?? "";
    if (!h) out.push(`beat ${i + 1} has no headline`);
    if (plainLen(h) > 55) out.push(`beat ${i + 1} headline is ${plainLen(h)} characters: at most 55`);
    const bh = h.match(ARCHIVE_BANNED); if (bh) out.push(`beat ${i + 1} headline uses "${bh[0]}": an archive story never does`);
    if (/\?/.test(h)) out.push(`beat ${i + 1} headline is a question`);
    if (open && i < n - 1 && DONE.test(h) && !AIM.test(h)) out.push(`beat ${i + 1} headline "${h}" reads as done, but the problem is not solved: write it as the aim ("The aim: ...")`);
    const lh = strictTerms(h); if (lh.length) out.push(`beat ${i + 1} headline uses lab terms (${lh.slice(0, 3).join(", ")}): say what they are in plain words`);
    if (write[i]) { if (plainLen(l) > 90) out.push(`beat ${i + 1} line is ${plainLen(l)} characters: at most 90`); const bl = l.match(ARCHIVE_BANNED); const bl2 = bl && bl[0].toLowerCase() === "now" ? l.replace(/\bnow\b/gi, "").match(ARCHIVE_BANNED) : bl; if (bl2) out.push(`beat ${i + 1} line uses "${bl2[0]}"`); }
  }
  return out;
}
// a thisweek title must be about the paper: at least 2 of its content words come from the paper's title
// (words compared by their first 5 letters, so "removing" and "remove" match); and none of its words may come only
// from the problem's title ("Removing fluoride…" for a paper on fluoride's health effects, QA #74)
const TWORDS = (t: string) => new Set((String(t).toLowerCase().match(/[a-z][a-z-]{3,}/g) || []).filter((w) => !STOPW.has(w) && !["paper", "study", "week", "this"].includes(w)).map((w) => w.slice(0, 5)));
export function aboutPaper(title: string, paperTitle: string, problemTitle = "") { const a = TWORDS(title), b = TWORDS(paperTitle), c = TWORDS(problemTitle); return [...a].filter((w) => b.has(w)).length >= 2 && ![...a].some((w) => c.has(w) && !b.has(w)); }
// a shortened line keeps every qualifier of the original: a line can keep 60% of the words and drop "not" or "in mice" (QA)
const KEEP_Q = ["not", "no", "never", "only", "partly", "without", "except", "mice", "rats", "pilot", "small", "preprint", "estimated", "about", "may", "might", "could", "up to", "at least"];
export function lostQualifiers(line: string, original: string) { const has = (t: string, q: string) => new RegExp(`\\b${q.replace(/ /g, "\\s+")}\\b`, "i").test(t); return KEEP_Q.filter((q) => has(original, q) && !has(line, q)); }
// at least 60% of a shortened line's content words come from the original, and at least 2 do
export function keepsReason(line: string, original: string) { const a = [...TWORDS(line)], b = TWORDS(original); const k = a.filter((w) => b.has(w)).length; return k >= 2 && k / Math.max(1, a.length) >= 0.6; }
// Build, word, check and save one template story. hold=true saves it as a draft (never shown).
export async function makeTemplate(kind: string, hold = false, dry = false, skip: Set<string> = new Set()) {
  spent = 0;
  const goals = await db("goals?status=eq.ready&select=id,slug,handle,name") as Any[];
  const past = await db(`goal_stories?spec->archive=not.is.null&created_at=gte.${new Date(Date.now() - 60 * DAY).toISOString()}&select=goal_id,spec,status,created_at`).catch(() => []) as Any[];
  // a failed story doesn't use up its material: it can be told again once the templates are fixed
  const keys = (x: Any) => { const a = x.spec?.archive || {}; return [`solved:${x.goal_id}:${a.node_key}`, `thisweek:${a.paper_id}`]; };
  const used = new Set([...skip, ...past.filter((x: Any) => x.status !== "failed").flatMap(keys), ...failedOut(past, keys)]);
  // at most one archive story per goal a week (a failed or rejected one doesn't count)
  const weekAgo = new Date(Date.now() - 7 * DAY).toISOString();
  const recentGoals = new Set(past.filter((x: Any) => x.created_at >= weekAgo && !["failed", "rejected"].includes(x.status)).map((x: Any) => Number(x.goal_id)));
  const busy = kind === "promise" ? new Set<number>() : await busyGoals(); // the promise picker already skips these
  const t = await pickTemplate(kind, goals.filter((g) => !recentGoals.has(Number(g.id)) && !busy.has(Number(g.id))), used);
  if (!t) return { kind, result: `archive ${kind}: nothing to tell` };
  const { g, st, srcs } = t;
  // the variety rule, before any AI: a solved or thisweek story (always a counter) waits when the last 2 stories (queued or live) were counters
  const lastLive = await lastTwo() as Any[];
  if (kind !== "promise" && lastLive.length === 2 && lastLive.every((x: Any) => x.scene === "counter")) return { kind, slug: g.slug, result: "not now: the last 2 stories (queued or live) were counters", cost: 0 };
  // the material every check reads: the stored facts and the sources' abstracts
  const abs = await Promise.all(srcs.map((s: Any) => abstract(s.url)));
  // a synthetic post, so the usual checks can read the facts as "the post": dated 30 days back on purpose, so no
  // recency rule treats archive material as this week's news (the beats carry the real dates)
  const post = { id: 0, kind: "archive", created_at: new Date(Date.now() - 30 * DAY).toISOString(), headline: t.facts.join("\n"), body: t.verdict, sources: srcs, meta: t.ref.promise ? { made_year: t.ref.promise.made_year, due_year: t.ref.promise.due_year, quote: t.ref.promise.quote } : {} };
  const material = buildMaterial([post], srcs, abs), evidence = material;
  // a promise quote is shown as a quote only when a source's abstract has it word for word; otherwise the claim, as text
  const b0 = st.beats[0]; if (b0?.card === "quote" && !abs.join(" ").toLowerCase().includes(String(b0.card_quote).toLowerCase().replace(/[“”"]/g, "").trim())) Object.assign(b0, { card: "text", card_quote: "", card_by: "", card_title: "The promise", card_label: nWords(t.ref.promise?.claim ?? "") > 16 ? firstClause(t.ref.promise?.claim ?? "") : (t.ref.promise?.claim ?? "") });
  // the one wording call: headlines and the title; a line only where the beat says "write"
  const orig: string[] = st.beats.map(() => "");
  st.beats.forEach((b: Any, i: number) => { if (!t.write[i] && (plainLen(b.line || "") > 90 || nWords(b.line || "") > 16 || /\b(just|today|this week|yesterday|breaking|latest|newly)\b/i.test(b.line || ""))) t.write[i] = true; });
  // every line being shortened keeps its reason and its qualifiers, promise verdicts included (QA)
  st.beats.forEach((b: Any, i: number) => { if (t.write[i] && String(b.line || "").trim()) orig[i] = b.line; });
  const facts = t.facts.map(plainTerms);
  const prompt = st.beats.map((b: Any, i: number) => `BEAT ${i + 1}\nFACTS: ${facts[i]}\nLINE: ${!t.write[i] ? `keep\n${b.line || "(none)"}` : orig[i] ? `write: this same reason, shorter, keeping what it says and its own words: "${orig[i]}"` : "write"}`).join("\n\n");
  const open = kind === "thisweek" && t.ref.node?.status !== "solved";
  const titleMax = kind === "thisweek" ? 60 - `This week in ${t.ref.year}: `.length : 60;
  const terms = [...new Set(facts.flatMap((f) => strictTerms(f)))];
  const ask = `GOAL: ${g.name} (@${g.handle})\n\n${prompt}\n\nLIMITS: title at most ${titleMax} characters; each headline at most 55; each written line at most 90. Count them.${open ? "\nTHE PROBLEM IS NOT SOLVED: write what it needs as an aim, never as done." : ""}${terms.length ? `\nNEVER WRITE THESE LAB TERMS; say what they are in plain words: ${terms.join(", ")}` : ""}`;
  let w: z.infer<typeof Words> | null = null, left: string[] = [];
  const tries: string[] = [];
  for (const model of [WORD_MODEL, WORD_MODEL, WORD_FALLBACK]) {
    const r = await TPL.word(w && left.length ? `${ask}\n\nYOUR LAST ANSWER BROKE THESE RULES. Fix only these and keep the rest:\n${left.map((x) => `- ${x}`).join("\n")}\nLast answer: ${JSON.stringify(w)}` : ask, model);
    tries.push(`${model}${r ? "" : " (empty)"}`);
    if (!r) continue;
    w = r; left = wordingIssues(w, t.write, st.beats.length, titleMax, open);
    // a shortened reason keeps the reason (the Manager: "Natural fluoride and fertilizer runoff damage bones and harm babies")
    orig.forEach((o, i) => { if (!o) return; const l = w!.lines[i] ?? "";
      if (!keepsReason(l, o)) left.push(`beat ${i + 1} line must keep the reason of "${o}" in its own words`);
      const lost = lostQualifiers(l, o); if (lost.length) left.push(`beat ${i + 1} line drops ${lost.map((q) => `"${q}"`).join(", ")} from "${o}": keep it`); });
    if (kind === "thisweek" && !aboutPaper(w.title, t.ref.paper?.title ?? "", t.ref.node?.plain_title || t.ref.node?.title || "")) left.push(`title "${w.title}" must name the paper's subject, using at least 2 words from its title "${t.ref.paper?.title}" and no words only from the problem "${t.ref.node?.plain_title || t.ref.node?.title}"`);
    if (!left.length) break;
  }
  if (!w) return { kind, slug: g.slug, result: `wording returned nothing (${tries.join(", ")})`, cost: Number(spent.toFixed(4)) };
  const pt = String(t.ref.paper?.title ?? "").replace(/\.$/, "");
  if (kind === "thisweek" && left.length && left.every((x) => x.startsWith("title")) && pt && plainLen(pt) <= titleMax && !strictTerms(pt).length && !titleStates(pt) && !/\?/.test(pt) && !/^(can|could|may|might|will|is|are|does|do|how|why|what)\b/i.test(pt)) { w = { ...w, title: pt }; left = []; tries.push("paper's own title"); }
  st.beats.forEach((b: Any, i: number) => { b.headline = w!.headlines[i] ?? ""; if (t.write[i]) b.line = w!.lines[i] ?? ""; b.post_id = 0; b.color = ["red", "a1", "a2"][i] ?? "a1"; for (const k of ["bars", "rows", "tracker_on"]) b[k] = b[k] ?? []; b.board_mode = "none";
    // every text field set, even empty: the word count reads a missing one as the word "undefined" (story 67)
    for (const k of ["headline", "line", "kicker", "card_title", "card_value", "card_label", "card_quote", "card_by", "place", "board_title"]) b[k] = b[k] ?? ""; });
  st.title = kind === "thisweek" ? `This week in ${t.ref.year}: ${w.title}`.slice(0, 70) : w.title;
  if (st.beats[0]) st.beats[0].kicker = `@${g.handle} · ${st.beats[0].kicker}`;
  plainChem(st); // "CO2" becomes "carbon dioxide" in the title, headlines and lines (story 65)
  const visuals = st.beats.some((b: Any) => b.card === "problems") ? await loadVisuals(g, [{ node_key: (t.ref.node || {}).key }]) : {};
  // the variety rule (no scene three times in a row): a promise arc is told as a counter after 2 live timelines
  if (kind === "promise" && lastLive.length === 2 && lastLive.every((x: Any) => x.scene === "timeline")) {
    st.scene = "counter"; const P = t.ref.promise; Object.assign(st.beats[0], st.beats[0].card === "quote" ? {} : { card: "stat", card_value: String(P.made_year), card_title: "Promised in", card_label: `for ${P.due_year}`, card_quote: "" });
    st.beats[1].card = "text"; st.beats[1].card_title = "The deadline"; st.beats[1].card_label = `Due ${P.due_year}`; Object.assign(st.beats[2], { card: "stat", card_value: String(st.beats[2].focus_year), card_title: "Where it stands", card_label: PSTATUS[P.status] ?? P.status });
  }
  // the Now beat says what Parallax's own map or promise check says: its chip is that, not a paper (QA, Jan 1)
  const nowB = st.beats[st.beats.length - 1];
  if (kind === "promise") { if (srcs.length > 1) nowB.source_idx = 1; }
  else { srcs.push({ title: `Parallax map: ${g.name}`, venue: "Parallax", url: `${SITE}#/g/${encodeURIComponent(g.slug)}`, post_id: 0, parallax: true }); abs.push(""); nowB.source_idx = srcs.length - 1; }
  labelPreprints(st, srcs); pickSources(st, srcs, abs);
  let checks = checkStory(st, [post], evidence, st.scene, "quick", visuals, t.verdict, [], postTexts([post], srcs, abs));
  if (checks.some((c) => !c.ok && c.check === "text fits") && trimLong(st)) checks = checkStory(st, [post], evidence, st.scene, "quick", visuals, t.verdict, [], postTexts([post], srcs, abs));
  if (left.length) checks.push({ check: "archive wording", ok: false, note: left.slice(0, 4).join("; ").slice(0, 300) });
  checks.push({ check: "built from the archive template", ok: true, note: `${kind}; wording: ${tries.join(", ")}` });
  const ok = checks.every((c) => c.ok);
  const keep: Any = {}; if (st.beats.some((b: Any) => b.card === "problems") && visuals.problems) keep.problems = visuals.problems;
  const spec = { ...st, visuals: keep, goal: { slug: g.slug, handle: g.handle, name: g.name }, posts: [{ id: 0, date: "From the archive", kind: "archive", media: null }],
    sources: srcs.map((s: Any) => ({ title: s.title, meta: s.parallax ? "Parallax map" : [s.first_author ? `${lastName(s.first_author)} et al.` : "", s.venue, s.year].filter(Boolean).join(" · "), url: s.url, post_id: 0 })) };
  const now = new Date();
  const row: Any = { goal_id: g.id, trigger: "archive", scene: st.scene, spec, post_ids: [], checks, cost_usd: Number(spent.toFixed(4)),
    // held for QA (the Manager, Jan 1): never straight to live, even with SCENES_AUTO=1, until QA has cleared a batch
    status: !ok ? "failed" : hold ? "draft" : "pending" };
  if (dry) return { kind, slug: g.slug, dry: true, would_be: row.status, cost: row.cost_usd, checks, spec };
  const [saved] = await db("goal_stories", { method: "POST", prefer: "return=representation", body: row });
  return { kind, slug: g.slug, id: saved.id, status: row.status, title: st.title, cost: row.cost_usd, failed: checks.filter((c) => !c.ok) };
}

async function runArchive(body: Any) {
  const pick = await pickArchive(typeof body.slug === "string" ? body.slug : undefined);
  if (!pick) return { slug: body.slug ?? null, result: "archive: no past promise to tell" };
  spent = 0;
  return await makeFor(pick.g, true, body.retry === true, body.hold === true, body.dry === true, pick.arc);
}

if (!Deno.env.get("SCENES_TEST")) Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: CORS });
  if (req.method !== "POST") return json({ error: "POST only" }, 405);
  try {
    if (!ADMIN) return json({ error: "not configured" }, 500);
    const body = await req.json().catch(() => ({}));
    const admin = req.headers.get("x-parallax-admin") === ADMIN;
    if (body.action === "get" || body.action === "approve" || body.action === "reject") {
      const id = Number(body.id);
      if (!admin && !same(String(body.sig ?? ""), await sign(id))) return json({ error: "This review link is not valid." }, 403);
      const s = (await db(`goal_stories?id=eq.${id}&select=id,goal_id,trigger,scene,spec,checks,status,cost_usd,created_at,starts_at,ends_at`))?.[0];
      if (!s) return json({ error: "No story with that id." }, 404);
      if (body.action === "get") return json(s);
      if (s.status !== "pending") return json({ status: s.status, note: `Already ${s.status}.` });
      const now = new Date();
      await db(`goal_stories?id=eq.${id}&status=eq.pending`, { method: "PATCH", prefer: "return=minimal", body: body.action === "approve"
        ? { status: "live", starts_at: now.toISOString(), ends_at: new Date(now.getTime() + LIFE_DAYS * DAY).toISOString(), reviewed_at: now.toISOString() }
        : { status: "rejected", reviewed_at: now.toISOString() } });
      return json({ status: body.action === "approve" ? "live" : "rejected" });
    }
    // the render gate: list the stories waiting for it, and take its verdict
    const gate = !!RENDER && req.headers.get("x-parallax-render") === RENDER;
    if (body.action === "gate_list") {
      if (!gate) return json({ error: "not allowed" }, 403);
      return json({ stories: await db("goal_stories?status=eq.checking&select=id,goal_id,scene,spec,checks&order=id") });
    }
    if (body.action === "gate_result") {
      if (!gate) return json({ error: "not allowed" }, 403);
      const id = Number(body.id), s = (await db(`goal_stories?id=eq.${id}&status=eq.checking&select=id,checks,spec`))?.[0];
      if (!s) return json({ error: "No story waiting for the gate with that id." }, 404);
      const pass = body.ok === true, now = new Date(), status = !pass ? "failed" : AUTO ? "live" : "pending";
      const checks = [...(s.checks || []), { check: "the render gate (each beat looks different on phone and iPad)", ok: pass, note: String(body.note ?? "").slice(0, 300) }];
      await db(`goal_stories?id=eq.${id}&status=eq.checking`, { method: "PATCH", prefer: "return=minimal", body: { status, checks, ...(status === "live" ? { starts_at: now.toISOString(), ends_at: new Date(now.getTime() + LIFE_DAYS * DAY).toISOString() } : {}) } });
      if (status === "pending") await notify([{ id, handle: s.spec?.goal?.handle, title: s.spec?.title }]);
      return json({ id, status });
    }
    if (!admin) return json({ error: "not allowed" }, 403);
    // {"action":"notify","id":N}: (re)send the review email with a fresh link, for a draft, checking or pending story
    if (body.action === "notify") {
      const id = Number(body.id), s = (await db(`goal_stories?id=eq.${id}&select=id,status,spec`))?.[0];
      if (!s) return json({ error: "No story with that id." }, 404);
      if (!["draft", "checking", "pending"].includes(s.status)) return json({ error: `This story is ${s.status}.` }, 409);
      if (s.status !== "pending") await db(`goal_stories?id=eq.${id}`, { method: "PATCH", prefer: "return=minimal", body: { status: "pending" } });
      await notify([{ id, handle: s.spec?.goal?.handle, title: s.spec?.title }], true);
      return json({ id, status: "pending", emailed: !!(RESEND && TO), link: `${SITE}#/review-story/${id}/${await sign(id)}` });
    }
    const st = (await db("rpc/parallax_budget_status", { method: "POST", body: {} }).catch(() => null)) as Any;
    if (st && Number(st.left) < 4) return json({ skipped: "AI budget is low", left: st.left });
    // {"archive":true}: one archive story now (a past promise and where it stands), any goal or {"slug"}
    // {"action":"save_edit","refresh":id,"spec":{…}}: the reviewer's hand-edited version of story id, checked
    // against that story's posts and sources with every hard check, saved as pending only if all pass. No AI.
    if (body.action === "save_edit") {
      if (!admin) return json({ error: "not allowed" }, 403);
      // an edit of story id ("refresh"), or a new story for a goal ("slug", e.g. an edited dry run)
      let old = body.refresh ? (await db(`goal_stories?id=eq.${Number(body.refresh)}&select=id,goal_id,trigger,scene,post_ids,spec`))?.[0] : null;
      if (!old && typeof body.slug === "string") { const g = (await db(`goals?slug=eq.${encodeURIComponent(body.slug)}&select=id`))?.[0]; if (g) old = { id: null, goal_id: g.id, trigger: body.spec?.trigger ?? "milestone", scene: body.spec?.scene, spec: body.spec }; }
      if (!old || !body.spec?.beats?.length) return json({ error: "Needs spec, and refresh (a story id) or slug (a goal)." }, 400);
      const ids = [...new Set(body.spec.beats.map((b: Any) => Number(b.post_id)))] as number[];
      const ps = await db(`posts?id=in.(${ids.join(",")})&select=id,kind,node_key,headline,body,sources,media,meta,created_at`) as Any[];
      const srcs = ps.flatMap((p: Any) => (p.sources || []).slice(0, 3).map((x: Any) => ({ ...x, post_id: p.id }))).slice(0, 8);
      const abs = await Promise.all(srcs.map((x: Any) => abstract(x.url)));
      const material = buildMaterial(ps, srcs, abs), evidence = `${material} ${ps.map((p: Any) => postDay(p)).join(" ")}`;
      const st = structuredClone(body.spec), scene = st.scene || old.scene, length = st.length || old.spec?.length || "full";
      labelPreprints(st, srcs); pickSources(st, srcs, abs);
      const checks = checkStory(st, ps, evidence, scene, length, st.visuals || {}, st.archive ? String((await db(`promises?id=eq.${Number(st.archive.promise_id)}&select=verdict`))?.[0]?.verdict ?? "") : false, [], postTexts(ps, srcs, abs));
      checks.push({ check: "edited by the reviewer", ok: true, note: old.id ? `from story ${old.id}` : "a new story, edited from a dry run" });
      const bad = checks.filter((c) => !c.ok);
      if (bad.length || body.dry) return json({ saved: false, would_be: bad.length ? "failed" : "pending", checks, spec: st });
      const [saved] = await db("goal_stories", { method: "POST", prefer: "return=representation", body: { goal_id: old.goal_id, trigger: old.trigger, scene, spec: st, post_ids: ids, checks, cost_usd: 0, status: "pending" } });
      return json({ saved: true, id: saved.id, status: "pending", checks });
    }
    // {"refresh": id}: a new version of a story from the same posts and facts (dry or hold to look first)
    if (body.refresh) {
      const old = (await db(`goal_stories?id=eq.${Number(body.refresh)}&select=id,goal_id,trigger,scene,post_ids,spec`))?.[0];
      if (!old) return json({ error: "No story with that id." }, 404);
      const [g] = await db(`goals?id=eq.${old.goal_id}&select=id,slug,handle,name`) as Any[];
      const ps = await db(`posts?id=in.(${(old.post_ids || []).map(Number).join(",")})&select=id,kind,node_key,headline,body,sources,media,meta,created_at`) as Any[];
      const posts = (old.post_ids || []).map((id: Any) => ps.find((p) => Number(p.id) === Number(id))).filter(Boolean);
      spent = 0;
      const r = await makeFor(g, true, true, body.hold === true, body.dry === true, null, { id: old.id, title: old.spec?.title ?? "", trigger: old.trigger, scene: old.scene, length: old.spec?.length || (posts.length > 1 ? "full" : "quick"), posts });
      return json({ ran: [r], mode: AUTO ? "auto" : "review" });
    }
    // {"template":"promise"|"solved"|"thisweek"|"mix","count":N,"hold":true}: cheap archive stories from templates
    // (Jan 1). hold saves drafts for review; dry returns them unsaved. At most 10 per call.
    if (typeof body.template === "string") {
      const kinds = body.template === "mix" ? [...TPL_KINDS] : TPL_KINDS.includes(body.template) ? [body.template] : [];
      if (!kinds.length) return json({ error: `template must be one of ${TPL_KINDS.join(", ")} or mix` }, 400);
      const ran: Any[] = [];
      for (let i = 0; i < Math.min(10, Math.max(1, Number(body.count) || 1)); i++) { try { ran.push(await makeTemplate(kinds[i % kinds.length], body.hold === true, body.dry === true)); } catch (e) { ran.push({ kind: kinds[i % kinds.length], error: e instanceof Error ? e.message.slice(0, 160) : String(e) }); } }
      return json({ ran, cost: Number(ran.reduce((t, x) => t + (Number(x?.cost) || 0), 0).toFixed(4)) });
    }
    if (body.archive === true) { const r = await runArchive(body); if (body.notify !== false && r?.status === "pending") await notify([r]); return json({ ran: [r], mode: AUTO ? "auto" : "review" }); }
    const goals = await db(`goals?status=eq.ready&select=id,slug,handle,name${typeof body.slug === "string" ? `&slug=eq.${encodeURIComponent(body.slug)}` : ""}`);
    let todo = goals as Any[];
    if (typeof body.slug !== "string") {
      // only goals with posts newer than their last check
      const [checks, newest] = await Promise.all([db("goal_story_checks?select=goal_id,checked_at"), db(`posts?kind=neq.mapped&created_at=gte.${new Date(Date.now() - (WINDOW_DAYS + MIN_AGE_DAYS) * DAY).toISOString()}&created_at=lte.${new Date(Date.now() - MIN_AGE_DAYS * DAY).toISOString()}&select=goal_id,created_at&order=created_at.desc`)]);
      const last = new Map((checks as Any[]).map((c) => [c.goal_id, c.checked_at]));
      const fresh = new Map<number, string>(); for (const p of newest as Any[]) if (!fresh.has(p.goal_id)) fresh.set(p.goal_id, new Date(Date.parse(p.created_at) + MIN_AGE_DAYS * DAY).toISOString()); // when it turned a week old
      // new posts since the last check, or (daily) a goal with posts in the last 7 days checked over 24 hours ago
      const stale = (id: number) => fresh.get(id)! > new Date(Date.now() - RECHECK_DAYS * DAY).toISOString() && last.get(id)! < new Date(Date.now() - RECHECK_HOURS * 3600e3).toISOString();
      todo = todo.filter((g) => fresh.has(g.id) && (!last.has(g.id) || fresh.get(g.id)! > last.get(g.id)! || stale(g.id))).sort((a, b) => fresh.get(b.id)!.localeCompare(fresh.get(a.id)!));
    }
    // Dec 28: GitHub runs scheduled workflows irregularly (the render gate went 9 hours without a run), so a story
    // still waiting for the gate after GATE_WAIT_MIN goes to the owner's review anyway, with a note. The owner still
    // approves every story; it is never put live this way, even with SCENES_AUTO.
    if (typeof body.slug !== "string" && !body.dry) {
      const stuck = (await db(`goal_stories?status=eq.checking&created_at=lt.${new Date(Date.now() - GATE_WAIT_MIN * 60e3).toISOString()}&select=id,checks,spec`).catch(() => [])) as Any[];
      for (const x of stuck) await db(`goal_stories?id=eq.${x.id}&status=eq.checking`, { method: "PATCH", prefer: "return=minimal", body: { status: "pending", checks: [...(x.checks || []), { check: "the render gate", ok: true, note: `did not run within ${GATE_WAIT_MIN} minutes (GitHub schedules are irregular): ${AUTO ? "waiting in pending for the daily review" : "sent for review without it"}` }] } });
      if (stuck.length && body.notify !== false) await notify(stuck.map((x) => ({ id: x.id, handle: x.spec?.goal?.handle, title: x.spec?.title })));

      // a story still waiting but not yet past GATE_WAIT_MIN gets the gate started again (if the first dispatch was lost)
      const waiting = (await db(`goal_stories?status=eq.checking&select=id&limit=1`).catch(() => [])) as Any[];
      if (waiting.length) await startGate();
    }
    const out: Any[] = [];
    // the daily ceiling: an hourly run that finds scenes already at DAY_USD today makes nothing new (a goal named with
    // {"slug"}, a refresh, an archive request and save_edit are not held)
    const spent0 = typeof body.slug === "string" || body.dry ? 0 : await spentToday();
    if (spent0 + STORY_USD > DAY_USD) return json({ ran: [], skipped: `daily scenes budget reached ($${spent0.toFixed(2)} of $${DAY_USD.toFixed(2)})`, mode: AUTO ? "auto" : "review" });
    for (const g of todo.slice(0, PER_RUN)) { if (typeof body.slug !== "string" && !body.dry && (await spentToday()) + STORY_USD > DAY_USD) break; spent = 0; try { out.push(await makeFor(g, body.force === true, body.retry === true, body.hold === true, body.dry === true)); } catch (e) { out.push({ slug: g.slug, error: e instanceof Error ? e.message.slice(0, 160) : String(e) }); } }
    // a quiet hour: when fewer than 4 stories are live and nothing new came out of this run, tell one past promise
    // (at most 2 a day), so the circle row never looks empty
    if (typeof body.slug !== "string" && !body.dry && !out.some((x) => ["checking", "pending", "live"].includes(x?.status))) {
      const [liveNow, arcToday] = await Promise.all([db(`goal_stories?status=eq.live&ends_at=gt.${new Date().toISOString()}&select=id`), db(`goal_stories?created_at=gte.${dayStartUtc1().toISOString()}&spec->archive=not.is.null&${IN_PLAY}&select=id`)]) as Any[][];
      if (liveNow.length < ARCHIVE_BELOW && arcToday.length < ARCHIVE_PER_DAY) { try { out.push(TEMPLATE_ARCHIVE ? await makeTemplate(TPL_KINDS[Math.floor(Date.now() / 3600e3) % TPL_KINDS.length]) : await runArchive({})); } catch (e) { out.push({ archive: true, error: e instanceof Error ? e.message.slice(0, 160) : String(e) }); } }
    }
    const made = out.filter((x) => x?.status === "pending");
    if (body.notify !== false) await notify(made); // {"notify":false}: a test run, no review email
    return json({ ran: out, mode: AUTO ? "auto" : "review" });
  } catch (e) {
    return json({ error: e instanceof Error ? e.message.slice(0, 300) : String(e) }, 500);
  }
});
