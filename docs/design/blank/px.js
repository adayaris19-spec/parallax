/* Shared helpers for the prototypes: data loading and the goal dial. */
window.PX = (function () {
  const MARK = '<svg viewBox="0 0 26 26" aria-hidden="true"><path d="M5 20.5 13 5.5 21 20.5" fill="none" stroke="currentColor" stroke-width="1.3" opacity=".5"/><circle cx="5" cy="20.5" r="2.2" fill="currentColor"/><circle cx="21" cy="20.5" r="2.2" fill="currentColor"/><circle cx="13" cy="5.5" r="2.6" fill="#2E5B94"/></svg>';
  const IMG = { 'moon-base': { src: 'img/moon.jpg', credit: 'Apollo 17, Taurus-Littrow valley, 1972 · NASA', pos: '50% 40%' },
                'restore-coral-reefs': { src: 'img/reef.jpg', credit: 'Reef lagoons of New Caledonia · NASA/METI/ASTER', pos: '65% 40%' } };
  async function load() { return (await fetch('data.json')).json(); }
  function stats(g) {
    const ro = (g.ro || []).join(' ');
    const m = ro.match(/(\d+)\s*of\s*(\d+)/), y = ro.match(/(\d+)\s*[–-]\s*(\d+)\s*yrs/);
    const st = (g.chaps || []).flatMap((c) => c.problems.map((p) => p.state));
    return { solved: m ? +m[1] : 0, total: m ? +m[2] : st.length, lo: y ? +y[1] : null, hi: y ? +y[2] : null,
      moving: st.filter((s) => s === 'in_progress').length, blocked: st.filter((s) => s === 'blocked').length, open: st.filter((s) => s === 'open').length };
  }
  // A watch-like dial: one tick per real problem, grouped by chapter; outer ring = years-to-go window.
  function dial(g, size, opts = {}) {
    const s = stats(g), groups = (g.chaps || []).map((c) => c.problems.map((p) => p.state));
    const n = groups.reduce((a, x) => a + x.length, 0) || s.total || 1;
    const C = 200, R0 = 132, gapDeg = groups.length > 1 ? 5 : 0, usable = 360 - gapDeg * groups.length;
    const step = usable / n; let ang = gapDeg / 2, out = '', i = 0;
    const pt = (r, a) => { const t = (a - 90) * Math.PI / 180; return [C + r * Math.cos(t), C + r * Math.sin(t)]; };
    groups.forEach((gr, gi) => {
      const a0 = ang;
      gr.forEach((st) => {
        const a = ang + step / 2; const k = { solved: 's', in_progress: 'm', blocked: 'b', open: 'o' }[st] || 'o';
        const [r1, r2] = k === 's' ? [R0 - 26, R0] : k === 'm' ? [R0 - 16, R0] : k === 'b' ? [R0, R0 + 14] : [R0 - 7, R0];
        const [x1, y1] = pt(r1, a), [x2, y2] = pt(r2, a);
        out += `<line class="t t-${k}" style="animation-delay:${i * 22}ms" x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}"/>`;
        ang += step; i++;
      });
      if (opts.labels) { const [lx, ly] = pt(R0 - 40, (a0 + ang) / 2); out += `<text class="ch" x="${lx.toFixed(1)}" y="${ly.toFixed(1)}" text-anchor="middle" dominant-baseline="middle">${String(gi + 1).padStart(2, '0')}</text>`; }
      ang += gapDeg;
    });
    // years window on an outer ring: 0 at top, clockwise, full circle = hi * 1.25 years
    let ring = '';
    if (s.hi) {
      const R = 168, span = Math.ceil(s.hi * 1.25 / 10) * 10, now = 2026;
      const A = (y) => 360 * y / span;
      const arc = (a1, a2) => { const [x1, y1] = pt(R, a1), [x2, y2] = pt(R, a2); return `M${x1.toFixed(1)} ${y1.toFixed(1)} A${R} ${R} 0 ${a2 - a1 > 180 ? 1 : 0} 1 ${x2.toFixed(1)} ${y2.toFixed(1)}`; };
      const len = (2 * Math.PI * R * (A(s.hi) - A(s.lo)) / 360).toFixed(0);
      ring = `<circle class="track" cx="${C}" cy="${C}" r="${R}"/>`;
      for (let y = 0; y < span; y += 5) { const [x1, y1] = pt(R - (y % 10 ? 2 : 4), A(y)), [x2, y2] = pt(R + (y % 10 ? 2 : 4), A(y)); ring += `<line class="t-o" x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}"/>`; }
      ring += `<path class="win" style="--len:${len}" d="${arc(A(s.lo), A(s.hi))}"/>`;
      if (opts.labels) {
        const [ax, ay] = pt(R + 16, A(s.lo)), [bx, by] = pt(R + 16, A(s.hi)), [nx, ny] = pt(R + 16, 0);
        ring += `<text class="yr" x="${nx}" y="${ny}" text-anchor="middle">${now}</text><text class="yr" x="${ax.toFixed(1)}" y="${ay.toFixed(1)}" text-anchor="middle">${now + s.lo}</text><text class="yr" x="${bx.toFixed(1)}" y="${by.toFixed(1)}" text-anchor="middle">${now + s.hi}</text>`;
      }
    }
    return `<svg class="dial ${opts.anim ? 'anim' : ''}" viewBox="${opts.labels ? '-10 -10 420 420' : '20 20 360 360'}" width="${size}" height="${size}" role="img" aria-label="${s.solved} of ${s.total} problems solved; ${s.lo}–${s.hi} years at today's pace">${ring}${out}</svg>`;
  }
  return { MARK, IMG, load, stats, dial };
})();
