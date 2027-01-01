// Fast test Reels (<= 12 s) built for the first small test audience (docs/social/fast-v5.md):
// a new visual every 0.5-1.5 s on a 120 BPM grid, the big claim in frame 1, words that pop in, no narration,
// no score. Two exports per Reel: "-slot" (cut sounds only, for a trending sound added in Instagram) and
// "-preview" (the same with an original placeholder beat, so the pacing can be judged). Parallax appears as a
// small corner logo and in the last second only. Sources: NASA media only (credits on screen).
// Usage: node tools/social-render/fast.mjs <out dir> <loop|fake3|pov>
// Needs: Node + Playwright (Chromium), ffmpeg, Python 3 with numpy and scipy.
import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { execFileSync } from 'child_process';
const require = createRequire(import.meta.url);
let chromium;
try { ({ chromium } = require('playwright')); } catch { ({ chromium } = require(path.join(process.cwd(), 'node_modules/playwright'))); }

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(HERE, '../..');
const OUT = path.resolve(process.argv[2] || 'out');
const REEL = process.argv[3] || 'fake3';
const C = path.join(OUT, 'fast'); fs.mkdirSync(C, { recursive: true });
const W = 1080, H = 1920, FPS = 30, A = '#8B95FF', VERSION = 'v5';
const ff = (args) => execFileSync('ffmpeg', ['-v', 'error', '-y', ...args], { stdio: 'inherit' });
const LOGO = 'data:image/svg+xml;base64,' + Buffer.from(fs.readFileSync(path.join(REPO, 'icon.svg'), 'utf8')).toString('base64');

// ---------- sources (NASA media; not copyrighted, credited on screen) ----------
const NI = (id) => `https://images-assets.nasa.gov/image/${encodeURIComponent(id)}/${encodeURIComponent(id)}~orig.jpg`;
const NV = 'https://images-assets.nasa.gov/video';
const PL = 'JPL-20210222-M2020f-0001-Perseverance Rover’s Descent and Touchdown on Mars';
const SRC = {
  // Artemis II crew photos (24-45 MP) and the 4K launch video
  volcanic: { img: NI('art002e012228'), credit: 'NASA · Artemis II crew, Apr 2026' },
  scar: { img: NI('art002e010232'), credit: 'NASA · Artemis II crew, Apr 2026' },
  earthset: { img: NI('art002e021278'), credit: 'NASA · Earthset, by the Artemis II crew, Apr 2026' },
  crescent: { img: NI('art002e015231'), credit: 'NASA · Artemis II crew, Apr 2026' },
  limb: { img: NI('art002e012632'), credit: 'NASA · Artemis II crew, Apr 2026' },
  alaunch: { vid: `${NV}/KSC-04012026-C4829/KSC-04012026-C4829~orig.mp4`, ss: 20, t: 40, credit: 'NASA · Artemis II launch, 1 Apr 2026' },
  // DART: its camera (DRACO) feed from NASA's impact broadcast, its last images, its launch, mission control
  impact: { vid: `${NV}/20220926-GSFC-DARTs_Impact_with_Asteroid_Dimorphos_REV1a/20220926-GSFC-DARTs_Impact_with_Asteroid_Dimorphos_REV1a~large.mp4`, ss: 4470, t: 75, credit: 'NASA/Johns Hopkins APL · DART’s camera, 26 Sep 2022' },
  dlaunch: { vid: `${NV}/KSC-20211123-MH-AJW01-0001-SpaceX_DART_Isolated_Launch_Views_WON_3290675/KSC-20211123-MH-AJW01-0001-SpaceX_DART_Isolated_Launch_Views_WON_3290675~large.mp4`, ss: 300, t: 95, credit: 'NASA · DART launch, 23 Nov 2021 (US time)' },
  both: { img: 'https://www.nasa.gov/wp-content/uploads/2022/09/both_dart_0401929889_03770_01_iof_imagedisplay-final.png', credit: 'NASA/Johns Hopkins APL · Didymos and Dimorphos (right), from DART' },
  all: { img: 'https://www.nasa.gov/wp-content/uploads/2022/09/all_dimorphos_dart_0401930040_12262_01_iof_imagedisplay-final.png', credit: 'NASA/Johns Hopkins APL · Dimorphos, DART’s last full image' },
  pen: { img: 'https://www.nasa.gov/wp-content/uploads/2022/10/penultimate_dart_0401930049_43695_01_iof_imagedisplay-final.png', credit: 'NASA/Johns Hopkins APL · Dimorphos, DART’s second-to-last image' },
  // Perseverance / MOXIE
  land: { vid: `${NV}/${encodeURIComponent(PL)}/${encodeURIComponent(PL + '~orig.mp4')}`, ss: 165, t: 28, credit: 'NASA/JPL-Caltech · Perseverance landing, 18 Feb 2021' },
  selfie: { img: NI('PIA24542'), shrink: 4000, credit: 'NASA/JPL-Caltech/MSSS · Perseverance on Mars, 6 Apr 2021' },
  moxie: { img: NI('PIA24176'), credit: 'NASA/JPL-Caltech · MOXIE being lowered into Perseverance' },
};
const local = (k) => {
  const s = SRC[k]; const f = path.join(C, k + (s.vid ? '.mp4' : '.jpg'));
  if (!fs.existsSync(f) || fs.statSync(f).size < 10000) {
    if (s.vid) ff(['-ss', String(s.ss), '-i', s.vid, '-t', String(s.t), '-c', 'copy', f]);
    else {
      const raw = f + '.dl'; execFileSync('curl', ['-sSL', '--retry', '3', '-o', raw, s.img]);
      ff(['-i', raw, '-vf', s.shrink ? `scale=${s.shrink}:-2` : 'null', '-q:v', '2', f]); fs.unlinkSync(raw);
    }
  }
  return f;
};

// ---------- the three Reels ----------
// shot: {k: source, d: seconds, kind: photo|video|panel|black, cx, z:[z0,z1], from, speed, crop, punch}
// text: {t0, t1, h: headline html, s: small line, big: true for a giant number}
const FEED = 'crop=856:864:642:102'; // DART camera box in NASA's broadcast frame, clear of its graphics
const REELS = {
  // (a) the loop: the last line ("But in April 2026,") reads into the first, and the last shot zooms into the first frame
  loop: {
    shots: [
      { k: 'volcanic', d: 1.5, kind: 'photo', cx: 0.5, z: [1.35, 1.5], punch: false },
      { k: 'alaunch', d: 1.0, kind: 'video', from: 4, cx: 0.5, z: [1.0, 1.06] },
      { k: 'alaunch', d: 0.5, kind: 'video', from: 24, cx: 0.5, z: [1.1, 1.14] },
      { k: 'crescent', d: 1.0, kind: 'photo', cx: 0.5, z: [1.0, 1.08] },
      { k: 'crescent', d: 1.0, kind: 'photo', cx: 0.5, z: [1.5, 1.6] },
      { k: 'scar', d: 1.5, kind: 'photo', cx: 0.42, z: [1.0, 1.1] },
      { k: 'limb', d: 1.5, kind: 'photo', cx: 0.5, z: [1.1, 1.0] },
      { k: 'volcanic', d: 1.5, kind: 'photo', cx: 0.5, z: [1.0, 1.35], punch: false, ease: 'in' },
    ],
    text: [
      { t0: 0, t1: 1.5, h: 'Four people flew around the <em>Moon</em>.' },
      { t0: 1.5, t1: 3.0, h: 'Artemis II.' },
      { t0: 3.0, t1: 5.0, h: 'This is what they saw.' },
      { t0: 5.0, t1: 6.5, h: 'They didn’t land.' },
      { t0: 6.5, t1: 8.0, h: 'The next landing is planned for <em>2028</em>.' },
      { t0: 8.0, t1: 9.5, h: 'But in April 2026,' },
    ],
    brand: 'tag', // the last second: the handle under the line, so the loop isn't broken by an end card
  },
  // (b) rapid-fire list of 3, all fact-checked hooks (docs/social/hooks.md #1-#3)
  fake3: {
    kicker: 'Sounds fake. It’s real.',
    shots: [
      { k: 'all', d: 1.0, kind: 'panel', z: [1.0, 1.08] },
      { k: 'pen', d: 1.0, kind: 'panel', z: [1.04, 1.14] },
      { k: 'impact', d: 1.5, kind: 'panel', from: 37.0, speed: 2.5, crop: FEED, z: [1.0, 1.1], note: 'sped up' },
      { k: 'land', d: 1.0, kind: 'panel', from: 9.0, crop: 'crop=1389:1040:283:1110', z: [1.0, 1.06] },
      { k: 'selfie', d: 1.0, kind: 'photo', cx: 0.86, z: [1.0, 1.1] },
      { k: 'moxie', d: 1.5, kind: 'panel', z: [1.0, 1.08] },
      { k: 'dots', d: 1.5, kind: 'black' },
      { k: 'dots', d: 1.0, kind: 'black' },
      { k: 'dots', d: 1.0, kind: 'black' },
      { k: 'dots', d: 1.0, kind: 'black' },
    ],
    text: [
      { t0: 0, t1: 3.5, n: '1/3', h: 'Humans changed an <em>asteroid’s orbit</em>.', s: 'NASA’s DART hit Dimorphos on 26 Sep 2022 and shortened its orbit around Didymos.' },
      { t0: 3.5, t1: 7.0, n: '2/3', h: 'We’ve made <em>oxygen on Mars</em>.', s: 'MOXIE, on NASA’s Perseverance rover, first did it on 20 Apr 2021.' },
      { t0: 7.0, t1: 10.5, n: '3/3', h: '<em>47 of 47</em> people with motor-complete spinal cord injuries moved their legs on purpose.', s: 'With an implanted stimulator switched on. Not walking. One study (PNAS, 2026).' },
    ],
    dots: { t0: 7.3, fill: 1.0, n: 47, big: [8.5, 9.5] },
    brand: 'card',
  },
  // (d) hold and reveal (the owner's reference Reel, Jan 1): one real photo, one slow continuous move, almost no words
  reveal: {
    shots: [
      { k: 'earthset', d: 11.0, kind: 'reveal', cx: 0.46, z: [1.9, 1.0], c0: [0.5, 0.47], c1: [0.5, 0.5], move: 8.5 },
    ],
    text: [
      { t0: 0, t1: 3.5, h: 'This is a real photo.' },
    ],
    brand: 'tag',
  },
  // (c) POV: DART's own camera, in the second person
  pov: {
    shots: [
      { k: 'impact', d: 1.5, kind: 'panel', from: 8.0, speed: 8, crop: FEED, z: [1.0, 1.08], note: 'sped up' },
      { k: 'dlaunch', d: 1.0, kind: 'video', from: 0.5, crop: 'crop=405:720:437:0', z: [1.0, 1.08] },
      { k: 'dlaunch', d: 1.0, kind: 'video', from: 80.0, crop: 'crop=405:720:330:0', z: [1.04, 1.12] },
      { k: 'both', d: 1.0, kind: 'panel', z: [1.0, 1.12] },
      { k: 'impact', d: 1.5, kind: 'panel', from: 35.0, speed: 3.0, crop: FEED, z: [1.0, 1.1], note: 'sped up' },
      { k: 'impact', d: 0.5, kind: 'panel', from: 40.3, crop: FEED, z: [1.1, 1.16] },
      { k: 'black', d: 0.5, kind: 'black' },
      { k: 'impact', d: 1.5, kind: 'panel', from: 47.0, crop: 'crop=920:630:580:110', z: [1.0, 1.06], credit: 'NASA/Johns Hopkins APL · mission control, 26 Sep 2022' },
      { k: 'all', d: 1.5, kind: 'panel', z: [1.0, 1.1] },
      { k: 'all', d: 1.0, kind: 'panel', z: [1.1, 1.13], punch: false },
    ],
    text: [
      { t0: 0, t1: 1.5, h: 'POV: you’re a spacecraft about to hit an asteroid. <em>On purpose.</em>' },
      { t0: 1.5, t1: 3.5, h: 'You launched in November 2021.' },
      { t0: 3.5, t1: 4.5, h: 'Your target: the small one.' },
      { t0: 4.5, t1: 6.5, h: 'Closer.' },
      { t0: 6.5, t1: 7.0, h: 'Impact.' },
      { t0: 7.0, t1: 8.5, h: 'Mission control, 26 Sep 2022.' },
      { t0: 8.5, t1: 10.0, h: 'The hit <em>shortened Dimorphos’s orbit</em> around Didymos.' },
    ],
    brand: 'card',
  },
};
const R = REELS[REEL]; if (!R) throw new Error('unknown reel ' + REEL);
let t = 0; R.shots.forEach((s) => { s.t0 = t; t += s.d; }); const TOTAL = +t.toFixed(3);

// ---------- 1. shots: exact frame counts, hard cuts; each cut lands with a small punch-in ----------
const grade = 'eq=contrast=1.06:saturation=1.08,vignette=PI/5,noise=alls=2:allf=t';
const files = R.shots.map((s, i) => {
  const out = path.join(C, `${REEL}-s${i}.mp4`); const n = Math.round(s.d * FPS);
  const pz = s.punch === false ? '' : `*(1+0.07*max(0,1-on/5))`;
  const prog = s.ease === 'in' ? `pow(on/${n},2)` : `on/${n}`;
  const zp = (w, h) => `zoompan=z='(${s.z[0]}+(${s.z[1]}-${s.z[0]})*${prog})${pz}':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=${w}x${h}:fps=${FPS}`;
  const enc = ['-frames:v', String(n), '-an', '-c:v', 'libx264', '-crf', '16', '-preset', 'fast', '-pix_fmt', 'yuv420p', out];
  if (s.kind === 'reveal') {
    // one continuous move across a full-resolution photo: zoom out and tilt up (eased), then a slow drift
    const m = Math.round(s.move * FPS);
    const e = `if(lt(on,${m}),(1-cos(PI*on/${m}))/2,1)`; const dr = `if(lt(on,${m}),0,(on-${m})/${n - m})`;
    const z = `(${s.z[0]}+(${s.z[1]}-${s.z[0]})*${e})*(1+0.03*${dr})`;
    const xc = `(${s.c0[0]}+(${s.c1[0]}-${s.c0[0]})*${e})`, yc = `(${s.c0[1]}+(${s.c1[1]}-${s.c0[1]})*${e})`;
    ff(['-loop', '1', '-i', local(s.k), '-vf', `crop=ih*9/16:ih:(iw-ih*9/16)*${s.cx}:0,scale=${W * 2}:${H * 2},` +
      `zoompan=z='${z}':d=1:x='max(0,min(iw-iw/zoom,${xc}*iw-iw/zoom/2))':y='max(0,min(ih-ih/zoom,${yc}*ih-ih/zoom/2))':s=${W}x${H}:fps=${FPS},${grade}`, ...enc]);
    return out;
  }
  if (s.kind === 'black') { ff(['-f', 'lavfi', '-i', `color=c=0x07080c:s=${W}x${H}:r=${FPS}`, ...enc]); return out; }
  const src = local(s.k); const isVid = !!SRC[s.k].vid;
  const input = isVid ? ['-ss', String(s.from || 0), '-i', src] : ['-loop', '1', '-i', src];
  const pre = isVid ? `setpts=PTS/${s.speed || 1},fps=${FPS},` : '';
  if (s.kind === 'panel') {
    // the source at full width (never enlarged past ~1.35x), over a blurred, darkened copy of itself
    const cr = s.crop ? s.crop + ',' : ''; const ph = panelH(src, s.crop);
    ff([...input, '-filter_complex',
      `[0:v]${pre}${cr}split[a][b];[a]scale=${W}:${H}:force_original_aspect_ratio=increase,crop=${W}:${H},gblur=sigma=30,eq=brightness=-0.22:saturation=0.7,fps=${FPS}[bg];` +
      `[b]scale=${Math.round(W * 1.2)}:${2 * Math.round(ph * 0.6)},${zp(W, ph)}[fg];[bg][fg]overlay=0:'min(H-h-40,880)':shortest=1,${grade}`,
      ...enc]); return out;
  }
  const crop = s.crop ? s.crop : `crop=ih*9/16:ih:(iw-ih*9/16)*${s.cx ?? 0.5}:0`;
  ff([...input, '-vf', `${pre}${crop},scale=${Math.round(W * 1.2)}:${Math.round(H * 1.2)},${zp(W, H)},${grade}`, ...enc]);
  return out;
});
function panelH(src, crop) {
  let w, h;
  if (crop) { const m = crop.match(/crop=(\d+):(\d+)/); w = +m[1]; h = +m[2]; }
  else { const o = execFileSync('ffprobe', ['-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', src]).toString().trim().split(','); w = +o[0]; h = +o[1]; }
  return 2 * Math.round((W * h / w) / 2);
}
const list = path.join(C, `${REEL}-list.txt`); fs.writeFileSync(list, files.map((f) => `file '${f}'`).join('\n'));
const base = path.join(C, `${REEL}-base.mp4`); ff(['-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', base]);

// ---------- 2. words on screen: a transparent frame per video frame ----------
const credits = R.shots.map((s) => ({ t0: s.t0, c: s.kind === 'black' ? '' : (s.credit || SRC[s.k].credit) + (s.note ? ' · ' + s.note : '') }));
const page = `<!DOCTYPE html><html><head><meta charset="utf-8"><link href="https://fonts.googleapis.com/css2?family=Geist:wght@500;700;800;900&display=swap" rel="stylesheet"><style>
*{box-sizing:border-box;margin:0;padding:0}html,body{background:transparent}body{width:${W}px;height:${H}px;overflow:hidden;color:#fff;font-family:Geist,Arial,sans-serif;-webkit-font-smoothing:antialiased;position:relative}
#tg{position:absolute;left:0;right:0;top:0;height:1050px;background:linear-gradient(180deg,rgba(0,0,0,.62) 0%,rgba(0,0,0,.34) 55%,rgba(0,0,0,0) 100%)}
#logo{position:absolute;left:64px;top:190px;width:58px;height:58px;opacity:.92}
#kick{position:absolute;left:140px;top:194px;font-size:38px;font-weight:800;letter-spacing:-.01em;display:flex;gap:16px;align-items:center}
#kick b{background:${A};color:#0b0c14;border-radius:10px;padding:2px 12px;font-weight:900}
.h{position:absolute;left:64px;right:120px;top:300px;font-size:98px;font-weight:900;line-height:1.0;letter-spacing:-.035em;text-shadow:0 6px 36px rgba(0,0,0,.6),0 2px 4px rgba(0,0,0,.4);opacity:0;transform-origin:0 50%}
.h.long{font-size:78px}.h em{font-style:normal;color:${A}}
.s{margin-top:26px;font-size:36px;font-weight:600;line-height:1.22;letter-spacing:-.01em;color:rgba(255,255,255,.9)}
#cr{position:absolute;left:64px;right:140px;top:262px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:22px;font-weight:500;color:rgba(255,255,255,.62);text-shadow:0 1px 8px rgba(0,0,0,.7)}
#dots{position:absolute;left:100px;top:1120px;width:880px;display:grid;grid-template-columns:repeat(10,1fr);gap:18px;opacity:0}
#dots i{display:block;width:64px;height:64px;border-radius:50%;background:rgba(255,255,255,.12)}#dots i.on{background:${A};box-shadow:0 0 24px ${A}}
#end{position:absolute;left:0;right:0;top:860px;text-align:center;opacity:0}
#end .w{display:inline-flex;align-items:center;gap:18px;font-size:64px;font-weight:800;letter-spacing:-.02em}#end img{width:84px;height:84px}
#end .u{font-size:34px;color:rgba(255,255,255,.8);margin-top:12px}
#tag{position:absolute;left:64px;top:560px;font-size:34px;font-weight:700;color:rgba(255,255,255,.85);opacity:0}
#big{position:absolute;left:0;right:0;top:1040px;text-align:center;font-size:300px;font-weight:900;letter-spacing:-.05em;color:${A};text-shadow:0 0 60px rgba(139,149,255,.45);opacity:0}
#dim{position:absolute;inset:0;background:#07080c;opacity:0}
</style></head><body><div id="tg"></div><div id="dim"></div><img id="logo" src="${LOGO}">${R.kicker ? `<div id="kick"><span>${R.kicker}</span><b id="num"></b></div>` : ''}
${R.text.map((x, i) => `<div class="h${x.h.replace(/<[^>]+>/g, '').length > 60 ? ' long' : ''}" id="h${i}">${x.h}${x.s ? `<div class="s">${x.s}</div>` : ''}</div>`).join('')}
<div id="dots">${R.dots ? Array.from({ length: R.dots.n }, () => '<i></i>').join('') : ''}</div><div id="big">47/47</div><div id="cr"></div><div id="tag">@parallaxprogress</div>
<div id="end"><div class="w"><img src="${LOGO}">Parallax</div><div class="u">@parallaxprogress</div></div>
<script>const T=${JSON.stringify(R.text.map(({ t0, t1, n }) => ({ t0, t1, n })))},CR=${JSON.stringify(credits)},D=${JSON.stringify(R.dots || null)},TOT=${TOTAL},BR=${JSON.stringify(R.brand)};
window.setT=t=>{let num='';T.forEach((x,i)=>{const el=document.getElementById('h'+i);const on=t>=x.t0-1e-6&&t<x.t1-1e-6;el.style.opacity=on?1:0;if(on){num=x.n||'';const p=Math.min(1,(t-x.t0)/0.13);el.style.transform='scale('+(1.12-0.12*p)+')';}});
 const nm=document.getElementById('num');if(nm){nm.textContent=num;nm.style.display=num?'':'none';}
 let c='';CR.forEach(x=>{if(t>=x.t0-1e-6)c=x.c});const cr=document.getElementById('cr');cr.textContent=c;
 if(D){const dd=document.getElementById('dots');const bg=document.getElementById('big');const inBig=t>=D.big[0]-1e-6&&t<D.big[1]-1e-6;bg.style.opacity=inBig?1:0;if(inBig){const q=Math.min(1,(t-D.big[0])/0.13);bg.style.transform='scale('+(1.15-0.15*q)+')';}dd.style.opacity=!inBig&&t>=D.t0-0.35&&t<T[T.length-1].t1?1:0;[...dd.children].forEach((e,k)=>e.className=t>=D.t0+D.fill*k/D.n?'on':'');cr.textContent=t>=D.t0-0.35?'Source: PNAS, 2026. No footage from the study is shown.':c;}
 const last=TOT-1.0;if(BR==='card'){const p=Math.max(0,Math.min(1,(t-last)/0.15));document.getElementById('end').style.opacity=p;document.getElementById('dim').style.opacity=0.6*p;document.getElementById('logo').style.opacity=t>=last?0:.92;const kk=document.getElementById('kick');if(kk)kk.style.opacity=t>=last?0:1;if(t>=last)cr.textContent='';}
 if(BR==='tag'){document.getElementById('tag').style.opacity=t>=last?1:0;}};
</script></body></html>`;
const fdir = path.join(C, `${REEL}-txt`); fs.rmSync(fdir, { recursive: true, force: true }); fs.mkdirSync(fdir);
{
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: W, height: H } });
  await p.setContent(page, { waitUntil: 'networkidle' }); await p.evaluate(() => document.fonts.ready);
  const N = Math.round(TOTAL * FPS);
  for (let f = 0; f < N; f++) { await p.evaluate((x) => window.setT(x), f / FPS); await p.screenshot({ path: path.join(fdir, `t${String(f).padStart(4, '0')}.png`), omitBackground: true }); }
  await b.close();
}
const video = path.join(C, `${REEL}-video.mp4`);
ff(['-i', base, '-framerate', String(FPS), '-i', path.join(fdir, 't%04d.png'), '-filter_complex', '[0:v][1:v]overlay=0:0:format=auto,format=yuv420p',
  '-an', '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-r', String(FPS), video]);

// ---------- 3. sound: original cut sounds (slot) + an original placeholder beat at 120 BPM (preview) ----------
const cues = { dur: TOTAL, cuts: R.shots.map((s) => s.t0).filter((x) => x > 0), black: R.shots.filter((s) => s.k === 'black').map((s) => s.t0), dots: R.dots || null, loop: R.brand === 'tag' };
const py = `
import json,sys,wave,numpy as np
from scipy.signal import butter,sosfilt
SR=48000;cfg=json.loads(sys.argv[1]);N=int(cfg['dur']*SR);rng=np.random.default_rng(5)
lp=lambda x,f:sosfilt(butter(2,f,'low',fs=SR,output='sos'),x);hp=lambda x,f:sosfilt(butter(2,f,'high',fs=SR,output='sos'),x)
def put(buf,t,x):
  a=int(t*SR);x=x[:max(0,N-a)];buf[a:a+len(x)]+=x
def env(n,k):return np.exp(-np.arange(n)/SR*k)
fx=np.zeros(N)
for t in cfg['cuts']:
  n=int(.18*SR);put(fx,t-0.02,hp(lp(rng.standard_normal(n),5000),500)*env(n,30)*.16)   # a short swish on every cut
  n=int(.25*SR);tt=np.arange(n)/SR;put(fx,t,np.sin(2*np.pi*(90-40*tt/.25)*tt)*env(n,18)*.35) # a low thump
for t in cfg['black']:
  n=int(1.2*SR);tt=np.arange(n)/SR;put(fx,t,(np.sin(2*np.pi*45*tt)+.4*lp(rng.standard_normal(n),700))*env(n,4)*.5)
d=cfg['dots']
if d:
  for k in range(d['n']):
    n=int(.04*SR);tt=np.arange(n)/SR;put(fx,d['t0']+d['fill']*k/d['n'],np.sin(2*np.pi*(1400+12*k)*tt)*env(n,90)*.10)
beat=np.zeros(N);b=0.5
k=0
while k*b<cfg['dur']:
  t=k*b;n=int(.35*SR);tt=np.arange(n)/SR
  put(beat,t,np.sin(2*np.pi*(55+70*np.exp(-tt*30))*tt)*env(n,9)*.55)                                   # kick on every beat
  if k%2==1: n2=int(.2*SR);put(beat,t,hp(rng.standard_normal(n2),1500)*env(n2,22)*.22)                 # clap on 2 and 4
  for h in (0.25,):
    n3=int(.05*SR);put(beat,t+h,hp(rng.standard_normal(n3),7000)*env(n3,80)*.12)                       # off-beat hat
  root=[45,45,41,43][(k//4)%4];n4=int(b*SR);tt=np.arange(n4)/SR;f=440*2**((root-69)/12)
  put(beat,t,lp(np.sign(np.sin(2*np.pi*f*tt)),500)*np.minimum(1,tt/.01)*env(n4,3)*.16)                  # bass on the chord root
  k+=1
def write(x,p):
  pk=max(np.max(np.abs(x)),1e-9);x=x*min(1,.89/pk);f=int(.01*SR);x[:f]*=np.linspace(0,1,f);x[-f:]*=np.linspace(1,0,f)
  d=(np.stack([x,x],1)*32767).astype(np.int16)
  with wave.open(p,'wb') as w: w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes(d.tobytes())
write(fx.copy(),sys.argv[2]);write(fx+beat*.9,sys.argv[3])`;
fs.writeFileSync(path.join(C, 'fastsound.py'), py);
const slotWav = path.join(C, `${REEL}-slot.wav`), prevWav = path.join(C, `${REEL}-preview.wav`);
execFileSync('python3', [path.join(C, 'fastsound.py'), JSON.stringify(cues), slotWav, prevWav], { stdio: 'inherit' });
for (const [tag, wav, lufs] of [['slot', slotWav, -20], ['preview', prevWav, -14]]) {
  const out = path.join(OUT, `social-${REEL}-${VERSION}-${tag}.mp4`);
  ff(['-i', video, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', `loudnorm=I=${lufs}:TP=-1.5:LRA=7`, '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out]);
  console.log(out);
}
