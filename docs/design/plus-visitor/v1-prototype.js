// Mockup only (not committed): the visitor Plus page built from the real member components and public data.
window.pvMock = async function () {
  window.renderTerminal = () => {}; window.terminalView = () => {}; // mock only: keep the app from redrawing the old page
  const t = term, all = await goals();
  const pick = ['mars', 'moon-base', 'fusion'].filter((s) => all.some((g) => g.slug === s && g.status === 'ready'));
  localFollows.get = () => pick; // sample goals for the mock
  window.ypSave = () => {}; window.ypSaveLocal = () => {}; // a visitor's sample never saves
  const view = document.getElementById('view'), tm = view.querySelector('.tm');
  await ypLoad(t);
  YP.state = { widgets: [{ id: 'live', size: 'm' }, { id: 'number', size: 's' }, { id: 'promise', size: 's' }, { id: 'unlock', size: 'm' }, { id: 'idea', size: 's' }, { id: 'co2', size: 's' }], stack: { done: {}, kept: [], scope: {}, wv: 9 } };
  YP.box = view; YP.day = null; YP.edit = false;
  const tot = t.crossover_totals || {}, price = t.price.replace('/month', ''), yr = t.year_price || '';
  const handles = pick.map((s) => `@${all.find((g) => g.slug === s).handle}`);
  const cta = (cls = '') => `<div class="pv-cta ${cls}"><button class="btn primary pv-buy" type="button" data-sub>Get Plus · ${esc(price)}/month</button>${yr ? `<button class="pv-yr" type="button" data-sub data-yr>or ${esc(yr)}</button>` : ''}</div>`;
  // Crossovers: the real goal web panel, without its lock footer.
  const tmp = document.createElement('div'); tmp.innerHTML = sections(t, 'crossovers');
  const web = tmp.querySelector('.panel'); web?.querySelectorAll('.lockrow,.gate,.tz-f,[data-sub]').forEach((e) => e.closest('.pad,.lockrow,.gate,div')?.remove());
  const cats = (t.preview?.catalysts || []).slice(0, 2), more = Math.max(0, (t.catalysts_total || 0) - cats.length);
  const due = (d) => (/^\d{4}-\d{2}$/.test(d) ? monthLabel(d, true) : d);
  const kindL = (c) => ({ trial: 'A Phase 2–3 trial readout', launch: 'A launch', promise: 'A dated promise from a paper' })[c.kind] || 'A dated item';
  tm.innerHTML = `
  <section class="pv-hero">
    <span class="pv-eye">Parallax Plus</span>
    <h1>Stay informed on the future you care about</h1>
    <p>Each morning, a short stack of what moved on the goals you follow, then a home screen of live widgets. Everything below is real Parallax data, each item sourced.</p>
    ${cta()}
    <small class="pv-free">The feed stays free for everyone.</small>
  </section>
  <section class="pv-sec">
    <div class="pv-h"><span class="pv-n">1</span><div><h2>Your morning stack</h2><p>A live sample from ${handles.slice(0, -1).join(', ')} and ${handles.slice(-1)}. Swipe, tap Got it, or tap … for the full story.</p></div></div>
    <div class="pv-stack" data-yp>${ypStack()}</div>
  </section>
  <section class="pv-sec">
    <div class="pv-h"><span class="pv-n">2</span><div><h2>Your home screen</h2><p>Live readings and sourced facts on your goals. Pick from ${Object.keys(YP_WIDGETS).length} widgets, then size and colour them.</p></div></div>
    <div class="pv-grid">${ypGrid()}</div>
  </section>
  <div class="pv-two">
  <section class="pv-sec">
    <div class="pv-h"><span class="pv-n">3</span><div><h2>Crossovers</h2><p>${tot.links} links between goals. ${tot.keystones} keystone problems move several goals at once.</p></div></div>
    <div class="pv-web">${web ? web.outerHTML : ''}</div>
    <div class="pv-keys"><span class="lbl">Top keystones</span>
      <div class="pv-key"><b>[TEST FIXTURE] Keystone problem title 1</b><small>moves 4 goals</small></div>
      <div class="pv-key"><b>[TEST FIXTURE] Keystone problem title 2</b><small>moves 3 goals</small></div>
      <div class="pv-lock"><span class="tz-lock" aria-hidden="true"></span>${Math.max(0, (tot.keystones || 0) - 2)} more, ranked, with Plus</div></div>
  </section>
  <section class="pv-sec">
    <div class="pv-h"><span class="pv-n">4</span><div><h2>Calendar</h2><p>${t.catalysts_total} trial readouts and promises ahead, on a timeline.</p></div></div>
    <div class="pv-cal">
      ${cats.map((c) => `<div class="pv-ci"><span class="pv-cd">${esc(due(c.date))}</span><div><b>${esc(kindL(c))}</b><small>@${esc(c.goal)}</small></div></div>`).join('')}
      <div class="pv-gate"><div class="pv-ci pv-bl"><span class="pv-cd"></span><div><i></i><i></i></div></div><div class="pv-ci pv-bl"><span class="pv-cd"></span><div><i></i><i></i></div></div><div class="pv-ci pv-bl"><span class="pv-cd"></span><div><i></i><i></i></div></div>
        <div class="pv-gt"><span class="tz-lock" aria-hidden="true"></span>${more} more dates, with Plus</div></div>
    </div>
  </section>
  </div>
  <section class="pv-end"><h2>Your goals, every morning</h2>${cta('c')}</section>`;
  const stackSlot = tm.querySelector('.pv-stack'), grid = tm.querySelector('.pv-grid');
  ypWire(stackSlot); ypRowWire(stackSlot); ypWire(grid);
  tm.querySelectorAll('[data-sub]').forEach((b) => { b.onclick = () => subscribe(b); });
  try { initWebSim(); initGlobe(); } catch (e) { console.error(e); }
  if (typeof ypWFit === 'function') ypWFit();
};
