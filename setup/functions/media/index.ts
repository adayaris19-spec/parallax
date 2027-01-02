// PARALLAX media — Supabase Edge Function named `media` (Verify JWT on, admin header).
//
// A real, relevant, high-resolution picture for every feed post and story, or none at all.
// Approved by the owner on Dec 26 2026 (docs/pictures/PROPOSAL.md); version 3 the same evening
// (docs/pictures/V3.md): more sources (Openverse, the cited paper's own open-licence figures), two
// tiers (subject 7+, context 6+), and up to two more different photos per post so story slides never
// repeat one. For each post:
//   1. Claude names the concrete thing the post is about and how to search for it.
//   2. Candidates come from free, openly licensed sources, best first:
//        - NASA Image and Video Library (NASA media is generally not under copyright)
//        - Wikimedia Commons: only CC0, public domain, CC BY, CC BY-SA (never NC or ND)
//        - Pixabay photos (Pixabay Content License) and Unsplash (Unsplash License), only when they
//          really show the subject
//   3. Claude LOOKS at the candidates and keeps one only if it shows the post's own subject
//      (score 7/10 or more): no stand-ins, cartoons, CGI "science art", charts, logos or text.
//   4. The quality gate: at least 1200 px on the long side, not used for this goal's other recent
//      posts, and a different kind of shot from the goal's last few pictures when one fits as well.
//   5. The picture is copied to our R2 bucket (pictures/<goal>/<id>.jpg) so the site never hotlinks
//      (Wikimedia rate-limits hotlinks). Unsplash photos stay on Unsplash, as its rules require.
// No picture passes: the post gets {none: true} and the site shows its glass cover.
// One attempt per post (owner, Dec 29: cut steady AI spend). Whatever happens on that run (no plan,
// the judge fails, nothing passes), the post is marked and never sent to the AI again. Before Dec 29 a
// post the plan skipped, or whose judge call failed, came back every hour, and a post with no
// picture was retried after 21 days.
// A source that already brings its own picture (a news feed's enclosure or image, with a credit and
// an open licence by the rules below) is used as it is, after the same size gate, with no AI call:
// posts.sources[i].image = {url, credit, license, source_url?}.
//
// Stored as posts.media: {v: 2, kind: "image", url, credit, license, source_url, source, score,
// shot, focal_y, width, height}. Cost: one planning call and one judging call per run (Sonnet),
// logged in ai_usage as job "media".
//
// Hourly at :37, one goal per call, header x-parallax-admin: <ADMIN_TOKEN>.
//   POST {}  the goal with the most recent posts still waiting · POST {"slug": "mars"}  one goal now
// Secrets: ANTHROPIC_API_KEY, ADMIN_TOKEN, CONTACT_EMAIL, R2_ACCOUNT_ID, R2_ACCESS_KEY_ID,
// R2_SECRET_ACCESS_KEY, R2_PUBLIC_URL, R2_BUCKET. Optional: PIXABAY_API_KEY, UNSPLASH_ACCESS_KEY,
// PICTURES_MODEL (default Sonnet).

import Anthropic from "npm:@anthropic-ai/sdk@1.3.0";
import { betaZodOutputFormat } from "npm:@anthropic-ai/sdk@1.3.0/helpers/beta/zod";
import { z } from "npm:zod@4.6.7";
import { AwsClient } from "npm:aws4fetch@1.0.20";

const SB = Deno.env.get("SUPABASE_URL")!;
const SRK = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const ADMIN = Deno.env.get("ADMIN_TOKEN") ?? "";
const MODEL = Deno.env.get("PICTURES_MODEL") ?? "claude-sonnet-5-5";
const MAIL = Deno.env.get("CONTACT_EMAIL") ?? "";
const UA = `Parallax/1.0 (public research feed; ${MAIL || "github.com/adayaris19-spec/parallax"})`;
const PIXABAY = Deno.env.get("PIXABAY_API_KEY") ?? "";
const UNSPLASH = Deno.env.get("UNSPLASH_ACCESS_KEY") ?? "";
const ITEMS_PER_RUN = 6;
const WINDOW_DAYS = 45;        // posts this recent get pictures
const MIN_LONG_SIDE = 1200;
const MIN_FIGURE_SIDE = 1000;  // a paper's own figures are often smaller; nothing below this
const DAY = 86_400_000;

type Cand = { url: string; preview: string; credit: string; license: string; source_url: string; source: string; rehost: boolean; ping?: string; figure?: boolean };
type Src = { url?: string; title?: string; venue?: string; year?: number; first_author?: string; image?: { url?: string; credit?: string; license?: string; source_url?: string } };
// Licences a source's own picture may carry: the same rules as for Commons and Openverse
// (CC0, public domain, CC BY, CC BY-SA; never NC or ND), plus NASA media.
export const openLicence = (lic: string) =>
  (/^(cc0|public domain|pd\b|cc[ -]by(-sa)?(\s|-|$)|cc by(-sa)? \d)/i.test(lic.trim()) || /^nasa media/i.test(lic.trim())) && !/\bnc\b|\bnd\b|-nc|-nd/i.test(lic);
// The first source picture that can be used as it is, if any.
export function ownImage(sources: Src[] | null | undefined) {
  for (const s of sources ?? []) {
    const im = s?.image;
    if (im?.url && /^https:\/\//i.test(im.url) && String(im.credit ?? "").trim() && openLicence(String(im.license ?? ""))) {
      return { url: im.url, credit: String(im.credit).trim().slice(0, 120), license: String(im.license).trim(), source_url: im.source_url || s.url || im.url };
    }
  }
  return null;
}
type Post = { id: number; kind: string; headline: string; plain_headline: string | null; body: string | null; node_key: string | null; created_at: string; media: Record<string, unknown> | null; sources?: Src[] | null };

const claude = new Anthropic({ apiKey: Deno.env.get("ANTHROPIC_API_KEY") ?? "" });
const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });

const PRICE: Record<string, [number, number]> = { "claude-opus-5-5": [4, 20], "claude-sonnet-5-5": [2, 10], "claude-haiku-5-5": [0.1, 0.5] };
// deno-lint-ignore no-explicit-any
function track(m: any) {
  const u = m?.usage ?? {}, [pi, po] = PRICE[String(m?.model ?? "").replace(/-\d{8}$/, "")] ?? PRICE["claude-sonnet-5-5"];
  const cr = u.cache_read_input_tokens ?? 0, cw = u.cache_creation_input_tokens ?? 0;
  const cost = ((u.input_tokens ?? 0) * pi + (u.output_tokens ?? 0) * po + cr * pi * 0.1 + cw * pi * 1.25) / 1e6;
  db("ai_usage", { method: "POST", prefer: "return=minimal", body: { job: "media", model: m?.model ?? null, input_tokens: u.input_tokens ?? 0, output_tokens: u.output_tokens ?? 0, cache_read: cr, cache_write: cw, searches: 0, batch: false, cost_usd: Number(cost.toFixed(5)) } }).catch(() => {});
  return m;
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

// Polite fetch: one retry after a pause when a site says "too many requests".
async function get(url: string, ms = 15000, headers: Record<string, string> = {}) {
  for (let i = 0; i < 2; i++) {
    const r = await fetch(url, { signal: AbortSignal.timeout(ms), headers: { "User-Agent": UA, ...headers } });
    if (r.status === 429 && i === 0) { await r.body?.cancel(); await new Promise((ok) => setTimeout(ok, 4000)); continue; }
    return r;
  }
  throw new Error("unreachable");
}
async function getJson(url: string, ms = 15000, headers: Record<string, string> = {}) {
  const r = await get(url, ms, headers);
  if (!r.ok) { await r.body?.cancel(); throw new Error(`${new URL(url).host} answered ${r.status}`); }
  return r.json();
}
const https = (u: string) => u.replace(/^http:/, "https:").replace(/ /g, "%20");

// ------------------------------------------------------------ sources
// Dec 29 (QA, post 463 read "NASA / n/a"): placeholder values count as missing; then the center, then plain "NASA"
const realName = (x?: string) => { const v = String(x ?? "").trim(); return v && !/^(n\/?a|none|unknown|not available|-+|\?+)$/i.test(v) ? v : ""; };
const nasaCredit = (m: { photographer?: string; secondary_creator?: string; center?: string }) => {
  const who = [m.photographer, m.secondary_creator].map(realName).find((x) => x && !/nasa/i.test(x));
  const center = realName(m.center);
  return who ? `NASA / ${who.slice(0, 60)}` : `NASA${center ? ` / ${center}` : ""}`;
};
async function nasa(q: string): Promise<Cand[]> {
  const d = await getJson(`https://images-api.nasa.gov/search?q=${encodeURIComponent(q)}&media_type=image&page_size=8`);
  // deno-lint-ignore no-explicit-any
  return (d.collection?.items ?? []).slice(0, 3).map((it: any) => {
    const m = it.data?.[0] ?? {}, thumb = it.links?.[0]?.href ?? "";
    if (!thumb || !m.nasa_id) return null;
    return { url: https(thumb.replace(/~(thumb|small|medium)\./, "~large.")), preview: https(thumb.replace(/~(thumb|small|large)\./, "~medium.")), credit: nasaCredit(m), license: "NASA media (not copyrighted)", source_url: `https://images.nasa.gov/details/${encodeURIComponent(m.nasa_id)}`, source: "nasa", rehost: true };
  }).filter(Boolean) as Cand[];
}

async function commons(q: string): Promise<Cand[]> {
  const p = new URLSearchParams({ action: "query", format: "json", generator: "search", gsrsearch: `${q} filetype:bitmap`, gsrnamespace: "6", gsrlimit: "30", prop: "imageinfo", iiprop: "url|size|extmetadata|mime", iiurlwidth: "1280" });  // wider than the file returns the original (no thumbnail); 1280 keeps files of 1280 px and up
  const d = await getJson(`https://commons.wikimedia.org/w/api.php?${p}`, 20000);
  // deno-lint-ignore no-explicit-any
  return Object.values(d.query?.pages ?? {}).sort((a: any, b: any) => (a.index ?? 0) - (b.index ?? 0)).map((pg: any) => {
    const ii = pg.imageinfo?.[0], md = ii?.extmetadata ?? {};
    const lic = cleanText(md.LicenseShortName?.value);
    const ok = /^(cc0|public domain|pd|cc by(-sa)? \d)/i.test(lic) && !/\bnc\b|\bnd\b|-nc|-nd/i.test(lic);
    if (!ii || !ok || Math.max(ii.width ?? 0, ii.height ?? 0) < MIN_LONG_SIDE || !/^image\/(jpeg|png)/.test(ii.mime ?? "")) return null;
    // Thumbnails come from thumb.wikimedia.org: upload.wikimedia.org rate-limits shared servers.
    const big = String(ii.thumburl ?? "").split("?")[0].replace("//upload.wikimedia.org/wikipedia/commons/thumb/", "//thumb.wikimedia.org/wikipedia/commons/thumb/");
    if (!big.includes("/thumb/")) return null;
    // the credit names the author: Artist, else Credit; with neither, the picture is not used (no blank or "Unknown author" credits)
    const author = authorName(md.Artist?.value) || authorName(md.Credit?.value);
    if (!author) return null;
    return { url: big, preview: big.replace(/\/\d+px-/, "/500px-"), credit: `${fitName(author)} via Wikimedia Commons`, license: lic, source_url: ii.descriptionurl ?? ii.url, source: "commons", rehost: true };
  }).filter(Boolean).slice(0, 5) as Cand[];
}

async function pixabay(q: string): Promise<Cand[]> {
  if (!PIXABAY) return [];
  const d = await getJson(`https://pixabay.com/api/?key=${PIXABAY}&q=${encodeURIComponent(q.slice(0, 90))}&image_type=photo&min_width=1600&safesearch=true&per_page=6`);
  // deno-lint-ignore no-explicit-any
  return (d.hits ?? []).slice(0, 2).map((p: any) => ({ url: p.largeImageURL, preview: p.webformatURL, credit: `${String(p.user ?? "Pixabay photographer").slice(0, 50)} via Pixabay`, license: "Pixabay Content License", source_url: p.pageURL, source: "pixabay", rehost: true }));
}

// Unsplash's rules: show the photo from their servers, credit with links, ping when used.
const UTM = "utm_source=parallax&utm_medium=referral";
async function unsplash(q: string): Promise<Cand[]> {
  if (!UNSPLASH) return [];
  const d = await getJson(`https://api.unsplash.com/search/photos?query=${encodeURIComponent(q)}&content_filter=high&per_page=6`, 15000, { Authorization: `Client-ID ${UNSPLASH}`, "Accept-Version": "v1" });
  // deno-lint-ignore no-explicit-any
  return (d.results ?? []).filter((p: any) => p.urls?.raw && !p.premium && Math.max(p.width ?? 0, p.height ?? 0) >= MIN_LONG_SIDE).slice(0, 2).map((p: any) => ({
    url: `${p.urls.raw}&w=1600&fit=max&q=80&fm=jpg`, preview: `${p.urls.raw}&w=640&q=70&fm=jpg`,
    credit: `${String(p.user?.name ?? "Unsplash photographer").slice(0, 50)} on Unsplash`, license: "Unsplash License",
    source_url: `${p.links?.html ?? "https://unsplash.com"}?${UTM}`, source: "unsplash", rehost: false, ping: p.links?.download_location,
  }));
}

const ENT: Record<string, string> = { amp: "&", lt: "<", gt: ">", quot: '"', apos: "'", nbsp: " " };
const decode = (t: string) => t.replace(/&(#x[0-9a-f]+|#\d+|[a-z]+);/gi, (m, e) => e[0] === "#" ? String.fromCodePoint(parseInt(e[1] === "x" || e[1] === "X" ? e.slice(2) : e.slice(1), e[1] === "x" || e[1] === "X" ? 16 : 10)) : ENT[e.toLowerCase()] ?? m);
// tags out, entities decoded (some Artist fields are escaped HTML), then tags out again
const cleanText = (h: unknown) => decode(String(h ?? "").replace(/<[^>]+>/g, " ")).replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").trim();
// a real author name, or "": Commons fills Artist or Credit with placeholders when the author is unknown
const authorName = (h: unknown) => { const t = cleanText(h).replace(/^(photo|image|author|by)\s*:\s*/i, "").replace(/[\s,;.]+$/, ""); return /^(own work|unknown( author| photographer)?|anonymous|not provided|see (below|source|description)|n\/?a|-+|\?+)?$/i.test(t) ? "" : t; };
// at most 60 characters, cut at a word, without a trailing comma or semicolon before the "…" (QA)
const fitName = (t: string) => t.length > 60 ? t.slice(0, 59).replace(/\s+\S*$/, "").replace(/[\s,;]+$/, "") + "…" : t;

// Openverse (WordPress's open search across Flickr, museums and agencies): CC0, public domain,
// CC BY, CC BY-SA only. Anonymous use; a 429 just means fewer candidates this run.
async function openverse(q: string): Promise<Cand[]> {
  const d = await getJson(`https://api.openverse.org/v1/images/?q=${encodeURIComponent(q)}&license=cc0,pdm,by,by-sa&size=large&mature=false&page_size=10`, 15000);
  const lic = (x: { license?: string; license_version?: string }) => x.license === "pdm" ? "Public domain" : x.license === "cc0" ? "CC0" : `CC ${String(x.license ?? "").toUpperCase()}${x.license_version ? ` ${x.license_version}` : ""}`;
  // the credit names the creator; with none (or a placeholder) the picture is not used. Until Jan 2 the credit sat inside a
  // comment here, so 9 Openverse pictures were stored with no credit at all (QA).
  // deno-lint-ignore no-explicit-any
  return (d.results ?? []).filter((x: any) => x.url && Math.max(x.width ?? 0, x.height ?? 0) >= MIN_LONG_SIDE && /\.(jpe?g|png)(\?|$)/i.test(x.url) && authorName(x.creator)).slice(0, 3).map((x: any) => ({
    url: https(x.url), preview: https(x.url),  // Openverse's own thumbnail service refuses shared servers
    credit: `${fitName(authorName(x.creator))} via ${String(x.source || x.provider || "Openverse").replace(/_/g, " ")}`,
    license: lic(x), source_url: x.foreign_landing_url || x.url, source: "openverse", rehost: true,
  }));
}

// The cited paper's own figures, only when Europe PMC lists it as open access under CC BY or CC0.
// Credited as the figure: "Fig. 2, Smith et al., Nature 2025, CC BY". Charts are rejected by the judge.
async function paperFigures(sources: Src[] | null | undefined): Promise<Cand[]> {
  const out: Cand[] = [];
  for (const s of (sources ?? []).slice(0, 2)) {
    const doi = String(s.url ?? "").split("doi.org/")[1];
    if (!doi) continue;
    const d = await getJson(`https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=${encodeURIComponent(`DOI:"${doi}"`)}&resultType=core&format=json`).catch(() => null);
    const r = d?.resultList?.result?.[0];
    const lic = String(r?.license ?? "").toLowerCase();
    if (!r?.pmcid || !(lic === "cc0" || /^cc[ -]by( \d|$)/.test(lic)) || /nc|nd/.test(lic)) continue;
    const page = await get(`https://pmc.ncbi.nlm.nih.gov/articles/${r.pmcid}/`, 20000).then((x) => (x.ok ? x.text() : "")).catch(() => "");
    const figs = [...new Set(page.match(/https:\/\/cdn\.ncbi\.nlm\.nih\.gov\/pmc\/blobs\/[^"']+?\.jpg/g) ?? [])].filter((u) => /-g0*\d+\.jpg$|fig/i.test(u)).slice(0, 4);
    const who = String(s.first_author ?? "").split(/\s+/).pop() || "Authors";
    figs.forEach((u, i) => { const n = Number(/g0*(\d+)\.jpg$/.exec(u)?.[1] ?? i + 1); out.push({ url: u, preview: u, credit: `Fig. ${n}, ${who} et al., ${s.venue ?? "the paper"} ${s.year ?? ""}`.trim(), license: lic === "cc0" ? "CC0" : "CC BY", source_url: String(s.url), source: "paper", rehost: true, figure: true }); });
    if (out.length) break;
  }
  return out;
}

// ------------------------------------------------------------ pictures
// The real pixel size, read from the file's header (JPEG or PNG).
function size(b: Uint8Array): [number, number] | null {
  if (b[0] === 0x89 && b[1] === 0x50) return [(b[16] << 24) | (b[17] << 16) | (b[18] << 8) | b[19], (b[20] << 24) | (b[21] << 16) | (b[22] << 8) | b[23]];
  if (b[0] !== 0xff || b[1] !== 0xd8) return null;
  let i = 2;
  while (i + 9 < b.length) {
    if (b[i] !== 0xff) { i++; continue; }
    const m = b[i + 1], len = (b[i + 2] << 8) | b[i + 3];
    if (m >= 0xc0 && m <= 0xcf && m !== 0xc4 && m !== 0xc8 && m !== 0xcc) return [(b[i + 7] << 8) | b[i + 8], (b[i + 5] << 8) | b[i + 6]];
    i += 2 + len;
  }
  return null;
}
async function load(u: string, max = 8_000_000) {
  try {
    const r = await get(u, 25000);
    const type = (r.headers.get("content-type") ?? "").split(";")[0];
    if (!r.ok || !/^image\/(jpeg|png)$/.test(type)) { await r.body?.cancel(); return null; }
    const buf = new Uint8Array(await r.arrayBuffer());
    return buf.length > max ? null : { buf, type };
  } catch { return null; }
}
function b64(buf: Uint8Array) {
  let bin = "";
  for (let i = 0; i < buf.length; i += 0x8000) bin += String.fromCharCode(...buf.subarray(i, i + 0x8000));
  return btoa(bin);
}

const R2_ACCOUNT = Deno.env.get("R2_ACCOUNT_ID") ?? "";
const R2_PUBLIC = (Deno.env.get("R2_PUBLIC_URL") ?? "").replace(/\/+$/, "");
const R2_BUCKET = Deno.env.get("R2_BUCKET") ?? "parallax-media";
const r2 = R2_ACCOUNT && R2_PUBLIC && Deno.env.get("R2_ACCESS_KEY_ID")
  ? new AwsClient({ accessKeyId: Deno.env.get("R2_ACCESS_KEY_ID")!, secretAccessKey: Deno.env.get("R2_SECRET_ACCESS_KEY") ?? "", service: "s3", region: "auto" })
  : null;
async function store(path: string, buf: Uint8Array, type: string) {
  if (!r2) throw new Error("R2 is not set up");
  const up = await r2.fetch(`https://${R2_ACCOUNT}.r2.cloudflarestorage.com/${R2_BUCKET}/${path}`, { method: "PUT", body: buf as unknown as BodyInit, headers: { "Content-Type": type, "Cache-Control": "public, max-age=31536000, immutable" } });
  if (!up.ok) throw new Error(`r2 ${up.status}: ${(await up.text()).slice(0, 120)}`);
  return `${R2_PUBLIC}/${path}`;
}
async function hash(s: string) {
  const d = new Uint8Array(await crypto.subtle.digest("SHA-1", new TextEncoder().encode(s)));
  return [...d.slice(0, 6)].map((x) => x.toString(16).padStart(2, "0")).join("");
}

// ------------------------------------------------------------ Claude
const Plan = z.object({
  posts: z.array(z.object({
    id: z.number(),
    subject: z.string().describe("The concrete thing a photo should show, in a few words: the organism, machine, place, procedure or people doing this work. For an abstract post (policy, cost, a forecast) the real-world thing it is about (for a malaria funding post: bed nets or a village clinic)."),
    queries: z.array(z.string()).describe("3 search terms, each 1-4 plain words that photo libraries really have (\"Anopheles mosquito\", \"tokamak interior\", \"coral spawning\"): the exact subject first, then a close alternative, then the broader real-world thing the post is about (\"coral reef\", \"malaria clinic\"). Never an idea or a feeling."),
    space: z.boolean().describe("True if NASA's photo library is likely to have it (space, Earth from orbit, aviation, NASA labs and tests)."),
  })),
  goal_world: z.array(z.string()).describe("4 search terms (1-4 plain words each) for real photos of this goal's own world: the places, machines, organisms, procedures and people that work on it (for malaria: \"malaria clinic\", \"bed net\", \"Anopheles mosquito\", \"blood smear microscope\"). Different from each other."),
});
const SHOTS = ["lab", "field", "orbit", "people", "object", "micro", "aerial", "place"] as const;
const Pick = z.object({
  k: z.number().describe("Candidate number"),
  tier: z.enum(["subject", "context"]).describe("subject: shows the post's exact thing. context: clearly the right field and setting (a real desalination plant for a membrane story), not the exact thing"),
  score: z.number().describe("1-10 fit, as defined above"),
  shot: z.enum(SHOTS).describe("lab (work in a lab), field (outdoors at work), orbit (space or from space), people (people at work), object (the thing itself), micro (microscope), aerial, place"),
  focal_y: z.number().describe("0-100: how far down the picture the subject sits (50 = middle), for cropping"),
});
const Verdict = z.object({
  items: z.array(z.object({
    id: z.string(),
    picks: z.array(Pick).describe("Up to 3 DIFFERENT photos that pass, best first (a different photo, not a near-duplicate of one already listed). Empty if none passes."),
  })),
});
// Accepted: a subject photo at 7+, or a context photo at 6+ (owner, Dec 26). Never off-topic.
// (A "subject" photo scored 6 is kept as context: it is at least as good as an honest context photo.)
const passes = (x: { tier: string; score: number }) => x.score >= 6;
// Stock libraries (Pixabay, Unsplash) need 7 even as context: their 6s were generic lab stock.
const STOCK = new Set(["pixabay", "unsplash"]);
const tierOf = (x: { tier: string; score: number }): "subject" | "context" => (x.tier === "subject" && x.score >= 7 ? "subject" : "context");
const EDITOR = `You are the photo editor of a credible science magazine. Each item is a news post; pick the candidate photo that a reader would instantly see is ABOUT that post's subject, shown on the post's card and full-screen story.
Keep a photo only if it literally shows the post's subject or its real-world object: the organism, the disease's real carrier, the machine, the instrument, the place, the procedure, or people doing that exact kind of work.
Judge what a non-expert SEES, not the file's title or tags: the subject must be recognisable at a glance, in the frame, without a caption. If a reader could mistake it for something else (an exposed reef flat that reads as a mudflat, a lab that could be any lab, a landscape where the subject is a speck), score it 5 or less. Match the subject, not the topic words: for "coral genetics after bleaching" a recognisable coral colony scores high, a wide shore scene scores low.
Reject (-1) without exception: cartoons, illustrations, 3D renders and CGI "science art" (glowing DNA, glowing brains, particle fields), infographics, charts, diagrams, document scans, logos; any visible text, captions or watermarks; posed stock portraits; anything misleading (a virus for a parasite, the wrong organ, disease or machine); blurry, dark or low-quality photos.
Two tiers. "subject": the photo shows the post's exact thing. "context": it clearly shows the right field and setting (for a desalination membrane result, a real desalination plant or its membrane racks; for a malaria drug-resistance result, a real malaria clinic or blood test). Context is NOT stock that merely looks sciencey: generic pipettes, test tubes, vials or sample racks, pills, gloved hands holding a tube, a glowing screen, a random lab bench. Those score 4 or less unless the post is literally about that object (owner, Dec 26).
Score: 9-10 shows exactly the subject; 7-8 clearly shows the subject or its real world; 6 a clear, honest context photo; 4-5 loosely related; 1-3 unrelated. A beautiful but unrelated photo scores at most 3.
A paper's own figure (marked "figure") may be used when it is photographic (a photo, micrograph, device or field image), even with small panel letters; reject plots, charts, schematics and figures full of text.
Variety: list up to 3 different photos per item, best first; prefer different kinds of shot, and ones unlike this goal's last shots.`;

// ------------------------------------------------------------ run
async function run(slug?: string) {
  const since = new Date(Date.now() - WINDOW_DAYS * DAY).toISOString();
  // Only posts never looked at: any media record, picture or none, means the one attempt was made.
  const waiting = (m: Post["media"]) => !m;
  const goals = await db(`goals?status=eq.ready&select=id,slug,name${slug ? `&slug=eq.${encodeURIComponent(slug)}` : ""}`);
  const posts: (Post & { goal_id: number })[] = await db(`posts?kind=neq.mapped&created_at=gte.${since}&select=id,goal_id,kind,headline,plain_headline,body,node_key,created_at,media,sources&order=created_at.desc&limit=2000`);
  // The goal with the most posts still waiting (or the one asked for).
  const count = (gid: number) => posts.filter((p) => p.goal_id === gid && waiting(p.media)).length;
  // deno-lint-ignore no-explicit-any
  const g = (goals as any[]).sort((a, b) => count(b.id) - count(a.id))[0];
  if (!g || (!slug && !count(g.id))) return { note: "every recent post has been looked at" };
  const mine = posts.filter((p) => p.goal_id === g.id);
  const first = mine.filter((p) => waiting(p.media)).slice(0, ITEMS_PER_RUN);
  if (!first.length) return { slug: g.slug, note: "nothing waiting" };
  const none = { v: 2, none: true, at: new Date().toISOString() };
  const markNone = (id: number, why: string) => db(`posts?id=eq.${id}`, { method: "PATCH", prefer: "return=minimal", body: { media: { ...none, why } } });

  // A source's own picture: no AI. Same size gate; rehosted to R2 like Commons photos.
  const own: string[] = [];
  const todo: typeof first = [];
  for (const p of first) {
    const im = ownImage(p.sources);
    if (!im) { todo.push(p); continue; }
    const full = await load(im.url, 12_000_000).catch(() => null);
    const wh = full && size(full.buf);
    if (!full || !wh || Math.max(...wh) < MIN_LONG_SIDE) { todo.push(p); continue; }   // too small: look for a better one
    const url = await store(`pictures/${g.slug}/${await hash(im.url)}.${full.type === "image/png" ? "png" : "jpg"}`, full.buf, full.type);
    await db(`posts?id=eq.${p.id}`, { method: "PATCH", prefer: "return=minimal", body: { media: { v: 2, kind: "image", url, poster: url, credit: im.credit, license: im.license, source_url: im.source_url, source: "own", tier: "subject", width: wh[0], height: wh[1], focal_y: 40 } } });
    own.push(`${p.id}:own`);
  }
  if (!todo.length) return { slug: g.slug, looked_at: own.length, results: own, left: count(g.id) - own.length };

  // Never repeat a photo anywhere in the recent feed (any goal), and vary this goal's kind of shot.
  const older: Post[] = await db(`posts?goal_id=eq.${g.id}&kind=neq.mapped&select=id,media&order=created_at.desc&limit=80`);
  const used = new Set(posts.filter((p) => !todo.some((t) => t.id === p.id)).flatMap((p) => [p.media?.source_url, ...((p.media?.alts as { source_url?: string }[] | undefined) ?? []).map((a) => a.source_url)]).map((u) => String(u ?? "")).filter(Boolean));
  const lastShots = older.map((p) => p.media?.shot).filter(Boolean).slice(0, 4);

  const plan = (await claude.beta.messages.stream({
    model: MODEL, max_tokens: 8000, output_config: { effort: "low", format: betaZodOutputFormat(Plan) },
    messages: [{ role: "user", content: `Plan one photo search per post for a science news feed.\nGoal: ${g.name}\nPosts:\n${todo.map((p) => `[${p.id}] (${p.kind}) ${p.plain_headline || p.headline}. ${String(p.body ?? "").split(/(?<=\.)\s/)[0].slice(0, 220)}`).join("\n")}` }],
  }).finalMessage().then(track)).parsed_output;
  if (!plan) { for (const p of todo) await markNone(p.id, "no plan"); return { slug: g.slug, note: "no plan", results: own }; }

  const errors: string[] = [];
  const items = todo.map((p) => ({ post: p, plan: plan.posts.find((x: { id: number }) => x.id === p.id) })).filter((x) => x.plan);
  // A post the plan left out has had its attempt.
  for (const p of todo) if (!items.some((it) => it.post.id === p.id)) await markNone(p.id, "not planned");
  const taken = new Set<string>();
  const cands: Cand[][] = [];
  for (const it of items) {   // one item at a time: gentle on the libraries
    const list: Cand[] = [];
    const add = async (f: () => Promise<Cand[]>) => { try { for (const c of await f()) if (!used.has(c.source_url) && !list.some((x) => x.source_url === c.source_url)) list.push(c); } catch (e) { errors.push(e instanceof Error ? e.message : String(e)); } };
    const qs = it.plan!.queries.length ? it.plan!.queries.slice(0, 3) : [it.plan!.subject];
    // Every source for the exact subject, then the alternatives until there are enough to choose from.
    // The exact subject from every source; the broad real-world subject (the last query) from Commons,
    // which has real photos of real places, labs and machines; the middle query only if still short.
    const [exact, ...rest] = qs, broad = rest.length ? rest[rest.length - 1] : null, mid = rest.length > 1 ? rest[0] : null;
    if (it.plan!.space) await add(() => nasa(exact));
    await add(() => commons(exact));
    await add(() => pixabay(exact));
    await add(() => unsplash(exact));
    if (broad) { await add(() => commons(broad)); if (it.plan!.space) await add(() => nasa(broad)); }
    if (mid && list.length < 8) await add(() => commons(mid));
    await add(() => openverse(exact));
    if (broad && list.length < 9) await add(() => openverse(broad));
    await add(() => paperFigures(it.post.sources));
    cands.push(list.slice(0, 12));
  }
  // A shared pool of real photos of the goal's own world (its clinics, labs, machines, field sites):
  // any post in this run may use one as context, judged against that post; never one used before.
  const pool: Cand[] = [];
  const space = items.some((it) => it.plan!.space);
  for (const q of (plan.goal_world ?? []).slice(0, 4)) {
    try { for (const c of [...(space ? await nasa(q).catch(() => []) : []), ...await commons(q)]) if (!used.has(c.source_url) && !pool.some((x) => x.source_url === c.source_url) && !cands.flat().some((x) => x.source_url === c.source_url)) pool.push(c); } catch (e) { errors.push(e instanceof Error ? e.message : String(e)); }
  }
  pool.splice(14);

  // Claude looks at small previews of every candidate, in one call.
  // deno-lint-ignore no-explicit-any
  const content: any[] = [{ type: "text", text: `${EDITOR}\nThis goal's last shots: ${lastShots.join(", ") || "none yet"}.` }];
  // A preview the judge can't take (over ~8000 px on a side) is dropped, not sent: it would fail the whole call.
  const fits = (pv: { buf: Uint8Array; type: string } | null) => { const wh = pv && size(pv.buf); return pv && wh && Math.max(...wh) <= 7900 ? pv : null; };
  const previews = await Promise.all(cands.map((list) => Promise.all(list.map((c) => load(c.preview, c.source === "openverse" ? 4_000_000 : 1_500_000).then(fits)))));
  const poolPv = await Promise.all(pool.map((c) => load(c.preview, 1_500_000).then(fits)));
  items.forEach((it, i) => {
    content.push({ type: "text", text: `\nItem ${i}: "${it.post.plain_headline || it.post.headline}" (subject: ${it.plan!.subject})` });
    cands[i].forEach((c, k) => { const pv = previews[i][k]; if (pv) { content.push({ type: "text", text: `Item ${i}, candidate ${k}${c.figure ? " (figure from the cited paper)" : ""}` }); content.push({ type: "image", source: { type: "base64", media_type: pv.type, data: b64(pv.buf) } }); } });
    if (!previews[i].some(Boolean)) content.push({ type: "text", text: "(no candidates)" });
  });
  if (poolPv.some(Boolean)) {
    content.push({ type: "text", text: `\nShared pool: real photos of this goal's world. Any item may pick one (k = 100 + pool number) when it honestly fits THAT item as context (score it against the item), but each pool photo can go to one item only.` });
    pool.forEach((_c, j) => { const pv = poolPv[j]; if (pv) { content.push({ type: "text", text: `Pool ${j} (k = ${100 + j})` }); content.push({ type: "image", source: { type: "base64", media_type: pv.type, data: b64(pv.buf) } }); } });
  }
  content.push({ type: "text", text: "Answer with one entry per item; id = the item number; picks = up to 3 different passing photos, best first (own candidates k = 0.., pool k = 100..)." });
  let verdict: z.infer<typeof Verdict> | null = null;
  if (previews.some((l) => l.some(Boolean)) || poolPv.some(Boolean)) {
    try {
      verdict = (await claude.beta.messages.stream({ model: MODEL, max_tokens: 8000, output_config: { effort: "low", format: betaZodOutputFormat(Verdict) }, messages: [{ role: "user", content }] }).finalMessage().then(track)).parsed_output;
    } catch (e) { errors.push(`judge: ${e instanceof Error ? e.message.slice(0, 160) : e}`); }
  }

  // Fetch, size-check and store one accepted candidate; null if it fails the gate.
  const keep = async (c: Cand, v: z.infer<typeof Pick>) => {
    if (taken.has(c.source_url)) return null;
    // never store a picture without a credit, whatever its source
    if (!String(c.credit ?? "").replace(/\b(via|on)\b.*$/i, "").trim()) { errors.push(`no credit ${c.source}: ${c.url.slice(0, 80)}`); return null; }
    const full = (await load(c.url)) ?? (c.source === "nasa" ? await load(c.url.replace("~large.", "~orig."), 12_000_000) : null);
    const wh = full && size(full.buf);
    if (!full || !wh || Math.max(...wh) < (c.figure ? MIN_FIGURE_SIDE : MIN_LONG_SIDE)) { errors.push(`gate ${c.source}: ${!full ? "did not load" : !wh ? "unknown size" : `${wh[0]}x${wh[1]}`} ${c.url.slice(0, 80)}`); return null; }
    const url = c.rehost ? await store(`pictures/${g.slug}/${await hash(c.url)}.${full.type === "image/png" ? "png" : "jpg"}`, full.buf, full.type) : c.url;
    if (c.ping) fetch(c.ping, { headers: { Authorization: `Client-ID ${UNSPLASH}` } }).then((r) => r.body?.cancel()).catch(() => {});
    taken.add(c.source_url);
    return { kind: "image", url, poster: url, credit: c.credit, license: c.license, source_url: c.source_url, source: c.source, score: v.score, tier: v.tier, shot: v.shot, focal_y: Math.max(0, Math.min(100, Math.round(v.focal_y))), width: wh[0], height: wh[1] };
  };
  const out: string[] = [...own];
  for (let i = 0; i < items.length; i++) {
    const { post, plan: pl } = items[i];
    const v = verdict?.items.find((x) => String(x.id).replace(/\D/g, "") === String(i));
    if (!verdict && (previews[i].some(Boolean) || poolPv.some(Boolean))) { await markNone(post.id, "judge failed"); out.push(`${post.id}:judge failed`); continue; }   // one attempt only
    const at = (k: number) => (k >= 100 ? (poolPv[k - 100] ? pool[k - 100] : null) : previews[i][k] ? cands[i][k] : null);
    const good = (v?.picks ?? []).filter((x) => passes(x) && x.k >= 0 && at(x.k) && (x.score >= 7 || !STOCK.has(at(x.k)!.source))).map((x) => ({ ...x, tier: tierOf(x) }));
    const kept: Record<string, unknown>[] = [];
    for (const x of good) {
      if (kept.length >= 3) break;
      try { const m = await keep(at(x.k)!, x); if (m) kept.push(m); } catch (e) { errors.push(e instanceof Error ? e.message.slice(0, 120) : String(e)); }
    }
    const media: Record<string, unknown> = kept.length ? { v: 2, ...kept[0], alts: kept.slice(1) } : none;
    await db(`posts?id=eq.${post.id}`, { method: "PATCH", prefer: "return=minimal", body: { media, image_query: pl!.queries[0]?.slice(0, 80) ?? null } });
    out.push(`${post.id}:${kept.length ? kept.map((m) => `${m.source}/${m.tier}/${m.score}`).join("+") : "none"} [${cands[i].map((c) => c.source[0]).join("")}+${poolPv.filter(Boolean).length}pool|${previews[i].filter(Boolean).length} seen|${(v?.picks ?? []).map((x) => `${x.k}:${x.tier[0]}${x.score}`).join(",") || "-"}] ${pl!.queries[0] ?? ""}`);
  }
  return { slug: g.slug, looked_at: items.length, results: out, left: count(g.id) - out.length, errors: [...new Set(errors)].slice(0, 4) };
}

Deno.serve(async (req) => {
  if (req.method !== "POST") return json({ error: "POST only" }, 405);
  if (!ADMIN || req.headers.get("x-parallax-admin") !== ADMIN) return json({ error: "not allowed" }, 403);
  const body = await req.json().catch(() => ({}));
  try {
    return json(await run(typeof body.slug === "string" ? body.slug : undefined));
  } catch (e) {
    console.error("media failed:", e instanceof Error ? e.message : e);
    return json({ error: e instanceof Error ? e.message.slice(0, 200) : "failed" }, 500);
  }
});
