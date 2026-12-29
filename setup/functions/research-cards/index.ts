// PARALLAX research-cards — Supabase Edge Function named `research-cards`.
//
// One card per goal per day, shared by all members (owner, Dec 29 2026): "New research on your problems".
// Built from papers with a REAL first-publication date (papers.published_on, from Crossref / arXiv / PubMed)
// in the last 2 days, linked to the goal's problems (node_papers, after the anchored re-link of #244).
// Picks 1–3 papers, fetches their abstracts (OpenAlex, PubMed; free), and writes one plain line per card and
// one short finding per paper, once, for everyone. No dated paper that qualifies: no card (never padded).
//
// Rules for the text (same as posts): only what the abstract says, qualifiers kept, no hype, "a study finds /
// suggests" wording; venue and date shown by the page. Preprints are labelled by code, not by the model.
// Code checks after writing: every number in the text must appear in the abstracts or titles; banned hype
// words and future tense are refused; a card that fails is not saved.
//
// Switches: app_config 'research_cards' = {"paused": bool, "daily_cap": n}. Skips when the AI budget is low.
//   POST {} run today · POST {"slug": "fusion", "dry": true} one goal, show without saving.
// Header x-parallax-admin: <ADMIN_TOKEN>. Secrets: ANTHROPIC_API_KEY, ADMIN_TOKEN, RESEARCH_CARD_MODEL (optional).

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

// Cost log, as in the other functions (list prices per million tokens).
const PRICE: Record<string, [number, number]> = { "claude-opus-5-5": [4, 20], "claude-sonnet-5-5": [2, 10], "claude-haiku-5-5": [0.1, 0.5] };
// deno-lint-ignore no-explicit-any
function track(m: any) {
  const u = m?.usage ?? {}, [pi, po] = PRICE[String(m?.model ?? "").replace(/-\d{8}$/, "")] ?? PRICE["claude-sonnet-5-5"];
  const inp = u.input_tokens ?? 0, out = u.output_tokens ?? 0, cr = u.cache_read_input_tokens ?? 0, cw = u.cache_creation_input_tokens ?? 0;
  const cost = (inp * pi + out * po + cr * pi * 0.1 + cw * pi * 1.25) / 1e6;
  db("ai_usage", { method: "POST", prefer: "return=minimal", body: { job: "research-cards", model: m?.model ?? null, input_tokens: inp, output_tokens: out, cache_read: cr, cache_write: cw, searches: 0, batch: false, cost_usd: Number(cost.toFixed(5)) } }).catch(() => {});
  return m;
}

// The UTC+1 day (owner's time zone), and the window of real publication dates a card may use.
const dayUtc1 = (offset = 0) => new Date(Date.now() + 3600_000 + offset * 86_400_000).toISOString().slice(0, 10);

// Anchor terms of a goal (#244's goals.query_anchor): (lunar OR Moon OR "fusion energy") -> lunar, moon, fusion energy.
function anchorTerms(anchor: string | null) {
  if (!anchor) return [];
  const re = /"([^"]+)"|([A-Za-z0-9.'-]+)/g, terms: string[] = [];
  let m; while ((m = re.exec(anchor))) { const t = (m[1] ?? m[2]).trim(); if (t && !/^(AND|OR|NOT)$/.test(t)) terms.push(t.toLowerCase()); }
  return terms;
}
const PREPRINT = /arxiv|biorxiv|medrxiv|chemrxiv|eartharxiv|research square|ssrn|preprints\.org|zenodo|authorea|osf preprints|techrxiv|psyarxiv/i;

// Abstracts, free: OpenAlex for W ids (inverted index), PubMed efetch for pmid: ids.
async function abstractOf(id: string, from: string): Promise<{ text: string; repository: boolean } | null> {
  try {
    if (id.startsWith("W")) {
      const r = await fetch(`https://api.openalex.org/works/${id}?select=abstract_inverted_index,primary_location`, { headers: UA, signal: AbortSignal.timeout(20000) });
      if (!r.ok) return null;
      const w = await r.json(), inv = w.abstract_inverted_index as Record<string, number[]> | null;
      if (!inv) return null;
      const words: string[] = [];
      for (const [word, pos] of Object.entries(inv)) for (const p of pos) words[p] = word;
      return { text: words.join(" ").slice(0, 2500), repository: w.primary_location?.source?.type === "repository" };
    }
    if (id.startsWith("pmid:")) {
      const r = await fetch(`https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&id=${encodeURIComponent(id.slice(5))}&rettype=abstract&retmode=text`, { headers: UA, signal: AbortSignal.timeout(20000) });
      if (!r.ok) return null;
      const t = (await r.text()).trim();
      // PubMed's Entrez date (what published_on holds for pmid: papers) can be months after the paper first
      // appeared online. If the record says it was e-published before the window, it isn't new: skip it.
      const ep = t.match(/Epub (\d{4}) ([A-Z][a-z]{2}) (\d{1,2})/);
      if (ep) {
        const mon = String("JanFebMarAprMayJunJulAugSepOctNovDec".indexOf(ep[2]) / 3 + 1).padStart(2, "0");
        if (`${ep[1]}-${mon}-${ep[3].padStart(2, "0")}` < from) return null;
      }
      return t.length > 200 ? { text: t.slice(0, 2500), repository: false } : null;
    }
  } catch { /* unreachable: no abstract */ }
  return null;
}

const CardSchema = z.object({
  usable: z.boolean(),                       // false if the abstracts don't support a plain, accurate line
  line: z.string(),                          // one plain sentence, at most 25 words
  papers: z.array(z.object({ id: z.string(), finding: z.string() })), // at most 20 words each
});
const SYSTEM = `You write one short card for Parallax, a public feed about scientific progress, for a curious non-expert.
Input: a goal, the problems on its map that new papers touch, and 1–3 new papers (title, venue, date, abstract).
Write:
- line: ONE plain sentence (at most 25 words) saying what is new on this goal's problems, e.g. "Two new studies look at ..." or "A new study finds ...".
- for each paper, finding: at most 20 words, starting "A study finds", "A study suggests", "A study reports" or "A review", saying only what its abstract says.
Rules: use only facts in the abstracts or titles; keep qualifiers (in mice, in a model, in the lab, a small trial); never present a model, simulation, design or proposal as a demonstration; never say breakthrough, revolutionary, game-changing, first-ever, cure, or anything about the future (will, could soon). Numbers only if the abstract states them.
If the abstracts are too thin or off-topic to say anything accurate, set usable to false.`;

const HYPE = /\b(breakthrough|revolution\w*|game[- ]chang\w*|first[- ]ever|miracle|cure[sd]?|will|could soon|poised|unprecedented)\b/i;
// Every number in the text must appear in the sources (as written, or with thousands separators removed).
function numbersOk(text: string, sources: string) {
  const src = sources.replace(/(\d),(\d{3})/g, "$1$2");
  return (text.replace(/(\d),(\d{3})/g, "$1$2").match(/\d+(\.\d+)?/g) ?? []).every((n) => src.includes(n));
}

async function cardFor(g: { id: number; slug: string; name: string; query_anchor: string | null }, used: Set<string>) {
  const from = dayUtc1(-2), to = dayUtc1(0);
  const [links, nodes] = await Promise.all([
    db(`node_papers?goal_id=eq.${g.id}&select=node_key,rank,paper_id,papers!inner(id,title,venue,url,published_on,date_source)&papers.published_on=gte.${from}&papers.published_on=lte.${to}&limit=300`).catch(() => []),
    db(`nodes?goal_id=eq.${g.id}&parent_key=not.is.null&select=key,title,plain_title,status`),
  ]);
  const nodeOf = new Map(nodes.map((n: { key: string }) => [n.key, n]));
  const terms = anchorTerms(g.query_anchor);
  const statusW: Record<string, number> = { blocked: 3, in_progress: 2, open: 2, solved: 0 };
  // Score: anchor terms in the title, the problem's status (blocked first), search rank, a named non-preprint venue.
  // deno-lint-ignore no-explicit-any
  const cands = (links ?? []).filter((l: any) => l.papers && !used.has(l.paper_id) && nodeOf.has(l.node_key)).map((l: any) => {
    const t = String(l.papers.title ?? "").toLowerCase(), venue = String(l.papers.venue ?? "");
    const anchor = terms.length ? terms.filter((x) => t.includes(x)).length : 1;
    const score = anchor * 3 + (statusW[(nodeOf.get(l.node_key) as { status: string }).status] ?? 1) * 2 + Math.max(0, 5 - Number(l.rank ?? 5)) * 0.5 + (venue && !PREPRINT.test(venue) ? 1 : 0);
    return { l, score, anchor };
  }).filter((c: { anchor: number }) => c.anchor > 0).sort((a: { score: number }, b: { score: number }) => b.score - a.score);
  const picked: { id: string; title: string; venue: string; published_on: string; url: string; node_key: string; abstract: string; preprint: boolean }[] = [];
  const seen = new Set<string>();
  for (const c of cands) {
    if (picked.length >= 3) break;
    if (seen.has(c.l.paper_id)) continue; seen.add(c.l.paper_id);
    const a = await abstractOf(c.l.paper_id, from); if (!a) continue;
    const venue = String(c.l.papers.venue ?? "");
    picked.push({ id: c.l.paper_id, title: c.l.papers.title, venue, published_on: c.l.papers.published_on, url: c.l.papers.url, node_key: c.l.node_key, abstract: a.text, preprint: a.repository || PREPRINT.test(venue) || c.l.papers.date_source === "arxiv" });
  }
  if (!picked.length) return null;
  const problems = [...new Set(picked.map((p) => p.node_key))].map((k) => { const n = nodeOf.get(k) as { plain_title?: string; title: string; status: string }; return `${k}: ${n.plain_title || n.title} (${n.status})`; }).join("\n");
  const user = `GOAL: ${g.name}\nPROBLEMS TOUCHED:\n${problems}\n\nPAPERS:\n${picked.map((p) => `[${p.id}] ${p.title} (${p.venue || "unknown venue"}, ${p.published_on}${p.preprint ? ", preprint" : ""}) — problem ${p.node_key}\n${p.abstract}`).join("\n\n")}`;
  const m = await claude.beta.messages.stream({ model: MODEL, max_tokens: 1500, output_config: { effort: "low", format: betaZodOutputFormat(CardSchema) }, system: SYSTEM, messages: [{ role: "user", content: user }] } as never).finalMessage().then(track);
  // deno-lint-ignore no-explicit-any
  const out = (m as any).parsed_output as z.infer<typeof CardSchema> | null;
  if (!out || !out.usable) return { skipped: "not usable" };
  const sources = picked.map((p) => `${p.title} ${p.abstract}`).join(" ");
  const texts = [out.line, ...out.papers.map((p) => p.finding)];
  if (texts.some((t) => HYPE.test(t)) || !texts.every((t) => numbersOk(t, sources)) || out.line.split(/\s+/).length > 30) return { skipped: "failed the code checks" };
  const findings = new Map(out.papers.map((p) => [p.id, p.finding]));
  const titleOf = (k: string) => { const n = nodeOf.get(k) as { plain_title?: string; title: string } | undefined; return n ? n.plain_title || n.title : k; };
  const papers = picked.filter((p) => findings.has(p.id)).map(({ abstract: _a, ...p }) => ({ ...p, node_title: titleOf(p.node_key), finding: findings.get(p.id) }));
  if (!papers.length) return { skipped: "no paper kept" };
  return { goal_id: g.id, day: to, line: out.line, papers, node_keys: [...new Set(papers.map((p) => p.node_key))], model: MODEL };
}

async function run(slug?: string, dry = false) {
  const cfg = JSON.parse((await db("app_config?key=eq.research_cards&select=value"))?.[0]?.value ?? '{"paused":false,"daily_cap":33}');
  if (cfg.paused && !dry) return { skipped: "paused" };
  const st = await db("rpc/parallax_budget_status", { method: "POST", body: {} }).catch(() => null);
  if (st && Number(st.left) < 4) return { skipped: "AI budget is low", left: st.left };
  const today = dayUtc1(0);
  const done = new Set((await db(`research_cards?day=eq.${today}&select=goal_id`)).map((r: { goal_id: number }) => r.goal_id));
  // Papers already used in the last week's cards are not used again.
  const recent = await db(`research_cards?day=gte.${dayUtc1(-7)}&select=papers`);
  const used = new Set<string>(recent.flatMap((r: { papers: { id: string }[] }) => r.papers.map((p) => p.id)));
  const goals = await db(`goals?status=eq.ready&retired_at=is.null&select=id,slug,name,query_anchor${slug ? `&slug=eq.${encodeURIComponent(slug)}` : ""}&order=id.asc`);
  const cap = Math.max(0, Number(cfg.daily_cap ?? 33)) - done.size;
  const out: unknown[] = [];
  let made = 0;
  for (const g of goals) {
    if (made >= cap) break;
    if (done.has(g.id) && !dry) continue;
    const c = await cardFor(g, used).catch((e) => ({ error: String(e).slice(0, 160) }));
    if (c && "goal_id" in c) {
      made++;
      if (!dry) await db("research_cards?on_conflict=goal_id,day", { method: "POST", prefer: "resolution=merge-duplicates,return=minimal", body: c });
      out.push(dry ? c : { slug: g.slug, papers: c.papers.length });
    } else out.push({ slug: g.slug, ...(c ?? { skipped: "no dated paper" }) });
  }
  return { day: today, made, cap: cfg.daily_cap, results: out };
}

Deno.serve(async (req) => {
  if (req.method !== "POST") return json({ error: "POST only" }, 405);
  if (!ADMIN || req.headers.get("x-parallax-admin") !== ADMIN) return json({ error: "not allowed" }, 403);
  const body = await req.json().catch(() => ({}));
  try {
    return json(await run(typeof body.slug === "string" ? body.slug : undefined, body.dry === true));
  } catch (e) {
    console.error("research-cards failed:", e instanceof Error ? e.message : e);
    return json({ error: e instanceof Error ? e.message.slice(0, 300) : "failed" }, 500);
  }
});
