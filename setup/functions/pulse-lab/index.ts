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
// Deploy with verify_jwt true (it is called with the service key or the admin header only).
import Anthropic from "npm:@anthropic-ai/sdk@1.3.0";

const SB = Deno.env.get("SUPABASE_URL")!;
const SRK = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const ADMIN = Deno.env.get("ADMIN_TOKEN") ?? "";
const CHEAP = Deno.env.get("PULSE_CHEAP_MODEL") ?? "claude-haiku-5-5";
const claude = new Anthropic({ apiKey: Deno.env.get("ANTHROPIC_API_KEY") ?? "" });
const PRICE: Record<string, [number, number]> = { "claude-haiku-5-5": [0.1, 0.5], "claude-sonnet-5-6": [2, 10], "claude-opus-5-5": [4, 20] };
const json = (b: unknown, status = 200) => new Response(JSON.stringify(b, null, 1), { status, headers: { "Content-Type": "application/json" } });

// deno-lint-ignore no-explicit-any
type Any = any;
async function db(path: string, init: { method?: string; body?: unknown; prefer?: string } = {}) {
  const r = await fetch(`${SB}/rest/v1/${path}`, {
    method: init.method ?? "GET",
    headers: { apikey: SRK, Authorization: `Bearer ${SRK}`, "Content-Type": "application/json", ...(init.prefer ? { Prefer: init.prefer } : {}) },
    body: init.body === undefined ? undefined : JSON.stringify(init.body),
  });
  const text = await r.text();
  if (!r.ok) throw new Error(`database ${r.status} on ${path.split("?")[0]}: ${text.slice(0, 200)}`);
  return text ? JSON.parse(text) : null;
}
function cost(m: Any) {
  const u = m?.usage ?? {}, [pi, po] = PRICE[String(m?.model ?? "").replace(/-\d{8}$/, "")] ?? PRICE[CHEAP] ?? [0.1, 0.5];
  const usd = ((u.input_tokens ?? 0) * pi + (u.output_tokens ?? 0) * po + (u.cache_read_input_tokens ?? 0) * pi * 0.1 + (u.cache_creation_input_tokens ?? 0) * pi * 1.25) / 1e6;
  db("ai_usage", { method: "POST", prefer: "return=minimal", body: { job: "pulse-lab", model: m?.model ?? null, input_tokens: u.input_tokens ?? 0, output_tokens: u.output_tokens ?? 0, cache_read: u.cache_read_input_tokens ?? 0, cache_write: u.cache_creation_input_tokens ?? 0, searches: 0, batch: false, cost_usd: Number(usd.toFixed(5)) } }).catch(() => {});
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

Deno.serve(async (req) => {
  if (req.method !== "POST") return json({ error: "POST only" }, 405);
  if (!ADMIN || req.headers.get("x-parallax-admin") !== ADMIN) return json({ error: "not allowed" }, 403);
  const body = await req.json().catch(() => ({}));
  try {
    if (body.action === "haiku-test") return json(await haikuTest(Math.min(40, Number(body.jobs ?? 24)), Math.min(1.5, Number(body.budget ?? 1.5))));
    return json({ error: "unknown action" }, 400);
  } catch (e) {
    return json({ error: e instanceof Error ? e.message.slice(0, 300) : String(e) }, 500);
  }
});
