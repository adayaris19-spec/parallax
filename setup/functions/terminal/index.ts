// PARALLAX terminal — Supabase Edge Function named `terminal`.
//
// The data behind the Parallax Terminal: every goal side by side, with progress,
// countdowns, bottlenecks, momentum and how well past promises held up, plus every
// open problem across every goal. Subscribers (status active, trialing, past_due or comp) get
// all of it; everyone else gets a preview with the rest counted but locked.
//
// Request: POST {} with the person's access token (or none, for the preview).
// Answer:  {access: "full" | "preview", kpis, blockers, goals, problems, history, ...}

const SB = Deno.env.get("SUPABASE_URL")!;
const SRK = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const CENTS = Number(Deno.env.get("TERMINAL_PRICE_CENTS") ?? "1500");
const DAY = 86_400_000;

const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type, x-admin-token",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};
const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { ...CORS, "Content-Type": "application/json" } });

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

const PAID = ["active", "trialing", "past_due", "comp"]; // past_due: a grace period while Stripe retries a failed payment

// How fresh the research behind a problem is: its newest paper, and how many came out in the last 3 full years
// (Manager, Dec 31: trends stop at the last full year; the current year is not over).
// deno-lint-ignore no-explicit-any
function paperAges(evidence: any[] | null) {
  const years = (evidence ?? []).map((e) => e?.year).filter((y) => Number.isInteger(y)) as number[];
  const now = new Date().getUTCFullYear();
  return { papers: years.length, newest: years.length ? Math.max(...years) : null, recent: years.filter((y) => y >= now - 3 && y <= now - 1).length };
}
const round = (x: number, d = 3) => Math.round(x * 10 ** d) / 10 ** d;

// Opportunity radar: unsolved problems by public funding (x) and research growth (y). Heating up
// with little funding is where money would go furthest.
// deno-lint-ignore no-explicit-any
function radarPoints(problems: any[]) {
  const pts = problems.filter((p) => p.growth != null && (p.papers_last ?? 0) >= 5);
  // Opportunity: research growth in the top third and funding in the bottom third (most fields
  // grow, so "growing" alone means little).
  const q = (arr: number[], f: number) => { const v = [...arr].sort((a, b) => a - b); return v.length ? v[Math.floor((v.length - 1) * f)] : 0; };
  // "No matching grants" is not evidence of little funding (the search may just miss it), so only
  // problems with some matched funding can be opportunities.
  const growthTop = q(pts.map((p) => p.growth), 0.67), fundLow = q(pts.filter((p) => p.funding > 0).map((p) => p.funding), 0.33);
  return pts.map((p) => ({
    goal: p.goal, slug: p.slug, key: p.key, title: p.title, status: p.status,
    x: p.funding, y: p.growth, size: p.papers_last, terms: p.funding_terms,
    opportunity: p.funding > 0 && p.growth >= growthTop && p.funding <= fundLow,
  })).sort((a, b) => Number(b.opportunity) - Number(a.opportunity) || b.y - a.y);
}

// Builds the full report for one access level and stores it in terminal_cache.
async function build(full: boolean) {
  const uid = null, status = "none";
  const since90 = new Date(Date.now() - 90 * DAY).toISOString();
  const [goals, nodes, posts, promises, followers, contributions, history, intel, briefs] = await Promise.all([
    db("goals?status=eq.ready&select=id,slug,handle,name,papers_count,progress,horizon_low,horizon_high,bottleneck_key,mapped_at,pulsed_at&order=name.asc&limit=2000"),
    db("nodes?select=goal_id,key,parent_key,title,plain_title,why,plain_why,status,blocker_kind,blocker,plain_blocker,independent_sources,updated_at,evidence&order=goal_id.asc,key.asc&limit=50000"),
    db(`posts?created_at=gte.${since90}&select=id,goal_id,node_key,kind,headline,plain_headline,independent_sources,created_at&order=created_at.desc&limit=50000`),
    db("promises?select=goal_id,status&order=id.asc&limit=50000"),
    db("goal_followers?select=goal_id,followers"),
    db("contributions?select=goal_id,user_id&order=id.asc&limit=50000"),
    db(`goal_snapshots?day=gte.${since90.slice(0, 10)}&select=goal_id,day,progress,solved,blocked,leaves&order=day.asc&limit=50000`).catch(() => []),
    db("goal_intel?select=goal_id,years,growth,papers_3y,institutions,countries,updated_at").catch(() => []),
    db("briefs?select=week,content,signals,created_at&order=id.desc&limit=1").catch(() => []),
  ]);
  // Research volume, public funding, trials and promises: for the goal index, radar and calendar.
  const Y1 = new Date().getUTCFullYear() - 1;
  const [fieldYears, evidence, duePromises, goalDates, judgedPromises, researchCards] = await Promise.all([
    // 12 years, the window the goal page shows, so the outlier guard holds the same problems here as there.
    db(`node_field_years?year=gte.${Y1 - 11}&year=lte.${Y1}&select=goal_id,node_key,year,n&order=goal_id.asc,node_key.asc,year.asc&limit=100000`).catch(() => []),
    db("node_evidence?select=goal_id,node_key,source,count,amount_cents,extra&order=goal_id.asc,node_key.asc,source.asc&limit=20000").catch(() => []),
    db(`promises?status=eq.pending&due_year=gte.${Y1 + 1}&due_year=lte.${Y1 + 3}&select=id,goal_id,node_key,claim,made_year,due_year&order=due_year.asc&limit=500`).catch(() => []),
    // Launches and computed space milestones (missions function, setup/schema-goal-dates.sql).
    db("goal_dates?select=id,goal_id,node_key,kind,date,title,detail,url,source&order=date.asc&limit=500").catch(() => []),
    // Promises judged in the last 90 days, shown with their verdict in the calendar (owner, Dec 28).
    db(`promises?status=neq.pending&checked_at=gte.${new Date(Date.now() - 90 * 86_400_000).toISOString()}&select=id,goal_id,node_key,claim,due_year,status,verdict,checked_at&order=checked_at.desc&limit=60`).catch(() => []),
    // Daily research cards (research-cards function): the last 3 days (the stack's day strip), one per goal, shared by all.
    db(`research_cards?day=gte.${new Date(Date.now() + 3600_000 - 2 * 86_400_000).toISOString().slice(0, 10)}&select=goal_id,day,line,study_type,paper,also,branch,node_keys&order=day.desc&limit=100`).catch(() => []),
  ]);
  // Pro-only data the free site never shows (market and evidence functions).
  const [money, awardRows, pipeRows] = await Promise.all([
    db("goal_money?select=goal_id,quarters,recipients,updated_at").catch(() => []),
    db("grant_awards?select=goal_id,award_id,node_key,recipient,agency,amount,start_date,description,url,first_seen&order=amount.desc&limit=3000").catch(() => []),
    db("trial_pipeline?select=goal_id,nct,node_key,title,phase,status,sponsor,sponsor_class,completion,enrollment&order=goal_id.asc,nct.asc,node_key.asc&limit=30000").catch(() => []),
  ]);
  // Outlier guard (QA, Dec 29; the same rule and the same 12 years as the site's fieldOutliers): a problem with any year above 10x the
  // median of its goal's non-zero counts that year is left out (its numbers show as "—") until its count is
  // reviewed and listed in FIELD_REVIEWED. Loose library searches pulled in off-topic papers.
  const held = fieldOutliers(fieldYears, new Map(goals.map((g: { id: number; slug: string }) => [g.id, g.slug])), Y1);
  const fy = new Map<string, { recent: number; prior: number; last: number }>();
  // The numbers themselves still use the last 6 years, as before.
  for (const r of fieldYears.filter((r: { goal_id: number; node_key: string; year: number }) => r.year >= Y1 - 5 && !held.has(`${r.goal_id}/${r.node_key}`))) {
    const k = `${r.goal_id}/${r.node_key}`, v = fy.get(k) ?? { recent: 0, prior: 0, last: 0 };
    if (r.year > Y1 - 3) v.recent += r.n; else v.prior += r.n;
    if (r.year === Y1) v.last = r.n;
    fy.set(k, v);
  }
  const ev = new Map<string, { grants?: any; trials?: any }>(); // deno-lint-ignore no-explicit-any
  for (const e of evidence) { const k = `${e.goal_id}/${e.node_key}`; ev.set(k, { ...(ev.get(k) ?? {}), [e.source]: e }); }
  // Catalysts: Phase 2/3 trial readouts due in the next 18 months, and promises coming due.
  const goalOf = new Map(goals.map((g) => [g.id, g]));
  // deno-lint-ignore no-explicit-any
  const catalysts: any[] = [];
  const seenTrial = new Set<string>();
  for (const e of evidence) {
    if (e.source !== "trials") continue;
    for (const t of e.extra?.upcoming ?? []) {
      if (seenTrial.has(t.nct)) continue; seenTrial.add(t.nct);
      const g = goalOf.get(e.goal_id); if (!g) continue;
      catalysts.push({ id: `tr:${t.nct}`, kind: "trial", date: t.date, goal_id: g.id, goal: g.handle, slug: g.slug, key: e.node_key, title: t.title, detail: [t.phase, t.sponsor].filter(Boolean).join(" · "), url: `https://clinicaltrials.gov/study/${t.nct}` });
    }
  }
  for (const p of duePromises) {
    const g = goalOf.get(p.goal_id); if (!g) continue;
    catalysts.push({ id: `pr:${p.id}`, kind: "promise", date: String(p.due_year), goal_id: g.id, goal: g.handle, slug: g.slug, key: p.node_key, title: p.claim, detail: `Promised in ${p.made_year}`, url: null });
  }
  // Launches (Launch Library 2) and computed milestones (JPL): the space goals' dated events.
  for (const d of goalDates) {
    const g = goalOf.get(d.goal_id); if (!g) continue;
    catalysts.push({ id: `dt:${d.id}`, kind: d.kind, date: String(d.date).slice(0, 7), day: /^\d{4}-\d{2}-\d{2}$/.test(d.date) ? d.date : null, goal_id: g.id, goal: g.handle, slug: g.slug, key: d.node_key, title: d.title, detail: [d.detail, d.source].filter(Boolean).join(" · "), url: d.url });
  }
  // Resolved: promises judged lately, with the verdict (kept, partly, broken, unclear).
  // deno-lint-ignore no-explicit-any
  const resolved: any[] = judgedPromises.map((p: { id: number; goal_id: number; node_key: string; claim: string; due_year: number; status: string; verdict: string | null; checked_at: string }) => {
    const g = goalOf.get(p.goal_id); if (!g) return null;
    return { id: `pr:${p.id}`, kind: "promise", status: p.status, verdict: p.verdict, checked_at: p.checked_at, date: String(p.due_year), goal: g.handle, slug: g.slug, key: p.node_key, title: p.claim };
  }).filter(Boolean);
  catalysts.sort((a, b) => a.date.localeCompare(b.date));
  // Trial dates come from records saved when the evidence job last ran, so some have passed since.
  // Keep upcoming ones (this month on, UTC+1) as the calendar; the passed ones go to "recently due".
  const nowUtc1 = new Date(Date.now() + 3600_000).toISOString(), ymNow = nowUtc1.slice(0, 7), yNow = nowUtc1.slice(0, 4);
  const passed = (d: string) => (/^\d{4}-\d{2}$/.test(d) ? d < ymNow : /^\d{4}$/.test(d) ? d < yNow : false);
  const recentCatalysts = catalysts.filter((c) => passed(c.date)).slice(-12).reverse();
  for (let i = catalysts.length - 1; i >= 0; i--) if (passed(catalysts[i].date)) catalysts.splice(i, 1);

  const byGoal = new Map<number, ReturnType<typeof blank>>();
  function blank() {
    return { leaves: 0, solved: 0, in_progress: 0, blocked: 0, open: 0, advances30: 0, setbacks30: 0, posts30: 0, posts90: 0,
      kept: 0, partly: 0, broken: 0, pending: 0, followers: 0, contributors: new Set<string>() };
  }
  for (const g of goals) byGoal.set(g.id, blank());
  const titles = new Map<string, string>();
  const blockers: Record<string, number> = {};
  // deno-lint-ignore no-explicit-any
  const problems: any[] = [];
  const slugOf = new Map(goals.map((g) => [g.id, g]));

  const papers = new Map<string, number>(); // paper id -> year, counted once across all goals
  const goalPapers = new Map<number, Set<string>>();
  const matrix: Record<string, Record<string, number>> = {};
  for (const n of nodes) {
    // Plain-language versions first (see the simplify function).
    n.title = n.plain_title || n.title;
    n.blocker = n.plain_blocker || n.blocker;
    const s = byGoal.get(n.goal_id);
    if (!s) continue;
    for (const e of n.evidence ?? []) {
      const id = String(e.id ?? e.url ?? e.title ?? "");
      if (!id) continue;
      if (Number.isInteger(e.year)) papers.set(id, e.year);
      if (!goalPapers.has(n.goal_id)) goalPapers.set(n.goal_id, new Set());
      goalPapers.get(n.goal_id)!.add(id);
    }
    titles.set(`${n.goal_id}/${n.key}`, n.title);
    if (!n.parent_key) continue; // branches group leaves; the leaves are the problems
    s.leaves++;
    const st = ["solved", "in_progress", "blocked"].includes(n.status) ? n.status : "open";
    s[st as "solved"]++;
    if (st !== "solved") {
      const kind = n.blocker_kind && n.blocker_kind !== "none" ? n.blocker_kind : "unknown";
      blockers[kind] = (blockers[kind] ?? 0) + 1;
      const g = slugOf.get(n.goal_id)!;
      (matrix[g.slug] ??= {})[kind] = (matrix[g.slug]?.[kind] ?? 0) + 1;
      problems.push({
        goal: g.handle, slug: g.slug, key: n.key, title: n.title, status: st,
        blocker_kind: kind, blocker: n.blocker ?? "", sources: n.independent_sources ?? 0,
        bottleneck: g.bottleneck_key === n.key || (g.bottleneck_key && n.key.startsWith(`${g.bottleneck_key}.`)) ? true : false,
        updated_at: n.updated_at,
        ...paperAges(n.evidence),
        ...problemMetrics(n.goal_id, n.key),
      });
    }
  }
  const cut30 = Date.now() - 30 * DAY;
  // Goal-level figures that don't double-count: papers and growth from the goal-wide research search
  // (goal_intel), and how many of the goal's problems have federal funding or trials.
  function goalMetrics(goalId: number) {
    const it = intel.find((i: { goal_id: number }) => i.goal_id === goalId);
    const last = it?.years?.find((y: { year: number }) => y.year === Y1)?.papers ?? null;
    let funded = 0, withTrials = 0;
    for (const [k, v] of ev) if (k.startsWith(`${goalId}/`)) { if (v.grants) funded++; if (v.trials) withTrials++; }
    return {
      papers_last: last, field_growth3: it?.growth ?? null, funded_problems: funded, trial_problems: withTrials,
      catalysts: catalysts.filter((c) => c.goal_id === goalId).length,
    };
  }
  function problemMetrics(goalId: number, key: string) {
    const f = fy.get(`${goalId}/${key}`), e = ev.get(`${goalId}/${key}`);
    return {
      papers_last: f?.last ?? null, growth: f && f.prior >= 10 ? round(f.recent / f.prior - 1, 2) : null,
      funding: e?.grants ? Math.round(e.grants.amount_cents / 100) : 0, grants: e?.grants?.count ?? 0, funding_terms: e?.grants?.extra?.terms ?? null,
      trials: e?.trials?.count ?? 0,
    };
  }
  for (const p of posts) {
    const s = byGoal.get(p.goal_id);
    if (!s) continue;
    s.posts90++;
    if (new Date(p.created_at).getTime() < cut30) continue;
    s.posts30++;
    if (p.kind === "advance" || p.kind === "solved") s.advances30++;
    if (p.kind === "setback") s.setbacks30++;
  }
  for (const p of promises) {
    const s = byGoal.get(p.goal_id);
    if (s && ["kept", "partly", "broken", "pending"].includes(p.status)) s[p.status as "kept"]++;
  }
  for (const f of followers) { const s = byGoal.get(f.goal_id); if (s) s.followers = f.followers; }
  for (const c of contributions) byGoal.get(c.goal_id)?.contributors.add(c.user_id);

  const rows = goals.map((g) => {
    const s = byGoal.get(g.id)!;
    const judged = s.kept + s.partly + s.broken;
    return {
      id: g.id, handle: g.handle, slug: g.slug, name: g.name,
      progress: round(g.progress ?? (s.leaves ? s.solved / s.leaves : 0)),
      horizon_low: g.horizon_low, horizon_high: g.horizon_high,
      problems: s.leaves, solved: s.solved, in_progress: s.in_progress, blocked: s.blocked, open: s.open,
      bottleneck: g.bottleneck_key ? titles.get(`${g.id}/${g.bottleneck_key}`) ?? null : null,
      momentum: s.advances30 - s.setbacks30, advances30: s.advances30, setbacks30: s.setbacks30, posts30: s.posts30,
      promises_kept: s.kept, promises_partly: s.partly, promises_broken: s.broken, promises_pending: s.pending,
      promise_score: judged ? round((s.kept + 0.5 * s.partly) / judged, 2) : null,
      followers: s.followers, contributors: s.contributors.size, papers: g.papers_count ?? goalPapers.get(g.id)?.size ?? 0,
      mapped_at: g.mapped_at, checked_at: g.pulsed_at ?? g.mapped_at,
      ...goalMetrics(g.id),
    };
  });

  // Bottlenecks first, then blocked, then what is stuck longest.
  const rank = { blocked: 0, open: 1, in_progress: 2 } as Record<string, number>;
  problems.sort((a, b) => Number(b.bottleneck) - Number(a.bottleneck) || rank[a.status] - rank[b.status] || a.updated_at.localeCompare(b.updated_at));

  const leaves = rows.reduce((a, r) => a + r.problems, 0);
  const solved = rows.reduce((a, r) => a + r.solved, 0);
  const kept = rows.reduce((a, r) => a + r.promises_kept, 0), partly = rows.reduce((a, r) => a + r.promises_partly, 0), broken = rows.reduce((a, r) => a + r.promises_broken, 0);
  const kpis = {
    goals: rows.length,
    problems: leaves,
    solved_share: leaves ? round(solved / leaves) : 0,
    solved,
    moving: rows.reduce((a, r) => a + r.in_progress, 0),
    open: rows.reduce((a, r) => a + r.open, 0),
    blocked: rows.reduce((a, r) => a + r.blocked, 0),
    advances30: rows.reduce((a, r) => a + r.advances30, 0),
    setbacks30: rows.reduce((a, r) => a + r.setbacks30, 0),
    promise_score: kept + partly + broken ? round((kept + 0.5 * partly) / (kept + partly + broken), 2) : null,
    promises_judged: kept + partly + broken,
    promises_kept: kept, promises_partly: partly, promises_broken: broken,
  };

  // Research activity: distinct papers behind the map, by year published.
  const thisYear = new Date().getUTCFullYear();
  const years: { year: number; papers: number }[] = [];
  for (let y = thisYear - 24; y <= thisYear; y++) years.push({ year: y, papers: 0 });
  // The whole library (see the library function); falls back to the papers the map cites.
  const lib: { year: number; papers: number }[] = await db("library_years?select=year,papers").catch(() => []);
  if (lib.length) for (const r of lib) { const row = years.find((x) => x.year === r.year); if (row) row.papers = r.papers; }
  else for (const y of papers.values()) { const row = years.find((r) => r.year === y); if (row) row.papers++; }
  const libTotal = lib.reduce((t, r) => t + r.papers, 0);
  const sum = (a: number, b: number) => years.filter((r) => r.year >= a && r.year <= b).reduce((t, r) => t + r.papers, 0);
  const recent = sum(thisYear - 5, thisYear - 1), before = sum(thisYear - 10, thisYear - 6); // full years only
  const research = { years, papers: libTotal || papers.size, recent5: recent, prior5: before, growth: before ? round(recent / before - 1, 2) : null };

  // The Parallax Index: average progress across every goal, 0-100.
  const index = rows.length ? round(rows.reduce((a, r) => a + (r.progress ?? 0), 0) / rows.length * 100, 1) : 0;
  const snapDays = [...new Set(history.map((h: { day: string }) => h.day))].sort();
  const indexHistory = snapDays.map((day) => {
    const pts = history.filter((h: { day: string }) => h.day === day);
    return { day, value: round(pts.reduce((a: number, p: { progress: number }) => a + (p.progress ?? 0), 0) / Math.max(1, pts.length) * 100, 1) };
  });

  const goalBy = new Map(goals.map((g) => [g.id, g]));
  const tape = posts.filter((p) => p.kind !== "mapped").slice(0, 60).map((p) => ({
    kind: p.kind, headline: p.plain_headline || p.headline, sources: p.independent_sources ?? 0, at: p.created_at,
    goal: goalBy.get(p.goal_id)?.handle ?? "", slug: goalBy.get(p.goal_id)?.slug ?? "", key: p.node_key,
  })).filter((p) => p.slug);

  const bottlenecks = rows.filter((r) => r.bottleneck).map((r) => {
    const pr = problems.find((p) => p.slug === r.slug && p.bottleneck);
    return { goal: r.handle, slug: r.slug, title: r.bottleneck, kind: pr?.blocker_kind ?? "unknown", why: pr?.blocker ?? "", sources: pr?.sources ?? 0,
      status: pr?.status ?? "open", horizon_low: r.horizon_low, horizon_high: r.horizon_high, key: pr?.key ?? null };
  });

  // Opportunities, from the problems' own research.
  const thisYr = new Date().getUTCFullYear();
  const funding = problems.filter((p) => p.blocker_kind === "funding").slice(0, 12);
  const quiet = problems.filter((p) => p.newest != null && p.newest <= thisYr - 5 && p.papers >= 1)
    .sort((a, b) => a.newest - b.newest).slice(0, 12);
  const hot = problems.filter((p) => p.recent >= 2).sort((a, b) => b.recent - a.recent || b.sources - a.sources).slice(0, 12);

  // Who leads each field (whole-field OpenAlex counts, refreshed weekly).
  // deno-lint-ignore no-explicit-any
  const fields: any[] = intel.map((i: { goal_id: number; years: { year: number; papers: number }[]; growth: number | null; papers_3y: number; institutions: unknown[]; countries: unknown[]; updated_at: string }) => {
    const g = goalBy.get(i.goal_id);
    return g ? { goal: g.handle, slug: g.slug, growth: i.growth, papers_3y: i.papers_3y, years: i.years, institutions: i.institutions.slice(0, 6), countries: i.countries.slice(0, 6), updated_at: i.updated_at } : null;
  }).filter(Boolean).sort((a, b) => b!.papers_3y - a!.papers_3y);
  for (const r of rows) {
    const f = fields.find((x) => x.slug === r.slug);
    Object.assign(r, { field_growth: f?.growth ?? null, field_papers_3y: f?.papers_3y ?? null });
  }
  const brief = briefs[0] ? { week: briefs[0].week, signals: briefs[0].signals, ...briefs[0].content } : null;

  // The answer first: a few plain facts per section, for scanning. Goal-level facts only (they are
  // safe to show visitors too); named problems are added for subscribers.
  const by = <T,>(arr: T[], f: (x: T) => number) => arr.reduce((a: T | null, x) => (a == null || f(x) > f(a) ? x : a), null);
  const fastest = by(rows.filter((r) => r.field_growth3 != null), (r) => r.field_growth3 ?? 0);
  const mostCat = by(rows, (r) => r.catalysts ?? 0);
  const bestMom = by(rows, (r) => r.momentum);
  const mostBlocked = by(rows, (r) => r.blocked);
  const kindCount: Record<string, number> = {};
  for (const b of bottlenecks) kindCount[b.kind] = (kindCount[b.kind] ?? 0) + 1;
  const topKind = Object.entries(kindCount).sort((a, b) => b[1] - a[1])[0];
  const leadCount: Record<string, number> = {};
  for (const f of fields) { const c = (f.countries as { code: string; name?: string }[])[0]; if (c) leadCount[c.name ?? c.code] = (leadCount[c.name ?? c.code] ?? 0) + 1; }
  const topCountry = Object.entries(leadCount).sort((a, b) => b[1] - a[1])[0];
  const fastestField = by(fields.filter((f) => f.growth != null), (f) => f.growth ?? 0);
  const radarAll = radarPoints(problems), oppAll = radarAll.filter((r) => r.opportunity);
  const in90 = new Date(Date.now() + 90 * DAY).toISOString().slice(0, 7);
  const answers = {
    index: [
      fastest ? `Fastest-growing field: @${fastest.handle}, ${Math.round((fastest.field_growth3 ?? 0) * 100)}% more papers than 3 years before.` : null,
      mostCat?.catalysts ? `Most catalysts ahead: @${mostCat.handle} (${mostCat.catalysts}).` : null,
      bestMom && bestMom.momentum > 0 ? `Best month: @${bestMom.handle}, ${bestMom.advances30} advance${bestMom.advances30 === 1 ? "" : "s"} vs ${bestMom.setbacks30} setback${bestMom.setbacks30 === 1 ? "" : "s"}.` : null,
      mostBlocked?.blocked ? `Most stuck: @${mostBlocked.handle}, ${mostBlocked.blocked} blocked problem${mostBlocked.blocked === 1 ? "" : "s"}.` : null,
    ].filter(Boolean),
    radar: [
      `${oppAll.length} problem${oppAll.length === 1 ? " is" : "s are"} heating up while public money stays thin.`,
      full && oppAll[0] ? `Biggest: ${oppAll[0].title} (@${oppAll[0].goal}), research +${Math.round(oppAll[0].y * 100)}% on ${oppAll[0].x ? "about " + (oppAll[0].x >= 1e6 ? `$${(oppAll[0].x / 1e6).toFixed(1)}M` : `$${Math.round(oppAll[0].x / 1e3)}K`) : "no matched"} federal grants.` : null,
    ].filter(Boolean),
    calendar: [
      catalysts[0] ? `Next up: ${full ? catalysts[0].title.slice(0, 90) : "a " + (catalysts[0].kind === "trial" ? "trial readout" : "promise")} (@${catalysts[0].goal}), due ${/^\d{4}-\d{2}$/.test(catalysts[0].date) ? new Date(`${catalysts[0].date}-15`).toLocaleDateString("en-US", { month: "long", year: "numeric" }) : catalysts[0].date}.` : null,
      `${catalysts.filter((c) => c.date <= in90).length} catalysts in the next 90 days, ${catalysts.length} in total.`,
    ].filter(Boolean),
    leaders: [
      topCountry ? `${topCountry[0]} publishes the most on ${topCountry[1]} of ${fields.length} goals.` : null,
      fastestField ? `Fastest-growing field: @${fastestField.goal} (+${Math.round((fastestField.growth ?? 0) * 100)}% in 3 years).` : null,
    ].filter(Boolean),
    bottlenecks: [
      topKind ? `Most bottlenecks wait on ${topKind[0] === "knowledge" ? "knowledge (we don't yet know how)" : topKind[0]}: ${topKind[1]} of ${bottlenecks.length} goals.` : null,
      mostBlocked?.blocked ? `@${mostBlocked.handle} has the most blocked problems (${mostBlocked.blocked}).` : null,
    ].filter(Boolean),
    opportunities: [`${funding.length} problems are held back mainly by money, ${quiet.length} have gone quiet, ${hot.length} are heating up.`],
  };

  // ---- Money flows: federal grant money per goal by quarter, and new $1M+ grants (last 90 days).
  const now = new Date(), m = now.getUTCMonth() + 1;
  const curFY = m >= 10 ? now.getUTCFullYear() + 1 : now.getUTCFullYear(), curQ = Math.floor(((m - 10 + 12) % 12) / 3) + 1;
  const qIndex = (fy: number, q: number) => fy * 4 + q;
  // USAspending descriptions are often in capitals: the title part, in sentence case.
  const calm = (t: string) => { const up = t.replace(/[^A-Z]/g, "").length, low = t.replace(/[^a-z]/g, "").length; return up > low * 2 ? t.toLowerCase().replace(/(^\s*\w|[.!?]\s+\w)/g, (m) => m.toUpperCase()) : t; };
  const short = (d: string) => calm(String(d ?? "").split(/ -|PROJECT SUMMARY|ABSTRACT|PURPOSE:/i)[0].replace(/\s+/g, " ").trim().slice(0, 140));
  // deno-lint-ignore no-explicit-any
  const moneyGoals: any[] = money.map((mg: { goal_id: number; quarters: { fy: number; q: number; amount: number }[]; recipients: unknown[] }) => {
    const g = goalOf.get(mg.goal_id); if (!g) return null;
    // Full quarters only (the current one is still filling up).
    const qs = [...mg.quarters].filter((x) => qIndex(x.fy, x.q) < qIndex(curFY, curQ)).sort((a, b) => qIndex(a.fy, a.q) - qIndex(b.fy, b.q));
    const last4 = qs.slice(-4).reduce((t, x) => t + x.amount, 0), prior4 = qs.slice(-8, -4).reduce((t, x) => t + x.amount, 0);
    const mine = awardRows.filter((a: { goal_id: number }) => a.goal_id === mg.goal_id);
    return { goal: g.handle, slug: g.slug, quarters: qs.slice(-12).map((x) => ({ label: `FY${String(x.fy).slice(2)} Q${x.q}`, amount: x.amount })),
      last4, prior4, change: prior4 > 0 && last4 > 0 ? round(last4 / prior4 - 1, 2) : null, new_awards: mine.length, new_sum: mine.reduce((t: number, a: { amount: number }) => t + Number(a.amount), 0) };
  }).filter(Boolean).sort((a, b) => b!.last4 - a!.last4);
  // deno-lint-ignore no-explicit-any
  const awards: any[] = awardRows.map((a: { goal_id: number; node_key: string | null; recipient: string; agency: string; amount: number; start_date: string; description: string; url: string; first_seen: string }) => {
    const g = goalOf.get(a.goal_id); if (!g) return null;
    return { goal: g.handle, slug: g.slug, key: a.node_key, problem: a.node_key ? titles.get(`${a.goal_id}/${a.node_key}`) ?? null : null,
      recipient: String(a.recipient ?? "").replace(/^the /i, "").replace(/,? the$/i, "").split(" - ")[0], agency: a.agency, amount: Number(a.amount), title: short(a.description), url: a.url, first_seen: a.first_seen };
  }).filter(Boolean);

  // ---- The race: who is putting the most into each goal. Grant money (last 12 months, with rank a
  // year earlier), active trials they sponsor and papers (last 3 years), one row per organization.
  const norm = (n: string) => String(n ?? "").toLowerCase().replace(/^(the )?(regents|trustees|board of regents|president and fellows) of (the )?/, "").replace(/,? (the|inc\.?|llc|incorporated)$/g, "").replace(/[^a-z0-9 ]/g, " ").replace(/\s+/g, " ").trim();
  // deno-lint-ignore no-explicit-any
  const display = (n: string) => String(n ?? "").replace(/^the /i, "").replace(/,? the$/i, "").split(" - ")[0].replace(/\s+/g, " ").trim();
  const race: any[] = goals.map((g) => {
    type Org = { name: string; grants: number; rank: number | null; prior_rank: number | null; trials: number; papers: number };
    const orgs = new Map<string, Org>();
    const get = (name: string) => { const k = norm(name); if (!orgs.has(k)) orgs.set(k, { name: display(name), grants: 0, rank: null, prior_rank: null, trials: 0, papers: 0 }); return orgs.get(k)!; };
    const mg = money.find((x: { goal_id: number }) => x.goal_id === g.id);
    for (const r of (mg?.recipients ?? []) as { name: string; amount: number; rank: number; prior_rank: number | null }[]) Object.assign(get(r.name), { grants: r.amount, rank: r.rank, prior_rank: r.prior_rank });
    for (const t of pipeRows) if (t.goal_id === g.id && t.sponsor) get(t.sponsor).trials++;
    const it = intel.find((i: { goal_id: number }) => i.goal_id === g.id);
    for (const i of (it?.institutions ?? []) as { name: string; papers: number }[]) get(i.name).papers = i.papers;
    const list = [...orgs.values()];
    const tot = { g: list.reduce((t, o) => t + o.grants, 0) || 1, t: list.reduce((t, o) => t + o.trials, 0) || 1, p: list.reduce((t, o) => t + o.papers, 0) || 1 };
    const scored = list.map((o) => ({ ...o, score: o.grants / tot.g + o.trials / tot.t + o.papers / tot.p, move: o.rank && o.prior_rank ? o.prior_rank - o.rank : null, new_entry: !!o.rank && !o.prior_rank }))
      .sort((a, b) => b.score - a.score).slice(0, 12).map((o, i) => ({ ...o, place: i + 1, score: round(o.score, 3) }));
    return scored.length ? { goal: g.handle, slug: g.slug, orgs: scored } : null;
  }).filter(Boolean);
  // deno-lint-ignore no-explicit-any
  const climbers: any[] = race.flatMap((r) => r.orgs.filter((o: any) => o.rank && o.rank <= 10 && (o.new_entry || (o.move ?? 0) >= 5)).map((o: any) => ({ goal: r.goal, slug: r.slug, name: o.name, rank: o.rank, prior_rank: o.prior_rank, grants: o.grants })))
    .sort((a, b) => ((b.prior_rank ?? 60) - (b.rank ?? 0)) - ((a.prior_rank ?? 60) - (a.rank ?? 0)));

  // ---- The pipeline: every active trial on the health goals, by phase and by who runs it.
  const PHASES = ["Early phase 1", "Phase 1", "Phase 1/Phase 2", "Phase 2", "Phase 2/Phase 3", "Phase 3", "Phase 4", "Not phased"];
  const WHO: Record<string, string> = { INDUSTRY: "Companies", OTHER: "Universities and hospitals", NIH: "Government", FED: "Government", OTHER_GOV: "Government", NETWORK: "Research networks" };
  const phaseRank = (p: string) => { const i = PHASES.indexOf(p); return i < 0 ? -1 : i === PHASES.length - 1 ? -1 : i; };
  // deno-lint-ignore no-explicit-any
  const pipeline: any[] = goals.map((g) => {
    const ts = pipeRows.filter((t: { goal_id: number }) => t.goal_id === g.id);
    if (!ts.length) return null;
    const by_phase = PHASES.map((p) => ({ phase: p, n: ts.filter((t: { phase: string }) => t.phase === p).length })).filter((x) => x.n);
    const who: Record<string, number> = {}, spons: Record<string, number> = {};
    for (const t of ts) { const w = WHO[t.sponsor_class] ?? "Other"; who[w] = (who[w] ?? 0) + 1; if (t.sponsor) spons[t.sponsor] = (spons[t.sponsor] ?? 0) + 1; }
    const trials = [...ts].sort((a, b) => phaseRank(b.phase) - phaseRank(a.phase) || String(a.completion ?? "9").localeCompare(String(b.completion ?? "9"))).slice(0, 200)
      .map((t) => ({ nct: t.nct, title: t.title, phase: t.phase, status: t.status, sponsor: t.sponsor, who: WHO[t.sponsor_class] ?? "Other", completion: t.completion, enrollment: t.enrollment, key: t.node_key,
        problem: t.node_key ? titles.get(`${g.id}/${t.node_key}`) ?? null : null, url: `https://clinicaltrials.gov/study/${t.nct}` }));
    return { goal: g.handle, slug: g.slug, total: ts.length, phased: ts.filter((t: { phase: string }) => t.phase !== "Not phased").length, late: ts.filter((t: { phase: string }) => /Phase [34]|Phase 2\/Phase 3/.test(t.phase)).length,
      by_phase, who: Object.entries(who).map(([who, n]) => ({ who, n })).sort((a, b) => b.n - a.n),
      sponsors: Object.entries(spons).map(([name, n]) => ({ name, n })).sort((a, b) => b.n - a.n).slice(0, 8), trials };
  }).filter(Boolean);
  const pipeTotal = pipeline.reduce((t, p) => t + p!.total, 0), pipeLate = pipeline.reduce((t, p) => t + p!.late, 0);
  const pipeCo = pipeline.reduce((t, p) => t + (p.who.find((w: { who: string; n: number }) => w.who === "Companies")?.n ?? 0), 0);

  const usd = (x: number) => x >= 1e9 ? `$${(x / 1e9).toFixed(1)}B` : x >= 1e6 ? `$${(x / 1e6).toFixed(x >= 1e8 ? 0 : 1)}M` : `$${Math.round(x / 1e3)}K`;
  const newSum: number = awards.reduce((t: number, a) => t + a.amount, 0);
  const upMost = by(moneyGoals.filter((x) => x.change != null && x.prior4 >= 5e6), (x) => x.change);
  const downMost = by(moneyGoals.filter((x) => x.change != null && x.prior4 >= 5e6), (x) => -x.change);
  Object.assign(answers, {
    money: [
      awards.length ? `${awards.length} new federal grants of $1M+ in the last 90 days, ${usd(newSum)} in total.` : null,
      full && awards[0] ? `Biggest: ${usd(awards[0].amount)} to ${awards[0].recipient} (@${awards[0].goal}).` : null,
      upMost && upMost.change > 0 ? `Funding up most: @${upMost.goal}, ${Math.round(upMost.change * 100)}% more in the last 4 quarters than the 4 before.` : null,
      downMost && downMost.change < 0 ? `Funding down most: @${downMost.goal}, ${Math.round(downMost.change * 100)}%.` : null,
    ].filter(Boolean),
    race: [
      climbers.length ? `${climbers.length} organizations broke into a top 10 or climbed 5+ places in a year.` : null,
      full && climbers[0] ? `Biggest climber: ${climbers[0].name}, ${climbers[0].prior_rank ? `#${climbers[0].prior_rank} to #${climbers[0].rank}` : `new at #${climbers[0].rank}`} on @${climbers[0].goal}.` : null,
    ].filter(Boolean),
    pipeline: pipeTotal ? [
      `${pipeTotal} active trials across ${pipeline.length} health goals; ${pipeLate} in Phase 3 or later.`,
      `Companies run ${Math.round(pipeCo / pipeTotal * 100)}% of them; universities and hospitals run most of the rest.`,
    ] : [],
  });

  // ---- Crossovers: problems shared by two goals (crossovers function). Keystones are clusters of
  // linked problems; ripples are recent moves on one side of a link, shown with the goals they reach.
  // Only links whose two goals are still on the map (a retired goal's links would arrive as null ends).
  const cross: { goal_a: number; key_a: string; goal_b: number; key_b: string; shared_papers: number; source: string; why: string }[] =
    (await db("crossovers?source=neq.rejected&select=goal_a,key_a,goal_b,key_b,shared_papers,source,why&order=goal_a.asc,key_a.asc,goal_b.asc,key_b.asc&limit=5000").catch(() => []))
      // deno-lint-ignore no-explicit-any
      .filter((c: any) => goalOf.has(c.goal_a) && goalOf.has(c.goal_b));
  const nodeInfo = new Map(nodes.map((n) => [`${n.goal_id}/${n.key}`, n]));
  const nref = (gid: number, key: string) => {
    const g = goalOf.get(gid), n = nodeInfo.get(`${gid}/${key}`);
    return g && n ? { goal: g.handle, slug: g.slug, key, title: n.title, status: ["solved", "in_progress", "blocked"].includes(n.status) ? n.status : "open" } : null;
  };
  const partners = new Map<string, { gid: number; key: string; why: string }[]>();
  for (const c of cross) {
    (partners.get(`${c.goal_a}/${c.key_a}`) ?? partners.set(`${c.goal_a}/${c.key_a}`, []).get(`${c.goal_a}/${c.key_a}`)!).push({ gid: c.goal_b, key: c.key_b, why: c.why });
    (partners.get(`${c.goal_b}/${c.key_b}`) ?? partners.set(`${c.goal_b}/${c.key_b}`, []).get(`${c.goal_b}/${c.key_b}`)!).push({ gid: c.goal_a, key: c.key_a, why: c.why });
  }
  // Clusters (union-find over linked problems).
  const parent = new Map<string, string>();
  const find = (x: string): string => { let r = x; while (parent.get(r) && parent.get(r) !== r) r = parent.get(r)!; parent.set(x, r); return r; };
  for (const c of cross) { const a = `${c.goal_a}/${c.key_a}`, b = `${c.goal_b}/${c.key_b}`; if (!parent.has(a)) parent.set(a, a); if (!parent.has(b)) parent.set(b, b); parent.set(find(a), find(b)); }
  const groups = new Map<string, string[]>();
  for (const k of parent.keys()) (groups.get(find(k)) ?? groups.set(find(k), []).get(find(k))!).push(k);
  const cut30x = Date.now() - 30 * DAY;
  // A problem's moves in 30 days: posts, plus new federal awards of $1M+ on it (grants and NASA/DOE contracts).
  const movesOn = (k: string) => posts.filter((p) => `${p.goal_id}/${p.node_key}` === k && ["advance", "setback", "solved", "bottleneck"].includes(p.kind) && new Date(p.created_at).getTime() >= cut30x).length
    // deno-lint-ignore no-explicit-any
    + awardRows.filter((a: any) => `${a.goal_id}/${a.node_key}` === k && new Date(a.first_seen).getTime() >= cut30x).length;
  // deno-lint-ignore no-explicit-any
  const keystones: any[] = [...groups.values()].map((ks) => {
    // deno-lint-ignore no-explicit-any
    const members: any[] = ks.map((k) => { const [gid, ...rest] = k.split("/"); const key = rest.join("/"); const r = nref(Number(gid), key); return r ? { ...r, gid: Number(gid), ...problemMetrics(Number(gid), key), moves30: movesOn(k), links: partners.get(k)?.length ?? 0 } : null; }).filter(Boolean);
    if (members.length < 2) return null;
    const hub = [...members].sort((a, b) => b.links - a.links)[0];
    const links = cross.filter((c) => ks.includes(`${c.goal_a}/${c.key_a}`)).map((c) => ({ a: nref(c.goal_a, c.key_a), b: nref(c.goal_b, c.key_b), why: c.why, papers: c.shared_papers, source: c.source })).filter((l) => l.a && l.b);
    const goalsIn = [...new Set(members.map((m) => m.slug))];
    // The keystone's own description is its hub problem's (Manager, Dec 31: the page showed one linked pair's "why").
    const hn = nodeInfo.get(`${hub.gid}/${hub.key}`) as { plain_why?: string; why?: string } | undefined;
    return { title: hub.title, desc: hn?.plain_why || hn?.why || null, hub: { slug: hub.slug, key: hub.key, goal: hub.goal }, goals: goalsIn.length, handles: [...new Set(members.map((m) => m.goal))], members, links,
      unsolved: members.filter((m) => m.status !== "solved").length, funding: members.reduce((t, m) => t + (m.funding || 0), 0), papers_last: members.reduce((t, m) => t + (m.papers_last || 0), 0), moves30: members.reduce((t, m) => t + m.moves30, 0) };
  }).filter(Boolean).sort((a: any, b: any) => b.goals - a.goals || b.moves30 - a.moves30 || b.members.length - a.members.length || b.papers_last - a.papers_last);
  // Ripples: the last 30 days of moves (and new $1M+ grants) on a linked problem.
  // deno-lint-ignore no-explicit-any
  const ripples: any[] = [];
  for (const p of posts) {
    if (!["advance", "setback", "solved", "bottleneck"].includes(p.kind) || new Date(p.created_at).getTime() < cut30x) continue;
    const ps = partners.get(`${p.goal_id}/${p.node_key}`); if (!ps) continue;
    const from = nref(p.goal_id, p.node_key); if (!from) continue;
    ripples.push({ kind: p.kind, at: p.created_at, post: p.id, headline: p.plain_headline || p.headline, from, affects: ps.map((x) => ({ ...nref(x.gid, x.key), why: x.why })).filter((x) => x.slug) });
  }
  for (const a of awardRows) {
    if (!a.node_key || Number(a.amount) < 5e6 || new Date(a.first_seen).getTime() < cut30x) continue; // big grants only
    const ps = partners.get(`${a.goal_id}/${a.node_key}`); if (!ps) continue;
    const from = nref(a.goal_id, a.node_key); if (!from) continue;
    ripples.push({ kind: "grant", at: a.first_seen, headline: `${usd(Number(a.amount))} federal ${String(a.award_id ?? "").startsWith("CONT_") ? "contract" : "grant"} to ${String(a.recipient ?? "").replace(/^the /i, "").split(" - ")[0]}`, url: a.url, from, affects: ps.map((x) => ({ ...nref(x.gid, x.key), why: x.why })).filter((x) => x.slug) });
  }
  // Dates that just came due on a linked problem (a trial's completion month, last month or this one).
  const ymPrev = new Date(Date.now() + 3600_000 - 31 * DAY).toISOString().slice(0, 7);
  for (const c of recentCatalysts) {
    if (c.kind !== "trial" || c.date < ymPrev || !c.key) continue;
    const ps = partners.get(`${c.goal_id}/${c.key}`); if (!ps) continue;
    const from = nref(c.goal_id, c.key); if (!from) continue;
    ripples.push({ kind: "due", at: `${c.date}-01`, headline: `Due: ${c.title}`, url: c.url, from, affects: ps.map((x) => ({ ...nref(x.gid, x.key), why: x.why })).filter((x) => x.slug) });
  }
  ripples.sort((a, b) => String(b.at).localeCompare(String(a.at)));
  // The web: every goal pair with how many problems they share.
  const edgeMap = new Map<string, number>();
  for (const c of cross) { const k = `${goalOf.get(c.goal_a)?.slug}|${goalOf.get(c.goal_b)?.slug}`; edgeMap.set(k, (edgeMap.get(k) ?? 0) + 1); }
  const web = { goals: goals.map((g) => ({ slug: g.slug, handle: g.handle, mapped_at: g.mapped_at })), edges: [...edgeMap].map(([k, n]) => { const [a, b] = k.split("|"); return { a, b, n }; }).sort((x, y) => y.n - x.n) };
  const linksOf = (a: string, b: string) => cross.filter((c) => { const sa = goalOf.get(c.goal_a)?.slug, sb = goalOf.get(c.goal_b)?.slug; return (sa === a && sb === b) || (sa === b && sb === a); })
    .map((c) => ({ a: nref(c.goal_a, c.key_a), b: nref(c.goal_b, c.key_b), why: c.why, papers: c.shared_papers, source: c.source })).filter((l) => l.a && l.b);
  const webLinks = Object.fromEntries(web.edges.map((e) => [`${e.a}|${e.b}`, linksOf(e.a, e.b)]));
  // A link papers missed (found by reading the problems), a different one each week.
  const aiLinks = cross.filter((c) => c.source === "ai" && c.why);
  const pick = aiLinks.length ? aiLinks[Math.floor(Date.now() / (7 * DAY)) % aiLinks.length] : null;
  const surprise = pick ? { a: nref(pick.goal_a, pick.key_a), b: nref(pick.goal_b, pick.key_b), why: pick.why } : null;
  Object.assign(answers, {
    crossovers: [
      `${cross.length} links between problems in different goals: progress on one side moves ${keystones.filter((k) => k.goals >= 3).length ? "two or three goals at once" : "two goals at once"}.`,
      keystones[0] ? `Biggest keystone: ${full ? `“${keystones[0].title}”` : "a problem"} links ${keystones[0].handles.map((h: string) => `@${h}`).join(", ")}.` : null,
      ripples.length ? `${ripples.length} moves in the last 30 days rippled into another goal.` : null,
      surprise?.a && surprise.b ? `Surprising link: @${surprise.a.goal} and @${surprise.b.goal}. ${full ? surprise.why : ""}`.trim() : null,
    ].filter(Boolean),
  });

  // ---- What would fix a problem: Parallax's cost estimate (next step, to solve) and the open ideas
  // from the Ideas Lab, cheapest first test first. For shared problems and radar problems.
  const [costRows, ideaRows] = await Promise.all([
    db("node_costs?select=goal_id,node_key,next_step,next_low,next_high,solve_low,solve_high,confidence,sourced,scoped_at,not_costed&limit=20000").catch(() => []),
    db("ideas?status=eq.open&select=id,goal_id,node_key,title,pitch,test_low,test_high,novelty&limit=20000").catch(() => []),
  ]);
  const fixKeys = new Set<string>([...partners.keys()]);
  for (const p of problems) if (p.funding > 0 && p.growth != null) fixKeys.add(`${goals.find((g) => g.slug === p.slug)?.id}/${p.key}`);
  // deno-lint-ignore no-explicit-any
  const fixes: Record<string, any> = {};
  for (const k of fixKeys) {
    const [gid, ...rest] = k.split("/"); const key = rest.join("/"), g = goalOf.get(Number(gid)); if (!g) continue;
    const c = costRows.find((r: { goal_id: number; node_key: string }) => r.goal_id === Number(gid) && r.node_key === key);
    const ideas = ideaRows.filter((r: { goal_id: number; node_key: string }) => r.goal_id === Number(gid) && r.node_key === key)
      .sort((a: { test_low: number | null }, b: { test_low: number | null }) => (a.test_low ?? 1e15) - (b.test_low ?? 1e15)).slice(0, 3)
      .map((r: { id: number; title: string; pitch: string; test_low: number | null; test_high: number | null; novelty: string }) => ({ id: r.id, title: r.title, pitch: r.pitch, test_low: r.test_low, test_high: r.test_high, novelty: r.novelty }));
    if (!c && !ideas.length) continue;
    fixes[`${g.slug}/${key}`] = { cost: c ? { next_step: c.next_step, next_low: c.next_low, next_high: c.next_high, solve_low: c.solve_low, solve_high: c.solve_high, confidence: c.confidence,
      // Whether the range builds on a published budget or contract, as the goal page says (QA, Dec 28).
      sourced: c.sourced === true, scoped: !!c.scoped_at, not_costed: c.not_costed === true } : null, ideas };
  }

  // Remember which problems are in the opportunity corner (for watchlist alerts about new ones).
  const opps = radarPoints(problems).filter((r) => r.opportunity);
  if (opps.length) {
    const idOf = new Map(goals.map((g) => [g.slug, g.id]));
    await fetch(`${SB}/rest/v1/radar_opportunities?on_conflict=goal_id,node_key`, {
      method: "POST", headers: { apikey: SRK, Authorization: `Bearer ${SRK}`, "Content-Type": "application/json", Prefer: "resolution=merge-duplicates,return=minimal" },
      body: JSON.stringify(opps.map((r) => ({ goal_id: idOf.get(r.slug), node_key: r.key, last_seen: new Date().toISOString() }))),
    }).catch(() => {});
  }
  const body = {
    access: full ? "full" : "preview",
    signed_in: !!uid,
    status,
    price: `$${(CENTS / 100).toFixed(CENTS % 100 ? 2 : 0)}/month`,
    trial_days: Number(Deno.env.get("PRO_TRIAL_DAYS") ?? "0"), // the free trial is off for now
    year_price: `$${(Number(Deno.env.get("TERMINAL_YEAR_PRICE_CENTS") ?? String(CENTS * 10)) / 100).toFixed(0)}/year`,
    generated_at: new Date().toISOString(),
    kpis,
    blockers: Object.entries(blockers).map(([kind, count]) => ({ kind, count })).sort((a, b) => b.count - a.count),
    goals: full ? rows : [], // the tables are for subscribers only
    goals_total: rows.length,
    problems: full ? problems : [],
    problems_total: problems.length,
    history: full ? history : [],
    index, index_history: full ? indexHistory : [],
    research,
    tape: full ? tape : [],
    tape_total: tape.length,
    matrix: full ? matrix : {},
    bottlenecks: full ? bottlenecks : [],
    bottlenecks_total: full ? bottlenecks.length : null,
    brief: brief ? (full ? brief : { week: brief.week }) : null, // locked sections reveal nothing
    opportunities: full ? { funding, quiet, hot } : null,
    opportunity_counts: full ? { funding: funding.length, quiet: quiet.length, hot: hot.length } : null,
    fields: full ? fields : [],
    fields_total: fields.length,
    radar: full ? radarPoints(problems) : [],
    catalysts: full ? catalysts : [],
    catalysts_recent: full ? recentCatalysts : [],
    catalysts_resolved: full ? resolved : [],
    // deno-lint-ignore no-explicit-any
    research_cards: full ? researchCards.map((c: any) => { const g = goalOf.get(c.goal_id); return g ? { ...c, slug: g.slug, goal: g.handle } : null; }).filter(Boolean) : [],
    catalysts_total: catalysts.length,
    answers: full ? answers : null, // the plain-language findings are part of what Plus delivers
    money: full ? { goals: moneyGoals, awards } : null,
    race: full ? { goals: race, climbers } : null,
    pipeline: full ? pipeline : null,
    crossovers: full ? { keystones, ripples: ripples.slice(0, 60), web, links: webLinks } : null,
    fixes: full ? fixes : null,
    crossover_totals: { links: cross.length, keystones: keystones.length, ripples: ripples.length },
    market_totals: { awards: awards.length, awards_sum: newSum, climbers: climbers.length, trials: pipeTotal, health_goals: pipeline.length },
    // What visitors see of each locked section: a small, deliberate sample (about one item in ten),
    // cut here on the server so nothing more ever leaves it. Tables and CSV stay subscriber-only.
    // What visitors get: what each section holds and how much, never the findings themselves.
    // Cut here on the server, so the full data can't be read from the network either.
    preview: full ? null : {
      brief: brief ? { week: brief.week, headline: brief.headline, moved_total: brief.moved?.length ?? 0, watch_total: brief.watch?.length ?? 0, money_total: brief.money?.length ?? 0 } : null,
      opportunity_counts: { funding: funding.length, quiet: quiet.length, hot: hot.length },
      bottlenecks_total: bottlenecks.length,
      // Calendar: when the next two are due and for which goal, without what they are.
      catalysts: catalysts.slice(0, 2).map((c) => ({ kind: c.kind, date: c.date, goal: c.goal, slug: c.slug })),
      catalysts_recent: recentCatalysts.slice(0, 2).map((c) => ({ kind: c.kind, date: c.date, goal: c.goal, slug: c.slug })),
      money: { goals: moneyGoals.length },
      // Crossovers: which goals are linked, and how strongly (counts), with no problem names.
      crossovers: { web },
      pipeline: pipeline.map((p) => ({ goal: p!.goal, slug: p!.slug, total: p!.total, late: p!.late })),
    },
  };
  await fetch(`${SB}/rest/v1/terminal_cache?on_conflict=full_access`, {
    method: "POST", headers: { apikey: SRK, Authorization: `Bearer ${SRK}`, "Content-Type": "application/json", Prefer: "resolution=merge-duplicates,return=minimal" },
    body: JSON.stringify({ full_access: full, body, at: new Date().toISOString() }),
  }).catch(() => {});
  return body;
}

// Problems whose count was checked by hand and is right, as "<goal slug>:<node key>" (keep in step with index.html).
// Reviewed Dec 31: genuinely large fields (keep in step with index.html).
// Held by hand until reviewed, whatever the rule says (keep in step with index.html).
const FIELD_HELD = new Set<string>(["clean-orbits:b1.3", "clean-orbits:b3.1", "earthquake-early-warning:b5.2"]);
// Dec 31, second batch (Teams): bci b2.4, space-solar-power b2.1, moon-base b2.5, top 2025 results read and on topic.
// Jan 1 2027 (owner's decision): planetary-defense b6.2 and clean-orbits b5.4 are shown.
const FIELD_REVIEWED = new Set<string>(["restore-coral-reefs:b6.3", "clean-water:b4.2", "clean-orbits:b1.1", "brain-computer-interfaces:b2.4", "space-solar-power:b2.1", "moon-base:b2.5", "planetary-defense:b6.2", "clean-orbits:b5.4"]);
export function fieldOutliers(rows: { goal_id: number; node_key: string; year: number; n: number }[], slugOf: Map<number, string>, lastYear: number) {
  const by = new Map<string, number[]>();
  for (const r of rows) if (r.n > 0) { const k = `${r.goal_id}/${r.year}`; (by.get(k) ?? by.set(k, []).get(k)!).push(r.n); }
  const med = new Map<string, number>();
  for (const [k, ns] of by) {
    if (ns.length < 3) continue;
    ns.sort((a, b) => a - b);
    med.set(k, ns.length % 2 ? ns[(ns.length - 1) / 2] : (ns[ns.length / 2 - 1] + ns[ns.length / 2]) / 2);
  }
  // Rule B (Manager and QA, Dec 31), the same as the site: held only if 3+ of the years are over 10x, or the last
  // full year is, or 2+ of the last 5 full years are.
  const over = new Map<string, Set<number>>();
  for (const r of rows) {
    const m = med.get(`${r.goal_id}/${r.year}`);
    if (m != null && r.n > 10 * m) { const k = `${r.goal_id}/${r.node_key}`; (over.get(k) ?? over.set(k, new Set()).get(k)!).add(r.year); }
  }
  const held = new Set<string>();
  for (const [k, ys] of over) {
    const [gid, key] = [Number(k.split("/")[0]), k.slice(k.indexOf("/") + 1)];
    const recent = [...ys].filter((y) => y >= lastYear - 4).length;   // over-years in the last 5 full years
    if ((ys.size >= 3 || ys.has(lastYear) || recent >= 2) && !FIELD_REVIEWED.has(`${slugOf.get(gid)}:${key}`)) held.add(k);
  }
  for (const r of rows) if (FIELD_HELD.has(`${slugOf.get(r.goal_id)}:${r.node_key}`)) held.add(`${r.goal_id}/${r.node_key}`);
  return held;
}

// The last report per access level, kept in this instance for a minute (owner, Dec 30: Your Parallax waited for a
// 1.5 MB read of terminal_cache on every open).
const MEM = new Map<boolean, { body: Record<string, unknown>; at: string; got: number }>();
// One rebuild at a time per access level; when it lands, it is the copy in memory (QA, Dec 30: a stale copy kept in
// memory for a minute would otherwise start a rebuild on every call in that minute).
const BUILDING = new Map<boolean, Promise<unknown>>();
const rebuild = (full: boolean) => {
  if (!BUILDING.has(full)) BUILDING.set(full, build(full).then((b) => { MEM.set(full, { body: b as Record<string, unknown>, at: new Date().toISOString(), got: Date.now() }); return b; }).finally(() => BUILDING.delete(full)));
  return BUILDING.get(full)!;
};
// What Your Parallax's feed doesn't use (it reads catalysts, research cards, money.awards and the header): left out of a
// {"slim": true} reply, which goes from about 1.5 MB to 0.2 MB. Every other tab asks for the full report.
const HEAVY = ["problems", "pipeline", "crossovers", "fixes", "history", "race", "fields", "opportunities", "tape"];
const slimmed = (b: Record<string, unknown>) => {
  const o: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(b)) if (!HEAVY.includes(k)) o[k] = v;
  const m = b.money as { awards?: unknown } | undefined;
  if (m) o.money = { awards: m.awards ?? [] };
  return { ...o, slim: true };
};

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: CORS });
  if (req.method !== "POST") return json({ error: "POST only" }, 405);
  try {
    const ask = await req.clone().json().catch(() => ({}));
    const slim = ask?.slim === true;
    // Keep-warm (Manager, Dec 31: an hourly call keeps both reports under an hour old). It returns no report, and
    // rebuilds a tier only when its copy is over 5 minutes old and no build is running, so calling it often costs
    // nothing extra. No AI calls are made by build(): database reads only.
    if (ask?.warm === true) {
      const rows = await db("terminal_cache?select=full_access,at").catch(() => []);
      const age = (f: boolean) => { const r = rows.find((x: { full_access: boolean }) => x.full_access === f); return r ? Date.now() - new Date(r.at).getTime() : Infinity; };
      const started = [false, true].filter((f) => age(f) > 5 * 60_000 && !BUILDING.has(f));
      const work = Promise.all(started.map((f) => rebuild(f).catch((e) => console.error("terminal warm failed:", e instanceof Error ? e.message : e))));
      // deno-lint-ignore no-explicit-any
      if (typeof (globalThis as any).EdgeRuntime !== "undefined") (globalThis as any).EdgeRuntime.waitUntil(work); else await work;
      return json({ ok: true, rebuilding: started.map((f) => (f ? "full" : "preview")) });
    }
    const uid = await userId(req);
    const sub = uid ? (await db(`subscriptions?user_id=eq.${uid}&select=status,plan,current_period_end`))[0] : null;
    const status: string = sub?.status ?? "none";
    const admin = Deno.env.get("ADMIN_TOKEN");
    // The Terminal is Pro: a Plus subscription alone doesn't open it.
    const full = (PAID.includes(status) && sub?.plan !== "plus") || (!!admin && req.headers.get("x-admin-token") === admin); // admin: for testing the full view
    // The report takes a few seconds to build and is the same for everyone with the same access:
    // a warm copy serves the next 5 minutes, with this person's own fields filled in.
    // The report takes a few seconds to build and is the same for everyone with the same access.
    // The last copy is served at once (with this person's own fields); one older than 5 minutes is
    // rebuilt in the background for the next visitor.
    const mem = MEM.get(full);
    const hit = mem && Date.now() - mem.got < 60_000 ? mem : (await db(`terminal_cache?full_access=eq.${full}&select=body,at`).catch(() => []))[0];
    if (hit && hit !== mem) MEM.set(full, { body: hit.body, at: hit.at, got: Date.now() });
    // At most an hour old (Manager, Dec 31: a 24-hour limit let stale titles and counts show); older is rebuilt first.
    if (hit && Date.now() - new Date(hit.at).getTime() < 3600_000) {
      if (Date.now() - new Date(hit.at).getTime() > 5 * 60_000) {
        const again = rebuild(full).catch((e) => console.error("terminal rebuild failed:", e instanceof Error ? e.message : e));
        // deno-lint-ignore no-explicit-any
        if (typeof (globalThis as any).EdgeRuntime !== "undefined") (globalThis as any).EdgeRuntime.waitUntil(again);
      }
      return json({ ...(slim ? slimmed(hit.body) : hit.body), signed_in: !!uid, status });
    }
    const fresh = await rebuild(full);
    return json({ ...(slim ? slimmed(fresh as Record<string, unknown>) : fresh), signed_in: !!uid, status });
  } catch (e) {
    console.error("terminal failed:", e instanceof Error ? e.message : e);
    return json({ error: "The Terminal could not load right now. Please try again in a minute." }, 500);
  }
});
