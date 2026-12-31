// PARALLAX goal-review — Supabase Edge Function named `goal-review`. The owner's OK for new goals.
//
// A suggested goal is mapped as a draft (goals.review = 'pending', schema-new-goals.sql). When map-goal
// has finished it and drafted its kit (why + briefing cards 2 and 5), it calls this function, which
// emails the owner: "New goal: X. Here's its briefing. Approve?". The email's button opens the draft on
// the site (#/review/<slug>/<sig>): the goal page and briefing exactly as they would go public, with
// Approve and Reject. The page, not a bare link, does the approving, so a mail scanner that opens
// links can't approve anything.
//
//   POST {"action":"notify","slug"}               admin header: send (or resend) the review email
//   POST {"action":"get","slug","sig"}            the draft, for the review page
//   POST {"action":"approve"|"reject","slug","sig"}
//
// sig = HMAC-SHA256(ADMIN_TOKEN, "goal-review:<slug>"), first 32 hex characters. Only someone with the
// email (or the admin token) has it.
// Approve: the goal goes public (review 'approved', status 'ready'), its why is set from the kit, its
// opening posts are published, and cost estimates and videos start. Reject: it stays hidden for good.
//
// Secrets: ADMIN_TOKEN, RESEND_API_KEY; REVIEW_EMAIL (optional, else CONTACT_EMAIL) is where notices go;
// DIGEST_FROM is the sender, as for the weekly email. Deploy with verify_jwt false.
const SB = Deno.env.get("SUPABASE_URL")!;
const SRK = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const ADMIN = Deno.env.get("ADMIN_TOKEN") ?? "";
const RESEND = Deno.env.get("RESEND_API_KEY") ?? "";
const TO = Deno.env.get("REVIEW_EMAIL") ?? Deno.env.get("CONTACT_EMAIL") ?? "";
const FROM = Deno.env.get("DIGEST_FROM") ?? "Parallax <onboarding@resend.dev>";
const SITE = (Deno.env.get("SITE_URL") ?? "https://adayaris19-spec.github.io/parallax/").replace(/\/?$/, "/");

declare const EdgeRuntime: { waitUntil(p: Promise<unknown>): void } | undefined;

const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type, x-parallax-admin",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};
const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { ...CORS, "Content-Type": "application/json" } });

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

async function sign(slug: string) {
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(ADMIN), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const mac = new Uint8Array(await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(`goal-review:${slug}`)));
  return [...mac].map((b) => b.toString(16).padStart(2, "0")).join("").slice(0, 32);
}
function same(a: string, b: string) {
  if (a.length !== b.length) return false;
  let d = 0;
  for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return d === 0;
}

const esc = (s: unknown) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]!));
const host = (u: string) => { try { return new URL(u).hostname.replace(/^www\./, ""); } catch { return u; } };

// deno-lint-ignore no-explicit-any
type Any = any;
const COLS = "id,slug,handle,name,summary,requested_as,status,stage,review,kit,work,bottleneck_key,horizon_low,horizon_high,error,created_at,review_sent_at";

async function goalBySlug(slug: string): Promise<Any> {
  return (await db(`goals?slug=eq.${encodeURIComponent(slug)}&select=${COLS}`))?.[0] ?? null;
}

function emailHtml(g: Any, leaves: Any[], bn: Any, link: string) {
  const k = g.kit ?? {}, B = k.briefing ?? {}, w = B.why, why = k.why, eff = B.efforts?.items ?? [];
  const p = (t: string) => `<p style="margin:0 0 12px;line-height:1.5;color:#3C3F45">${t}</p>`;
  const h = (t: string) => `<div style="font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:#8A8D93;margin:18px 0 6px">${t}</div>`;
  const a = (u: string, t: string) => `<a href="${esc(u)}" style="color:#3D4BF2">${esc(t)}</a>`;
  const checks = (k.checks ?? []) as Any[];
  return `<!doctype html><html><body style="margin:0;background:#FAFAF9;font-family:-apple-system,Segoe UI,Roboto,Arial,sans-serif;color:#111214">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td align="center" style="padding:24px 12px">
<table role="presentation" width="100%" style="max-width:560px;background:#fff;border:1px solid #E6E6E3;border-radius:14px"><tr><td style="padding:24px">
<div style="font-size:13px;color:#8A8D93">Parallax · new goal for review</div>
<h1 style="font-size:22px;margin:6px 0 4px">New goal: ${esc(g.name)}</h1>
${p(`Here’s its briefing. Approve? ${g.requested_as ? `Someone searched for “${esc(g.requested_as)}”.` : ""} @${esc(g.handle)} · ${leaves.length} problems mapped${bn ? `; the bottleneck: ${esc(bn.title)}` : ""}.`)}
${k.error ? p(`<b style="color:#B42318">The kit could not be drafted:</b> ${esc(k.error)}`) : ""}
${h("1 · The goal")}${p(esc(B.dream || g.summary || ""))}
${h("2 · Why it matters")}${w ? `<div style="font-size:30px;font-weight:700;font-family:ui-monospace,Menlo,monospace">${esc(w.value)}</div>${p(`${esc(w.label)}<br>Source: ${a(w.url, w.source)}`)}` : p("<i>No number passed the source check, so this card is left out.</i>")}
${h("Why it matters (goal page)")}${why ? p(`${esc(why.today)}<br>Source: ${a(why.url, why.source)}<br>If it’s solved: ${(why.changes ?? []).map(esc).join(" · ")}`) : p("<i>No sourced line passed the check; the section stays empty.</i>")}
${h("5 · What’s being done about it")}${eff.length ? `<ul style="padding-left:18px;margin:0 0 12px;color:#3C3F45;line-height:1.5">${eff.map((x: Any) => `<li><b>${esc(x.name)}</b>: ${esc(x.what)} ${a(x.url, host(x.url))}</li>`).join("")}</ul>` : p("<b>No funded effort targets this yet</b>")}
${h("Link checks")}<ul style="padding-left:18px;margin:0 0 12px;color:#3C3F45;font-size:13px;line-height:1.5">${checks.map((c) => `<li>${c.ok ? "✓" : "✗ dropped:"} ${esc(c.for)}: ${esc(host(c.url))} (${esc(c.how)})</li>`).join("") || "<li>none</li>"}</ul>
<p style="margin:22px 0 8px"><a href="${esc(link)}/approve" style="display:inline-block;background:#3D4BF2;color:#fff;text-decoration:none;padding:12px 22px;border-radius:999px;font-weight:600">Approve</a>
<a href="${esc(link)}" style="display:inline-block;margin-left:8px;color:#3D4BF2;text-decoration:none;padding:12px 14px;font-weight:600">Look first, or reject</a></p>
${p(`<span style="font-size:12px">Approve opens the draft and makes it public in one tap. It stays hidden until then. Anyone with these links can approve or reject, so don’t forward this email.</span>`)}
</td></tr></table></td></tr></table></body></html>`;
}

async function notify(g: Any) {
  if (!RESEND) throw new Error("RESEND_API_KEY is not set");
  if (!TO) throw new Error("no REVIEW_EMAIL or CONTACT_EMAIL secret");
  const leaves = await db(`nodes?goal_id=eq.${g.id}&parent_key=not.is.null&select=key,title`);
  const bn = leaves.find((l: Any) => l.key === g.bottleneck_key);
  const link = `${SITE}#/review/${encodeURIComponent(g.slug)}/${await sign(g.slug)}`;
  const r = await fetch("https://api.resend.com/emails", {
    method: "POST", headers: { Authorization: `Bearer ${RESEND}`, "Content-Type": "application/json" },
    body: JSON.stringify({ from: FROM, to: [TO], subject: `New goal: ${g.name}. Approve?`, html: emailHtml(g, leaves, bn, link) }),
  });
  if (!r.ok) throw new Error(`resend ${r.status}: ${(await r.text()).slice(0, 200)}`);
  await db(`goals?id=eq.${g.id}`, { method: "PATCH", prefer: "return=minimal", body: { review_sent_at: new Date().toISOString() } });
}

// The draft as the site's goal page reads it (parallax_goal_open, run here past the public filter).
async function draft(g: Any) {
  const rpc = (fn: string, body: unknown) => db(`rpc/${fn}`, { method: "POST", body });
  const open = await rpc("parallax_goal_open", { s: g.slug });
  if (open?.goal) {
    open.page = await rpc("parallax_goal_page", { gid: g.id });
    open.goal.why = g.kit?.why ?? null;
    open.briefing = g.kit?.briefing ?? null;
  }
  return { review: g.review, status: g.status, stage: g.stage, kit: g.kit, posts: g.work?.posts ?? [], open };
}

async function approve(g: Any) {
  const now = new Date().toISOString();
  const posts = (g.work?.posts ?? []).map((p: Any) => ({ ...p, goal_id: g.id }));
  if (posts.length) await db("posts", { method: "POST", prefer: "return=minimal", body: posts });
  await db(`goals?id=eq.${g.id}&review=eq.pending`, {
    method: "PATCH", prefer: "return=minimal",
    body: { review: "approved", status: "ready", why: g.kit?.why ?? null, work: null, mapped_at: now, pulsed_at: now, reviewed_at: now, updated_at: now },
  });
  // As map-goal did for public goals: cost estimates and the first videos start now.
  const kick = Promise.all(["costs", "reels"].map((fn) => fetch(`${SB}/functions/v1/${fn}`, {
    method: "POST", headers: { Authorization: `Bearer ${SRK}`, "Content-Type": "application/json", "x-parallax-admin": ADMIN },
    body: JSON.stringify({ slug: g.slug }),
  }).catch(() => {})));
  if (typeof EdgeRuntime !== "undefined") EdgeRuntime.waitUntil(kick);
}

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: CORS });
  if (req.method !== "POST") return json({ error: "POST only" }, 405);
  try {
    const body = await req.json().catch(() => ({}));
    const slug = String(body.slug ?? "").slice(0, 80);
    const admin = ADMIN !== "" && req.headers.get("x-parallax-admin") === ADMIN;
    if (!ADMIN) return json({ error: "not configured" }, 500);
    const g = slug ? await goalBySlug(slug) : null;
    if (!g || g.review === "approved" && body.action === "notify") return json({ error: "no draft with that name" }, 404);

    if (body.action === "notify") {
      if (!admin) return json({ error: "not allowed" }, 403);
      if (g.status !== "review") return json({ error: `not ready for review (${g.status}/${g.stage})` }, 409);
      await notify(g);
      return json({ sent: true });
    }
    if (!admin && !same(String(body.sig ?? ""), await sign(g.slug))) return json({ error: "This review link is not valid." }, 403);
    if (body.action === "get") return json(await draft(g));
    if (body.action === "approve" || body.action === "reject") {
      if (g.review !== "pending") return json({ review: g.review, note: `Already ${g.review}.` });
      if (g.status !== "review") return json({ error: "This goal is still being mapped." }, 409);
      if (body.action === "approve") await approve(g);
      else await db(`goals?id=eq.${g.id}&review=eq.pending`, { method: "PATCH", prefer: "return=minimal", body: { review: "rejected", status: "rejected", reviewed_at: new Date().toISOString() } });
      return json({ review: body.action === "approve" ? "approved" : "rejected", slug: g.slug });
    }
    return json({ error: "unknown action" }, 400);
  } catch (e) {
    return json({ error: e instanceof Error ? e.message.slice(0, 300) : String(e) }, 500);
  }
});
