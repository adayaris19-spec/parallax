// Mockup only (not in the app): a goal's Reels on its own page. Built on the live #340 goal page and live data.
window.grMock = async function (mode) {
  const g = goalCtx.g, L = goalCtx.leaves, base = `#/g/${encodeURIComponent(g.slug)}`;
  const pics = (g.pics || []).map((x) => safeUrl(smallPic(x, 'h') || x)).filter(Boolean);
  // The first Reel is planned ("Could we stop an asteroid?"); the other two are real rows in `reels` (440, 441), not yet rendered.
  const REELS = [
    { title: 'Could we stop an asteroid?', anim: true, pic: pics[0], note: 'Planned · first 3D Reel' },
    { title: 'We found the world-enders, not the city-killers', anim: true, pic: pics[1] || pics[0], note: 'reels #440' },
    { title: 'You can’t deflect a rock nobody has seen', anim: false, pic: pics[2] || pics[0], note: 'reels #441' },
  ];
  // Owner, Jan 1: the goal card is always first, arriving from Instagram too. The films are a row of vertical
  // posters directly below it, one or many; none, nothing. No arrival view.
  const list = mode === 'one' ? REELS.slice(0, 1) : mode === 'none' ? [] : REELS;
  const play = '<span class="grl-play" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M8 5.5v13l11-6.5z"/></svg></span>';
  const poster = (r) => `<button type="button" class="grl-p" aria-label="Play “${esc(r.title)}” with sound" style="background-image:url('${esc(r.pic || '')}')">${play}${r.anim ? '<span class="grl-an">Animation · not to scale</span>' : ''}<span class="grl-mk">Mockup poster</span></button>`;
  const view = document.getElementById('view');
  view.querySelectorAll('.grl').forEach((e) => e.remove());
  if (!list.length) return;
  const row = `<section class="grl grl-n" style="--gh:${hue(g.slug)}"><div class="grl-h"><span class="kick">Films on this goal${list.length > 1 ? ` · ${list.length}` : ''}</span><span class="grl-hint">Tap to play, with sound</span></div><div class="grl-row">${list.map((r) => `<div class="grl-i">${poster(r)}<b>${esc(r.title)}</b><small><a href="#/how">Sources</a></small></div>`).join('')}</div></section>`;
  view.querySelector('.gx')?.insertAdjacentHTML('afterend', row);
};
