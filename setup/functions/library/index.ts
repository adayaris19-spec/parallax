// PARALLAX library — Supabase Edge Function named `library`.
//
// Grows each goal's library of research. For every problem in the goal's tree it searches:
//   - OpenAlex (250M+ papers): the 200 most relevant, and the 100 most relevant from the last 5 years
//   - NASA's Technical Reports Server (NTRS): engineering reports, tests and mission studies
//   - PubMed: medicine and biology
// and links what it finds to the problem. The AI still reads only the most relevant handful;
// the library is what the counts, charts and (later) the Ideas lab draw on.
//
// One goal per call, with header x-parallax-admin: <ADMIN_TOKEN>:
//   POST {}                 the goal whose library is oldest (refreshed monthly)
//   POST {"slug": "mars"}   one goal now
//   POST {"probe": "lunar night power"}   test each source with one query
//   POST {"counts": true, "slug": "fusion", "dry": true}   recount with the anchored queries; returns the stored
//                           and new counts per problem for the last full year, writes nothing
//
// Anchored queries (QA, Dec 29 2026; setup/schema-library-anchors.sql). Plain relevance searches pulled in
// other senses of a word (sensor fusion, smart grids, SLAM), so links and counts now use
//   <goals.query_anchor> AND (<nodes.query_strict or nodes.query>) NOT (<goals.query_exclude> OR ...)
// and a paper is linked only if its title or abstract has an anchor term and no exclusion phrase.
// A refresh replaces a problem's links and counts: links the new search no longer returns are removed.
// After a recount, problems still above 10x their goal's median are logged in field_holds for review.
//
// Secrets: ADMIN_TOKEN, CONTACT_EMAIL, OPENALEX_API_KEY. OpenAlex charges per search, not per
// result, so asking for 200 results costs the same as asking for 5.

const SB = Deno.env.get("SUPABASE_URL")!;
const SRK = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const ADMIN = Deno.env.get("ADMIN_TOKEN") ?? "";
declare const EdgeRuntime: { waitUntil(p: Promise<unknown>): void } | undefined;
const MAIL = Deno.env.get("CONTACT_EMAIL") ?? "";
const OA_KEY = Deno.env.get("OPENALEX_API_KEY") ?? "";
const DAY = 86_400_000;

type Paper = { id: string; title: string; year: number | null; venue: string; url: string; first_author: string; cites: number | null; source: string; abstract?: string };
type Leaf = { key: string; query: string; query_strict: string | null };
type Anchor = { query_anchor: string | null; query_exclude: string[] | null };

// The anchored search for one problem, or its plain query when the goal has no anchor.
export function strictQuery(g: Anchor, l: Leaf) {
  const base = (l.query_strict || l.query).trim();
  if (!g.query_anchor) return base;
  const ex = (g.query_exclude ?? []).filter(Boolean);
  return `${g.query_anchor} AND (${base})${ex.length ? ` NOT (${ex.join(" OR ")})` : ""}`;
}
// The words and quoted phrases of an anchor clause: (lunar OR Moon OR "fusion energy") -> lunar, moon, fusion energy.
export function anchorTerms(anchor: string | null) {
  if (!anchor) return [];
  const terms: string[] = [];
  const re = /"([^"]+)"|([^\s()"]+)/g;
  let m;
  while ((m = re.exec(anchor))) { const t = (m[1] ?? m[2]).trim(); if (t && !/^(AND|OR|NOT)$/.test(t)) terms.push(t.toLowerCase()); }
  return terms;
}
const unq = (s: string) => s.replace(/^"|"$/g, "").toLowerCase();
const esc = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
// Whole words or phrases, case-insensitive ("Moon" matches "moon", not "Mooney").
const has = (text: string, phrase: string) => new RegExp(`(^|[^\\p{L}\\p{N}])${esc(phrase).replace(/[\s-]+/g, "[\\s-]+")}($|[^\\p{L}\\p{N}])`, "iu").test(text);
// The link-time check: an anchor term in the title or abstract, and no exclusion phrase. A goal with no anchor
// passes everything (as before).
export function linkOk(p: { title: string; abstract?: string }, terms: string[], exclude: string[], needAnchor = true) {
  // Every kind of dash counts as a hyphen ("Visual–Inertial" with an en dash matches "visual-inertial").
  const text = `${p.title} ${p.abstract ?? ""}`.replace(/[\u2010-\u2015\u2212]/g, "-");
  if ((exclude ?? []).some((x) => x && has(text, unq(x)))) return false;
  return !needAnchor || !terms.length || terms.some((t) => has(text, t));
}
// OpenAlex sends abstracts as an inverted index ({word: [positions]}).
export function abstractOf(inv: Record<string, number[]> | null | undefined) {
  if (!inv) return "";
  const out: string[] = [];
  for (const [w, ps] of Object.entries(inv)) for (const i of ps) out[i] = w;
  return out.filter(Boolean).join(" ").slice(0, 4000);
}

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });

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

// OpenAlex pacing (Manager, Dec 30: 7 of 22 counts got 429 right after the daily reset, a per-second limit).
// Every OpenAlex request in this function waits its turn: at most OA_PER_SEC starts a second, across all
// pools (3 a second: tested Dec 30, 8 a second still drew 429s). A 429, 502, 503 or 504 (OpenAlex gateway timeouts, Dec 30) is retried up to 3 times, waiting longer each time (Retry-After when given).
const OA_PER_SEC = 3;   // 8 still drew 429s in testing; 3 a second gave none
let oaNext = 0;
async function oaTurn() {
  const now = Date.now(), at = Math.max(now, oaNext);
  oaNext = at + Math.ceil(1000 / OA_PER_SEC);
  if (at > now) await new Promise((ok) => setTimeout(ok, at - now));
}
// deno-lint-ignore no-explicit-any
async function getJson(url: string, ms = 20000): Promise<any> {
  const oa = url.startsWith("https://api.openalex.org/");
  const waits = [3000, 8000, 20000];
  for (let attempt = 0; ; attempt++) {
    if (oa) await oaTurn();
    const ctl = new AbortController();
    const t = setTimeout(() => ctl.abort(), ms);
    try {
      const r = await fetch(url, { signal: ctl.signal, headers: { "User-Agent": `Parallax/1.0 (${MAIL || "research map"})`, Accept: "application/json" } });
      if ([429, 502, 503, 504].includes(r.status) && attempt < waits.length) {
        const ra = Number(r.headers.get("retry-after"));
        await r.body?.cancel();
        clearTimeout(t);
        await new Promise((ok) => setTimeout(ok, Number.isFinite(ra) && ra > 0 ? Math.min(ra * 1000, 30000) : waits[attempt]));
        continue;
      }
      if (!r.ok) throw new Error(`${new URL(url).host} answered ${r.status}`);
      return await r.json();
    } finally {
      clearTimeout(t);
    }
  }
}

const clean = (s: unknown, n = 300) => String(s ?? "").replace(/<[^>]+>/g, "").replace(/\s+/g, " ").trim().slice(0, n);

async function openAlex(q: string, per: number, from?: string): Promise<Paper[]> {
  const p = new URLSearchParams({ search: q, "per-page": String(per), filter: `type:article|review|preprint${from ? `,from_publication_date:${from}` : ""}`, select: "id,doi,title,publication_year,cited_by_count,primary_location,authorships,abstract_inverted_index" });
  if (MAIL) p.set("mailto", MAIL);
  if (OA_KEY) p.set("api_key", OA_KEY);
  const d = await getJson(`https://api.openalex.org/works?${p}`);
  // deno-lint-ignore no-explicit-any
  return (d.results ?? []).map((w: any) => ({
    id: String(w.id ?? "").split("/").pop() ?? "", title: clean(w.title), year: w.publication_year ?? null,
    venue: clean(w.primary_location?.source?.display_name, 200), url: w.doi ?? w.primary_location?.landing_page_url ?? String(w.id ?? ""),
    first_author: clean(w.authorships?.[0]?.author?.display_name, 120), cites: w.cited_by_count ?? null, source: "openalex",
    abstract: abstractOf(w.abstract_inverted_index),
  })).filter((x: Paper) => x.id && x.title);
}

// True research volume: papers per year across all of OpenAlex for a problem's search, in one
// request (group_by), without downloading them. The goal page's bars and momentum use these.
// What counts (Manager and QA, Dec 29): journal articles and reviews only, never Zenodo. Zenodo self-uploads
// and arXiv preprints made 2026 look twice 2025 on every Fusion problem (b1.4, anchored: 321 -> 575, of which
// 97 Zenodo and 74 arXiv), and a preprint is counted again when its journal version appears. Preprints can
// be counted separately (PREPRINT_COUNTS=1: one more request per problem, so a full recount costs twice as much).
const COUNTED = "type:article|review,primary_location.source.id:!S4306400562";
const PREPRINTS = "type:preprint,primary_location.source.id:!S4306400562";
const PREPRINT_COUNTS = Deno.env.get("PREPRINT_COUNTS") === "1";
async function yearCounts(q: string, how: "search" | "abstract" = "abstract", types = COUNTED): Promise<Record<number, number>> {
  const y1 = new Date().getUTCFullYear();
  const f = `${types},publication_year:2000-${y1}`;
  const p = new URLSearchParams(how === "search" ? { search: q, filter: f } : { filter: `${f},title_and_abstract.search:${q.replace(/[,:|]/g, " ")}` });
  p.set("group_by", "publication_year");
  if (MAIL) p.set("mailto", MAIL);
  if (OA_KEY) p.set("api_key", OA_KEY);
  const d = await getJson(`https://api.openalex.org/works?${p}`);
  const out: Record<number, number> = {};
  for (const x of d.group_by ?? []) { const y = Number(x.key); if (y >= 2000 && y <= y1) out[y] = Number(x.count) || 0; }
  return out;
}

async function ntrs(q: string, per: number): Promise<Paper[]> {
  const d = await getJson(`https://ntrs.nasa.gov/api/citations/search?q=${encodeURIComponent(q)}&page.size=${per}`);
  // deno-lint-ignore no-explicit-any
  return (d.results ?? []).map((r: any) => {
    const date = r.publications?.[0]?.publicationDate ?? r.distributionDate ?? r.created ?? "";
    return {
      id: `ntrs:${r.id}`, title: clean(r.title), year: Number(String(date).slice(0, 4)) || null,
      venue: clean(r.center?.name ? `NASA ${r.center.name}` : "NASA Technical Reports", 200), url: `https://ntrs.nasa.gov/citations/${r.id}`,
      first_author: clean(r.authorAffiliations?.[0]?.meta?.author?.name, 120), cites: null, source: "ntrs",
      abstract: clean(r.abstract, 4000),
    };
  }).filter((x: Paper) => x.title && x.id !== "ntrs:undefined");
}

async function pubmed(q: string, per: number): Promise<Paper[]> {
  const base = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils";
  const tool = `&tool=parallax${MAIL ? `&email=${encodeURIComponent(MAIL)}` : ""}`;
  const s = await getJson(`${base}/esearch.fcgi?db=pubmed&retmode=json&retmax=${per}&sort=relevance&term=${encodeURIComponent(q)}${tool}`);
  const ids: string[] = s.esearchresult?.idlist ?? [];
  if (!ids.length) return [];
  await new Promise((r) => setTimeout(r, 400)); // PubMed asks for at most 3 requests a second
  const d = await getJson(`${base}/esummary.fcgi?db=pubmed&retmode=json&id=${ids.join(",")}${tool}`);
  return ids.map((id): Paper | null => {
    const r = d.result?.[id];
    return r ? {
      id: `pmid:${id}`, title: clean(r.title), year: Number(String(r.pubdate ?? "").slice(0, 4)) || null, venue: clean(r.fulljournalname || r.source, 200),
      url: `https://pubmed.ncbi.nlm.nih.gov/${id}/`, first_author: clean(r.authors?.[0]?.name, 120), cites: null, source: "pubmed",
    } : null;
  }).filter((x): x is Paper => !!x && !!x.title);
}

async function pool<T, R>(items: T[], size: number, fn: (x: T) => Promise<R>): Promise<R[]> {
  const out: R[] = new Array(items.length);
  let next = 0;
  await Promise.all(Array.from({ length: Math.min(size, items.length) }, async () => {
    while (next < items.length) { const i = next++; out[i] = await fn(items[i]); }
  }));
  return out;
}

// OpenAlex gives each key $1 a day (a search costs $0.001), resetting at midnight UTC, plus any
// prepaid credit. New goals come first: refreshing an existing goal only runs while more than 40%
// of the FREE daily budget is left, so prepaid credit is kept for new goals' libraries.
async function oaRemaining(): Promise<number> {
  try {
    const r = await fetch(`https://api.openalex.org/rate-limit${OA_KEY ? `?api_key=${OA_KEY}` : ""}`, { headers: { Accept: "application/json" }, signal: AbortSignal.timeout(10000) });
    const d = await r.json();
    return Number(d.rate_limit?.daily_remaining_usd ?? 1);
  } catch { return 1; }
}
const REFRESH_FLOOR = 0.4;

// True research volume per problem (see yearCounts). One goal per call; monthly per goal.
async function countGoal(slug?: string, dry = false) {
  const goals = await db(`goals?status=eq.ready&select=id,slug,counts_at,query_anchor,query_exclude${slug ? `&slug=eq.${encodeURIComponent(slug)}` : ""}&order=counts_at.asc.nullsfirst`);
  const g = slug ? goals[0] : goals.find((x: { counts_at: string | null }) => !x.counts_at || Date.now() - new Date(x.counts_at).getTime() > 30 * DAY);
  if (!g) return { note: "every goal's counts are fresh" };
  if (!slug && g.counts_at && (await oaRemaining()) < REFRESH_FLOOR) return { note: "saving today's OpenAlex allowance for new goals" };
  const leaves: Leaf[] = await db(`nodes?goal_id=eq.${g.id}&parent_key=not.is.null&query=not.is.null&select=key,query,query_strict`);
  const errors: string[] = [];
  try { await yearCounts(leaves[0] ? strictQuery(g, leaves[0]) : "research", "search"); } catch (e) {
    if (String(e).includes("429")) return { slug: g.slug, note: "OpenAlex daily limit reached; will retry on a later run" };
  }
  const counts = await pool(leaves, 4, async (l) => {
    try { return await yearCounts(strictQuery(g, l), "search"); } catch (e) { errors.push(`${l.key}: ${e instanceof Error ? e.message : e}`); return null; }
  });
  // Optional: preprints per year, kept apart (node_field_years.preprints, setup/schema-field-preprints.sql), never
  // added to n. Every row carries the key or none does (PostgREST bulk inserts need the same keys).
  const pre = PREPRINT_COUNTS ? await pool(leaves, 4, async (l) => {
    try { return await yearCounts(strictQuery(g, l), "search", PREPRINTS); } catch { return null; }
  }) : leaves.map(() => null);
  const Y1 = new Date().getUTCFullYear() - 1;
  // Problems still above 10x the goal's median for the last full year: logged for review (the site hides them).
  // A failed count is null (not 0): it is never written, held or shown as zero.
  const last = leaves.map((l, i) => ({ key: l.key, n: counts[i] ? counts[i]![Y1] ?? 0 : null, q: strictQuery(g, l) }));
  const pos = last.map((x) => x.n).filter((n): n is number => n != null && n > 0).sort((a, b) => a - b);
  const med = pos.length ? (pos.length % 2 ? pos[(pos.length - 1) / 2] : (pos[pos.length / 2 - 1] + pos[pos.length / 2]) / 2) : 0;
  const holds = pos.length >= 3 ? last.filter((x) => x.n != null && x.n > 10 * med) as { key: string; n: number; q: string }[] : [];
  if (dry) {
    const stored = await db(`node_field_years?goal_id=eq.${g.id}&year=eq.${Y1}&select=node_key,n`);
    // deno-lint-ignore no-explicit-any
    const was = (k: string) => stored.find((r: any) => r.node_key === k)?.n ?? null;
    return { slug: g.slug, dry: true, year: Y1, counted: "articles and reviews, no Zenodo", goal_median: med, failed: last.filter((x) => x.n == null).length, problems: last.map((x) => ({ key: x.key, stored: was(x.key), anchored: x.n, held: holds.some((h) => h.key === x.key), query: x.q })), errors: errors.slice(0, 22) };
  }
  // Replace, not add: a counted problem's old rows go first (a year the new search doesn't return must not linger).
  for (const [i, l] of leaves.entries()) {
    if (!counts[i]) continue;
    await db(`node_field_years?goal_id=eq.${g.id}&node_key=eq.${encodeURIComponent(l.key)}`, { method: "DELETE", prefer: "return=minimal" });
  }
  const rows = leaves.flatMap((l, i) => counts[i] ? Object.entries(counts[i]!).map(([y, n]) => ({ goal_id: g.id, node_key: l.key, year: Number(y), n, ...(PREPRINT_COUNTS ? { preprints: pre[i] ? pre[i]![Number(y)] ?? 0 : null } : {}) })) : []);
  if (rows.length) await db("node_field_years?on_conflict=goal_id,node_key,year", { method: "POST", prefer: "resolution=merge-duplicates,return=minimal", body: rows });
  // Replace, not add: a recount clears this goal's unreviewed holds first, so a problem fixed since
  // (e.g. by query_strict) leaves the review list. Reviewed rows stay.
  await db(`field_holds?goal_id=eq.${g.id}&reviewed=eq.false`, { method: "DELETE", prefer: "return=minimal" }).catch((e) => errors.push(`holds: ${e instanceof Error ? e.message : e}`));
  // A problem a person already marked reviewed for this year is not logged again (the upsert would set
  // reviewed back to false).
  // If that read fails, log no holds this run (an empty set would flip reviewed rows to false).
  const rv: { node_key: string }[] | null = await db(`field_holds?goal_id=eq.${g.id}&year=eq.${Y1}&reviewed=eq.true&select=node_key`).catch(() => null);
  if (rv === null) errors.push("holds: reviewed read failed; no holds logged this run");
  const reviewed = new Set((rv ?? []).map((r) => r.node_key));
  const toLog = rv === null ? [] : holds.filter((h) => !reviewed.has(h.key));
  if (toLog.length) await db("field_holds?on_conflict=goal_id,node_key,year", { method: "POST", prefer: "resolution=merge-duplicates,return=minimal", body: toLog.map((h) => ({ goal_id: g.id, node_key: h.key, year: Y1, n: h.n, goal_median: med, query: h.q.slice(0, 2000), reviewed: false, at: new Date().toISOString() })) }).catch((e) => errors.push(`holds: ${e instanceof Error ? e.message : e}`));
  if (!errors.length) await db(`goals?id=eq.${g.id}`, { method: "PATCH", prefer: "return=minimal", body: { counts_at: new Date().toISOString() } });
  return { slug: g.slug, problems: leaves.length, counted: counts.filter(Boolean).length, held: holds.map((h) => h.key), errors: errors.slice(0, 4) };
}

async function grow(slug?: string) {
  const goals = await db(`goals?status=eq.ready&select=id,slug,name,library_at,query_anchor,query_exclude${slug ? `&slug=eq.${encodeURIComponent(slug)}` : ""}&order=library_at.asc.nullsfirst`);
  const g = slug ? goals[0] : goals.find((x: { library_at: string | null }) => !x.library_at || Date.now() - new Date(x.library_at).getTime() > 30 * DAY);
  if (!g) return { note: "every library is fresh" };
  if (!slug && g.library_at && (await oaRemaining()) < REFRESH_FLOOR) return { note: "saving today's OpenAlex allowance for new goals" };
  const leaves: Leaf[] = await db(`nodes?goal_id=eq.${g.id}&parent_key=not.is.null&query=not.is.null&select=key,query,query_strict`);
  const terms = anchorTerms(g.query_anchor), exclude: string[] = g.query_exclude ?? [];
  const from5 = `${new Date().getUTCFullYear() - 5}-01-01`;
  const errors: string[] = [];
  const safe = async (label: string, f: () => Promise<Paper[]>) => { try { return await f(); } catch (e) { errors.push(`${label}: ${e instanceof Error ? e.message : e}`); return []; } };

  // OpenAlex refuses everything once its daily allowance is used up: check once before 40+ requests.
  try { await openAlex(leaves[0] ? strictQuery(g, leaves[0]) : g.name, 1); } catch (e) {
    if (String(e).includes("429")) return { slug: g.slug, note: "OpenAlex daily limit reached; will retry on a later run" };
  }
  // OpenAlex first (the bulk), then the specialist sources one at a time, gently.
  const oa = await pool(leaves, 4, async (l) => [
    ...(await safe("openalex", () => openAlex(strictQuery(g, l), 200))),
    ...(await safe("openalex recent", () => openAlex(strictQuery(g, l), 100, from5))),
  ]);
  // One problem at a time, with a pause: PubMed allows about 3 requests a second without a key.
  const spec = await pool(leaves, 1, async (l) => {
    // NTRS takes a plain query (its abstracts get the full check below); PubMed takes the same Boolean search.
    const n = await safe("ntrs", () => ntrs(l.query_strict || l.query, 25));
    const p = await safe("pubmed", () => pubmed(strictQuery(g, l), 30));
    await new Promise((r) => setTimeout(r, 400));
    return [...n, ...p];
  });

  const papers = new Map<string, Paper>();
  const links: { goal_id: number; node_key: string; paper_id: string; rank: number }[] = [];
  let dropped = 0;
  leaves.forEach((l, i) => {
    const seen = new Set<string>();
    [...oa[i], ...spec[i]].forEach((p, rank) => {
      if (seen.has(p.id)) return;
      seen.add(p.id);
      // PubMed summaries carry no abstract, and its search already required the anchor: only the exclusions apply.
      if (!linkOk(p, terms, exclude, p.source !== "pubmed")) { dropped++; return; }
      papers.set(p.id, p);
      links.push({ goal_id: g.id, node_key: l.key, paper_id: p.id, rank });
    });
  });
  // Abstracts are only for the check; papers stores what it always did.
  const all = [...papers.values()].map(({ abstract: _a, ...p }) => p);
  for (let i = 0; i < all.length; i += 500) {
    await db("papers?on_conflict=id", { method: "POST", prefer: "resolution=merge-duplicates,return=minimal", body: all.slice(i, i + 500) });
  }
  for (let i = 0; i < links.length; i += 1000) {
    await db("node_papers?on_conflict=goal_id,node_key,paper_id", { method: "POST", prefer: "resolution=merge-duplicates,return=minimal", body: links.slice(i, i + 1000) });
  }
  // Replace, not add: a problem's links the new search no longer returns are removed, so old mislinks go.
  // Only when OpenAlex answered for that problem (an outage must not empty a library).
  let removed = 0;
  if (g.query_anchor) for (const [i, l] of leaves.entries()) {
    if (!oa[i].length) continue;
    const keep = links.filter((x) => x.node_key === l.key).map((x) => x.paper_id);
    const old: { paper_id: string }[] = await db(`node_papers?goal_id=eq.${g.id}&node_key=eq.${encodeURIComponent(l.key)}&select=paper_id&limit=5000`);
    const gone = old.map((o) => o.paper_id).filter((id) => !keep.includes(id));
    for (let k = 0; k < gone.length; k += 150) {
      const ids = gone.slice(k, k + 150).map((id) => `"${id.replace(/"/g, "")}"`).join(",");
      await db(`node_papers?goal_id=eq.${g.id}&node_key=eq.${encodeURIComponent(l.key)}&paper_id=in.(${encodeURIComponent(ids)})`, { method: "DELETE", prefer: "return=minimal" });
    }
    removed += gone.length;
  }
  const count = (await db(`rpc/parallax_goal_paper_count`, { method: "POST", body: { gid: g.id } })) ?? papers.size;
  // If OpenAlex (the bulk of the library) refused or failed, keep the goal due so the next run retries
  // it, instead of marking it done for a month with only the smaller sources.
  const oaFailed = errors.filter((e) => e.startsWith("openalex")).length > leaves.length / 2;
  await db(`goals?id=eq.${g.id}`, { method: "PATCH", prefer: "return=minimal", body: oaFailed ? { papers_count: count } : { library_at: new Date().toISOString(), papers_count: count } });
  // A new goal's first library: its ideas and challenges can start now (they build on these papers) instead of at
  // the next hourly run.
  if (!oaFailed && !g.library_at) {
    const kick = Promise.all(["ideas", "challenges"].map((fn) => fetch(`${SB}/functions/v1/${fn}`, {
      method: "POST", headers: { Authorization: `Bearer ${SRK}`, "Content-Type": "application/json", "x-parallax-admin": ADMIN },
      body: JSON.stringify({ slug: g.slug }),
    }).catch(() => {})));
    if (typeof EdgeRuntime !== "undefined") EdgeRuntime.waitUntil(kick);
  }
  // The goal page's field (research per year, shared papers) reads stored counts; refresh them now.
  await db("rpc/parallax_refresh_field", { method: "POST", body: {} }).catch((e) => errors.push(`field refresh: ${e instanceof Error ? e.message : e}`));
  const bySource: Record<string, number> = {};
  for (const p of all) bySource[p.source] = (bySource[p.source] ?? 0) + 1;
  return { slug: g.slug, problems: leaves.length, papers: count, by_source: bySource, dropped_by_check: dropped, links_removed: removed, errors: [...new Set(errors)].slice(0, 6) };
}

Deno.serve(async (req) => {
  if (req.method !== "POST") return json({ error: "POST only" }, 405);
  if (!ADMIN || req.headers.get("x-parallax-admin") !== ADMIN) return json({ error: "not allowed" }, 403);
  const body = await req.json().catch(() => ({}));
  try {
    if (typeof body.probe_counts === "string") {
      return json(await yearCounts(body.probe_counts, "search"));
    }
    if (body.probe) {
      const q = String(body.probe);
      const tryIt = async (f: () => Promise<Paper[]>) => { try { const r = await f(); return { n: r.length, first: r[0] ?? null }; } catch (e) { return { error: e instanceof Error ? e.message : String(e) }; } };
      return json({ openalex: await tryIt(() => openAlex(q, 200)), ntrs: await tryIt(() => ntrs(q, 25)), pubmed: await tryIt(() => pubmed(q, 30)) });
    }
    if (body.counts === true) return json(await countGoal(body.slug, body.dry === true && !!body.slug));
    if (body.action === "oa_status") {
      const k = OA_KEY ? `?api_key=${OA_KEY}` : "";
      const r = await fetch(`https://api.openalex.org/rate-limit${k}`, { headers: { Accept: "application/json" } });
      const t = await r.text();
      const hdr: Record<string, string> = {};
      r.headers.forEach((v, k2) => { if (/limit|budget|reset|cost|remaining/i.test(k2)) hdr[k2] = v; });
      return json({ status: r.status, headers: hdr, body: t.replace(OA_KEY || "\u0000", "<key>").slice(0, 1500) });
    }
    const lib = await grow(body.slug);
    // Then the true research counts: for the goal just grown, else the goal whose counts are oldest.
    const counts = await countGoal("slug" in lib ? lib.slug : undefined).catch((e) => ({ error: e instanceof Error ? e.message : String(e) }));
    return json({ ...lib, counts });
  } catch (e) {
    console.error("library failed:", e instanceof Error ? e.message : e);
    return json({ error: e instanceof Error ? e.message.slice(0, 200) : "failed" }, 500);
  }
});
