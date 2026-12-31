// PARALLAX map-goal — Supabase Edge Function named `map-goal`.
//
// Turns any goal a person types ("humans living on Mars") into a goal account:
// a tree of what has to be true for the goal to happen, each piece marked
// solved / in progress / blocked / open with the evidence behind it, the one
// bottleneck that holds back the most, a time estimate, and the first posts.
//
// It runs in stages so no single invocation hits the platform's time limit:
//   tree        (inside the request) understand the goal, refuse or dedupe it, draft the tree
//   evidence    search OpenAlex for every piece of the tree
//   assess      judge every piece against its evidence, one model call per branch
//   synthesize  pick the bottleneck, estimate the horizon, write the first posts
//   kit         the "new goal kit": draft why + briefing cards 2 and 5 from checked primary
//               sources, then hand the draft to the owner (goal-review) for approve / reject
//
// New goals are drafts (review = 'pending', schema-new-goals.sql): hidden from the public until the
// owner approves. Mapping ends at status 'review', not 'ready', so no other job runs on a draft, and
// the opening posts wait in `work` until goal-review inserts them on approval.
// Each stage saves its work on the goal row and then calls this function again
// for the next stage. A stage that dies leaves the goal at that stage; calling
// with {"continue": "<slug>"} and the admin token picks it up again (`pulse`
// does this automatically for goals stuck for more than 10 minutes).
//
// The parallax rule: a piece is only marked solved when at least two
// independent sources (different first authors) support it, and every post
// must cite at least one real record that came back from the archive.
//
// Request:  POST {"query": "humans living on Mars"}
// Response: {"slug": "...", "status": "mapping" | "ready", "duplicate"?: true}
//           or {"rejected": "<reason>"} or {"error": "..."}
//
// Secrets (Edge Functions -> Secrets):
//   ANTHROPIC_API_KEY   required
//   ADMIN_TOKEN         required; any long random string. Lets `pulse`, the seed
//                       script and the stage chain skip the rate limit.
//   PARALLAX_MODEL      optional, default claude-opus-5-5
//   NEW_GOALS_PER_HOUR  optional, default 10. Caps how many new goals the public
//                       search can create per hour (each costs a full mapping).
//   SEARCHES_PER_HOUR   optional, default 60. Caps how many public searches per hour
//                       reach the model at all (rejections and duplicates cost a call too).
//   CONTACT_EMAIL       optional; OpenAlex answers faster with one.
//   OPENALEX_API_KEY    strongly recommended; free at openalex.org. Without it OpenAlex
//                       limits searches per day across everyone sharing the server's IP.
// SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are injected automatically.

import Anthropic from "npm:@anthropic-ai/sdk@1.3.0";
import { betaZodOutputFormat } from "npm:@anthropic-ai/sdk@1.3.0/helpers/beta/zod";
import { z } from "npm:zod@4.6.7";
import { extractText, getDocumentProxy } from "npm:unpdf@0.12.1";

declare const EdgeRuntime: { waitUntil(p: Promise<unknown>): void } | undefined;

const SB = Deno.env.get("SUPABASE_URL")!;
const SRK = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const ADMIN = Deno.env.get("ADMIN_TOKEN") ?? "";
const MODEL = Deno.env.get("PARALLAX_MODEL") ?? "claude-opus-5-5";
const PER_HOUR = Number(Deno.env.get("NEW_GOALS_PER_HOUR") ?? "10");
const SEARCHES_PER_HOUR = Number(Deno.env.get("SEARCHES_PER_HOUR") ?? "60");
const MAIL = Deno.env.get("CONTACT_EMAIL") ?? "";
const OA_KEY = Deno.env.get("OPENALEX_API_KEY") ?? "";
let oaLastError = "";

const claude = new Anthropic({ apiKey: Deno.env.get("ANTHROPIC_API_KEY") ?? "" });

const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type, x-parallax-admin",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};
const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { ...CORS, "Content-Type": "application/json" } });

// ---------------------------------------------------------------- database

// Cost log: every AI call's tokens and an estimated price go to ai_usage (see schema-usage.sql).
// List prices per million tokens; batches are half price on tokens; web search is $10 per 1,000.
const PRICE: Record<string, [number, number]> = { "claude-opus-5-5": [4, 20], "claude-sonnet-5-5": [2, 10], "claude-haiku-5-5": [0.1, 0.5], "claude-opus-5": [5, 25], "claude-opus-4-8": [5, 25], "claude-fable-5-1": [10, 50] };
// deno-lint-ignore no-explicit-any
function track<T>(job: string, batch = false, spend?: { usd: number }): (m: T) => T {
  return (m: T) => {
    // deno-lint-ignore no-explicit-any
    const msg = m as any, u = msg?.usage ?? {};
    const [pi, po] = PRICE[String(msg?.model ?? "").replace(/-\d{8}$/, "")] ?? PRICE["claude-opus-5-5"];
    const inp = u.input_tokens ?? 0, out = u.output_tokens ?? 0, cr = u.cache_read_input_tokens ?? 0, cw = u.cache_creation_input_tokens ?? 0;
    const searches = u.server_tool_use?.web_search_requests ?? 0;
    const tokens = (inp * pi + out * po + cr * pi * 0.1 + cw * pi * 1.25) / 1e6;
    const cost = tokens * (batch ? 0.5 : 1) + searches * 0.01;
    if (spend) spend.usd += cost;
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

async function getGoal(slug: string) {
  const rows = await db(`goals?slug=eq.${encodeURIComponent(slug)}&select=*`);
  return rows?.[0] ?? null;
}

async function saveGoal(slug: string, patch: Record<string, unknown>) {
  await db(`goals?slug=eq.${encodeURIComponent(slug)}`, {
    method: "PATCH",
    body: { ...patch, updated_at: new Date().toISOString() },
  });
}

// ---------------------------------------------------------------- archive

type Rec = {
  id: string; // short OpenAlex id, e.g. W2741809807
  title: string;
  year: number | null;
  cites: number;
  venue: string;
  url: string;
  first_author: string;
  abstract: string;
};

// ---------------------------------------------------------------- claim check
// A second reader compares each opening post with the abstracts it cites; anything they don't state
// is removed ("fixed") or the post is dropped. Same rule as pulse (added Dec 28 after the QA audit).
const CLAIM_MODEL = Deno.env.get("CLAIMCHECK_MODEL") ?? "claude-sonnet-5-5";
type Claim = { result: "ok" | "fixed" | "drop" | "unsure" | "error"; headline?: string | null; body?: string | null; note?: string | null };
type ClaimSource = { title: string; year?: number | null; venue?: string | null; first_author?: string | null; abstract: string };
const ClaimSchema = z.object({ result: z.enum(["ok", "fixed", "drop", "unsure"]), headline: z.string().nullable(), body: z.string().nullable(), note: z.string() });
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

async function claimCheck(headline: string, body: string, sources: ClaimSource[]): Promise<Claim> {
  const list = sources.map((x, i) => `[${i + 1}] (${x.year ?? "n.d."}; ${x.venue || "unknown venue"}; ${x.first_author || "unknown author"}) ${x.title}\n${x.abstract.slice(0, 3000)}`).join("\n\n");
  // Structured output and room to answer: an 800-token cap cut a third of the first audit's replies short.
  const m = await claude.beta.messages.stream({
    model: CLAIM_MODEL, max_tokens: 4000, output_config: { effort: "low", format: betaZodOutputFormat(ClaimSchema) },
    system: `You check one short post for Parallax, a public feed about scientific progress, against the sources it cites (each with its year, venue, first author, title and abstract). Rule: every specific fact in the post (a number, place, date, scale, comparison or named thing) must be stated in, or follow directly from, those sources; the year, venue, authors and title in each source's header count as stated.
Allow: fair paraphrase, rounding (2.59 as "about 2.6"), plain-language glosses of technical terms, and a second sentence that says in general terms why the result matters for the goal.
Flag only facts that are absent or contradicted, and scope errors: animals vs people, one site vs national, a model, design or calculation presented as a demonstration, association presented as cause, a comparison with no baseline, an overstated result.
result: "ok" if nothing needs changing; "fixed" if removing or narrowing parts makes it right (give the corrected headline, at most 12 words, and body, at most 2 short sentences; never add anything); "drop" if the main claim is absent or contradicted; "unsure" if an abstract stops mid-sentence and the claim could be in the missing part. note: one short sentence naming exactly what was wrong.`,
    messages: [{ role: "user", content: `SOURCES:\n${list}\n\nHEADLINE: ${headline}\nPOST: ${body}` }],
  // deno-lint-ignore no-explicit-any
  } as any).finalMessage().then(track("map-goal-check"));
  // deno-lint-ignore no-explicit-any
  const out = (m as any).parsed_output as z.infer<typeof ClaimSchema> | null;
  if (!out) return { result: "error", note: `check unreadable (${(m as { stop_reason?: string }).stop_reason ?? "no output"})` };
  return out;
}

function abstractFrom(inv: Record<string, number[]> | null | undefined): string {
  if (!inv) return "";
  const words: string[] = [];
  for (const [w, idx] of Object.entries(inv)) for (const i of idx) words[i] = w;
  return words.filter(Boolean).join(" ").slice(0, 700);
}

async function openAlex(q: string, opts: { per: number; from?: string; to?: string; cited?: boolean }): Promise<Rec[]> {
  const filters = ["has_abstract:true"];
  if (opts.from) filters.push(`from_publication_date:${opts.from}`);
  if (opts.to) filters.push(`to_publication_date:${opts.to}`);
  const params = new URLSearchParams({
    search: q,
    "per-page": String(opts.per),
    filter: filters.join(","),
    select: "id,doi,title,publication_year,cited_by_count,primary_location,authorships,abstract_inverted_index",
  });
  if (opts.cited) params.set("sort", "cited_by_count:desc");
  if (MAIL) params.set("mailto", MAIL);
  if (OA_KEY) params.set("api_key", OA_KEY);
  const ctl = new AbortController();
  const t = setTimeout(() => ctl.abort(), 15000);
  try {
    const r = await fetch(`https://api.openalex.org/works?${params}`, { signal: ctl.signal });
    if (!r.ok) {
      oaLastError = `OpenAlex answered ${r.status}${r.status === 429 ? " (daily search budget used up; set OPENALEX_API_KEY)" : ""}`;
      return [];
    }
    const data = await r.json();
    // deno-lint-ignore no-explicit-any
    return (data.results ?? []).map((w: any): Rec => ({
      id: String(w.id ?? "").split("/").pop() ?? "",
      title: String(w.title ?? "").slice(0, 300),
      year: w.publication_year ?? null,
      cites: w.cited_by_count ?? 0,
      venue: w.primary_location?.source?.display_name ?? "",
      url: w.doi ?? w.primary_location?.landing_page_url ?? String(w.id ?? ""),
      first_author: w.authorships?.[0]?.author?.display_name ?? "",
      abstract: abstractFrom(w.abstract_inverted_index),
    })).filter((x: Rec) => x.id && x.title);
  } catch {
    return [];
  } finally {
    clearTimeout(t);
  }
}

// Run async jobs with a fixed number in flight, so OpenAlex is not flooded.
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

const yearsAgo = (n: number) => `${new Date().getUTCFullYear() - n}-01-01`;

// ---------------------------------------------------------------- model

class Refused extends Error {}

// One structured call to Claude. Fallbacks are on: if the model declines, the
// API re-runs the request on Anthropic's recommended fallback model. It streams
// so the generous output cap (thinking counts toward it) never times out.
async function ask<T extends z.ZodType>(
  schema: T,
  system: string,
  user: string,
  effort: "low" | "medium" | "high",
  tries = 2,
): Promise<z.infer<T>> {
  let msg;
  try {
    msg = await claude.beta.messages.stream({
      model: MODEL,
      max_tokens: 64000,
      betas: ["server-side-fallback-2026-07-01"],
      fallbacks: "default",
      output_config: { effort, format: betaZodOutputFormat(schema) },
      system,
      messages: [{ role: "user", content: user }],
    }).finalMessage().then(track("map-goal"));
  } catch (e) {
    // A garbled reply or a dropped connection happens now and then: one more try before the goal
    // is marked failed (which would leave it waiting hours for the next retry).
    if (tries > 1 && !(e instanceof Anthropic.APIError && e.status && e.status < 500 && e.status !== 429)) return ask(schema, system, user, effort, tries - 1);
    throw e;
  }
  if (msg.stop_reason === "refusal") throw new Refused(msg.stop_details?.explanation ?? "declined");
  if (msg.stop_reason === "max_tokens") throw new Error("model output was cut off");
  if (msg.parsed_output == null) {
    if (tries > 1) return ask(schema, system, user, effort, tries - 1);
    throw new Error("model returned no structured output");
  }
  return msg.parsed_output as z.infer<T>;
}

const VOICE = `You work for Parallax, a public feed of human progress. People follow goals
(like @Mars or @Fusion) the way they follow accounts. Write plainly for a curious
non-expert: short sentences, concrete nouns, no hype, no jargon without a gloss.
Never invent facts, numbers, papers, people or dates. When the evidence is thin, say so.`;

// ---- stage: tree

const TreeSchema = z.object({
  verdict: z.enum(["accept", "duplicate", "reject"]),
  duplicate_slug: z.string().nullable(),
  reject_reason: z.string().nullable(),
  name: z.string(),
  handle: z.string(),
  slug: z.string(),
  summary: z.string(),
  branches: z.array(z.object({
    title: z.string(),
    why: z.string(),
    leaves: z.array(z.object({
      title: z.string(),
      why: z.string(),
      query: z.string(),
    })),
  })),
});
type Tree = z.infer<typeof TreeSchema>;

async function draftTree(query: string, existing: { slug: string; name: string }[]): Promise<Tree> {
  const list = existing.map((g) => `${g.slug}: ${g.name}`).join("\n") || "(none yet)";
  return await ask(
    TreeSchema,
    VOICE,
    `Someone searched Parallax for: "${query}"

Existing goal accounts (slug: name):
${list}

1. Decide the verdict.
   - "duplicate" if an existing goal already means the same thing; put its slug in duplicate_slug.
   - "reject" if this is not a goal humanity could work toward through science, technology,
     medicine or engineering (for example a person, a product question, a joke, or anything
     whose aim is to harm people). Give a one-sentence reject_reason. Broad, ambitious and
     speculative goals are welcome; do not reject them for being hard.
   - otherwise "accept".
2. For accept, name the goal account:
   - name: the goal as a short outcome, e.g. "Humans living on Mars", "A cure for Alzheimer's"
   - handle: CamelCase, no @, at most 20 characters, e.g. "Mars", "EndAlzheimers"
   - slug: lowercase-with-dashes, e.g. "mars", "end-alzheimers"
   - summary: one sentence on what reaching it would mean.
3. For accept, break the goal into the tree of what has to be true for it to happen:
   4 to 6 branches, each with 3 to 5 leaves. A leaf is one concrete problem that can be
   judged solved or not (e.g. "Shield crews from deep-space radiation on a 9-month transit"),
   never a vague theme. Cover the whole goal: science, engineering, medicine, cost, and
   human factors where they matter. For each leaf give "why" (one sentence on why the goal
   needs it) and "query": 3 to 8 plain English search words that would find research
   papers about exactly that problem in a scholarly index.
For duplicate or reject, fill the other fields with empty strings and an empty branches list.`,
    "medium",
  );
}

// ---- stage: assess

const AssessSchema = z.object({
  leaves: z.array(z.object({
    key: z.string(),
    status: z.enum(["solved", "in_progress", "blocked", "open"]),
    blocker_kind: z.enum(["knowledge", "materials", "instruments", "funding", "attention", "none"]),
    blocker: z.string(),
    evidence_ids: z.array(z.string()),
  })),
});

function recLine(r: Rec) {
  return `[${r.id}] ${r.title} (${r.year ?? "n.d."}; ${r.first_author || "unknown author"}; ${r.venue || "unknown venue"}; cited ${r.cites}) ${r.abstract}`;
}

// ---- stage: synthesize

const SynthSchema = z.object({
  bottleneck_key: z.string(),
  bottleneck_why: z.string(),
  horizon_low: z.number(),
  horizon_high: z.number(),
  horizon_note: z.string(),
  posts: z.array(z.object({
    kind: z.enum(["bottleneck", "advance", "setback", "forgotten"]),
    node_key: z.string(),
    headline: z.string(),
    body: z.string(),
    source_ids: z.array(z.string()),
  })),
});

// ---------------------------------------------------------------- stages

type Leaf = {
  key: string;
  parent: string;
  title: string;
  why: string;
  query: string;
  status?: string;
  blocker_kind?: string;
  blocker?: string;
  evidence_ids?: string[];
};
type Work = {
  branches: { key: string; title: string; why: string }[];
  leaves: Leaf[];
  records?: Record<string, Rec>; // by id
  byLeaf?: Record<string, string[]>; // leaf key -> record ids
};

// Distinct first authors among a set of records: the code half of the parallax test.
function independentCount(ids: string[], recs: Record<string, Rec>) {
  const authors = new Set(ids.map((id) => recs[id]?.first_author?.toLowerCase().trim()).filter(Boolean));
  return authors.size;
}

async function stageEvidence(slug: string, work: Work) {
  const records: Record<string, Rec> = {};
  const byLeaf: Record<string, string[]> = {};
  const jobs = work.leaves.flatMap((l) => [
    { leaf: l.key, q: l.query, opts: { per: 6 } },
    { leaf: l.key, q: l.query, opts: { per: 4, from: yearsAgo(3) } },
    { leaf: l.key, q: l.query, opts: { per: 3, to: yearsAgo(20), cited: true } },
  ]);
  const results = await pool(jobs, 6, (j) => openAlex(j.q, j.opts));
  jobs.forEach((j, i) => {
    for (const r of results[i]) {
      records[r.id] = r;
      (byLeaf[j.leaf] ??= []);
      if (!byLeaf[j.leaf].includes(r.id)) byLeaf[j.leaf].push(r.id);
    }
  });
  if (Object.keys(records).length === 0) throw new Error(oaLastError || "OpenAlex returned nothing for any part of the tree");
  await saveGoal(slug, { stage: "assess", work: { ...work, records, byLeaf } });
}

async function stageAssess(slug: string, name: string, work: Work) {
  const recs = work.records ?? {};
  const byLeaf = work.byLeaf ?? {};
  const assessed = await Promise.all(work.branches.map(async (b) => {
    const leaves = work.leaves.filter((l) => l.parent === b.key);
    const blocks = leaves.map((l) => {
      const ids = byLeaf[l.key] ?? [];
      return `LEAF ${l.key}: ${l.title}\nWhy it matters: ${l.why}\nRecords found for it:\n${
        ids.map((id) => recs[id]).filter(Boolean).map(recLine).join("\n") || "(none found)"
      }`;
    }).join("\n\n");
    const out = await ask(
      AssessSchema,
      VOICE,
      `Goal: ${name}
Branch ${b.key}: ${b.title}

Judge where each leaf below stands today, using the records listed under it and your own
knowledge of the field. Records are search results: some will be off-topic; ignore those.

For each leaf return:
- status: "solved" (done and demonstrated, not just proposed), "in_progress" (being actively
  worked on with real results), "blocked" (cannot move until something specific changes),
  or "open" (little real work yet).
- blocker_kind: what holds it back - "knowledge" (we do not know how), "materials" (we cannot
  make what it needs), "instruments" (we cannot measure or build the tool), "funding",
  "attention" (it could be done but few are working on it), or "none" if solved.
- blocker: one or two plain sentences on exactly what stands in the way, or what was done if solved.
  Describe the state of the world, not this search: never mention "records", "search results",
  or what was or was not found in the list.
- evidence_ids: the ids of the records (from the list under that leaf) that support your
  judgement, most relevant first. Only ids that appear in the list. Can be empty.

A leaf may only be "solved" if at least two records from different research groups support it.

${blocks}`,
      "medium",
    );
    return out.leaves;
  }));
  const verdicts = new Map(assessed.flat().map((x) => [x.key, x]));
  const leaves = work.leaves.map((l) => {
    const v = verdicts.get(l.key);
    if (!v) return { ...l, status: "open", blocker_kind: "knowledge", blocker: "Not yet assessed.", evidence_ids: [] };
    const allowed = new Set(byLeaf[l.key] ?? []);
    const ids = v.evidence_ids.filter((id) => allowed.has(id));
    let status: string = v.status;
    // Parallax rule: "solved" needs two independent sources.
    if (status === "solved" && independentCount(ids, recs) < 2) status = "in_progress";
    return { ...l, status, blocker_kind: v.blocker_kind, blocker: v.blocker, evidence_ids: ids };
  });
  await saveGoal(slug, { stage: "synthesize", work: { ...work, leaves } });
}

async function stageSynthesize(slug: string, goal: { id: number; name: string; handle: string }, work: Work) {
  const recs = work.records ?? {};
  const treeText = work.branches.map((b) =>
    `${b.key} ${b.title}\n` + work.leaves.filter((l) => l.parent === b.key).map((l) =>
      `  ${l.key} [${l.status}; ${l.blocker_kind}] ${l.title} - ${l.blocker} evidence: ${(l.evidence_ids ?? []).join(", ") || "none"}`
    ).join("\n")
  ).join("\n");
  const cited = [...new Set(work.leaves.flatMap((l) => l.evidence_ids ?? []))].map((id) => recs[id]).filter(Boolean);

  const out = await ask(
    SynthSchema,
    VOICE,
    `Goal: ${goal.name} (@${goal.handle})
Today: ${new Date().toISOString().slice(0, 10)}

The goal's tree, each leaf with its status, what blocks it, and its evidence ids:
${treeText}

The evidence records:
${cited.map(recLine).join("\n")}

1. bottleneck_key: the leaf key whose being unsolved holds back the most of this goal. Prefer a
   blocked leaf that other leaves depend on. bottleneck_why: two plain sentences on why.
2. horizon_low / horizon_high: an honest range, in whole years from today, for when this goal
   could plausibly be reached at the current pace of work. Wide ranges are fine.
   horizon_note: one sentence on what the range assumes.
3. posts: 3 or 4 opening posts for the goal's feed, each about one leaf (node_key):
   - exactly one "bottleneck" post about the bottleneck leaf,
   - "advance" posts for real recent progress (records from the last few years),
   - a "setback" post if the evidence shows something that failed or got harder,
   - a "forgotten" post if an older record holds an idea that looks overlooked today.
   headline: at most 12 words, a striking fact that makes someone stop scrolling, never clickbait or
   exaggeration. body: at most 2 short sentences (under 45 words) a teenager could follow, the second
   saying why it matters for the goal. source_ids: the ids of the records
   the post rests on (at least one, from the list above). Do not state anything the records
   and the tree do not support: no background from memory (history, other programmes, dates,
   prices, countries), and keep each record's scope (mice are not people, one site is not a
   country, a design or calculation is not a demonstration, a comparison names its baseline).`,
    "high",
  );

  const leafKeys = new Set(work.leaves.map((l) => l.key));
  const bottleneck = leafKeys.has(out.bottleneck_key)
    ? out.bottleneck_key
    : (work.leaves.find((l) => l.status === "blocked") ?? work.leaves[0]).key;
  const score = (s?: string) => (s === "solved" ? 1 : s === "in_progress" ? 0.5 : 0);
  const progress = work.leaves.reduce((a, l) => a + score(l.status), 0) / Math.max(1, work.leaves.length);
  const pub = (id: string) => {
    const r = recs[id];
    return r ? { title: r.title, url: r.url, year: r.year, venue: r.venue, first_author: r.first_author, id: r.id } : null;
  };

  // Nodes: branches carry no status of their own; the site derives it from their leaves.
  await db(`nodes?goal_id=eq.${goal.id}`, { method: "DELETE" });
  const nodeRows = [
    // Every row in one insert must carry the same keys, so branches spell out the leaf fields too.
    ...work.branches.map((b, i) => ({
      goal_id: goal.id, key: b.key, parent_key: null, position: i, title: b.title, why: b.why,
      status: null, blocker_kind: null, blocker: null, query: null, evidence: [], independent_sources: 0,
    })),
    ...work.leaves.map((l, i) => {
      const ev = (l.evidence_ids ?? []).map(pub).filter(Boolean);
      return {
        goal_id: goal.id, key: l.key, parent_key: l.parent, position: i, title: l.title, why: l.why,
        status: l.status, blocker_kind: l.blocker_kind, blocker: l.blocker, query: l.query,
        evidence: ev, independent_sources: independentCount(l.evidence_ids ?? [], recs),
      };
    }),
  ];
  await db("nodes", { method: "POST", body: nodeRows, prefer: "return=minimal" });

  const bn = work.leaves.find((l) => l.key === bottleneck)!;
  const solved = work.leaves.filter((l) => l.status === "solved").length;
  const posts = [
    {
      goal_id: goal.id, node_key: null, kind: "mapped",
      headline: `@${goal.handle} is now on Parallax`,
      body: `Parallax mapped ${work.leaves.length} problems across ${work.branches.length} branches that stand between us and this goal. ` +
        `${solved} ${solved === 1 ? "is" : "are"} solved. The biggest bottleneck: ${bn.title.charAt(0).toLowerCase() + bn.title.slice(1)}.`,
      sources: [], independent_sources: 0,
    },
    ...(await Promise.all(out.posts.map(async (p) => {
      const ids = p.source_ids.filter((id) => recs[id]);
      // Nothing reaches the feed that its abstracts don't say (claimCheck, added Dec 28).
      if (ids.length) {
        const full = await fullAbstracts(ids).catch(() => new Map<string, string>());
        const cc = await claimCheck(p.headline, p.body, ids.map((id) => ({ ...recs[id], abstract: full.get(id) ?? recs[id].abstract }))).catch(() => ({ result: "error" }) as Claim);
        if (cc.result !== "ok" && cc.result !== "fixed") return null; // strict for new posts

        if (cc.result === "fixed" && cc.headline && cc.body) { p.headline = cc.headline.slice(0, 160); p.body = cc.body.slice(0, 400); }
      }
      return {
        goal_id: goal.id,
        node_key: leafKeys.has(p.node_key) ? p.node_key : null,
        kind: p.kind,
        headline: p.headline,
        body: p.body,
        sources: ids.map(pub).filter(Boolean),
        independent_sources: independentCount(ids, recs),
      };
    }))).filter((p) => p && p.sources.length > 0), // every post must cite a real record
  ];
  const fields = {
    progress, bottleneck_key: bottleneck,
    horizon_low: Math.max(0, Math.round(Math.min(out.horizon_low, out.horizon_high))),
    horizon_high: Math.max(0, Math.round(Math.max(out.horizon_low, out.horizon_high))),
    horizon_note: out.horizon_note,
  };
  // Legacy goals (already public) publish as before; drafts keep their posts for approval.
  if ((goal as { review?: string }).review === "approved") {
    await db("posts", { method: "POST", body: posts, prefer: "return=minimal" });
    const now = new Date().toISOString();
    await saveGoal(slug, { status: "ready", stage: "done", work: null, error: null, ...fields, mapped_at: now, pulsed_at: now });
    return;
  }
  await saveGoal(slug, { stage: "kit", work: { posts }, ...fields });
}

// ---- stage: kit (the new goal kit, docs/briefing/README.md: same method as the 26)
// Two research calls in parallel (Claude with web search): card 2 + the why line, and
// card 5. Then this code fetches every link itself and keeps an item only if the page (or the copy
// Claude fetched) really shows its number or name. Nothing unsourced survives.

const KIT_MODEL = Deno.env.get("KIT_MODEL") ?? MODEL;
const KitWhy = z.object({
  dream: z.string(),
  card: z.object({ value: z.string(), label: z.string(), source: z.string(), url: z.string() }).nullable(),
  why: z.object({ today: z.string(), source: z.string(), url: z.string(), changes: z.array(z.string()) }).nullable(),
  note: z.string(),
});
const KitEfforts = z.object({
  items: z.array(z.object({ name: z.string(), what: z.string(), url: z.string(), basis: z.string() })),
  note: z.string(),
});
type Check = { url: string; for: string; ok: boolean; how: string; status?: number };

const KIT_RULES = `Rules (the same as for Parallax's 26 hand-checked goals):
- Primary sources only: the agency, journal, trial registry, programme or organisation itself (WHO, NASA, a
  paper's journal page, a funder's announcement). No news aggregators, blogs or Wikipedia.
- Use web_search and cite pages from its results, with URLs exactly as they appear there. You cannot open pages
  yourself: Parallax's code fetches every cited page and drops any item whose number or name is not on it, so
  cite the page that states the fact (the agency's or journal's own page), not a page that only mentions it.
  Prefer an HTML page to a PDF or slide deck when both state the fact.
- Every number must appear on the cited page. Keep its qualifiers: "estimate", the year, "up to", the place.
- Never invent anything. If you cannot find a sourced fact, return null or an empty list and say why in note.
- Plain words for a curious non-expert. No hype.
Reply with only one JSON object, no other text.`;

// The kit's spending cap per goal (Manager, Dec 26: $1 at most). Checked after every model turn; the
// limits on searches and fetched pages keep one turn well under it.
const KIT_CAP_USD = Number(Deno.env.get("KIT_CAP_USD") ?? "1");
class OverCap extends Error {}

async function research<T extends z.ZodType>(schema: T, prompt: string, spend: { usd: number }): Promise<{ out: z.infer<T> | null; fetched: Map<string, string>; error?: string }> {
  const fetched = new Map<string, string>(); // url -> text the model fetched
  const toolErrors: string[] = [];
  // deno-lint-ignore no-explicit-any
  const messages: any[] = [{ role: "user", content: prompt }];
  let text = "";
  // One research call may run at most 120 s in all, so the edge function is never killed mid-run (a killed
  // run saves nothing and is retried every 10 minutes, spending without a trace in ai_usage).
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), 120_000);
  // deno-lint-ignore no-explicit-any
  let live: any = null; // the call in flight, so a failed or stopped call still logs what it used
  try {
    for (let turn = 0; turn < 3; turn++) {
      const st = claude.beta.messages.stream({
        model: KIT_MODEL, max_tokens: 32000,
        betas: ["server-side-fallback-2026-07-01"], fallbacks: "default",
        output_config: { effort: "medium" },
        // Each search step re-reads the whole conversation so far: cache it (reads cost 10%).
        cache_control: { type: "ephemeral" },
        tools: [
          // Search only (Dec 27). The model's own web_fetch was refused (url_not_in_prior_context) with the
          // dynamic-filtering tools and made runs too slow with the basic ones; this code fetches and
          // checks every cited page itself instead (stageKit), which is faster and cheaper.
          { type: "web_search_20250305", name: "web_search", max_uses: 5 }, // $0.01 each
        ],
        system: VOICE,
        messages,
      // deno-lint-ignore no-explicit-any
      } as any, { signal: ctl.signal });
      live = st;
      const m = await st.finalMessage().then(track("goal-kit", false, spend));
      live = null;
      if (spend.usd > KIT_CAP_USD) throw new OverCap(`kit stopped at $${spend.usd.toFixed(2)}, over its $${KIT_CAP_USD} cap`);
      // deno-lint-ignore no-explicit-any
      for (const c of m.content as any[]) {
        if ((c.type === "web_fetch_tool_result" || c.type === "web_search_tool_result") && c.content?.error_code) toolErrors.push(`${c.type.split("_")[1]}: ${c.content.error_code}`);
        if (c.type === "web_fetch_tool_result" && c.content?.type === "web_fetch_result") {
          const d = c.content.content?.source;
          fetched.set(String(c.content.url), typeof d?.data === "string" ? d.data : JSON.stringify(c.content.content ?? ""));
        }
      }
      // deno-lint-ignore no-explicit-any
      text = (m.content as any[]).filter((c) => c.type === "text").map((c) => c.text).join("");
      if (m.stop_reason === "refusal") return { out: null, fetched, error: "declined" };
      if (m.stop_reason !== "pause_turn") break;
      messages.push({ role: "assistant", content: m.content });
    }
    clearTimeout(timer);
    const j = JSON.parse(text.slice(text.indexOf("{"), text.lastIndexOf("}") + 1));
    const p = schema.safeParse(j);
    const errs = toolErrors.length ? ` [tool errors: ${[...new Set(toolErrors)].join(", ")}]` : "";
    // deno-lint-ignore no-explicit-any
    if (p.success && errs && typeof (p.data as any).note === "string") (p.data as any).note += errs;
    return p.success ? { out: p.data, fetched } : { out: null, fetched, error: `unreadable reply${errs}` };
  } catch (e) {
    if (e instanceof OverCap) throw e;
    clearTimeout(timer);
    // Log what a failed or stopped call used so far (the partial message's usage), so no spend goes unseen.
    // deno-lint-ignore no-explicit-any
    try { const part = live?.currentMessage; if (part?.usage) track("goal-kit-partial", false, spend)(part as any); } catch { /* no snapshot */ }
    if (ctl.signal.aborted) return { out: null, fetched, error: "research took over 120 s and was stopped" };
    return { out: null, fetched, error: e instanceof Error ? e.message.slice(0, 200) : String(e) };
  }
}

const flat = (t: string) => t.replace(/<script[\s\S]*?<\/script>|<style[\s\S]*?<\/style>/gi, " ").replace(/<[^>]+>/g, " ")
  .replace(/&nbsp;|&#160;|\u00a0|\u202f|\u2009/g, " ").replace(/&amp;/g, "&").replace(/\s+/g, " ").toLowerCase();
// Numbers in a claim ("634,000", "1.13 million", "41.0") as digit strings with separators removed.
const numbersIn = (s: string) => [...s.matchAll(/\d[\d,.\u202f\u00a0]*\d|\d/g)].map((m) => m[0].replace(/[,\u202f\u00a0]/g, "").replace(/\.$/, "")).filter((n) => n.replace(/\D/g, "").length >= 1 && !/^(19|20)\d\d$/.test(n));
// Whole numbers only: "2" is not found in "200", nor "4.7" in "34.7".
const hasNumber = (page: string, n: string) => new RegExp(`(?<![\\d.])${n.replace(/\./g, "\\.")}(?![\\d]|\\.\\d)`).test(page.replace(/(\d)[, \u202f\u00a0](?=\d{3}\b)/g, "$1"));
const STOPW = new Set(["the", "and", "for", "with", "from", "into", "project", "programme", "program", "initiative", "trial", "study"]);
const nameWords = (s: string) => s.toLowerCase().split(/[^a-z0-9]+/).filter((w) => w.length >= 4 && !STOPW.has(w));

// Our own fetch of a cited page, plus the copy Claude fetched (some sites send robots a challenge
// page or a 403). An item passes if its number or name is on either; `how` says which.
type Page = { ours: string; copy: string; status?: number };
async function pageText(url: string, fetched: Map<string, string>): Promise<Page> {
  let status: number | undefined, ours = "";
  try {
    const ctl = new AbortController();
    const t = setTimeout(() => ctl.abort(), 12000);
    const r = await fetch(url, { redirect: "follow", signal: ctl.signal, headers: { "User-Agent": "Mozilla/5.0 (compatible; ParallaxLinkCheck/1.0)", Accept: "text/html,application/pdf,*/*" } });
    clearTimeout(t);
    status = r.status;
    const type = r.headers.get("content-type") ?? "";
    if (r.ok && (type.includes("pdf") || /\.pdf($|\?)/i.test(url))) {
      // PDFs (agency reports, meeting slides): read their text, up to 20 MB and the first 80 pages.
      const buf = new Uint8Array(await r.arrayBuffer());
      if (buf.length <= 20_000_000) {
        const pdf = await getDocumentProxy(buf);
        if (pdf.numPages <= 80) ours = flat(String((await extractText(pdf, { mergePages: true })).text));
      }
    } else if (r.ok) ours = flat((await r.text()).slice(0, 3_000_000));
  } catch { /* unreachable from here */ }
  const copy = fetched.get(url) ?? [...fetched].find(([u]) => u.replace(/\/$/, "") === url.replace(/\/$/, ""))?.[1] ?? "";
  return { ours, copy: copy ? flat(copy) : "", status };
}
function verify(p: Page, pass: (text: string) => boolean, what: string): { ok: boolean; how: string } {
  if (p.ours && pass(p.ours)) return { ok: true, how: "fetched and confirmed" };
  if (p.copy && pass(p.copy)) return { ok: true, how: `confirmed in the page Claude read${p.status && p.status !== 200 ? ` (our check got HTTP ${p.status})` : p.ours ? " (our copy was incomplete)" : ""}` };
  return { ok: false, how: !p.ours && !p.copy ? (p.status === 200 ? "the page answered but its text could not be read" : `page not reachable${p.status ? ` (HTTP ${p.status})` : ""}`) : `${what} not found on the page` };
}

async function stageKit(slug: string, goal: { id: number; name: string; summary: string; bottleneck_key: string | null }, work: Work & { posts?: unknown[]; kit_attempts?: number }) {
  // At most one restart: a run that was killed (edge time limit) never saved, and pulse restarts goals stuck at
  // "mapping" every 10 minutes. The third start gives up and sends the goal to review with the kit marked failed.
  const attempts = (work.kit_attempts ?? 0) + 1;
  if (attempts > 2) {
    await saveGoal(slug, { status: "review", stage: "done", error: "kit: stopped twice before finishing", kit: { error: "The kit could not finish (stopped twice). Re-run it after a fix.", checks: [] }, work: { ...work, kit_attempts: 0 } });
    notifyOwner(slug);
    return;
  }
  work = { ...work, kit_attempts: attempts };
  await saveGoal(slug, { work });
  const [bn] = await db(`nodes?goal_id=eq.${goal.id}&key=eq.${encodeURIComponent(goal.bottleneck_key ?? "")}&select=key,title,why,blocker`);
  const examples = `Examples of finished, approved entries:
dream: "No one anywhere catches or dies of malaria."
card: {"value":"634,000","label":"people killed by malaria in 2025, WHO estimate","source":"WHO, Malaria fact sheet","url":"https://www.who.int/news-room/fact-sheets/detail/malaria"}
why: {"today":"Malaria killed an estimated 634,000 people in 2025, most of them children under five in Africa. Cases are rising again where funding has fallen.","source":"WHO, Malaria fact sheet (2025 data)","changes":["Hundreds of thousands of children's lives saved every year","Fewer sick days, more school and work","Money freed from nets and drugs for other needs"]}
effort: {"name":"NASA NIAC CREW HaT magnetic shield","what":"Deployable superconducting magnetic shield concept to deflect cosmic rays away from crew habitats.","url":"https://www.nasa.gov/general/crew-hat-cosmic-radiation-extended-warding-using-the-halbach-torus"}`;
  const today = new Date().toISOString().slice(0, 10);
  const spend = { usd: 0 };
  const [A, B] = await Promise.all([
    research(KitWhy, `Goal on Parallax: ${goal.name}. ${goal.summary}
Today is ${today}.

Write three things for this goal, from primary sources you find with web search:
1. dream: one short sentence, the goal fully reached (no number needed).
2. card: ONE big number showing why the goal matters today (people affected or killed, cost, scale), with
   value (short, e.g. "634,000", "1 in 8", "$1.2T"), label (what it counts, with year and qualifier, under 14 words),
   source (publisher, page title) and url. Prefer the latest edition of the source.
3. why: "today": two sentences on the stakes today, every number in them on the same page as url;
   "source": publisher, page title (data year); "url"; "changes": exactly 3 short lines (under 9 words each)
   on what solving it would change, no numbers.
note: one sentence on what you checked or could not find.

${examples}

${KIT_RULES}
JSON shape: {"dream": "...", "card": {...} | null, "why": {...} | null, "note": "..."}`, spend),
    bn ? research(KitEfforts, `Goal on Parallax: ${goal.name}.
Its biggest bottleneck (the problem everything else waits on): "${bn.title}". ${bn.blocker ?? ""}
Today is ${today}.

Find 2 or 3 named, current efforts aimed at EXACTLY this bottleneck (not the goal in general): a funded
mission, programme, trial, grant or company product. For each: name, what (one sentence under 22 words: what it
does and its stage, keeping qualifiers such as "concept study", "Phase 2", "in mice", "company-reported"),
url (the programme's or funder's own page, or the paper/trial registry entry), basis (the exact words on that page
that show it targets this problem). If nothing sourced targets this exact problem, return an empty list:
Parallax then shows "No funded effort targets this yet".

${examples}

${KIT_RULES}
JSON shape: {"items": [{"name": "...", "what": "...", "url": "...", "basis": "..."}], "note": "..."}`, spend) : Promise.resolve({ out: { items: [], note: "no bottleneck" }, fetched: new Map<string, string>() }),
  ]);

  // Check every link ourselves.
  const fetched = new Map([...A.fetched, ...B.fetched]);
  const checks: Check[] = [];
  const page = new Map<string, Page>();
  const get = async (u: string) => { if (!page.has(u)) page.set(u, await pageText(u, fetched)); return page.get(u)!; };
  const okUrl = (u: string) => /^https:\/\/[^\s]+$/.test(u);

  // Fetch every cited page at once (each fetch has its own 12 s timeout), then check them in order.
  const cited = [A.out?.card?.url, A.out?.why?.url, ...(B.out?.items ?? []).slice(0, 3).map((x) => x.url)].filter((u): u is string => !!u && okUrl(u));
  await Promise.all([...new Set(cited)].map((u) => get(u)));
  let card = A.out?.card ?? null;
  if (card) {
    const p: Page = okUrl(card.url) ? await get(card.url) : { ours: "", copy: "" };
    const nums = numbersIn(card.value);
    const { ok, how } = verify(p, (t) => nums.length > 0 && nums.every((n) => hasNumber(t, n)), `the number ${card.value}`);
    checks.push({ url: card.url, for: "card 2", ok, how, status: p.status });
    if (!ok) card = null;
  }
  let why = A.out?.why ?? null;
  if (why) {
    const p: Page = okUrl(why.url) ? await get(why.url) : { ours: "", copy: "" };
    const nums = numbersIn(why.today);
    const { ok, how } = verify(p, (t) => nums.every((n) => hasNumber(t, n)), `a number in the line (${nums.join(", ")})`);
    checks.push({ url: why.url, for: "why", ok, how, status: p.status });
    if (!ok) why = null;
    else why = { ...why, changes: why.changes.slice(0, 3) };
  }
  const items: { name: string; what: string; url: string }[] = [];
  for (const x of (B.out?.items ?? []).slice(0, 3)) {
    const p: Page = okUrl(x.url) ? await get(x.url) : { ours: "", copy: "" };
    const words = nameWords(x.name);
    const { ok, how } = verify(p, (t) => words.length > 0 && words.filter((w) => t.includes(w)).length >= Math.min(2, words.length) && numbersIn(x.what).every((n) => hasNumber(t, n)), "its name or figures");
    checks.push({ url: x.url, for: `card 5: ${x.name}`, ok, how, status: p.status });
    if (ok) items.push({ name: x.name, what: x.what, url: x.url });
  }

  const kit = {
    drafted_at: new Date().toISOString(),
    why,
    briefing: {
      dream: A.out?.dream ?? null,
      why: card,
      efforts: bn ? { node_key: bn.key, items } : null,
    },
    checks,
    cost_usd: Number(spend.usd.toFixed(3)),
    notes: { card_why: A.out?.note ?? A.error ?? null, efforts: B.out?.note ?? (B as { error?: string }).error ?? null },
  };
  await saveGoal(slug, { status: "review", stage: "done", error: null, kit, work: { ...work, kit_attempts: 0 } });
  notifyOwner(slug);
}

// Tell the owner a draft is ready (the goal-review function sends the review email).
function notifyOwner(slug: string) {
  const call = fetch(`${SB}/functions/v1/goal-review`, {
    method: "POST", headers: { Authorization: `Bearer ${SRK}`, "Content-Type": "application/json", "x-parallax-admin": ADMIN },
    body: JSON.stringify({ action: "notify", slug }),
  }).catch(() => {});
  if (typeof EdgeRuntime !== "undefined") EdgeRuntime.waitUntil(call);
}

async function runStage(slug: string) {
  const g = await getGoal(slug);
  if (!g || g.status !== "mapping") return;
  try {
    const work = g.work as Work;
    if (g.stage === "evidence") await stageEvidence(slug, work);
    else if (g.stage === "assess") await stageAssess(slug, g.name, work);
    else if (g.stage === "synthesize") await stageSynthesize(slug, g, work);
    else if (g.stage === "kit") { await stageKit(slug, g, work); return; }
    else return;
  } catch (e) {
    const error = `${g.stage}: ${e instanceof Error ? e.message : String(e)}`.slice(0, 500);
    // The map is done; a kit that fails still goes to the owner, marked as failed, rather than stalling.
    if (g.stage === "kit") await saveGoal(slug, { status: "review", stage: "done", error, kit: { error, checks: [] }, work: { ...(g.work ?? {}), kit_attempts: 0 } }).then(() => notifyOwner(slug));
    else await saveGoal(slug, { status: "failed", error });
    return;
  }
  chain(slug);
}

// Start the next stage in a fresh invocation, after this one has answered.
function chain(slug: string) {
  const call = fetch(`${SB}/functions/v1/map-goal`, {
    method: "POST",
    headers: { Authorization: `Bearer ${SRK}`, "Content-Type": "application/json", "x-parallax-admin": ADMIN },
    body: JSON.stringify({ continue: slug }),
  }).catch(() => {});
  if (typeof EdgeRuntime !== "undefined") EdgeRuntime.waitUntil(call);
}

// ---------------------------------------------------------------- handler

const cleanSlug = (s: string) =>
  s.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 60);
const cleanHandle = (s: string) => s.replace(/[^A-Za-z0-9]/g, "").slice(0, 20);

async function handle(req: Request): Promise<Response> {
  if (req.method === "OPTIONS") return new Response("ok", { headers: CORS });
  if (req.method !== "POST") return json({ error: "POST only" }, 405);
  const admin = ADMIN !== "" && req.headers.get("x-parallax-admin") === ADMIN;
  // deno-lint-ignore no-explicit-any
  let body: any;
  try {
    body = await req.json();
  } catch {
    return json({ error: "body must be JSON" }, 400);
  }

  // Continue a goal that is already mapping (stage chain, pulse, or a manual retry).
  if (typeof body.continue === "string") {
    if (!admin) return json({ error: "not allowed" }, 403);
    const g = await getGoal(body.continue);
    if (!g) return json({ error: "no such goal" }, 404);
    if (g.status === "failed" && body.retry) {
      await saveGoal(g.slug, { status: "mapping", error: null });
    }
    const p = runStage(g.slug);
    if (typeof EdgeRuntime !== "undefined") EdgeRuntime.waitUntil(p);
    else await p;
    return json({ slug: g.slug, stage: g.stage });
  }

  const query = String(body.query ?? "").trim().replace(/\s+/g, " ");
  if (query.length < 3 || query.length > 160) return json({ error: "Type a goal between 3 and 160 characters." }, 400);

  if (!admin) {
    const since = new Date(Date.now() - 3600_000).toISOString();
    const [recent, searches] = await Promise.all([
      db(`goals?created_at=gte.${since}&select=id`),
      db(`map_requests?created_at=gte.${since}&select=id`),
    ]);
    if ((recent?.length ?? 0) >= PER_HOUR || (searches?.length ?? 0) >= SEARCHES_PER_HOUR) {
      return json({ error: "Parallax is mapping a lot of new goals right now. Try again within the hour." }, 429);
    }
    await db("map_requests", { method: "POST", body: { query }, prefer: "return=minimal" });
  }

  // Public goals and drafts still waiting for review (a suggestion matching a draft joins that draft).
  const existing: { slug: string; name: string; review: string }[] = await db("goals?review=neq.rejected&select=slug,name,review&order=id.asc&limit=2000");
  let tree: Tree;
  try {
    tree = await draftTree(query, existing);
  } catch (e) {
    if (e instanceof Refused) return json({ rejected: "Parallax can't map that one." });
    console.error("draftTree failed:", e instanceof Error ? e.message : e);
    return json({ error: "Parallax can't map new goals right now. Please try again later.", ...(admin ? { detail: String(e instanceof Error ? e.message : e).slice(0, 300) } : {}) }, 503);
  }

  if (tree.verdict === "reject") return json({ rejected: tree.reject_reason || "That isn't a goal Parallax can map." });
  const dup = tree.verdict === "duplicate" && tree.duplicate_slug ? existing.find((g) => g.slug === tree.duplicate_slug) : null;
  if (dup) return json(dup.review === "approved" ? { slug: dup.slug, duplicate: true } : { pending: true, duplicate: true, error: "Thanks, your goal is being mapped and reviewed." });

  let slug = cleanSlug(tree.slug || tree.name);
  let handleName = cleanHandle(tree.handle || tree.name);
  if (!slug || !handleName || tree.branches.length === 0) return json({ error: "The goal could not be broken down. Try wording it as an outcome." }, 422);
  const taken = await getGoal(slug);
  if (taken) {
    if (taken.review === "rejected") return json({ rejected: "Parallax isn't adding this goal right now." });
    return json(taken.review === "approved" ? { slug, duplicate: true } : { pending: true, duplicate: true });
  }
  const handleTaken = await db(`goals?handle=eq.${encodeURIComponent(handleName)}&select=id`);
  if (handleTaken?.length) {
    const n = Math.floor(Math.random() * 90 + 10);
    handleName = `${handleName.slice(0, 18)}${n}`;
    slug = `${slug}-${n}`;
  }

  const work: Work = { branches: [], leaves: [] };
  tree.branches.forEach((b, i) => {
    const bk = `b${i + 1}`;
    work.branches.push({ key: bk, title: b.title, why: b.why });
    b.leaves.forEach((l, j) => work.leaves.push({ key: `${bk}.${j + 1}`, parent: bk, title: l.title, why: l.why, query: l.query }));
  });

  try {
    await db("goals", {
      method: "POST",
      prefer: "return=minimal",
      body: { slug, handle: handleName, name: tree.name, summary: tree.summary, requested_as: query, status: "mapping", stage: "evidence", work, review: "pending" },
    });
  } catch {
    // Two people searched for the same goal at the same moment.
    return json({ pending: true, duplicate: true });
  }
  chain(slug);
  // A draft: the suggester gets a thank-you, not the goal's address (it isn't public yet).
  // `error` carries the same words for the older site, which shows it as text.
  return json({ pending: true, status: "mapping", error: "Thanks, your goal is being mapped and reviewed." });
}

Deno.serve(async (req) => {
  try {
    return await handle(req);
  } catch (e) {
    return json({ error: e instanceof Error ? e.message : String(e) }, 500);
  }
});
