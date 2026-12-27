const { chromium } = require('playwright');
const [page, fx, fy] = [process.argv[2], +process.argv[3], +process.argv[4]];
const D = `/tmp/claude-0/s/976597693295/scratchpad/s3/vid_${page}`;
(async () => {
  const b = await chromium.launch(); const ctx = await b.newContext({ viewport: { width: 780, height: 1688 }, recordVideo: { dir: D, size: { width: 780, height: 1688 } } });
  await ctx.addInitScript(() => { addEventListener('pointerdown', (e) => { const d = document.createElement('div'); d.style.cssText = `position:fixed;z-index:99;left:${e.clientX - 44}px;top:${e.clientY - 44}px;width:88px;height:88px;border-radius:50%;background:rgba(11,18,32,.14);border:3px solid rgba(11,18,32,.3);pointer-events:none;transition:transform .5s,opacity .5s`; document.documentElement.appendChild(d); addEventListener('pointerup', () => { d.style.opacity = 0; d.style.transform = 'scale(1.4)'; setTimeout(() => d.remove(), 600); }, { once: true, capture: true }); }, true); });
  const t0 = Date.now(); const p = await ctx.newPage();
  await p.goto(`http://localhost:8775/${page}.html?rec`, { waitUntil: 'networkidle' }); await p.waitForTimeout(800);
  const W = (ms) => p.waitForTimeout(ms);
  const t1 = Date.now(); const last = await p.evaluate(() => { window.STORY.go(); return document.querySelectorAll('.tx').length - 1; });
  while ((await p.evaluate(() => window.STORY.at)) !== last) await W(25);
  await W(3600); await p.mouse.move(fx * 2, fy * 2); await p.mouse.down(); await W(110); await p.mouse.up(); await W(2600);
  const ev = await p.evaluate(() => window.EV);
  require('fs').writeFileSync(`/tmp/claude-0/s/976597693295/scratchpad/s3/ev_${page}.json`, JSON.stringify({ off: (t1 - t0) / 1000, end: (Date.now() - t1) / 1000, ev }));
  await ctx.close(); await b.close();
})();
