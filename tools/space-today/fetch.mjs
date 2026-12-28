// Today in space: builds setup/space-today.json for the Plus "Today in space" view.
//
// Sources (both free, no key):
//   - Launch Library 2 by The Space Devs: 15 requests an hour without a key. This script makes 2.
//   - NASA JPL SSD/CNEOS close-approach API (cad.api). Its fair-use policy says: one request at a time,
//     cache results, send an application-specific User-Agent, and do not call it from a web page (CORS).
//     So the page never calls these APIs itself; it reads the JSON this script writes.
//
// Run: node tools/space-today/fetch.mjs   (writes setup/space-today.json)
// Planned schedule (not created): a GitHub Actions cron once an hour, which commits the file only when it changed.
//
// Goal links are rules on the feed's own fields (landing attempts, mission text, orbit), never AI.

import { writeFile } from 'node:fs/promises';

const UA = 'Parallax-TodayInSpace/0.1 (+https://github.com/adayaris19-spec/parallax)';
const LL = 'https://ll.thespacedevs.com/2.2.0';
const LD_AU = 0.00256955529; // one mean Earth–Moon distance in au, as JPL uses for "LD"
const OUT = new URL('../../setup/space-today.json', import.meta.url);

async function get(url) {
  const r = await fetch(url, { headers: { 'User-Agent': UA, Accept: 'application/json' } });
  if (!r.ok) throw new Error(`${r.status} for ${url}`);
  return r.json();
}

// The goals a launch touches, from the feed's own words. Each rule says why, in plain words.
const RULES = [
  ['MoonBase', (t) => /\b(moon|lunar|artemis|clps|chang'?e|cislunar)\b/i.test(t), 'Goes to the Moon'],
  ['Mars', (t) => /\bmars|martian\b/i.test(t), 'Goes to Mars'],
  ['PlanetaryDefense', (t) => /\b(asteroid(?! mining)|planetary defen[cs]e|near-earth object|neo surveyor|hera)\b/i.test(t), 'Studies asteroids'],
  ['CleanOrbits', (t) => /\b(debris|deorbit|de-orbit|in-orbit servicing|active removal|adr)\b/i.test(t), 'Works on space debris'],
  ['LifeBeyondEarth', (t) => /\b(europa|enceladus|titan|astrobiolog\w*|exoplanet\w*|biosignature\w*|habitab\w*)\b/i.test(t), 'Looks for places life could exist'],
  ['SpaceSolar', (t) => /\b(space[- ]based solar|solar power satellite|power beaming|sbsp)\b/i.test(t), 'Tests solar power from space'],
];

function launchItem(l) {
  const text = [l.mission?.name, l.mission?.description, l.mission?.orbit?.name, l.name].filter(Boolean).join(' · ');
  const goals = RULES.filter(([, test]) => test(text)).map(([goal, , why]) => ({ goal, why }));
  const stages = (l.rocket?.launcher_stage || []).map((s) => ({
    serial: s.launcher?.serial_number || null,
    flight: s.launcher_flight_number ?? null,
    landing: s.landing?.attempt ? (s.landing.location?.abbrev || s.landing.type?.abbrev || 'yes') : null,
    landed: s.landing?.success ?? null,
  }));
  const land = stages.find((s) => s.landing);
  if (land) {
    const b = land.serial ? `Booster ${land.serial}` : 'The booster';
    const why = land.landed === true ? `${b} landed after its ${ordinal(land.flight || 1)} flight`
      : land.landed === false ? `${b} did not land on its ${ordinal(land.flight || 1)} flight`
      : land.flight > 1 ? `${b} flies for the ${ordinal(land.flight)} time and tries to land again` : `${b} tries to land so it can fly again`;
    goals.push({ goal: 'ReusableRockets', why });
  }
  return {
    kind: 'launch',
    id: l.id,
    at: l.net,
    title: l.mission?.name || l.name,
    rocket: l.rocket?.configuration?.full_name || l.rocket?.configuration?.name || null,
    provider: l.launch_service_provider?.name || null,
    pad: l.pad?.location?.name || null,
    status: l.status?.abbrev || null,
    status_name: l.status?.name || null,
    mission: l.mission?.description || null,
    orbit: l.mission?.orbit?.name || null,
    stages,
    goals,
    source: { name: 'Launch Library 2 (The Space Devs)', url: `https://spacelaunchnow.app/launch/${l.slug}/` },
    watch: l.vidURLs?.[0]?.url || null,
  };
}

function ordinal(n) { const s = ['th', 'st', 'nd', 'rd'], v = n % 100; return n + (s[(v - 20) % 10] || s[v] || s[0]); }

// JPL gives the time as a Julian date in TDB, which runs about 69 seconds ahead of UTC today.
const jdToIso = (jd) => new Date(Math.round((Number(jd) - 2440587.5) * 86_400_000 - 69_000)).toISOString();

// Size from brightness (H), for albedo 0.25 to 0.05: D(km) = 1329 / sqrt(p) * 10^(-H/5).
const sizeM = (h) => [0.25, 0.05].map((p) => Math.round((1329 / Math.sqrt(p)) * 10 ** (-h / 5) * 1000));

function rockItem(f, row) {
  const r = Object.fromEntries(f.map((k, i) => [k, row[i]]));
  const h = r.h != null ? Number(r.h) : null;
  return {
    kind: 'asteroid',
    id: `${r.des}@${r.cd}`,
    at: jdToIso(r.jd),
    title: r.des,
    ld: Number(r.dist) / LD_AU,
    km: Math.round(Number(r.dist) * 149_597_870.7),
    v_kms: Number(r.v_rel),
    h,
    size_m: h != null ? sizeM(h) : null,
    goals: [{ goal: 'PlanetaryDefense', why: 'A close pass is a free rehearsal for finding and tracking threats' }],
    source: { name: 'NASA JPL CNEOS', url: `https://ssd.jpl.nasa.gov/tools/sbdb_lookup.html#/?sstr=${encodeURIComponent(r.des)}` },
  };
}

const now = new Date();
const day = (d) => d.toISOString().slice(0, 10);
const plus = (n) => new Date(now.getTime() + n * 86_400_000);

// One request at a time, as JPL asks.
const up = await get(`${LL}/launch/upcoming/?limit=12&mode=detailed&net__lte=${plus(7).toISOString()}`);
const past = await get(`${LL}/launch/previous/?limit=6&mode=detailed&net__gte=${plus(-2).toISOString()}`);
const cad = await get(`https://ssd-api.jpl.nasa.gov/cad.api?date-min=${day(plus(-1))}&date-max=${day(plus(8))}&dist-max=10LD&sort=date`);

const out = {
  generated_at: now.toISOString(),
  sources: {
    launches: { name: 'Launch Library 2 by The Space Devs', url: 'https://thespacedevs.com/llapi', limit: '15 requests an hour without a key' },
    asteroids: { name: 'NASA JPL CNEOS close-approach data', url: 'https://cneos.jpl.nasa.gov/ca/', limit: 'Fair use: one request at a time, cache results, no calls from web pages', version: cad.signature?.version || null },
  },
  upcoming: (up.results || []).map(launchItem),
  recent: (past.results || []).map(launchItem),
  asteroids: (cad.data || []).map((row) => rockItem(cad.fields, row)),
};
await writeFile(OUT, `${JSON.stringify(out, null, 1)}\n`);
console.log(`space-today: ${out.upcoming.length} upcoming, ${out.recent.length} recent launches, ${out.asteroids.length} close passes`);
