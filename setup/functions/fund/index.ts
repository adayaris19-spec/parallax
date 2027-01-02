// PARALLAX fund — Supabase Edge Function named `fund`. "Back a problem".
//
// Teams (labs, nonprofits, researchers) raise money for problems in a goal's tree. Each team has
// its own Stripe account (Stripe Connect, Express); a backer's payment goes to the team, and
// Parallax keeps 5% as an application fee. Parallax never holds the money.
//
// POST {action, ...} with the person's access token:
//   team_get                     my team, its listings, and a fresh payouts status from Stripe
//   team_save {name, kind, website, about, country}
//   team_onboard                 a Stripe link to verify the team and add its bank account
//   team_dashboard               a link to the team's Stripe dashboard (payouts, tax forms)
//   claim {slug, node_key, plan, target_cents?}   list a problem the team is working on
//   unclaim {id}
//   back {team_problem_id, amount_cents, cover_fees, anonymous, display_name, message}
//                                a Stripe Checkout link; signing in is optional for backers
//   approve {team_id}            admin only (header x-parallax-admin); a team that came through a claim
//                                needs an approved claim first
//
// Claiming a team Parallax already shows (#/claim/<key>, schema-team-claims.sql):
//   claim_view {key}             public: what Parallax shows about the team, and whether it is claimed
//   claim_start {key, person_name, person_role, legal_name, kind, tax_id, evidence_url, country}
//                                signed in, step 1: creates the team and a draft claim (domain and tax-ID checks)
//   claim_submit {accept_terms, terms_version}
//                                step 4: records the terms, sends the claim for review, emails the owner a link
//   team_onboard {back: 'claim'} returns from Stripe to the claim page instead of #/team
//   claim_review {id, sig, verdict?: 'approve'|'reject', note?}
//                                the owner's review page (#/claim-review/<id>/<sig>); without a verdict it
//                                returns the claim. Approving marks the team approved.
//   sig = HMAC-SHA256(ADMIN_TOKEN, "team-claim:<id>"), first 32 hex characters, as in goal-review.
//
// Secrets: STRIPE_SECRET_KEY, ADMIN_TOKEN. Optional: SITE_URL, PARALLAX_FEE_BPS (default 500 = 5%),
// RESEND_API_KEY + REVIEW_EMAIL (else CONTACT_EMAIL) + DIGEST_FROM for the owner's claim notice.

import Stripe from "npm:stripe@22.6.2";

const SB = Deno.env.get("SUPABASE_URL")!;
const SRK = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const SITE = Deno.env.get("SITE_URL") ?? "https://adayaris19-spec.github.io/parallax/";
const ADMIN = Deno.env.get("ADMIN_TOKEN") ?? "";
const FEE_BPS = Number(Deno.env.get("PARALLAX_FEE_BPS") ?? "500");
const MIN = 500, MAX = 1_000_000; // $5 to $10,000
const RESEND = Deno.env.get("RESEND_API_KEY") ?? "";
const REVIEW_TO = Deno.env.get("REVIEW_EMAIL") ?? Deno.env.get("CONTACT_EMAIL") ?? "";
const FROM = Deno.env.get("DIGEST_FROM") ?? "Parallax <onboarding@resend.dev>";
export const TERMS_VERSION = "2026-12-28";
const KINDS = ["lab", "nonprofit", "company", "individual", "fro", "open_science"];

let client: Stripe | null = null;
const stripe = () => (client ??= new Stripe(Deno.env.get("STRIPE_SECRET_KEY")!.trim(), { httpClient: Stripe.createFetchHttpClient() }));

const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type, x-parallax-admin",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};
const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { ...CORS, "Content-Type": "application/json" } });
class Oops extends Error { constructor(msg: string, public status = 400) { super(msg); } }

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

async function userFrom(req: Request): Promise<{ id: string; email: string } | null> {
  const token = (req.headers.get("authorization") ?? "").replace(/^Bearer\s+/i, "");
  if (!token) return null;
  const r = await fetch(`${SB}/auth/v1/user`, { headers: { apikey: SRK, Authorization: `Bearer ${token}` } });
  if (!r.ok) return null;
  const u = await r.json().catch(() => null);
  return typeof u?.id === "string" ? { id: u.id, email: u.email ?? "" } : null;
}

// Card fees the backer can choose to cover, so the team still gets its full 95%.
export const coverFor = (cents: number) => Math.ceil(cents * 0.029 + 30);
export const feeFor = (cents: number) => Math.round(cents * FEE_BPS / 10_000);

const str = (v: unknown, max: number) => String(v ?? "").trim().slice(0, max);
const esc = (s: unknown) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!);

async function sign(id: number) {
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(ADMIN), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const mac = new Uint8Array(await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(`team-claim:${id}`)));
  return [...mac].map((b) => b.toString(16).padStart(2, "0")).join("").slice(0, 32);
}
const same = (a: string, b: string) => a.length === b.length && [...a].reduce((d, c, i) => d | (c.charCodeAt(0) ^ b.charCodeAt(i)), 0) === 0;
export const emailDomain = (email: string) => email.toLowerCase().split("@")[1] ?? "";
export const domainMatches = (email: string, domains: string[]) => {
  const d = emailDomain(email);
  return !!d && domains.some((x) => d === x.toLowerCase() || d.endsWith(`.${x.toLowerCase()}`));
};
export const digits = (s: string) => s.replace(/\D/g, "");

// What Parallax shows about a claimable team: its profile, the problems we link to it, its grants.
async function claimProfile(key: string) {
  const p = (await db(`claim_profiles?key=eq.${encodeURIComponent(key)}&select=*`))[0];
  if (!p) return null;
  const links = await db(`claim_profile_problems?key=eq.${encodeURIComponent(key)}&select=goal_id,node_key,source`);
  const goalIds = [...new Set(links.map((l: { goal_id: number }) => l.goal_id))];
  const goals = goalIds.length ? await db(`goals?id=in.(${goalIds.join(",")})&select=id,slug,handle,name`) : [];
  const nodes = goalIds.length ? await db(`nodes?goal_id=in.(${goalIds.join(",")})&select=goal_id,key,title,plain_title,status`) : [];
  // deno-lint-ignore no-explicit-any
  const problems = links.map((l: any) => {
    // deno-lint-ignore no-explicit-any
    const g = goals.find((x: any) => x.id === l.goal_id), n = nodes.find((x: any) => x.goal_id === l.goal_id && x.key === l.node_key);
    return g && n ? { slug: g.slug, handle: g.handle, goal: g.name, node_key: n.key, title: n.plain_title || n.title, status: n.status, source: l.source } : null;
  }).filter(Boolean);
  const grants = p.grant_recipient
    ? await db(`grant_awards?recipient=eq.${encodeURIComponent(p.grant_recipient)}&select=award_id,agency,amount,start_date,description,url&order=amount.desc.nullslast`)
    : [];
  // Several goals can list the same award; show it once.
  const seen = new Set<string>();
  // deno-lint-ignore no-explicit-any
  const uniq = grants.filter((a: any) => !seen.has(a.award_id) && seen.add(a.award_id));
  const status = (await db(`claim_status?key=eq.${encodeURIComponent(key)}&select=status`))[0]?.status ?? "open";
  const { grant_recipient: _r, created_at: _c, ...pub } = p;
  return { profile: pub, problems, grants: uniq, status };
}

async function notifyOwner(id: number, p: { name: string }, c: Record<string, unknown>) {
  if (!RESEND || !REVIEW_TO || !ADMIN) return false;
  const link = `${SITE.replace(/\/?$/, "/")}#/claim-review/${id}/${await sign(id)}`;
  const row = (k: string, v: unknown) => `<tr><td style="color:#666;padding:4px 12px 4px 0">${k}</td><td style="padding:4px 0">${esc(v)}</td></tr>`;
  const html = `<div style="font-family:system-ui,sans-serif;font-size:15px;line-height:1.5;color:#111">
    <p><b>${esc(p.name)}</b> was claimed on Parallax. Nothing is public until you approve.</p>
    <table>${row("Person", `${c.person_name}, ${c.person_role}`)}${row("Email", c.email)}${row("Email domain matches", c.domain_match ? "yes" : "no")}
    ${row("Legal name", c.legal_name)}${row("Tax ID", c.tax_id || "not given")}${row("Tax ID matches our list", c.ein_match ? "yes" : "no")}${row("Evidence", c.evidence_url || "none")}</table>
    <p><a href="${link}" style="display:inline-block;background:#111;color:#fff;padding:10px 18px;border-radius:999px;text-decoration:none">Review the claim</a></p></div>`;
  const r = await fetch("https://api.resend.com/emails", {
    method: "POST", headers: { Authorization: `Bearer ${RESEND}`, "Content-Type": "application/json" },
    body: JSON.stringify({ from: FROM, to: [REVIEW_TO], subject: `Team claim: ${p.name}. Approve?`, html }),
  });
  if (!r.ok) console.error("claim notice failed:", r.status);
  return r.ok;
}
const myTeam = async (uid: string) => (await db(`teams?owner=eq.${uid}&select=*`))[0] ?? null;

// Ask Stripe whether the team can receive money yet, and remember the answer.
// deno-lint-ignore no-explicit-any
async function refreshPayouts(team: any) {
  if (!team?.stripe_account_id) return team;
  const acct = await stripe().accounts.retrieve(team.stripe_account_id);
  const ready = !!acct.details_submitted && acct.capabilities?.transfers === "active";
  if (ready !== team.payouts_ready) await db(`teams?id=eq.${team.id}`, { method: "PATCH", body: { payouts_ready: ready } });
  return { ...team, payouts_ready: ready, needs: acct.requirements?.currently_due?.length ?? 0 };
}

function stripeMessage(e: unknown): string {
  // deno-lint-ignore no-explicit-any
  const err = e as any;
  if (String(err?.message ?? "").includes("signed up for Connect")) return "Stripe Connect is not switched on for this Stripe account yet.";
  if (err?.type?.startsWith?.("Stripe")) return `Stripe: ${String(err.message).slice(0, 200)}`;
  return "";
}

async function handle(req: Request) {
  const body = await req.json().catch(() => ({}));
  const action = String(body.action ?? "");

  if (action === "approve") {
    if (!ADMIN || req.headers.get("x-parallax-admin") !== ADMIN) throw new Oops("not allowed", 403);
    const t = (await db(`teams?id=eq.${encodeURIComponent(body.team_id)}&select=id,claim_key`))[0];
    if (!t) throw new Oops("No such team.", 404);
    if (t.claim_key && body.approved !== false) {
      const ok = (await db(`team_claims?team_id=eq.${t.id}&status=eq.approved&select=id`)).length;
      if (!ok) throw new Oops("This team came through a claim: approve the claim first.", 409);
    }
    await db(`teams?id=eq.${t.id}`, { method: "PATCH", body: { approved: body.approved !== false } });
    return { ok: true };
  }

  if (action === "claim_view") {
    const v = await claimProfile(str(body.key, 80));
    if (!v) throw new Oops("We couldn't find that team.", 404);
    return { ...v, terms_version: TERMS_VERSION, fee_percent: FEE_BPS / 100 };
  }

  if (action === "claim_review") {
    const id = Number(body.id);
    const admin = !!ADMIN && req.headers.get("x-parallax-admin") === ADMIN;
    if (!ADMIN || !Number.isInteger(id) || (!admin && !same(String(body.sig ?? ""), await sign(id)))) throw new Oops("This review link is not valid.", 403);
    const c = (await db(`team_claims?id=eq.${id}&select=*`))[0];
    if (!c) throw new Oops("That claim was not found.", 404);
    const verdict = String(body.verdict ?? "");
    if (verdict === "approve" || verdict === "reject") {
      if (c.status !== "pending") throw new Oops(`This claim was already ${c.status}.`, 409);
      const status = verdict === "approve" ? "approved" : "rejected";
      await db(`team_claims?id=eq.${id}`, { method: "PATCH", body: { status, review_note: str(body.note, 500), reviewed_at: new Date().toISOString() } });
      // Listings go public only when Stripe has also verified the team (row security checks both).
      await db(`teams?id=eq.${c.team_id}`, { method: "PATCH", body: { approved: status === "approved" } });
      return { ok: true, status };
    }
    const team = (await db(`teams?id=eq.${c.team_id}&select=name,kind,country,payouts_ready,approved`))[0];
    const listings = await db(`team_problems?team_id=eq.${c.team_id}&status=eq.active&select=node_title,plan,target_cents`);
    const shown = await claimProfile(c.claim_key);
    return { claim: c, team, listings, shown };
  }

  const user = await userFrom(req);

  // Step 1 of the claim: who you are. Creates the team and a draft claim; the owner hears nothing yet.
  if (action === "claim_start") {
    if (!user) throw new Oops("Sign in first.", 401);
    const key = str(body.key, 80);
    const p = (await db(`claim_profiles?key=eq.${encodeURIComponent(key)}&select=*`))[0];
    if (!p) throw new Oops("We couldn't find that team.", 404);
    const person_name = str(body.person_name, 80), person_role = str(body.person_role, 80), legal_name = str(body.legal_name, 120);
    if (person_name.length < 2) throw new Oops("Add your name.");
    if (person_role.length < 2) throw new Oops("Add your role at the team.");
    if (legal_name.length < 2) throw new Oops("Add the team's legal name.");
    const evidence_url = str(body.evidence_url, 300);
    if (evidence_url && !/^https:\/\//i.test(evidence_url)) throw new Oops("The evidence link should start with https://");
    const kind = KINDS.includes(body.kind) ? body.kind : p.kind;
    const country = /^[A-Z]{2}$/.test(String(body.country)) ? body.country : "US";
    const tax_id = str(body.tax_id, 30);
    let team = await myTeam(user.id);
    if (team?.claim_key && team.claim_key !== key) throw new Oops("Your account already runs another team. Sign in with a different email for this one.", 409);
    const live = (await db(`team_claims?claim_key=eq.${encodeURIComponent(key)}&status=in.(pending,approved)&select=id,user_id`))[0];
    if (live && live.user_id !== user.id) throw new Oops("Someone has already claimed this team. If that's wrong, tell us and we'll look into it.", 409);
    if (team?.stripe_account_id && team.country !== country) throw new Oops("The country can't change after payouts are set up.");
    const fields = { name: p.name.slice(0, 80), kind, website: p.website, country, claim_key: key };
    if (team) await db(`teams?id=eq.${team.id}`, { method: "PATCH", body: fields });
    else team = (await db("teams", { method: "POST", prefer: "return=representation", body: { owner: user.id, about: String(p.summary).slice(0, 600), ...fields } }))[0];
    const claim = {
      person_name, person_role, email: user.email, domain_match: domainMatches(user.email, p.domains ?? []),
      legal_name, tax_id, ein_match: !!p.ein && digits(tax_id) === p.ein, evidence_url,
    };
    const mine = (await db(`team_claims?team_id=eq.${team.id}&claim_key=eq.${encodeURIComponent(key)}&order=created_at.desc&limit=1&select=id,status`))[0];
    // A sent claim can't be edited before review; a draft (or a rejected claim, followed by a new one) can.
    if (mine?.status === "pending" || mine?.status === "approved") return { ok: true, id: mine.id, status: mine.status, ...claim };
    if (mine?.status === "draft") await db(`team_claims?id=eq.${mine.id}`, { method: "PATCH", body: claim });
    const id = mine?.status === "draft" ? mine.id
      : (await db("team_claims", { method: "POST", prefer: "return=representation", body: { claim_key: key, team_id: team.id, user_id: user.id, ...claim } }))[0].id;
    return { ok: true, id, status: "draft", domain_match: claim.domain_match, ein_match: claim.ein_match };
  }

  // Step 4: accept the terms and send the claim for the owner's review.
  if (action === "claim_submit") {
    if (!user) throw new Oops("Sign in first.", 401);
    if (!body.accept_terms || body.terms_version !== TERMS_VERSION) throw new Oops("Please read and accept the current terms.");
    const team = await myTeam(user.id);
    const c = team ? (await db(`team_claims?team_id=eq.${team.id}&order=created_at.desc&limit=1&select=*`))[0] : null;
    if (!team || !c) throw new Oops("Start with step 1.");
    if (c.status !== "draft") return { ok: true, id: c.id, status: c.status };
    const live = (await db(`team_claims?claim_key=eq.${encodeURIComponent(c.claim_key)}&status=in.(pending,approved)&select=id`))[0];
    if (live) throw new Oops("Someone has already claimed this team. If that's wrong, tell us and we'll look into it.", 409);
    const now = new Date().toISOString();
    await db(`teams?id=eq.${team.id}`, { method: "PATCH", body: { terms_version: TERMS_VERSION, terms_accepted_at: now } });
    await db(`team_claims?id=eq.${c.id}&status=eq.draft`, { method: "PATCH", body: { status: "pending", submitted_at: now } });
    const p = (await db(`claim_profiles?key=eq.${encodeURIComponent(c.claim_key)}&select=name`))[0];
    const emailed = await notifyOwner(c.id, p, c).catch(() => false);
    return { ok: true, id: c.id, status: "pending", emailed };
  }

  if (!Deno.env.get("STRIPE_SECRET_KEY")) throw new Oops("Payments are not switched on yet.", 503);

  if (action === "back") {
    // Backing waits for the business to be registered (the owner, Jan 2): Parallax's 5% is business income. No
    // checkout unless site_config fund_checkout is 'on' (a missing row counts as off). Checked here, not only in the site.
    const fundOn = String((await db("site_config?key=eq.fund_checkout&select=value").catch(() => []))?.[0]?.value ?? "off").trim().toLowerCase() === "on";
    if (!fundOn) throw new Oops("Backing a team isn’t open yet.", 403);
    const amount = Math.round(Number(body.amount_cents));
    if (!Number.isFinite(amount) || amount < MIN || amount > MAX) throw new Oops("Choose an amount between $5 and $10,000.");
    const tp = (await db(`team_problems?id=eq.${Number(body.team_problem_id)}&status=eq.active&select=id,goal_id,node_key,node_title,team_id`))[0];
    if (!tp) throw new Oops("That listing is no longer raising money.", 404);
    let team = (await db(`teams?id=eq.${tp.team_id}&select=*`))[0];
    team = await refreshPayouts(team);
    if (!team?.approved || !team.payouts_ready || !team.stripe_account_id) throw new Oops("This team cannot receive money right now.", 409);
    const goal = (await db(`goals?id=eq.${tp.goal_id}&select=slug,handle`))[0];
    const cover = body.cover_fees ? coverFor(amount) : 0;
    const fee = feeFor(amount);
    const row = (await db("backings", {
      method: "POST", prefer: "return=representation",
      body: {
        team_problem_id: tp.id, user_id: user?.id ?? null, amount_cents: amount, cover_cents: cover, fee_cents: fee,
        anonymous: !!body.anonymous, display_name: str(body.display_name, 60), message: str(body.message, 280),
      },
    }))[0];
    const back = `${SITE}#/g/${encodeURIComponent(goal.slug)}/tree/${encodeURIComponent(tp.node_key)}`;
    const session = await stripe().checkout.sessions.create({
      mode: "payment",
      line_items: [
        { quantity: 1, price_data: { currency: "usd", unit_amount: amount, product_data: { name: `Back: ${tp.node_title}`.slice(0, 250), description: `For ${team.name}, working on this problem for @${goal.handle} on Parallax.` } } },
        ...(cover ? [{ quantity: 1, price_data: { currency: "usd", unit_amount: cover, product_data: { name: "Card fees, so the team gets the full amount" } } }] : []),
      ],
      payment_intent_data: {
        application_fee_amount: fee + cover,
        transfer_data: { destination: team.stripe_account_id },
        metadata: { backing_id: String(row.id), team_problem_id: String(tp.id) },
        description: `Parallax: ${tp.node_title}`.slice(0, 300),
      },
      customer_email: user?.email || undefined,
      metadata: { kind: "backing", backing_id: String(row.id) },
      success_url: `${back}/backed`,
      cancel_url: back,
    });
    await db(`backings?id=eq.${row.id}`, { method: "PATCH", body: { stripe_session_id: session.id } });
    return { url: session.url };
  }

  if (!user) throw new Oops("Sign in first.", 401);

  if (action === "team_get") {
    let team = await myTeam(user.id);
    if (team) team = await refreshPayouts(team).catch(() => team);
    const listings = team ? await db(`team_problems?team_id=eq.${team.id}&select=id,goal_id,node_key,node_title,plan,target_cents,status,created_at&order=created_at.desc`) : [];
    const totals = listings.length ? await db(`team_problem_funding?team_problem_id=in.(${listings.map((l: { id: number }) => l.id).join(",")})`) : [];
    if (team) { team.has_stripe = !!team.stripe_account_id; delete team.stripe_account_id; }
    const claim = team?.claim_key ? (await db(`team_claims?team_id=eq.${team.id}&select=id,claim_key,status,person_name,person_role,legal_name,tax_id,evidence_url,domain_match,ein_match,created_at,submitted_at,reviewed_at&order=created_at.desc&limit=1`))[0] ?? null : null;
    return { team, listings, totals, claim, fee_percent: FEE_BPS / 100 };
  }

  if (action === "team_save") {
    const name = str(body.name, 80);
    if (name.length < 2) throw new Oops("Add your team's name.");
    const kind = KINDS.includes(body.kind) ? body.kind : "lab";
    const country = /^[A-Z]{2}$/.test(String(body.country)) ? body.country : "US";
    const website = str(body.website, 200);
    if (website && !/^https?:\/\//i.test(website)) throw new Oops("The website should start with https://");
    const fields = { name, kind, website, about: str(body.about, 600), country };
    const team = await myTeam(user.id);
    if (team?.stripe_account_id && team.country !== country) throw new Oops("The country can't change after payouts are set up.");
    if (team) await db(`teams?id=eq.${team.id}`, { method: "PATCH", body: fields });
    else await db("teams", { method: "POST", prefer: "return=minimal", body: { owner: user.id, ...fields } });
    return { ok: true };
  }

  const team = await myTeam(user.id);
  if (!team) throw new Oops("Create your team first.");

  if (action === "team_onboard") {
    let acct = team.stripe_account_id;
    if (!acct) {
      const a = await stripe().accounts.create({
        type: "express",
        country: team.country,
        email: user.email || undefined,
        capabilities: { transfers: { requested: true } },
        business_profile: { name: team.name, url: team.website || undefined, product_description: "Research toward goals listed on Parallax" },
        metadata: { team_id: team.id },
      });
      acct = a.id;
      await db(`teams?id=eq.${team.id}`, { method: "PATCH", body: { stripe_account_id: acct } });
    }
    // From the claim page, Stripe sends the team back there (step 3); otherwise to #/team.
    const back = body.back === "claim" && team.claim_key ? `#/claim/${encodeURIComponent(team.claim_key)}/pick` : "#/team/ready";
    const again = body.back === "claim" && team.claim_key ? `#/claim/${encodeURIComponent(team.claim_key)}/pay` : "#/team/again";
    const link = await stripe().accountLinks.create({ account: acct, type: "account_onboarding", return_url: `${SITE}${back}`, refresh_url: `${SITE}${again}` });
    return { url: link.url };
  }

  if (action === "team_dashboard") {
    if (!team.stripe_account_id) throw new Oops("Set up payouts first.");
    const l = await stripe().accounts.createLoginLink(team.stripe_account_id);
    return { url: l.url };
  }

  if (action === "claim") {
    const goal = (await db(`goals?slug=eq.${encodeURIComponent(str(body.slug, 80))}&status=eq.ready&select=id`))[0];
    if (!goal) throw new Oops("That goal was not found.");
    const node = (await db(`nodes?goal_id=eq.${goal.id}&key=eq.${encodeURIComponent(str(body.node_key, 40))}&parent_key=not.is.null&select=key,title,status`))[0];
    if (!node) throw new Oops("That problem was not found.");
    if (node.status === "solved") throw new Oops("That problem is already solved.");
    const plan = str(body.plan, 800);
    if (plan.length < 20) throw new Oops("Say in a sentence or two what the money will do (at least 20 characters).");
    const target = body.target_cents ? Math.round(Number(body.target_cents)) : null;
    if (target != null && (!Number.isFinite(target) || target < 50000 || target > 100000000)) throw new Oops("A target should be between $500 and $1,000,000, or left empty.");
    await db("team_problems?on_conflict=team_id,goal_id,node_key", {
      method: "POST", prefer: "resolution=merge-duplicates,return=minimal",
      body: { team_id: team.id, goal_id: goal.id, node_key: node.key, node_title: node.title.slice(0, 300), plan, target_cents: target, status: "active" },
    });
    return { ok: true };
  }

  if (action === "unclaim") {
    await db(`team_problems?id=eq.${Number(body.id)}&team_id=eq.${team.id}`, { method: "PATCH", body: { status: "closed" } });
    return { ok: true };
  }

  throw new Oops("Unknown action.");
}

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: CORS });
  if (req.method !== "POST") return json({ error: "POST only" }, 405);
  try {
    return json(await handle(req));
  } catch (e) {
    if (e instanceof Oops) return json({ error: e.message }, e.status);
    const msg = stripeMessage(e);
    console.error("fund failed:", msg || (e instanceof Error ? e.message : e));
    return json({ error: msg || "Something went wrong. Please try again." }, msg ? 400 : 500);
  }
});
