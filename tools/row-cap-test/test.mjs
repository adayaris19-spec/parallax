// Row-cap test (Dec 31). The database answers at most 1,000 rows per read; db() in every function in setup/functions
// and restAll() in index.html read past that in pages. This checks, with the real helper code:
//   1. every function carries the same helper (no drift between copies);
//   2. nodes, node_field_years (the terminal's 12-year window) and trial_pipeline come back with as many rows as the
//      database counts, through db() and through restAll(), with no row twice;
//   3. the same paging against a local server that caps at 1,000 and holds a copy of trial_pipeline's keys, for
//      keys that can't read that table.
// Run from the repo root: node tools/row-cap-test/test.mjs (behind an HTTPS proxy: NODE_USE_ENV_PROXY=1 node ...)
// Env: SUPABASE_URL and SUPABASE_KEY (default: the site's public URL and key; rows hidden from that key are skipped
// in step 2 and covered by step 3). COUNT_SQL=1 also compares with SELECT count(*) through the Management API (needs
// an access token for api.supabase.com in MGMT_TOKEN, or a proxy that adds it).
import { readFileSync, readdirSync } from "node:fs";
import { execFileSync } from "node:child_process";
import http from "node:http";

const REF = "zfmjjazkmolvywvayjzj";
const html = readFileSync("index.html", "utf8");
const URL_ = process.env.SUPABASE_URL || /SUPA_URL *= *['"]([^'"]+)/.exec(html)[1];
const KEY = process.env.SUPABASE_KEY || /SUPA_KEY *= *['"]([^'"]+)/.exec(html)[1];
let failed = 0;
const ok = (cond, msg) => { console.log(`${cond ? "ok  " : "FAIL"} ${msg}`); if (!cond) failed++; };

// 1. One helper everywhere. db1 differs per function (error text, retries); the paging part must not.
const fns = readdirSync("setup/functions").filter((d) => { try { return readFileSync(`setup/functions/${d}/index.ts`, "utf8").includes("const DB_PAGE"); } catch { return false; } });
const part = (s) => s.slice(s.indexOf("const DB_PAGE"), s.indexOf("\n}\n", s.indexOf("async function db(path")) + 3).replaceAll(", init)", ")");
const copies = new Map(fns.map((d) => [d, part(readFileSync(`setup/functions/${d}/index.ts`, "utf8"))]));
const ref = copies.get("terminal");
const all = readdirSync("setup/functions").filter((d) => { try { return /rest\/v1\/\$\{path\}/.test(readFileSync(`setup/functions/${d}/index.ts`, "utf8")); } catch { return false; } });
ok(all.every((d) => copies.has(d)), `every function that reads the database has the helper (${copies.size} of ${all.length})`);
ok([...copies].every(([, c]) => c === ref), "all copies of the helper are the same");

// The helper as JavaScript, with db1 a plain read with the given key.
const js = execFileSync("npx", ["-y", "esbuild@0.24.0", "--loader=ts", "--log-level=error"], { input: ref }).toString();
const makeDb = (base, key) => new Function("db1", `${js}; return db;`)(async (path) => {
  const r = await fetch(`${base}/rest/v1/${path}`, { headers: { apikey: key, Authorization: `Bearer ${key}` } });
  if (!r.ok) throw new Error(`database ${r.status}: ${(await r.text()).slice(0, 200)}`);
  return r.json();
});
const ra = html.slice(html.indexOf("const DB_KEYS = {"), html.indexOf("\n}\n", html.indexOf("async function restAll")) + 3);
const makeRestAll = (base, key) => new Function("rest", `${ra}; return restAll;`)(async (path) => {
  const r = await fetch(`${base}/rest/v1/${path}`, { headers: { apikey: key, Authorization: `Bearer ${key}` } });
  if (!r.ok) throw new Error(`database ${r.status}`);
  return r.json();
});
const count = async (base, key, path) => {
  const r = await fetch(`${base}/rest/v1/${path}${path.includes("?") ? "&" : "?"}limit=1`, { headers: { apikey: key, Authorization: `Bearer ${key}`, Prefer: "count=exact" } });
  return Number((r.headers.get("content-range") || "").split("/")[1]);
};
const sql = async (q) => {
  const h = { "Content-Type": "application/json", Authorization: `Bearer ${process.env.MGMT_TOKEN || "dummy"}` };
  const r = await fetch(`https://api.supabase.com/v1/projects/${REF}/database/query`, { method: "POST", headers: h, body: JSON.stringify({ query: q }) });
  if (!r.ok) throw new Error(`Management API ${r.status}`);
  return r.json();
};
const uniq = (rows, cols) => new Set(rows.map((x) => cols.map((c) => x[c]).join("|"))).size;

// 2. Live reads.
const Y1 = new Date().getUTCFullYear() - 1;
const CASES = [
  { name: "nodes", path: "nodes?select=id,goal_id,key&limit=50000", cols: ["id"], where: "true", table: "nodes" },
  { name: "node_field_years (12 years)", path: `node_field_years?year=gte.${Y1 - 11}&year=lte.${Y1}&select=goal_id,node_key,year,n&limit=100000`, cols: ["goal_id", "node_key", "year"], where: `year between ${Y1 - 11} and ${Y1}`, table: "node_field_years" },
  { name: "trial_pipeline", path: "trial_pipeline?select=goal_id,nct,node_key&limit=30000", cols: ["goal_id", "nct"], where: "true", table: "trial_pipeline" },
];
const db = makeDb(URL_, KEY), restAll = makeRestAll(URL_, KEY);
for (const c of CASES) {
  const visible = await count(URL_, KEY, c.path.replace(/&limit=\d+/, ""));
  let exact = null;
  if (process.env.COUNT_SQL) exact = Number((await sql(`select count(*) n from public.${c.table} where ${c.where}`))[0].n);
  if (exact != null) console.log(`     ${c.name}: SELECT count(*) = ${exact}, visible to this key = ${visible}`);
  if (!visible) { console.log(`skip ${c.name}: this key sees no rows (step 3 covers the paging)`); continue; }
  for (const [label, f] of [["db()", db], ["restAll()", restAll]]) {
    const rows = await f(c.path);
    ok(rows.length === visible && uniq(rows, c.cols) === visible, `${c.name} via ${label}: ${rows.length} rows, ${uniq(rows, c.cols)} unique, database counts ${visible}`);
  }
  if (exact != null && visible === exact) ok(true, `${c.name}: every row in the table was read`);
}
// A small read is sent unchanged and a limit is kept.
ok((await db("goals?select=id")).length === (await count(URL_, KEY, "goals?select=id")), "a read under 1,000 rows comes back whole");
ok((await db("nodes?select=id&limit=1500")).length === Math.min(1500, await count(URL_, KEY, "nodes?select=id")), "a limit above 1,000 is kept");

// 3. Paging against a local server that caps at 1,000 rows, with trial_pipeline's keys and ties on the order column.
let keys;
try { keys = await sql("select goal_id, nct from public.trial_pipeline"); } catch { keys = Array.from({ length: 1089 }, (_, i) => ({ goal_id: 1 + (i % 7), nct: `NCT${String(i).padStart(8, "0")}` })); }
const srv = http.createServer((req, res) => {
  const u = new URL(req.url, "http://x"), p = u.searchParams;
  let rows = [...keys];
  const order = (p.get("order") || "").split(",").filter(Boolean).map((o) => o.split("."));
  if (order.length) rows.sort((a, b) => { for (const [k, d] of order) { if (a[k] < b[k]) return d === "desc" ? 1 : -1; if (a[k] > b[k]) return d === "desc" ? -1 : 1; } return 0; });
  else rows.sort(() => Math.random() - 0.5); // no order: any order, a new one on every read
  const off = +(p.get("offset") || 0), lim = Math.min(1000, +(p.get("limit") || 1000));
  res.setHeader("content-type", "application/json"); res.end(JSON.stringify(rows.slice(off, off + lim)));
});
await new Promise((r) => srv.listen(0, r));
const local = `http://127.0.0.1:${srv.address().port}`;
for (const [label, f] of [["db()", makeDb(local, "k")], ["restAll()", makeRestAll(local, "k")]]) {
  for (const path of ["trial_pipeline?select=goal_id,nct&limit=30000", "trial_pipeline?select=goal_id,nct", "trial_pipeline?select=goal_id,nct&order=goal_id.asc&limit=30000"]) {
    const rows = await f(path);
    ok(rows.length === keys.length && uniq(rows, ["goal_id", "nct"]) === keys.length, `capped server, ${label} ${path.split("?")[1]}: ${uniq(rows, ["goal_id", "nct"])} of ${keys.length}`);
  }
}
srv.close();
console.log(failed ? `${failed} failed` : "all passed");
process.exit(failed ? 1 : 0);
