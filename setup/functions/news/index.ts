// PARALLAX news — Supabase Edge Function named `news` (no AI).
//
// Official news for the goals: agencies, labs, health bodies, companies and university press offices,
// read from their own free RSS/Atom feeds (list: news_feeds, setup/schema-news.sql; measured in
// docs/news-feeds/FEEDS.md). Items that match a goal are kept in news_items; the goal's next pulse check
// reads them next to its new papers, and a post they lead to goes through the same claim check, worded
// as the organisation's statement ("NASA says ...").
//
// Rules: only public feeds, read as an honest bot (ParallaxFeeds) that obeys robots.txt; conditional
// requests (ETag / Last-Modified), so an unchanged feed costs one small request. We keep the headline,
// link, date and the feed's summary, plus the linked page's text for the check; nothing is shown as is.
//
//   POST {}                    read every active feed (hourly, cron parallax-news)
//   POST {"probe": true}       read every feed and report what would be kept, saving nothing
//   POST {"action": "dates"}   date up to ~2,000 papers (papers.published_on): Crossref, arXiv, PubMed
// Pause switch (feeds and their use in pulse; paper dates go on): update news_settings set paused = true;
// Header x-parallax-admin: <ADMIN_TOKEN>.

const SB = Deno.env.get("SUPABASE_URL")!;
const SRK = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const ADMIN = Deno.env.get("ADMIN_TOKEN") ?? "";
// The usual form for a named bot (some sites refuse requests that don't start with "Mozilla/5.0 (compatible;").
const UA = "Mozilla/5.0 (compatible; ParallaxFeeds/1.0; +https://parallaxprogress.com)";
// At most this many new items a day across all goals, and per goal, so the claim checks they can lead to
// stay small (each check is about $0.005-0.01; a pulse check makes at most 3 posts).
const DAILY_CAP = Number(Deno.env.get("NEWS_DAILY_CAP") ?? "20");
const GOAL_DAILY_CAP = 3;
const MAX_AGE_DAYS = 10; // older items are not news any more
// Agencies, labs, regulators and health bodies publish less often and their steps matter longer (QA, Dec 29:
// F4E's ITER port-plug item of Dec 17 fell outside 10 days).
const SLOW_KINDS = new Set(["agency", "lab", "regulator", "health"]);
const maxAgeDays = (f: { kind: string }) => (SLOW_KINDS.has(f.kind) ? 21 : MAX_AGE_DAYS);
const DAY = 86_400_000;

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

async function get(url: string, headers: Record<string, string> = {}, ms = 20000) {
  return await fetch(url, { redirect: "follow", signal: AbortSignal.timeout(ms), headers: { "User-Agent": UA, ...headers } });
}

async function pool<T, R>(items: T[], size: number, fn: (x: T) => Promise<R>): Promise<R[]> {
  const out: R[] = new Array(items.length);
  let next = 0;
  await Promise.all(Array.from({ length: Math.min(size, items.length) }, async () => {
    while (next < items.length) { const i = next++; out[i] = await fn(items[i]); }
  }));
  return out;
}

// ---------------------------------------------------------------- robots.txt
// The rules for our user agent (or "*"), longest match wins, Allow beats Disallow on a tie.
const robotsCache = new Map<string, { allow: string[]; disallow: string[] } | null>();
async function allowed(url: string): Promise<boolean> {
  const u = new URL(url);
  if (!robotsCache.has(u.host)) {
    let rules: { allow: string[]; disallow: string[] } | null = null;
    try {
      const r = await get(`${u.protocol}//${u.host}/robots.txt`, {}, 10000);
      if (r.ok) {
        const groups: { agents: string[]; allow: string[]; disallow: string[] }[] = [];
        let cur: (typeof groups)[number] | null = null, lastWasAgent = false;
        for (const raw of (await r.text()).split(/\r?\n/)) {
          const line = raw.replace(/#.*/, "").trim();
          const m = line.match(/^([a-z-]+)\s*:\s*(.*)$/i);
          if (!m) continue;
          const [k, v] = [m[1].toLowerCase(), m[2].trim()];
          if (k === "user-agent") {
            if (!cur || !lastWasAgent) { cur = { agents: [], allow: [], disallow: [] }; groups.push(cur); }
            cur.agents.push(v.toLowerCase()); lastWasAgent = true;
          } else {
            lastWasAgent = false;
            if (!cur) continue;
            if (k === "allow" && v) cur.allow.push(v);
            if (k === "disallow" && v) cur.disallow.push(v);
          }
        }
        const mine = groups.filter((g) => g.agents.some((a) => a !== "*" && "parallaxfeeds".includes(a)));
        const pick = mine.length ? mine : groups.filter((g) => g.agents.includes("*"));
        rules = { allow: pick.flatMap((g) => g.allow), disallow: pick.flatMap((g) => g.disallow) };
      }
    } catch { /* no robots.txt reachable: allowed */ }
    robotsCache.set(u.host, rules);
  }
  const rules = robotsCache.get(u.host);
  if (!rules) return true;
  const path = u.pathname + u.search;
  const hit = (p: string) => {
    const rx = new RegExp("^" + p.replace(/[.+?^${}()|[\]\\]/g, "\\$&").replace(/\*/g, ".*").replace(/\\\$$/, "$"));
    return rx.test(path) ? p.length : -1;
  };
  const a = Math.max(-1, ...rules.allow.map(hit)), d = Math.max(-1, ...rules.disallow.map(hit));
  return d < 0 || a >= d;
}

// ---------------------------------------------------------------- feeds
type Item = { title: string; url: string; summary: string; published: Date | null; image: string | null };
// One key per item (QA dedupe rule): lower-case host, no tracking parameters, no AMP variant, no trailing slash.
function normUrl(u: string): string {
  try {
    const x = new URL(u);
    x.hostname = x.hostname.toLowerCase().replace(/^amp\./, "");
    x.hash = "";
    for (const k of [...x.searchParams.keys()]) if (/^(utm_|fbclid|gclid|mc_|ref$|amp$|outputType$)/i.test(k)) x.searchParams.delete(k);
    x.pathname = x.pathname.replace(/\/amp\/?$/, "/").replace(/\/+$/, "") || "/";
    return x.toString();
  } catch { return u; }
}
// Recaps and round-ups restate known news (QA: re-announcements make no post).
const RECAP = /year in review|\b(19|20)\d\d in review|look(ing)? back|recap|round-?up|highlights of|top \d+|best of|this week in|weekly digest|newsletter|\bapod\b/i;
const decode = (s: string) => s.replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, "$1").replace(/<[^>]+>/g, " ")
  .replace(/&#(\d+);/g, (_, n) => String.fromCodePoint(Number(n))).replace(/&#x([0-9a-f]+);/gi, (_, n) => String.fromCodePoint(parseInt(n, 16)))
  .replace(/&nbsp;/g, " ").replace(/&quot;/g, '"').replace(/&apos;|&#39;/g, "'").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&")
  .replace(/\s+/g, " ").trim();
function parseFeed(xml: string, base: string): Item[] {
  const out: Item[] = [];
  for (const m of xml.matchAll(/<(item|entry)\b[\s\S]*?<\/\1>/g)) {
    const b = m[0];
    const tag = (name: string) => b.match(new RegExp(`<${name}\\b[^>]*>([\\s\\S]*?)</${name}>`))?.[1] ?? "";
    // Atom links are attributes; RSS links are text (RDF/RSS 1.0 too).
    const href = b.match(/<link\b[^>]*rel="alternate"[^>]*href="([^"]+)"/)?.[1] ?? b.match(/<link\b[^>]*href="([^"]+)"/)?.[1] ?? (decode(tag("link")) || decode(tag("guid")));
    const when = decode(tag("pubDate") || tag("published") || tag("dc:date") || tag("updated"));
    const d = when ? new Date(when) : null;
    const title = decode(tag("title")).slice(0, 300);
    let url = "";
    try { url = new URL(href.trim(), base).toString(); } catch { continue; }
    if (!title || !/^https?:/.test(url)) continue;
    // The item's own picture (media:content / media:thumbnail / an image enclosure), so the post needs no made one.
    const img = b.match(/<media:(?:content|thumbnail)\b[^>]*url="([^"]+)"/)?.[1] ?? b.match(/<enclosure\b[^>]*type="image\/[^"]*"[^>]*url="([^"]+)"/)?.[1] ?? b.match(/<enclosure\b[^>]*url="([^"]+\.(?:jpe?g|png|webp))"/i)?.[1] ?? null;
    let image: string | null = null;
    try { image = img ? new URL(img.replace(/&amp;/g, "&"), base).toString() : null; } catch { /* none */ }
    out.push({ title, url: normUrl(url), summary: decode(tag("description") || tag("summary") || tag("content")).slice(0, 1500), published: d && !isNaN(+d) ? d : null, image });
  }
  return out;
}

// The text of a news page, for the claim check: the <article> element if it holds the story. Otherwise (ESA:
// the first <article> is a 62-character related-story card) only the page's own paragraphs: <p> of 60+
// characters outside asides, menus, modals and blocks named related, teaser, more, promo, card, cookie or share,
// so a number or quote from another story on the page can't pass as this release's (QA, Dec 29).
const SKIP_TAG = new Set(["aside", "nav", "header", "footer", "figure", "figcaption", "form", "button", "dialog"]);
const SKIP_CLASS = /related|teaser|more|promo|card|cookie|share|social|modal|newsletter|subscribe|sidebar|menu|breadcrumb|gallery|caption|credit|banner|footer|header/i;
// Site boilerplate that sits in plain paragraphs (ESA: "Subscribe to our newsletter ...").
const BOILER = /subscribe|newsletter|sign up|cookies?\b|follow us|chatbot|all rights reserved|privacy (policy|notice)|terms of use|share this/i;
const VOID = new Set(["br", "img", "hr", "input", "meta", "link", "source", "wbr", "area", "col", "embed", "param", "track"]);
function ownParagraphs(html: string): string {
  const out: string[] = [];
  const stack: boolean[] = []; // true = inside a skipped block
  let para: string[] | null = null;
  for (const m of html.matchAll(/<(\/?)([a-zA-Z][a-zA-Z0-9-]*)([^>]*)>|([^<]+)/g)) {
    if (m[4] !== undefined) { if (para && !stack.includes(true)) para.push(m[4]); continue; }
    const close = m[1] === "/", tag = m[2].toLowerCase(), attrs = m[3] ?? "";
    if (VOID.has(tag) || attrs.trim().endsWith("/")) continue;
    if (!close) {
      const cls = (attrs.match(/\b(?:class|id)="([^"]*)"/g) ?? []).join(" ");
      stack.push(SKIP_TAG.has(tag) || SKIP_CLASS.test(cls));
      if (tag === "p") para = [];
    } else {
      if (tag === "p" && para) { const t = decode(para.join(" ")); if (t.length >= 60 && !BOILER.test(t)) out.push(t); para = null; }
      stack.pop();
    }
  }
  return out.join("\n");
}
async function pageText(url: string): Promise<string> {
  try {
    if (!(await allowed(url))) return "";
    const r = await get(url, { Accept: "text/html" }, 15000);
    if (!r.ok || !(r.headers.get("content-type") ?? "").includes("html")) return "";
    const h = (await r.text()).slice(0, 2_000_000).replace(/<script[\s\S]*?<\/script>|<style[\s\S]*?<\/style>|<!--[\s\S]*?-->/gi, " ");
    const art = h.match(/<article\b[\s\S]*?<\/article>/i)?.[0];
    if (art && decode(art.replace(/<(nav|aside|header|footer)\b[\s\S]*?<\/\1>/gi, " ")).length >= 400) return decode(art.replace(/<(nav|aside|header|footer)\b[\s\S]*?<\/\1>/gi, " ")).slice(0, 6000);
    const scope = h.match(/<main\b[\s\S]*<\/main>/i)?.[0] ?? h.match(/<body\b[\s\S]*<\/body>/i)?.[0] ?? h;
    return ownParagraphs(scope).slice(0, 6000);
  } catch { return ""; }
}

// ---------------------------------------------------------------- goals' words
// Which goal an item is about. Headlines are short and general ("New brain for Galileo"), so the archive
// search words the other functions use match far too much here (tested Dec 29: "Mars" matched "Marshall
// Scholars"). Each goal has a short reviewed list of words that name its subject, plus the phrases already
// validated for its problems (node_evidence grants terms). A goal without a list (a new one) uses the
// distinctive words of its name, as whole words.
const NEWS_WORDS: Record<string, string> = {
  "moon-base": String.raw`\bartemis\b|\blunar\b|\bmoon\b|\bclps\b`,
  "mars": String.raw`\bmars\b|\bmartian\b`,
  "fusion": String.raw`\bfusion\b|tokamak|stellarator|\biter\b|\bnif\b|inertial confinement`,
  "small-modular-reactors": String.raw`\bsmrs?\b|small modular|micro-?reactors?|advanced reactors?|nuclear reactors?|\breactor (design|licen[cs]e|construction|permit)`,
  "human-connectome": String.raw`connectom|brain map|wiring diagram|whole[- ]brain|neural circuits?\b`,
  "life-beyond-earth": String.raw`biosignature|technosignature|habitab|exoplanet|\beuropa\b|enceladus|astrobiolog|extraterrestrial|life beyond|alien life`,
  "planetary-defense": String.raw`asteroid|near[- ]earth object|planetary defen[cs]e|apophis|\bdart\b|\bhera\b|\bcomets?\b|impact hazard`,
  "clean-orbits": String.raw`debris|space junk|deorbit|space sustainab|collision avoid`,
  "space-solar-power": String.raw`space[- ]based solar|space solar|solar power satellite|power beaming|beamed power|wireless power`,
  // Starship's booster is named without "Starship" in headlines ("SpaceX Super Heavy Booster Heads to Launch Pad").
  "reusable-rockets": String.raw`reusab|booster (landing|recovery|catch|reuse|reflight)|starship|super heavy|new glenn|neutron rocket|falcon (9|heavy)|first[- ]stage (landing|recovery|reuse)`,
  "useful-quantum-computing": String.raw`quantum comput|qubits?\b|quantum processor`,
  "quantum-internet": String.raw`quantum network|quantum internet|entanglement distribution|quantum key distribution|quantum memor|quantum repeater|quantum communication`,
  "room-temperature-superconductors": String.raw`superconduct`,
  "solid-state-batteries": String.raw`solid[- ]state batter|solid electrolyte|lithium[- ]metal`,
  "grid-storage": String.raw`grid[- ](scale )?storage|energy storage|long[- ]duration storage|battery storage|flow batter`,
  "humanoid-robots": String.raw`humanoid|legged robot|bipedal|\bbiped`,
  "carbon-removal": String.raw`carbon removal|carbon dioxide removal|direct air capture|\bcdr\b|co2 removal|carbon capture`,
  "clean-air": String.raw`air quality|air pollution|\bpm2\.5\b|\bsmog\b|clean air`,
  "clean-water": String.raw`drinking water|clean water|safe water|sanitation|desalinat|water access`,
  "earthquake-early-warning": String.raw`earthquake|seismic|shakealert|\bquakes?\b`,
  "feed-ten-billion": String.raw`food security|crop yield|\bcrops?\b|famine|hunger|fertili[sz]er|agricultur|food production`,
  "restore-coral-reefs": String.raw`\bcorals?\b|\breefs?\b|bleaching`,
  "end-malaria": String.raw`malaria|mosquito`,
  "end-tuberculosis": String.raw`tuberculosis|\btb\b`,
  "end-superbugs": String.raw`antimicrobial|antibiotic|superbug|\bamr\b|drug[- ]resistant|resistant (bacteria|infection)`,
  "stop-pandemics": String.raw`pandemic|outbreak|\bh5n1\b|bird flu|avian (flu|influenza)|\bmpox\b|ebola|marburg|nipah|pathogen surveillance|genomic surveillance`,
  "end-alzheimers": String.raw`alzheimer|dementia|amyloid`,
  "slow-aging": String.raw`\baging\b|\bageing\b|longevity|lifespan|healthspan|senescen`,
  "cancer-blood-test": String.raw`liquid biopsy|multi-cancer|cancer (screening|detection|blood test)|early detection of cancer|blood test`,
  "restore-sight": String.raw`\bblind|retina|vision loss|restor\w* (sight|vision)|glaucoma|macular|optic nerve`,
  "spinal-cord-repair": String.raw`spinal cord|paralys|paraplegi|tetraplegi|quadriplegi`,
  "brain-computer-interfaces": String.raw`brain[- ]computer|brain implant|neuroprosthe|\bbci\b|neural implant`,
};
const WEAK = new Set(("a an the of on in to for from with that and or can do most every everyone everyday world worldwide global free end ending " +
  "finding beyond earth life space human humans people living permanent base cheap safe clean healthy restored restoring cleared dangerous " +
  "removing billions tons air city cities work power grid useful solve problems stopping before they spread early full map fully cure repairing").split(" "));
const words = (q: string) => q.replace(/['’]s\b/g, "").replace(/[^\p{L}\p{N}\s-]/gu, " ").split(/\s+/).filter(Boolean).map((w) => w.toLowerCase());
type GoalWords = { id: number; slug: string; rx: RegExp; phrases: string[] };
async function goalWords(): Promise<GoalWords[]> {
  const goals: { id: number; slug: string; name: string }[] = await db("goals?status=eq.ready&review=eq.approved&select=id,slug,name");
  const ev = await db("node_evidence?source=eq.grants&select=goal_id,extra&limit=5000").catch(() => []);
  return goals.map((g) => {
    const own = words(g.name).filter((w) => w.length >= 4 && !WEAK.has(w)).map((w) => `\\b${w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}\\b`);
    const rx = new RegExp(NEWS_WORDS[g.slug] ?? (own.join("|") || "$^"), "i");
    const phrases = [...new Set(ev.filter((e: { goal_id: number }) => e.goal_id === g.id).map((e: { extra: { terms?: string } }) => e.extra?.terms).filter(Boolean))] as string[];
    // Only phrases that name the subject themselves ("lunar habitat", not "grid integration").
    return { id: g.id, slug: g.slug, rx, phrases: phrases.filter((p) => rx.test(p)) };
  });
}
// A feed about one goal: every item is a candidate (the check decides). A feed about several goals or many
// subjects: the goal's words in the headline, or one of its phrases in the headline or summary.
// A feed's goals are its main goals, not its only ones: NASA's Artemis feed carried "SpaceX Super Heavy Booster
// Heads to Launch Pad", which is reusable-rockets news too (re-test 5). Another goal gets the item when its words
// are in the headline.
// Every item needs the goal's words (QA, Dec 29: IBM Research's feed, scoped to quantum computing, gave an AI
// post). In a feed scoped to the goal they may be in the headline or the summary; elsewhere in the headline.
function matches(g: GoalWords, feedGoals: string[] | null, it: Item): boolean {
  if (feedGoals?.includes(g.slug)) return g.rx.test(`${it.title} ${it.summary}`) || g.phrases.some((p) => `${it.title} ${it.summary}`.toLowerCase().includes(p.toLowerCase()));
  if (feedGoals) return g.rx.test(it.title);
  const text = `${it.title} ${it.summary}`.toLowerCase();
  return g.rx.test(it.title) || g.phrases.some((p) => text.includes(p.toLowerCase()));
}
// Worth a check (dry run, Dec 29: the 20-item cap filled with talks, pictures of the day and field reports
// while real milestones waited). Talks, interviews, pictures, events, explainers, appointments, finance
// notices and question headlines are skipped; items that report something done or decided go first.
const LOW = /\b(tedx?|talks?|podcast|conversation|interview|q&a|picture of the (day|week)|image of the (day|week)|photos?|gallery|videos?|webinar|livestream|field report|events?|conference|gathering|summit|symposium|workshop|yearbook|statistical|newsletter|guidance|consultation|jobs?|hiring|appoint\w*|named|scholars?|fellows?|fellowship|prize|a minute with|meet the|spotlight|explainer|how to|what is|offering|shares|stock|earnings|quarter|webcast|students?|education|outreach|anniversary|celebrat\w*|holiday|coverage|media advisory|invites? media|media (accreditation|invit\w*)|watch live|to air|broadcast|exhibit\w*)\b|\?\s*$/i;
const ACT = /\b(launch\w*|land(s|ed|ing)|test(s|ed|ing)?|tanking|fir(es|ed|ing)|achiev\w*|criticality|approv\w*|clear(s|ed)|licen[cs]\w*|permit\w*|complet\w*|deliver\w*|arriv\w*|install\w*|assembl\w*|stack\w*|roll(s|ed)? out|rollout|result\w*|trial|phase [1-3i]+|demonstrat\w*|detect\w*|discover\w*|measur\w*|fail\w*|delay\w*|cancel\w*|scrub\w*|anomal\w*|recover\w*|dock\w*|deploy\w*|break(s)? ground|construction|begins|starts|reach(es|ed)|record)\b/i;
const ACTOR_KINDS = new Set(["regulator", "agency", "health", "lab"]);
const score = (f: Feed, it: Item) => (ACT.test(it.title) ? 2 : 0) + (ACTOR_KINDS.has(f.kind) ? 1 : 0) + (f.goals?.length ? 1 : 0);
const FEED_DAILY_CAP = 2; // no single feed fills the day

const norm = (t: string) => t.toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();

type Feed = { id: number; name: string; url: string; kind: string; goals: string[] | null; etag: string | null; last_modified: string | null };

async function readFeeds(probe: boolean, force = false) {
  // One switch pauses everything (QA): update news_settings set paused = true;
  const st = (await db("news_settings?id=eq.1&select=paused").catch(() => []))?.[0];
  if (st?.paused && !probe && !force) return { paused: true };
  const feeds: Feed[] = await db("news_feeds?active=eq.true&select=id,name,url,kind,goals,etag,last_modified&order=id.asc");
  const gw = await goalWords();
  const today = new Date(new Date().toISOString().slice(0, 10)).toISOString();
  const recent: { goal_id: number; feed_id: number; url: string; title: string; created_at: string }[] = await db(`news_items?created_at=gte.${new Date(Date.now() - 30 * DAY).toISOString()}&select=goal_id,feed_id,url,title,created_at&limit=5000`);
  const haveUrl = new Set(recent.map((r) => `${r.goal_id} ${r.url}`));
  const haveTitle = new Set(recent.map((r) => `${r.goal_id} ${norm(r.title)}`));
  const perGoal = new Map<number, number>();
  for (const r of recent) if (r.created_at >= today) perGoal.set(r.goal_id, (perGoal.get(r.goal_id) ?? 0) + 1);
  let left = DAILY_CAP - recent.filter((r) => r.created_at >= today).length;

  const report: Record<string, unknown>[] = [];
  const fresh: { feed: Feed; goal: GoalWords; it: Item }[] = [];
  const validators = new Map<number, { status: string; etag?: string | null; lm?: string | null }>();
  const results = await pool(feeds, 6, async (f) => {
    if (!(await allowed(f.url))) return { f, status: "robots.txt disallows", items: [] as Item[] };
    try {
      const h: Record<string, string> = { Accept: "application/rss+xml, application/atom+xml, application/xml, text/xml" };
      if (!probe && !force && f.etag) h["If-None-Match"] = f.etag;
      if (!probe && !force && f.last_modified) h["If-Modified-Since"] = f.last_modified;
      const r = await get(f.url, h);
      if (r.status === 304) return { f, status: "304", items: [] as Item[] };
      if (!r.ok) return { f, status: `error ${r.status}`, items: [] as Item[] };
      const items = parseFeed((await r.text()).slice(0, 5_000_000), f.url);
      return { f, status: `200 ${items.length} items`, items, etag: r.headers.get("etag"), lm: r.headers.get("last-modified") };
    } catch (e) {
      return { f, status: `error ${String(e).slice(0, 80)}`, items: [] as Item[] };
    }
  });
  for (const { f, status, items, etag, lm } of results as { f: Feed; status: string; items: Item[]; etag?: string | null; lm?: string | null }[]) {
    validators.set(f.id, { status, etag, lm });
    let kept = 0;
    for (const it of items) {
      if (!it.published || +it.published < Date.now() - maxAgeDays(f) * DAY || +it.published > Date.now() + DAY || RECAP.test(it.title)) continue;
      for (const g of gw) {
        if (!matches(g, f.goals, it) || LOW.test(it.title)) continue;
        if (haveUrl.has(`${g.id} ${it.url}`) || haveTitle.has(`${g.id} ${norm(it.title)}`)) continue;
        haveUrl.add(`${g.id} ${it.url}`); haveTitle.add(`${g.id} ${norm(it.title)}`);
        fresh.push({ feed: f, goal: g, it }); kept++;
      }
    }
    report.push({ feed: f.name, url: f.url, status, kept });
  }
  // Done-or-decided items first, then newest, within the daily caps (all, per goal, per feed); an item a post
  // already cites is not news to us.
  fresh.sort((a, b) => score(b.feed, b.it) - score(a.feed, a.it) || +b.it.published! - +a.it.published!);
  const take: typeof fresh = [];
  // Per feed, distinct stories count (one story kept for two goals is one).
  const perFeed = new Map<number, Set<string>>();
  for (const r of recent) if (r.created_at >= today && r.feed_id) (perFeed.get(r.feed_id) ?? perFeed.set(r.feed_id, new Set()).get(r.feed_id)!).add(r.url);
  for (const x of fresh) {
    if (left <= 0) break;
    if ((perGoal.get(x.goal.id) ?? 0) >= GOAL_DAILY_CAP || (!perFeed.get(x.feed.id)?.has(x.it.url) && (perFeed.get(x.feed.id)?.size ?? 0) >= FEED_DAILY_CAP)) continue;
    const cited = await db(`posts?goal_id=eq.${x.goal.id}&sources=cs.${encodeURIComponent(JSON.stringify([{ url: x.it.url }]))}&select=id&limit=1`).catch(() => []);
    if (cited.length) continue;
    take.push(x); left--; perGoal.set(x.goal.id, (perGoal.get(x.goal.id) ?? 0) + 1); (perFeed.get(x.feed.id) ?? perFeed.set(x.feed.id, new Set()).get(x.feed.id)!).add(x.it.url);
  }
  if (probe) return { feeds: report, would_keep: take.map((x) => ({ goal: x.goal.slug, feed: x.feed.name, score: score(x.feed, x.it), title: x.it.title, url: x.it.url, published: x.it.published })), matched: fresh.length };
  // A feed's ETag / Last-Modified is kept only when this run took every item it matched: otherwise an item held
  // back by a cap would never be read again, because the unchanged feed answers 304 (re-test, Dec 29).
  const left_behind = new Set(fresh.filter((x) => !take.includes(x)).map((x) => x.feed.id));
  for (const [id, v] of validators) {
    const keep = v.etag !== undefined && !left_behind.has(id);
    await db(`news_feeds?id=eq.${id}`, { method: "PATCH", prefer: "return=minimal", body: { last_status: v.status, fetched_at: new Date().toISOString(),
      ...(keep ? { etag: v.etag, last_modified: v.lm ?? null } : v.etag !== undefined ? { etag: null, last_modified: null } : {}) } });
  }
  const texts = await pool(take, 4, (x) => pageText(x.it.url));
  const rows = take.map((x, i) => ({ feed_id: x.feed.id, goal_id: x.goal.id, url: x.it.url, title: x.it.title, summary: x.it.summary || null, page_text: texts[i] || null, image_url: x.it.image, published_at: x.it.published!.toISOString() }));
  if (rows.length) await db("news_items?on_conflict=url,goal_id", { method: "POST", prefer: "return=minimal,resolution=ignore-duplicates", body: rows });
  return { feeds: report.filter((r) => !String(r.status).startsWith("304")), kept: rows.map((r, i) => ({ goal: take[i].goal.slug, title: r.title })), matched: fresh.length };
}

// ---------------------------------------------------------------- paper dates
// The date a paper first appeared: Crossref "created" (when its DOI was registered), arXiv "published"
// (version 1), PubMed's Entrez date. Papers dated by none of them get date_source 'none' (not retried).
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
async function paperDates(limit = 2000) {
  const papers: { id: string; url: string | null }[] = await db(`papers?date_source=is.null&year=gte.2025&select=id,url&order=year.desc&limit=${limit}`);
  const out = new Map<string, { published_on: string | null; date_source: string; date_precision?: string | null }>();
  const PREC = ["", "year", "month", "day"];
  const doiOf = (u: string | null) => u?.match(/doi\.org\/(10\.[^\s?#]+)/i)?.[1] ?? null;
  const arxivOf = (u: string | null) => u?.match(/arxiv\.org\/abs\/([^\s?#v]+)/i)?.[1] ?? u?.match(/10\.48550\/arxiv\.([^\s?#]+)/i)?.[1] ?? null;
  const pmidOf = (u: string | null) => u?.match(/pubmed\.ncbi\.nlm\.nih\.gov\/(\d+)/)?.[1] ?? null;
  const arx = papers.filter((p) => arxivOf(p.url)), pm = papers.filter((p) => !arxivOf(p.url) && pmidOf(p.url));
  const dois = papers.filter((p) => !arxivOf(p.url) && !pmidOf(p.url) && doiOf(p.url));

  // Crossref: 100 DOIs a request. DOIs Crossref doesn't hold (DataCite: Zenodo, figshare) come back missing.
  await pool(Array.from({ length: Math.ceil(dois.length / 100) }, (_, i) => dois.slice(i * 100, i * 100 + 100)), 3, async (chunk) => {
    const byDoi = new Map(chunk.map((p) => [doiOf(p.url)!.toLowerCase(), p.id]));
    const q = new URLSearchParams({ filter: [...byDoi.keys()].map((d) => `doi:${d}`).join(","), rows: "100", select: "DOI,created,published,published-online,published-print,issued" });
    try {
      const r = await get(`https://api.crossref.org/works?${q}`, { Accept: "application/json" }, 30000);
      if (!r.ok) return;
      for (const it of (await r.json()).message?.items ?? []) {
        const id = byDoi.get(String(it.DOI).toLowerCase());
        const d = crossrefDate(it);
        if (id && d) out.set(id, { published_on: d.d, date_source: d.src, date_precision: PREC[Math.min(d.prec, 3)] });
      }
      for (const id of byDoi.values()) if (!out.has(id)) out.set(id, { published_on: null, date_source: "none" });
    } catch { /* try again next run */ }
  });
  // arXiv: 100 ids a request, one request at a time with a pause (arXiv's API terms: 1 request / 3 s).
  for (let i = 0; i < arx.length; i += 100) {
    const chunk = arx.slice(i, i + 100);
    const byId = new Map(chunk.map((p) => [arxivOf(p.url)!.toLowerCase(), p.id]));
    try {
      const r = await get(`https://export.arxiv.org/api/query?id_list=${[...byId.keys()].join(",")}&max_results=100`, {}, 30000);
      if (r.ok) {
        for (const e of (await r.text()).matchAll(/<entry>[\s\S]*?<\/entry>/g)) {
          const id = e[0].match(/<id>https?:\/\/arxiv\.org\/abs\/([^<]+?)(v\d+)?<\/id>/)?.[1]?.toLowerCase();
          const d = e[0].match(/<published>(\d{4}-\d\d-\d\d)/)?.[1];
          if (id && d && byId.has(id)) out.set(byId.get(id)!, { published_on: d, date_source: "arxiv", date_precision: "day" });
        }
        for (const id of byId.values()) if (!out.has(id)) out.set(id, { published_on: null, date_source: "none" });
      }
    } catch { /* next run */ }
    if (i + 100 < arx.length) await new Promise((res) => setTimeout(res, 3100));
  }
  // PubMed: 200 ids a request; the Entrez date is when the record entered PubMed.
  for (let i = 0; i < pm.length; i += 200) {
    const chunk = pm.slice(i, i + 200);
    const byId = new Map(chunk.map((p) => [pmidOf(p.url)!, p.id]));
    try {
      const r = await get(`https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=pubmed&retmode=json&id=${[...byId.keys()].join(",")}`, {}, 30000);
      if (r.ok) {
        const res = (await r.json()).result ?? {};
        for (const [pmid, id] of byId) {
          const x = res[pmid] ?? {};
          const ent = (x.history ?? []).find((h: { pubstatus: string }) => h.pubstatus === "entrez")?.date;
          const d = earliest([pubmedDate(x.epubdate, "pubmed-epub"), pubmedDate(x.pubdate, "pubmed-print"), pubmedDate(ent, "pubmed-entrez")]);
          out.set(id, d ? { published_on: d.d, date_source: d.src, date_precision: PREC[Math.min(d.prec, 3)] } : { published_on: null, date_source: "none" });
        }
      }
    } catch { /* next run */ }
    await new Promise((res) => setTimeout(res, 400)); // NCBI: at most 3 requests a second without a key
  }
  // Papers with no DOI, arXiv or PubMed link can't be dated here.
  for (const p of papers) if (!doiOf(p.url) && !arxivOf(p.url) && !pmidOf(p.url)) out.set(p.id, { published_on: null, date_source: "none" });
  const rows = [...out].map(([id, v]) => ({ id, date_precision: null, ...v }));
  for (let i = 0; i < rows.length; i += 500) await db("rpc/parallax_set_paper_dates", { method: "POST", body: { dates: rows.slice(i, i + 500) } });
  const tally: Record<string, number> = {};
  for (const r of rows) tally[r.date_source] = (tally[r.date_source] ?? 0) + 1;
  return { looked_at: papers.length, dated: rows.filter((r) => r.published_on).length, tally };
}

Deno.serve(async (req) => {
  if (req.method !== "POST") return json({ error: "POST only" }, 405);
  if (!ADMIN || req.headers.get("x-parallax-admin") !== ADMIN) return json({ error: "not allowed" }, 403);
  try {
    // deno-lint-ignore no-explicit-any
    const body: any = await req.json().catch(() => ({}));
    if (body.action === "dates") return json(await paperDates(Math.min(Number(body.limit) || 2000, 3000)));
    // {"force": true}: one run while paused, for a test (pulse uses the items only in dry runs until unpaused).
    return json(await readFeeds(body.probe === true, body.force === true));
  } catch (e) {
    return json({ error: e instanceof Error ? e.message : String(e) }, 500);
  }
});
