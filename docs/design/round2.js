/* Parallax · Round 2 (revised) mockup helpers, injected for screenshots only.
   Rule: credible, premium science, never playful or gamey. Real photography only. */
(function () {
  // Bright, real, public-domain images, framed editorially. A goal without a good bright image gets no image.
  const HERO = {
    'moon-base': {
      src: 'https://images-assets.nasa.gov/image/as17-145-22162/as17-145-22162~medium.jpg',
      pos: '50% 42%',
      credit: 'Apollo 17, Taurus-Littrow valley, 1972 · NASA'
    },
    'restore-coral-reefs': {
      src: 'https://images-assets.nasa.gov/image/PIA12502/PIA12502~medium.jpg',
      pos: '70% 35%',
      credit: 'New Caledonia reef lagoons · NASA/METI/ASTER Science Team'
    }
  };
  window.pxMark = `<svg class="brand-mark" viewBox="0 0 26 26" aria-hidden="true">
  <path d="M5 20.5 13 5.5 21 20.5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" opacity=".55"/>
  <path d="M5 20.5h16" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-dasharray=".1 3.4" opacity=".55"/>
  <circle cx="5" cy="20.5" r="2.4" fill="currentColor"/><circle cx="21" cy="20.5" r="2.4" fill="currentColor"/>
  <circle cx="13" cy="5.5" r="2.9" fill="#3A2FD0"/></svg>`;

  function apply() {
    document.querySelectorAll('.brand-mark:not(.px2)').forEach((m) => { m.outerHTML = window.pxMark.replace('class="brand-mark"', 'class="brand-mark px2"'); });
    const gx = document.querySelector('.gx:not(.px2)');
    if (!gx) return;
    gx.classList.add('px2');
    const slug = (location.hash.split('/')[2] || '').split('?')[0];
    const pick = HERO[slug];
    let bg = gx.querySelector('.gx-bg');
    if (!pick) { if (bg) bg.remove(); gx.classList.add('px-noimg'); return; }
    if (!bg) { bg = document.createElement('div'); bg.className = 'gx-bg'; gx.prepend(bg); }
    bg.innerHTML = `<img class="px-photo" src="${pick.src}" alt="" style="object-position:${pick.pos}"><span class="px-credit">${pick.credit}</span>`;
  }
  new MutationObserver(apply).observe(document, { childList: true, subtree: true });
})();
