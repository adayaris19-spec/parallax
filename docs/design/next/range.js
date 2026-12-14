/* Concept 2 · "Range": each goal's own data drawn as a precision instrument.
   Every tick is a real problem from the goal page (its state, its title, its link).
   Mockup only (injected for screenshots). */
(function () {
  const NS = 'http://www.w3.org/2000/svg';
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const ST = { solved: 's', in_progress: 'm', blocked: 'b', open: 'o' };
  const stateOf = (el) => { const c = el.className || ''; for (const k in ST) if (c.includes('st-' + k)) return ST[k]; return 'o'; };

  // groups: [{name, ticks:[{s, t, href}]}]
  function instrument(groups, opts) {
    const n = groups.reduce((a, g) => a + g.ticks.length, 0);
    const W = 1000, gap = groups.length > 1 ? 22 : 0, x0 = 8, x1 = W - 8;
    const step = (x1 - x0 - gap * (groups.length - 1)) / Math.max(n, 1);
    const base = opts.mini ? 30 : 74, H = opts.mini ? 46 : 132;
    let x = x0 + step / 2, i = 0, out = '';
    groups.forEach((g, gi) => {
      const gx = x - step / 2;
      g.ticks.forEach((t) => {
        const d = (reduce ? 0 : i * 14) + 'ms';
        const h = { s: opts.mini ? 26 : 60, m: opts.mini ? 15 : 34, b: 0, o: opts.mini ? 6 : 12 }[t.s];
        const cls = 'rg-t rg-' + t.s;
        const line = t.s === 'b'
          ? `<line x1="${x}" y1="${base}" x2="${x}" y2="${base + (opts.mini ? 12 : 26)}"/><path d="M${x - 4} ${base + (opts.mini ? 14 : 30)}h8l-4 -6z"/>`
          : `<line x1="${x}" y1="${base}" x2="${x}" y2="${base - h}"/>`;
        out += t.href ? `<a href="${t.href}" class="${cls}" style="animation-delay:${d}" data-t="${(t.t || '').replace(/"/g, '&quot;')}">${line}<rect x="${x - step / 2}" y="0" width="${step}" height="${H}" fill="transparent"/></a>`
                      : `<g class="${cls}" style="animation-delay:${d}">${line}</g>`;
        x += step; i++;
      });
      const gx2 = x - step / 2;
      if (!opts.mini && g.name) {
        out += `<line class="rg-br" x1="${gx + 2}" y1="${base + 8}" x2="${gx2 - 2}" y2="${base + 8}"/>`;
        out += `<text class="rg-ch" x="${gx + 2}" y="${base + 24}">${String(gi + 1).padStart(2, '0')}</text>`;
      }
      x += gap;
    });
    const solved = groups.reduce((a, g) => a + g.ticks.filter((t) => t.s === 's').length, 0);
    const rx = x0 + (x1 - x0) * (solved / Math.max(n, 1));
    out = `<line class="rg-base" x1="${x0}" y1="${base}" x2="${x1}" y2="${base}"/>` + out +
      `<g class="rg-ret" data-x="${rx - x0}"><line x1="${x0}" y1="${opts.mini ? 0 : 4}" x2="${x0}" y2="${base + (opts.mini ? 4 : 12)}"/>${opts.mini ? '' : `<text x="${x0 + 6}" y="12">NOW · ${solved}/${n} SOLVED</text>`}</g>`;
    return `<svg class="rg ${opts.mini ? 'rg-mini' : ''}" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="${solved} of ${n} problems solved">${out}</svg>`;
  }

  function timeScale(txt) {
    const m = (txt || '').match(/(\d+)\s*[–-]\s*(\d+)/); if (!m) return '';
    const now = new Date().getFullYear(), lo = +m[1], hi = +m[2], span = Math.ceil((hi * 1.25) / 10) * 10;
    const X = (y) => 8 + (984 * y) / span;
    let ticks = '';
    for (let y = 0; y <= span; y += 5) ticks += `<line x1="${X(y)}" y1="30" x2="${X(y)}" y2="${y % 10 ? 35 : 39}"/>` + (y % 10 ? '' : `<text x="${X(y)}" y="54" text-anchor="middle">${now + y}</text>`);
    return `<svg class="rg-time" viewBox="0 0 1000 60" preserveAspectRatio="none" aria-label="Estimated ${now + lo} to ${now + hi} at today's pace">
      <line class="rg-base" x1="8" y1="30" x2="992" y2="30"/>${ticks}
      <rect class="rg-win" x="${X(lo)}" y="18" width="${X(hi) - X(lo)}" height="12"/>
      <text class="rg-lab" x="${X(lo)}" y="12">EST. ${now + lo}–${now + hi} AT TODAY'S PACE</text></svg>`;
  }

  function goal() {
    const gx = document.querySelector('.gx:not(.rg-done)'); if (!gx) return;
    const chaps = [...document.querySelectorAll('.chap')]; if (!chaps.length) return;
    gx.classList.add('rg-done');
    const groups = chaps.map((c) => ({ name: c.querySelector('h3')?.textContent, ticks: [...c.querySelectorAll('.tile')].map((t) => ({ s: stateOf(t.querySelector('.dot') || t), t: t.querySelector('b')?.textContent, href: t.getAttribute('href') })) }));
    const years = [...gx.querySelectorAll('.ro-c')].map((c) => c.innerText).find((t) => /yrs/.test(t));
    const box = document.createElement('div'); box.className = 'rg-box';
    box.innerHTML = `<div class="rg-head"><span>DISTANCE TO GOAL</span><span class="rg-tip">Point at a tick to read the problem</span></div>${instrument(groups, {})}<div class="rg-legend"><i class="s"></i>Solved <i class="m"></i>Moving <i class="b"></i>Blocked <i class="o"></i>Not started</div>${timeScale(years)}`;
    const ro = gx.querySelector('.ro'); (ro || gx.querySelector('.gx-in')).before(box);
    const io = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { box.classList.add('in'); box.querySelectorAll('.rg-ret').forEach((r) => { r.style.transform = `translateX(${r.dataset.x}px)`; }); io.disconnect(); } }), { threshold: 0.35 });
    io.observe(box);
    const tip = box.querySelector('.rg-tip');
    box.addEventListener('pointerover', (e) => { const a = e.target.closest('[data-t]'); if (a) tip.textContent = a.dataset.t; });
  }

  function feed() {
    document.querySelectorAll('.stbar:not(.rg-done)').forEach((sb) => {
      sb.classList.add('rg-done');
      const ticks = [];
      sb.querySelectorAll('i').forEach((i) => { const k = +(i.style.flex || '0').split(' ')[0] || 0; for (let j = 0; j < k; j++) ticks.push({ s: stateOf(i) }); });
      if (!ticks.length) return;
      const order = { s: 0, m: 1, b: 2, o: 3 }; ticks.sort((a, b) => order[a.s] - order[b.s]);
      sb.insertAdjacentHTML('afterend', instrument([{ ticks }], { mini: true }));
      const svg = sb.nextElementSibling; svg.querySelectorAll('.rg-ret').forEach((r) => { r.style.transform = `translateX(${r.dataset.x}px)`; });
    });
  }
  const run = () => { goal(); feed(); };
  new MutationObserver(run).observe(document, { childList: true, subtree: true });
})();
