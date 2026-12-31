// PARALLAX every-webhook — Supabase Edge Function named `every-webhook` (Verify JWT OFF: Every.org
// calls it). Every.org's partner webhook reports each completed donation made through a Parallax
// donate link; this records it so goal pages show a live total. The address carries a private key
// (app_config.every_webhook_key) so nobody else can add donations:
//   https://<project>.supabase.co/functions/v1/every-webhook?key=<every_webhook_key>
// Parallax never holds the money: Every.org takes it and pays the nonprofit.

const SB = Deno.env.get("SUPABASE_URL")!;
const SRK = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });

async function db1(path: string, init: { method?: string; body?: unknown; prefer?: string } = {}) {
  const r = await fetch(`${SB}/rest/v1/${path}`, {
    method: init.method ?? "GET",
    headers: { apikey: SRK, Authorization: `Bearer ${SRK}`, "Content-Type": "application/json", ...(init.prefer ? { Prefer: init.prefer } : {}) },
    body: init.body === undefined ? undefined : JSON.stringify(init.body),
  });
  const text = await r.text();
  if (!r.ok) throw new Error(`database ${r.status}: ${text.slice(0, 200)}`);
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
function metadata(m: any): Record<string, string> {
  if (!m) return {};
  if (typeof m === "object") return m;
  try { return JSON.parse(atob(String(m))); } catch { /* not base64 */ }
  try { return JSON.parse(String(m)); } catch { return {}; }
}

Deno.serve(async (req) => {
  if (req.method !== "POST") return json({ error: "POST only" }, 405);
  const key = new URL(req.url).searchParams.get("key") ?? "";
  const want = (await db(`app_config?key=eq.every_webhook_key&select=value`).catch(() => []))[0]?.value;
  if (!want || key !== want) return json({ error: "not allowed" }, 403);
  // deno-lint-ignore no-explicit-any
  const d: any = await req.json().catch(() => null);
  if (!d?.chargeId) return json({ error: "no charge" }, 400);
  const meta = metadata(d.partnerMetadata);
  const goals = meta.goal ? await db(`goals?slug=eq.${encodeURIComponent(meta.goal)}&select=id`) : [];
  const amount = Math.round(Number(String(d.amount ?? "0").replace(/[^0-9.]/g, "")) * 100);
  const name = [d.firstName, d.lastName].filter(Boolean).join(" ").trim();
  // "Your Parallax": a signed-in donor's private reference (never their email), so the gift shows on
  // their own page. Only a well-formed UUID is kept.
  const ref = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(String(meta.u ?? "")) ? String(meta.u).toLowerCase() : null;
  await db("donations?on_conflict=charge_id", {
    method: "POST", prefer: "resolution=merge-duplicates,return=minimal",
    body: {
      charge_id: String(d.chargeId), goal_id: goals[0]?.id ?? null, ein: d.toNonprofit?.ein ? String(d.toNonprofit.ein).replace(/\D/g, "") : null,
      org_name: d.toNonprofit?.name ?? null, amount_cents: amount, donor_name: name || null, frequency: d.frequency ?? null,
      ...(ref ? { user_ref: ref } : {}),
      status: String(d.status ?? "completed").toLowerCase().includes("fail") ? "failed" : "completed",
    },
  });
  return json({ ok: true });
});
