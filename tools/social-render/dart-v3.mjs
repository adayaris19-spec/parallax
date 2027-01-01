// DART pilot v3: a story-driven Reel cut from NASA's real video (launch camera, DART's live camera feed,
// mission control at impact, telescope views) with kinetic on-screen text and a sound design built on
// NASA's real audio. 1080x1920, 30 fps. Every line on screen is sourced in docs/social/video-craft.md.
// Usage: node tools/social-render/dart-v3.mjs <out dir>
// Needs: Node + Playwright (Chromium), ffmpeg, Python 3 + numpy/scipy, network to images-assets.nasa.gov and nasa.gov.
import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { spawn, execFileSync } from 'child_process';
const require = createRequire(import.meta.url);
let chromium;
try { ({ chromium } = require('playwright')); } catch { ({ chromium } = require(path.join(process.cwd(), 'node_modules/playwright'))); }

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.resolve(process.argv[2] || 'out');
const C = path.join(OUT, 'dart3'); fs.mkdirSync(C, { recursive: true });
const FPS = 30, W = 1080, H = 1920, A = '#5C64F0', VERSION = 'v3.1';
const ff = (args) => execFileSync('ffmpeg', ['-v', 'error', '-y', ...args], { stdio: 'inherit' });
const LOGO = 'data:image/svg+xml;base64,' + Buffer.from(fs.readFileSync(path.join(HERE, '../../icon.svg'), 'utf8')).toString('base64');

// ---------- sources (NASA media, not copyrighted; credits on screen and in the caption) ----------
const NV = 'https://images-assets.nasa.gov/video';
const SRC = {
  // Official NASA broadcast of the impact (94 min): only a 75 s window around impact is fetched.
  impact: { url: `${NV}/20220926-GSFC-DARTs_Impact_with_Asteroid_Dimorphos_REV1a/20220926-GSFC-DARTs_Impact_with_Asteroid_Dimorphos_REV1a~large.mp4`, ss: 4470, t: 75 },
  // NASA "DART Isolated Launch Views" (Nov 23, 2021): rocket cameras.
  launch: { url: `${NV}/KSC-20211123-MH-AJW01-0001-SpaceX_DART_Isolated_Launch_Views_WON_3290675/KSC-20211123-MH-AJW01-0001-SpaceX_DART_Isolated_Launch_Views_WON_3290675~large.mp4`, ss: 300, t: 95 },
  // NASA "DART Recap Video" (2026): only the telescope shots are used (its music is not used).
  recap: { url: `${NV}/DART%20Recap%20Video/DART%20Recap%20Video~large.mp4`, ss: 85, t: 15 },
};
const STILL = {
  both: 'https://www.nasa.gov/wp-content/uploads/2022/09/both_dart_0401929889_03770_01_iof_imagedisplay-final.png',
  all: 'https://www.nasa.gov/wp-content/uploads/2022/09/all_dimorphos_dart_0401930040_12262_01_iof_imagedisplay-final.png',
  pen: 'https://www.nasa.gov/wp-content/uploads/2022/10/penultimate_dart_0401930049_43695_01_iof_imagedisplay-final.png',
};
for (const [k, s] of Object.entries(SRC)) {
  const f = path.join(C, k + '.mp4');
  if (!fs.existsSync(f)) ff(['-ss', String(s.ss), '-i', s.url, '-t', String(s.t), '-c', 'copy', f]);
}
for (const [k, u] of Object.entries(STILL)) {
  const f = path.join(C, k + '.png');
  if (!fs.existsSync(f)) execFileSync('curl', ['-sSL', '--retry', '3', '-o', f, u]);
}

// ---------- the cut (times in the fetched windows) ----------
// kind: full (9:16 crop of a 16:9 frame) | feed (the square DART camera feed from the broadcast) | still (square image)
const FEED = 'crop=856:864:642:102'; // DART camera box in the broadcast frame, clear of its graphics
const SHOTS = [
  { id: 's01', src: 'impact', from: 28.0, len: 8.0, dur: 2.4, kind: 'feed', z: [1.0, 1.10] },   // hook: DART's live feed closing in
  { id: 's02', src: 'launch', from: 0.5, len: 2.6, dur: 2.6, kind: 'full', crop: 'crop=405:720:437:0', z: [1.0, 1.08] }, // liftoff
  { id: 's03', src: 'launch', from: 80.0, len: 4.4, dur: 2.2, kind: 'full', crop: 'crop=405:720:330:0', z: [1.04, 1.12] }, // in space
  { id: 's04', still: 'both', dur: 2.6, kind: 'still', z: [1.0, 1.18] },                          // the target
  { id: 's05', src: 'impact', from: 0.0, len: 28.0, dur: 6.4, kind: 'feed', z: [1.0, 1.06] },    // the approach, sped up
  { id: 's06', src: 'impact', from: 36.0, len: 4.9, dur: 3.4, kind: 'feed', z: [1.04, 1.18] },   // final seconds
  { id: 's07', src: 'impact', from: 41.0, len: 0.8, dur: 0.8, kind: 'feed', z: [1.0, 1.0] },     // signal lost
  { id: 's08', black: true, dur: 0.6 },
  { id: 's09', src: 'impact', from: 45.5, len: 3.6, dur: 3.6, kind: 'full', crop: 'crop=481:855:700:105', z: [1.0, 1.06] }, // mission control
  { id: 's10', src: 'recap', from: 0.0, len: 3.8, dur: 3.8, kind: 'full', crop: 'crop=608:1080:560:0', z: [1.0, 1.08] },  // observatory, then star field
  { id: 's11', still: 'all', dur: 3.8, kind: 'still', z: [1.0, 1.12] },
  { id: 's12', src: 'recap', from: 1.6, len: 3.4, dur: 4.0, kind: 'full', crop: 'crop=608:1080:656:0', z: [1.0, 1.05], dim: 0.45 }, // star field for the reveal
  { id: 's13', still: 'pen', dur: 2.4, kind: 'still', z: [1.0, 1.15] },
  { id: 's14', black: true, dur: 4.2 },
];
let T = 0; for (const s of SHOTS) { s.t0 = T; T += s.dur; }
const DUR = +T.toFixed(3);

const BG = '0x07070A';
const zoom = (z0, z1, d) => `zoompan=z='${z0}+(${z1}-${z0})*on/${Math.max(1, Math.round(d * FPS) - 1)}':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'`;
for (const s of SHOTS) {
  const out = path.join(C, s.id + '.mp4'); const n = Math.round(s.dur * FPS);
  let inArgs, vf;
  if (s.black) { inArgs = ['-f', 'lavfi', '-i', `color=c=${BG}:s=${W}x${H}:r=${FPS}`]; vf = 'null'; }
  else if (s.still) {
    inArgs = ['-loop', '1', '-framerate', String(FPS), '-i', path.join(C, s.still + '.png')];
    vf = `scale=1080:1080,${zoom(s.z[0], s.z[1], s.dur)}:s=1080x1080:fps=${FPS},pad=${W}:${H}:0:420:color=${BG}`;
  } else {
    inArgs = ['-ss', String(s.from), '-t', String(s.len), '-i', path.join(C, s.src + '.mp4')];
    const speed = `setpts=PTS*${(s.dur / s.len).toFixed(5)}`;
    vf = s.kind === 'feed'
      ? `${speed},${FEED},scale=1080:1090,fps=${FPS},${zoom(s.z[0], s.z[1], s.dur)}:s=1080x1090:fps=${FPS},pad=${W}:${H}:0:415:color=${BG}`
      : `${speed},${s.crop},scale=1080:1920,fps=${FPS},${zoom(s.z[0], s.z[1], s.dur)}:s=${W}x${H}:fps=${FPS}${s.dim ? `,eq=brightness=-${s.dim}:saturation=0.7` : ''}`;
  }
  ff([...inArgs, '-vf', `${vf},format=yuv420p`, '-frames:v', String(n), '-an', '-c:v', 'libx264', '-crf', '14', '-preset', 'fast', out]);
}
fs.writeFileSync(path.join(C, 'list.txt'), SHOTS.map((s) => `file '${path.join(C, s.id + '.mp4')}'`).join('\n'));
ff(['-f', 'concat', '-safe', '0', '-i', path.join(C, 'list.txt'), '-c', 'copy', path.join(C, 'base.mp4')]);

// ---------- sound: original score + NASA's real launch and mission-control audio ----------
const at = (id) => SHOTS.find((s) => s.id === id).t0;
ff(['-ss', '0.5', '-t', '2.6', '-i', path.join(C, 'launch.mp4'), '-vn', '-ac', '1', path.join(C, 'a_launch.wav')]);
ff(['-ss', '42.6', '-t', '4.6', '-i', path.join(C, 'impact.mp4'), '-vn', '-ac', '1', path.join(C, 'a_cheer.wav')]);
const ticks = []; for (let t = at('s06'); t < at('s07'); t += 0.5 - 0.3 * ((t - at('s06')) / 3.4)) ticks.push([+t.toFixed(3), 'tick']);
const cues = {
  dur: DUR, key: 45, seed: 3,
  chords: [[0, [0, 7, 12, 15]], [at('s04'), [-2, 5, 10, 14]], [at('s05'), [-4, 3, 8, 12]], [at('s09'), [0, 7, 12, 16]], [at('s11'), [-3, 4, 9, 12]], [at('s12') + 0.8, [0, 7, 12, 19]]],
  fx: [[0, 'hit'], [at('s02'), 'whoosh'], [at('s04'), 'whoosh'], [at('s05') + 2.0, 'rise'], [at('s06') - 1.0, 'rise'], ...ticks, [at('s07'), 'cut'], [at('s09'), 'hit'], [at('s10'), 'whoosh'], [at('s12') + 0.8, 'hit'], [at('s14'), 'chime']],
  silence: [[at('s07') + 0.05, at('s09')]],
  clips: [[path.join(C, 'a_launch.wav'), at('s02'), 0, 2.6, 0.6], [path.join(C, 'a_cheer.wav'), at('s09'), 0, 4.4, 0.9]],
};
fs.writeFileSync(path.join(C, 'cues.json'), JSON.stringify(cues));
execFileSync('python3', [path.join(HERE, 'audio.py'), path.join(C, 'cues.json'), path.join(C, 'sound.wav')], { stdio: 'inherit' });

// ---------- kinetic text (transparent overlay, rendered frame by frame) ----------
// anim: pop (scale up from 88%), rise (slide up), slam (big scale down with a flash), type (letters appear)
const L = [];
const add = (t0, t1, html, style, anim = 'rise', cls = 't') => L.push({ t0, t1, html, style, anim, cls });
const s = (id) => at(id);
add(0, s('s02'), 'NASA crashed this spacecraft into an asteroid.', 'top:150px;font-size:86px', 'none');
add(0.9, s('s02'), 'On purpose.', 'top:1560px;font-size:96px;color:#fff', 'slam');
add(0.2, s('s02'), 'DART’s own camera · 26 Sep 2022 · sped up', 'top:1520px;left:auto;right:76px', 'rise', 'lab');
add(s('s02') + 0.15, s('s03'), 'November 2021.', 'top:260px;font-size:60px;color:#C8CAD0', 'rise');
add(s('s02') + 0.5, s('s03'), 'The mission: prove we can push an asteroid off course.', 'top:340px;font-size:82px', 'rise');
add(s('s02') + 0.3, s('s03'), 'NASA launch camera', 'bottom:470px', 'rise', 'lab');
add(s('s03') + 0.15, s('s04'), '10 months.<br>More than 400 million miles.', 'top:300px;font-size:100px', 'pop');
add(s('s04') + 0.1, s('s05'), 'The target: Dimorphos.', 'top:190px;font-size:86px', 'rise');
add(s('s04') + 0.7, s('s05'), 'A 170-metre moon of the asteroid Didymos. Neither is a threat to Earth.', 'top:1560px;font-size:46px;color:#C8CAD0', 'rise');
add(s('s05') + 0.2, s('s05') + 3.0, 'It had never been tested at full scale.', 'top:190px;font-size:78px', 'rise');
add(s('s05') + 3.2, s('s06'), '“Even if we do everything right… we might still miss.”', 'top:170px;font-size:72px;font-style:italic', 'type');
add(s('s05') + 3.6, s('s06'), 'From NASA’s DART recap video', 'top:1560px;font-size:34px;color:#C8CAD0', 'rise');
add(s('s05') + 0.2, s('s07'), 'DART’s camera · sped up', 'top:1520px;left:auto;right:76px', 'none', 'lab');
add(s('s06') + 0.1, s('s07'), 'Final seconds.', 'top:190px;font-size:96px', 'pop');
add(s('s07'), s('s08'), 'Signal lost.', 'top:190px;font-size:96px;color:#FF6369', 'none');
add(s('s09') + 0.05, s('s10'), 'IMPACT.', 'top:250px;font-size:190px;letter-spacing:-.04em', 'slam');
add(s('s09') + 0.5, s('s10'), 'Mission control, 26 Sep 2022', 'bottom:470px', 'rise', 'lab');
add(s('s10') + 0.1, s('s11'), 'But did it move?', 'top:230px;font-size:110px', 'pop');
add(s('s10') + 1.2, s('s11'), 'Before impact, one orbit around Didymos took about 12 hours.', 'bottom:560px;font-size:50px', 'rise');
add(s('s10') + 0.3, s('s11'), 'Observatory and star field · NASA recap video', 'bottom:470px', 'rise', 'lab');
add(s('s11') + 0.1, s('s12'), 'Success meant cutting it by at least', 'top:190px;font-size:56px;color:#C8CAD0', 'rise');
add(s('s11') + 0.7, s('s12'), '73 seconds.', 'top:330px;font-size:150px', 'pop');
add(s('s12') + 0.05, s('s13'), 'Telescopes on Earth measured it: it cut it by', 'top:470px;right:90px;font-size:64px;color:#C8CAD0;line-height:1.12', 'rise');
add(s('s12') + 0.8, s('s13'), '33 minutes.', 'top:680px;right:30px;font-size:168px;letter-spacing:-.05em;color:#fff;white-space:nowrap', 'slam');
add(s('s12') + 1.4, s('s13'), 'Source: NASA Science, “Didymos &amp; Dimorphos”', 'top:920px;font-size:30px;color:#8C8F98', 'rise');
add(s('s13') + 0.1, s('s14'), 'The first time humanity purposely changed the motion of a celestial object.', 'top:150px;font-size:62px', 'rise');
add(s('s14') + 0.0, DUR, 'Parallax tracks humanity’s biggest goals: what moved, what’s in the way.', 'top:560px;font-size:66px;line-height:1.15', 'rise');
add(s('s14') + 1.1, DUR, 'This one: <b style="color:#fff">Earth protected from asteroid impacts</b>', 'top:880px;font-size:50px;color:#C8CAD0', 'rise');
add(s('s14') + 2.2, DUR, `<div style="display:flex;align-items:center;gap:26px"><img src="${LOGO}" style="width:120px;height:120px"><div><div style="font-size:60px;font-weight:800">@parallaxprogress</div><div style="font-size:34px;color:#C8CAD0;margin-top:6px">parallaxprogress.com</div></div></div>`, 'top:1110px', 'rise');

const page = `<!DOCTYPE html><html><head><meta charset="utf-8"><link href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700;800;900&family=Geist+Mono:wght@400;500&display=swap" rel="stylesheet"><style>
*{box-sizing:border-box;margin:0;padding:0}html,body{background:transparent}body{width:${W}px;height:${H}px;overflow:hidden;color:#fff;font-family:Geist,Arial,sans-serif;-webkit-font-smoothing:antialiased;position:relative}
.t{position:absolute;left:76px;right:120px;font-weight:800;line-height:1.04;letter-spacing:-.025em;text-shadow:0 4px 34px rgba(0,0,0,.6),0 0 2px rgba(0,0,0,.4);opacity:0;transform-origin:left center}
.lab{position:absolute;left:76px;font-family:'Geist Mono',monospace;font-size:26px;color:rgba(255,255,255,.86);background:rgba(0,0,0,.5);padding:10px 16px;border-radius:10px;opacity:0}
#corner{position:absolute;left:76px;top:70px;display:flex;align-items:center;gap:12px;font-size:28px;font-weight:600;text-shadow:0 2px 12px rgba(0,0,0,.6)}#corner img{width:44px;height:44px}
#flash{position:absolute;inset:0;background:#fff;opacity:0}
</style></head><body><div id="flash"></div>${L.map((l, i) => `<div id="l${i}" class="${l.cls}" style="${l.style}" data-text="${l.anim === 'type' ? encodeURIComponent(l.html) : ''}">${l.html}</div>`).join('')}<div id="corner"><img src="${LOGO}">Parallax</div>
<script>
const L=${JSON.stringify(L.map(({ t0, t1, anim }) => ({ t0, t1, anim })))};const END=${s('s14')};
const e=x=>x<0?0:x>1?1:1-Math.pow(1-x,3);
window.setT=function(t){let fl=0;
 L.forEach((l,i)=>{const el=document.getElementById('l'+i);if(t<l.t0||t>=l.t1){el.style.opacity=0;return;}
  const k=(t-l.t0), out=Math.min(1,(l.t1-t)/0.18);
  if(l.anim==='none'){el.style.opacity=out;el.style.transform='none';return;}
  if(l.anim==='rise'){const p=e(k/0.4);el.style.opacity=p*out;el.style.transform='translateY('+(30*(1-p))+'px)';}
  if(l.anim==='pop'){const p=e(k/0.3);el.style.opacity=p*out;el.style.transform='scale('+(0.88+0.12*p)+')';}
  if(l.anim==='slam'){const p=e(k/0.22);el.style.opacity=Math.min(1,k/0.06)*out;el.style.transform='scale('+(1.6-0.6*p)+')';if(k<0.12)fl=Math.max(fl,0.35*(1-k/0.12));}
  if(l.anim==='type'){const txt=decodeURIComponent(el.dataset.text);const n=Math.floor(Math.min(1,k/1.4)*txt.length);el.textContent=txt.slice(0,n);el.style.opacity=out;el.style.transform='none';}
 });
 document.getElementById('flash').style.opacity=fl;document.getElementById('corner').style.opacity=t<END?0.9:0;};
</script></body></html>`;

const browser = await chromium.launch();
const pg = await browser.newPage({ viewport: { width: W, height: H } });
await pg.setContent(page, { waitUntil: 'networkidle' }); await pg.evaluate(() => document.fonts.ready);
const mp4 = path.join(OUT, `social-dart-${VERSION}.mp4`);
const enc = spawn('ffmpeg', ['-v', 'error', '-y', '-i', path.join(C, 'base.mp4'), '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'png', '-i', '-', '-i', path.join(C, 'sound.wav'),
  '-filter_complex', '[0:v][1:v]overlay=0:0:format=auto,format=yuv420p[v]', '-map', '[v]', '-map', '2:a',
  '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-profile:v', 'high', '-r', String(FPS),
  '-af', 'loudnorm=I=-15:TP=-1.5:LRA=11', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest', '-movflags', '+faststart', mp4], { stdio: ['pipe', 'inherit', 'inherit'] });
const N = Math.round(DUR * FPS);
for (let f = 0; f < N; f++) {
  await pg.evaluate((t) => window.setT(t), f / FPS);
  const buf = await pg.screenshot({ type: 'png', omitBackground: true });
  if (!enc.stdin.write(buf)) await new Promise((r) => enc.stdin.once('drain', r));
}
enc.stdin.end();
await new Promise((r, j) => enc.on('close', (c) => (c ? j(new Error('ffmpeg ' + c)) : r())));
await browser.close();
ff(['-i', mp4, '-frames:v', '1', path.join(OUT, `social-dart-${VERSION}.jpg`)]);
console.log('rendered', mp4, DUR + ' s');
