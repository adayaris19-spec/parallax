// PARALLAX digest — Supabase Edge Function named `digest`. Parallax's emails (docs/emails/README.md).
//
// 1. The weekly email, Mondays, to every account (free and Plus). Two looks, both under 100 words:
//    A "the number": one surprising, sourced figure from the week's posts (the weekly brief's `hook`),
//    B "the scoreboard": the week's counts, best win, biggest flop and a forecast that missed.
//    A is used when every number in it checks out against its post's own text; otherwise B.
// 2. Goal update alerts by email (Parallax Plus, opt-in in Settings): advances, setbacks, new
//    bottlenecks, solved problems and promise checks on the goals a member follows, at most one email
//    a day (a roundup when there are several). The posts' own text; no AI here.
//
// Sending (Resend, secret RESEND_API_KEY). Until EMAIL_DOMAIN is set (for example parallaxprogress.com,
// verified in Resend), mail goes from Resend's test sender and ONLY to the owner's contact address
// (REVIEW_EMAIL, else CONTACT_EMAIL); everyone else is counted as "held". Setting EMAIL_DOMAIN is the
// one switch: the sender becomes hello@<domain> and everyone opted in gets their email.
//
//   POST {"action":"send"}                     admin (cron, Mondays): the weekly email
//   POST {"action":"alerts"}                   admin (cron, daily): alert roundups
//   POST {"action":"test","kind":"weekly"|"alerts","mode"?:"number"|"scoreboard"}  admin: one to the owner now
//   GET  ?action=preview&kind=weekly|alerts&mode=...   admin header: the owner's email as a web page
//   GET/POST ?action=unsub&t=<token>[&what=alerts]     the one-click unsubscribe link in every email
// Deploy with verify_jwt false (the unsubscribe link is opened from an email).
import { weeklyEmail, alertEmail, numbersIn, backed, whyLine, type Post, type Update } from "./email.ts";

const SB = Deno.env.get("SUPABASE_URL")!;
const SRK = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const ADMIN = Deno.env.get("ADMIN_TOKEN") ?? "";
const RESEND = Deno.env.get("RESEND_API_KEY") ?? "";
const DOMAIN = (Deno.env.get("EMAIL_DOMAIN") ?? "").trim();
const FROM = DOMAIN ? `Parallax <hello@${DOMAIN}>` : (Deno.env.get("DIGEST_FROM") ?? "Parallax <onboarding@resend.dev>");
const OWNER = (Deno.env.get("REVIEW_EMAIL") ?? Deno.env.get("CONTACT_EMAIL") ?? "").trim().toLowerCase();
const ADDRESS = Deno.env.get("DIGEST_ADDRESS") ?? ""; // postal address for the footer (US anti-spam law)
const SITE = (Deno.env.get("SITE_URL") ?? "https://adayaris19-spec.github.io/parallax/").replace(/\/?$/, "/");
const FN = `${SB}/functions/v1/digest`;
const PAID = ["active", "trialing", "comp"];
const DAY = 86_400_000;
const PER_RUN = Number(Deno.env.get("EMAILS_PER_RUN") ?? "90"); // Resend free plan: 100 a day
const ALERT_KINDS = ["solved", "bottleneck", "setback", "promise", "advance"];
const allowed = (to: string) => !!DOMAIN || (!!OWNER && to.toLowerCase() === OWNER);

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
const page = (title: string, text: string) => new Response(`<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${title}</title><body style="font-family:-apple-system,Segoe UI,Roboto,Arial,sans-serif;background:#FAFAF9;color:#111214;display:grid;place-items:center;min-height:90vh;margin:0"><div style="max-width:420px;padding:24px;text-align:center"><h1 style="font-size:22px">${title}</h1><p style="color:#3C3F45;line-height:1.5">${text}</p><p><a href="${SITE}" style="color:#3D4BF2">Back to Parallax</a></p></div>`, { headers: { "Content-Type": "text/html; charset=utf-8" } });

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
// deno-lint-ignore no-explicit-any
type Any = any;

const host = (u: string) => { try { return new URL(u).hostname.replace(/^www\./, ""); } catch { return ""; } };

// Everyone with an account and an email address; `plus` marks paying members.
async function people() {
  const subs: { user_id: string }[] = await db(`subscriptions?status=in.(${PAID.join(",")})&select=user_id`);
  const paid = new Set(subs.map((s) => s.user_id));
  const out: { user_id: string; email: string; plus: boolean }[] = [];
  for (let page = 1; page < 50; page++) {
    const r = await fetch(`${SB}/auth/v1/admin/users?page=${page}&per_page=1000`, { headers: { apikey: SRK, Authorization: `Bearer ${SRK}` } });
    const users = (await r.json()).users ?? [];
    for (const u of users) if (u.email && u.email_confirmed_at) out.push({ user_id: u.id, email: u.email, plus: paid.has(u.id) });
    if (users.length < 1000) break;
  }
  return out;
}

async function prefsFor(userId: string) {
  const cols = "weekly,alerts,unsub_token,last_sent_at,alerts_sent_at";
  let [p] = await db(`email_prefs?user_id=eq.${userId}&select=${cols}`);
  if (!p) [p] = await db(`email_prefs?on_conflict=user_id&select=${cols}`, { method: "POST", prefer: "resolution=ignore-duplicates,return=representation", body: { user_id: userId } }) ?? [];
  if (!p) [p] = await db(`email_prefs?user_id=eq.${userId}&select=${cols}`);
  return p as { weekly: boolean; alerts: boolean; unsub_token: string; last_sent_at: string | null; alerts_sent_at: string | null };
}

async function mail(to: string, m: { subject: string; html: string }, unsub: string) {
  if (!RESEND) throw new Error("RESEND_API_KEY is not set");
  if (!allowed(to)) throw new Error("held: no sending domain yet");
  const r = await fetch("https://api.resend.com/emails", {
    method: "POST", headers: { Authorization: `Bearer ${RESEND}`, "Content-Type": "application/json" },
    body: JSON.stringify({ from: FROM, to: [to], subject: m.subject, html: m.html, headers: { "List-Unsubscribe": `<${unsub}>`, "List-Unsubscribe-Post": "List-Unsubscribe=One-Click" } }),
  });
  if (!r.ok) throw new Error(`resend ${r.status}: ${(await r.text()).slice(0, 200)}`);
  await new Promise((ok) => setTimeout(ok, 150)); // Resend allows 10 requests a second
}

// Posts as the emails show them: headline as written, a link to the post, its first source.
async function postsSince(since: string, kinds: string[], goalIds?: number[]) {
  const goals: Any[] = await db("goals?status=eq.ready&select=id,handle");
  const handle = new Map(goals.map((g) => [g.id, g.handle]));
  const ids = goalIds ? goalIds.filter((id) => handle.has(id)) : [...handle.keys()];
  if (!ids.length) return [];
  const rows: Any[] = await db(`posts?created_at=gte.${since}&kind=in.(${kinds.join(",")})&goal_id=in.(${ids.join(",")})&select=id,goal_id,kind,headline,body,sources,media,created_at&order=created_at.desc&limit=200`);
  return rows.map((p) => {
    const s = (p.sources ?? [])[0];
    // Photos only when the media function checked them (v2 images), always with their credit.
    const m = p.media?.v === 2 && p.media?.kind === "image" && /^https:\/\//.test(p.media?.url ?? "") && p.media?.credit ? p.media : null;
    const post: Post = { id: p.id, goal: handle.get(p.goal_id), kind: p.kind, headline: p.headline, why: whyLine(p.body), url: `${SITE}#/p/${p.id}`,
      source: s?.url ? { label: s.venue || host(s.url) || "Source", url: s.url } : undefined,
      photo: m ? { url: m.url, credit: m.credit, license: m.license, source_url: m.source_url } : undefined };
    return { ...post, kind: p.kind as string, body: String(p.body ?? ""), goal_id: p.goal_id as number };
  });
}

// This week's email: A if the brief's hook checks out, else B.
async function weeklyContent(force?: string) {
  const since = new Date(Date.now() - 7 * DAY).toISOString();
  const posts = await postsSince(since, ["advance", "setback", "promise", "solved", "bottleneck"]);
  const [brief] = await db(`briefs?created_at=gte.${new Date(Date.now() - 8 * DAY).toISOString()}&select=week,content&order=created_at.desc&limit=1`);
  const c = brief?.content ?? {}, byId = new Map(posts.map((p) => [p.id, p]));
  const weekOf = new Date(brief?.week ?? Date.now() - 6 * DAY).toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" });
  const h = c.hook, main = h && byId.get(h.post_id);
  const more = (h?.more_ids ?? []).map((id: number) => byId.get(id)).filter((p: Any) => p && p.id !== main?.id).slice(0, 4);
  const mainText = main ? `${main.headline} ${main.body}` : "";
  const okA = main && String(h.value).length <= 14 && numbersIn(h.value).length > 0 &&
    backed(`${h.value} ${h.line} ${h.catch ?? ""} ${h.subject}`, mainText) &&
    backed(h.preview, mainText, ...more.map((p: Any) => `${p.headline} ${p.body}`));
  if ((okA && force !== "scoreboard") || (okA && force === "number")) {
    return { mode: "number" as const, weekOf, value: h.value, line: h.line, catch: h.catch ?? null, subject: h.subject, preview: h.preview, post: main, more };
  }
  const pick = (id: number | null | undefined, kind: string) => (id && byId.get(id)?.kind === kind ? byId.get(id) : undefined);
  const S = c.scoreboard ?? {};
  const win = pick(S.win_id, "advance") ?? posts.find((p) => p.kind === "advance");
  const flop = pick(S.flop_id, "setback") ?? posts.find((p) => p.kind === "setback");
  const wrong = pick(S.wrong_id, "promise");
  const counts = { advance: posts.filter((p) => p.kind === "advance").length, setback: posts.filter((p) => p.kind === "setback").length, promise: posts.filter((p) => p.kind === "promise").length };
  const used = new Set([win?.id, flop?.id, wrong?.id]);
  const notable = (S.more_ids ?? []).map((id: number) => byId.get(id)).filter((p: Any) => p && !used.has(p.id)).slice(0, 2);
  return {
    mode: "scoreboard" as const, weekOf, counts, win, flop, wrong, more: notable, why: okA ? "forced" : h ? "hook failed the number check" : "no hook this week",
    subject: `This week: ${counts.advance} step${counts.advance === 1 ? "" : "s"} forward, ${counts.setback} setback${counts.setback === 1 ? "" : "s"}`,
    preview: win ? `Best: ${win.headline}` : "The week in progress on Parallax.",
  };
}

const unsubUrl = (token: string, what = "") => `${FN}?action=unsub&t=${token}${what ? `&what=${what}` : ""}`;

async function sendWeekly(onlyOwner = false, mode?: string) {
  const content = await weeklyContent(mode);
  const everyone = (await people()).filter((p) => !onlyOwner || p.email.toLowerCase() === OWNER);
  const out = { mode: content.mode, sent: 0, held: 0, skipped: 0, failed: 0 };
  for (const p of everyone) {
    if (!allowed(p.email)) { out.held++; continue; }
    if (out.sent >= PER_RUN) { out.skipped++; continue; } // the catch-up run sends the rest
    try {
      const pr = await prefsFor(p.user_id);
      if (!onlyOwner && (!pr.weekly || (pr.last_sent_at && Date.now() - new Date(pr.last_sent_at).getTime() < 6 * DAY))) { out.skipped++; continue; }
      const m = weeklyEmail({ ...content, site: SITE, plus: p.plus, unsub: unsubUrl(pr.unsub_token), settings: `${SITE}#/settings`, address: ADDRESS } as Any);
      await mail(p.email, m, unsubUrl(pr.unsub_token));
      if (!onlyOwner) await db(`email_prefs?user_id=eq.${p.user_id}`, { method: "PATCH", prefer: "return=minimal", body: { last_sent_at: new Date().toISOString() } });
      out.sent++;
    } catch (e) { out.failed++; console.error("weekly:", e instanceof Error ? e.message.slice(0, 160) : e); }
  }
  return out;
}

// The goals a member follows: follows, plus their Plus watchlist.
async function followed(userId: string): Promise<number[]> {
  const [f, wl, goals] = await Promise.all([
    db(`follows?user_id=eq.${userId}&select=goal_id`),
    db(`watchlists?user_id=eq.${userId}&select=goals`).catch(() => []),
    db("goals?status=eq.ready&select=id,slug"),
  ]);
  const bySlug = new Map(goals.map((g: Any) => [g.slug, g.id]));
  return [...new Set([...f.map((x: Any) => x.goal_id), ...(wl[0]?.goals ?? []).map((s: string) => bySlug.get(s)).filter(Boolean)])] as number[];
}

async function alertFor(userId: string, since: string) {
  const ids = await followed(userId);
  const posts = await postsSince(since, ALERT_KINDS, ids);
  // Solved and new bottlenecks first, then setbacks and promise checks, then advances; at most 5.
  const rank = (k: string) => ALERT_KINDS.indexOf(k);
  const top = [...posts].sort((a, b) => rank(a.kind) - rank(b.kind)).slice(0, 5);
  const updates: Update[] = top;
  return { updates, more: posts.length - top.length };
}

async function sendAlerts(onlyOwner = false) {
  const plus = (await people()).filter((p) => p.plus && (!onlyOwner || p.email.toLowerCase() === OWNER));
  const out = { sent: 0, held: 0, skipped: 0, failed: 0, quiet: 0 };
  const date = new Date().toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "Europe/Paris" });
  for (const p of plus) {
    if (!allowed(p.email)) { out.held++; continue; }
    if (out.sent >= PER_RUN) { out.skipped++; continue; }
    try {
      const pr = await prefsFor(p.user_id);
      if (!onlyOwner && (!pr.alerts || (pr.alerts_sent_at && Date.now() - new Date(pr.alerts_sent_at).getTime() < 20 * 3600_000))) { out.skipped++; continue; }
      // Since the last alert email, at most a day back (a test looks 3 days back so it has something to show).
      const floor = Date.now() - (onlyOwner ? 3 : 1) * DAY;
      const since = new Date(Math.max(floor, pr.alerts_sent_at && !onlyOwner ? new Date(pr.alerts_sent_at).getTime() : 0)).toISOString();
      const { updates } = await alertFor(p.user_id, since);
      if (!updates.length) { out.quiet++; continue; }
      const unsub = unsubUrl(pr.unsub_token, "alerts");
      await mail(p.email, alertEmail({ site: SITE, date, updates, unsub, settings: `${SITE}#/settings`, address: ADDRESS }), unsub);
      if (!onlyOwner) await db(`email_prefs?user_id=eq.${p.user_id}`, { method: "PATCH", prefer: "return=minimal", body: { alerts_sent_at: new Date().toISOString() } });
      out.sent++;
    } catch (e) { out.failed++; console.error("alerts:", e instanceof Error ? e.message.slice(0, 160) : e); }
  }
  return out;
}

// The owner's own email, as a web page (admin only).
async function preview(kind: string, mode?: string) {
  const me = (await people()).find((p) => p.email.toLowerCase() === OWNER);
  if (!me) return null;
  const pr = await prefsFor(me.user_id);
  if (kind === "alerts") {
    const { updates } = await alertFor(me.user_id, new Date(Date.now() - 3 * DAY).toISOString());
    return updates.length ? alertEmail({ site: SITE, date: "Preview", updates, unsub: unsubUrl(pr.unsub_token, "alerts"), settings: `${SITE}#/settings`, address: ADDRESS }) : { subject: "No updates", html: "<p>No updates on your goals in the last 3 days.</p>" };
  }
  return weeklyEmail({ ...(await weeklyContent(mode)), site: SITE, plus: me.plus, unsub: unsubUrl(pr.unsub_token), settings: `${SITE}#/settings`, address: ADDRESS } as Any);
}

Deno.serve(async (req) => {
  const url = new URL(req.url), q = url.searchParams;
  const body = req.method === "POST" ? await req.json().catch(() => ({})) : {};
  const action = q.get("action") ?? body.action;
  try {
    if (action === "unsub") {
      const tok = q.get("t") ?? body.t ?? "", alerts = (q.get("what") ?? body.what) === "alerts";
      if (!/^[0-9a-f-]{36}$/i.test(tok)) return page("That link doesn’t look right", "Open the unsubscribe link from your latest Parallax email.");
      const done = await db(`email_prefs?unsub_token=eq.${tok}`, { method: "PATCH", prefer: "return=representation", body: { [alerts ? "alerts" : "weekly"]: false, updated_at: new Date().toISOString() } });
      return done?.length ? page(alerts ? "Alert emails are off" : "You’re unsubscribed", alerts ? "You won’t get emails about the goals you follow any more. Turn them back on any time in Settings." : "You won’t get the weekly Parallax email any more. You can turn it back on in Settings.") : page("Link not found", "This link has expired. You can change your emails in Settings.");
    }
    if (!ADMIN || req.headers.get("x-parallax-admin") !== ADMIN) return json({ error: "not allowed" }, 403);
    const kind = q.get("kind") ?? body.kind ?? "weekly", mode = q.get("mode") ?? body.mode;
    if (action === "preview") {
      const m = await preview(kind, mode);
      if (!m) return json({ error: "no account with the owner's address" }, 404);
      return new Response(m.html, { headers: { "Content-Type": "text/html; charset=utf-8", "x-subject": encodeURIComponent(m.subject) } });
    }
    if (action === "test") return json(kind === "alerts" ? await sendAlerts(true) : await sendWeekly(true, mode));
    if (action === "send") return json(await sendWeekly());
    if (action === "alerts") return json(await sendAlerts());
    return json({ error: "unknown action" }, 400);
  } catch (e) {
    console.error("digest failed:", e instanceof Error ? e.message : e);
    return json({ error: e instanceof Error ? e.message.slice(0, 300) : "failed" }, 500);
  }
});
