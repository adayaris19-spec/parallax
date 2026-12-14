/* Concept 1 · "Depth": parallax is the interface. Photo, measurement and claim sit on
   separate planes; scroll, pointer and device tilt shift them by their depth, and a
   triangulation baseline re-measures the subject as you move. Mockup only. */
(function () {
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const SUBJECT = { 'moon-base': [0.58, 0.5], 'restore-coral-reefs': [0.62, 0.4] };
  let px = 0, py = 0;
  function build() {
    const gx = document.querySelector('.gx:not(.dp-done)'); const bg = gx && gx.querySelector('.gx-bg');
    if (!gx || !bg || !bg.querySelector('img')) return;
    gx.classList.add('dp-done');
    const slug = (location.hash.split('/')[2] || '').split('?')[0];
    const [sx, sy] = SUBJECT[slug] || [0.5, 0.45];
    const tri = document.createElement('div'); tri.className = 'dp-tri';
    tri.innerHTML = `<svg viewBox="0 0 1000 600" preserveAspectRatio="none"><line class="a"/><line class="b"/><line class="base"/><circle class="n1" r="5"/><circle class="n2" r="5"/><circle class="t" r="7"/></svg><span class="dp-l1">VIEWPOINT A</span><span class="dp-l2">VIEWPOINT B</span>`;
    bg.appendChild(tri); gx.dataset.sx = sx; gx.dataset.sy = sy;
  }
  function frame() {
    const gx = document.querySelector('.gx.dp-done');
    const y = scrollY;
    document.querySelectorAll('.gx.dp-done').forEach((g) => {
      const img = g.querySelector('.gx-bg img'), tri = g.querySelector('.dp-tri svg'), inn = g.querySelector('.gx-in');
      const far = { x: -px * 10, y: y * 0.35 - py * 8 }, mid = { x: -px * 22, y: y * 0.18 - py * 14 }, near = { x: -px * 34, y: -y * 0.06 - py * 4 };
      if (img) img.style.transform = `translate3d(${far.x}px,${far.y}px,0) scale(1.12)`;
      if (inn) inn.style.transform = `translate3d(${near.x * 0.4}px,${near.y}px,0)`;
      if (tri) {
        const r = tri.getBoundingClientRect(); const W = 1000, H = 600;
        const tx = +g.dataset.sx * W + far.x * W / r.width, ty = +g.dataset.sy * H + far.y * H / r.height;
        const n1 = [W * 0.18 + mid.x * W / r.width, H * 0.92], n2 = [W * 0.82 + mid.x * W / r.width, H * 0.92];
        const set = (s, a) => { const e = tri.querySelector(s); for (const k in a) e.setAttribute(k, a[k]); };
        set('.a', { x1: n1[0], y1: n1[1], x2: tx, y2: ty }); set('.b', { x1: n2[0], y1: n2[1], x2: tx, y2: ty });
        set('.base', { x1: n1[0], y1: n1[1], x2: n2[0], y2: n2[1] });
        set('.n1', { cx: n1[0], cy: n1[1] }); set('.n2', { cx: n2[0], cy: n2[1] }); set('.t', { cx: tx, cy: ty });
      }
    });
    // feed: the three goal cards sit on three depths
    document.querySelectorAll('.hm-gc').forEach((c, i) => {
      const d = [10, 22, 36][i] || 20;
      c.style.translate = `${-px * d}px ${-py * d * 0.6 - y * (0.04 * (i + 1))}px`;
    });
    // Watch: words float above the footage
    document.querySelectorAll('.rl-text,.sw-text').forEach((t) => { t.style.transform = `translate3d(${-px * 18}px,${-py * 12}px,0)`; });
    document.querySelectorAll('.rv-video,.sw-bg img').forEach((v) => { v.style.transform = `translate3d(${px * 8}px,${py * 6}px,0) scale(1.06)`; });
    requestAnimationFrame(frame);
  }
  if (reduce) return;
  addEventListener('pointermove', (e) => { px = e.clientX / innerWidth - 0.5; py = e.clientY / innerHeight - 0.5; });
  addEventListener('deviceorientation', (e) => { if (e.gamma == null) return; px = Math.max(-0.5, Math.min(0.5, e.gamma / 60)); py = Math.max(-0.5, Math.min(0.5, (e.beta - 45) / 60)); });
  new MutationObserver(build).observe(document, { childList: true, subtree: true });
  requestAnimationFrame(frame);
  window.pxSetPointer = (x, y) => { px = x; py = y; };
})();
