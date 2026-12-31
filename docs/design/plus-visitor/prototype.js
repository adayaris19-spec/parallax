// Mockup only (not committed to the app): the visitor Plus page, owner's brief of Dec 30 19:19.
// A fixed example set (real, sourced, dated) and live counts; content stays behind the paywall.
const PV_EX = { post: {"id": 372, "goal_id": 9, "node_key": "b1.4", "kind": "advance", "headline": "Human neurons reveal a protein behind APOE2's protection against Alzheimer's", "body": "In matched human neurons, APOE4 cells formed oddly dense synapses, while protective APOE2 cells had more of the protein EIF4A1, also raised in APOE2 carriers' brains. Comparing risky and protective versions helps show which APOE4 effects really matter.", "plain_headline": "Human neurons reveal a protein behind APOE2's protection against Alzheimer's", "plain_body": "In matched human neurons, APOE4 cells formed oddly dense synapses, while protective APOE2 cells had more of the protein EIF4A1, also raised in APOE2 carriers' brains. Comparing risky and protective versions helps show which APOE4 effects really matter.", "media": {"v": 2, "url": "https://pub-e82a364f182748dabb3f95b2209b8fa0.r2.dev/pictures/end-alzheimers/574df20358e0.png", "alts": [{"url": "https://pub-e82a364f182748dabb3f95b2209b8fa0.r2.dev/pictures/end-alzheimers/77ca28021cce.jpg", "kind": "image", "shot": "micro", "tier": "subject", "score": 7, "width": 1280, "credit": "ZEISS Microscopy from Germany via Wikimedia Commons", "height": 814, "poster": "https://pub-e82a364f182748dabb3f95b2209b8fa0.r2.dev/pictures/end-alzheimers/77ca28021cce.jpg", "source": "commons", "focal_y": 40, "license": "CC BY 2.0", "source_url": "https://commons.wikimedia.org/wiki/File:Cultured_Rat_Hippocampal_Neuron_(24327909026).jpg"}], "kind": "image", "shot": "micro", "tier": "subject", "score": 7, "width": 1280, "credit": "ManuelSchottdorf via Wikimedia Commons", "height": 1100, "poster": "https://pub-e82a364f182748dabb3f95b2209b8fa0.r2.dev/pictures/end-alzheimers/574df20358e0.png", "source": "commons", "focal_y": 50, "license": "CC BY-SA 4.0", "source_url": "https://commons.wikimedia.org/wiki/File:GFP_Neurons.png"}, "sources": [{"id": "W7253217964", "url": "https://doi.org/10.1038/s41467-026-80275-4", "year": 2026, "title": "EIF4A1-dependent translation mediates APOE2-driven synaptic regulation and attenuates Alzheimer\u2019s disease\u2013associated pathways in human neurons", "venue": "Nature Communications", "first_author": "Tyne L.M. McHugh"}], "independent_sources": 1, "expert_reviewed": false, "reviewer": null, "created_at": "2026-12-24T00:40:05.930201+00:00", "meta": null}, postGoal: "end-alzheimers", promise: {"id": 17, "goal_id": 4, "claim": "Wind and solar would supply 50\u2013100% of Australia's electricity within about ten years, requiring storage and more transmission to keep the grid stable.", "quote": "As wind and PV energy generation extends into the 50-100% range over the next decade, a combination of additional interstate high voltage transmission, demand management and local storage is required to stabilise the grid.", "source": {"id": "W2796716351", "url": "https://doi.org/10.13140/rg.2.2.34287.89762", "year": 2017, "title": "Off-River Pumped Hydro Energy Storage (PHES) Site Searching Methods and Results", "venue": "ANU Open Research (Australian National University)", "first_author": "Kirsten Anderson"}, "status": "pending", "made_year": 2017, "due_year": 2027, "handle": "GridStorage"} };
window.pvMock = async function () {
  window.renderTerminal = () => {}; window.terminalView = () => {}; // mock only: keep the app from redrawing the old page
  const t = term, all = await goals(), view = document.getElementById('view'), tm = view.querySelector('.tm');
  const since = new Date(Date.now() - 86400000).toISOString();
  const today = (await rest(`posts?select=id&kind=in.(advance,setback,bottleneck,solved,milestone,promise,announcement,forgotten)&created_at=gte.${encodeURIComponent(since)}`).catch(() => [])).length;
  const tot = t.crossover_totals || {}, price = t.price;
  const g = all.find((x) => x.slug === PV_EX.postGoal) || {};
  YP.goals = [g]; YP.t = t; YP.state = { widgets: [{ id: 'live', size: 'm' }, { id: 'number', size: 's' }, { id: 'co2', size: 's' }], stack: { done: {}, kept: [], scope: {}, wv: 9 } };
  const card = ypCard({ id: 'ex:post:' + PV_EX.post.id, kind: 'post', day: PV_EX.post.created_at.slice(0, 10), g, p: PV_EX.post }, 0);
  // Widgets: the real look (layout, sizes, colours), with public data for the sample goals; content is blurred.
  const pick = ['mars', 'moon-base', 'fusion'].filter((s) => all.some((x) => x.slug === s && x.status === 'ready'));
  localFollows.get = () => pick; window.ypSave = () => {}; window.ypSaveLocal = () => {};
  const keepState = YP.state; await ypLoad(t); YP.state = keepState; YP.box = view; YP.edit = false;
  const tmp = document.createElement('div'); tmp.innerHTML = sections(t, 'crossovers');
  const web = tmp.querySelector('.panel .gwrap');
  const pr = PV_EX.promise, prSrc = pr.source || {};
  const cta = `<div class="pv-cta"><button class="btn primary pv-buy" type="button" data-sub>Get Plus · ${esc(price)}</button></div>`;
  const lock = (txt) => `<div class="pv-lockl"><span class="tz-lock" aria-hidden="true"></span>${txt}</div>`;
  tm.innerHTML = `
  <section class="pv-hero">
    <span class="pv-eye">Parallax Plus</span>
    <h1>Stay informed on the future you care about</h1>
    <p>Each morning, a short stack of what moved on the goals you follow. Then a home screen of live widgets, the problems goals share, and what's due next.</p>
    ${cta}
    <small class="pv-free">${t.year_price ? `Or ${esc(t.year_price.replace('/year', ' a year'))}. ` : ''}The feed stays free for everyone.</small>
  </section>
  <section class="pv-sec">
    <div class="pv-h"><span class="pv-n">1</span><div><h2>Your morning stack</h2><p>What moved on the goals you follow, one sourced card at a time.</p></div></div>
    <div class="pv-s1">
      <div class="pv-deck"><span class="pv-ex">Example from Dec 2026</span><div class="pv-back b2"></div><div class="pv-back b1"></div><div class="pv-front">${card}</div></div>
      <div class="pv-txt"><div class="pv-live"><b>${today}</b><span>new cards today across Parallax</span></div>
        ${lock('Your stack, and every card’s deep dive, with Plus')}</div>
    </div>
  </section>
  <section class="pv-sec">
    <div class="pv-h"><span class="pv-n">2</span><div><h2>Your home screen</h2><p>Widgets you pick from ${Object.keys(YP_WIDGETS).length}, in three sizes and four colours: live photos, today's CO2, a sourced number of the day, and more.</p></div></div>
    <div class="pv-grid">${ypGrid()}</div>
    ${lock('Live on your goals, with Plus')}
  </section>
  <div class="pv-two">
  <section class="pv-sec">
    <div class="pv-h"><span class="pv-n">3</span><div><h2>Crossovers</h2><p>Where solving one problem moves more than one goal.</p></div></div>
    <div class="pv-web">${web ? web.outerHTML : ''}<div class="pv-webc"><div><b>${tot.links}</b><span>links between goals</span></div><div><b>${tot.keystones}</b><span>keystone problems</span></div></div></div>
    ${lock('Which problems, ranked, with Plus')}
  </section>
  <section class="pv-sec">
    <div class="pv-h"><span class="pv-n">4</span><div><h2>Calendar</h2><p>${t.catalysts_total} trial readouts and promises ahead, on one timeline.</p></div></div>
    <div class="pv-tl">
      <div class="pv-ti"><span class="pv-ex sm">Example</span><span class="pv-td">${pr.due_year}</span><div><span class="pv-tk">Promise due · @${esc(PV_EX.promise.handle)}</span><b>“${esc(pr.claim)}”</b><small>Made in ${pr.made_year} · ${prSrc.url ? `<a href="${esc(prSrc.url)}" target="_blank" rel="noopener">${esc(prSrc.title || 'Source')}</a>` : ''}</small></div></div>
      <div class="pv-ti pv-bl"><span class="pv-td"></span><div><i></i><i></i></div></div>
      <div class="pv-ti pv-bl"><span class="pv-td"></span><div><i></i><i></i></div></div>
    </div>
    ${lock('Every date, with Plus')}
  </section>
  </div>
  <section class="pv-end"><h2>Your goals, every morning</h2>${cta}</section>`;
  const grid = tm.querySelector('.pv-grid'); ypWire(grid);
  // The example card is static: no Got it, no Keep; "…" becomes the lock.
  tm.querySelectorAll('.pv-front [data-ypgot]').forEach((b) => { const row = b.parentElement; row.innerHTML = '<span class="pv-dd"><span class="tz-lock" aria-hidden="true"></span>Deep dive with Plus</span>'; });
  tm.querySelectorAll('.pv-front .yp-when').forEach((e) => { e.textContent = ypDm(PV_EX.post.created_at); });
  tm.querySelectorAll('.pv-front a').forEach((a) => { a.setAttribute('tabindex', '-1'); });
  tm.querySelectorAll('[data-sub]').forEach((b) => { b.onclick = () => subscribe(b); });
  try { initWebSim(); initGlobe(); } catch (e) { console.error(e); }
  if (typeof ypWFit === 'function') ypWFit();
};
