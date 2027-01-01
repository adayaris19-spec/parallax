// Mockup only (not in the app): the home feed as a live newsroom, from real timestamps only.
window.lfMock = async function ({ member = false, quiet = false, sim = 0 } = {}) {
  // sim: minutes after the newest post, to show the live state (labelled as simulated on screen).
  const now0 = Date.now();
  let now = now0;
  const H = 3600e3, iso = (ms) => new Date(ms).toISOString();
  const ago = (t) => { const m = Math.max(0, Math.round((now - Date.parse(t)) / 60000)); return m < 1 ? 'just now' : m < 60 ? `${m} min ago` : m < 24 * 60 ? `${Math.floor(m / 60)} h${m % 60 && m < 180 ? ` ${m % 60} min` : ''} ago` : `${Math.floor(m / 1440)} d ago`; };
  const G = (id) => (goalsCache || []).find((g) => g.id === id), fol = new Set(member ? localFollows.get() : []);
  const mine = (id) => !member || fol.has(G(id)?.slug);
  const [posts, proms, stories] = await Promise.all([
    rest(`posts?select=id,kind,goal_id,created_at,headline,plain_headline&kind=neq.mapped&created_at=gte.${encodeURIComponent(iso(now - 24 * H))}&order=created_at.desc`),
    rest(`promises?select=id,goal_id,status,claim,checked_at&checked_at=gte.${encodeURIComponent(iso(now - 7 * 24 * H))}&order=checked_at.desc&limit=6`).catch(() => []),
    rest('goal_stories?select=id,goal_id,trigger,created_at&order=created_at.desc&limit=4').catch(() => []),
  ]);
  if (sim && posts[0]) now = Date.parse(posts[0].created_at) + sim * 60e3;
  const P = posts.filter((p) => mine(p.goal_id)), lastCheck = (goalsCache || []).map((g) => g.pulsed_at).filter(Boolean).sort().at(-1);
  const hour = P.filter((p) => now - Date.parse(p.created_at) < H).length, newest = P[0]?.created_at;
  const live = !quiet && newest && now - Date.parse(newest) < H;
  const today = P.filter((p) => new Date(p.created_at).toISOString().slice(0, 10) === new Date(now + H).toISOString().slice(0, 10)).length; // UTC+1 day
  const lastAny = quiet ? iso(now - 3 * H - 12 * 60e3) : newest; // the quiet state is a simulation of a slow afternoon
  const strip = `<section class="lf-s${live ? ' on' : ''}" aria-live="polite"><span class="lf-dot" aria-hidden="true"></span>${sim ? '<em class="lf-sim">Simulated: the same page ' + sim + ' min after a post lands</em>' : quiet ? '<em class="lf-sim">Simulated: a slow afternoon, 3 h with nothing new</em>' : ''}
    <div class="lf-m"><b>${live ? 'Reporting now' : `Last update ${ago(lastAny)}`}</b><span>${quiet ? 'Nothing new since then.' : `${hour ? `${hour} new post${hour === 1 ? '' : 's'} in the last hour · ` : ''}${today} today${member ? ' on your goals' : ''}${lastCheck ? ` · last check ${ago(lastCheck)}` : ''}`}</span></div>
    ${quiet ? '' : `<span class="lf-today"><b class="mono">${today}</b><small>today on Parallax${member ? ', your goals' : ''}</small></span>`}</section>`;
  const ev = [
    ...P.slice(0, 5).map((p) => ({ t: p.created_at, html: `<span class="sig ${esc(p.kind)}">${esc(POST_SIGN[p.kind] || p.kind)}</span><b>@${esc(G(p.goal_id)?.handle || '')}</b> ${esc(ypCut(p.plain_headline || p.headline, 70))}` })),
    // a check that made a post is shown once, as the post
    ...proms.filter((x) => mine(x.goal_id) && !P.some((p) => p.kind === 'promise' && p.goal_id === x.goal_id && Math.abs(Date.parse(p.created_at) - Date.parse(x.checked_at)) < 3 * H)).slice(0, 3).map((x) => ({ t: x.checked_at, html: `<span class="lf-k">Promise checked</span><b>@${esc(G(x.goal_id)?.handle || '')}</b> ${esc(PSTATUS[x.status] || x.status)}: ${esc(ypCut(x.claim, 60))}` })),
    ...stories.filter((x) => mine(x.goal_id)).slice(0, 2).map((x) => ({ t: x.created_at, html: `<span class="lf-k">Story made</span><b>@${esc(G(x.goal_id)?.handle || '')}</b> from a ${esc(x.trigger)}` })),
  ].sort((a, b) => b.t.localeCompare(a.t)).slice(0, 8);
  const ticker = quiet ? '' : `<section class="lf-t" aria-label="Latest activity"><div class="lf-th"><span class="kick">The desk</span><small>what Parallax did, newest first</small></div><ol>${ev.map((e) => `<li><time>${esc(ago(e.t))}</time><span>${e.html}</span></li>`).join('')}</ol></section>`;
  const view = document.getElementById('view'); view.querySelectorAll('.lf-s,.lf-t,.lf-new,.lf-cap').forEach((e) => e.remove());
  if (member) view.querySelector('.intro')?.remove();
  const anchor = view.querySelector('.fsort'); anchor?.insertAdjacentHTML('beforebegin', strip + ticker);
  // Fresh tiles: "Just in" under an hour, "New" under 6 hours, from each tile's own time.
  if (!quiet) view.querySelectorAll('.post time[datetime]').forEach((t) => { const age = now - Date.parse(t.getAttribute('datetime')); if (age < 6 * H) { t.classList.add('lf-b', age < H ? 'in' : 'nw'); t.textContent = `${age < H ? 'Just in' : 'New'} · ${ago(t.getAttribute('datetime'))}`; } });
  // What arrives while the page is open: a pill at the top, tap to slide them in (no reload).
  if (!quiet) anchor?.insertAdjacentHTML('afterend', `<button type="button" class="lf-new">↑ 2 new posts · tap to show</button><p class="lf-cap">Mock: this pill appears only when posts land while the page is open; a tap slides them in.</p>`);
};
