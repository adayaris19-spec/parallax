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
  const list = mode === 'one' || mode === 'arrive' ? REELS.slice(0, 1) : REELS;
  const play = '<span class="grl-play" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M8 5.5v13l11-6.5z"/></svg></span>';
  const poster = (r, big) => `<button type="button" class="grl-p${big ? ' big' : ''}" aria-label="Play “${esc(r.title)}” with sound" style="background-image:url('${esc(r.pic || '')}')">${play}${r.anim ? '<span class="grl-an">Animation · not to scale</span>' : ''}<span class="grl-mk">Mockup poster</span></button>`;
  const one = (r) => `<section class="gs grl grl-1"><div class="kick">Watch</div><div class="grl-g">${poster(r, true)}<div class="grl-t"><h2>${esc(r.title)}</h2><p class="grl-s">A short film on this goal. It ends on where the goal stands today, from the numbers on this page.</p><p class="grl-m">Tap to play, with sound · <a href="#/how">Sources</a></p></div></div></section>`;
  const row = (rs) => `<section class="gs grl grl-n"><div class="kick">Watch · ${rs.length} films on this goal</div><div class="grl-row">${rs.map((r) => `<div class="grl-i">${poster(r)}<b>${esc(r.title)}</b><small><a href="#/how">Sources</a></small></div>`).join('')}</div></section>`;
  const block = list.length === 1 ? one(list[0]) : row(list);
  // Where this stands today: live numbers only.
  const solved = L.filter((l) => l.status === 'solved').length, moved = (goalCtx.posts || []).find((p) => ['advance', 'setback', 'solved', 'bottleneck', 'milestone'].includes(p.kind));
  const pr = (await rest(`promises?goal_id=eq.${g.id}&status=in.(kept,broken)&select=status,claim,made_year,due_year&order=due_year.desc&limit=1`))[0];
  const strip = `<section class="grs" aria-label="Where this stands today"><div class="grs-h"><span class="kick">Where this stands today</span><a href="${base}">@${esc(g.handle)} →</a></div><div class="grs-g">
    <div class="grs-c"><small>Problems solved</small><b class="mono">${solved}<span> of ${L.length}</span></b><i class="grs-bar"><i style="width:${(solved / L.length * 100).toFixed(1)}%"></i></i></div>
    ${moved ? `<div class="grs-c"><small>Last to move · ${esc(ypDm(moved.created_at))}</small><p><span class="sig ${esc(moved.kind)}">${esc(POST_SIGN[moved.kind] || moved.kind)}</span> ${esc(moved.plain_headline || moved.headline)}</p></div>` : ''}
    ${pr ? `<div class="grs-c grs-pr pr-${esc(pr.status)}"><small>A promise · ${esc(pr.made_year)} → ${esc(pr.due_year)}</small><p><b class="grs-v">${esc(PSTATUS[pr.status])}.</b> ${esc(pr.claim)}</p></div>` : ''}
  </div></section>`;
  const view = document.getElementById('view'), why = view.querySelector('.gbody > .gwhy');
  view.querySelectorAll('.grl,.gr-arr').forEach((e) => e.remove());
  if (mode === 'arrive') view.insertAdjacentHTML('afterbegin', `<div class="gr-arr" style="--gh:${hue(g.slug)}"><p class="gr-from">From the Reel</p>${one(list[0]).replace('<div class="kick">Watch</div>', '')}${strip}</div>`);
  else if (mode !== 'none' && why) why.insertAdjacentHTML('afterend', block);
};
