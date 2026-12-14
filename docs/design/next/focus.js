/* Concept 3 · "Focus": scrolling works like a lens. The item in front of you comes into
   focus and is lit; everything else falls back in depth. Mockup only. */
(function () {
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduce) return;
  const SEL = '.hm-gc,.hm-f,.post,.gcard,.tile,.chap-h,.hm-sec>h2,.hm-sec>p,.itile,.chal,.ro-c,.why';
  function frame() {
    const mid = innerHeight * 0.45, span = innerHeight * 0.55;
    document.querySelectorAll(SEL).forEach((el) => {
      const r = el.getBoundingClientRect(); if (r.bottom < -50 || r.top > innerHeight + 50) return;
      const c = r.top + r.height / 2, d = Math.min(1, Math.abs(c - mid) / span);
      const k = d * d;
      el.style.filter = k > 0.04 ? `blur(${(k * 3).toFixed(2)}px)` : 'none';
      el.style.opacity = (1 - k * 0.45).toFixed(3);
      el.style.scale = (1 - k * 0.035).toFixed(4);
      el.classList.toggle('fc-on', k < 0.06);
    });
    // goal hero: focus pulls from the photo to the words as you scroll
    const img = document.querySelector('.gx-bg img');
    if (img) { const y = Math.min(1, scrollY / 380); img.style.filter = `blur(${(y * 6).toFixed(2)}px) saturate(${1 - y * 0.25})`; img.style.transform = `scale(${1 + y * 0.05})`; }
    requestAnimationFrame(frame);
  }
  // Watch: each clip arrives with a focus pull
  new MutationObserver(() => document.querySelectorAll('.rv-video:not(.fc-pulled),.sw-bg:not(.fc-pulled)').forEach((v) => { v.classList.add('fc-pulled'); })).observe(document, { childList: true, subtree: true });
  requestAnimationFrame(frame);
})();
