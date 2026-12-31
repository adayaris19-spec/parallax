// Mockup v3 (not committed to the app): owner's "show about 20% more". Overrides plusVisitor for the screenshots.
window.pvMock3 = async function () {
  const t = term, all = await goals(), view = document.getElementById('view');
  // Widgets: the real widgets on a data snapshot (in the build this snapshot is a fixed object, taken once).
  const pick = ['mars', 'moon-base', 'cancer-blood-test'];
  localFollows.get = () => pick; window.ypSave = () => {}; window.ypSaveLocal = () => {};
  await ypLoad({ ...t, money: {}, catalysts: [] });
  const [fact] = await rest('budget_facts?id=eq.15&select=id,goal_id,fact,amount_usd,year,source_title,source_url');
  YP.facts = [fact];
  YP.state = { widgets: [{ id: 'live', size: 'l' }, { id: 'unlock', size: 'm' }, { id: 'co2', size: 'm' }, { id: 'number', size: 's' }], stack: { done: {}, kept: [], scope: {}, wv: 9 } };
  YP.box = view; YP.edit = false;
  const [post] = await rest(`posts?select=${POST_COLS}&id=eq.472`);
  window.PV3 = { post, g: all.find((x) => x.id === post.goal_id) };
  window.plusVisitor = (t) => pv3Html(t);
  window.plusVisitorWire = pv3Wire;
  window.renderTerminal = (box) => { box.innerHTML = `<div class="tm pv">${pv3Html(term)}</div>`; pv3Wire(box); };
  renderTerminal(view);
};
function pv3Html(t) {
  const tot = t.crossover_totals || {}, cta = `<button class="btn primary pv-buy" type="button" data-sub>Get Plus · ${esc(t.price)}</button>`;
  const lock = (txt) => `<p class="pv-lockl"><span class="tz-lock" aria-hidden="true"></span>${txt}</p>`;
  const exl = (txt, cls = '') => `<span class="pv-ex${cls}">${txt}</span>`;
  const shell = (l) => `<div class="yp-w pv-sh" data-ws="s" aria-hidden="true"><div class="yp-wl">${esc(l)}</div><i></i><i></i><i></i></div>`;
  const grid = `<section class="yp-ws"><div class="yp-grid">${(YP.state.widgets || []).map(ypWidget).filter(Boolean).map(ypWt).join('')}${['Make your call', 'Back the problem', 'Since your last visit'].map(shell).join('')}</div></section>`;
  const KG = ['moon-base', 'reusable-rockets', 'mars', 'planetary-defense', 'space-solar-power', 'clean-orbits'], W0 = t.preview?.crossovers?.web;
  const web = W0 ? { goals: (W0.goals || []).filter((g) => KG.includes(g.slug)), edges: (W0.edges || []).filter((e) => KG.includes(e.a) && KG.includes(e.b)) } : null;
  return `<section class="pv-hero">
    <span class="pv-eye">Parallax Plus</span>
    <h1>Stay informed on the future you care about</h1>
    <p>Every morning, what moved on the goals you follow: the breakthroughs, the setbacks, and the promises that came due. Each one sourced. A few minutes, then you’re caught up.</p>
    <div class="pv-yours"><b>Your Parallax: built around the goals you pick.</b>
      <div class="pv-pick" role="group" aria-label="Example goals">${pvPicker()}</div>
      <small>Pick your goals. Everything below follows them.</small></div>
    ${cta}<small class="pv-free">${t.year_price ? `Or ${esc(t.year_price.replace('/year', ' a year'))}. ` : ''}The feed stays free for everyone.</small>
  </section>
  <section class="pv-sec">
    <div class="pv-h"><span class="pv-n">1</span><div><h2>Your morning stack</h2><p>One card for each thing that moved, with the paper behind it. Clear it, keep it, or open the full story.</p></div></div>
    <p class="pv-mine"><span class="pv-mk">Yours</span>Only the goals you follow. Cleared when you’re caught up, with “Beyond your goals” if you want more.</p>
    <div class="pv-s1">
      <div><div class="pv-deck">${exl('Example · from Dec 2026')}<div class="pv-back b2"></div><div class="pv-back b1"></div><div class="pv-front" data-pvcard></div></div><p class="pv-note">Examples below are real Parallax posts, each sourced.</p></div>
      <div class="pv-side"><p class="pv-live" data-pvtoday${pvToday ? `>${pvTodayHtml(pvToday)}` : ' hidden>'}</p>
        <div class="pv-peek" data-pvpeek></div>
        ${lock('Your stack, and every card’s full deep dive, with Plus')}</div>
    </div>
  </section>
  <section class="pv-sec">
    <div class="pv-h"><span class="pv-n">2</span><div><h2>Your home screen</h2><p>Today’s photos from Mars. The CO2 reading from Mauna Loa. The number that mattered today. Pick from ${Object.keys(YP_WIDGETS).length} widgets and make them yours.</p></div></div>
    <p class="pv-mine"><span class="pv-mk">Yours</span>You choose the widgets, their size, colour and order. Hold and drag to arrange.</p>${exl('Example widgets · from Dec 2026', ' sm')}<div class="pv-ws">${grid}</div>
    ${lock('Live on your goals, with Plus')}
  </section>
  <section class="pv-sec">
    <div class="pv-h"><span class="pv-n">3</span><div><h2>Crossovers</h2><p>${tot.keystones} keystone problems hold up more than one goal. Solve one, and several goals move at once. Plus shows which ones, ranked.</p></div></div>
    <p class="pv-mine"><span class="pv-mk">Yours</span>Toggle to only your goals, and see which of your goals share a problem: @Mars and @MoonBase share 19.</p>
    <div class="pv-cx">
      <div class="pv-web pv-web6">${web ? webSvg(web) : ''}<div class="pv-webc"><div><b>${tot.links}</b><span>links between problems on different goals</span></div><div><b>${tot.keystones}</b><span>keystone problems</span></div></div></div>
      <div class="pv-cxs">
        ${exl('Example keystone', ' sm')}
        <div class="pv-key"><b>Cut launch costs enough to send cargo every window</b><small>Moves 6 goals: @MoonBase, @ReusableRockets, @Mars, @PlanetaryDefense, @SpaceSolar and @CleanOrbits</small></div>
        ${exl('Example ripple · 24 Dec 2026', ' sm')}
        <div class="pv-rip"><small class="pv-tk">Advance · @MoonBase</small><b>Lander-sized laser printer turns fake Moon soil into solid blocks</b><small>Also moves <b>@Mars</b>: make spare parts from Martian materials, and build radiation shielding from Martian soil</small></div>
        ${lock(`${Math.max(0, (tot.keystones || 0) - 1)} more keystones, ranked, and every ripple, with Plus`)}
      </div>
    </div>
  </section>
  <section class="pv-sec">
    <div class="pv-h"><span class="pv-n">4</span><div><h2>Calendar</h2><p>Who promised what, and when it’s due. Trial results, launches and deadlines on one timeline, checked when they arrive.</p></div></div>
    <p class="pv-mine"><span class="pv-mk">Yours</span>Only what’s due on your goals.</p>${exl('Examples · as of 30 Dec 2026', ' sm')}<div class="pv-tl pv-tl3">
      <div class="pv-ti pv-done"><span class="pv-td">2015</span><div><span class="pv-tk">Checked · @ReusableRockets</span><b>In 2006, Ares I crew launches were expected by 2015. The rocket was cancelled.</b><small>Promise check, 29 Dec 2026 · <a href="#/p/462">the full check and its sources</a></small></div></div>
      <div class="pv-ti"><span class="pv-td">Feb 2027</span><div><span class="pv-tk">Trial readout · @CancerBloodTest</span><b>Clear Me: Interception Trial to Detect and Clear Molecular Residual Disease in Patients With High-risk Melanoma</b><small>Phase 2 · University Health Network, Toronto · readout expected Feb 2027 · <a href="https://clinicaltrials.gov/study/NCT06319196" target="_blank" rel="noopener">ClinicalTrials.gov</a></small></div></div>
      <div class="pv-ti"><span class="pv-td">Jun 2027</span><div><span class="pv-tk">Launch · @MoonBase</span><b>SLS Block 1 | Artemis III</b><small>NASA · no earlier than June 2027 · <a href="https://ll.thespacedevs.com/2.3.0/launches/8034d81b-af96-460c-a7b7-5c8e7f1a1d86/" target="_blank" rel="noopener">Launch Library 2</a></small></div></div>
      <div class="pv-ti"><span class="pv-td">2028</span><div><span class="pv-tk">Promise due 2028 · @Mars</span><b>“Elon Musk publicly aimed for SpaceX to fly a human crew to Mars by about 2028.”</b><small>Made in 2018 · <a href="http://hdl.handle.net/11427/29855" target="_blank" rel="noopener">Human settlement of Mars in the context of the Outer Space Treaty 1967</a></small></div></div>
      <div class="pv-ti pv-bl" aria-hidden="true"><span class="pv-td"></span><div><i></i><i></i></div></div></div>
    ${lock(t.catalysts_total ? `${t.catalysts_total} dates ahead in all, with Plus` : 'Every date, with Plus')}
  </section>
  <section class="pv-sec">
    <div class="pv-h"><span class="pv-n">5</span><div><h2>Just yours</h2><p>Small things that know it’s you.</p></div></div>
    <div class="pv-x3">
      <div><b>Since your last visit</b><span>What moved on your goals since you were last here.</span></div>
      <div><b>Your streak</b><span>Days in a row you checked in, and your best run.</span></div>
      <div><b>Make your call</b><span>Answer a dated question on your goals, see what everyone called, then see how it resolved.</span></div>
    </div>
  </section>
  <section class="pv-end"><h2>Your Parallax, every morning.</h2>${cta}</section>`;
}
async function pv3Wire(box) {
  box.querySelectorAll('[data-sub]').forEach((b) => { b.onclick = () => subscribe(b); });
  const { post: p, g } = window.PV3, slot = box.querySelector('[data-pvcard]'), peek = box.querySelector('[data-pvpeek]');
  slot.innerHTML = ypCard({ id: `ex:${p.id}`, kind: 'post', day: p.created_at.slice(0, 10), g, p }, 0);
  const more = slot.querySelector('.yp-more');
  // The peek: the deep dive's first section open, the rest locked.
  if (more && peek) {
    const secs = [...more.querySelectorAll('section.yp-dd')];
    peek.innerHTML = `<span class="pv-pk">Deep dive · example</span>${secs[0] ? secs[0].outerHTML : ''}<div class="pv-pkl" aria-hidden="true">${secs.slice(1).map((s) => `<p><b>${esc(s.querySelector('h4')?.textContent || '')}</b><i></i><i></i></p>`).join('')}</div>`;
  }
  slot.querySelectorAll('[data-ypgot]').forEach((b) => { b.parentElement.outerHTML = '<p class="pv-dd"><span class="tz-lock" aria-hidden="true"></span>Deep dive with Plus</p>'; });
  slot.querySelectorAll('.yp-when').forEach((e) => { e.textContent = ypDm(p.meta?.event_date || p.created_at); });
  slot.querySelectorAll('.yp-more,[data-ypmore]').forEach((e) => e.remove());
  const grid = box.querySelector('.pv-ws'); ypWire(grid);
  // The 6-goal web: crop the drawing to what's in it, so its labels read at phone size.
  box.querySelectorAll('.pv-web6 svg.web').forEach((sv) => { const bb = sv.getBBox(); sv.setAttribute('viewBox', `${(bb.x - 8).toFixed(0)} ${(bb.y - 8).toFixed(0)} ${(bb.width + 16).toFixed(0)} ${(bb.height + 16).toFixed(0)}`); });
  if (typeof ypWFit === 'function') ypWFit();
  const since = new Date(Date.now() - 86_400_000).toISOString();
  const n = await rest(`posts?select=id,goals!inner(status)&goals.status=eq.ready&kind=in.(advance,setback,bottleneck,solved,milestone,promise,announcement,forgotten)&created_at=gte.${encodeURIComponent(since)}`).then((r) => r.length, () => null);
  if (n) pvToday = n; const el = box.querySelector('[data-pvtoday]'); if (el && n) { el.innerHTML = pvTodayHtml(n); el.hidden = false; }
}

const PV_PICK = ['mars', 'moon-base', 'cancer-blood-test', 'fusion', 'end-alzheimers', 'clean-water', 'coral-reefs', 'restore-sight', 'useful-quantum-computing', 'end-malaria'];
function pvPicker() {
  const on = new Set(['mars', 'moon-base', 'cancer-blood-test']);
  return PV_PICK.map((s) => (goalsCache || []).find((g) => g.slug === s && g.status === 'ready')).filter(Boolean).map((g) => { const pic = g.pics?.[0] && safeUrl(smallPic(g.pics[0], 'a'));
    return `<button type="button" class="pv-g" aria-pressed="${on.has(g.slug)}" data-pvg>${pic ? `<img src="${esc(pic)}" alt="" loading="lazy">` : '<i></i>'}<span>@${esc(g.handle)}</span></button>`; }).join('');
}
document.addEventListener('click', (e) => { const b = e.target.closest?.('[data-pvg]'); if (b) b.setAttribute('aria-pressed', String(b.getAttribute('aria-pressed') !== 'true')); });
