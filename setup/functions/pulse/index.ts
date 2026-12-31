// PARALLAX pulse — Supabase Edge Function named `pulse`.
//
// Keeps every goal alive. Each call takes the one goal that has gone longest
// without a check, searches OpenAlex for research published since its last
// check on every leaf of its tree, and asks Claude which of the new papers
// actually move a leaf forward, set it back, or turn it solved. Those become
// posts in the feed, and the tree and the goal's progress update with them.
//
// Each call also restarts any goal whose mapping has been stuck for more than
// ten minutes (see `map-goal`).
//
// Schedule it every 10 minutes (see setup/README-feed.md). One goal per call
// means 144 goal checks a day; each goal gets checked about once a day while
// there are fewer than ~140 goals.
//
// Request: POST {} with header x-parallax-admin: <ADMIN_TOKEN>
//          optionally {"slug": "mars"} to pulse one goal now.
//
// Secrets: the same as map-goal (ANTHROPIC_API_KEY, ADMIN_TOKEN, CONTACT_EMAIL, OPENALEX_API_KEY).
//
// Models (Dec 29, owner: cut steady AI spend): the research check (which new papers move a problem)
// runs on Sonnet, through the Batches API. Every change it proposes is then checked against its own
// sources by the claim check (CLAIMCHECK_MODEL, Sonnet), which drops facts that are absent or
// contradicted and scope errors, so a wrong pick can't reach the feed unchecked.
// PULSE_MODEL overrides the research model (set it to claude-opus-5-5 to go back).

import Anthropic from "npm:@anthropic-ai/sdk@1.3.0";
import { betaZodOutputFormat } from "npm:@anthropic-ai/sdk@1.3.0/helpers/beta/zod";
import { z } from "npm:zod@4.6.7";

declare const EdgeRuntime: { waitUntil(p: Promise<unknown>): void } | undefined;

const SB = Deno.env.get("SUPABASE_URL")!;
const SRK = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const ADMIN = Deno.env.get("ADMIN_TOKEN") ?? "";
const MODEL = Deno.env.get("PULSE_MODEL") ?? "claude-sonnet-5-5";
const MAIL = Deno.env.get("CONTACT_EMAIL") ?? "";
const OA_KEY = Deno.env.get("OPENALEX_API_KEY") ?? "";
const PULSE_EVERY_HOURS = 20;
// The owner's priority areas (Dec 27) can be checked on their own interval even without visitors (other
// goals with no followers or visits stay weekly). Daily by default (owner, Dec 27, once repeat papers
// stopped being re-sent); set the PRIORITY_EVERY_HOURS secret to 0 to turn it off, or e.g. 72 to spend less.
const PRIORITY = new Set((Deno.env.get("PRIORITY_AREAS") ?? "space,frontier_science,future_tech,energy_climate").split(",").map((x) => x.trim()));
const PRIORITY_EVERY_HOURS = Number(Deno.env.get("PRIORITY_EVERY_HOURS") ?? "20"); // 0 = off

const claude = new Anthropic({ apiKey: Deno.env.get("ANTHROPIC_API_KEY") ?? "" });

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });

// Cost log: every AI call's tokens and an estimated price go to ai_usage (see schema-usage.sql).
// List prices per million tokens; batches are half price on tokens; web search is $10 per 1,000.
const PRICE: Record<string, [number, number]> = { "claude-opus-5-5": [4, 20], "claude-sonnet-5-5": [2, 10], "claude-haiku-5-5": [0.1, 0.5], "claude-opus-5": [5, 25], "claude-opus-4-8": [5, 25], "claude-fable-5-1": [10, 50] };
// deno-lint-ignore no-explicit-any
function track<T>(job: string, batch = false): (m: T) => T {
  return (m: T) => {
    // deno-lint-ignore no-explicit-any
    const msg = m as any, u = msg?.usage ?? {};
    const [pi, po] = PRICE[String(msg?.model ?? "").replace(/-\d{8}$/, "")] ?? PRICE["claude-opus-5-5"];
    const inp = u.input_tokens ?? 0, out = u.output_tokens ?? 0, cr = u.cache_read_input_tokens ?? 0, cw = u.cache_creation_input_tokens ?? 0;
    const searches = u.server_tool_use?.web_search_requests ?? 0;
    const tokens = (inp * pi + out * po + cr * pi * 0.1 + cw * pi * 1.25) / 1e6;
    const cost = tokens * (batch ? 0.5 : 1) + searches * 0.01;
    db("ai_usage", { method: "POST", prefer: "return=minimal", body: { job, model: msg?.model ?? null, input_tokens: inp, output_tokens: out, cache_read: cr, cache_write: cw, searches, batch, cost_usd: Number(cost.toFixed(5)) } }).catch(() => {});
    return m;
  };
}

async function db1(path: string, init: { method?: string; body?: unknown; prefer?: string } = {}) {
  const r = await fetch(`${SB}/rest/v1/${path}`, {
    method: init.method ?? "GET",
    headers: {
      apikey: SRK,
      Authorization: `Bearer ${SRK}`,
      "Content-Type": "application/json",
      ...(init.prefer ? { Prefer: init.prefer } : {}),
    },
    body: init.body === undefined ? undefined : JSON.stringify(init.body),
  });
  const text = await r.text();
  if (!r.ok) throw new Error(`database ${r.status} on ${path.split("?")[0]}: ${text.slice(0, 300)}`);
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

type Rec = {
  id: string;
  title: string;
  year: number | null;
  published_on?: string | null; // the paper's date, never after today (Dec 30)
  venue: string;
  url: string;
  first_author: string;
  abstract: string;
  // Official news (the `news` function): the organisation's own statement, with the linked page's text for
  // the claim check. Paper records carry `date` too when Crossref knows when the DOI was registered.
  news?: number;          // news_items.id
  text?: string;
  aliases?: string[];     // the names a post may use for the organisation (news_feeds.aliases)
  floor?: { ok: boolean; sourceId: string | null; name: string };  // venue floor signals (see venueOk)
  stype?: string;         // source type: paper | preprint | regulator | agency | lab | company | press
  // The news item's own picture, in the form the photo step uses as it is (setup/functions/media ownImage):
  // only from feeds whose picture licence is clear (news_feeds.image_license), on that publisher's own site.
  image?: { url: string; credit: string; license: string; source_url: string } | null;
  date?: string | null;   // YYYY-MM-DD: the item's date, or the paper's real first-appearance date
};

function abstractFrom(inv: Record<string, number[]> | null | undefined): string {
  if (!inv) return "";
  const words: string[] = [];
  for (const [w, idx] of Object.entries(inv)) for (const i of idx) words[i] = w;
  return words.filter(Boolean).join(" ").slice(0, 700);
}

// The checker reads each cited paper's whole abstract. Records keep only the first 700 characters for
// the writer, and a cut-off abstract made a third of the Dec 28 audit "unsure".
async function fullAbstracts(ids: string[]): Promise<Map<string, string>> {
  const out = new Map<string, string>();
  const w = [...new Set(ids.filter((id) => /^W\d+$/.test(id)))];
  for (let i = 0; i < w.length; i += 50) {
    const params = new URLSearchParams({ filter: `openalex_id:${w.slice(i, i + 50).join("|")}`, "per-page": "50", select: "id,abstract_inverted_index" });
    if (MAIL) params.set("mailto", MAIL);
    if (OA_KEY) params.set("api_key", OA_KEY);
    const r = await fetch(`https://api.openalex.org/works?${params}`).catch(() => null);
    if (!r?.ok) continue;
    // deno-lint-ignore no-explicit-any
    for (const x of (await r.json()).results ?? []) {
      const inv = x.abstract_inverted_index as Record<string, number[]> | null;
      if (!inv) continue;
      const words: string[] = [];
      for (const [t, idx] of Object.entries(inv)) for (const j of idx) words[j] = t;
      const a = words.filter(Boolean).join(" ").slice(0, 4000);
      if (a) out.set(String(x.id).split("/").pop()!, a);
    }
  }
  return out;
}

async function openAlexSince(q: string, from: string): Promise<Rec[]> {
  const params = new URLSearchParams({
    search: q,
    "per-page": "5",
    // Research articles and preprints only, without Zenodo (Dec 27: Mars's results were mostly
    // self-published concept papers there, which crowded out real work).
    filter: `has_abstract:true,from_publication_date:${from},type:article|preprint,primary_location.source.id:!S4306400562`,
    select: "id,doi,ids,title,type,publication_year,primary_location,authorships,abstract_inverted_index",
  });
  if (MAIL) params.set("mailto", MAIL);
  if (OA_KEY) params.set("api_key", OA_KEY);
  const ctl = new AbortController();
  const t = setTimeout(() => ctl.abort(), 15000);
  try {
    const r = await fetch(`https://api.openalex.org/works?${params}`, { signal: ctl.signal });
    if (!r.ok) return [];
    const data = await r.json();
    // deno-lint-ignore no-explicit-any
    return (data.results ?? []).map((w: any): Rec => ({
      id: String(w.id ?? "").split("/").pop() ?? "",
      title: String(w.title ?? "").slice(0, 300),
      // A future issue year or date (a paper online in Dec 2026, in the Jan 2027 issue) is not when it appeared: dropped,
      // so a source never shows a year after today (owner, Dec 30). The paper-date rule in news re-dates it from Crossref.
      year: w.publication_year && w.publication_year <= new Date().getUTCFullYear() ? w.publication_year : null,
      published_on: w.publication_date && w.publication_date <= new Date().toISOString().slice(0, 10) ? w.publication_date : null,
      venue: w.primary_location?.source?.display_name ?? "",
      url: w.doi ?? w.primary_location?.landing_page_url ?? String(w.id ?? ""),
      first_author: w.authorships?.[0]?.author?.display_name ?? "",
      abstract: abstractFrom(w.abstract_inverted_index),
      // Preprint vs published is always said (QA, Dec 29).
      floor: venueSignals(w),
      stype: w.type === "preprint" || /arxiv|biorxiv|medrxiv|research square|ssrn|preprint/i.test(w.primary_location?.source?.display_name ?? "") ? "preprint" : "paper",
    })).filter((x: Rec) => x.id && x.title);
  } catch {
    return [];
  } finally {
    clearTimeout(t);
  }
}

// When each paper really first appeared: Crossref's "created" date (when the DOI was registered), 100 DOIs a
// request. The archive's publication date can be a journal issue a year ahead, so a 2025 paper in a 2027
// issue passed "published since the last check" every day; with its real date it is dropped as old.
// The date a paper first became public: the earliest of its dates, the most precise ones first (a day beats a month,
// a month beats a year). Crossref: published-online, published-print, published, issued
// and created (the DOI's registration). PubMed: the Epub date, the publication date and the Entrez date; the
// Entrez date alone can be months late (pmid 43234539: Epub 2026 Apr 29, Entrez 2026 Dec 23; Dec 29).
type Dated = { d: string; prec: number; src: string };
const MON: Record<string, number> = { jan: 1, feb: 2, mar: 3, apr: 4, may: 5, jun: 6, jul: 7, aug: 8, sep: 9, oct: 10, nov: 11, dec: 12 };
const partsDate = (p: number[] | undefined, src: string): Dated | null =>
  p?.[0] ? { d: `${p[0]}-${String(p[1] ?? 1).padStart(2, "0")}-${String(p[2] ?? 1).padStart(2, "0")}`, prec: p.length, src } : null;
const pubmedDate = (s: unknown, src: string): Dated | null => {
  const m = String(s ?? "").match(/^(\d{4})(?:[ /]([A-Za-z]{3}|\d{1,2}))?(?:[ /](\d{1,2}))?/);
  if (!m) return null;
  const mo = m[2] ? (MON[m[2].toLowerCase()] ?? Number(m[2])) : 0;
  return { d: `${m[1]}-${String(mo || 1).padStart(2, "0")}-${String(m[3] ?? 1).padStart(2, "0")}`, prec: m[3] ? 3 : mo ? 2 : 1, src };
};
// Publication dates (Epub, online, print, issue) come first: the earliest day-precise one. Without one, a month-
// or year-only publication date (a journal issue reads as the 1st) is used only if it is earlier than the record
// dates (PubMed's Entrez date, the DOI's registration), which are day-precise but can be months late; otherwise
// the earliest record date (Manager, Dec 29).
const RECORD = new Set(["pubmed-entrez", "crossref-created"]);
function earliest(xs: (Dated | null)[]): Dated | null {
  // A publication date after today is a future issue (Crossref published-print 2026-12-31), not when the paper
  // appeared: ignored, so the next earliest date or the DOI's registration is used (QA, Dec 29).
  const today = new Date().toISOString().slice(0, 10);
  const ok = xs.filter((x): x is Dated => !!x && /^\d{4}-\d\d-\d\d$/.test(x.d) && (RECORD.has(x.src) || x.d <= today)).sort((a, b) => a.d.localeCompare(b.d));
  const pubDay = ok.find((x) => !RECORD.has(x.src) && x.prec >= 3);
  if (pubDay) return pubDay;
  const pubRough = ok.filter((x) => !RECORD.has(x.src)).sort((a, b) => b.prec - a.prec || a.d.localeCompare(b.d))[0];
  const rec = ok.find((x) => RECORD.has(x.src));
  if (pubRough && (!rec || pubRough.d < rec.d)) return pubRough;
  return rec ?? pubRough ?? null;
}
// A re-deposit can rewrite a paper's publication fields years later (QA, Dec 29: a 2020 review, DOI created
// 2021-06-22, re-deposited with 2026-12-28 dates). When the DOI was registered more than 12 months before the
// chosen publication date, the registration date is the honest one.
const crossrefDate = (it: Record<string, { "date-parts"?: number[][] }>) => {
  const best = earliest(["published-online", "published-print", "published", "issued", "created"].map((k) => partsDate(it[k]?.["date-parts"]?.[0], `crossref-${k === "created" ? "created" : "published"}`)));
  const made = partsDate(it.created?.["date-parts"]?.[0], "crossref-created");
  if (best && made && made.prec >= 3 && Date.parse(best.d) - Date.parse(made.d) > 365 * 864e5) return made;
  return best;
};
async function crossrefDates(recs: Rec[]): Promise<Map<string, string>> {
  const out = new Map<string, string>();
  const byDoi = new Map<string, string>();
  for (const r of recs) { const d = r.url.match(/doi\.org\/(10\.[^\s?#]+)/i)?.[1]; if (d && !/^10\.(48550|5281)\//.test(d)) byDoi.set(d.toLowerCase(), r.id); }
  const dois = [...byDoi.keys()];
  for (let i = 0; i < dois.length; i += 100) {
    const q = new URLSearchParams({ filter: dois.slice(i, i + 100).map((d) => `doi:${d}`).join(","), rows: "100", select: "DOI,created,published,published-online,published-print,issued" });
    try {
      const r = await fetch(`https://api.crossref.org/works?${q}`, { headers: { "User-Agent": "Mozilla/5.0 (compatible; Parallax/1.0; +https://parallaxprogress.com)" }, signal: AbortSignal.timeout(15000) });
      if (!r.ok) continue;
      for (const it of (await r.json()).message?.items ?? []) {
        const d = crossrefDate(it);
        const id = byDoi.get(String(it.DOI).toLowerCase());
        if (id && d) out.set(id, d.d);
      }
    } catch { /* no dates: keep the records as before */ }
  }
  return out;
}

// Venue floor (Manager and QA, Dec 29; the same rule as research-cards): a paper reaches the feed only from a source
// in DOAJ, with a named host organisation in OpenAlex (an established publisher), with at least 200 works, from a
// preprint server, or indexed in PubMed. Outlets that mint DOIs for anything (10.83842, "Peer Reviewed Academic
// Research Journals International", whose works have no OpenAlex source) don't pass.
const PREPRINT_VENUE = /arxiv|biorxiv|medrxiv|chemrxiv|eartharxiv|engrxiv|engineering archive|research square|ssrn|preprints\.org|authorea|osf preprints|techrxiv|psyarxiv/i;
// deno-lint-ignore no-explicit-any
function venueSignals(w: any) {
  const src = w.primary_location?.source ?? null;
  const ok = src?.is_in_doaj === true || !!src?.host_organization_name || !!w.ids?.pmid ||
    PREPRINT_VENUE.test(`${src?.display_name ?? ""} ${w.primary_location?.landing_page_url ?? ""}`);
  return { ok, sourceId: src?.id ? String(src.id).split("/").pop()! : null, name: String(src?.display_name ?? "no source") };
}
const worksCache = new Map<string, number>();
async function sourceWorks(id: string): Promise<number> {
  if (worksCache.has(id)) return worksCache.get(id)!;
  const params = new URLSearchParams({ select: "works_count" });
  if (MAIL) params.set("mailto", MAIL);
  if (OA_KEY) params.set("api_key", OA_KEY);
  const r = await fetch(`https://api.openalex.org/sources/${id}?${params}`, { signal: AbortSignal.timeout(15000) }).then((x) => (x.ok ? x.json() : null), () => null);
  const n = Number(r?.works_count ?? 0);
  worksCache.set(id, n);
  return n;
}
async function venueOk(r: Rec): Promise<boolean> {
  if (!r.floor || r.floor.ok) return true;
  return r.floor.sourceId ? (await sourceWorks(r.floor.sourceId)) >= 200 : false;
}

async function pool<T, R>(items: T[], size: number, fn: (x: T) => Promise<R>): Promise<R[]> {
  const out: R[] = new Array(items.length);
  let next = 0;
  await Promise.all(Array.from({ length: Math.min(size, items.length) }, async () => {
    while (next < items.length) {
      const i = next++;
      out[i] = await fn(items[i]);
    }
  }));
  return out;
}

// ---------------------------------------------------------------- claim check
// A second, cheaper reader compares each new post with the abstracts it cites before it is saved.
// Any fact, number or scope the abstracts don't state is removed ("fixed") or the post is dropped.
// Added Dec 28 after a QA sample found 15 of 44 posts saying more than their sources.
const CLAIM_MODEL = Deno.env.get("CLAIMCHECK_MODEL") ?? "claude-sonnet-5-5";
type Claim = { result: "ok" | "fixed" | "drop" | "unsure" | "error"; headline?: string | null; body?: string | null; note?: string | null };
type ClaimSource = { title: string; year?: number | null; venue?: string | null; first_author?: string | null; abstract: string; news?: boolean };
// `unsupported` lists every clause of the post the sources don't state (QA, Dec 29: a dry-run post added "no final
// investment decision has been made", which the release never said). A post with any is not saved as it was written.
const ClaimSchema = z.object({ unsupported: z.array(z.string()), result: z.enum(["ok", "fixed", "drop", "unsure"]), headline: z.string().nullable(), body: z.string().nullable(), note: z.string() });
// "Never / not yet / no one has" is a claim about today, and an old paper can't support it: a 2013 paper
// saying no power had been beamed from orbit to the ground made a post false after Caltech did it in 2023
// (QA, Dec 28). Such a claim needs a source from the last 12 months; otherwise it is narrowed to what the
// source said, with its year ("A 2013 paper said ..."), or removed.
const ABSOLUTE = /\b((?:has|have) (?:never|not yet|yet to)|never been|not yet been|no one (?:has|is)|nobody (?:has|is)|none (?:has|have)|(?:is|are) still not|still (?:no|has no|have no|lacks?) |first[- ]ever|for the first time ever|no (?:other )?(?:mission|company|country|team|lab|group|trial|study|vaccine|drug|therapy|lander|rover|reactor|spacecraft|test)s? (?:has|have|is|are))\b/i;
const recentYear = () => new Date().getUTCFullYear() - 1; // source years are whole years: this year or last
const absoluteWithoutRecent = (text: string, years: (number | null | undefined)[]) => ABSOLUTE.test(text) && !years.some((y) => (y ?? 0) >= recentYear());
async function claimCheck(headline: string, body: string, sources: ClaimSource[]): Promise<Claim> {
  const list = sources.map((x, i) => x.news
    ? `[${i + 1}] (${x.year ?? "n.d."}; statement by ${x.venue || "the organisation"}, from its own newsroom) ${x.title}\n${x.abstract.slice(0, 6000)}`
    : `[${i + 1}] (${x.year ?? "n.d."}; ${x.venue || "unknown venue"}; ${x.first_author || "unknown author"}) ${x.title}\n${x.abstract.slice(0, 3000)}`).join("\n\n");
  // Structured output and room to answer: an 800-token cap cut a third of the first audit's replies short.
  const m = await claude.beta.messages.stream({
    model: CLAIM_MODEL, max_tokens: 4000, output_config: { effort: "low", format: betaZodOutputFormat(ClaimSchema) },
    system: `You check one short post for Parallax, a public feed about scientific progress, against the sources it cites (each with its year, venue, first author, title and abstract). Rule: every specific fact in the post (a number, place, date, scale, comparison or named thing) must be stated in, or follow directly from, those sources; the year, venue, authors and title in each source's header count as stated.
Allow: fair paraphrase, rounding (2.59 as "about 2.6"), plain-language glosses of technical terms, and a second sentence that says in general terms why the result matters for the goal. Exception: when every source is a "statement by" an organisation, there is no such allowance: every sentence, the second too, must be stated in the release.
Today is ${new Date().toISOString().slice(0, 10)}. A claim that something has never happened, has not yet happened, or that no one (or nothing) has done it ("never", "not yet", "no one has", "still no", "the first ever", "the only") is a claim about today: it counts as stated only if a source from the last 12 months says it. With only older sources, narrow it to what the source said, with its year ("A 2013 paper said no such test had been made public"), or remove it.
A source marked "statement by" is that organisation's own news release: the post may report only what it says, and must say who says it ("NASA says", "UKAEA announced"; an agency or regulator may be the actor of its own decisions: "The FDA approved"). Its numbers must appear in the release as given, with their units; a number worked out from it (a percentage, total or year) is not stated. "First", "record", "largest" or "only" from a release counts only as the organisation's attributed claim. A plan, schedule or intention is not a result.
Go through the headline and the post clause by clause (each claim, number, qualifier, cause and negation: "no decision has been made" and "has not yet" are claims too) and list in unsupported, word for word from the post, every clause the sources don't state; empty if every clause is supported.
Flag only facts that are absent or contradicted, and scope errors: animals vs people, one site vs national, a model, design or calculation presented as a demonstration, a qualification model, prototype or test article presented as the flight hardware, a specific test (such as electromagnetic compatibility) broadened into a general one, a qualifier the source gives dropped from the headline or post ("proposed", "planned", "up to", "separate", "pilot", "prototype", "preliminary", "non-binding", "potential"), two distinct agreements, deals or actors merged into one, association presented as cause, a comparison with no baseline, an overstated result.
result: "ok" only if unsupported is empty; "fixed" if removing or narrowing parts makes it right (give the corrected headline, at most 12 words, or 16 when it names who says it, and body, at most 2 short sentences; never add anything); "drop" if the main claim is absent or contradicted; "unsure" if an abstract stops mid-sentence and the claim could be in the missing part. note: one short sentence naming exactly what was wrong.`,
    messages: [{ role: "user", content: `SOURCES:\n${list}\n\nHEADLINE: ${headline}\nPOST: ${body}` }],
  // deno-lint-ignore no-explicit-any
  } as any).finalMessage().then(track("pulse-check"));
  // deno-lint-ignore no-explicit-any
  const out = (m as any).parsed_output as z.infer<typeof ClaimSchema> | null;
  if (!out) return { result: "error", note: `check unreadable (${(m as { stop_reason?: string }).stop_reason ?? "no output"})` };
  // "ok" with clauses the sources don't support is not ok.
  if (out.result === "ok" && out.unsupported.length) return { result: "drop", headline: null, body: null, note: `unsupported: ${out.unsupported.slice(0, 3).join(" | ")}` };
  // Belt and braces: an absolute claim that survives the check with no recent source is not saved.
  const final = out.result === "fixed" ? `${out.headline ?? headline} ${out.body ?? body}` : `${headline} ${body}`;
  if ((out.result === "ok" || out.result === "fixed") && absoluteWithoutRecent(final, sources.map((x) => x.year)))
    return { result: "drop", headline: null, body: null, note: `"never / not yet / no one has" claim without a source from the last 12 months (${out.note})` };
  return out;
}

const ChangeSchema = z.object({
  changes: z.array(z.object({
    node_key: z.string(),
    kind: z.enum(["advance", "setback", "solved", "forgotten", "milestone", "announcement", "promise"]),
    new_status: z.enum(["solved", "in_progress", "blocked", "open", "unchanged"]),
    headline: z.string(),
    body: z.string(),
    source_ids: z.array(z.string()),
    // Promises from official news only: the release's exact words and the year it names.
    quote: z.string().nullable(),
    due_year: z.number().int().nullable(),
  })),
});

// deno-lint-ignore no-explicit-any
type Node = any;

type Goal = { id: number; slug: string; name: string; handle: string; pulsed_at: string | null; mapped_at: string | null; bottleneck_key: string | null };

// The research check runs through the Message Batches API (half price, same model and prompt):
// one call gathers new research and submits it; a later call (10 minutes on) applies the answer.
// {"slug": "...", "live": true} runs it at once instead, for testing.
// Official news items a check reads at most (newest first; the `news` function keeps at most 3 a goal a day).
const NEWS_PER_CHECK = 6;
// A paper whose DOI was registered this long before the last check is old, whatever its issue date says.
const OLD_DAYS = 45;
// Posts made from official news a day (Finance, Dec 29): each post costs about $0.10 after it is saved
// (photo and plain-words rewrite), so the cap is on posts, not items: 2 a day until the budget refresh on
// Jan 8 2027, then 5. The NEWS_POSTS_DAILY_CAP secret overrides both.
const newsPostCap = () => Number(Deno.env.get("NEWS_POSTS_DAILY_CAP") ?? (Date.now() < Date.parse("2027-01-08T09:15:00Z") ? "2" : "5"));
// A picture counts as the publisher's own only on its own site (nasa.gov for a nasa.gov story, not a third party's).
const siteOf = (u: string) => { try { return new URL(u).hostname.split(".").slice(-2).join("."); } catch { return ""; } };
const sameSite = (img: string, page: string) => !!siteOf(img) && siteOf(img) === siteOf(page);
// The release's own dateline ("December 22, 2026", "22 December 2026", "Dec. 22, 2026") near the top of its text is the
// event's date when it is up to 30 days before (or 1 day after) the feed's date (SETI's release was dated Dec 22, its feed item later).
const MONTHS = "jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec";
const MI: Record<string, number> = { jan: 1, feb: 2, mar: 3, apr: 4, may: 5, jun: 6, jul: 7, aug: 8, sep: 9, sept: 9, oct: 10, nov: 11, dec: 12 };
function datelineOf(text: string, feedDate: string): string {
  const head = text.slice(0, 600);
  const m = head.match(new RegExp(`\\b(${MONTHS})[a-z]*\\.?\\s+(\\d{1,2}),?\\s+(20\\d\\d)\\b`, "i")) ?? null;
  const n = m ? null : head.match(new RegExp(`\\b(\\d{1,2})\\s+(${MONTHS})[a-z]*\\.?\\s+(20\\d\\d)\\b`, "i"));
  const [mo, d, y] = m ? [MI[m[1].toLowerCase()], Number(m[2]), Number(m[3])] : n ? [MI[n[2].toLowerCase()], Number(n[1]), Number(n[3])] : [0, 0, 0];
  if (!mo || !d || d > 31) return feedDate;
  const iso = `${y}-${String(mo).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
  const gap = (Date.parse(feedDate) - Date.parse(iso)) / 864e5;
  // A dateline a day after the feed's date is the publisher's time zone (a UTC feed timestamp of the evening before).
  return gap >= -1 && gap <= 30 ? iso : feedDate;
}
// An approval moves a problem only when all of these hold (Manager, Dec 30): the change is a milestone; a cited
// source is a regulator (FDA, NRC); the problem's title is about obtaining an approval, licence or certification,
// not about writing rules or standards ("Win regulatory approval for a home-use implant", not "Set regulatory
// standards for approving multi-cancer tests"); the post and the problem name the same product or scope (a
// distinctive word in common besides the approval words); and the writer gave a new status.
const APPROVAL_LEAF = /\b(approv\w*|licen[cs]\w*|certif\w*|authori[sz]\w*|clearance)\b/i;
// Rules and standards problems, and long programmes such as fuel qualification (one decision doesn't settle them).
const RULES_LEAF = /\b(standards?|rules?|framework|path(way)?|harmoni[sz]\w*|international|endpoint|regime|guidance|policy|qualif\w*)\b/i;
const APPROVAL_WORDS = new Set("approval approve approved approves approving regulatory regulator licence license licensed licensing certify certified certification authorization authorisation clearance cleared grant granted win obtain receive first".split(" "));
// deno-lint-ignore no-explicit-any
// Returns false (no move), "partial" (the approval names the product but not the problem's whole scope: at most
// "moving") or "full" (every distinctive word of the problem is in the post, e.g. "home-use" and "implant": may
// be "solved").
function approvalMove(kind: string, c: { new_status: string; headline: string; body: string }, leaf: any, srcs: Rec[]): false | "partial" | "full" {
  if (kind !== "milestone" || c.new_status === "unchanged") return false;
  if (!srcs.some((r) => r.stype === "regulator")) return false;
  const title = String(leaf.title ?? "");
  if (!APPROVAL_LEAF.test(title) || RULES_LEAF.test(title)) return false;
  const words = (t: string) => new Set((t.toLowerCase().match(/[a-z][a-z-]{4,}/g) ?? []).filter((w) => !APPROVAL_WORDS.has(w)));
  const lw = [...words(title)], pw = words(`${c.headline} ${c.body}`);
  if (!lw.some((w) => pw.has(w))) return false;
  return lw.every((w) => pw.has(w)) ? "full" : "partial";
}
// Feed kinds (news_feeds.kind) as the source types QA asked for (docs/qa/news-guardrails.md, Dec 29).
const STYPE: Record<string, string> = { regulator: "regulator", agency: "agency", health: "agency", lab: "lab", university: "lab", company: "company", trade: "press", nonprofit: "press" };
// Sources that may be the actor of their own decisions or work ("The FDA approved", "NASA launched").
const ACTOR = new Set(["regulator", "agency", "lab"]);
// Sources that can turn a company's claim of a result into an advance. Not a preprint: it is often the
// company's own paper (QA, Dec 29).
const CONFIRM = new Set(["paper", "regulator", "agency", "lab"]);
const OBSERVABLE = /\b(launch(es|ed)?|lift(ed)? ?off|land(s|ed|ing)|splash(ed)? ?down|deploy(s|ed)|roll(s|ed)? out|rollout|static[- ]fire[ds]?|hot[- ]fire[ds]?|test[- ]fire[ds]?|dock(s|ed)|reach(es|ed) orbit|moved to the pad|arriv(es|ed) at the pad)\b/i;
const RESULTISH = /\b(validat\w*|prov(e|es|ed|en)|demonstrat\w*|achiev\w*|confirm(s|ed)? (that|the)|verif\w*|record|outperform\w*|exceed\w*|efficien\w*)\b/i;
const PERF = /\d[\d.,]*\s?(%|percent|seconds?|minutes?|hours?|kw|mw|gw|kwh|mwh|tesla|kelvin|°c|kev|mev|isp|newtons?|kn|psi|bar)\b/i;
// Who says it (QA, Dec 29): the organisation's full name or one of its defined names (news_feeds.aliases),
// never a single word of its name ("Fusion" from "Fusion Industry Association"). A company, trade body,
// nonprofit or press office must also be the one saying it: its name within a few words of "says",
// "announced" and the like ("Helion says", "according to Helion").
const esc = (x: string) => x.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
const SAY = "says|said|announced|announces|reports|reported|confirms|confirmed|states|stated";
const mentions = (text: string, names: string[]) => names.some((n) => new RegExp(`(^|[^A-Za-z0-9])${esc(n)}([^A-Za-z0-9]|$)`, "i").test(text));
const speaks = (text: string, names: string[]) => names.some((n) => {
  const nm = esc(n);
  return new RegExp(`(^|[^A-Za-z0-9])${nm}(?:'s)?(?:[^A-Za-z0-9.]+[A-Za-z0-9'-]+){0,4}?[^A-Za-z0-9.]+(?:${SAY})\\b`, "i").test(text) ||
    new RegExp(`\\b(?:${SAY}|according to)(?:[^A-Za-z0-9.]+[A-Za-z0-9'-]+){0,3}?[^A-Za-z0-9.]+${nm}([^A-Za-z0-9]|$)`, "i").test(text);
});
// One event, not two (QA, Dec 29): the same organisation on the same problem is the same event only when
// they share the link, a number, or two distinctive words (a mission, device or trial: "Artemis III"; one shared
// "Artemis" alone is a different event).
const COMMON = new Set("the a an new first our this that with from into after over year years week today update updates mission test tests team research study report program programme project".split(" "));
const specifics = (text: string, skip: Set<string>) => {
  const out = new Set<string>();
  for (const m of text.matchAll(/\d[\d.,]*\d|\d/g)) { const n = m[0].replace(/,/g, ""); if (n.replace(/\D/g, "").length >= 2 && !/^(19|20)\d\d$/.test(n)) out.add(n); }
  for (const m of text.matchAll(/\b[A-Z][A-Za-z0-9-]{2,}\b|\b[a-z]*\d[a-z0-9-]*\b/g)) { const w = m[0].toLowerCase(); if (!COMMON.has(w) && !skip.has(w) && w.length >= 3) out.add(w); }
  return out;
};

async function pulseGoal(goal: Goal, live = false, dry = false) {
  const nodes: Node[] = await db(`nodes?goal_id=eq.${goal.id}&select=*&order=position.asc`);
  const leaves = nodes.filter((n) => n.parent_key);
  const since = (goal.pulsed_at ?? goal.mapped_at ?? new Date(Date.now() - 14 * 864e5).toISOString()).slice(0, 10);
  const known = new Set(leaves.flatMap((l) => (l.evidence ?? []).map((e: { id?: string }) => e.id)).filter(Boolean));
  // Papers already sent to the model for this goal in earlier checks are not sent again (Finance, Dec 27:
  // 83% of Fusion's daily papers were repeats, mostly next-year-dated papers that pass the date filter daily).
  // Only the ids come back (setup/schema-pulse-seen.sql); without the function, nothing is skipped.
  const seen: string[] = await db("rpc/parallax_pulse_seen", { method: "POST", body: { gid: goal.id } }).catch(() => []);
  for (const id of seen ?? []) known.add(id);
  const found = await pool(leaves, 5, (l) => openAlexSince(l.query || l.title, since));
  const recs: Record<string, Rec> = {};
  const byLeaf: Record<string, string[]> = {};
  // A paper that comes back for 3 or more of a goal's problems is almost always a general review of the
  // whole goal ("Challenges in human exploration of Mars"): it says nothing new about any one problem.
  const hits = new Map<string, number>();
  for (const list of found) for (const r of list) hits.set(r.id, (hits.get(r.id) ?? 0) + 1);
  leaves.forEach((l, i) => {
    for (const r of found[i]) {
      if (known.has(r.id) || (hits.get(r.id) ?? 0) >= 3) continue;
      recs[r.id] = r;
      (byLeaf[l.key] ??= []).push(r.id);
    }
  });
  // Venue floor: papers from outlets that fail it are skipped before the model sees them, and logged.
  const venueSkipped: string[] = [];
  await pool(Object.values(recs), 5, async (r) => {
    if (await venueOk(r)) return;
    venueSkipped.push(`${r.id} (${r.floor?.name})`);
    delete recs[r.id];
    for (const k of Object.keys(byLeaf)) { byLeaf[k] = byLeaf[k].filter((x) => x !== r.id); if (!byLeaf[k].length) delete byLeaf[k]; }
  });
  if (venueSkipped.length) console.log(`venue floor skipped for ${goal.slug}: ${venueSkipped.join("; ")}`);
  // Real dates: drop papers that first appeared long before the last check (a future issue date made them
  // look new); keep each paper's date for its post.
  const cutoff = new Date(Date.parse(since) - OLD_DAYS * 864e5).toISOString().slice(0, 10);
  const dates = await crossrefDates(Object.values(recs)).catch(() => new Map<string, string>());
  let old = 0;
  for (const [id, d] of dates) {
    if (!recs[id]) continue;
    recs[id].date = d;
    if (d < cutoff) {
      delete recs[id]; old++;
      for (const k of Object.keys(byLeaf)) { byLeaf[k] = byLeaf[k].filter((x) => x !== id); if (!byLeaf[k].length) delete byLeaf[k]; }
    }
  }
  // Official news for this goal, not yet read by a check (setup/functions/news). Any leaf may cite them.
  // deno-lint-ignore no-explicit-any
  const paused = (await db("news_settings?id=eq.1&select=paused").catch(() => []))?.[0]?.paused === true;
  // deno-lint-ignore no-explicit-any
  const news: any[] = paused && !dry ? [] : await db(`news_items?goal_id=eq.${goal.id}&sent_at=is.null&select=id,url,title,summary,page_text,image_url,published_at,news_feeds(name,kind,aliases,image_license,image_credit)&order=published_at.desc&limit=${NEWS_PER_CHECK}`).catch(() => []);
  for (const n of news) {
    const id = `N${n.id}`, org = n.news_feeds?.name ?? "";
    recs[id] = { id, title: n.title, year: Number(String(n.published_at).slice(0, 4)) || null, venue: org, url: n.url, first_author: org,
      abstract: String(n.summary || n.page_text || "").slice(0, 700), text: String(n.page_text || n.summary || "").slice(0, 6000), news: n.id,
      date: datelineOf(String(n.page_text ?? ""), String(n.published_at).slice(0, 10)),
      stype: STYPE[n.news_feeds?.kind] ?? "press",
      image: n.image_url && n.news_feeds?.image_license && sameSite(n.image_url, n.url) ? { url: n.image_url, credit: n.news_feeds.image_credit || org, license: n.news_feeds.image_license, source_url: n.url } : null, aliases: n.news_feeds?.aliases?.length ? n.news_feeds.aliases : [org] };
    (byLeaf["*news"] ??= []).push(id);
  }
  const newsIds = byLeaf["*news"] ?? [];
  const markSent = async () => {
    if (dry || !newsIds.length) return;
    await db(`news_items?id=in.(${newsIds.map((id) => recs[id].news).join(",")})`, { method: "PATCH", prefer: "return=minimal", body: { sent_at: new Date().toISOString() } }).catch(() => {});
  };
  const now = new Date().toISOString();
  if (Object.keys(recs).length === 0) {
    if (!dry) await db(`goals?id=eq.${goal.id}`, { method: "PATCH", body: { pulsed_at: now, updated_at: now } });
    return { slug: goal.slug, new_records: 0, posts: 0, ...(old ? { old_papers_dropped: old } : {}) };
  }
  const paperBlocks = leaves.filter((l) => byLeaf[l.key]?.length).map((l) =>
    `LEAF ${l.key} [${l.status}; ${l.blocker_kind}] ${l.title}\nWhat blocks it: ${l.blocker}\nNew records:\n` +
    byLeaf[l.key].map((id) => {
      const r = recs[id];
      return `[${r.id}] ${r.title} (${r.year ?? "n.d."}; ${r.first_author || "unknown author"}; ${r.venue || "unknown venue"}) ${r.abstract}`;
    }).join("\n")
  ).join("\n\n");
  const blocks = paperBlocks + (newsIds.length
    ? `${paperBlocks.length ? "\n\n" : ""}OFFICIAL NEWS (each item is a statement by the organisation named, from its own newsroom):\n` +
      newsIds.map((id) => `[${id}] ${recs[id].venue} (name it as ${(recs[id].aliases ?? [recs[id].venue]).map((n) => `"${n}"`).join(" or ")}), ${recs[id].date}: ${recs[id].title}. ${recs[id].abstract}`).join("\n") +
      `\n\nThe goal's leaves, any of which a news item may move:\n` + leaves.map((l) => `LEAF ${l.key} [${l.status}] ${l.title}`).join("\n")
    : "");
  const system = `You work for Parallax, a public feed of human progress. People follow goals the way they
follow accounts. Write plainly for a curious non-expert. Never invent facts, numbers, papers or people.
Most new papers change nothing: posting nothing is the right answer most days. Official news has its own bar,
explained below.`;
  const content = `Goal: ${goal.name} (@${goal.handle})
Research published since ${since} on the problems in this goal's tree${newsIds.length ? ", and official news" : ""}:

${blocks}

Return a change only when a record really moves a leaf: a demonstrated result ("advance"), a failure
or new obstacle ("setback"), a leaf now done ("solved"), or an older idea resurfacing that looks
overlooked ("forgotten"). Ignore reviews that only restate known work, and off-topic records.
For each change: node_key, kind, new_status for the leaf ("unchanged" if its status stays),
a headline of at most 12 words that states the fact in a way that makes someone stop scrolling (never
clickbait or exaggeration), a body of at most 2 short sentences (under 45 words), the second saying
why it matters for the goal, and source_ids from the records listed under that leaf.
Write about the research and the world, never about "records" or this search.
Every fact in the post must be in its records: no background from memory (history, other programmes,
dates, prices, countries, how the field usually works). Keep the record's scope: mice are not people,
one hospital is not a country, a calculation or design is not a demonstration, a preprint is not peer
reviewed, a link is not a cause, and a comparison names what it is compared with.
"solved" needs at least two records from different research groups. At most 3 changes.${newsIds.length ? `
Official news items are statements by the organisation that published them: word a change from one as theirs
("NASA says ...", "Helion announced ..."; an agency or regulator may be the actor of its own decisions: "The FDA
approved ..."), never as independent fact, and keep their qualifiers. Use the release's own numbers, as given,
attributed; never work one out. No marketing words ("breakthrough", "game-changing", "revolutionary", "historic"),
and no "achieves", "proves" or "solves" on a company's word alone.
Keep exactly what the release says was done: the object (a qualification model, prototype, test article or flight
unit), the kind of test or step (electromagnetic compatibility, thermal vacuum, hot fire, criticality), the stage
and the scale. Never broaden ("qualification models passed electromagnetic compatibility tests", not "tests the
controller"). Prefer the release's own words, and add nothing it doesn't say: no context, no negations ("no
decision has been made") and no conclusions of your own. For news, BOTH sentences of the body come from the release:
the second gives a further fact from it (what the agreement covers, what comes next as the release puts it), never
your own "why it matters". Name agreements as what they are: "sign an MoU to explore ...", "agree to study ...",
not "team with ... on construction". Write purpose clauses without result words: "to test ...", not "to prove ...".
Leave future background out entirely ("Starship will support Artemis"): only what happened.
Keep every qualifier that changes the meaning, in the headline as well as the body: "proposed", "planned", "up to",
"separate", "pilot", "prototype", "preliminary", "non-binding" ("agreements on a proposed project for 12 reactors",
not "agreements for 12 reactors"). Never merge distinct agreements, deals or actors into one ("Amazon also signed a
separate 20-year power purchase agreement", not "the agreements also include a power purchase agreement").
For a company, trade body, nonprofit or press office, every sentence says who says it, the headline too
("World Nuclear News reports ...", "Rocket Lab says ..."); such a headline may use up to 16 words.
Official news is held to a different bar from papers: it rarely solves a problem, but people following this goal
want to know when the work visibly moves. Kinds for news:
- milestone: a concrete step on this goal's path that has happened, even if no problem in the tree is solved by
  it: hardware built, tested, shipped or moved to the pad; a launch, landing, docking or test fire; a reactor
  reaching criticality; a licence, permit or approval granted; a trial started or finished. Put it on the
  closest leaf with new_status "unchanged" (one exception: a regulator's approval, licence or certification on the
  leaf that is about obtaining exactly that, for the same product or scope, may give that leaf a new status: "solved"
  only when the approval covers the leaf's whole scope, otherwise "in_progress"). From a company alone, only a publicly observable event (a launch,
  landing, deployment, rollout or static fire), worded as the company's statement ("Rocket Lab says it launched
  ..."), with no performance figures or results ("validated", "proved", "a record", a measured number): those
  need a paper, agency, lab or regulator. Say "launched", not "successfully launched".
- advance: news that really moves a leaf (a measured result on the problem itself), as for papers.
- setback: a delay, cancellation, failed test or rejection, as the organisation or regulator reports it.
- promise: a dated commitment ("will launch in 2027"). Give quote = the release's exact words, copied, and
  due_year = the year in them; headline and body say who promised what by when.
- announcement: a specific funding award, contract, partnership, site or plan for this goal (a named mission,
  reactor, site or amount), or a company's claim of a result no paper, agency or regulator confirms.
  new_status "unchanged". Skip generic ones (strategy statements, "momentum", outreach).
Return one change for EACH distinct real event that qualifies (up to the 3 changes), not only the biggest: two
news items about different events on this goal are two changes; two items about the same event are one change
citing both. Skip talks, interviews, pictures, events, recaps and re-announcements of known news. A milestone or
announcement from a company is shown as the company's statement. Apart from a promise, never write about the
future ("will", "plans to"): say what happened ("arrived at the pad for a tanking test"). A news change cites
its [N...] ids and may be on any leaf. For changes that are not promises, quote and due_year are null.` : `
quote and due_year are always null.`}`;
  const fmt = betaZodOutputFormat(ChangeSchema);
  if (!live) {
    try {
      const batch = await claude.messages.batches.create({ requests: [{ custom_id: `g${goal.id}`, params: {
        model: MODEL, max_tokens: 64000, output_config: { effort: "medium", format: { type: "json_schema", schema: fmt.schema } },
        system, messages: [{ role: "user", content }],
      } }] });
      await db("pulse_jobs", { method: "POST", prefer: "return=minimal", body: { batch_id: batch.id, goal_id: goal.id, recs, by_leaf: byLeaf } });
      await markSent();
    } catch (e) {
      // If the model is unavailable (no credit, outage), skip this goal until tomorrow instead of
      // retrying it every ten minutes and spending the day's archive searches on it.
      await db(`goals?id=eq.${goal.id}`, { method: "PATCH", body: { pulsed_at: now, updated_at: now } });
      return { slug: goal.slug, new_records: Object.keys(recs).length, posts: 0, note: `model unavailable: ${e instanceof Error ? e.message.slice(0, 120) : e}` };
    }
    await db(`goals?id=eq.${goal.id}`, { method: "PATCH", body: { pulsed_at: now, updated_at: now } });
    return { slug: goal.slug, new_records: Object.keys(recs).length, news: newsIds.length, submitted: true };
  }
  let msg;
  try {
    msg = await claude.beta.messages.stream({
      model: MODEL, max_tokens: 64000, betas: ["server-side-fallback-2026-07-01"], fallbacks: "default",
      output_config: { effort: "medium", format: fmt }, system, messages: [{ role: "user", content }],
    }).finalMessage().then(track(dry ? "pulse-dry" : "pulse"));
  } catch (e) {
    if (!dry) await db(`goals?id=eq.${goal.id}`, { method: "PATCH", body: { pulsed_at: now, updated_at: now } });
    return { slug: goal.slug, new_records: Object.keys(recs).length, posts: 0, note: `model unavailable: ${e instanceof Error ? e.message.slice(0, 120) : e}` };
  }
  if (msg.stop_reason === "refusal" || msg.parsed_output == null) {
    if (!dry) await db(`goals?id=eq.${goal.id}`, { method: "PATCH", body: { pulsed_at: now, updated_at: now } });
    return { slug: goal.slug, new_records: Object.keys(recs).length, posts: 0, note: msg.stop_reason };
  }
  await markSent();
  return { ...(await applyChanges(goal, leaves, recs, byLeaf, msg.parsed_output.changes, dry)), news: newsIds.length, ...(old ? { old_papers_dropped: old } : {}) };
}

// Collect finished research checks and apply them.
async function collect() {
  const jobs = await db(`pulse_jobs?status=eq.pending&select=batch_id,goal_id,recs,by_leaf,created_at&order=created_at.asc&limit=20`);
  const out = [];
  const fmt = betaZodOutputFormat(ChangeSchema);
  for (const j of jobs) {
    const b = await claude.messages.batches.retrieve(j.batch_id);
    if (b.processing_status !== "ended") {
      // Stuck: nothing finished after 4 hours (Anthropic sometimes leaves a batch queued), or never
      // ended. Cancel it (unfinished requests aren't billed) so the next run submits it again.
      const age = Date.now() - new Date(j.created_at).getTime();
      if ((age > 3.9 * 3600_000 && /* 4 hours, less a few minutes so the hourly run 4 hours later counts */ (b.request_counts?.succeeded ?? 0) === 0) || age > 26 * 3600_000) {
        if (b.processing_status === "in_progress") await claude.messages.batches.cancel(j.batch_id).catch(() => {});
        await db(`pulse_jobs?batch_id=eq.${j.batch_id}`, { method: "PATCH", prefer: "return=minimal", body: { status: "failed" } });
      }
      continue;
    }
    let result: unknown = { note: "no result" };
    for await (const r of await claude.messages.batches.results(j.batch_id)) {
      if (r.result.type !== "succeeded") { result = { note: r.result.type }; continue; }
      const m = r.result.message;
      track("pulse", true)(m);
      const text = m.content.map((c) => (c.type === "text" ? c.text : "")).join("");
      try {
        const parsed = fmt.parse(text);
        const goal = (await db(`goals?id=eq.${j.goal_id}&select=id,slug,name,handle,pulsed_at,mapped_at,bottleneck_key`))[0];
        const nodes: Node[] = await db(`nodes?goal_id=eq.${j.goal_id}&select=*&order=position.asc`);
        // `returned` vs `posts` shows whether the model found nothing or a change was dropped (bad leaf or source ids).
        if (goal) result = { ...(await applyChanges(goal, nodes.filter((n) => n.parent_key), j.recs, j.by_leaf, parsed.changes)), returned: parsed.changes.length, stop: m.stop_reason };
      } catch (e) { result = { note: `could not read the answer: ${String(e).slice(0, 100)}` }; }
    }
    // Keep what happened, so "nothing moved" can be told apart from an answer that was lost or dropped.
    await db(`pulse_jobs?batch_id=eq.${j.batch_id}`, { method: "PATCH", prefer: "return=minimal", body: { status: "done", result } });
    out.push(result);
  }
  return out;
}

async function applyChanges(goal: Goal, leaves: Node[], recs: Record<string, Rec>, byLeaf: Record<string, string[]>, changes: z.infer<typeof ChangeSchema>["changes"], dry = false) {
  const now = new Date().toISOString();
  const leafByKey = new Map(leaves.map((l) => [l.key, l]));
  const pub = (r: Rec) => ({ id: r.id, title: r.title, url: r.url, year: r.year, ...(r.published_on ? { published_on: r.published_on } : {}), venue: r.venue, first_author: r.first_author,
    source_type: r.stype ?? "paper", ...(r.date ? { date: r.date } : {}), ...(r.news ? { type: "news" } : {}), ...(r.image ? { image: r.image } : {}) });
  const newsIds = byLeaf["*news"] ?? [];
  const usedNews = new Set<string>();
  // News changes that pass every check are not posted here but held on their news item; publishNews posts the
  // best waiting ones across all goals within the daily cap (Manager, Dec 29).
  // deno-lint-ignore no-explicit-any
  const held: { primary: number; others: number[]; row: any }[] = [];
  const authors = (ids: string[]) => new Set(ids.map((id) => recs[id]?.first_author?.toLowerCase().trim()).filter(Boolean)).size;
  const flatText = (t: string) => t.toLowerCase().replace(/[\u2018\u2019]/g, "'").replace(/[\u201c\u201d]/g, '"').replace(/\s+/g, " ").trim();
  // Posts on this goal in the last 14 days: the same problem and organisation is one event (QA dedupe rule).
  // deno-lint-ignore no-explicit-any
  const lately: any[] = newsIds.length ? await db(`posts?goal_id=eq.${goal.id}&created_at=gte.${new Date(Date.now() - 14 * 864e5).toISOString()}&select=id,node_key,headline,sources`).catch(() => []) : [];

  // deno-lint-ignore no-explicit-any
  const posts: any[] = [];
  // deno-lint-ignore no-explicit-any
  const promises: any[] = [];
  const attached: { post_id: number; ids: string[] }[] = [];
  // What the model returned and why anything was not posted, so "nothing moved" can be told apart
  // from a dropped change (kept in pulse_jobs.result and in the live response).
  const dropped: { node_key: string; why: string; ids?: string[] }[] = [];
  for (const c of changes.slice(0, 3)) {
    const leaf = leafByKey.get(c.node_key);
    if (!leaf) { dropped.push({ node_key: c.node_key, why: "no such leaf" }); continue; }
    const ids = c.source_ids.filter((id) => (byLeaf[c.node_key] ?? []).includes(id) || newsIds.includes(id));
    if (ids.length === 0) { dropped.push({ node_key: c.node_key, why: "no source id from that leaf's new records", ids: c.source_ids.slice(0, 5) }); continue; } // every post must cite a real record
    const anyNews = ids.some((id) => recs[id].news), allNews = ids.every((id) => recs[id].news);
    const confirmed = ids.some((id) => CONFIRM.has(recs[id].stype ?? "paper"));
    const companySrc = ids.filter((id) => recs[id].news && !ACTOR.has(recs[id].stype ?? ""));
    if ((c.kind === "promise" || c.kind === "announcement" || c.kind === "milestone") && !anyNews) { dropped.push({ node_key: c.node_key, why: `${c.kind} without an official news source`, ids }); continue; }
    // Nothing reaches the feed that its abstracts (or the release's full text) don't say (see claimCheck).
    const full = await fullAbstracts(ids).catch(() => new Map<string, string>());
    const cc = await claimCheck(c.headline, c.body, ids.map((id) => recs[id].news
      ? { title: recs[id].title, year: recs[id].year, venue: recs[id].venue, first_author: recs[id].first_author, abstract: recs[id].text || recs[id].abstract, news: true }
      : { title: recs[id].title, year: recs[id].year, venue: recs[id].venue, first_author: recs[id].first_author, abstract: full.get(id) ?? recs[id].abstract })).catch(() => ({ result: "error", note: "check failed" }) as Claim);
    // New posts are strict: anything but ok or fixed stays out of the feed (the writer saw these same abstracts).
    if (cc.result !== "ok" && cc.result !== "fixed") { dropped.push({ node_key: c.node_key, why: `claim check: ${cc.note ?? "not in the abstracts"}`, ids }); continue; }
    if (cc.result === "fixed" && cc.headline && cc.body) { c.headline = cc.headline.slice(0, 160); c.body = cc.body.slice(0, 400); }
    const said = `${c.headline} ${c.body}`;
    // Official news guardrails (QA, Dec 29; docs/qa/news-guardrails.md).
    // Who says it, whenever a company, trade body, nonprofit or press office is among the sources (even with a
    // paper beside it); an agency, lab or regulator alone must be named and may be the actor.
    // ... and in every sentence, the headline included ("X says ...", or "it says" / "the company says" after the
    // first naming), so no claim of theirs reads as fact (Manager, Dec 29).
    const sentences = [c.headline, ...c.body.split(/(?<=[.!?])\s+/)].map((x) => x.trim()).filter(Boolean);
    const names = companySrc.flatMap((id) => recs[id].aliases ?? [recs[id].venue]);
    const own = new RegExp(`\\b(it|they|the (company|firm|release|report|statement|association|foundation|institute|university|organi[sz]ation))\\b(?:[^A-Za-z0-9.]+[A-Za-z0-9'-]+){0,2}?[^A-Za-z0-9.]+(?:${SAY}|adds|added)\\b`, "i");
    if (companySrc.length && sentences.some((x) => !speaks(x, names) && !own.test(x))) {
      dropped.push({ node_key: c.node_key, why: "a sentence from a company or press source does not say who says it", ids }); continue;
    }
    if (companySrc.length ? !companySrc.some((id) => speaks(said, recs[id].aliases ?? [recs[id].venue]))
      : allNews && !ids.some((id) => mentions(said, recs[id].aliases ?? [recs[id].venue]))) {
      dropped.push({ node_key: c.node_key, why: "news post does not say who says it", ids }); continue;
    }
    if (anyNews && /\b(breakthrough|game[- ]chang\w*|revolutionary|unprecedented|historic)\b/i.test(said)) { dropped.push({ node_key: c.node_key, why: "marketing language", ids }); continue; }
    let kind: string = c.kind;
    // A company's (or press office's) own claim of a result is an announcement until research, an agency or a regulator reports it.
    // A company's word alone: a milestone only for an event anyone could observe (a launch, landing, deployment,
    // rollout, static fire), with no result or performance claim; anything else is an announcement (Manager, Dec 29).
    if (companySrc.length && !confirmed && (kind === "advance" || kind === "solved")) kind = "announcement";
    if (companySrc.length && !confirmed && kind === "milestone" && !(OBSERVABLE.test(said) && !RESULTISH.test(said) && !PERF.test(said))) kind = "announcement";
    if (kind === "announcement" && /\b(achiev\w*|proves?|proved|proven|solves?|solved)\b/i.test(said)) { dropped.push({ node_key: c.node_key, why: "result words on an organisation's word alone", ids }); continue; }

    if (kind === "promise") {
      // A dated commitment: the release's exact words, naming the year, go to promises (checked when due).
      const q = String(c.quote ?? "").trim(), y = Number(c.due_year);
      const src = ids.map((id) => recs[id]).find((r) => r.news && q.length >= 20 && flatText(r.text || r.abstract).includes(flatText(q)));
      const made = src?.date ? Number(src.date.slice(0, 4)) : new Date().getUTCFullYear();
      if (!src) { dropped.push({ node_key: c.node_key, why: "promise quote is not word for word in the release", ids }); continue; }
      if (!(y >= made && y <= made + 50) || !q.includes(String(y))) { dropped.push({ node_key: c.node_key, why: "promise year is not in its quote", ids }); continue; }
      const dup = await db(`promises?goal_id=eq.${goal.id}&due_year=eq.${y}&source->>url=eq.${encodeURIComponent(src.url)}&select=id&limit=1`).catch(() => []);
      if (dup.length) { dropped.push({ node_key: c.node_key, why: "promise already recorded", ids }); continue; }
      usedNews.add(src.id);
      promises.push({ goal_id: goal.id, node_key: leaf.key, claim: c.body.slice(0, 400), quote: q.slice(0, 1000), made_year: made, due_year: y, source: pub(src), status: "pending" });
      continue;
    }
    // Future tense in the headline or the main claim (the first sentence) makes it a promise or nothing; a future
    // background line later in the body doesn't undo a real past event (Manager, Dec 29).
    const mainClaim = `${c.headline} ${c.body.split(/(?<=[.!?])\s+/)[0] ?? ""}`;
    if (anyNews && /\b(will|plans? to|is set to|are set to|expects? to|aims? to)\b/i.test(mainClaim)) { dropped.push({ node_key: c.node_key, why: "news post about the future (a promise needs its quote and year)", ids }); continue; }

    // Same problem, same organisation, within 14 days: one event. The new source joins the existing post.
    if (anyNews) {
      const orgs = new Set(ids.map((id) => recs[id].first_author.toLowerCase()));
      const urls = new Set(ids.map((id) => recs[id].url));
      const skip = new Set(ids.flatMap((id) => [...(recs[id].aliases ?? []), recs[id].venue]).flatMap((n) => n.toLowerCase().split(/[^a-z0-9]+/)));
      const mine = specifics([c.headline, ...ids.map((id) => recs[id].title)].join(" "), skip);
      const same = lately.find((p) => {
        if (p.node_key !== leaf.key) return false;
        const src: { first_author?: string; url?: string; title?: string }[] = p.sources ?? [];
        if (src.some((x) => urls.has(String(x.url ?? "")))) return true;
        if (!src.some((x) => orgs.has(String(x.first_author ?? "").toLowerCase()))) return false;
        const theirs = specifics([p.headline ?? "", ...src.map((x) => x.title ?? "")].join(" "), skip);
        const shared = [...mine].filter((w) => theirs.has(w));
        return shared.some((w) => /^\d/.test(w)) || shared.length >= 2;
      });
      if (same) {
        const have = new Set((same.sources ?? []).map((x: { url?: string }) => x.url));
        const add = ids.filter((id) => !have.has(recs[id].url));
        for (const id of ids) if (recs[id].news) usedNews.add(id);
        if (add.length) { same.sources = [...(same.sources ?? []), ...add.map((id) => pub(recs[id]))]; attached.push({ post_id: same.id, ids: add }); }
        dropped.push({ node_key: c.node_key, why: `same event as post ${same.id}${add.length ? ": source added to it" : ""}`, ids });
        continue;
      }
    }

    // A regulator's approval may move the problem that IS that approval (Manager, Dec 30); every other milestone
    // and every announcement leaves the problem as it was.
    const approval = approvalMove(kind, c, leaf, ids.map((id) => recs[id]));
    const still = !approval && (kind === "announcement" || kind === "milestone"); // never move a problem
    let status = c.new_status === "unchanged" || still ? leaf.status : c.new_status;
    // An approval that covers only part of the problem's scope (one trial, not home use) moves it at most to "moving".
    if (approval === "partial" && status === "solved") status = "in_progress";
    // Parallax rule: "solved" needs two independent sources, counting the leaf's existing evidence. A regulator's
    // decision covering an approval problem's whole scope is itself the event that settles it, so it counts there.
    if (status === "solved" && approval !== "full") {
      const prior = (leaf.evidence ?? []).map((e: { first_author?: string }) => e.first_author?.toLowerCase().trim()).filter(Boolean);
      // An organisation's own news release can't count toward "solved".
      const all = new Set([...prior, ...ids.filter((id) => !recs[id].news).map((id) => recs[id].first_author.toLowerCase().trim()).filter(Boolean)]);
      if (all.size < 2) {
        status = leaf.status === "solved" ? "solved" : "in_progress";
        if (kind === "solved") kind = "advance";
      }
    }
    // The event's date (the newest source date) and when Parallax found it are kept apart.
    const eventDate = ids.map((id) => recs[id].date).filter(Boolean).sort().pop() ?? null;
    const post = {
      goal_id: goal.id, node_key: leaf.key, kind, headline: c.headline, body: c.body,
      sources: ids.map((id) => pub(recs[id])), independent_sources: authors(ids),
      ...(anyNews || eventDate ? { meta: { event_date: eventDate, found_at: now, source_types: [...new Set(ids.map((id) => recs[id].stype ?? "paper"))],
        // Every status change an approval makes is logged on its post, with the regulator source behind it.
        ...(approval && status !== leaf.status ? { status_change: { node_key: leaf.key, from: leaf.status, to: status, by: ids.filter((id) => recs[id].stype === "regulator").map((id) => recs[id].url) } } : {}) } } : {}),
    };
    if (anyNews) {
      // Held for publishNews, with the problem update it would make and the date it stops being news: 21 days
      // after the event for agency, lab and regulator sources, 10 for the rest (the news function's windows).
      const slow = ids.some((id) => ["agency", "lab", "regulator"].includes(recs[id].stype ?? ""));
      const expires = new Date(Date.parse(eventDate ?? now) + (slow ? 21 : 10) * 864e5).toISOString();
      const evidence = [...ids.map((id) => pub(recs[id])), ...(leaf.evidence ?? [])].slice(0, 12);
      const node = still ? null : { id: leaf.id, status, evidence, independent_sources: new Set(evidence.map((e) => e.first_author?.toLowerCase().trim()).filter(Boolean)).size };
      const newsOf = ids.map((id) => recs[id].news).filter(Boolean) as number[];
      held.push({ primary: newsOf[0], others: newsOf.slice(1), row: { post, node, kind, expires } });
      continue;
    }
    // An announcement or milestone never moves a problem or joins its evidence.
    if (!still) {
      const evidence = [...ids.map((id) => pub(recs[id])), ...(leaf.evidence ?? [])].slice(0, 12);
      if (!dry) await db(`nodes?id=eq.${leaf.id}`, {
        method: "PATCH",
        body: { status, evidence, independent_sources: new Set(evidence.map((e) => e.first_author?.toLowerCase().trim()).filter(Boolean)).size, updated_at: now },
      });
      leaf.status = status;
    }
    posts.push(post);
  }
  if (dry) return { slug: goal.slug, dry: true, new_records: Object.keys(recs).length, returned: changes.length, posts, held: held.map((h) => h.row), promises, attached, ...(dropped.length ? { dropped } : {}) };
  if (posts.length) await db("posts", { method: "POST", body: posts, prefer: "return=minimal" });
  if (promises.length) await db("promises", { method: "POST", body: promises, prefer: "return=minimal" }).catch(() => {});
  for (const a of attached) {
    const p = lately.find((x) => x.id === a.post_id);
    await db(`posts?id=eq.${a.post_id}`, { method: "PATCH", prefer: "return=minimal", body: { sources: p.sources } }).catch(() => {});
  }
  // What became of each news item the check read.
  if (newsIds.length) {
    const ids = (xs: string[]) => xs.map((id) => recs[id]?.news).filter(Boolean).join(",");
    const heldIds = new Set(held.flatMap((h) => [h.primary, ...h.others]).map((n) => `N${n}`));
    for (const h of held) {
      await db(`news_items?id=eq.${h.primary}`, { method: "PATCH", prefer: "return=minimal", body: { held: h.row, held_at: new Date().toISOString(), outcome: "held" } }).catch(() => {});
      if (h.others.length) await db(`news_items?id=in.(${h.others.join(",")})`, { method: "PATCH", prefer: "return=minimal", body: { outcome: "used" } }).catch(() => {});
    }
    for (const id of heldIds) usedNews.delete(id);
    const unused = newsIds.filter((id) => !usedNews.has(id) && !heldIds.has(id));
    if (usedNews.size) await db(`news_items?id=in.(${ids([...usedNews])})`, { method: "PATCH", prefer: "return=minimal", body: { outcome: "used" } }).catch(() => {});
    if (unused.length) await db(`news_items?id=in.(${ids(unused)})`, { method: "PATCH", prefer: "return=minimal", body: { outcome: "not used" } }).catch(() => {});
  }

  const score = (s?: string) => (s === "solved" ? 1 : s === "in_progress" ? 0.5 : 0);
  const progress = leaves.reduce((a, l) => a + score(l.status), 0) / Math.max(1, leaves.length);
  let bottleneck = goal.bottleneck_key;
  if (bottleneck && leafByKey.get(bottleneck)?.status === "solved") {
    bottleneck = (leaves.find((l) => l.status === "blocked") ?? leaves.find((l) => l.status !== "solved"))?.key ?? null;
  }
  await db(`goals?id=eq.${goal.id}`, {
    method: "PATCH",
    body: { pulsed_at: now, updated_at: now, progress, bottleneck_key: bottleneck },
  });
  return { slug: goal.slug, new_records: Object.keys(recs).length, returned: changes.length, posts: posts.length, ...(held.length ? { news_held: held.length } : {}), ...(promises.length ? { promises: promises.length } : {}), ...(attached.length ? { attached: attached.length } : {}), ...(dropped.length ? { dropped } : {}) };
}

// ---------------------------------------------------------------- news publishing (Manager, Dec 29)
// Every run: post the best held news changes across all goals within the daily cap. Milestones, setbacks and
// advances first; then the one closest to leaving its news window (so nothing ages out); then the oldest held.
// At most 1 announcement a day, and only from 18:00 UTC, so it can't take a slot a milestone needs later.
// Held changes past their window are marked "expired". {"action": "news_queue"} shows the picks without posting.
const KIND_RANK: Record<string, number> = { milestone: 0, setback: 0, advance: 0, solved: 0, forgotten: 1, announcement: 2 };
const ANNOUNCE_FROM_UTC_HOUR = 18;
// deno-lint-ignore no-explicit-any
export function pickNews(heldRows: any[], postedToday: { kind: string }[], cap: number, now: Date) {
  const live = heldRows.filter((h) => !h.held?.expires || Date.parse(h.held.expires) >= +now);
  const expired = heldRows.filter((h) => !live.includes(h));
  const ranked = [...live].sort((a, b) => (KIND_RANK[a.held.kind] ?? 1) - (KIND_RANK[b.held.kind] ?? 1) ||
    Date.parse(a.held.expires ?? "9999") - Date.parse(b.held.expires ?? "9999") || Date.parse(a.held_at) - Date.parse(b.held_at));
  let left = cap - postedToday.length;
  let announced = postedToday.filter((p) => p.kind === "announcement").length;
  // deno-lint-ignore no-explicit-any
  const picks: any[] = [];
  for (const h of ranked) {
    if (left <= 0) break;
    if (h.held.kind === "announcement") {
      if (now.getUTCHours() < ANNOUNCE_FROM_UTC_HOUR || announced >= 1) continue;
      announced++;
    }
    picks.push(h); left--;
  }
  return { picks, expired, waiting: ranked.filter((h) => !picks.includes(h)) };
}
// The same event as a post already made (QA's rule, as in applyChanges): same goal and problem within 14 days,
// and the same link, or the same organisation with a shared number or two shared distinctive words. Held changes
// come from different checks, so two releases of one event (DOE and WNN on MARVEL) could otherwise both post.
// deno-lint-ignore no-explicit-any
function sameEvent(a: any, b: any): boolean {
  if (a.goal_id !== b.goal_id || a.node_key !== b.node_key) return false;
  const sa: { url?: string; first_author?: string; title?: string }[] = a.sources ?? [], sb: typeof sa = b.sources ?? [];
  if (sa.some((x) => x.url && sb.some((y) => y.url === x.url))) return true;
  const orgs = new Set(sa.map((x) => String(x.first_author ?? "").toLowerCase()).filter(Boolean));
  const bOrgs = sb.map((y) => String(y.first_author ?? "").toLowerCase());
  const skip = new Set([...orgs, ...bOrgs].flatMap((o) => o.split(/[^a-z0-9]+/)));
  const ta = [a.headline ?? "", ...sa.map((x) => x.title ?? "")].join(" "), tb = [b.headline ?? "", ...sb.map((x) => x.title ?? "")].join(" ");
  const mine = specifics(ta, skip), theirs = specifics(tb, skip);
  const shared = [...mine].filter((w) => theirs.has(w));
  if (bOrgs.some((o) => orgs.has(o))) return shared.some((w) => /^\d/.test(w)) || shared.length >= 2;
  // Different publishers (DOE and World Nuclear News on MARVEL): the same named thing and another shared word.
  const content = (t: string) => new Set(t.toLowerCase().match(/[a-z]{6,}/g)?.filter((w) => !COMMON.has(w) && !skip.has(w)) ?? []);
  const ca = content(ta), cb = content(tb);
  return shared.length >= 1 && [...ca].filter((w) => cb.has(w) && !shared.includes(w)).length >= 1;
}
async function publishNews(dryRun = false) {
  const paused = (await db("news_settings?id=eq.1&select=paused").catch(() => []))?.[0]?.paused === true;
  if (paused) return { paused: true };
  const day = new Date().toISOString().slice(0, 10);
  const today = await db(`posts?created_at=gte.${day}&sources=cs.${encodeURIComponent('[{"type":"news"}]')}&select=id,kind`).catch(() => []);
  const heldRows = await db("news_items?outcome=eq.held&held=not.is.null&select=id,goal_id,title,held,held_at&order=held_at.asc&limit=200").catch(() => []);
  const { picks, expired, waiting } = pickNews(heldRows, today, newsPostCap(), new Date());
  const brief = (h: { id: number; held: { kind: string; expires: string; post: { headline: string } } }) => ({ item: h.id, kind: h.held.kind, expires: h.held.expires?.slice(0, 10), headline: h.held.post.headline });
  if (dryRun) return { cap: newsPostCap(), posted_today: today.length, would_post: picks.map(brief), would_expire: expired.map(brief), waiting: waiting.map(brief) };
  if (expired.length) await db(`news_items?id=in.(${expired.map((h: { id: number }) => h.id).join(",")})`, { method: "PATCH", prefer: "return=minimal", body: { outcome: "expired" } }).catch(() => {});
  const done = [], merged = [];
  const goalIds = [...new Set(picks.map((h: { goal_id: number }) => h.goal_id))];
  // deno-lint-ignore no-explicit-any
  const recent: any[] = goalIds.length ? await db(`posts?goal_id=in.(${goalIds.join(",")})&created_at=gte.${new Date(Date.now() - 14 * 864e5).toISOString()}&select=id,goal_id,node_key,headline,sources`).catch(() => []) : [];
  for (const h of picks) {
    // One story, one post: a news link already cited by a post on ANY goal in the last 14 days (NASA's Super Heavy
    // item was kept for both moon-base and reusable-rockets) is not posted again (QA, Dec 29).
    const links = (h.held.post.sources ?? []).filter((x: { type?: string }) => x.type === "news").map((x: { url: string }) => x.url);
    let elsewhere = false;
    for (const u of links) {
      const hit = await db(`posts?created_at=gte.${new Date(Date.now() - 14 * 864e5).toISOString()}&sources=cs.${encodeURIComponent(JSON.stringify([{ url: u }]))}&select=id&limit=1`).catch(() => []);
      if (hit.length || recent.some((p) => p.id && (p.sources ?? []).some((x: { url?: string }) => x.url === u) && p.goal_id !== h.goal_id)) { elsewhere = true; break; }
    }
    if (elsewhere) {
      await db(`news_items?id=eq.${h.id}`, { method: "PATCH", prefer: "return=minimal", body: { outcome: "used" } }).catch(() => {});
      merged.push({ ...brief(h), into: "a post on another goal" });
      continue;
    }
    const same = recent.find((p) => sameEvent(h.held.post, p));
    if (same) {
      // One event: the new source joins the post already made, and the slot stays free for the next run.
      const have = new Set((same.sources ?? []).map((x: { url?: string }) => x.url));
      const add = (h.held.post.sources ?? []).filter((x: { url?: string }) => !have.has(x.url));
      if (add.length) { same.sources = [...(same.sources ?? []), ...add]; await db(`posts?id=eq.${same.id}`, { method: "PATCH", prefer: "return=minimal", body: { sources: same.sources } }).catch(() => {}); }
      await db(`news_items?id=eq.${h.id}`, { method: "PATCH", prefer: "return=minimal", body: { outcome: "used" } }).catch(() => {});
      merged.push({ ...brief(h), into: same.id });
      continue;
    }
    // Keep the new post's real id, so a later pick in this run about the same event can add its source to it.
    const made = await db("posts?select=id", { method: "POST", body: [h.held.post], prefer: "return=representation" });
    recent.push({ ...h.held.post, id: made?.[0]?.id });
    if (h.held.node) {
      const { id, ...upd } = h.held.node;
      await db(`nodes?id=eq.${id}`, { method: "PATCH", body: { ...upd, updated_at: new Date().toISOString() } }).catch(() => {});
    }
    await db(`news_items?id=eq.${h.id}`, { method: "PATCH", prefer: "return=minimal", body: { outcome: "posted" } }).catch(() => {});
    done.push(brief(h));
  }
  return { posted: done, ...(merged.length ? { merged } : {}), expired: expired.length, waiting: waiting.length };
}

async function restartStuck() {
  const cutoff = new Date(Date.now() - 10 * 60_000).toISOString();
  const stuck: { slug: string }[] = await db(`goals?status=eq.mapping&updated_at=lt.${cutoff}&select=slug&limit=3`);
  for (const g of stuck) {
    await db(`goals?slug=eq.${encodeURIComponent(g.slug)}`, { method: "PATCH", body: { updated_at: new Date().toISOString() } });
    const call = fetch(`${SB}/functions/v1/map-goal`, {
      method: "POST",
      headers: { Authorization: `Bearer ${SRK}`, "Content-Type": "application/json", "x-parallax-admin": ADMIN },
      body: JSON.stringify({ continue: g.slug }),
    }).catch(() => {});
    if (typeof EdgeRuntime !== "undefined") EdgeRuntime.waitUntil(call);
  }
  return stuck.map((g) => g.slug);
}

// ---------------------------------------------------------------- one-off claim audit (Dec 28)
// {"action":"claim_audit","limit":30}: runs claimCheck on existing research posts against their cited
// abstracts. Read-only on posts: results go to post_claim_checks (private, schema-claim-checks.sql),
// from which a reviewed SQL file applies the corrections. Resumable: posts already checked are skipped.
async function claimAudit(limit: number) {
  const st = await db("rpc/parallax_budget_status", { method: "POST", body: {} }).catch(() => null);
  if (st && Number(st.left) < 4) return { skipped: "AI budget is low", left: st.left };
  const done = new Set(((await db("post_claim_checks?select=post_id&limit=5000")) as { post_id: number }[]).map((r) => r.post_id));
  // deno-lint-ignore no-explicit-any
  const all: any[] = await db("posts?kind=in.(advance,setback,solved,forgotten,bottleneck)&select=id,headline,body,sources&order=id.asc&limit=2000");
  const todo = all.filter((p) => !done.has(p.id)).slice(0, limit);
  const wids = [...new Set(todo.flatMap((p) => (p.sources ?? []).map((s: { id?: string }) => String(s.id ?? "")).filter((id: string) => /^W\d+$/.test(id))))];
  const abs = await fullAbstracts(wids);
  const rows = await pool(todo, 5, async (p) => {
    // Each cited source with the year, venue and author the post's own record carries.
    const texts = (p.sources ?? []).filter((s: { id?: string }) => abs.has(String(s.id ?? ""))).map((s: { id: string; title?: string; year?: number; venue?: string; first_author?: string }) => ({ title: s.title ?? "", year: s.year ?? null, venue: s.venue ?? null, first_author: s.first_author ?? null, abstract: abs.get(s.id)! }));
    if (!texts.length) return { post_id: p.id, result: "no_abstract", note: "no cited abstract on OpenAlex" };
    const c = await claimCheck(p.headline, p.body ?? "", texts).catch((e) => ({ result: "error", note: String(e).slice(0, 200) }) as unknown as Claim);
    return { post_id: p.id, result: c.result, headline: c.headline ?? null, body: c.body ?? null, note: c.note ?? null, abstracts: texts.length };
  });
  if (rows.length) await db("post_claim_checks", { method: "POST", body: rows, prefer: "return=minimal" });
  const tally: Record<string, number> = {};
  for (const r of rows) tally[r.result] = (tally[r.result] ?? 0) + 1;
  return { checked: rows.length, tally, left: all.length - done.size - rows.length };
}

Deno.serve(async (req) => {
  if (req.method !== "POST") return json({ error: "POST only" }, 405);
  if (!ADMIN || req.headers.get("x-parallax-admin") !== ADMIN) return json({ error: "not allowed" }, 403);
  try {
    // deno-lint-ignore no-explicit-any
    const body: any = await req.json().catch(() => ({}));
    if (body.action === "news_queue") return json(await publishNews(true));
    if (body.action === "claim_audit") return json(await claimAudit(Math.min(Math.max(Number(body.limit) || 30, 1), 40)));
    const restarted = body.dry === true ? [] : await restartStuck();
    const collected = body.dry === true ? [] : await collect().catch((e) => [{ error: String(e).slice(0, 120) }]);
    const published = body.dry === true ? null : await publishNews().catch((e) => ({ error: String(e).slice(0, 120) }));
    const cols = "id,slug,name,handle,pulsed_at,mapped_at,bottleneck_key,area";
    let goal;
    if (typeof body.slug === "string") {
      goal = (await db(`goals?slug=eq.${encodeURIComponent(body.slug)}&status=eq.ready&select=${cols}`))?.[0];
    } else {
      // Watched goals (followers or visits in 30 days) are checked daily; the rest weekly. A weekly
      // check still reads every paper since the last one, so nothing is missed, only bundled.
      const due = new Date(Date.now() - PULSE_EVERY_HOURS * 3600_000).toISOString();
      const candidates = await db(`goals?status=eq.ready&or=(pulsed_at.is.null,pulsed_at.lt.${due})&select=${cols}&order=pulsed_at.asc.nullsfirst&limit=50`);
      const att = new Map<number, number>((await db(`goal_attention?select=goal_id,score`).catch(() => [])).map((r: { goal_id: number; score: number }) => [r.goal_id, r.score]));
      const age = (g: { pulsed_at: string | null }) => Date.now() - new Date(g.pulsed_at ?? 0).getTime();
      // A goal with official news not yet read is due at the normal interval too, so its news doesn't wait for a
      // weekly check (Manager, Dec 29: Super Heavy and MARVEL waited on reusable-rockets and SMR). Not while paused.
      const paused = (await db("news_settings?id=eq.1&select=paused").catch(() => []))?.[0]?.paused === true;
      const withNews = new Set<number>(paused ? [] : (await db("news_items?sent_at=is.null&select=goal_id&limit=1000").catch(() => [])).map((r: { goal_id: number }) => r.goal_id));
      goal = candidates.find((g: { id: number; pulsed_at: string | null; area?: string | null }) => !g.pulsed_at || (att.get(g.id) ?? 0) > 0 || withNews.has(g.id) ||
        (PRIORITY_EVERY_HOURS > 0 && PRIORITY.has(g.area ?? "") && age(g) > PRIORITY_EVERY_HOURS * 3600_000) || age(g) > 7 * 86_400_000);
    }
    if (!goal) return json({ pulsed: null, collected, restarted, published });
    // {"slug": "...", "live": true, "dry": true}: a full check that saves nothing (news dry run).
    const result = await pulseGoal(goal, body.live === true || body.dry === true, body.dry === true);
    return json({ pulsed: result, collected, restarted, published });
  } catch (e) {
    return json({ error: e instanceof Error ? e.message : String(e) }, 500);
  }
});
