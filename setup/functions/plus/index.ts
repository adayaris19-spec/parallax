// PARALLAX plus — Supabase Edge Function named `plus`. "Your week" for Parallax Plus (one plan,
// $15/month or $150/year, the same price source as the terminal and billing): the weekly brief as a short video, what's coming next (trial readouts and promises
// coming due) and predictions. No AI here: everything comes from data Parallax already has.
// Request: POST {} with the person's access token (or none, for the sample).
// Answer:  {access: "full" | "preview", brief, coming, counts, mine, results, price, year_price}
const SB = Deno.env.get("SUPABASE_URL")!;
const SRK = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
// One price for Parallax Plus, read the same way as the terminal and billing (Manager, Dec 31: this said $12).
const CENTS = Number(Deno.env.get("TERMINAL_PRICE_CENTS") ?? "1500");
const YEAR_CENTS = Number(Deno.env.get("TERMINAL_YEAR_PRICE_CENTS") ?? String(CENTS * 10));
const PAID = ["active", "trialing", "past_due", "comp"]; // past_due: a grace period while Stripe retries a failed payment
const CORS = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type", "Access-Control-Allow-Methods": "POST, OPTIONS" };
const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { ...CORS, "Content-Type": "application/json" } });

// deno-lint-ignore no-explicit-any
async function db1(path: string): Promise<any[]> {
  const r = await fetch(`${SB}/rest/v1/${path}`, { headers: { apikey: SRK, Authorization: `Bearer ${SRK}` } });
  if (!r.ok) throw new Error(`database ${r.status}: ${(await r.text()).slice(0, 200)}`);
  return r.json();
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
  if ((init.method ?? "GET") !== "GET" || want <= DB_PAGE || /[?&]offset=/.test(path) || path.startsWith("rpc/")) return db1(path);
  let base = path.replace(/([?&])limit=\d+(&|$)/, "$1").replace(/[?&]$/, "");
  const sep = () => (base.includes("?") ? "&" : "?");
  const first = await db1(`${base}${sep()}limit=${Math.min(DB_PAGE, want)}`);
  if (!Array.isArray(first) || first.length < Math.min(DB_PAGE, want)) return first;
  // The table's key goes last in the order, so rows that tie on the path's own order can't move between pages.
  const key = DB_KEYS[base.split("?")[0]], ko = key ? key.split(",").map((k) => `${k}.asc`).join(",") : "";
  if (ko) base = /[?&]order=/.test(base) ? base.replace(/([?&]order=)([^&]*)/, `$1$2,${ko}`) : `${base}${sep()}order=${ko}`;
  // deno-lint-ignore no-explicit-any
  const out: any[] = [];
  for (let o = 0; o < want; o += DB_PAGE) {
    const n = Math.min(DB_PAGE, want - o);
    const page = await db1(`${base}${sep()}limit=${n}&offset=${o}`);
    if (!Array.isArray(page)) return page;
    out.push(...page);
    if (page.length < n) break;
  }
  return out;
}
async function userId(req: Request): Promise<string | null> {
  const token = (req.headers.get("authorization") ?? "").replace(/^Bearer\s+/i, "");
  if (!token) return null;
  const r = await fetch(`${SB}/auth/v1/user`, { headers: { apikey: SRK, Authorization: `Bearer ${token}` } });
  if (!r.ok) return null;
  const u = await r.json().catch(() => null);
  return typeof u?.id === "string" ? u.id : null;
}

// Resolution rules, stored with every question (schema-call-sources.sql has the same words for the backfill).
const TRIAL_RULE = "Resolves after the trial's primary completion month, from ClinicalTrials.gov. Results posted with a p-value under 0.05 for the main outcome: yes. All at or above 0.05, or stopped early (unless it stopped because it worked): no. Withdrawn before it started: void.";
const promiseRule = (y: number) => `Resolves after ${y} from Parallax's promise check, which cites its sources: kept is yes; partly kept or broken is no; unclear stays open.`;

// What is the same for everyone, kept in this instance for a minute (Dec 30: each call ran about 5 rounds one after
// another, 2 s on every open of Your Parallax). Vote counts and a person's own calls are always read fresh.
let SHARED: { at: number; p: Promise<unknown[]> } | null = null;
const shared = (Y: number) => {
  if (!SHARED || Date.now() - SHARED.at > 60_000) {
    const p = Promise.all([
      db("briefs?select=week,content&order=id.desc&limit=1"),
      db("goals?status=eq.ready&select=id,slug,handle,name"),
      db("node_evidence?source=eq.trials&select=goal_id,node_key,extra"),
      db(`promises?status=eq.pending&due_year=gte.${Y}&due_year=lte.${Y + 2}&select=id,goal_id,node_key,claim,made_year,due_year,source&order=due_year.asc&limit=200`),
      db("prediction_results?select=key,outcome,note,resolved_at,source_url"),
      db("crossovers?source=neq.rejected&select=goal_a,key_a,goal_b,key_b,why&limit=5000").catch(() => []),
      db(`posts?created_at=gte.${new Date(Date.now() - 14 * 86_400_000).toISOString()}&kind=in.(advance,setback,solved)&select=id,goal_id,node_key,kind,headline,plain_headline&order=created_at.desc&limit=200`).catch(() => []),
    ]);
    SHARED = { at: Date.now(), p };
    p.catch(() => { SHARED = null; }); // a failed read isn't kept
  }
  return SHARED.p;
};
// Questions already saved by this instance: prediction_questions is written only for new ones, after the reply.
const SAVED = new Set<string>();

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: CORS });
  if (req.method !== "POST") return json({ error: "POST only" }, 405);
  try {
    const Y = new Date().getUTCFullYear();
    // Round 1, all at once: who is asking (then their subscription and calls), the shared data, the vote counts.
    const who = userId(req).then(async (uid) => uid ? { uid, rows: await Promise.all([db(`subscriptions?user_id=eq.${uid}&select=status,plan`), db(`predictions?user_id=eq.${uid}&select=key,choice`)]) } : { uid: null, rows: [[], []] });
    // deno-lint-ignore no-explicit-any
    const [w, sh, counts] = await Promise.all([who, shared(Y), db("prediction_counts?select=key,yes,no")]) as [any, any[], any[]];
    const uid: string | null = w.uid, sub = w.rows[0][0] ?? null, mine = w.rows[1];
    // deno-lint-ignore no-explicit-any
    const [briefs, goals, evidence, promises, results, cross, recentPosts] = sh as any[][];
    const full = !!sub && PAID.includes(sub.status); // Plus or Pro
    const goalOf = new Map(goals.map((g) => [g.id, g]));
    // What's coming: Phase 2/3 readouts in the next 18 months, then promises coming due.
    // deno-lint-ignore no-explicit-any
    const coming: any[] = [];
    const seen = new Set<string>();
    for (const e of evidence) for (const t of e.extra?.upcoming ?? []) {
      const g = goalOf.get(e.goal_id); if (!g || seen.has(t.nct)) continue; seen.add(t.nct);
      coming.push({ key: `trial:${t.nct}`, kind: "trial", date: t.date, goal: g.handle, slug: g.slug, node: e.node_key, title: t.title, detail: [t.phase, t.sponsor].filter(Boolean).join(" · "), url: `https://clinicaltrials.gov/study/${t.nct}`,
        question: `Will this ${t.phase || "trial"} meet its main goal?`, source_url: `https://clinicaltrials.gov/study/${t.nct}`, resolution_rule: TRIAL_RULE });
    }
    for (const p of promises) {
      // A question needs a stored source (Manager and QA, Dec 29): a promise without a source URL isn't asked.
      const g = goalOf.get(p.goal_id), src = typeof p.source?.url === "string" && p.source.url ? p.source.url : null; if (!g || !src) continue;
      coming.push({ key: `promise:${p.id}`, kind: "promise", date: String(p.due_year), goal: g.handle, slug: g.slug, node: p.node_key, title: p.claim, detail: `Promised in ${p.made_year}, due ${p.due_year}`, url: null,
        question: `Will this promise be kept by ${p.due_year}?`, source_url: src, resolution_rule: promiseRule(p.due_year) });
    }
    coming.sort((a, b) => a.date.localeCompare(b.date));
    // Remember every question shown, so it can be resolved after it leaves "Coming up" (resolve function).
    // Only questions this instance hasn't saved yet, and after the reply (it used to hold every call up).
    const fresh = coming.filter((c) => !SAVED.has(c.key));
    if (fresh.length) {
      const save = fetch(`${SB}/rest/v1/prediction_questions?on_conflict=key`, {
        method: "POST", headers: { apikey: SRK, Authorization: `Bearer ${SRK}`, "Content-Type": "application/json", Prefer: "resolution=ignore-duplicates,return=minimal" },
        body: JSON.stringify(fresh.map((c) => ({ key: c.key, kind: c.kind, title: c.title, question: c.question, url: c.url, source_url: c.source_url, resolution_rule: c.resolution_rule, due: c.date, goal_id: goals.find((g) => g.slug === c.slug)?.id ?? null, node_key: c.node }))),
      }).then((r) => { if (r.ok) for (const c of fresh) SAVED.add(c.key); }).catch(() => {});
      // deno-lint-ignore no-explicit-any
      if (typeof (globalThis as any).EdgeRuntime !== "undefined") (globalThis as any).EdgeRuntime.waitUntil(save); else await save;
    }
    // Settled questions: the person's own calls, and anything settled in the last 60 days.
    const comingKeys = new Set(coming.map((c) => c.key));
    const myKeys = new Set(mine.map((m: { key: string }) => m.key));
    const recent = Date.now() - 60 * 86_400_000;
    const wanted = [...new Set([...results.filter((r) => myKeys.has(r.key) || new Date(r.resolved_at).getTime() > recent).map((r) => r.key), ...[...myKeys].filter((k) => !comingKeys.has(k))])];
    const judgedKeys = results.filter((r) => r.outcome !== "void").map((r) => r.key);
    const needAll = !!uid && judgedKeys.length > 0 && mine.some((m: { key: string }) => judgedKeys.includes(m.key));
    // Round 2, together: the questions to show as settled or waiting, and everyone's calls on judged questions.
    const [qs, all] = await Promise.all([
      wanted.length ? db(`prediction_questions?key=in.(${wanted.map((k) => `"${k}"`).join(",")})&select=key,kind,title,question,url,source_url,resolution_rule,due,goal_id,status_note`) : Promise.resolve([]),
      needAll ? db(`predictions?key=in.(${judgedKeys.map((k) => `"${k}"`).join(",")})&select=user_id,key,choice&limit=100000`) : Promise.resolve([]),
    ]);
    const card = (q: { key: string; kind: string; title: string; question: string; url: string | null; source_url: string | null; resolution_rule: string | null; due: string; goal_id: number; status_note: string | null }) => {
      const g = goalOf.get(q.goal_id);
      return g ? { key: q.key, kind: q.kind, date: q.due, goal: g.handle, slug: g.slug, title: q.title, question: q.question, url: q.url, source_url: q.source_url, resolution_rule: q.resolution_rule, status_note: q.status_note } : null;
    };
    const settled = qs.filter((q: { key: string }) => results.some((r) => r.key === q.key)).map(card).filter(Boolean)
      .sort((a, b) => String(results.find((r) => r.key === b!.key)?.resolved_at).localeCompare(String(results.find((r) => r.key === a!.key)?.resolved_at)));
    // How you compare: your share of right calls against everyone with at least one settled call.
    let standing = null;
    if (needAll) {
      const score = new Map<string, { right: number; n: number }>();
      for (const c of all) { const r = results.find((x) => x.key === c.key); const s = score.get(c.user_id) ?? { right: 0, n: 0 }; s.n++; if (r?.outcome === c.choice) s.right++; score.set(c.user_id, s); }
      const me = score.get(uid);
      if (me) {
        const acc = (s: { right: number; n: number }) => s.right / s.n, mineAcc = acc(me);
        const others = [...score].filter(([id]) => id !== uid).map(([, s]) => acc(s));
        const beat = others.filter((x) => x < mineAcc).length + others.filter((x) => x === mineAcc).length / 2;
        standing = { callers: score.size, percentile: others.length ? Math.round(beat / others.length * 100) : null, accuracy: Math.round(mineAcc * 100) };
      }
    }
    const waiting = qs.filter((q: { key: string }) => myKeys.has(q.key) && !results.some((r) => r.key === q.key)).map(card).filter(Boolean);
    const b = briefs[0] ? { week: briefs[0].week, ...briefs[0].content } : null;
    // Ripple of the week: the newest move on a problem shared with another goal (crossovers).
    let ripple = null;
    try {
      for (const p of recentPosts) {
        const c = cross.find((x: { goal_a: number; key_a: string; goal_b: number; key_b: string }) => (x.goal_a === p.goal_id && x.key_a === p.node_key) || (x.goal_b === p.goal_id && x.key_b === p.node_key));
        if (!c) continue;
        const other = goalOf.get(c.goal_a === p.goal_id ? c.goal_b : c.goal_a), from = goalOf.get(p.goal_id);
        if (!other || !from) continue;
        ripple = { post: p.id, kind: p.kind, headline: p.plain_headline || p.headline, from: from.handle, from_slug: from.slug, to: other.handle, to_slug: other.slug, why: c.why };
        break;
      }
    } catch { /* no ripple this week */ }
    return json({
      access: full ? "full" : "preview",
      signed_in: !!uid,
      plan: sub?.plan ?? null,
      price: `$${(CENTS / 100).toFixed(CENTS % 100 ? 2 : 0)}/month`, year_price: `$${(YEAR_CENTS / 100).toFixed(0)}/year`,
      // The sample: the brief's headline and first item, the next coming event, one question.
      brief: b ? (full ? b : { week: b.week, headline: b.headline, tldr: (b.tldr ?? []).slice(0, 1), moved: (b.moved ?? []).slice(0, 1) }) : null,
      coming: full ? coming : coming.slice(0, 1),
      coming_total: coming.length,
      counts: full ? counts : counts.filter((c) => c.key === coming[0]?.key),
      ripple,
      results,
      standing: full ? standing : null,
      settled: full ? settled : settled.slice(0, 1), // the sample: the latest one
      waiting: full ? waiting : [],
      mine: full ? mine : [],
    });
  } catch (e) {
    console.error("plus failed:", e instanceof Error ? e.message : e);
    return json({ error: "Your week could not load right now. Please try again in a minute." }, 500);
  }
});
