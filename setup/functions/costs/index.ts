// PARALLAX costs — Supabase Edge Function named `costs`. "What it would take" for every problem.
//
// For each problem, Claude researches with live web search: the next concrete step that would move
// it forward and what that costs, what solving it for this goal would cost, who funds this work
// today, and what the numbers are based on (comparable programs, budgets, contracts). Then a second
// call turns the notes into structured estimates. Sources are only pages the search really returned.
// Estimates are ranges with a confidence level, and the site labels them as Parallax estimates.
//
// Runs hourly: collects finished research batches, then submits the next goal's stale chapters.
// An estimate is redone after 6 months, or sooner when its problem changes.
//   POST {}  next goal or chapter due · POST {"slug": "mars"}  that goal now · {"fresh": true} redo it
// Header x-parallax-admin: <ADMIN_TOKEN>. Secrets: ANTHROPIC_API_KEY, ADMIN_TOKEN, PARALLAX_MODEL.

import Anthropic from "npm:@anthropic-ai/sdk@1.3.0";
import { betaZodOutputFormat } from "npm:@anthropic-ai/sdk@1.3.0/helpers/beta/zod";
import { z } from "npm:zod@4.6.7";

const SB = Deno.env.get("SUPABASE_URL")!;
const SRK = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const ADMIN = Deno.env.get("ADMIN_TOKEN") ?? "";
declare const EdgeRuntime: { waitUntil(p: Promise<unknown>): void } | undefined;
const MODEL = Deno.env.get("PARALLAX_MODEL") ?? "claude-opus-5-5";
// The web research (the bulk of the cost) runs on a cheaper model; structuring the notes stays on MODEL.
const RESEARCH_MODEL = Deno.env.get("COSTS_RESEARCH_MODEL") ?? "claude-sonnet-5-5";
// A new goal's first estimates as direct calls (minutes, full price) instead of the batch (hours,
// half price). Off to save money; COSTS_DIRECT=1 turns it back on.
const DIRECT = Deno.env.get("COSTS_DIRECT") === "1";
const DAY = 86_400_000;

const claude = new Anthropic({ apiKey: Deno.env.get("ANTHROPIC_API_KEY") ?? "" });
const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });

// Cost log: every AI call's tokens and an estimated price go to ai_usage (see schema-usage.sql).
// List prices per million tokens; batches are half price on tokens; web search is $10 per 1,000.
const PRICE: Record<string, [number, number]> = { "claude-opus-5-5": [4, 20], "claude-sonnet-5-5": [2, 10], "claude-haiku-5-5": [0.1, 0.5], "claude-opus-5": [5, 25], "claude-opus-4-8": [5, 25], "claude-fable-5-1": [10, 50] };
// deno-lint-ignore no-explicit-any
function track<T>(job: string, batch = false): (m: T) => T {
  return (m: T) => {
    // deno-lint-ignore no-explicit-any
    const msg = m as any, u = msg?.usage ?? {};
    const [pi, po] = PRICE[String(msg?.model ?? "").replace(/-\d{8}$/, "")] ?? PRICE["claude-opus-5-5"];
    const inp = u.input_tokens ?? 0, out = u.output_tokens ?? 0, cr = u.cache_read_input_tokens ?? 0, cw = u.cache_creation_input_tokens ?? 0;
    const searches = u.server_tool_use?.web_search_requests ?? 0;
    const tokens = (inp * pi + out * po + cr * pi * 0.1 + cw * pi * 1.25) / 1e6;
    const cost = tokens * (batch ? 0.5 : 1) + searches * 0.01;
    db("ai_usage", { method: "POST", prefer: "return=minimal", body: { job, model: msg?.model ?? null, input_tokens: inp, output_tokens: out, cache_read: cr, cache_write: cw, searches, batch, cost_usd: Number(cost.toFixed(5)) } }).catch(() => {});
    return m;
  };
}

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

type Node = { key: string; parent_key: string | null; title: string; plain_title: string | null; why: string | null; blocker: string | null; status: string };

// The total split by kind of spending (QA audit, Dec 28): research and first working versions versus
// building it out worldwide, with running costs per year kept apart and overlaps named, so a goal's
// total neither mixes them nor counts the same money twice.
const SCOPE_FIELDS = {
  research_low_usd: z.number().describe("Part of the total for research, pilots and the first working version, low end, US dollars. 0 if none."),
  research_high_usd: z.number().describe("High end of that research part."),
  deploy_low_usd: z.number().describe("Part of the total for building it out at scale (plants, networks, rollout), low end, US dollars. 0 if none."),
  deploy_high_usd: z.number().describe("High end of that deployment part."),
  yearly_low_usd: z.number().describe("A running cost per year once it works (purchases, operation, subsidies), low end; 0 if none. Never also counted in the parts above."),
  yearly_high_usd: z.number().describe("High end of that yearly cost."),
  overlaps: z.array(z.string()).describe("Keys of other problems whose cost is already inside THIS problem's total, only where the basis says this total includes them (e.g. 'includes costs of b4.1-b4.4'). Not related or similar problems. Empty if none."),
  sourced: z.boolean().describe("true if the total is built from a cited figure about this same work, even when the arithmetic is ours (a cited yearly funding gap times the years, a cited unit cost times a cited quantity); false if it is mostly our own judgement, an unverified or recalled figure, or an analogy from another field."),
};
const Estimate = z.object({
  key: z.string().describe("The problem's key, exactly as given."),
  next_step: z.string().describe("The next concrete step that would move this problem forward, at most 14 words. A real milestone: a prototype, a test, a mission, a trial."),
  next_low_usd: z.number().describe("Low end of what that next step would cost, in US dollars."),
  next_high_usd: z.number().describe("High end, in US dollars."),
  next_time: z.string().describe("How long that step would take, at most 4 words, e.g. '2-3 years'."),
  solve_low_usd: z.number().describe("Low end of what solving this problem for the goal would cost in total, in US dollars. 0 if already solved."),
  solve_high_usd: z.number().describe("High end, in US dollars. 0 if already solved."),
  funders: z.string().describe("Who pays for this work today, at most 16 words, e.g. 'Mostly NASA and ESA; almost no private money'."),
  basis: z.string().describe("What the numbers rest on, at most 45 words: comparable programs, budgets or contracts, with their figures. Plain words."),
  confidence: z.enum(["low", "medium", "high"]).describe("high: close comparables with public budgets. medium: rough comparables. low: little to go on."),
  sources: z.array(z.number()).describe("Numbers of the sources (from the list) that support the figures. Up to 3."),
  ...SCOPE_FIELDS,
});
const Fact = z.object({
  fact: z.string().describe("One concrete cost figure as a standalone sentence: who paid or will pay how much, for what, and when. E.g. 'NASA awarded SpaceX $2.89B for the Starship lunar lander (2021).'"),
  amount_usd: z.number().describe("The amount in US dollars (convert if needed)."),
  year: z.number().describe("The year of the figure; 0 if unknown."),
  source: z.number().describe("Number of the source it comes from; -1 if none."),
});
const Estimates = z.object({
  items: z.array(Estimate),
  facts: z.array(Fact).describe("Every concrete, sourced cost figure in the notes (budgets, contracts, grants, raises, cost studies), for reuse by other estimates. Only figures with a source."),
});
type Known = { fact: string; source_title: string | null; source_url: string | null };

// Step 1: research with live web search. Runs as an Anthropic message batch (half price, no time
// limit): one call submits every stale chapter of a goal, a later call collects and structures them.
const SYSTEM = "You are a research analyst estimating what scientific and engineering problems would cost to solve. You search for real budgets and costs and you never invent figures.";
function researchPrompt(goal: string, chapter: string, probs: Node[], known: Known[] = []) {
  return `${known.length ? `FIGURES ALREADY KNOWN (from earlier research, with sources; use them and only search for what they do not cover):\n${known.map((k) => `- ${k.fact}`).join("\n")}\n\n` : ""}Goal: ${goal}
Chapter: ${chapter}
Problems:
${probs.map((p) => `- [${p.key}] ${p.plain_title || p.title} (status: ${p.status}). ${p.blocker ? `In the way: ${p.blocker}` : ""}`).join("\n")}

For each problem, find out what it would cost. Search for real figures: budgets of comparable programs and missions, contract values, grant sizes, company raises, published cost studies. Then write short notes per problem:
1. The next concrete step that would move it forward, and what that step would cost (a range) and take.
2. What solving it for this goal would cost in total (a range).
3. Who funds this work today.
4. The figures your estimate rests on, each with where it came from.
Be honest about uncertainty: wide ranges are fine, invented precision is not.`;
}
// deno-lint-ignore no-explicit-any
function readResearch(content: any[]) {
  let text = "";
  const pages = new Map<string, string>();
  for (const b of content) {
    if (b.type === "text") text += b.text;
    if (b.type === "web_search_tool_result" && Array.isArray(b.content)) for (const r of b.content) if (r.url) pages.set(r.url, r.title ?? r.url);
  }
  return { text, pages: [...pages].map(([url, title]) => ({ url, title })) };
}

// Step 2: turn the notes into structured estimates.
async function structure(probs: Node[], notes: string, pages: { url: string; title: string }[]) {
  const msg = await claude.beta.messages.stream({
    model: MODEL, max_tokens: 64000, betas: ["server-side-fallback-2026-07-01"], fallbacks: "default",
    output_config: { effort: "low", format: betaZodOutputFormat(Estimates) },
    messages: [{
      role: "user",
      content: `Turn these research notes into one estimate per problem. Use only figures the notes support. Write in plain words that anyone can follow, keeping correct technical terms. Never say 'author' or 'I'; where a figure is a judgement, say 'our estimate'.

PROBLEMS: ${probs.map((p) => `[${p.key}] ${p.plain_title || p.title}`).join(" | ")}

NOTES:
${notes}

SOURCES (cite by number):
${pages.map((p, i) => `${i}. ${p.title} — ${p.url}`).join("\n")}`,
    }],
  }).finalMessage().then(track("costs"));
  return { items: msg.parsed_output?.items ?? [], facts: msg.parsed_output?.facts ?? [] };
}

const usd = (n: number) => (Number.isFinite(n) && n > 0 ? Math.round(n) : null);

async function saveChapter(g: { id: number }, probs: Node[], text: string, found: { url: string; title: string }[], known: Known[] = []) {
  // Figures already in the budget library count as sources too, with their original links.
  const pages = [...found, ...known.filter((k) => k.source_url).map((k) => ({ url: k.source_url as string, title: k.source_title ?? k.source_url as string }))];
  const notes = known.length ? `${text}\n\nFIGURES ALREADY KNOWN FROM EARLIER RESEARCH:\n${known.map((k) => `- ${k.fact}${k.source_url ? ` (source: ${k.source_title ?? k.source_url})` : ""}`).join("\n")}` : text;
  const { items, facts } = await structure(probs, notes, pages);
  // Every new sourced figure joins the shared budget library.
  const newFacts = facts.filter((f) => f.source >= 0 && pages[f.source] && f.fact.trim().length > 15).map((f) => ({
    fact: f.fact.trim().slice(0, 400), amount_usd: Number.isFinite(f.amount_usd) && f.amount_usd > 0 ? Math.round(f.amount_usd) : null, year: f.year > 1900 ? Math.round(f.year) : null,
    source_title: pages[f.source].title.slice(0, 300), source_url: pages[f.source].url, goal_id: g.id,
  }));
  if (newFacts.length) await db("budget_facts?on_conflict=fact", { method: "POST", prefer: "resolution=ignore-duplicates,return=minimal", body: newFacts }).catch(() => {});
  const rows = items.filter((e) => probs.some((p) => p.key === e.key)).map((e) => {
    let [nl, nh, sl, sh] = [usd(e.next_low_usd), usd(e.next_high_usd), usd(e.solve_low_usd), usd(e.solve_high_usd)];
    if (nl && nh && nl > nh) [nl, nh] = [nh, nl];
    if (sl && sh && sl > sh) [sl, sh] = [sh, sl];
    return {
      goal_id: g.id, node_key: e.key, next_step: e.next_step.trim().slice(0, 160), next_low: nl, next_high: nh, next_time: e.next_time.trim().slice(0, 40) || null,
      solve_low: sl, solve_high: sh, funders: e.funders.trim().slice(0, 160) || null, basis: e.basis.trim().slice(0, 400) || null, confidence: e.confidence,
      sources: [...new Set(e.sources)].map((i) => pages[i]).filter(Boolean).slice(0, 3),
      ...scopeRow(e, probs.find((p) => p.key === e.key)?.status ?? null, sl, sh),
      estimated_at: new Date().toISOString(),
    };
  });
  if (rows.length) await db("node_costs?on_conflict=goal_id,node_key", { method: "POST", prefer: "resolution=merge-duplicates,return=minimal", body: rows });
  return rows.length;
}

// A problem's estimate is redone after 6 months, or sooner when the problem's status changed (and the
// estimate is at least a week old). It used to be redone whenever the problem's row was touched, which
// every new paper does: $1.57 a day by Dec 27 for estimates that barely moved (Finance, Dec 28).
const STALE_DAYS = 180;
const MIN_REDO_DAYS = 7;
// deno-lint-ignore no-explicit-any
function scopeRow(e: any, status: string | null, solveLow: number | null, solveHigh: number | null) {
  const n = (x: unknown) => usd(x as number) ?? null;
  const pair = (lo: unknown, hi: unknown) => { let [a, b] = [n(lo), n(hi)]; if (a && b && a > b) [a, b] = [b, a]; return [a, b]; };
  const [rl, rh] = pair(e.research_low_usd, e.research_high_usd), [dl, dh] = pair(e.deploy_low_usd, e.deploy_high_usd), [yl, yh] = pair(e.yearly_low_usd, e.yearly_high_usd);
  return {
    research_low: rl, research_high: rh, deploy_low: dl, deploy_high: dh, yearly_low: yl, yearly_high: yh,
    overlap_keys: Array.isArray(e.overlaps) ? e.overlaps.filter((k: unknown) => typeof k === "string").slice(0, 6) : [],
    sourced: e.sourced === true, scoped_at: new Date().toISOString(), ...(status ? { est_status: status } : {}),
    // Owner, Dec 28: no cited figure and a range of 10x or more is not a number worth showing.
    not_costed: e.sourced !== true && (!solveHigh || !solveLow || solveHigh / solveLow >= 10),
  };
}

// Attention: followers and recent visits (goal_attention). Goals nobody follows or visited in the
// last 30 days get no expensive extras until someone does; the most-watched go first.
async function attention(): Promise<Map<number, number>> {
  const rows = await db(`goal_attention?select=goal_id,score`).catch(() => []);
  return new Map(rows.map((r: { goal_id: number; score: number }) => [r.goal_id, r.score]));
}

// One chapter's research notes (from a batch or a direct call), structured and saved.
// deno-lint-ignore no-explicit-any
function useResearch(goalId: number, nodes: Node[], keys: string[], message: any, known: Known[], id: string, errors: string[]): Promise<number> {
  const { text, pages } = readResearch(message.content);
  const probs = keys.map((k) => nodes.find((n) => n.key === k)).filter(Boolean) as Node[];
  if (!text.trim() || !probs.length) { errors.push(`${id}: no notes (${message.stop_reason})`); return Promise.resolve(0); }
  return saveChapter({ id: goalId }, probs, text, pages, known).catch((e) => { errors.push(String(e).slice(0, 120)); return 0; });
}

async function collect() {
  const jobs = await db(`cost_jobs?status=eq.pending&select=batch_id,goal_id,chapters,known,created_at`);
  const out = [];
  for (const j of jobs) {
    // A direct run (a new goal's first estimates) finishes on its own; one still pending after 45
    // minutes died, so its chapters go back to the batch queue.
    if (String(j.batch_id).startsWith("direct-")) {
      if (Date.now() - new Date(j.created_at).getTime() > 45 * 60_000) await db(`cost_jobs?batch_id=eq.${j.batch_id}`, { method: "PATCH", prefer: "return=minimal", body: { status: "failed" } });
      continue;
    }
    const b = await claude.messages.batches.retrieve(j.batch_id);
    if (b.processing_status !== "ended") {
      // Stuck: nothing finished after 4 hours (Anthropic sometimes leaves a batch queued), or never
      // ended. Cancel it (unfinished requests aren't billed) so the next run submits it again.
      const age = Date.now() - new Date(j.created_at).getTime();
      if ((age > 3.9 * 3600_000 && /* 4 hours, less a few minutes so the hourly run 4 hours later counts */ (b.request_counts?.succeeded ?? 0) === 0) || age > 26 * 3600_000) {
        if (b.processing_status === "in_progress") await claude.messages.batches.cancel(j.batch_id).catch(() => {});
        await db(`cost_jobs?batch_id=eq.${j.batch_id}`, { method: "PATCH", prefer: "return=minimal", body: { status: "failed" } });
      }
      continue;
    }
    const nodes: Node[] = await db(`nodes?goal_id=eq.${j.goal_id}&select=key,parent_key,title,plain_title,why,blocker,status`);
    const work: Promise<number>[] = [], errors: string[] = [];
    for await (const r of await claude.messages.batches.results(j.batch_id)) {
      if (r.result.type !== "succeeded") { errors.push(`${r.custom_id}: ${r.result.type}`); continue; }
      track("costs", true)(r.result.message);
      work.push(useResearch(j.goal_id, nodes, j.chapters[r.custom_id] ?? [], r.result.message, j.known?.[r.custom_id] ?? [], r.custom_id, errors));
    }
    const n = (await Promise.all(work)).reduce((a, x) => a + x, 0);
    await db(`cost_jobs?batch_id=eq.${j.batch_id}`, { method: "PATCH", prefer: "return=minimal", body: { status: "done", saved: n } });
    out.push({ batch: j.batch_id, estimated: n, errors });
  }
  return out;
}

async function submit(slug?: string, fresh = false) {
  const pending = await db(`cost_jobs?status=eq.pending&select=goal_id`);
  // A goal whose last two finished runs saved nothing (the model declines its research, as for
  // virus and pathogen goals) is left alone for 30 days instead of being retried every hour.
  const recent = await db(`cost_jobs?status=eq.done&saved=not.is.null&created_at=gt.${new Date(Date.now() - 30 * DAY).toISOString()}&select=goal_id,saved&order=created_at.desc`);
  const declined = new Set<number>();
  for (const id of new Set(recent.map((r: { goal_id: number }) => r.goal_id))) {
    const last = recent.filter((r: { goal_id: number }) => r.goal_id === id).slice(0, 2);
    if (last.length === 2 && last.every((r: { saved: number }) => r.saved === 0)) declined.add(id as number);
  }
  // A slow batch must not hold up every other goal: up to 3 run at once, one per goal.
  if (!slug && pending.length >= 3) return { note: "3 batches are still running" };
  const all = await db(`goals?status=eq.ready&select=id,slug,name${slug ? `&slug=eq.${encodeURIComponent(slug)}` : ""}&order=id.asc`);
  const att = await attention();
  // Every goal gets its first estimates; only watched goals (followed or visited) get refreshed.
  const started = new Set((await db(`node_costs?select=goal_id`)).map((r: { goal_id: number }) => r.goal_id));
  const watched = (g: { id: number }) => (att.get(g.id) ?? 0) > 0;
  const goals = slug ? all : all.filter((g: { id: number }) => watched(g) || !started.has(g.id))
    .sort((a: { id: number }, b: { id: number }) => Number(started.has(a.id)) - Number(started.has(b.id)) || (att.get(b.id) ?? 0) - (att.get(a.id) ?? 0));
  for (const g of goals) {
    const refresh = !!slug || watched(g);
    if (pending.some((p: { goal_id: number }) => p.goal_id === g.id) || (!slug && declined.has(g.id))) continue;
    const [nodes, have] = await Promise.all([
      db(`nodes?goal_id=eq.${g.id}&select=key,parent_key,title,plain_title,why,blocker,status,updated_at&order=position.asc`),
      db(`node_costs?goal_id=eq.${g.id}&select=node_key,estimated_at,est_status`),
    ]);
    const est = new Map(have.map((h: { node_key: string; estimated_at: string }) => [h.node_key, new Date(h.estimated_at).getTime()]));
    const was = new Map(have.map((h: { node_key: string; est_status: string | null }) => [h.node_key, h.est_status]));
    const ok = (n: Node) => {
      const t = est.get(n.key) as number | undefined;
      if (fresh || t === undefined) return false;
      const age = Date.now() - t, before = was.get(n.key);
      if (refresh && age > STALE_DAYS * DAY) return false;
      return !(before && before !== n.status && age > MIN_REDO_DAYS * DAY); // status changed: redo
    };
    const chapters = (nodes as Node[]).filter((n) => !n.parent_key).map((c) => ({ c, probs: (nodes as Node[]).filter((n) => n.parent_key === c.key && !ok(n)) })).filter((x) => x.probs.length);
    if (!chapters.length) continue;
    // Start from the budget library: figures other estimates already found.
    const known: Known[][] = await Promise.all(chapters.map((x) => db("rpc/parallax_match_facts", { method: "POST", body: { q: [x.c.title, ...x.probs.map((p) => p.plain_title || p.title)].join(" "), n: 25 } }).then((r: Known[]) => r.map((k) => ({ fact: k.fact, source_title: k.source_title, source_url: k.source_url }))).catch(() => [])));
    const params = (i: number) => ({
      model: RESEARCH_MODEL, max_tokens: 64000, output_config: { effort: "medium" as const }, system: SYSTEM,
      // Cache what the model has read: each search step re-reads earlier results at 10% of the price.
      cache_control: { type: "ephemeral" as const },
      tools: [{ type: "web_search_20260209" as const, name: "web_search" as const, max_uses: known[i].length >= 15 ? 4 : known[i].length >= 6 ? 7 : 10 }],
      messages: [{ role: "user" as const, content: researchPrompt(g.name, chapters[i].c.title, chapters[i].probs, known[i]) }],
    });
    const job = { goal_id: g.id, chapters: Object.fromEntries(chapters.map((x, i) => [`c${i}`, x.probs.map((p) => p.key)])), known: Object.fromEntries(chapters.map((_, i) => [`c${i}`, known[i]])) };
    // A goal's first estimates run now, one direct call per chapter side by side (full price),
    // instead of waiting hours in the half-price batch queue. Refreshes use the batch.
    if (DIRECT && !started.has(g.id)) {
      const id = `direct-${crypto.randomUUID()}`;
      await db("cost_jobs", { method: "POST", prefer: "return=minimal", body: { batch_id: id, ...job } });
      const errors: string[] = [];
      // deno-lint-ignore no-explicit-any
      const work = Promise.all(chapters.map((x, i) => claude.messages.stream(params(i) as any).finalMessage().then(track("costs"))
        .then((m) => useResearch(g.id, nodes as Node[], x.probs.map((p) => p.key), m, known[i], `c${i}`, errors))
        .catch((e) => { errors.push(`c${i}: ${String(e).slice(0, 120)}`); return 0; })))
        .then((n) => db(`cost_jobs?batch_id=eq.${id}`, { method: "PATCH", prefer: "return=minimal", body: { status: "done", saved: n.reduce((a, x) => a + x, 0) } }));
      if (typeof EdgeRuntime !== "undefined") EdgeRuntime.waitUntil(work); else await work;
      return { direct: id, slug: g.slug, chapters: chapters.length };
    }
    // deno-lint-ignore no-explicit-any
    const batch = await claude.messages.batches.create({ requests: chapters.map((_, i) => ({ custom_id: `c${i}`, params: params(i) as any })) });
    await db("cost_jobs", { method: "POST", prefer: "return=minimal", body: { batch_id: batch.id, ...job } });
    return { submitted: batch.id, slug: g.slug, chapters: chapters.length };
  }
  return { note: "every problem has a recent estimate" };
}

// One-off: pull the figures out of estimates made before the budget library existed.
async function backfill() {
  const rows = await db(`node_costs?select=goal_id,node_key,basis,sources&basis=not.is.null`);
  const byGoal = new Map<number, typeof rows>();
  for (const r of rows) byGoal.set(r.goal_id, [...(byGoal.get(r.goal_id) ?? []), r]);
  const FactsOnly = z.object({ facts: z.array(Fact) });
  let added = 0;
  for (const [goalId, list] of byGoal) {
    const pages: { url: string; title: string }[] = [];
    const notes = list.map((r: { basis: string; sources: { url: string; title: string }[] }) => {
      const idx = (r.sources ?? []).map((src) => { pages.push(src); return pages.length - 1; });
      return `- ${r.basis} [sources: ${idx.join(", ") || "none"}]`;
    }).join("\n");
    const msg = await claude.beta.messages.stream({
      model: MODEL, max_tokens: 32000, betas: ["server-side-fallback-2026-07-01"], fallbacks: "default",
      output_config: { effort: "low", format: betaZodOutputFormat(FactsOnly) },
      messages: [{ role: "user", content: `List every concrete cost figure in these notes as a standalone fact, with the number of its source. Skip estimates and judgements; keep only real budgets, contracts, grants, raises and published costs.\n\nNOTES:\n${notes}\n\nSOURCES:\n${pages.map((p, i) => `${i}. ${p.title} — ${p.url}`).join("\n")}` }],
    }).finalMessage().then(track("costs"));
    const facts = (msg.parsed_output?.facts ?? []).filter((f) => f.source >= 0 && pages[f.source] && f.fact.trim().length > 15).map((f) => ({
      fact: f.fact.trim().slice(0, 400), amount_usd: Number.isFinite(f.amount_usd) && f.amount_usd > 0 ? Math.round(f.amount_usd) : null, year: f.year > 1900 ? Math.round(f.year) : null,
      source_title: pages[f.source].title.slice(0, 300), source_url: pages[f.source].url, goal_id: goalId,
    }));
    if (facts.length) await db("budget_facts?on_conflict=fact", { method: "POST", prefer: "resolution=ignore-duplicates,return=minimal", body: facts });
    added += facts.length;
  }
  return { added };
}

async function run(slug?: string, fresh = false) {
  return { collected: await collect(), submitted: await submit(slug, fresh) };
}

// One-off (QA audit, Dec 28): split the estimates already saved into research, deployment and yearly
// parts, name overlaps and mark which rest on a cited figure. No web search and no new numbers: the
// model only divides each saved range using its own basis text. One goal per call, unscoped goals first.
// POST {"action":"scope"} or {"action":"scope","slug":"carbon-removal"}.
const ScopeSchema = z.object({ items: z.array(z.object({ key: z.string(), ...SCOPE_FIELDS })) });
async function scopeExisting(slug?: string, before?: string) {
  const st = await db("rpc/parallax_budget_status", { method: "POST", body: {} }).catch(() => null);
  if (st && Number(st.left) < 4) return { skipped: "AI budget is low", left: st.left };
  // {"before": ISO time} redoes estimates split before then (Dec 28: overlaps were first recorded both ways).
  const todo = await db(`node_costs?${before ? `or=(scoped_at.is.null,scoped_at.lt.${encodeURIComponent(before)})` : "scoped_at=is.null"}&select=goal_id&limit=2000`);
  const goalId = slug ? (await db(`goals?slug=eq.${encodeURIComponent(slug)}&select=id`))?.[0]?.id : todo[0]?.goal_id;
  if (!goalId) return { note: "every estimate is scoped" };
  const [rows, nodes] = await Promise.all([
    db(`node_costs?goal_id=eq.${goalId}&select=node_key,solve_low,solve_high,basis,confidence,sources`),
    db(`nodes?goal_id=eq.${goalId}&parent_key=not.is.null&select=key,title,plain_title,status`),
  ]);
  const byKey = new Map((nodes as Node[]).map((n) => [n.key, n]));
  const b = (x: number | null) => (x == null ? "unknown" : `$${(x / 1e9).toFixed(2)}B`);
  const msg = await claude.beta.messages.stream({
    model: RESEARCH_MODEL, max_tokens: 16000, output_config: { effort: "low", format: betaZodOutputFormat(ScopeSchema) },
    messages: [{ role: "user", content: `Each line is a saved cost estimate for one problem of a goal: key, problem, status, total range, and the basis it was built on, with the titles of its cited sources.
Split each total into its parts without inventing numbers: research (studies, pilots, the first working version), deploy (building it out at scale) and yearly (a running cost per year; never also inside research or deploy). Use only the figures and reasoning in the basis. If the basis does not say, put the whole range where the work clearly belongs. research plus deploy should come close to the total, unless part of it is yearly or overlaps. overlaps: keys of other problems in this list whose cost is already inside this one's total, only where the basis says so; never merely related problems. sourced: true if the total is built from a cited figure about this same work, even when the arithmetic is ours (a cited yearly gap times the years); false if it rests mostly on "our estimate", an unverified or recalled figure, or an analogy from another field (a battery survey for air capture, say). If the total is unknown, give 0 for every part.

${(rows as { node_key: string; solve_low: number | null; solve_high: number | null; basis: string | null; sources: { title: string }[] | null }[]).map((r) => { const n = byKey.get(r.node_key); return `[${r.node_key}] ${n?.plain_title || n?.title || ""} (status: ${n?.status ?? "?"}) total ${b(r.solve_low)} to ${b(r.solve_high)}. Basis: ${r.basis ?? "none"} Sources: ${(r.sources ?? []).map((s) => s.title).join("; ") || "none"}`; }).join("\n")}` }],
  // deno-lint-ignore no-explicit-any
  } as any).finalMessage().then(track("costs-scope"));
  // deno-lint-ignore no-explicit-any
  const items = ((msg as any).parsed_output?.items ?? []) as any[];
  let n = 0;
  for (const e of items) {
    if (!(rows as { node_key: string }[]).some((r) => r.node_key === e.key)) continue;
    await db(`node_costs?goal_id=eq.${goalId}&node_key=eq.${encodeURIComponent(e.key)}`, { method: "PATCH", prefer: "return=minimal", body: (() => { const r = (rows as { node_key: string; solve_low: number | null; solve_high: number | null }[]).find((x) => x.node_key === e.key)!; return scopeRow(e, byKey.get(e.key)?.status ?? null, r.solve_low, r.solve_high); })() });
    n++;
  }
  return { goal_id: goalId, scoped: n, of: rows.length, left_goals: new Set(todo.map((t: { goal_id: number }) => t.goal_id)).size - (slug ? 0 : 1) };
}

Deno.serve(async (req) => {
  if (req.method !== "POST") return json({ error: "POST only" }, 405);
  if (!ADMIN || req.headers.get("x-parallax-admin") !== ADMIN) return json({ error: "not allowed" }, 403);
  const body = await req.json().catch(() => ({}));
  try {
    if (body.action === "batch_status") {
      const jobs = await db(`cost_jobs?status=eq.pending&select=batch_id,goal_id,created_at`);
      return json(await Promise.all(jobs.map(async (j: { batch_id: string; goal_id: number; created_at: string }) => { const b = await claude.messages.batches.retrieve(j.batch_id); return { goal_id: j.goal_id, created_at: j.created_at, status: b.processing_status, counts: b.request_counts }; })));
    }
    if (body.action === "backfill") return json(await backfill());
    if (body.action === "scope") return json(await scopeExisting(typeof body.slug === "string" ? body.slug : undefined, typeof body.before === "string" ? body.before : undefined));
    // Start a goal's estimates now: drop its queued batch and run again (a new goal runs direct).
    if (typeof body.rush === "string") {
      const [g] = await db(`goals?slug=eq.${encodeURIComponent(body.rush)}&select=id`);
      if (!g) return json({ error: "no such goal" }, 404);
      for (const j of await db(`cost_jobs?goal_id=eq.${g.id}&status=eq.pending&select=batch_id`)) {
        if (!String(j.batch_id).startsWith("direct-")) await claude.messages.batches.cancel(j.batch_id).catch(() => {});
        await db(`cost_jobs?batch_id=eq.${j.batch_id}`, { method: "PATCH", prefer: "return=minimal", body: { status: "failed" } });
      }
      return json(await submit(body.rush));
    }
    return json(await run(body.slug, !!body.fresh));
  } catch (e) {
    console.error("costs failed:", e instanceof Error ? e.message : e);
    return json({ error: e instanceof Error ? e.message.slice(0, 200) : "failed" }, 500);
  }
});
