// Story render gate: plays each story on the live engine, beat by beat, and fails it when two
// beats in a row look the same in the scene area (above the text). No dependencies beyond Playwright;
// the image diff runs in the browser on a canvas.
//   CI:    node gate.js            (needs RENDER_TOKEN; lists stories in status 'checking', reports results)
//   Local: node gate.js --file stories.json --site http://localhost:8790/   (prints scores only)
const { chromium } = require('playwright');
const fs = require('node:fs');

const arg = (k) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : null; };
const SITE = arg('--site') || 'https://adayaris19-spec.github.io/parallax/';
const FN = 'https://zfmjjazkmolvywvayjzj.supabase.co/functions/v1/scenes';
const OUT = arg('--out') || 'gate-frames';
const MIN_CHANGE = 0.02; // share of scene-area pixels that must change from one beat to the next
const call = async (body) => { const r = await fetch(FN, { method: 'POST', headers: { 'Content-Type': 'application/json', 'x-parallax-render': process.env.RENDER_TOKEN || '' }, body: JSON.stringify(body) }); if (!r.ok) throw new Error(`scenes ${r.status}: ${(await r.text()).slice(0, 200)}`); return r.json(); };

(async () => {
const stories = arg('--file') ? JSON.parse(fs.readFileSync(arg('--file'), 'utf8')) : (await call({ action: 'gate_list' })).stories;
if (!stories.length) { console.log('No stories waiting for the render gate.'); return; }
fs.mkdirSync(OUT, { recursive: true });
const browser = await chromium.launch();
const SCREENS = { phone: { viewport: { width: 390, height: 844 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true }, ipad: { viewport: { width: 834, height: 1194 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true } };

for (const s of stories) {
  const slug = s.spec?.goal?.slug, notes = []; let ok = true;
  for (const [screen, dev] of Object.entries(SCREENS)) {
    const ctx = await browser.newContext(dev);
    await ctx.addInitScript(() => { try { localStorage.setItem('px.intro', '1'); localStorage.setItem('px.sxhelp', '1'); sessionStorage.setItem('px.in', '1'); } catch { /* */ } });
    await ctx.route(/\/rest\/v1\/goal_stories/, (q) => q.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify([{ id: s.id, goal_id: s.goal_id, scene: s.scene, spec: s.spec, created_at: new Date().toISOString(), ends_at: new Date(Date.now() + 864e5).toISOString() }]) }));
    const p = await ctx.newPage(); const errs = []; p.on('pageerror', (e) => errs.push(e.message));
    await p.goto(`${SITE}#/s/${encodeURIComponent(slug)}`, { waitUntil: 'networkidle' });
    await p.waitForFunction(() => window.SXSTORY, null, { timeout: 15000 });
    const shots = [];
    for (let i = 0; i < s.spec.beats.length; i++) {
      await p.evaluate((k) => window.SXSTORY.beat(k), i); await p.waitForTimeout(3200);
      // the scene area: from below the header to the top of the text panel (stage units 100..526 of 844)
      const clip = await p.evaluate(() => { const r = document.querySelector('#sxsc').getBoundingClientRect(), k = r.width / 390; return { x: r.x, y: r.y + 100 * k, width: r.width, height: 426 * k }; });
      const buf = await p.screenshot({ clip }); fs.writeFileSync(`${OUT}/${s.id}-${screen}-${i + 1}.png`, buf); shots.push(buf.toString('base64'));
    }
    const diffs = await p.evaluate(async (list) => {
      const px = async (b64) => { const im = new Image(); im.src = 'data:image/png;base64,' + b64; await im.decode(); const c = document.createElement('canvas'); c.width = 120; c.height = Math.round(120 * im.height / im.width); const g = c.getContext('2d'); g.drawImage(im, 0, 0, c.width, c.height); return g.getImageData(0, 0, c.width, c.height).data; };
      const all = []; for (const b of list) all.push(await px(b));
      return all.slice(1).map((d, i) => { const a = all[i]; let n = 0; for (let k = 0; k < d.length; k += 4) if (Math.abs(d[k] - a[k]) + Math.abs(d[k + 1] - a[k + 1]) + Math.abs(d[k + 2] - a[k + 2]) > 48) n++; return n / (d.length / 4); });
    }, shots);
    diffs.forEach((d, i) => { if (d < MIN_CHANGE) { ok = false; notes.push(`${screen}: beats ${i + 1} and ${i + 2} look the same (${(d * 100).toFixed(1)}% changed)`); } });
    if (errs.length) { ok = false; notes.push(`${screen}: page error ${errs[0].slice(0, 80)}`); }
    console.log(`story ${s.id} ${s.scene} ${screen}: change per beat ${diffs.map((d) => (d * 100).toFixed(1) + '%').join(' · ')}`);
    await ctx.close();
  }
  console.log(`story ${s.id}: ${ok ? 'pass' : 'FAIL · ' + notes.join('; ')}`);
  if (!arg('--file')) console.log(JSON.stringify(await call({ action: 'gate_result', id: s.id, ok, note: notes.join('; ').slice(0, 300) })));
}
await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
