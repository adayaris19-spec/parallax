// Mockup v3 (not committed to the app): owner's "show about 20% more". Overrides plusVisitor for the screenshots.
window.pvMock3 = async function () {
  const t = term, all = await goals(), view = document.getElementById('view');
  // Widgets: the real widgets on a data snapshot (in the build this snapshot is a fixed object, taken once).
  const pick = ['moon-base', 'mars', 'end-alzheimers'];
  localFollows.get = () => pick; window.ypSave = () => {}; window.ypSaveLocal = () => {};
  await ypLoad({ ...t, money: {}, catalysts: [] });
  const [fact] = await rest('budget_facts?id=eq.15&select=id,goal_id,fact,amount_usd,year,source_title,source_url');
  YP.facts = [fact];
  YP.state = { widgets: [{ id: 'live', size: 'l' }, { id: 'unlock', size: 'm' }, { id: 'co2', size: 'm' }, { id: 'number', size: 's' }], stack: { done: {}, kept: [], scope: {}, wv: 9 } };
  YP.box = view; YP.edit = false;
  const [post] = await rest(`posts?select=${POST_COLS}&id=eq.463`);
  window.PV3 = { post, g: all.find((x) => x.id === post.goal_id) };
  window.PV5 = await pv5Data(pick);
  window.plusVisitor = (t) => pv3Html(t);
  window.plusVisitorWire = pv3Wire;
  window.renderTerminal = (box) => { box.innerHTML = `<div class="tm pv">${pv3Html(term)}</div>`; pv3Wire(box); };
  renderTerminal(view);
  document.querySelectorAll('header a[href="#/plus"], header a[href^="#/plus"]').forEach((a) => { if (a.textContent.trim() === 'Plus') a.textContent = 'Your Parallax'; });
};
function pv3Html(t) {
  const tot = t.crossover_totals || {}, cta = `<button class="btn primary pv-buy" type="button" data-sub>Get Your Parallax · ${esc(t.price)}</button>`;
  const lock = (txt) => `<p class="pv-lockl"><span class="tz-lock" aria-hidden="true"></span>${txt}</p>`;
  const exl = (txt, cls = '') => `<span class="pv-ex${cls}">${txt}</span>`;
  const shell = (l) => `<div class="yp-w pv-sh" data-ws="s" aria-hidden="true"><div class="yp-wl">${esc(l)}</div><i></i><i></i><i></i></div>`;
  const grid = `<section class="yp-ws"><div class="yp-grid">${(YP.state.widgets || []).map(ypWidget).filter(Boolean).map(ypWt).join('')}${['Make your call', 'Back the problem', 'Since your last visit'].map(shell).join('')}</div></section>`;
  const KG = ['moon-base', 'reusable-rockets', 'mars', 'planetary-defense', 'space-solar-power', 'clean-orbits'], W0 = t.preview?.crossovers?.web;
  const web = W0 ? { goals: (W0.goals || []).filter((g) => KG.includes(g.slug)), edges: (W0.edges || []).filter((e) => KG.includes(e.a) && KG.includes(e.b)) } : null;
  return `<section class="pv-hero">
    <span class="pv-eye">Your Parallax</span>
    <h1>Stay informed on the future you care about</h1>
    <p>Every morning, what moved on the goals you follow: the breakthroughs, the setbacks, and the promises that came due. Each one sourced. A few minutes, then you’re caught up.</p>
    <div class="pv-yours"><b>Built around the goals you pick.</b>
      <div class="pv-pick" role="group" aria-label="Example goals">${pvPicker()}</div>
      <small>Pick your goals. Everything below follows them.</small></div>
    ${cta}<small class="pv-free">${t.year_price ? `Or ${esc(t.year_price.replace('/year', ' a year'))}. ` : ''}The feed stays free for everyone.</small>
  </section>
  <section class="pv-sec">
    <div class="pv-h"><span class="pv-n">1</span><div><h2>Your morning stack</h2><p>One card for each thing that moved, with the paper behind it. Clear it, keep it, or open the full story.</p></div></div>
    <p class="pv-mine"><span class="pv-mk">Yours</span>Only the goals you follow. Cleared when you’re caught up, with “Beyond your goals” if you want more.</p>
    <div class="pv-s1">
      <div><div class="pv-deck">${exl('Example')}<div class="pv-back b2"></div><div class="pv-back b1"></div><div class="pv-front" data-pvcard></div></div><p class="pv-note">Examples below are real Parallax posts, each sourced.</p></div>
      <div class="pv-side"><p class="pv-live" data-pvtoday${pvToday ? `>${pvTodayHtml(pvToday)}` : ' hidden>'}</p>
        <div class="pv-peek" data-pvpeek></div>
        ${lock('Your stack, and every card’s full deep dive, in Your Parallax')}</div>
    </div>
  </section>
  <section class="pv-sec">
    <div class="pv-h"><span class="pv-n">2</span><div><h2>Your home screen</h2><p>Today’s photos from Mars. The CO2 reading from Mauna Loa. The number that mattered today. Pick from ${Object.keys(YP_WIDGETS).length} widgets and make them yours.</p></div></div>
    <p class="pv-mine"><span class="pv-mk">Yours</span>You choose the widgets, their size, colour and order. Hold and drag to arrange.</p>${exl('Example', ' sm')}<div class="pv-ws">${grid}</div>
    ${pvMore()}
    ${lock('Live on your goals, in Your Parallax')}
  </section>
  <section class="pv-sec">
    <div class="pv-h"><span class="pv-n">3</span><div><h2>Crossovers</h2><p>${tot.keystones} keystone problems hold up more than one goal. Solve one, and several goals move at once. Your Parallax shows which ones, ranked.</p></div></div>
    <p class="pv-mine"><span class="pv-mk">Yours</span>Toggle to only your goals, and see which of your goals share a problem: @Mars and @MoonBase share 19.</p>
    ${exl('Example', ' sm')}<div class="pv-room pv-xroom">${pvCross(t)}</div>
    ${lock(`${Math.max(0, (tot.keystones || 0) - 1)} more keystones, ranked, and every ripple, in Your Parallax`)}
  </section>
  <section class="pv-sec">
    <div class="pv-h"><span class="pv-n">4</span><div><h2>Calendar</h2><p>Who promised what, and when it’s due. Trial results, launches and deadlines on one timeline, checked when they arrive.</p></div></div>
    <p class="pv-mine"><span class="pv-mk">Yours</span>Only what’s due on your goals.</p>${exl('Example', ' sm')}<div class="pv-room pv-calroom">${pvCal(t)}</div>
    ${lock(t.catalysts_total ? `${t.catalysts_total} dates ahead in all, in Your Parallax` : 'Every date, in Your Parallax')}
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
    peek.innerHTML = `<span class="pv-pk">Deep dive</span>${secs[0] ? secs[0].outerHTML : ''}<div class="pv-pkl" aria-hidden="true">${secs.slice(1).map((s) => `<p><b>${esc(s.querySelector('h4')?.textContent || '')}</b><i></i><i></i></p>`).join('')}</div>`;
  }
  slot.querySelectorAll('[data-ypgot]').forEach((b) => { b.parentElement.outerHTML = '<p class="pv-dd"><span class="tz-lock" aria-hidden="true"></span>Deep dive in Your Parallax</p>'; });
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

const PV_PICK = ['moon-base', 'mars', 'end-alzheimers', 'clean-water', 'clean-air', 'fusion', 'cancer-blood-test', 'clean-water', 'coral-reefs', 'restore-sight', 'useful-quantum-computing', 'end-malaria'];
function pvPicker() {
  const on = new Set(['moon-base', 'mars', 'end-alzheimers']);
  return PV_PICK.map((s) => (goalsCache || []).find((g) => g.slug === s && g.status === 'ready')).filter(Boolean).map((g) => { const pic = g.pics?.[0] && safeUrl(smallPic(g.pics[0], 'a'));
    return `<button type="button" class="pv-g" aria-pressed="${on.has(g.slug)}" data-pvg>${pic ? `<img src="${esc(pic)}" alt="" loading="lazy">` : '<i></i>'}<span>@${esc(g.handle)}</span></button>`; }).join('');
}
document.addEventListener('click', (e) => { const b = e.target.closest?.('[data-pvg]'); if (b) b.setAttribute('aria-pressed', String(b.getAttribute('aria-pressed') !== 'true')); });

const PV_SHOWN = ['live', 'unlock', 'co2', 'number', 'call', 'back', 'overnight'];
function pvMore() { const rest = Object.entries(YP_WIDGETS).filter(([k]) => !PV_SHOWN.includes(k)).map(([, w]) => w.name);
  return `<div class="pv-more"><b>+ ${rest.length} more</b>${rest.map((n) => `<span>${esc(n)}</span>`).join('')}</div>`; }
function pvFakeT(t, extra) { return { ...t, access: 'full', fixes: {}, ...extra }; }
function pvCross(t) {
  const D = window.PV5, web = t.preview?.crossovers?.web; if (!web || !D) return '';
  const ft = pvFakeT(t, { crossovers: { web, links: D.links, keystones: [D.keystone], ripples: [D.ripple] } });
  let h = mapRoom(ft);
  // The toggle and the figure show the real counts (the example set holds one keystone).
  const T = t.crossover_totals || {};
  h = h.replace(/\d+ ripples? in the last 30 days/, `${T.ripples} ripples in the last 30 days`).replace(/keystone problem touch/, 'keystone problems touch').replace(/(solve once, move several goals · )\d+/, `$1${D.nKeys}`).replace(/(last 30 days · )\d+/, `$1${T.ripples}`);
  h = h.replace(/Your goals · \d+/, `Your goals · ${D.nMine}`).replace(/All goals · \d+/, `All goals · ${D.nKeys}`).replace(/(<div class="ypx-n"><b>)\d+/, `$1${D.nMine}`);
  return h;
}
const PV_CAL = [
  { id: 'dt:ll2:8034d81b', kind: 'launch', date: '2027-06', goal: 'MoonBase', slug: 'moon-base', key: '', title: 'SLS Block 1 | Artemis III', detail: 'National Aeronautics and Space Administration · no earlier than June 2027 · Launch Library 2', url: 'https://ll.thespacedevs.com/2.3.0/launches/8034d81b-af96-460c-a7b7-5c8e7f1a1d86/' },
  { id: 'pr:5', kind: 'promise', date: '2028', goal: 'Mars', slug: 'mars', key: '', title: 'Elon Musk publicly aimed for SpaceX to fly a human crew to Mars by about 2028.', detail: 'Promised in 2018', url: null },
  { id: 'pr:11', kind: 'promise', date: '2030', goal: 'MoonBase', slug: 'moon-base', key: '', title: 'NASA astronauts would visit the Moon’s south pole by 2030.', detail: 'Promised in 2020', url: null },
];
function pvCal(t) { const ft = pvFakeT(t, { catalysts: PV_CAL, catalysts_resolved: [], answers: null }); termSel.cal = 'mine'; return timeline(ft).replace(/All goals · \d+/, `All goals · ${t.catalysts_total}`); }
