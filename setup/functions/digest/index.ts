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
// Visitors without an account (Design, Jan 2: the weekly email, double opt-in; setup/schema-digest-subscribers.sql):
//   POST {"action":"subscribe","email","source"?,"hp"?,"weekly"?}   public: stores the request and emails a confirm link.
//        source "plus-waitlist" is the Plus waitlist (the owner, Jan 2), with the weekly email only if weekly is true;
//        any other source is the weekly email
//   GET/POST ?action=confirm&t=<token>                   the link in that email: the address gets the Monday email
//   GET/POST ?action=unsubscribe&t=<token>               the link in every visitor email: deletes the address
// The public calls answer {"ok":true} whatever happened (the links answer with a page), so nobody can learn whether an
// address is signed up. "hp" is a honeypot field people never see: if it's filled, nothing happens. At most
// SIGNUPS_PER_HOUR calls an hour from one IP address, counted by a salted one-way hash of it (kept a day), at most
// NEW_PER_HOUR new sign-ups an hour in all, and at most CONFIRMS_PER_DAY confirmation emails a day in all, so Monday's
// email stays inside Resend's free 100 a day.
// Deploy with verify_jwt false (the unsubscribe link is opened from an email).
import { weeklyEmail, alertEmail, confirmEmail, textOf, numbersIn, backed, whyLine, type Post, type Update } from "./email.ts";

const SB = Deno.env.get("SUPABASE_URL")!;
const SRK = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const ADMIN = Deno.env.get("ADMIN_TOKEN") ?? "";
const RESEND = Deno.env.get("RESEND_API_KEY") ?? "";
const DOMAIN = (Deno.env.get("EMAIL_DOMAIN") ?? "").trim();
const FROM = DOMAIN ? `Parallax <hello@${DOMAIN}>` : (Deno.env.get("DIGEST_FROM") ?? "Parallax <onboarding@resend.dev>");
const OWNER = (Deno.env.get("REVIEW_EMAIL") ?? Deno.env.get("CONTACT_EMAIL") ?? "").trim().toLowerCase();
const ADDRESS = Deno.env.get("DIGEST_ADDRESS") ?? ""; // postal address for the footer (US anti-spam law)
const REPLY_TO = /^[^\s@<>]+@[^\s@<>]+\.[a-z]{2,}$/i.test((Deno.env.get("REPLY_TO") ?? "").trim()) ? (Deno.env.get("REPLY_TO") ?? "").trim() : "";
const SITE = (Deno.env.get("SITE_URL") ?? "https://parallaxprogress.com/").replace(/\/?$/, "/");
const FN = `${SB}/functions/v1/digest`;
const PAID = ["active", "trialing", "past_due", "comp"]; // past_due: a grace period while Stripe retries a failed payment
const DAY = 86_400_000;
const PER_RUN = Number(Deno.env.get("EMAILS_PER_RUN") ?? "90"); // Resend free plan: 100 a day
const ALERT_KINDS = ["solved", "bottleneck", "setback", "promise", "advance"];
const allowed = (to: string) => !!DOMAIN || (!!OWNER && to.toLowerCase() === OWNER);
// NEW_PER_HOUR: new pending sign-ups an hour in all, whoever sends them (QA, Jan 2): a script can't fill the day's
// confirmations and push real sign-ups past their 7 days.
const NEW_PER_HOUR = Number(Deno.env.get("SIGNUPS_NEW_PER_HOUR") ?? "50");
const SIGNUPS_PER_HOUR = 5, CONFIRMS_PER_DAY = Number(Deno.env.get("CONFIRMS_PER_DAY") ?? "10");
const EMAIL_RE = /^[^\s@<>()[\]\\,;:"]{1,64}@[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$/;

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
  digest_subscribers: "email", promises: "id", pulse_jobs: "batch_id", push_subscriptions: "endpoint", records: "id", trial_pipeline: "goal_id,nct", visuals: "id",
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
    // A plain-text part next to the HTML, and a Reply-To only if REPLY_TO names a mailbox that exists (Jan 2,
    // deliverability). The List-Unsubscribe address is the function itself (mail clients POST to it directly).
    body: JSON.stringify({ from: FROM, to: [to], subject: m.subject, html: m.html, text: textOf(m.html), ...(REPLY_TO ? { reply_to: REPLY_TO } : {}),
      headers: { "List-Unsubscribe": `<${unsub}>`, "List-Unsubscribe-Post": "List-Unsubscribe=One-Click" } }),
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
    // A calm subject the same every week, numbers in the body (Jan 2, deliverability: Gmail put a numbers-in-the-subject
    // test in spam). The brief's hook opens the preview line instead.
    return { mode: "number" as const, weekOf, value: h.value, line: h.line, catch: h.catch ?? null, subject: WEEKLY_SUBJECT, preview: [h.subject, h.preview].filter(Boolean).join(". "), post: main, more };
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
    subject: WEEKLY_SUBJECT,
    preview: win ? `Best: ${win.headline}` : "The week in progress on Parallax.",
  };
}

const WEEKLY_SUBJECT = "Your week on Parallax: what moved";
// The links shown in an email's body open on the site's own address (index.html emailLinkView), whose button posts here
// (Jan 2, deliverability). The List-Unsubscribe header keeps this function's own address, for one-click POSTs.
const siteLink = (action: "confirm" | "unsubscribe" | "unsub", token: string, what = "") => `${SITE}#/email/${action}/${token}${what ? `/${what}` : ""}`;
const unsubUrl = (token: string, what = "") => `${FN}?action=unsub&t=${token}${what ? `&what=${what}` : ""}`;

async function sendWeekly(onlyOwner = false, mode?: string) {
  const content = await weeklyContent(mode);
  const everyone = (await people()).filter((p) => !onlyOwner || p.email.toLowerCase() === OWNER);
  const out = { mode: content.mode, sent: 0, held: 0, skipped: 0, failed: 0, visitors: 0 };
  for (const p of everyone) {
    if (!allowed(p.email)) { out.held++; continue; }
    if (out.sent >= PER_RUN) { out.skipped++; continue; } // the catch-up run sends the rest
    try {
      const pr = await prefsFor(p.user_id);
      if (!onlyOwner && (!pr.weekly || (pr.last_sent_at && Date.now() - new Date(pr.last_sent_at).getTime() < 6 * DAY))) { out.skipped++; continue; }
      const m = weeklyEmail({ ...content, site: SITE, plus: p.plus, unsub: siteLink("unsub", pr.unsub_token), settings: `${SITE}#/settings`, address: ADDRESS } as Any);
      await mail(p.email, m, unsubUrl(pr.unsub_token));
      if (!onlyOwner) await db(`email_prefs?user_id=eq.${p.user_id}`, { method: "PATCH", prefer: "return=minimal", body: { last_sent_at: new Date().toISOString() } });
      out.sent++;
    } catch (e) { out.failed++; console.error("weekly:", e instanceof Error ? e.message.slice(0, 160) : e); }
  }
  // Confirmed visitors get the free version (Design, Jan 2), inside the same daily budget as accounts. An address that
  // also has an account gets only the account's email.
  if (!onlyOwner) {
    const accounts = new Set(everyone.map((p) => p.email.toLowerCase()));
    const subs: { email: string; token: string; last_sent_at: string | null }[] = await db(`digest_subscribers?status=eq.confirmed&weekly=is.true&select=email,token,last_sent_at&order=confirmed_at.asc&limit=20000`).catch(() => []);
    for (const s of subs) {
      if (accounts.has(s.email)) { out.skipped++; continue; }
      if (!allowed(s.email)) { out.held++; continue; }
      if (s.last_sent_at && Date.now() - new Date(s.last_sent_at).getTime() < 6 * DAY) { out.skipped++; continue; }
      if (out.sent >= PER_RUN) { out.skipped++; continue; } // the catch-up run sends the rest
      try {
        const u = visitorUnsub(s.token);
        await mail(s.email, weeklyEmail({ ...content, site: SITE, plus: false, visitor: true, unsub: siteLink("unsubscribe", s.token), settings: SITE, address: ADDRESS } as Any), u);
        await db(`digest_subscribers?token=eq.${s.token}`, { method: "PATCH", prefer: "return=minimal", body: { last_sent_at: new Date().toISOString() } });
        out.sent++; out.visitors++;
      } catch (e) { out.failed++; console.error("weekly visitor:", e instanceof Error ? e.message.slice(0, 160) : e); }
    }
    await purgeVisitors().catch(() => {});
  }
  return out;
}

// ---- Visitors: the weekly email and the Plus waitlist by address, double opt-in (Design, Jan 2; the owner, Jan 2:
// Plus is a waitlist until the business is registered). One row per address (digest_subscribers). What it gets is two
// flags, weekly and plus_waitlist, each turned on only by confirming; add_weekly and add_waitlist are what it asked for
// and hasn't confirmed. Asking for something new on a confirmed address sends a new confirmation, so nobody can put
// someone else's address on a list. See the header and the schema files.
const CORS = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "POST, OPTIONS", "Access-Control-Allow-Headers": "content-type" };
const okPublic = () => new Response(JSON.stringify({ ok: true }), { headers: { "Content-Type": "application/json", ...CORS } });
const ago = (ms: number) => new Date(Date.now() - ms).toISOString();
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const confirmUrl = (token: string) => `${FN}?action=confirm&t=${token}`;
const visitorUnsub = (token: string) => `${FN}?action=unsubscribe&t=${token}`;
type Sub = { email: string; token: string; status: string; confirm_sent_at: string | null; weekly: boolean; plus_waitlist: boolean; add_weekly: boolean; add_waitlist: boolean };
const SUB_COLS = "email,token,status,confirm_sent_at,weekly,plus_waitlist,add_weekly,add_waitlist";
// What the address will get once it confirms: what it has, plus what it asked for.
const wants = (r: Sub) => ({ weekly: r.weekly || r.add_weekly, waitlist: r.plus_waitlist || r.add_waitlist });
// The caller's IP address only as a salted one-way hash (the service key is the salt: secret, and never stored).
async function ipHash(req: Request) {
  // The address the platform saw, not one the caller wrote (QA, Jan 2): proxies append to x-forwarded-for, so its FIRST
  // entry can be set by anyone; the last one, or the platform's own headers, can't.
  const xff = (req.headers.get("x-forwarded-for") ?? "").split(",").map((s) => s.trim()).filter(Boolean);
  const ip = req.headers.get("cf-connecting-ip") || req.headers.get("x-real-ip") || xff[xff.length - 1] || "unknown";
  const d = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(`${SRK}|${ip}`));
  return [...new Uint8Array(d)].map((b) => b.toString(16).padStart(2, "0")).join("");
}
// Unconfirmed addresses go 7 days after their confirmation email was actually sent. One that never got an email
// (sending held: no EMAIL_DOMAIN yet, or the day's cap) stays until its email goes out, then gets its own 7 days (the
// Manager, Jan 2, #375: held sign-ups were being deleted before anyone could confirm). The same for a request on a
// confirmed address: dropped 7 days after the confirmation for it was sent. The rate-limit rows go after a day.
async function purgeVisitors() {
  const week = ago(7 * DAY);
  await db(`digest_subscribers?status=eq.pending&confirm_sent_at=lt.${week}`, { method: "DELETE", prefer: "return=minimal" });
  // PostgREST can't compare two columns: the requests whose email went out after they were made are picked here.
  const open: { token: string; asked_at: string | null; confirm_sent_at: string | null }[] = await db(`digest_subscribers?status=eq.confirmed&confirm_sent_at=lt.${week}&or=(add_weekly.is.true,add_waitlist.is.true)&select=token,asked_at,confirm_sent_at&limit=1000`);
  for (const r of open.filter((x) => x.confirm_sent_at && (!x.asked_at || Date.parse(x.confirm_sent_at) >= Date.parse(x.asked_at))))
    await db(`digest_subscribers?token=eq.${r.token}`, { method: "PATCH", prefer: "return=minimal", body: { add_weekly: false, add_waitlist: false, asked_at: null } });
  await db(`digest_signup_hits?at=lt.${ago(DAY)}`, { method: "DELETE", prefer: "return=minimal" });
}
// One confirmation email, if sending is allowed (EMAIL_DOMAIN) and today's cap isn't reached. False: it waits for the
// daily run (sendPendingConfirms), which sends held ones oldest first once sending is on.
async function sendConfirm(r: Sub) {
  if (!RESEND || !allowed(r.email)) return false;
  const today: unknown[] = await db(`digest_subscribers?confirm_sent_at=gte.${ago(DAY)}&select=email&limit=${CONFIRMS_PER_DAY}`);
  if (today.length >= CONFIRMS_PER_DAY) return false;
  // A confirmed address is asked only about what's new; a new one about everything it asked for.
  const ask = r.status === "confirmed" ? { weekly: r.add_weekly, waitlist: r.add_waitlist } : wants(r);
  await mail(r.email, confirmEmail({ site: SITE, confirm: siteLink("confirm", r.token), address: ADDRESS, ...ask }), visitorUnsub(r.token));
  await db(`digest_subscribers?token=eq.${r.token}`, { method: "PATCH", prefer: "return=minimal", body: { confirm_sent_at: new Date().toISOString() } });
  return true;
}
// deno-lint-ignore no-explicit-any
async function subscribe(body: any, req: Request) {
  if (String(body.hp ?? "").trim()) return; // the honeypot: a bot filled the hidden field
  const email = String(body.email ?? "").trim().toLowerCase();
  if (email.length < 6 || email.length > 254 || !EMAIL_RE.test(email)) return;
  const source = String(body.source ?? "").toLowerCase().replace(/[^a-z0-9_-]/g, "").slice(0, 40) || null;
  // The Plus waitlist form sends source "plus-waitlist", and weekly: true if its box is ticked; every other form is the
  // weekly email.
  const waitlist = source === "plus-waitlist", weekly = waitlist ? body.weekly === true : true;
  const who = await ipHash(req);
  const recent: unknown[] = await db(`digest_signup_hits?ip_hash=eq.${who}&at=gte.${ago(3_600_000)}&select=at&limit=${SIGNUPS_PER_HOUR}`);
  await db("digest_signup_hits", { method: "POST", prefer: "return=minimal", body: { ip_hash: who } });
  if (recent.length >= SIGNUPS_PER_HOUR) return;
  await purgeVisitors().catch(() => {});
  const sel = `digest_subscribers?email=eq.${encodeURIComponent(email)}&select=${SUB_COLS}`;
  let [row]: Sub[] = await db(sel);
  if (row) {
    // Only what it doesn't already have (or hasn't already asked for) counts as new.
    const addW = weekly && !row.weekly && !row.add_weekly, addL = waitlist && !row.plus_waitlist && !row.add_waitlist;
    if (addW || addL) {
      const [next]: Sub[] = await db(`digest_subscribers?token=eq.${row.token}&select=${SUB_COLS}`, { method: "PATCH", prefer: "return=representation",
        body: { ...(addW ? { add_weekly: true } : {}), ...(addL ? { add_waitlist: true } : {}), asked_at: new Date().toISOString() } });
      row = next ?? row;
    } else if (row.status === "confirmed") return; // it already has all of it: nothing is sent, and the answer is the same
  } else {
    const lastHour: unknown[] = await db(`digest_subscribers?status=eq.pending&created_at=gte.${ago(3_600_000)}&select=email&limit=${NEW_PER_HOUR}`);
    if (lastHour.length >= NEW_PER_HOUR) return;
    [row] = (await db(`digest_subscribers?on_conflict=email&select=${SUB_COLS}`, { method: "POST", prefer: "resolution=ignore-duplicates,return=representation",
      body: { email, source, add_weekly: weekly, add_waitlist: waitlist, asked_at: new Date().toISOString() } })) ?? [];
    if (!row) [row] = await db(sel);
  }
  if (!row) return;
  if (row.confirm_sent_at && Date.now() - new Date(row.confirm_sent_at).getTime() < DAY) return; // one confirmation a day
  if (row.status === "pending" || row.add_weekly || row.add_waitlist) await sendConfirm(row);
}
// The daily run sends confirmations that had to wait (no sending domain yet, or the day's cap), oldest first, inside
// CONFIRMS_PER_DAY: first new addresses never emailed, then confirmed ones with a request whose email hasn't gone out
// (the Manager, Jan 2, #375: once EMAIL_DOMAIN is set, every held sign-up gets its email, a day's cap at a time).
async function sendPendingConfirms() {
  await purgeVisitors();
  const held: Sub[] = await db(`digest_subscribers?status=eq.pending&confirm_sent_at=is.null&select=${SUB_COLS}&order=created_at.asc&limit=${CONFIRMS_PER_DAY}`);
  const asks: (Sub & { asked_at: string | null })[] = await db(`digest_subscribers?status=eq.confirmed&or=(add_weekly.is.true,add_waitlist.is.true)&select=${SUB_COLS},asked_at&order=asked_at.asc&limit=1000`);
  const todo = [...held, ...asks.filter((r) => !(r.confirm_sent_at && r.asked_at && Date.parse(r.confirm_sent_at) >= Date.parse(r.asked_at)))];
  let sent = 0, waiting = 0;
  for (const r of todo) {
    if (sent >= CONFIRMS_PER_DAY) { waiting++; continue; }
    if (await sendConfirm(r).catch(() => false)) sent++; else waiting++;
  }
  const backlog: unknown[] = await db(`digest_subscribers?status=eq.pending&confirm_sent_at=is.null&select=email&limit=1000`);
  return { confirms_sent: sent, confirms_waiting: waiting, held_signups: backlog.length };
}
// What the pages say the address gets.
const gets = (w: { weekly: boolean; waitlist: boolean }) => w.waitlist && w.weekly ? "a place on the Parallax Plus waitlist (one email when Plus opens) and the weekly email on Mondays"
  : w.waitlist ? "a place on the Parallax Plus waitlist: one email when Plus opens, nothing else" : "the weekly Parallax email on Mondays";
// The confirm and unsubscribe links. Opening one shows a button and the button does it (a POST): mail scanners open
// links by themselves, and must not confirm or unsubscribe anyone. The one-click List-Unsubscribe POST works directly.
// Does it (a POST): "confirmed" | "expired" for confirm, "unsubscribed" for unsubscribe.
async function visitorAct(action: string, token: string) {
  if (!UUID.test(token)) return "expired";
  if (action === "unsubscribe") { await db(`digest_subscribers?token=eq.${token}`, { method: "DELETE", prefer: "return=minimal" }); return "unsubscribed"; }
  const [row]: Sub[] = await db(`digest_subscribers?token=eq.${token}&select=${SUB_COLS}`);
  if (!row) return "expired";
  const w = wants(row);
  await db(`digest_subscribers?token=eq.${token}`, { method: "PATCH", prefer: "return=minimal",
    body: { status: "confirmed", confirmed_at: new Date().toISOString(), weekly: w.weekly, plus_waitlist: w.waitlist, add_weekly: false, add_waitlist: false, asked_at: null } });
  return "confirmed";
}
async function visitorLink(action: string, token: string, method: string) {
  if (!UUID.test(token)) return page("That link doesn’t look right", "Open the link from your latest Parallax email.");
  const self = action === "confirm" ? confirmUrl(token) : visitorUnsub(token);
  const button = (label: string) => `<form method="post" action="${self}"><button style="font:600 16px/1 -apple-system,Segoe UI,Roboto,Arial,sans-serif;background:#3D4BF2;color:#fff;border:0;border-radius:999px;padding:14px 22px;cursor:pointer">${label}</button></form>`;
  const [row]: Sub[] = await db(`digest_subscribers?token=eq.${token}&select=${SUB_COLS}`);
  if (action === "confirm") {
    if (!row) return page("That link has expired", "Unconfirmed sign-ups are deleted after 7 days. Sign up again on Parallax to get a new link.");
    const w = wants(row);
    if (method !== "POST") return page("Confirm your email", `Confirm to get ${gets(w)}.</p>${button("Confirm my email")}<p style="color:#3C3F45">`);
    await visitorAct("confirm", token);
    return page("You’re in", `You’ll get ${gets(w)}. Every email has a link to unsubscribe, which deletes your address.`);
  }
  if (method !== "POST") return page("Unsubscribe from Parallax", `You’ll stop getting Parallax emails${row?.plus_waitlist ? " and leave the Plus waitlist" : ""}, and your address is deleted.</p>${button("Unsubscribe")}<p style="color:#3C3F45">`);
  await visitorAct("unsubscribe", token);
  return page("You’re unsubscribed", "Your address is deleted. You won’t get Parallax emails any more.");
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
      await mail(p.email, alertEmail({ site: SITE, date, updates, unsub: siteLink("unsub", pr.unsub_token, "alerts"), settings: `${SITE}#/settings`, address: ADDRESS }), unsub);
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
  if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: CORS });
  try {
    if (action === "subscribe") {
      // Always the same answer, whatever happened (a bad address, a bot, a repeat, an error).
      if (req.method === "POST") await subscribe(body, req).catch((e) => console.error("subscribe:", e instanceof Error ? e.message.slice(0, 160) : e));
      // sending: whether confirmation emails go out at all yet (EMAIL_DOMAIN), so the form can say "check your inbox"
      // or "we'll email you" (Design, Jan 2). The same for every address: it says nothing about any one of them.
      return new Response(JSON.stringify({ ok: true, sending: DOMAIN ? "live" : "held" }), { headers: { "Content-Type": "application/json", ...CORS } });
    }
    // The site's own email-link page (index.html emailLinkView) posts JSON and shows the answer itself: Supabase serves a
    // function's HTML as plain text (QA, Jan 2). A form POST (old links, mail clients' one-click) still gets the page.
    const jsonPost = req.method === "POST" && (req.headers.get("content-type") ?? "").includes("application/json");
    const answer = (result: string) => new Response(JSON.stringify({ ok: true, result }), { headers: { "Content-Type": "application/json", ...CORS } });
    if (action === "confirm" || action === "unsubscribe") {
      const tok = q.get("t") ?? body.t ?? "";
      return jsonPost ? answer(await visitorAct(action, tok)) : await visitorLink(action, tok, req.method);
    }
    if (action === "unsub") {
      const tok = q.get("t") ?? body.t ?? "", alerts = (q.get("what") ?? body.what) === "alerts";
      if (jsonPost) {
        if (!/^[0-9a-f-]{36}$/i.test(tok)) return answer("expired");
        const done = await db(`email_prefs?unsub_token=eq.${tok}`, { method: "PATCH", prefer: "return=representation", body: { [alerts ? "alerts" : "weekly"]: false, updated_at: new Date().toISOString() } });
        return answer(done?.length ? (alerts ? "off" : "unsubscribed") : "expired");
      }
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
    if (action === "alerts") return json({ ...(await sendAlerts()), ...(await sendPendingConfirms().catch((e) => ({ confirms_error: e instanceof Error ? e.message.slice(0, 120) : "failed" }))) });
    return json({ error: "unknown action" }, 400);
  } catch (e) {
    console.error("digest failed:", e instanceof Error ? e.message : e);
    return json({ error: e instanceof Error ? e.message.slice(0, 300) : "failed" }, 500);
  }
});
