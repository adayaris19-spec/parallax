const { chromium } = require('playwright');
const D = '/tmp/claude-0/s/976597693295/scratchpad/mal2/vid';
(async () => {
  const b = await chromium.launch(); const ctx = await b.newContext({ viewport: { width: 780, height: 1688 }, recordVideo: { dir: D, size: { width: 780, height: 1688 } } });
  await ctx.addInitScript(() => { addEventListener('pointerdown', (e) => { const d = document.createElement('div'); d.style.cssText = `position:fixed;z-index:99;left:${e.clientX - 44}px;top:${e.clientY - 44}px;width:88px;height:88px;border-radius:50%;background:rgba(11,18,32,.14);border:3px solid rgba(11,18,32,.3);pointer-events:none;transition:transform .5s,opacity .5s`; document.documentElement.appendChild(d); addEventListener('pointerup', () => { d.style.opacity = 0; d.style.transform = 'scale(1.4)'; setTimeout(() => d.remove(), 600); }, { once: true, capture: true }); }, true); });
  const t0 = Date.now(); const p = await ctx.newPage();
  await p.goto('http://localhost:8774/index.html?rec', { waitUntil: 'networkidle' }); await p.waitForTimeout(800);
  const W = (ms) => p.waitForTimeout(ms), at = () => p.evaluate(() => window.STORY.at), until = async (i) => { while ((await at()) !== i) await W(25); };
  const tap = async (x, y) => { await p.mouse.move(x * 2, y * 2); await p.mouse.down(); await W(110); await p.mouse.up(); };
  const t1 = Date.now(); await p.evaluate(() => window.STORY.go());
  await until(3); await W(6900); await tap(108, 296); await W(1700); await tap(340, 470);
  await until(5); await W(3200); await tap(103, 747); await W(1300); await tap(275, 747); await W(3000);
  const ev = await p.evaluate(() => window.EV);
  require('fs').writeFileSync('/tmp/claude-0/s/976597693295/scratchpad/mal2/ev.json', JSON.stringify({ off: (t1 - t0) / 1000, end: (Date.now() - t1) / 1000, ev }));
  await ctx.close(); await b.close();
})();
