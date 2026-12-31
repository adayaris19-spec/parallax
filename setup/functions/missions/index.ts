// PARALLAX missions — Supabase Edge Function named `missions`. No AI.
//
// Puts dated space events in the Plus Calendar for the space goals (owner, Dec 28):
//   - upcoming launches from Launch Library 2 (free, no key), matched to a goal by plain keywords in the
//     launch's name and mission description, with the date at the precision LL2 gives (month or day);
//   - milestones computed from JPL data for missions our maps cite: Europa Clipper's arrival at Jupiter
//     (Horizons trajectory) and asteroid Apophis's 2029 Earth flyby (SBDB close approaches).
// Saves to goal_dates (setup/schema-goal-dates.sql). Once a day; LL2's free tier allows a few calls an hour.
//   POST {} refresh · POST {"probe": true} test without saving. Header x-parallax-admin: <ADMIN_TOKEN>.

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
async function get(url: string) {
  const r = await fetch(url, { headers: UA, signal: AbortSignal.timeout(40000) });
  if (!r.ok) throw new Error(`${new URL(url).host} ${r.status}`);
  return r.json();
}

// Which goal a launch belongs to: whole-word matches in its name and mission description. First match wins,
// so the more specific goals come first. Only goals that are live get rows.
const MATCH: [string, RegExp][] = [
  ["life-beyond-earth", /\b(europa|enceladus|titan|dragonfly|biosignatures?|exoplanets?|habitable worlds)\b/i],
  // Not plain "asteroid": mining and science missions to asteroids are not planetary defense.
  ["planetary-defense", /\b(planetary defen[cs]e|near-earth objects?|NEO Surveyor|apophis|didymos|deflection)\b/i],
  ["clean-orbits", /\b(space debris|debris removal|deorbit(ing)?|ClearSpace|ADRAS|ELSA-?M?)\b/i],
  ["space-solar-power", /\b(space(-based)? solar power|power beaming|wireless power)\b/i],
  ["mars", /\b(mars|martian)\b/i],
  ["moon-base", /\b(moon|lunar|luna|artemis|cislunar|CLPS|chang'?e|chandrayaan|blue moon|viper)\b/i],
  ["reusable-rockets", /\b(starship)\b/i],
];
const monthOf = (net: string) => net.slice(0, 7);

async function launches(live: Map<string, number>) {
  const out: Record<string, unknown>[] = [];
  let url: string | null = "https://ll.thespacedevs.com/2.3.0/launches/upcoming/?limit=100&mode=normal";
  for (let page = 0; url && page < 2; page++) {
    const d = await get(url);
    for (const l of d.results ?? []) {
      // The launch's own name decides first; the description only when the name matches nothing. (A Moon
      // mission's description can mention Mars, as Luna 26's does.)
      const name = `${l.name ?? ""} ${l.mission?.name ?? ""}`, desc = String(l.mission?.description ?? "");
      const hit = MATCH.find(([slug, re]) => live.has(slug) && re.test(name)) ?? MATCH.find(([slug, re]) => live.has(slug) && re.test(desc));
      if (!hit || !l.net) continue;
      // LL2 gives how exact the date is. A day or better shows the day; anything wider shows the month.
      // abbrev: SEC, MIN, HR, D (exact), W (week), M (month), Q1–Q4, H1–H2, Y, FY.
      const prec = String(l.net_precision?.abbrev ?? "").toUpperCase(), yr = String(l.net).slice(0, 4);
      const exact = ["SEC", "MIN", "HR", "D"].includes(prec);
      const mon = new Date(`${String(l.net).slice(0, 7)}-15T00:00:00Z`).toLocaleDateString("en-US", { month: "long", year: "numeric", timeZone: "UTC" });
      const when = exact ? null : prec === "W" ? `the week of ${String(l.net).slice(0, 10)}` : prec === "M" || !prec ? mon
        : /^Q[1-4]$/.test(prec) ? `${prec} ${yr}` : prec === "H1" ? `first half of ${yr}` : prec === "H2" ? `second half of ${yr}` : `${yr}`;
      const goal = live.get(hit[0])!;
      out.push({
        id: `ll2:${l.id}`, goal_id: goal, node_key: null, kind: "launch",
        // A year-only date shows as the year (like a promise), not under December of that year.
        date: exact ? String(l.net).slice(0, 10) : prec === "Y" || prec === "FY" ? yr : monthOf(String(l.net)), at: exact ? l.net : null,
        title: String(l.name ?? "").slice(0, 160),
        detail: [l.launch_service_provider?.name, exact ? null : `no earlier than ${when}`].filter(Boolean).join(" · ").slice(0, 200),
        precision: prec || null,
        url: l.url ? `https://ll.thespacedevs.com/2.3.0/launches/${l.id}/` : null,
        source: "Launch Library 2",
      });
    }
    url = d.next ?? null;
  }
  return out;
}

// Horizons: the closest point of a spacecraft to a body in a window (the arrival), from vector tables.
async function closest(craft: string, body: string, start: string, stop: string, step: string) {
  const q = (cmd: string) => `https://ssd.jpl.nasa.gov/api/horizons.api?format=json&COMMAND='${encodeURIComponent(cmd)}'&OBJ_DATA='NO'&MAKE_EPHEM='YES'&EPHEM_TYPE='VECTORS'&CENTER='500@10'&START_TIME='${start}'&STOP_TIME='${stop}'&STEP_SIZE='${step}'&VEC_TABLE='1'&CSV_FORMAT='YES'&OUT_UNITS='KM-S'`;
  const rows = async (cmd: string) => {
    const r = String((await get(q(cmd))).result ?? "");
    const m = r.match(/\$\$SOE([\s\S]*?)\$\$EOE/); if (!m) throw new Error(`no Horizons data for ${cmd}`);
    return m[1].trim().split("\n").map((l) => l.split(",").map((x) => x.trim())).map((p) => ({ t: p[1], v: [Number(p[2]), Number(p[3]), Number(p[4])] }));
  };
  const [a, b] = await Promise.all([rows(craft), rows(body)]);
  let best = { km: Infinity, t: "" };
  a.forEach((x, i) => { const y = b[i]; if (!y) return; const km = Math.hypot(x.v[0] - y.v[0], x.v[1] - y.v[1], x.v[2] - y.v[2]); if (km < best.km) best = { km, t: x.t }; });
  // "A.D. 2030-Apr-11 06:00:00.0000" to "2030-04-11"
  const m = best.t.match(/(\d{4})-([A-Za-z]{3})-(\d{2})/);
  const mon = m ? String("JanFebMarAprMayJunJulAugSepOctNovDec".indexOf(m[2]) / 3 + 1).padStart(2, "0") : "";
  return m ? { date: `${m[1]}-${mon}-${m[3]}`, km: Math.round(best.km) } : null;
}

async function milestones(live: Map<string, number>) {
  const out: Record<string, unknown>[] = [];
  if (live.has("life-beyond-earth")) {
    const c = await closest("-159", "599", "2030-03-01", "2030-06-01", "12h").catch(() => null);
    if (c) out.push({ id: "jpl:clipper-jupiter", goal_id: live.get("life-beyond-earth"), node_key: "b3.2", kind: "flyby", date: c.date, at: null,
      title: "Europa Clipper arrives at Jupiter", detail: `Closest point of the arrival on the planned trajectory: about ${c.km.toLocaleString("en-US")} km from Jupiter's centre`,
      url: "https://ssd.jpl.nasa.gov/horizons/", source: "JPL Horizons" });
  }
  if (live.has("planetary-defense")) {
    const d = await get("https://ssd-api.jpl.nasa.gov/cad.api?des=99942&date-min=2029-01-01&date-max=2029-12-31").catch(() => null);
    const r = d?.data?.[0]; // fields: des, orbit_id, jd, cd ("2029-Apr-13 21:46"), dist (au), ...
    const m = r ? String(r[3]).match(/(\d{4})-([A-Za-z]{3})-(\d{2})/) : null;
    if (m) {
      const mon = String("JanFebMarAprMayJunJulAugSepOctNovDec".indexOf(m[2]) / 3 + 1).padStart(2, "0");
      const km = Math.round(Number(r[4]) * 149_597_870.7);
      out.push({ id: "jpl:apophis-2029", goal_id: live.get("planetary-defense"), node_key: "b2.3", kind: "flyby", date: `${m[1]}-${mon}-${m[3]}`, at: null,
        title: "Asteroid Apophis passes Earth", detail: `About ${km.toLocaleString("en-US")} km from Earth's centre (${r[3]} TDB)`,
        url: "https://ssd.jpl.nasa.gov/tools/sbdb_lookup.html#/?sstr=99942", source: "JPL SBDB close approaches" });
    }
  }
  return out;
}

async function run(probe = false) {
  const goals = await db("goals?retired_at=is.null&status=eq.ready&select=id,slug");
  const live = new Map<string, number>(goals.map((g: { id: number; slug: string }) => [g.slug, g.id]));
  const [ls, ms] = await Promise.all([launches(live), milestones(live)]);
  // Every row carries the same keys (PostgREST bulk upserts need that).
  const rows = [...ls, ...ms].map((r) => ({ precision: null, ...r, updated_at: new Date().toISOString() }));
  if (probe) return { launches: ls.length, milestones: ms.length, sample: rows.slice(0, 12).map((r) => `${r.date} ${r.kind} ${r.title}`) };
  if (rows.length) await db("goal_dates?on_conflict=id", { method: "POST", prefer: "resolution=merge-duplicates,return=minimal", body: rows });
  // Launches that dropped out of LL2's upcoming list (flown, or cancelled) leave the calendar.
  const keep = new Set(ls.map((r) => r.id as string));
  const old: { id: string }[] = await db("goal_dates?id=like.ll2:*&select=id");
  const gone = old.filter((r) => !keep.has(r.id)).map((r) => r.id);
  if (ls.length && gone.length) await db(`goal_dates?id=in.(${gone.map((x) => `"${x}"`).join(",")})`, { method: "DELETE", prefer: "return=minimal" });
  return { launches: ls.length, milestones: ms.length, removed: gone.length };
}

Deno.serve(async (req) => {
  if (req.method !== "POST") return json({ error: "POST only" }, 405);
  if (!ADMIN || req.headers.get("x-parallax-admin") !== ADMIN) return json({ error: "not allowed" }, 403);
  const body = await req.json().catch(() => ({}));
  try {
    return json(await run(body.probe === true));
  } catch (e) {
    console.error("missions failed:", e instanceof Error ? e.message : e);
    return json({ error: e instanceof Error ? e.message.slice(0, 300) : "failed" }, 500);
  }
});
