// Shared scene engine for Parallax update stories: one living scene, beats advance inside it.
// Each story calls SCENE({ beats, sources }). A beat: { d: ms, enter(i, prev), end?: true }.
window.SCENE = (cfg) => {
  const $ = (q, e = document) => e.querySelector(q), $$ = (q, e = document) => [...e.querySelectorAll(q)];
  const st = $('#st'), sc = $('#sc'), B = cfg.beats;
  const fit = () => { sc.style.transform = `scale(${st.clientWidth / 390})`; }; fit(); addEventListener('resize', fit);
  // ---- sound: short hits on reveals, no music bed
  const EV = window.EV = []; let T0 = performance.now(), ac = null, on = true;
  const ctx = () => { if (!ac) { try { ac = new (window.AudioContext || window.webkitAudioContext)(); } catch (e) {} } if (ac && ac.state === 'suspended') ac.resume(); return ac; };
  function tone(f, dur, g, type = 'sine', at = 0, f2) { const a = ac, t = a.currentTime + at, o = a.createOscillator(), v = a.createGain(); o.type = type; o.frequency.setValueAtTime(f, t); if (f2) o.frequency.exponentialRampToValueAtTime(f2, t + dur); v.gain.setValueAtTime(0, t); v.gain.linearRampToValueAtTime(g, t + .006); v.gain.exponentialRampToValueAtTime(.0001, t + dur); o.connect(v).connect(a.destination); o.start(t); o.stop(t + dur + .05); }
  function noise(dur, g, f, q = 1.2, f2) { const a = ac, n = a.createBufferSource(), b = a.createBuffer(1, a.sampleRate * dur, a.sampleRate), d = b.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * Math.sin(Math.PI * i / d.length); n.buffer = b; const bp = a.createBiquadFilter(); bp.type = 'bandpass'; bp.frequency.setValueAtTime(f, a.currentTime); if (f2) bp.frequency.exponentialRampToValueAtTime(f2, a.currentTime + dur); bp.Q.value = q; const v = a.createGain(); v.gain.value = g; n.connect(bp).connect(v).connect(a.destination); n.start(); }
  const S = {
    fly: () => noise(1.5, .16, 350, .9, 1800),
    tick: () => tone(2600, .03, .045),
    hit: () => { tone(587.3, 1.1, .1); tone(880, .9, .055); tone(1174.7, .5, .022); tone(70, .28, .2, 'sine', 0, 42); },
    low: () => { tone(110, 2.6, .085); tone(164.8, 2.4, .05); },
    mark: () => { tone(1318.5, .35, .045); tone(1975.5, .25, .018); },
    tog: () => { tone(1800, .025, .045); tone(2400, .025, .035, 'sine', .05); },
    rise: () => tone(330, .7, .05, 'triangle', 0, 990),
    thud: () => { tone(98, .6, .16, 'sine', 0, 55); noise(.25, .08, 900, .7); },
  };
  const snd = (k) => { EV.push([+(performance.now() - T0).toFixed(1), k]); if (on && ctx()) try { S[k](); } catch (e) {} };
  $('#mute').onclick = (e) => { e.stopPropagation(); on = !on; $$('#mute .w').forEach((w) => w.style.opacity = on ? 1 : .15); ctx(); };
  // ---- helpers for beats
  let tms = [], held = false, at = -1, adv = 0, pt0 = 0;
  const later = (ms, f) => tms.push(setTimeout(f, ms));
  const count = (el, to, dur = 1100, fmt) => { const from = parseFloat(el.dataset.v || '0') || 0, t0 = performance.now(); let last = 0; el.dataset.v = to;
    const f = (t) => { const k = Math.min(1, (t - t0) / dur), v = from + (to - from) * (1 - Math.pow(1 - k, 4)); el.textContent = fmt ? fmt(v) : Math.round(v).toLocaleString('en-US'); if (t - last > 70 && k < 1) { last = t; snd('tick'); } if (k < 1) requestAnimationFrame(f); }; requestAnimationFrame(f); };
  const ptot = B.reduce((a, b) => a + b.d, 0);
  (function pg() { const done = B.slice(0, Math.max(0, at)).reduce((a, b) => a + b.d, 0); $('#pg').style.width = Math.min(100, (done + (at >= 0 ? Math.min(B[at].d, performance.now() - pt0) : 0)) / ptot * 100) + '%'; requestAnimationFrame(pg); })();
  function beat(i) {
    if (i < 0 || i >= B.length) return; tms.forEach(clearTimeout); tms = []; held = false; const prev = at; at = i; pt0 = performance.now();
    $$('.tx').forEach((t) => { const k = +t.dataset.b; t.classList.toggle('out', k === prev && k !== i); t.classList.remove('on'); });
    later(prev < 0 ? 700 : 480, () => { $$('.tx').forEach((t) => t.classList.remove('out')); $(`.tx[data-b="${i}"]`)?.classList.add('on'); });
    B[i].enter(i, prev);
    $('#hint').style.opacity = i === 0 ? 1 : 0;
    if (adv && !B[i].end) later(B[i].d, () => { if (!held) beat(i + 1); });
  }
  const hold = () => { held = true; tms.forEach(clearTimeout); tms = []; };
  st.addEventListener('click', (e) => { ctx(); if (e.target.closest('button,.sheet,.scrim,[data-stay]')) return; const r = st.getBoundingClientRect(); (e.clientX - r.left < r.width / 4) ? beat(at - 1) : beat(at + 1); });
  addEventListener('keydown', (e) => { if (e.key === 'ArrowRight') beat(at + 1); if (e.key === 'ArrowLeft') beat(at - 1); });
  // ---- sources
  const SRC = cfg.sources;
  function sheet(k) { hold(); const list = k === 'all' ? SRC : [SRC[+k]]; $('#shh').textContent = k === 'all' ? 'Sources' : 'Source'; $('#shb').innerHTML = list.map(([t, m, u]) => `<div class="it"><b>${t}</b><span>${m}</span><a href="${u}" target="_blank" rel="noopener">${u.replace('https://', '')} ↗</a></div>`).join(''); $('#sheet').classList.add('open'); $('#scrim').classList.add('open'); snd('tog'); }
  $$('[data-s]').forEach((e) => e.addEventListener('click', (ev) => { ev.stopPropagation(); sheet(e.dataset.s); }));
  $('#scrim').onclick = (e) => { e.stopPropagation(); $('#sheet').classList.remove('open'); $('#scrim').classList.remove('open'); };
  const fol = $('#fol'); if (fol) fol.onclick = (e) => { e.stopPropagation(); const f = fol.classList.toggle('done'); fol.textContent = f ? '✓ Following' : 'Follow'; snd(f ? 'hit' : 'tog'); };
  window.STORY = { go: () => { adv = 1; T0 = performance.now(); EV.length = 0; beat(0); }, beat, hold, get at() { return at; } };
  const api = { $, $$, later, count, snd, hold, get held() { return held; } };
  cfg.init && cfg.init(api);
  const q = new URLSearchParams(location.search);
  if (q.has('b')) { const n = +q.get('b'); for (let k = 0; k <= n; k++) beat(k); } else if (!q.has('rec')) { adv = 1; beat(0); }
  return api;
};
