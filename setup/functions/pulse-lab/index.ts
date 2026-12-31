// PARALLAX pulse-lab — Supabase Edge Function named `pulse-lab`. Admin-only experiments on pulse, never on
// the live feed (it writes nothing but its own ai_usage rows).
//
// Haiku first pass (Finance plan, Dec 27): could a cheap model pre-screen each check's new papers, so the full
// model reads only the ones that might matter? For recent pulse checks, Haiku sees exactly what the full model
// saw (each problem and its new papers) and flags the papers that might move a problem. We compare with the
// papers the full model actually turned into posts.
//   recall  = posted papers that Haiku flagged / all posted papers   (must be near 100%)
//   kept    = papers Haiku flagged / all papers                      (the full model's input would shrink to this)
//
//   POST {"action":"haiku-test","jobs"?:24,"budget"?:1.5}  with header x-parallax-admin
//
// Budget facts relevance (Manager, Dec 29): many budget_facts rows were tagged to goals they aren't about (MOXIE on
// carbon removal, KRUSTY on clean water). A word rule kept 380 rows (setup/schema-budget-fact-reviews.sql); for each
// other row on a live goal, Sonnet reads the goal's problems and says whether the fact is about them. Verdicts go to
// budget_fact_reviews only; budget_facts is never touched here (setup/budget-facts-relevance-*.sql applies them).
//   POST {"action":"budget-relevance","budget"?:0.4}
// Deploy with verify_jwt true (it is called with the service key or the admin header only).
import Anthropic from "npm:@anthropic-ai/sdk@1.3.0";
import { betaZodOutputFormat } from "npm:@anthropic-ai/sdk@1.3.0/helpers/beta/zod";
import { z } from "npm:zod@4.6.7";

const SB = Deno.env.get("SUPABASE_URL")!;
const SRK = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const ADMIN = Deno.env.get("ADMIN_TOKEN") ?? "";
const CHEAP = Deno.env.get("PULSE_CHEAP_MODEL") ?? "claude-haiku-5-5";
const claude = new Anthropic({ apiKey: Deno.env.get("ANTHROPIC_API_KEY") ?? "" });
const PRICE: Record<string, [number, number]> = { "claude-haiku-5-5": [0.1, 0.5], "claude-sonnet-5-6": [2, 10], "claude-opus-5-5": [4, 20] };
const json = (b: unknown, status = 200) => new Response(JSON.stringify(b, null, 1), { status, headers: { "Content-Type": "application/json" } });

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
function cost(m: Any, job = "pulse-lab") {
  const u = m?.usage ?? {}, [pi, po] = PRICE[String(m?.model ?? "").replace(/-\d{8}$/, "")] ?? PRICE[CHEAP] ?? [0.1, 0.5];
  const usd = ((u.input_tokens ?? 0) * pi + (u.output_tokens ?? 0) * po + (u.cache_read_input_tokens ?? 0) * pi * 0.1 + (u.cache_creation_input_tokens ?? 0) * pi * 1.25) / 1e6;
  db("ai_usage", { method: "POST", prefer: "return=minimal", body: { job, model: m?.model ?? null, input_tokens: u.input_tokens ?? 0, output_tokens: u.output_tokens ?? 0, cache_read: u.cache_read_input_tokens ?? 0, cache_write: u.cache_creation_input_tokens ?? 0, searches: 0, batch: false, cost_usd: Number(usd.toFixed(5)) } }).catch(() => {});
  return usd;
}

async function haikuTest(nJobs: number, budget: number) {
  const since = new Date(Date.now() - 21 * 864e5).toISOString();
  const jobs: Any[] = await db(`pulse_jobs?status=eq.done&created_at=gte.${since}&select=batch_id,goal_id,recs,by_leaf,created_at&order=created_at.desc&limit=200`);
  // Pair each check with the posts it produced: same goal, created within 3 hours after, citing its papers.
  const posts: Any[] = await db(`posts?created_at=gte.${since}&kind=in.(advance,setback,solved,bottleneck,forgotten)&select=goal_id,created_at,sources&limit=2000`);
  const withPosts = jobs.map((j) => {
    const ids = new Set(Object.keys(j.recs ?? {}));
    const t = new Date(j.created_at).getTime();
    const posted = new Set<string>();
    for (const p of posts) {
      const pt = new Date(p.created_at).getTime();
      if (p.goal_id !== j.goal_id || pt < t || pt > t + 3 * 3600_000) continue;
      for (const s of p.sources ?? []) if (ids.has(s.id)) posted.add(s.id);
    }
    return { j, posted };
  }).filter((x) => Object.keys(x.j.recs ?? {}).length > 0);
  // Mostly checks that produced posts (they measure recall), plus a few that didn't (they measure filtering).
  const sample = [...withPosts.filter((x) => x.posted.size).slice(0, Math.ceil(nJobs * 0.75)), ...withPosts.filter((x) => !x.posted.size).slice(0, Math.floor(nJobs * 0.25))];
  const nodes: Any[] = await db(`nodes?parent_key=not.is.null&goal_id=in.(${[...new Set(sample.map((x) => x.j.goal_id))].join(",") || 0})&select=goal_id,key,title,status`);
  let spend = 0, total = 0, flaggedAll = 0, postedAll = 0, caught = 0;
  const per: Any[] = [];
  for (const { j, posted } of sample) {
    if (spend > budget) break;
    const leaves = nodes.filter((n) => n.goal_id === j.goal_id);
    const blocks = leaves.filter((l) => j.by_leaf?.[l.key]?.length).map((l) => `PROBLEM ${l.key} [${l.status}] ${l.title}\n` +
      j.by_leaf[l.key].map((id: string) => { const r = j.recs[id]; return r ? `[${id}] ${r.title} (${r.year ?? "n.d."}) ${String(r.abstract ?? "").slice(0, 600)}` : ""; }).filter(Boolean).join("\n")).join("\n\n");
    let ids: string[] = [];
    try {
      const m = await claude.messages.create({
        model: CHEAP, max_tokens: 2000,
        output_config: { effort: "low", format: { type: "json_schema", schema: { type: "object", properties: { ids: { type: "array", items: { type: "string" } } }, required: ["ids"], additionalProperties: false } } },
        system: "You pre-screen new research papers for Parallax, a feed of progress on big goals. Be inclusive: a later, more careful reader decides.",
        messages: [{ role: "user", content: `Below are a goal's problems, each with new papers. List the ids of every paper that might report a real result moving its problem forward or back (a demonstrated advance, a failure or new obstacle, or a problem now solved). Leave out reviews that only restate known work, and off-topic papers. When unsure, include it.\n\n${blocks}\n\nReply as {"ids": [...]}.` }],
      // deno-lint-ignore no-explicit-any
      } as any);
      spend += cost(m);
      // deno-lint-ignore no-explicit-any
      const text = (m.content as any[]).filter((c) => c.type === "text").map((c) => c.text).join("");
      ids = (JSON.parse(text.slice(text.indexOf("{"), text.lastIndexOf("}") + 1)).ids ?? []).filter((id: string) => j.recs[id]);
    } catch (e) { per.push({ goal_id: j.goal_id, error: String(e).slice(0, 120) }); continue; }
    const n = Object.keys(j.recs).length, flagged = new Set(ids);
    const hit = [...posted].filter((id) => flagged.has(id)).length;
    total += n; flaggedAll += flagged.size; postedAll += posted.size; caught += hit;
    per.push({ goal_id: j.goal_id, at: j.created_at, papers: n, flagged: flagged.size, posted: posted.size, posted_flagged: hit, missed: [...posted].filter((id) => !flagged.has(id)).map((id) => j.recs[id]?.title?.slice(0, 90)) });
  }
  const kept = total ? flaggedAll / total : 0;
  return {
    model: CHEAP, checks: per.length, papers: total, flagged: flaggedAll, posted_papers: postedAll, posted_flagged: caught,
    recall: postedAll ? Number((caught / postedAll).toFixed(3)) : null, kept_share: Number(kept.toFixed(3)),
    haiku_cost_usd: Number(spend.toFixed(4)), haiku_cost_per_check: per.length ? Number((spend / per.length).toFixed(5)) : null,
    note: "The full model's input per check would shrink to about kept_share of today's (it reads only flagged papers), plus the Haiku cost per check.",
    per_check: per,
  };
}

const REVIEW_MODEL = Deno.env.get("REVIEW_MODEL") ?? "claude-sonnet-5-6";
const Verdicts = z.object({ verdicts: z.array(z.object({ id: z.number().int(), keep: z.boolean(), reason: z.string() })) });
async function budgetRelevance(budget: number) {
  const goals: Any[] = await db("goals?status=eq.ready&review=eq.approved&select=id,slug,name");
  const done = new Set((await db("budget_fact_reviews?select=id&limit=5000") as Any[]).map((r) => r.id));
  const facts: Any[] = await db(`budget_facts?goal_id=in.(${goals.map((g) => g.id).join(",")})&select=id,goal_id,fact,source_title,amount_usd,year&order=goal_id.asc,id.asc&limit=5000`);
  const todo = facts.filter((f) => !done.has(f.id));
  const nodes: Any[] = await db("nodes?parent_key=not.is.null&select=goal_id,key,title&limit=5000");
  let spent = 0;
  const out = { reviewed: 0, kept: 0, dropped: 0, calls: 0, left: 0, cost_usd: 0 };
  const fmt = betaZodOutputFormat(Verdicts);
  for (const g of goals) {
    const mine = todo.filter((f) => f.goal_id === g.id);
    const problems = nodes.filter((n) => n.goal_id === g.id).map((n) => `- ${n.title}`).join("\n");
    for (let i = 0; i < mine.length; i += 40) {
      if (spent >= budget) { out.left += mine.length - i; continue; }
      const chunk = mine.slice(i, i + 40);
      const m = await claude.beta.messages.stream({
        model: REVIEW_MODEL, max_tokens: 8000, output_config: { effort: "low", format: fmt },
        system: `You check which budget facts belong to a goal on Parallax, a public site that tracks humanity's big goals. A fact belongs if it is about money spent on, or for, this goal or one of its problems (listed). Spending on a mission, programme or technology the goal itself needs counts, even when the fact doesn't name the goal. A fact about a different field belongs elsewhere (a Mars oxygen experiment isn't carbon removal; a space reactor test isn't clean water). When unsure, keep it. reason: at most 12 words.`,
        messages: [{ role: "user", content: `GOAL: ${g.name}\nPROBLEMS:\n${problems}\n\nFACTS (id: fact | source):\n${chunk.map((f) => `${f.id}: ${f.fact} | ${f.source_title ?? ""}`).join("\n")}\n\nReturn one verdict per fact id.` }],
      // deno-lint-ignore no-explicit-any
      } as any).finalMessage();
      spent += cost(m, "budget-relevance"); out.calls++;
      const parsed = (m as Any).parsed_output as z.infer<typeof Verdicts> | null;
      const ids = new Set(chunk.map((f) => f.id));
      const rows = (parsed?.verdicts ?? []).filter((v) => ids.has(v.id)).map((v) => ({ id: v.id, goal_id: g.id, keep: v.keep, reason: v.reason.slice(0, 200), how: "sonnet" }));
      if (rows.length) await db("budget_fact_reviews?on_conflict=id", { method: "POST", prefer: "resolution=merge-duplicates,return=minimal", body: rows });
      out.reviewed += rows.length; out.kept += rows.filter((r) => r.keep).length; out.dropped += rows.filter((r) => !r.keep).length;
    }
  }
  out.cost_usd = Number(spent.toFixed(4));
  return out;
}

Deno.serve(async (req) => {
  if (req.method !== "POST") return json({ error: "POST only" }, 405);
  if (!ADMIN || req.headers.get("x-parallax-admin") !== ADMIN) return json({ error: "not allowed" }, 403);
  const body = await req.json().catch(() => ({}));
  try {
    if (body.action === "budget-relevance") return json(await budgetRelevance(Math.min(0.6, Number(body.budget ?? 0.4))));
    if (body.action === "haiku-test") return json(await haikuTest(Math.min(40, Number(body.jobs ?? 24)), Math.min(1.5, Number(body.budget ?? 1.5))));
    return json({ error: "unknown action" }, 400);
  } catch (e) {
    return json({ error: e instanceof Error ? e.message.slice(0, 300) : String(e) }, 500);
  }
});
