// PARALLAX research-cards — Supabase Edge Function named `research-cards`.
//
// One card per goal per day, shared by all members (owner, Dec 29 2026): "New research on your problems".
// Rules: QA's docs/qa/research-card-rules.md (branch claude/qa-research-cards), reconciled by the Manager:
//   - at most ONE card per goal per day; its one-liner is about ONE paper, the best by the rules below;
//     other qualifying papers that day appear only as titles and links ("also new"), with no summary;
//   - "new" = a real first-publication date (papers.published_on: Crossref / arXiv / PubMed) within 7 days;
//   - one paper, one card, ever (a paper shown on any card is never used again), and no paper whose
//     normalised title matches one on a card from the last 12 months (a preprint's journal version);
//   - source = the paper's own full abstract (OpenAlex, or PubMed), plus title, journal, date and type; no
//     abstract, no card; retracted works are skipped;
//   - relevance: the goal's anchor term (#244 goals.query_anchor) in the title or abstract, and none of its
//     exclusion phrases (goals.query_exclude); in doubt, no card;
//   - the verb follows the study type, hedges and scope are kept, numbers only as the abstract gives them,
//     no progress claims, nothing about a problem's status, no health advice;
//   - preprints are labelled by code ("Preprint, not yet peer reviewed");
//   - before saving: code checks (numbers, banned words, verb for the type) and the same claim check pulse uses
//     (copied below unchanged); anything other than ok or fixed means no card. The abstract used is stored.
// Not yet handled: a preprint that is later published updating its card (QA rule 3, second half).
//
// Switches: app_config 'research_cards' = {"paused": bool, "daily_cap": n}. Skips when the AI budget's balance is
// below reserve_for_running (parallax_budget_status), the same rule as new goals.
//   POST {} run today · POST {"slug": "fusion", "dry": true} one goal without saving ·
//   POST {"dry": true, "sample": 20} up to 20 cards across goals without saving (QA's spot check), with abstracts.
// Header x-parallax-admin: <ADMIN_TOKEN>. Secrets: ANTHROPIC_API_KEY, ADMIN_TOKEN, RESEARCH_CARD_MODEL, CLAIMCHECK_MODEL.

import Anthropic from "npm:@anthropic-ai/sdk@1.3.0";
import { betaZodOutputFormat } from "npm:@anthropic-ai/sdk@1.3.0/helpers/beta/zod";
import { z } from "npm:zod@4.6.7";

const SB = Deno.env.get("SUPABASE_URL")!;
const SRK = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const ADMIN = Deno.env.get("ADMIN_TOKEN") ?? "";
const MODEL = Deno.env.get("RESEARCH_CARD_MODEL") ?? "claude-sonnet-5-5";
const claude = new Anthropic({ apiKey: Deno.env.get("ANTHROPIC_API_KEY") ?? "" });
const UA = { "User-Agent": "Parallax/1.0 (parallaxprogress.com)" };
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

// Cost log, as in the other functions (list prices per million tokens).
const PRICE: Record<string, [number, number]> = { "claude-opus-5-5": [4, 20], "claude-sonnet-5-5": [2, 10], "claude-haiku-5-5": [0.1, 0.5] };
// deno-lint-ignore no-explicit-any
function track(m: any, job = "research-cards") {
  const u = m?.usage ?? {}, [pi, po] = PRICE[String(m?.model ?? "").replace(/-\d{8}$/, "")] ?? PRICE["claude-sonnet-5-5"];
  const inp = u.input_tokens ?? 0, out = u.output_tokens ?? 0, cr = u.cache_read_input_tokens ?? 0, cw = u.cache_creation_input_tokens ?? 0;
  const cost = (inp * pi + out * po + cr * pi * 0.1 + cw * pi * 1.25) / 1e6;
  db("ai_usage", { method: "POST", prefer: "return=minimal", body: { job, model: m?.model ?? null, input_tokens: inp, output_tokens: out, cache_read: cr, cache_write: cw, searches: 0, batch: false, cost_usd: Number(cost.toFixed(5)) } }).catch(() => {});
  return m;
}

// ---- pulse's claim check, copied unchanged (setup/functions/pulse/index.ts), cost logged as research-cards-check.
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
  } as any).finalMessage().then((m: unknown) => track(m, "research-cards-check"));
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

// ---- end of the copied claim check.

const dayUtc1 = (offset = 0) => new Date(Date.now() + 3600_000 + offset * 86_400_000).toISOString().slice(0, 10);

// Anchor terms of a goal (#244's goals.query_anchor): (lunar OR Moon OR "fusion energy") -> lunar, moon, fusion energy.
function anchorTerms(anchor: string | null) {
  if (!anchor) return [];
  const re = /"([^"]+)"|([A-Za-z0-9.'-]+)/g, terms: string[] = [];
  let m; while ((m = re.exec(anchor))) { const t = (m[1] ?? m[2]).trim(); if (t && !/^(AND|OR|NOT)$/.test(t)) terms.push(t.toLowerCase()); }
  return terms;
}
const unquote = (s: string) => s.replace(/^"|"$/g, "").toLowerCase();
const hasTerm = (text: string, t: string) => new RegExp(`(^|[^a-z0-9])${t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}([^a-z0-9]|$)`, "i").test(text);
// Self-published uploads are not papers for a card (Design and QA, Dec 29): skipped entirely.
const SELF_PUBLISHED = /\b(zenodo|figshare)\b/i;
const PREPRINT = /arxiv|biorxiv|medrxiv|chemrxiv|eartharxiv|engrxiv|engineering archive|research square|ssrn|preprints\.org|zenodo|authorea|osf preprints|techrxiv|psyarxiv/i;

type Abs = { text: string; repository: boolean; retracted: boolean; type: string | null; venueOk: boolean };
// A source's total works in OpenAlex, cached for the run.
const worksCache = new Map<string, number>();
async function sourceWorks(id?: string | null) {
  if (!id) return 0;
  if (worksCache.has(id)) return worksCache.get(id) as number;
  const r = await fetch(`https://api.openalex.org/sources/${String(id).replace(/^https?:\/\/openalex\.org\//, "")}?select=works_count`, { headers: UA, signal: AbortSignal.timeout(15000) }).then((x) => (x.ok ? x.json() : null), () => null);
  const n = Number(r?.works_count ?? 0);
  worksCache.set(id, n);
  return n;
}
// The full abstract, free: OpenAlex for W ids (inverted index), PubMed efetch for pmid: ids.
async function abstractOf(id: string, from: string): Promise<Abs | null> {
  try {
    if (id.startsWith("W")) {
      const r = await fetch(`https://api.openalex.org/works/${id}?select=abstract_inverted_index,primary_location,is_retracted,type,doi`, { headers: UA, signal: AbortSignal.timeout(20000) });
      if (!r.ok) return null;
      const w = await r.json(), inv = w.abstract_inverted_index as Record<string, number[]> | null;
      if (!inv) return null;
      const words: string[] = [];
      for (const [word, pos] of Object.entries(inv)) for (const p of pos) words[p] = word;
      // An old paper whose publication fields were re-deposited reads as new (QA, Dec 29: a 2020 review, Crossref record
      // created 2021-06-22, came back dated 2026-12-28). Skip it when its Crossref record was created more than 12 months
      // before the window starts.
      let crPublisher = "";
      const doi = String(w.doi ?? "").replace(/^https?:\/\/doi\.org\//i, "");
      if (doi) {
        const cr = await fetch(`https://api.crossref.org/works/${encodeURIComponent(doi)}`, { headers: UA, signal: AbortSignal.timeout(15000) }).then((x) => (x.ok ? x.json() : null), () => null);
        const c = cr?.message?.created?.["date-time"];
        if (cr?.message?.publisher) crPublisher = String(cr.message.publisher);
        if (c && Date.parse(c) < Date.parse(`${from}T00:00:00Z`) - 365 * 86_400_000) return null;
      }
      // Venue floor (Manager and QA, Dec 29): the source is in DOAJ, is a known preprint server, has a named host
      // organisation in OpenAlex (an established publisher), or has published at least 200 works. A Crossref publisher
      // alone isn't enough: nearly every DOI-minting outlet has one (the "Journal of Eco Astronomy" did).
      const src = w.primary_location?.source ?? null;
      const venueOk = src?.is_in_doaj === true || PREPRINT.test(`${src?.display_name ?? ""} ${w.primary_location?.landing_page_url ?? ""}`) || !!src?.host_organization_name || (await sourceWorks(src?.id)) >= 200;
      if (!venueOk) console.log(`venue floor skipped ${id}: ${src?.display_name ?? "no source"} (${src?.id ?? "-"}; Crossref publisher ${crPublisher || "none"})`);
      return { text: words.filter(Boolean).join(" ").slice(0, 4000), repository: src?.type === "repository" || w.type === "preprint", retracted: w.is_retracted === true, type: w.type ?? null, venueOk };
    }
    if (id.startsWith("pmid:")) {
      const r = await fetch(`https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&id=${encodeURIComponent(id.slice(5))}&rettype=abstract&retmode=text`, { headers: UA, signal: AbortSignal.timeout(20000) });
      if (!r.ok) return null;
      const t = (await r.text()).trim();
      // PubMed's Entrez date (published_on for pmid: papers) can be months after the paper first appeared
      // online. If the record says it was e-published before the window, it isn't new: skip it.
      const ep = t.match(/Epub (\d{4}) ([A-Z][a-z]{2}) (\d{1,2})/);
      if (ep) {
        const mon = String("JanFebMarAprMayJunJulAugSepOctNovDec".indexOf(ep[2]) / 3 + 1).padStart(2, "0");
        if (`${ep[1]}-${mon}-${ep[3].padStart(2, "0")}` < from) return null;
      }
      return t.length > 200 ? { text: t.slice(0, 4000), repository: false, retracted: /\bretract(ed|ion)\b/i.test(t.slice(0, 300)), type: null, venueOk: true } : null; // PubMed-indexed
    }
  } catch { /* unreachable: no abstract */ }
  return null;
}

const TYPES = ["experiment", "trial", "observation", "model", "theory", "design", "review", "meta-analysis", "opinion"] as const;
// The verbs each study type may use (QA rule 2). The line must use one of them.
const VERB: Record<(typeof TYPES)[number], RegExp> = {
  // Widened Dec 29 (Manager): every review and most models failed on a too-narrow list. Still no "proves" or "shows".
  experiment: /\b(finds|found|reports|reported|measured|measures|tested|tests|shows that|observed|demonstrates|demonstrated)\b/i,
  trial: /\b(finds|found|reports|reported|measured|tested)\b/i,
  observation: /\b(finds|found|reports|reported|measured|observed|observes)\b/i,
  model: /\b(models|modelled|modeled|estimates|estimated|simulates|simulated|calculates|calculated|predicts|predicted|finds|found)\b/i,
  // A proof or derivation is not a model (Dec 30: a quantum-internet proof was forced into "A modelling study estimates").
  theory: /\b(proves|proved|derives|derived|shows|showed|establishes|established)\b/i,
  design: /\b(proposes|proposed|designs|designed|presents|presented|describes|described|reports|reported)\b/i,
  review: /\b(reviews|reviewed|summari[sz]es|summari[sz]ed|surveys|surveyed|argues|argued|finds|found|examines|examined|outlines|outlined)\b/i,
  "meta-analysis": /\b(pooled|pools|pooling)\b/i,
  opinion: /\b(argues|argued|proposes|proposed)\b/i,
};
const CardSchema = z.object({
  usable: z.boolean(),
  study_type: z.enum(TYPES),
  line: z.string(),
});
const SYSTEM = `You write the one-line summary of ONE new paper for a Parallax research card, for a curious non-expert.
Input: the goal, the problem on its map the paper is linked to, and the paper (title, journal, date, type, full abstract).
Output: study_type, and line: ONE plain sentence of about 15 words (never more than 20) saying what the paper did and found, from the abstract only. Plain text only: no quotes, brackets or braces.
Verb by study type: experiment, trial or observation = "finds", "reports" or "measured"; model, simulation or calculation = "models", "estimates", "simulates" or "predicts"; theory, proof or derivation (no data, no simulation) = "proves", "derives" or "shows"; design or proposal = "proposes" or "presents"; review = "reviews", "surveys", "summarises" or "finds"; meta-analysis = "pooled N studies"; perspective or opinion = "argues".
A theory result that rests on an assumption keeps the assumption's strength words as the abstract gives them (subexponentially, exponentially, polynomially, worst-case, average-case): "assuming learning with errors is subexponentially hard for quantum computers", not "assuming quantum-hard learning with errors".
The paper must be about this goal. If it is about another place or goal (for example Mars when the goal is the Moon), set usable to false.
The paper must be mainly about the PROBLEM ON ITS MAP, not only the same goal. If it is about a different problem (for example a drug screen when the problem is a vaccine), set usable to false.
Write exactly one sentence, ending with one full stop.
Start with "A study", "A modelling study", "A theory paper", "A review", "A meta-analysis", "A design paper", "A trial" or "An opinion piece", as fits, and give a concrete finding (what was measured, found or proposed), not a topic. Don't repeat the type in the verb ("A modelling study estimates", not "A modelling study models").
Keep every hedge ("may", "suggests", "preliminary") and the scope (in mice, in cells, in a lab, in simulation, the sample size, one site, the trial phase).
Keep qualifiers such as "for most", "in most", "for some", "some" or "in part", and the test setting ("on recordings", "in a 48-hour test case"), exactly where the abstract has them.
If the abstract reports a trade-off or downside in the same or the next sentence as the main result, include it, even past 15 words (20 at most).
A count with a share must use the number actually analysed ("6.8% of 29 analysed samples"), not the number collected.
A mechanism shown only in vitro is labelled "in lab tests" (or "in cells"). For a health or medical paper, name the species or setting (patients, mice, cells, samples); if the abstract doesn't give one, set usable to false.
Numbers only as the abstract gives them, with units; you may add thousands separators ("1,474"), but never add or drop decimals, round, or work one out.
Write units plainly ("mg per litre", not "mg L−1"; spell out an abbreviation such as TDS as "dissolved solids"), keeping the number exactly as given.
Never "will" or "would": a prediction is "could" or "may", with the abstract's own range ("could reach up to 77–88 K").
Never: breakthrough, game-changing, revolutionary, solves, cure; "a step toward", "brings closer", "could solve", or anything about progress or a problem's status; health advice.
"First", "never" or "no one has" only as the authors' claim ("the authors say it is the first ...").
If the abstract is too thin, off-topic, or you can't say it accurately, set usable to false.`;
const BANNED = /\b(breakthrough|game[- ]chang\w*|revolution\w*|solves?|solved|cures?|cured|step toward|steps toward|brings? (?:us )?closer|could solve|moves? the problem|paves? the way|will|would)\b/i;
// Every number in the text must appear in the title or abstract (thousands separators ignored).
// Whole numbers only (QA, Dec 29): both sides are split into number tokens and compared as values, so "5" doesn't
// pass on "15" and "2.6" doesn't pass on "12.6". Thousands separators are dropped first ("1,000" is 1000).
const numTokens = (x: string) => (x.replace(/(\d),(?=\d{3}\b)/g, "$1").match(/\d+(?:\.\d+)?/g) ?? []).map(Number);
function numbersOk(text: string, sources: string) {
  const src = new Set(numTokens(sources));
  // A decimal in the line must be written as in the source ("2.60" doesn't pass on "2.6"); whole numbers compare by value.
  const decs = new Set(sources.replace(/(\d),(?=\d{3}\b)/g, "$1").match(/\d+\.\d+/g) ?? []);
  const lineDecs = text.replace(/(\d),(?=\d{3}\b)/g, "$1").match(/\d+\.\d+/g) ?? [];
  return numTokens(text).every((n) => src.has(n)) && lineDecs.every((d) => decs.has(d));
}
// Stray JSON or markup at the end of a line (a "}" was seen on Dec 29): trimmed; any left inside means no card.
// Zero-width characters are stripped (a fusion line ended in U+200B, Dec 29); any other control or format character left
// in the line is debris.
// Every invisible format mark goes (Dec 30: a U+200E left-to-right mark failed the stray-character check).
const tidy = (l: string) => String(l ?? "").replace(/[\u200B-\u200F\u202A-\u202E\u2060-\u2064\uFEFF\u00AD]/g, "").replace(/\s+/g, " ").replace(/[\s"'`}\]*_~#]+$/g, "").replace(/^[\s"'`{\[]+/g, "").trim();
const DEBRIS = /[{}\[\]"`]|\\n|":|[\p{Cc}\p{Cf}]/u;
// The line ends at its full stop (Dec 30: "…reaching 77–88 K.Y" and "…for quantum computers.*" were saved).
// A cut-off line ("…") isn't a finished sentence either (QA, Dec 30).
const ENDS = /[^.!?\u2026][.!?]$/;
// Commentary about the paper or the abstract is never part of a line (Dec 30: a retry added "but the abstract does not
// name the species"). When a rule can't be met from the abstract, the paper is skipped.
const META = /\b(?:the|its|this) abstract\b|\bthe summary (?:does|doesn['’]t|says|states|notes)\b|\b(?:species|setting|sample size|population|model organism)\s+(?:is|was|are|were)\s+not\s+(?:stated|specified|named|given|reported)\b/i;
// A share must be of the number analysed (Dec 29: "30 Kenyan patients … 6.8%" when the 6.8% was of 29 analysed samples).
// When the abstract names an analysed count and the line gives a percentage, the line must carry that count.
function analysedN(abstract: string) {
  // Every count the abstract says was analysed, genotyped, sequenced or tested; the share is of the smallest (Dec 29:
  // "Among 30 samples tested … 29 genotyped", and the 6.8% was of the 29).
  const V = "(?:successfully\\s+)?(?:analy[sz]ed|genotyped|sequenced|tested)";
  const res = [new RegExp(`\\b(\\d[\\d,]*)\\s+(?:[A-Za-z-]+\\s+){0,3}(?:were|was)\\s+${V}\\b`, "gi"), new RegExp(`\\b${V}\\s+(?:a total of\\s+)?(\\d[\\d,]*)\\b`, "gi"), new RegExp(`\\b(\\d[\\d,]*)\\s+(?:[A-Za-z-]+\\s+){0,2}${V}\\b`, "gi")];
  // Shares given as fractions ("2/29") name their denominator too (QA, Dec 29).
  const fr = [...abstract.matchAll(/\b\d{1,6}\s*\/\s*(\d{1,7})\b/g)].map((m) => Number(m[1]));
  const ns = [...fr, ...res.flatMap((re) => [...abstract.matchAll(re)].map((m) => Number(m[1].replace(/,/g, ""))))].filter((n) => n > 1 && n < 1e7 && !(n >= 1900 && n <= 2100));
  return ns.length ? Math.min(...ns) : null;
}
// Places that belong to one goal: a paper whose title is about another goal's place is not this goal's card
// (Dec 29: a Martian regolith paper landed on @MoonBase).
const PLACE: Record<string, RegExp> = { mars: /\b(mars|martian)\b/i, "moon-base": /\b(moon|lunar|cislunar|selenian)\b/i };
// The line opens with what kind of paper it is (Manager, Dec 29: "Review of afforestation cases … finds justice
// trade-offs" got through as a headline).
// Strength words of a hardness assumption, next to "hard" in the abstract ("subexponentially hard", "worst-case hardness").
const STRENGTH = /\b(sub-?exponential(?:ly)?|exponential(?:ly)?|(?:quasi-?)?polynomial(?:ly)?|worst-case|average-case)\b(?=[\s-]+(?:\w+[\s-]+)?hard)|\bhard(?:ness)?\b(?:\s+\w+){0,3}?\s+(?:in\s+the\s+)?(worst[- ]case|average[- ]case)\b/gi;
const strengthOf = (a: string) => [...new Set([...a.matchAll(STRENGTH)].map((m) => (m[1] ?? m[2]).toLowerCase().replace(/[- ]/g, "").replace(/ly$/, "")))];
const strengthLost = (a: string, l: string) => {
  const need = strengthOf(a);
  if (!need.length) return false;
  const line = l.toLowerCase().replace(/(sub|quasi|worst|average)[- ](?=\w)/g, "$1");
  // Whole words, so "subexponentially" doesn't count as "exponentially".
  return !/\bextremely\b/.test(line) && !need.some((w) => new RegExp(`\\b${w}(?:ly)?\\b`).test(line));
};
const OPENER = /^(?:A|An)\s+(?:new\s+|small\s+|large\s+|\d[\d,]*-\w+\s+)?(?:[\w-]+\s+){0,3}?(?:study|review|meta-analysis|trial|design paper|opinion piece|perspective|survey|analysis|modell?ing study|simulation study|theory paper|experiment|preprint)\b/i;
// Health goals: a card must say who or what was studied (QA, Dec 29).
const HEALTH = new Set(["cancer-blood-test", "end-alzheimers", "end-malaria", "end-superbugs", "end-tuberculosis", "restore-sight", "slow-aging", "spinal-cord-repair", "stop-pandemics", "brain-computer-interfaces"]);
// A species or human word, or an explicit lab setting. A bare "cells", "tissue" or "samples" doesn't say who (QA, Dec 29:
// "…to foam cells" passed while the abstract never said animals or people). Datasets and recordings count for decoding work. People in a health-services study (workers, staff, inpatients) count too (Dec 30: TB and superbugs were skipped).
const SETTING = /\b((?:in|out)?patients?|(?:health(?:care)?[- ])?workers?|staff|nurses?|clinicians?|doctors?|physicians?|women|men|infants?|newborns?|students?|households?|residents?|people|participants?|adults?|children|volunteers?|humans?|mice|mouse|rats?|primates?|monkeys?|pigs?|dogs?|zebrafish|animals?|in vitro|in vivo|in lab|lab tests?|in cells|cell cultures?|cultured cells|patient samples|clinical samples|blood samples|mosquito(?:e?s)?|cohort|trial|datasets?|recordings?|isolates?|strains?)\b/i;
const QUAL = /\b(for|in) (most|some)\b|\bin part\b|\bon recordings\b/i;
// Display only (QA, Dec 29): "1474.00" reads "1,474". A 4-digit year (1800–2100) keeps no separator.
// A catalogue name keeps its digits as written (Dec 30: "HD 189733 b" came out as "HD 189,733 b"): a number right
// after capital letters (HD, GJ, TOI-, WASP-, NGC, KIC) or right before a one-letter suffix (" b", "b") is a name.
const showNums = (l: string) => l.replace(/\b(\d+)\.0+\b/g, "$1").replace(/\b\d{4,}\b/g, (n: string, at: number, all: string) => {
  // Two or more capitals before ("A 12000-patient" is a count); a letter right after ("1214b"), or after one space only
  // when a catalogue prefix came first ("HD 189733 b"; "10000 m" is a count with a unit) (QA, Dec 30).
  const pre = /\b[A-Z]{2,6}[\s-]?$/.test(all.slice(Math.max(0, at - 8), at)), after = all.slice(at + n.length, at + n.length + 3);
  return (n.length === 4 && +n >= 1800 && +n <= 2100) || pre || /^[a-z]\b/.test(after) ? n : Number(n).toLocaleString("en-US");
});
function otherPlace(slug: string, title: string, abstract: string) {
  const own = PLACE[slug];
  if (!own) return false; // goals without a place of their own (Life beyond Earth spans many) are not checked
  const count = (re: RegExp, t: string) => (t.match(new RegExp(re.source, "gi")) ?? []).length;
  return Object.entries(PLACE).some(([k, re]) => k !== slug && ((re.test(title) && !own.test(title)) || count(re, abstract) > count(own, abstract)));
}

// deno-lint-ignore no-explicit-any
type Goal = { id: number; slug: string; name: string; query_anchor: string | null; query_exclude: string[] | null };
// A preprint and its journal version have different ids (QA, Dec 29), so a paper is also skipped when its
// normalised title matches a paper on any card from the last 12 months. Kept in `used` as "t:<title>".
const normTitle = (t: unknown) => "t:" + String(t ?? "").toLowerCase().replace(/<[^>]+>/g, " ").replace(/[^\p{L}\p{N}]+/gu, " ").trim();
// Only day-precise dates count as "new": a month- or year-only date (a journal issue, read as the 1st) is not
// (schema-paper-dates-precision.sql, Dec 29).
async function cardFor(g: Goal, used: Set<string>) {
  const from = dayUtc1(-7), to = dayUtc1(0);
  const [links, nodes, month] = await Promise.all([
    db(`node_papers?goal_id=eq.${g.id}&select=node_key,rank,paper_id,papers!inner(id,title,venue,url,published_on,date_source,date_precision,year,first_author)&papers.date_precision=eq.day&papers.published_on=gte.${from}&papers.published_on=lte.${to}&limit=500`).catch(() => []),
    db(`nodes?goal_id=eq.${g.id}&parent_key=not.is.null&select=key,parent_key,title,plain_title,status`),
    // This month's dated papers per problem, for the card's "where it landed" row (Design, Dec 29).
    // Month-precise dates count here (they are this month); year-only dates don't. Titles and links only.
    db(`node_papers?goal_id=eq.${g.id}&select=node_key,papers!inner(id,title,url,venue,published_on,date_precision)&papers.date_precision=in.(day,month)&papers.published_on=gte.${dayUtc1(0).slice(0, 8)}01&papers.published_on=lte.${to}&order=paper_id.desc&limit=5000`).catch(() => []),
  ]);
  const nodeOf = new Map(nodes.map((n: { key: string }) => [n.key, n]));
  const terms = anchorTerms(g.query_anchor), exclude = (g.query_exclude ?? []).map(unquote);
  const statusW: Record<string, number> = { blocked: 3, in_progress: 2, open: 2, solved: 0 };
  // Order: anchor terms in the title, the problem's status (blocked first), search rank, a named journal.
  // deno-lint-ignore no-explicit-any
  const cands = (links ?? []).filter((l: any) => l.papers && !used.has(l.paper_id) && !used.has(normTitle(l.papers.title)) && nodeOf.has(l.node_key) && !SELF_PUBLISHED.test(String(l.papers.venue ?? "")) && !SELF_PUBLISHED.test(String(l.papers.url ?? ""))).map((l: any) => {
    const t = String(l.papers.title ?? ""), venue = String(l.papers.venue ?? "");
    const inTitle = terms.filter((x) => hasTerm(t, x)).length;
    const score = inTitle * 3 + (statusW[(nodeOf.get(l.node_key) as { status: string }).status] ?? 1) * 2 + Math.max(0, 5 - Number(l.rank ?? 5)) * 0.5 + (venue && !PREPRINT.test(venue) ? 1 : 0);
    return { l, score };
  }).sort((a: { score: number }, b: { score: number }) => b.score - a.score);
  // The relevance check needs the abstract: anchor term in the title or abstract, no exclusion phrase.
  const ok: { l: any; abs: Abs; preprint: boolean }[] = [];
  const seen = new Set<string>();
  for (const c of cands) {
    if (ok.length >= 3 || seen.size >= 12) break;
    if (seen.has(c.l.paper_id)) continue; seen.add(c.l.paper_id);
    const abs = await abstractOf(c.l.paper_id, from);
    if (!abs || abs.retracted || !abs.venueOk) continue;
    const text = `${c.l.papers.title} ${abs.text}`;
    if (terms.length && !terms.some((x) => hasTerm(text, x))) continue;
    if (exclude.some((x) => text.toLowerCase().includes(x))) continue;
    if (otherPlace(g.slug, String(c.l.papers.title ?? ""), abs.text)) continue;
    ok.push({ l: c.l, abs, preprint: abs.repository || PREPRINT.test(`${c.l.papers.venue ?? ""} ${c.l.papers.url ?? ""}`) || /arxiv|biorxiv|medrxiv/i.test(String(c.l.papers.date_source ?? "")) || abs.type === "preprint" || abs.type === "posted-content" });
  }
  if (!ok.length) return null;
  const main = ok[0], n = nodeOf.get(main.l.node_key) as { plain_title?: string; title: string; status: string };
  const p = main.l.papers;
  const user = `GOAL: ${g.name}\nPROBLEM ON ITS MAP: ${n.plain_title || n.title}\n\nPAPER: ${p.title}\nJOURNAL: ${p.venue || "unknown"}\nPUBLISHED: ${p.published_on}\nTYPE: ${main.preprint ? "preprint (not peer reviewed)" : main.abs.type ?? "paper"}\nABSTRACT: ${main.abs.text}`;
  const sources = `${p.title} ${main.abs.text}`;
  // One retry on an unreadable reply (Dec 30: malaria failed on a JSON parse error).
  const write = async (msgs: { role: "user" | "assistant"; content: string }[]) => { try { return await write1(msgs); } catch { return await write1(msgs).catch(() => null); } };
  const write1 = async (msgs: { role: "user" | "assistant"; content: string }[]) => {
    // A short cap: the output is one sentence (Dec 29: one reply ran on for 40 sentences).
    const m = await claude.beta.messages.stream({ model: MODEL, max_tokens: 300, output_config: { effort: "low", format: betaZodOutputFormat(CardSchema) }, system: SYSTEM, messages: msgs } as never).finalMessage().then((x: unknown) => track(x));
    // deno-lint-ignore no-explicit-any
    const o = (m as any).parsed_output as z.infer<typeof CardSchema> | null;
    return o ? { ...o, line: tidy(o.line) } : null;
  };
  // Every check that fails, in order; the retry is told all of them at once (Dec 30: malaria's retry fixed the length it
  // was told about, then failed the share rule it wasn't told about).
  const fails = (o: z.infer<typeof CardSchema>) => {
    const l = o.line, a = main.abs.text, n = analysedN(a);
    return ([
      [DEBRIS.test(l), "stray quotes, brackets or braces"],
      [!ENDS.test(l), "end the sentence with one full stop and nothing after it"],
      [META.test(l), "no comment about the abstract or the paper in the line; if a rule can't be met from the abstract, set usable to false"],
      [BANNED.test(l), "banned word"],
      [!numbersOk(l, sources), "a number not written as in the abstract"],
      [!VERB[o.study_type].test(l), `verb doesn't match a ${o.study_type} (use ${VERB[o.study_type].source.replace(/\\b|[()]/g, "").split("|").slice(0, 4).join(", ")}), or set the study_type that fits the paper (a proof or derivation is "theory")`],
      // Theory is only for a proof or derivation, opened as one (QA, Dec 30: "A study shows drug cuts relapse." typed as
      // theory passed the verb and opener checks).
      [o.study_type === "theory" && (!/^A theory paper\b/i.test(l) || !/\b(prove[sd]?|proven|proving|proofs?|theorems?|lemmas?|deriv\w*|analytical(?:ly)?)\b/i.test(a)), 'not a proof or derivation: use "A theory paper proves/derives …" only when the abstract proves or derives a result; otherwise set the study_type that fits'],
      [l.split(/\s+/).length > 22, "too long (keep it to about 15 words)"],
      // A theory line keeps the strength of the assumption it rests on (QA, Dec 31: "assuming quantum-hard learning with
      // errors" dropped "subexponentially hard", a stronger assumption than the line said).
      [o.study_type === "theory" && strengthLost(a, l), `keep the assumption's strength as the abstract gives it (${strengthOf(a).join(", ")}), or "extremely hard"`],
      [/\b(first|never|no one has)\b/i.test(l) && !/\bauthors?\b/i.test(l), "first/never not attributed to the authors"],
      [HEALTH.has(g.slug) && !["review", "meta-analysis", "opinion"].includes(o.study_type) && !SETTING.test(l), /\bin vitro\b/i.test(a) ? 'a health paper must say who or what was studied: describe only a finding the abstract says was in vitro, with "in lab tests"; if the main result is in an unnamed animal or setting, set usable to false' : "a health paper must say who or what was studied (patients, workers, mice, patient samples, or in lab tests); if the abstract doesn't say, set usable to false"],
      [/\bin vitro\b/i.test(a) && !/\bin vivo\b|\b(mice|patients|rats|animals?)\b/i.test(a) && !/\b(in vitro|in lab|lab tests?|cells?)\b/i.test(l), 'the abstract names in vitro work: put "in lab tests" (or "in cells") on a finding it says was in vitro, never on a result in animals or people; if that is not possible, set usable to false'],
      [QUAL.test(a) && !QUAL.test(l), "the abstract qualifies the result (for most / for some / on recordings): keep that qualifier"],
      [/\d\s*%/.test(l) && !!n && !numTokens(l).includes(n as number), `the share is of ${n} analysed items: say "of ${n} analysed …"`],
      [/^A\s+modell?ing\s+study\s+(?:models|modell?ed|modeled)\b/i.test(l), 'don\'t repeat "model": write "A modelling study estimates/simulates/predicts/finds …"'],
      [!OPENER.test(l), 'start with "A study", "A review", "A modelling study", "A theory paper", "A trial", "A meta-analysis", "A design paper" or "An opinion piece", then a concrete finding'],
      [/[.!?]\s+\S/.test(l.replace(/\b(e\.g|i\.e|et al|vs|approx|ca|Dr|St|No|Fig)\./gi, "")), "two sentences: write one sentence"],
    ] as [boolean, string][]).filter(([bad]) => bad).map(([, why]) => why);
  };
  const check = (o: z.infer<typeof CardSchema>) => fails(o)[0] ?? null;
  // More than 2 sentence ends (also "flown.The") is a degenerate reply: dropped before any check.
  const runOn = (l: string) => (l.match(/[.!?](?:\s+|(?=[A-Z]))/g) ?? []).length > 2;
  let out = await write([{ role: "user", content: user }]);
  if (!out || !out.usable) return { skipped: "writer: not usable", paper: p.id };
  if (runOn(out.line)) return { skipped: "writer: run-on reply", paper: p.id, line: out.line.slice(0, 200) };
  let why = check(out);
  // One retry with the reason (Manager, Dec 29), then skip.
  if (why) {
    const first = out;
    const again = await write([{ role: "user", content: user }, { role: "assistant", content: JSON.stringify(first) }, { role: "user", content: `That line fails ${fails(first).length > 1 ? "these checks" : "a check"}: ${fails(first).join("; ")}. Write it again following every rule, about 15 words.` }]);
    // The study type stays the first reply's: a retry fixes the wording, it doesn't reclassify the paper.
    // When the first line fails a code check and the retry passes, the retry is used (Dec 30: RTS, TB, spinal and superbugs
    // had good retries but were skipped). With the first reply's type if it passes that way; else, if the only problem
    // with that type is the verb, with the retry's own type.
    const kept = again ? { ...again, study_type: first.study_type } : null, own = again ? { ...again } : null;
    const okAs = (x: typeof again) => !!x && x.usable && !runOn(x.line) && !check(x);
    const use = okAs(kept) ? kept : okAs(own) && String(check(kept!)).startsWith("verb doesn't match") ? own : null;
    if (use) { out = use; why = null; } else return { skipped: `code check: ${why}`, paper: p.id, line: first.line, retry: again?.line ?? null,
      // Why the retry failed too (Manager, Dec 30: the reported reason was only the first line's).
      retry_skipped: !again ? "writer: no reply" : !again.usable ? "writer: not usable" : runOn(again.line) ? "writer: run-on reply" : fails(kept!).join("; ") || null };
  }
  // The same claim check pulse uses, against the full abstract. Only ok or fixed goes on.
  const chk = await claimCheck(out.line, "", [{ title: p.title, year: p.year ?? null, venue: p.venue ?? null, first_author: p.first_author ?? null, abstract: main.abs.text }]);
  if (chk.result !== "ok" && chk.result !== "fixed") return { skipped: `claim check: ${chk.result}`, paper: p.id, line: out.line, note: chk.note ?? null };
  // The checked line goes in as the claim check's headline, so a "fixed" result is its corrected headline only. The body
  // field is never pasted on (Dec 29: two lines came out as a headline and a body glued together). Every code check runs
  // again on the corrected line; one that fails is dropped, with the reason.
  // The claim check writes a headline, which often has no full stop (Dec 30, v10: TB and superbugs were skipped for it).
  // One is added when the line simply ends; a line with something after its stop ("K.Y") still fails the check.
  const stop = (l: string) => !l || /[.!?]$/.test(l) || /[.!?][^\s\d.!?]{1,3}$/.test(l) ? l : `${l}.`;
  const fixed = chk.result === "fixed" ? stop(tidy(chk.headline ?? "")) : out.line;
  if (!fixed) return { skipped: "claim check: fixed, but no corrected line", paper: p.id, line: out.line, note: chk.note ?? null };
  const after = check({ ...out, line: fixed });
  let final = fixed, result: string = chk.result, rewrite: Record<string, unknown> | null = null;
  // The claim check's corrected wording is a headline, not a card line ("Survey in southeastern Nigeria: …"), so it can
  // fail the card rules (Manager, Dec 31: TB and quantum computing were skipped this way). Then the writer gets ONE more
  // turn with the claim check's note and its corrected wording, and the new line goes through every code check and the
  // claim check again. Only a clean "ok" goes on; anything else is a skip, as before.
  if (after) {
    const skip = (why: string, extra: Record<string, unknown> = {}) => ({ skipped: `code check after the claim check: ${after}`, paper: p.id, line: out.line, fixed, note: chk.note ?? null, rewrite_skipped: why, ...extra });
    if (chk.result !== "fixed") return skip("not a fixed line");
    const again = await write([{ role: "user", content: user }, { role: "assistant", content: JSON.stringify(out) }, { role: "user", content: `A fact check against the abstract found a problem with that line: ${chk.note ?? "it went beyond the abstract"}. Its corrected wording was: "${fixed}". That wording breaks the card rules (${fails({ ...out, line: fixed }).join("; ")}). Write the line again in the card style, at most 20 words (about 15 is best). Keep only the qualifiers the fact check's note names, worded briefly (for example \"in one region\" or \"in a survey\"), and drop every other detail: sampling method, sample counts the note doesn't require, place lists, mechanisms. Keep every other rule. If it can't be done from the abstract in 20 words, set usable to false.` }]);
    const kept = again ? { ...again, study_type: out.study_type } : null;
    if (!kept || !kept.usable) return skip(!again ? "writer: no reply" : "writer: not usable");
    if (runOn(kept.line)) return skip("writer: run-on reply", { rewrite: kept.line.slice(0, 200) });
    const bad = fails(kept);
    if (bad.length) return skip(bad.join("; "), { rewrite: kept.line });
    const chk2 = await claimCheck(kept.line, "", [{ title: p.title, year: p.year ?? null, venue: p.venue ?? null, first_author: p.first_author ?? null, abstract: main.abs.text }]);
    rewrite = { line: kept.line, check: chk2.result, note: chk2.note ?? null };
    if (chk2.result !== "ok") return skip(`claim check on the rewrite: ${chk2.result}`, { rewrite: kept.line, rewrite_note: chk2.note ?? null });
    final = kept.line; result = "ok after rewrite";
  }
  const line = showNums(final);
  const pick = (x: { l: any; preprint: boolean }) => ({ id: x.l.paper_id, title: x.l.papers.title, first_author: x.l.papers.first_author ?? null, venue: x.l.papers.venue ?? null, published_on: x.l.papers.published_on, date_source: x.l.papers.date_source ?? null, date_precision: x.l.papers.date_precision ?? null, url: x.l.papers.url, preprint: x.preprint, node_key: x.l.node_key, node_title: (nodeOf.get(x.l.node_key) as { plain_title?: string; title: string }).plain_title || (nodeOf.get(x.l.node_key) as { title: string }).title });
  return {
    goal_id: g.id, day: to, line, study_type: out.study_type,
    paper: pick(main), also: ok.slice(1).map(pick),
    // The main paper's branch: each problem with its count of dated papers this month (0 included).
    // The card's own problem lists every paper counted this month (Design's month calendar); the others, their 3 newest.
    // Each problem also lists its 3 newest papers this month: title, link, venue and date only (no summary).
    branch: (() => { const litKeys = new Set(ok.map((x) => x.l.node_key)), par = (nodeOf.get(main.l.node_key) as { parent_key: string }).parent_key, by = new Map<string, any[]>();
      for (const r of month ?? []) { if (!r.papers) continue; const a = by.get(r.node_key) ?? []; if (!a.some((x) => x.id === r.papers.id)) a.push(r.papers); by.set(r.node_key, a); }
      return nodes.filter((x: { parent_key: string }) => x.parent_key === par).map((x: { key: string; plain_title?: string; title: string; status: string }) => { const a = (by.get(x.key) ?? []).sort((p, q) => String(q.published_on).localeCompare(String(p.published_on)));
        return { node_key: x.key, node_title: x.plain_title || x.title, status: x.status, papers_this_month: a.length, papers: a.slice(0, litKeys.has(x.key) ? 62 : 3).map((p) => ({ id: p.id, title: p.title, url: p.url, venue: p.venue ?? null, published_on: p.published_on, date_precision: p.date_precision, preprint: PREPRINT.test(`${p.venue ?? ""} ${p.url ?? ""}`) })) }; }); })(),
    paper_ids: ok.map((x) => x.l.paper_id), node_keys: [...new Set(ok.map((x) => x.l.node_key))],
    abstract: main.abs.text, check: result, model: MODEL,
    // The first line, the claim check's correction and the rewrite, when the rewrite turn ran (dry runs show them).
    ...(rewrite ? { first_line: out.line, fixed, first_note: chk.note ?? null, rewrite } : {}),
  };
}

async function run(slug?: string, dry = false, sample = 0) {
  // Dry runs work before the schema is run (no research_cards table or app_config row yet): those reads fall back.
  const cfg = JSON.parse((await db("app_config?key=eq.research_cards&select=value").catch(() => []))?.[0]?.value ?? '{"paused":false,"daily_cap":33}');
  if (cfg.paused && !dry) return { skipped: "paused" };
  const st = await db("rpc/parallax_budget_status", { method: "POST", body: {} }).catch(() => null);
  // Finance (Dec 29): the same rule as new goals. Skip unless the balance is above what the running jobs need until
  // the next refresh (reserve_for_running). No budget status at all: skip too, rather than spend blind.
  if (!st || Number(st.left) < Number(st.reserve_for_running ?? Infinity)) return { skipped: "AI budget is at the running reserve", left: st?.left ?? null, reserve: st?.reserve_for_running ?? null };
  const today = dayUtc1(0);
  const soft = (q: string) => db(q).catch((e) => { if (dry) return []; throw e; });
  const done = new Set((await soft(`research_cards?day=eq.${today}&select=goal_id`)).map((r: { goal_id: number }) => r.goal_id));
  // One paper, one card, ever: every paper on any earlier card is out.
  const used = new Set<string>((await soft("research_cards?select=paper_ids&limit=100000")).flatMap((r: { paper_ids: string[] }) => r.paper_ids ?? []));
  for (const r of await soft(`research_cards?day=gte.${dayUtc1(-365)}&select=paper,also&limit=100000`))
    for (const x of [r.paper, ...(r.also ?? [])]) if (x?.title) used.add(normTitle(x.title));
  const goals: Goal[] = await db(`goals?status=eq.ready&retired_at=is.null&select=id,slug,name,query_anchor,query_exclude${slug ? `&slug=eq.${encodeURIComponent(slug)}` : ""}&order=id.asc`);
  const cap = sample > 0 ? sample : Math.max(0, Number(cfg.daily_cap ?? 33)) - done.size;
  const out: unknown[] = [];
  let made = 0;
  for (const g of goals) {
    if (made >= cap) break;
    if (done.has(g.id) && !dry) continue;
    const c = await cardFor(g, used).catch((e) => ({ error: String(e).slice(0, 160) }));
    if (c && "goal_id" in c) {
      made++;
      for (const id of c.paper_ids) used.add(id);
      for (const x of [c.paper, ...(c.also ?? [])]) if (x?.title) used.add(normTitle(x.title));
      // The rewrite's trail (first line, correction, rewrite) is for dry runs and the run log only: the table has no columns for it.
      if (!dry) { const { first_line: _a, fixed: _b, first_note: _c, rewrite: _d, ...row } = c as Record<string, unknown>; await db("research_cards?on_conflict=goal_id,day", { method: "POST", prefer: "resolution=merge-duplicates,return=minimal", body: row }); }
      out.push(dry ? { slug: g.slug, ...c } : { slug: g.slug, paper: c.paper.id });
    } else out.push({ slug: g.slug, ...(c ?? { skipped: "no fresh paper passes the checks" }) });
  }
  return { day: today, made, cap: sample || cfg.daily_cap, results: out };
}

Deno.serve(async (req) => {
  if (req.method !== "POST") return json({ error: "POST only" }, 405);
  if (!ADMIN || req.headers.get("x-parallax-admin") !== ADMIN) return json({ error: "not allowed" }, 403);
  const body = await req.json().catch(() => ({}));
  try {
    return json(await run(typeof body.slug === "string" ? body.slug : undefined, body.dry === true || Number(body.sample) > 0, Math.min(Number(body.sample) || 0, 40)));
  } catch (e) {
    console.error("research-cards failed:", e instanceof Error ? e.message : e);
    return json({ error: e instanceof Error ? e.message.slice(0, 300) : "failed" }, 500);
  }
});
