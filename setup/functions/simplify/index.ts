// PARALLAX simplify — Supabase Edge Function named `simplify`.
//
// Writes plain-language versions of a goal's text: a one-line tagline (where things stand), the
// summary, every problem's title, why it matters and what stands in the way, and every post.
// Correct technical terms stay; everything around them gets short and clear. The originals are
// kept; the site shows the plain version when there is one.
//
// Called hourly (one goal per call) with header x-parallax-admin: <ADMIN_TOKEN>.
//   POST {}               the goal that most needs it (never simplified, or new problems or posts)
//   POST {"slug": "mars", "all": true}   redo one goal completely
//   POST {"slug": "mars", "all": true, "dry": true}   rewrite without saving, next to what is saved now
//                         (to compare models on the same text; nothing is written)
//
// Model: Sonnet since Dec 29 (owner: cut steady AI spend; plain-words rewriting doesn't need Opus).
// SIMPLIFY_MODEL overrides it.
// Secrets: ANTHROPIC_API_KEY, ADMIN_TOKEN. Optional: SIMPLIFY_MODEL.

import Anthropic from "npm:@anthropic-ai/sdk@1.3.0";
import { betaZodOutputFormat } from "npm:@anthropic-ai/sdk@1.3.0/helpers/beta/zod";
import { z } from "npm:zod@4.6.7";

const SB = Deno.env.get("SUPABASE_URL")!;
const SRK = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const ADMIN = Deno.env.get("ADMIN_TOKEN") ?? "";
const MODEL = Deno.env.get("SIMPLIFY_MODEL") ?? "claude-sonnet-5-5";

export const PLAIN_STYLE = `How to write:
- Write for a smart, curious 14-year-old who is not an expert.
- Keep the correct technical terms when they matter (for example tokamak, regolith, lithium-6, thermal runaway).
  If a term is not common, add a few plain words that explain it the first time.
- If a unit or term most 14-year-olds wouldn't know appears (for example mS/cm, defluorination, stack pressure),
  add a few plain words the first time it appears.
- Everything else in everyday words. Short sentences, one idea each.
- Concrete beats vague: numbers, places, things. Cut filler words like "precisely", "significantly",
  "various", "robust", "leverage", "facilitate".
- Never add facts, numbers or claims that are not in the original. Keep the meaning exactly.
- Keep every qualifier, number and unit: "about"/"nearly"/"up to" before a number, "simulated", "model",
  "in mice", "in the lab", "preprint", "may", "could", "suggests", "mostly", "proposed", "planned", and the
  size of a study ("in 12 men"). "Suggests" never becomes "shows"; "reports" never becomes "works".
Example: "Supply power through the roughly two-week lunar night" -> "Keep power on through the lunar night, about 2 weeks long".`;

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });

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

const Out = z.object({
  tagline: z.string().describe("One or two short sentences, at most 25 words, that tell the story of where this goal stands: what already works and the main thing in the way. No percentages or counts (the page shows those)."),
  summary: z.string().describe("What achieving the goal would mean, at most 25 words."),
  problems: z.array(z.object({
    key: z.string(),
    title: z.string().describe("At most 9 words."),
    why: z.string().describe("Why it matters: one sentence, at most 20 words. Empty if the original is empty."),
    blocker: z.string().describe("What stands in the way (or what was done, if solved): at most 2 sentences, 35 words. Empty if the original is empty."),
  })),
  posts: z.array(z.object({
    id: z.number(),
    headline: z.string().describe("At most 12 words. Keep it a statement of fact."),
    body: z.string().describe("At most 2 sentences, 40 words. Empty if the original is empty."),
  })),
});

// Drift guard (QA, Dec 29). A sweep of 377 posts found 10 plain headlines that had dropped a qualifier
// ("simulated", "models estimated", "about", "mostly"), a unit ("per kg Li2CO3" -> "per kg") or a scope
// ("in 12 men"), or turned "suggest" into "show". The live app shows the plain text, so each was public.
// drift() compares a rewrite with its original and says what was lost. A post whose rewrite drifts is
// sent back once with the reasons; if the second try drifts too, the original headline is saved as the
// plain one (word for word, so it is never wrong, and the goal is not picked again for it).
// Tested on those 377 posts: it flags 9 of the 10 (it can't catch "ended" for "cancelled") and 6 others.
const WORDNUM: Record<string, string> = { one: "1", two: "2", three: "3", four: "4", five: "5", six: "6", seven: "7", eight: "8", nine: "9", ten: "10", eleven: "11", twelve: "12", twenty: "20", hundred: "100", thousand: "1000", million: "1000000", billion: "1000000000", half: "0.5", twice: "2", double: "2", single: "1", once: "1", pair: "2", paired: "2", dozen: "12", tenfold: "10", hundredfold: "100" };
const nums = (s: string) => {
  const t = s.toLowerCase().replace(/(\d),(\d{3})\b/g, "$1$2");
  const out = (t.match(/\d+(?:\.\d+)?/g) ?? []).map((n) => String(Number(n)));
  for (const w of t.match(/[a-z]+/g) ?? []) if (WORDNUM[w]) out.push(WORDNUM[w]);
  return out;
};
// Qualifier groups: if the original uses a word from a group, the rewrite must keep a word from the same group.
const GROUPS: [string, RegExp, RegExp][] = [
  ["simulated / model", /\b(simulat\w*|models?|modell?(ed|ing)|computer|virtual|analog\w*|mock-?ups?)\b/, /\b(simulat\w*|models?|modell?(ed|ing)|computer|virtual|analog\w*|mock\w*|fake|-like|\w+-like|test parts?)\b/],
  ["hedge (may / could / suggests)", /\b(may|might|could|suggests?|suggest(ed|ing)|likely|possibl[ey]|potential(ly)?|hints?|seems?|probabl[ey])\b/, /\b(may|might|could|suggests?|suggest(ed|ing)|likely|possibl[ey]|potential(ly)?|hint\w*|appears?|seems?|probabl[ey])\b/],
  ["estimate / prediction", /\b(estimat\w*|predict\w*|projected|forecasts?|calculat\w*)\b/, /\b(estimat\w*|predict\w*|project\w*|forecast\w*|calculat\w*|models?|expected)\b/],
  ["plan / proposal", /\b(propos\w*|planned|plans?|aims?|aimed|goal|expected|expects?|promis\w*)\b/, /\b(propos\w*|plan\w*|aim\w*|target\w*|goal|expect\w*|promis\w*|forecast\w*|predict\w*|hoped)\b/],
  ["attribution (reports / claims)", /\b(reports?|reported|claims?|claimed|according to)\b/, /\b(reports?|reported|claims?|claimed|according to|says?|said|stud(y|ies)|researchers|paper)\b/],
  ["preprint", /\bpreprint\b/, /\bpreprint\b/],
  ["animal", /\b(mice|mouse|rats?|monkeys?|pigs?|dogs?|zebrafish|worms?|flies|primates?)\b/, /\b(mice|mouse|rats?|monkeys?|pigs?|dogs?|zebrafish|worms?|flies|primates?|animals?)\b/],
  ["lab / cells", /\b(in vitro|lab(oratory)?|petri|dish|organoids?)\b/, /\b(in vitro|lab\w*|petri|dish|organoids?|cells?)\b/],
  ["partial (mostly / partly / some)", /\b(mostly|partly|partial(ly)?|some|most|largely|mainly)\b/, /\b(mostly|partly|partial(ly)?|some|most|largely|mainly|many|part)\b/],
  ["approximate (about / nearly / up to)", /\b(about|around|roughly|nearly|almost|approximately|up to|at least|more than|less than|over|under)\s+[\d$~]|~\s*\d/, /\b(about|around|roughly|nearly|almost|approximately|up to|at least|more than|less than|over|under)\b|~/],
];
// Words that state certainty; flagged when the original hedged and the rewrite says one of these.
const CERTAIN = /\b(shows?|showed|proves?|proved|proven|confirms?|confirmed|works|cures?|solves?|guarantees?)\b/;

// context: other text from the same post (its body), whose numbers the rewrite may use.
function drift(orig: string, plain: string, opts: { context?: string; numbersOnly?: boolean } = {}): string[] {
  const o = orig.toLowerCase(), p = plain.toLowerCase(), why: string[] = [];
  const on = nums(orig), pn = nums(plain), known = new Set([...on, ...nums(opts.context ?? "")]);
  // A gap between two years in the original ("expected by 2010 ... landed in 2012" -> "two years") is arithmetic, not new.
  const years = on.filter((n) => /^(19|20)\d\d$/.test(n)).map(Number);
  for (const a of years) for (const b of years) if (a > b) known.add(String(a - b));
  const added = [...new Set(pn)].filter((n) => !known.has(n));
  if (added.length) why.push(`number not in the original: ${added.join(", ")}`);
  if (opts.numbersOnly) return why;
  // A dropped number. Years (1900-2099) may go: promise headlines restate them.
  const lost = [...new Set(on)].filter((n) => !pn.includes(n) && !/^(19|20)\d\d$/.test(n));
  if (lost.length) why.push(`number dropped: ${lost.join(", ")}`);
  for (const [name, inOrig, inPlain] of GROUPS) if (inOrig.test(o) && !inPlain.test(p)) why.push(`qualifier dropped (${name})`);
  if (GROUPS[1][1].test(o) && CERTAIN.test(p) && !CERTAIN.test(o)) why.push("hedge turned into certainty");
  return why;
}

// deno-lint-ignore no-explicit-any
async function pickGoal(slug?: string): Promise<any> {
  if (slug) return (await db(`goals?slug=eq.${encodeURIComponent(slug)}&status=eq.ready&select=id,slug,name,summary,progress,horizon_low,horizon_high,bottleneck_key,simplified_at,tagline`))[0];
  const goals = await db("goals?status=eq.ready&select=id,slug,name,summary,progress,horizon_low,horizon_high,bottleneck_key,simplified_at&order=simplified_at.asc.nullsfirst");
  const never = goals.find((g: { simplified_at: string | null }) => !g.simplified_at);
  if (never) return never;
  const pending = await db("posts?plain_headline=is.null&kind=neq.mapped&select=goal_id&limit=200");
  const nodesNew = await db("nodes?plain_title=is.null&parent_key=not.is.null&select=goal_id&limit=200");
  const want = new Set([...pending, ...nodesNew].map((r: { goal_id: number }) => r.goal_id));
  return goals.find((g: { id: number }) => want.has(g.id)) ?? null;
}

async function simplify(slug?: string, all = false, dry = false) {
  const g = await pickGoal(slug);
  if (!g) return { note: "nothing to simplify" };
  const since = all || !g.simplified_at ? null : g.simplified_at;
  const [nodes, posts] = await Promise.all([
    db(`nodes?goal_id=eq.${g.id}&select=key,parent_key,title,why,blocker,status,plain_title,updated_at&order=position.asc`),
    db(`posts?goal_id=eq.${g.id}&kind=neq.mapped&select=id,kind,headline,body,plain_headline&order=created_at.desc&limit=60`),
  ]);
  // deno-lint-ignore no-explicit-any
  const todoNodes = nodes.filter((n: any) => all || !n.plain_title || (since && n.updated_at > since));
  // deno-lint-ignore no-explicit-any
  const todoPosts = posts.filter((p: any) => all || !p.plain_headline);
  const bn = nodes.find((n: { key: string }) => n.key === g.bottleneck_key);
  const solved = nodes.filter((n: { parent_key: string | null; status: string }) => n.parent_key && n.status === "solved").length;
  const leaves = nodes.filter((n: { parent_key: string | null }) => n.parent_key).length;

  const ask = (content: string) => new Anthropic({ apiKey: Deno.env.get("ANTHROPIC_API_KEY") ?? "" }).beta.messages.stream({
    model: MODEL,
    max_tokens: 64000,
    betas: ["server-side-fallback-2026-07-01"],
    fallbacks: "default",
    output_config: { effort: "medium", format: betaZodOutputFormat(Out) },
    system: `You rewrite text for Parallax, a public feed of human progress, so anyone can understand it.\n${PLAIN_STYLE}`,
    messages: [{ role: "user", content }],
  }).finalMessage().then(track("simplify"));
  const postLine = (p: { id: number; kind: string; headline: string; body: string | null }) => `[${p.id}] (${p.kind}) HEADLINE: ${p.headline} | BODY: ${p.body ?? ""}`;
  const msg = await ask(`Goal: ${g.name}
Summary: ${g.summary ?? ""}
Facts for the tagline: ${solved} of ${leaves} problems solved; progress ${Math.round((g.progress ?? 0) * 100)}%; estimate ${g.horizon_low ?? "?"}-${g.horizon_high ?? "?"} years; biggest bottleneck: ${bn ? `${bn.title}. ${bn.blocker ?? ""}` : "none"}

Rewrite these problems (return every key listed, in "problems"):
${todoNodes.map((n: { key: string; title: string; why: string | null; blocker: string | null; status: string | null }) => `[${n.key}] (${n.status ?? "branch"}) TITLE: ${n.title} | WHY: ${n.why ?? ""} | IN THE WAY: ${n.blocker ?? ""}`).join("\n") || "(none)"}

Rewrite these posts (return every id listed, in "posts"):
${todoPosts.map(postLine).join("\n") || "(none)"}`);
  if (msg.stop_reason === "refusal" || msg.parsed_output == null) return { slug: g.slug, note: `no rewrite: ${msg.stop_reason}` };
  const out = msg.parsed_output;

  // Drift guard: check each post rewrite against its original; one retry for those that drift.
  // deno-lint-ignore no-explicit-any
  const orig = new Map<number, any>(todoPosts.map((p: { id: number }) => [p.id, p]));
  const check = (p: { id: number; headline: string; body: string }) => {
    const o = orig.get(p.id);
    if (!o) return [];
    return [...drift(o.headline, p.headline, { context: o.body ?? "" }),
      ...drift(`${o.headline} ${o.body ?? ""}`, p.body, { numbersOnly: true }).map((w) => `body: ${w}`)];
  };
  const drifted = new Map(out.posts.map((p) => [p.id, check(p)] as const).filter(([, w]) => w.length));
  const kept = new Map<number, string[]>();
  if (drifted.size) {
    const again = await ask(`Rewrite these posts again (return every id listed, in "posts"; problems may be empty). Your last rewrite lost something from the original:
${[...drifted].map(([id, w]) => `${postLine(orig.get(id))}\n  LOST: ${w.join("; ")}`).join("\n")}`).catch(() => null);
    for (const p of again?.parsed_output?.posts ?? []) {
      if (!drifted.has(p.id)) continue;
      const w = check(p);
      const i = out.posts.findIndex((x) => x.id === p.id);
      if (!w.length && i >= 0) { out.posts[i] = p; drifted.delete(p.id); }
    }
    // Still drifting: keep the original words as the plain version.
    for (const [id, w] of drifted) {
      const i = out.posts.findIndex((x) => x.id === id), o = orig.get(id);
      if (i >= 0) out.posts[i] = { id, headline: o.headline, body: o.body ?? "" };
      kept.set(id, w);
    }
  }
  if (dry) {
    // Side by side with what is saved now, for a model comparison. Nothing is written.
    const saved = await db(`nodes?goal_id=eq.${g.id}&select=key,plain_title,plain_why,plain_blocker`);
    const savedPosts = await db(`posts?goal_id=eq.${g.id}&kind=neq.mapped&select=id,plain_headline,plain_body&order=created_at.desc&limit=60`);
    // deno-lint-ignore no-explicit-any
    const was = (k: string) => saved.find((n: any) => n.key === k) ?? {};
    // deno-lint-ignore no-explicit-any
    const wasP = (id: number) => savedPosts.find((p: any) => p.id === id) ?? {};
    return {
      slug: g.slug, model: msg.model, dry: true,
      tagline: { now: g.tagline ?? null, new: out.tagline },
      problems: out.problems.map((p) => ({ key: p.key, now: was(p.key), new: p })),
      posts: out.posts.map((p) => ({ id: p.id, now: wasP(p.id), new: p, ...(kept.has(p.id) ? { kept_original: kept.get(p.id) } : {}) })),
    };
  }

  const nodeKeys = new Set(todoNodes.map((n: { key: string }) => n.key));
  const postIds = new Set(todoPosts.map((p: { id: number }) => p.id));
  const cut = (s: string, n: number) => s.trim().slice(0, n) || null;
  let nn = 0, pp = 0;
  for (const p of out.problems) {
    if (!nodeKeys.has(p.key)) continue;
    await db(`nodes?goal_id=eq.${g.id}&key=eq.${encodeURIComponent(p.key)}`, { method: "PATCH", prefer: "return=minimal", body: { plain_title: cut(p.title, 140), plain_why: cut(p.why, 300), plain_blocker: cut(p.blocker, 500) } });
    nn++;
  }
  for (const p of out.posts) {
    if (!postIds.has(p.id)) continue;
    await db(`posts?id=eq.${p.id}`, { method: "PATCH", prefer: "return=minimal", body: { plain_headline: cut(p.headline, 200), plain_body: cut(p.body, 500) } });
    pp++;
  }
  await db(`goals?id=eq.${g.id}`, { method: "PATCH", prefer: "return=minimal", body: { tagline: cut(out.tagline, 300), plain_summary: cut(out.summary, 300), simplified_at: new Date().toISOString() } });
  return { slug: g.slug, problems: nn, posts: pp, tagline: out.tagline, ...(kept.size ? { kept_original: Object.fromEntries(kept) } : {}) };
}

Deno.serve(async (req) => {
  if (req.method !== "POST") return json({ error: "POST only" }, 405);
  if (!ADMIN || req.headers.get("x-parallax-admin") !== ADMIN) return json({ error: "not allowed" }, 403);
  const body = await req.json().catch(() => ({}));
  try {
    return json(await simplify(body.slug, !!body.all, !!body.dry && !!body.slug));
  } catch (e) {
    console.error("simplify failed:", e instanceof Error ? e.message : e);
    return json({ error: e instanceof Error ? e.message.slice(0, 200) : "failed" }, 500);
  }
});
