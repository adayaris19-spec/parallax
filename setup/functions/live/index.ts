// PARALLAX live — Supabase Edge Function named `live`. No AI, no keys.
//
// One live item per goal for the Your Parallax "Live" widget (LIVE.md, the "Pass" feeds that need no key; owner-approved
// Dec 29). Every item keeps its source link and credit. Saved to goal_live (setup/schema-goal-live.sql), hourly.
//   - mars, life-beyond-earth: NASA Mars 2020 raw images, Mastcam-Z or Navcam, the newest sol (NASA/JPL-Caltech)
//   - carbon-removal: NOAA GML Mauna Loa daily CO2, the latest day and a year earlier
//   - earthquake-early-warning: USGS, M4.5+ in the past day
//   - restore-coral-reefs: NOAA Coral Reef Watch, global bleaching alert area, 7-day maximum (a map image)
//   - reusable-rockets: Launch Library 2, the latest Falcon 9 booster landing
//   - small-modular-reactors: National Grid ESO Carbon Intensity API, nuclear's share of GB power now (CC BY 4.0)
//   - stop-pandemics: WHO Disease Outbreak News, the 3 newest titles and links (titles and links only)
//   - malaria, TB, Alzheimer's, spinal cord, superbugs: ClinicalTrials.gov, studies first posted in the last 14 days for the goal's condition
//   POST {} refresh · POST {"probe": true} fetch and return without saving. Header x-parallax-admin: <ADMIN_TOKEN>.

const SB = Deno.env.get("SUPABASE_URL")!;
const SRK = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const ADMIN = Deno.env.get("ADMIN_TOKEN") ?? "";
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
const get = async (url: string, as: "json" | "text" = "json") => {
  const r = await fetch(url, { headers: UA, signal: AbortSignal.timeout(30000) });
  if (!r.ok) throw new Error(`${new URL(url).host} ${r.status}`);
  return as === "json" ? r.json() : r.text();
};
const day = (d: Date) => d.toISOString().slice(0, 10);

type Item = { feed: string; data: Record<string, unknown>; observed_at: string | null };

async function mars(): Promise<Item> {
  const d = await get("https://mars.nasa.gov/rss/api/?feed=raw_images&category=mars2020&feedtype=json&num=12&page=0&order=sol+desc&search=%7CMCZ_LEFT%7CMCZ_RIGHT%7CNAVCAM_LEFT");
  const imgs = (d.images ?? []).filter((i: { image_files?: { medium?: string } }) => i.image_files?.medium).slice(0, 6);
  if (!imgs.length) throw new Error("no images");
  const cam = (s: string) => (s.startsWith("MCZ") ? "Mastcam-Z" : s.startsWith("NAVCAM") ? "Navcam" : s);
  return { feed: "mars-raw", observed_at: imgs[0].date_taken_utc ? `${imgs[0].date_taken_utc}Z` : null, data: {
    kind: "photo", headline: `Perseverance on Mars, sol ${imgs[0].sol}`,
    items: imgs.map((i: { sol: number; date_taken_utc: string; credit?: string; camera: { instrument: string }; image_files: { medium: string }; link: string }) => ({ image: i.image_files.medium, sol: i.sol, camera: cam(i.camera.instrument), taken: i.date_taken_utc, credit: i.credit || "NASA/JPL-Caltech", url: i.link })),
    credit: imgs[0].credit || "NASA/JPL-Caltech", source: "NASA Mars 2020 raw images", source_url: "https://mars.nasa.gov/mars2020/multimedia/raw-images/" } };
}
async function co2(): Promise<Item> {
  const rows = String(await get("https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_daily_mlo.txt", "text")).split("\n").filter((l) => /^\s*\d{4}\s/.test(l)).map((l) => l.trim().split(/\s+/));
  const last = rows[rows.length - 1], d = `${last[0]}-${last[1].padStart(2, "0")}-${last[2].padStart(2, "0")}`, ppm = Number(last[4]);
  // A year earlier: the same day, or the nearest day before it that has a reading.
  const yr = `${Number(last[0]) - 1}-${last[1].padStart(2, "0")}-${last[2].padStart(2, "0")}`;
  const prev = rows.map((r) => ({ d: `${r[0]}-${r[1].padStart(2, "0")}-${r[2].padStart(2, "0")}`, v: Number(r[4]) })).filter((r) => r.d <= yr).pop();
  // NOAA's official monthly means since March 1958, for the CO2 today widget's scrubber.
  const monthly = String(await get("https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_mm_mlo.txt", "text")).split("\n").filter((l) => /^\s*\d{4}\s/.test(l)).map((l) => l.trim().split(/\s+/))
    .filter((r) => Number(r[3]) > 0).map((r) => [`${r[0]}-${r[1].padStart(2, "0")}`, Number(r[3])]);
  return { feed: "co2-mlo", observed_at: `${d}T12:00:00Z`, data: { kind: "number", value: ppm, unit: "ppm", monthly, headline: "CO2 in the air at Mauna Loa, daily mean",
    detail: prev ? `${prev.v} ppm a year earlier` : null, series: rows.slice(-60).map((r) => Number(r[4])), credit: "NOAA Global Monitoring Laboratory", source: "NOAA GML, Mauna Loa daily CO2", source_url: "https://gml.noaa.gov/ccgg/trends/" } };
}
async function quakes(): Promise<Item> {
  const d = await get("https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_day.geojson");
  const fs = (d.features ?? []).map((f: { properties: { mag: number; place: string; time: number; url: string } }) => f.properties).sort((a: { mag: number }, b: { mag: number }) => b.mag - a.mag);
  return { feed: "usgs", observed_at: fs[0] ? new Date(fs[0].time).toISOString() : null, data: { kind: "list", value: fs.length, unit: "in the past 24 hours, largest first", headline: "Earthquakes of magnitude 4.5 or more",
    items: fs.slice(0, 3).map((f: { mag: number; place: string; time: number; url: string }) => ({ title: `M${f.mag} ${f.place}`, at: new Date(f.time).toISOString(), url: f.url })), credit: "U.S. Geological Survey", source: "USGS real-time feeds", source_url: "https://earthquake.usgs.gov/earthquakes/map/" } };
}
async function coral(): Promise<Item> {
  const img = "https://coralreefwatch.noaa.gov/data_current/5km/v3.1_op/daily/png/ct5km_baa5-max-7d_v3.1_global_current.png";
  const r = await fetch(img, { method: "HEAD", headers: UA, signal: AbortSignal.timeout(20000) });
  if (!r.ok) throw new Error(`coral ${r.status}`);
  const lm = r.headers.get("last-modified");
  return { feed: "coral-baa", observed_at: lm ? new Date(lm).toISOString() : null, data: { kind: "map", image: img, headline: "Reefs under bleaching alert this week", detail: "Highest alert level in the past 7 days, 5 km grid. The colour key is on the source page.",
    credit: "NOAA Coral Reef Watch", source: "NOAA Coral Reef Watch, Bleaching Alert Area", source_url: "https://coralreefwatch.noaa.gov/product/5km/index_5km_baa-max-7d.php" } };
}
async function landing(): Promise<Item> {
  const d = await get("https://ll.thespacedevs.com/2.3.0/launches/previous/?limit=5&mode=detailed&search=Falcon%209");
  for (const l of d.results ?? []) for (const s of l.rocket?.launcher_stage ?? []) {
    const ld = s.landing ?? {}; if (ld.success !== true) continue;
    const loc = (ld.landing_location ?? ld.location ?? {}).name;
    return { feed: "ll2-landing", observed_at: l.net, data: { kind: "number", value: s.launcher.flights, unit: s.launcher.flights === 1 ? "flight for this booster" : "flights for this booster", headline: `Booster ${s.launcher.serial_number} landed${loc ? ` on ${loc}` : ""}`,
      detail: l.name, credit: "Launch Library 2", source: "Launch Library 2 (The Space Devs)", source_url: "https://thespacedevs.com/llapi" } };
  }
  throw new Error("no landing in the latest launches");
}
async function nuclear(): Promise<Item> {
  const d = await get("https://api.carbonintensity.org.uk/generation");
  const mix = d.data?.generationmix ?? [], n = mix.find((m: { fuel: string }) => m.fuel === "nuclear");
  if (!n) throw new Error("no nuclear share");
  return { feed: "uk-nuclear", observed_at: d.data.from, data: { kind: "number", value: n.perc, unit: "% of GB power", headline: "Nuclear's share of Great Britain's electricity right now",
    detail: "Half-hour average, from the grid operator", credit: "National Energy System Operator, Carbon Intensity API (CC BY 4.0)", source: "Carbon Intensity API", source_url: "https://carbonintensity.org.uk/" } };
}
async function don(): Promise<Item> {
  const d = await get("https://www.who.int/api/news/diseaseoutbreaknews?sf_culture=en&$orderby=PublicationDateAndTime%20desc&$top=3");
  const v = d.value ?? [];
  if (!v.length) throw new Error("no outbreak news");
  // WHO's terms: titles and links only, no text from the reports.
  return { feed: "who-don", observed_at: v[0].PublicationDateAndTime, data: { kind: "list", headline: "Disease Outbreak News",
    items: v.map((x: { Title: string; PublicationDateAndTime: string; ItemDefaultUrl: string }) => ({ title: x.Title, at: x.PublicationDateAndTime, url: `https://www.who.int/emergencies/disease-outbreak-news/item${x.ItemDefaultUrl}` })), credit: "World Health Organization", source: "WHO Disease Outbreak News", source_url: "https://www.who.int/emergencies/disease-outbreak-news" } };
}
// Only exact condition terms: ClinicalTrials.gov widens loose ones (on Dec 29, "blindness" matched a lymphedema study and
// "aging" a sepsis one), so cancer-blood-test, slow-aging and restore-sight have no trials feed. Even then the search
// also matches keywords, so a study counts only when its own conditions list names the term (QA, Dec 29: the TB tile
// counted an elastography study). `match` is that test; `label` says it on the tile.
const TRIALS: Record<string, { term: string; match: RegExp; label: string }> = {
  "end-malaria": { term: "malaria", match: /malaria/i, label: "malaria" },
  "end-tuberculosis": { term: "tuberculosis", match: /tubercul/i, label: "tuberculosis" },
  "end-alzheimers": { term: "Alzheimer disease", match: /alzheimer/i, label: "Alzheimer’s" },
  "spinal-cord-repair": { term: "spinal cord injuries", match: /spinal cord injur/i, label: "spinal cord injury" },
  "end-superbugs": { term: "antimicrobial resistance", match: /(antimicrobial|antibiotic|antibacterial|multi-?drug|carbapenem|methicillin|vancomycin|colistin|drug)[- ]?resist/i, label: "drug-resistant infection" },
};
type Study = { protocolSection: { identificationModule: { nctId: string; briefTitle: string }; statusModule: { studyFirstPostDateStruct: { date: string } }; conditionsModule?: { conditions?: string[] } } };
async function trials(t: { term: string; match: RegExp; label: string }): Promise<Item> {
  const from = day(new Date(Date.now() - 14 * 86_400_000)), all: Study[] = [];
  let tok = "";
  for (let k = 0; k < 5; k++) { // up to 500 studies; a 14-day window is far below that for these terms
    const d = await get(`https://clinicaltrials.gov/api/v2/studies?query.cond=${encodeURIComponent(t.term)}&filter.advanced=${encodeURIComponent(`AREA[StudyFirstPostDate]RANGE[${from},MAX]`)}&pageSize=100&sort=StudyFirstPostDate:desc&fields=NCTId,BriefTitle,StudyFirstPostDate,Condition${tok ? `&pageToken=${tok}` : ""}`);
    all.push(...(d.studies ?? [])); tok = d.nextPageToken ?? ""; if (!tok) break;
  }
  const st = all.filter((x) => (x.protocolSection.conditionsModule?.conditions ?? []).some((c) => t.match.test(c)));
  return { feed: "ctgov-new", observed_at: st[0] ? `${st[0].protocolSection.statusModule.studyFirstPostDateStruct.date}T12:00:00Z` : null, data: {
    kind: "number", value: st.length, unit: `new stud${st.length === 1 ? "y" : "ies"} in 2 weeks`, headline: `First posted on ClinicalTrials.gov with ${t.label} among the listed conditions`, since: from,
    items: st.slice(0, 3).map((x) => ({ title: x.protocolSection.identificationModule.briefTitle, at: x.protocolSection.statusModule.studyFirstPostDateStruct.date, url: `https://clinicaltrials.gov/study/${x.protocolSection.identificationModule.nctId}` })),
    credit: "ClinicalTrials.gov", source: "ClinicalTrials.gov", source_url: `https://clinicaltrials.gov/search?cond=${encodeURIComponent(t.term)}` } };
}

async function run(probe: boolean) {
  const goals: { id: number; slug: string }[] = await db("goals?status=eq.ready&select=id,slug");
  const id = (slug: string) => goals.find((g) => g.slug === slug)?.id;
  const jobs: [string[], () => Promise<Item>][] = [
    [["mars", "life-beyond-earth"], mars], [["carbon-removal"], co2], [["earthquake-early-warning"], quakes], [["restore-coral-reefs"], coral],
    [["reusable-rockets"], landing], [["small-modular-reactors"], nuclear], [["stop-pandemics"], don],
    ...Object.entries(TRIALS).map(([slug, t]) => [[slug], () => trials(t)] as [string[], () => Promise<Item>]),
  ];
  const out: Record<string, unknown> = {}, rows: unknown[] = [];
  for (const [slugs, fn] of jobs) {
    const live = slugs.filter((s) => id(s)); if (!live.length) continue;
    try { const it = await fn(); for (const s of live) { rows.push({ goal_id: id(s), ...it, fetched_at: new Date().toISOString() }); out[s] = probe ? it : it.feed; } }
    catch (e) { out[slugs.join(",")] = { error: e instanceof Error ? e.message : String(e) }; } // a failed feed keeps its last good row
  }
  if (!probe && rows.length) await db("goal_live?on_conflict=goal_id", { method: "POST", prefer: "resolution=merge-duplicates,return=minimal", body: rows });
  return { saved: probe ? 0 : rows.length, results: out };
}

Deno.serve(async (req) => {
  if (req.method !== "POST") return json({ error: "POST only" }, 405);
  if (!ADMIN || req.headers.get("x-parallax-admin") !== ADMIN) return json({ error: "not allowed" }, 403);
  const body = await req.json().catch(() => ({}));
  try { return json(await run(body.probe === true)); } catch (e) { return json({ error: e instanceof Error ? e.message.slice(0, 300) : "failed" }, 500); }
});
