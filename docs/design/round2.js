/* Parallax · Round 2 mockup helpers (injected for screenshots only).
   Phase 2 moves these into index.html's own render code. */
(function () {
  // Goal hero visual: a light-glass "goal planet" built from the goal's own avatar,
  // tinted with a hue derived from the goal's slug. Decorative only: no numbers, no claims.
  function hue(slug) { let h = 0; for (const c of slug) h = (h * 31 + c.charCodeAt(0)) % 360; return h; }
  window.pxHeroArt = function (slug, avatarUrl) {
    const h = hue(slug), h2 = (h + 48) % 360, id = 'a' + h;
    const img = avatarUrl ? `<image href="${avatarUrl}" x="122" y="122" width="156" height="156" preserveAspectRatio="xMidYMid slice" clip-path="url(#${id}c)"/>` : '';
    return `<svg class="px-art" viewBox="0 0 400 400" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
  <defs>
    <linearGradient id="${id}bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="hsl(${h} 95% 97%)"/><stop offset="1" stop-color="hsl(${h2} 90% 91%)"/></linearGradient>
    <radialGradient id="${id}s" cx=".35" cy=".3" r=".75"><stop offset="0" stop-color="#fff" stop-opacity=".95"/><stop offset=".45" stop-color="hsl(${h} 95% 82%)" stop-opacity=".35"/><stop offset="1" stop-color="hsl(${h2} 85% 55%)" stop-opacity=".55"/></radialGradient>
    <linearGradient id="${id}t" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="hsl(${h} 95% 60%)" stop-opacity="0"/><stop offset="1" stop-color="hsl(${h2} 95% 62%)"/></linearGradient>
    <clipPath id="${id}c"><circle cx="200" cy="200" r="78"/></clipPath>
    <filter id="${id}b" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="28"/></filter>
    <filter id="${id}g" x="-200%" y="-200%" width="500%" height="500%"><feGaussianBlur stdDeviation="5"/></filter>
    <pattern id="${id}d" width="16" height="16" patternUnits="userSpaceOnUse"><circle cx="1.5" cy="1.5" r="1" fill="hsl(${h} 60% 40%)" opacity=".12"/></pattern>
  </defs>
  <rect width="400" height="400" fill="url(#${id}bg)"/>
  <rect width="400" height="400" fill="url(#${id}d)"/>
  <circle cx="320" cy="80" r="130" fill="hsl(${h} 95% 72%)" opacity=".55" filter="url(#${id}b)"/>
  <circle cx="70" cy="340" r="140" fill="hsl(${h2} 95% 74%)" opacity=".55" filter="url(#${id}b)"/>
  <g class="px-rings" transform="rotate(-18 200 205)" fill="none">
    <ellipse cx="200" cy="205" rx="176" ry="64" stroke="#fff" stroke-width="1.4" opacity=".9"/>
    <ellipse cx="200" cy="205" rx="132" ry="48" stroke="hsl(${h} 80% 60%)" stroke-width="1" opacity=".45"/>
    <path d="M 24 205 A 176 64 0 0 0 330 249" stroke="url(#${id}t)" stroke-width="3.2" stroke-linecap="round"/>
  </g>
  ${img}
  <circle cx="200" cy="200" r="78" fill="url(#${id}s)"/>
  <ellipse cx="176" cy="160" rx="34" ry="18" fill="#fff" opacity=".55" transform="rotate(-28 176 160)"/>
  <circle cx="200" cy="200" r="78.5" fill="none" stroke="#fff" stroke-width="1.6" opacity=".9"/>
  <g class="px-bead" transform="translate(316 262)"><circle r="14" fill="hsl(${h2} 95% 65%)" opacity=".7" filter="url(#${id}g)"/><circle r="6" fill="#fff"/></g>
</svg>`;
  };
  window.pxMark = `<svg class="brand-mark" viewBox="0 0 26 26" aria-hidden="true"><defs>
  <linearGradient id="pxm" x1="0" y1="1" x2="1" y2="0"><stop offset="0" stop-color="#2450E8"/><stop offset=".55" stop-color="#7B3FE4"/><stop offset="1" stop-color="#C2187A"/></linearGradient>
  <radialGradient id="pxmb"><stop offset="0" stop-color="#fff"/><stop offset=".45" stop-color="#fff"/><stop offset="1" stop-color="#B98CFF" stop-opacity="0"/></radialGradient></defs>
  <path d="M5 20.5 13 5.5 21 20.5" fill="none" stroke="url(#pxm)" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"/>
  <path d="M5 20.5h16" stroke="url(#pxm)" stroke-width="1.75" stroke-linecap="round" stroke-dasharray=".1 3.4" opacity=".7"/>
  <circle cx="5" cy="20.5" r="2.5" fill="#2450E8"/><circle cx="21" cy="20.5" r="2.5" fill="#C2187A"/>
  <circle cx="13" cy="5.5" r="5" fill="url(#pxmb)" opacity=".9"/><circle cx="13" cy="5.5" r="2.6" fill="#fff" stroke="url(#pxm)" stroke-width="1.4"/></svg>`;

  function apply() {
    document.querySelectorAll('.brand-mark:not(.px2)').forEach((m) => { m.outerHTML = window.pxMark.replace('class="brand-mark"', 'class="brand-mark px2"'); });
    const gx = document.querySelector('.gx:not(.px2)');
    if (gx) {
      gx.classList.add('px2');
      const slug = (location.hash.split('/')[2] || 'x').split('?')[0];
      const av = gx.querySelector('.gx-who .av');
      const url = av ? (getComputedStyle(av).backgroundImage.match(/url\("?(.*?)"?\)/) || [])[1] : '';
      let bg = gx.querySelector('.gx-bg');
      if (!bg) { bg = document.createElement('div'); bg.className = 'gx-bg'; gx.prepend(bg); }
      bg.innerHTML = window.pxHeroArt(slug, url);
    }
  }
  new MutationObserver(apply).observe(document, { childList: true, subtree: true });
  apply();
})();
