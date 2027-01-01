// Renders the social Reels (1080x1920, 30 fps) from public-domain NASA media, with on-screen text,
// a persistent corner logo, an intro end card and an original sound bed (audio.py).
// Usage: node render.mjs <out dir> [reel ...]   (reels: paralysis, dart, moxie; default all)
// Needs: Node with Playwright (Chromium), ffmpeg, Python 3 with numpy and scipy, network access to the media URLs.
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
const PICK = process.argv.slice(3);
const CACHE = path.join(OUT, 'media');
fs.mkdirSync(CACHE, { recursive: true });
const FPS = 30, W = 1080, H = 1920;
const VERSION = 'v2'; // bump when the text or edit changes
const A = '#5C64F0';
const LOGO = 'data:image/svg+xml;base64,' + Buffer.from(fs.readFileSync(path.join(HERE, '../../icon.svg'), 'utf8')).toString('base64');

// Public-domain / NASA media (NASA media is not copyrighted; credits shown on screen).
const MEDIA = {
  dart_both: 'https://www.nasa.gov/wp-content/uploads/2022/09/both_dart_0401929889_03770_01_iof_imagedisplay-final.png',
  dart_all: 'https://www.nasa.gov/wp-content/uploads/2022/09/all_dimorphos_dart_0401930040_12262_01_iof_imagedisplay-final.png',
  dart_pen: 'https://www.nasa.gov/wp-content/uploads/2022/10/penultimate_dart_0401930049_43695_01_iof_imagedisplay-final.png',
  dart_final: 'https://www.nasa.gov/wp-content/uploads/2022/09/final_dart_0401930050_41838_01_iof_imagedisplay-final.png',
  dart_crate: 'https://images-assets.nasa.gov/image/KSC-20211002-PH-DNQ01_0011/KSC-20211002-PH-DNQ01_0011~large.jpg',
  percy_selfie: 'https://images-assets.nasa.gov/image/PIA24542/PIA24542~large.jpg',
  moxie_lower: 'https://images-assets.nasa.gov/image/PIA24176/PIA24176~orig.jpg',
  moxie_sound: 'https://assets.science.nasa.gov/content/dam/science/psd/photojournal/pia/pia26/pia26041/PIA26041.wav',
};
const local = (k) => {
  const ext = path.extname(new URL(MEDIA[k]).pathname) || '.jpg';
  const f = path.join(CACHE, k + ext);
  if (!fs.existsSync(f) || fs.statSync(f).size < 1000) execFileSync('curl', ['-sSL', '--retry', '3', '-o', f, MEDIA[k]]);
  return f;
};
const dataUrl = (k) => { const f = local(k); const t = f.endsWith('.png') ? 'image/png' : 'image/jpeg'; return `data:${t};base64,` + fs.readFileSync(f).toString('base64'); };

// ---------- the three Reels ----------
// A scene: {from, to, bg: {img, x0,y0,s0, x1,y1,s1} | {color}, layers: [{at, html, style}], spine?}
const endCard = (t0, goal) => ({
  from: t0, to: t0 + 4.2, bg: { color: '#07070A' }, hideCorner: true,
  layers: [
    { at: 0.0, style: 'top:560px;font-size:66px;font-weight:700;line-height:1.15;letter-spacing:-.02em', html: 'Parallax tracks humanity’s biggest goals: what moved, what’s in the way.' },
    { at: 1.1, style: 'top:880px;font-size:50px;color:#C8CAD0;line-height:1.25', html: `This one: <b style="color:#fff">${goal}</b>` },
    { at: 2.2, style: 'top:1110px', html: `<div style="display:flex;align-items:center;gap:26px"><img src="${LOGO}" style="width:120px;height:120px"><div><div style="font-size:60px;font-weight:800">@parallaxprogress</div><div style="font-size:34px;color:#C8CAD0;margin-top:6px">parallaxprogress.com</div></div></div>` },
  ],
});
const src = (t) => ({ at: 0.2, style: 'bottom:390px;font-size:26px;color:rgba(255,255,255,.66);font-weight:400;line-height:1.4', html: t });
const credit = (t) => ({ at: 0, cls: 'cr', html: t });

const REELS = {
  paralysis: () => ({
    dur: 21.2,
    audio: { key: 50, chords: [[0, [0, 7, 12, 16]], [8, [-2, 5, 10, 14]], [14, [-4, 3, 8, 12]], [17, [0, 7, 12, 19]]], fx: [[0, 'hit'], [4, 'whoosh'], [8, 'whoosh'], [11.2, 'tick'], [14, 'whoosh'], [17, 'chime']] },
    scenes: [
      { from: 0, to: 4, bg: { color: 'radial' }, spine: 0, layers: [
        { at: 0, style: 'top:300px;font-size:300px;font-weight:900;letter-spacing:-.06em;line-height:1', html: '47/47', grow: true },
        { at: 0, style: 'top:640px;right:330px;font-size:70px;font-weight:800;line-height:1.05;letter-spacing:-.02em', html: 'people with “motor complete” spinal cord injuries moved their legs on purpose' },
        { at: 0, style: 'top:1080px;right:330px;font-size:46px;color:#C8CAD0;line-height:1.3', html: 'with an implanted stimulator switched on.' },
      ] },
      { from: 4, to: 8, bg: { color: '#000' }, spine: 0.4, layers: [
        { at: 0.1, style: 'top:560px;right:330px;font-size:104px;font-weight:900;line-height:1.02;letter-spacing:-.03em', html: 'About eight years after their injury, on average.' },
      ] },
      { from: 8, to: 14, bg: { color: '#000' }, spine: 1, layers: [
        { at: 0.1, style: 'top:420px;right:330px;font-size:76px;font-weight:800;line-height:1.05;letter-spacing:-.02em', html: 'The trick: mild electrical stimulation from an implant on the lower spinal cord.' },
        { at: 1.6, style: 'top:900px;right:330px;font-size:48px;color:#C8CAD0;line-height:1.3', html: 'Every participant moved their legs voluntarily while it was on.' },
        { at: 3.2, style: 'top:1110px;right:330px;font-size:56px;font-weight:800', html: 'Not walking. One study.' },
        src('“Reactivating spinal circuits to enable voluntary movement after clinically complete paralysis”, PNAS, 2026'),
      ] },
      { from: 14, to: 17, bg: { color: '#000' }, spine: 0.2, layers: [
        { at: 0.1, style: 'top:640px;right:330px;font-size:84px;font-weight:800;line-height:1.08;letter-spacing:-.02em', html: 'Where does spinal cord repair really stand?' },
      ] },
      endCard(17, 'Repairing spinal cord injuries'),
    ],
  }),
  dart: () => ({
    dur: 23.2,
    audio: { key: 45, chords: [[0, [0, 7, 12, 15]], [3.5, [-2, 5, 10, 14]], [7, [0, 7, 12, 15]], [13.6, [-4, 3, 8, 12]], [19, [0, 7, 12, 19]]], fx: [[0, 'hit'], [3.5, 'whoosh'], [7, 'whoosh'], [10.2, 'rise'], [12.6, 'cut'], [13.6, 'hit'], [17, 'whoosh'], [19, 'chime']], silence: [[12.6, 13.6]] },
    scenes: [
      { from: 0, to: 3.6, bg: { img: 'dart_both', x0: 0, y0: 0, s0: 1.0, x1: -40, y1: 30, s1: 1.12, flipY: false }, layers: [
        { at: 0, style: 'top:250px;font-size:112px;font-weight:900;line-height:1.02;letter-spacing:-.03em', html: 'Humans have already changed an asteroid’s orbit.' },
        { at: 0, cls: 'lab', style: 'bottom:470px', html: 'Real image taken by NASA’s DART, 2.5 minutes before impact' },
        credit('NASA / Johns Hopkins APL'),
      ] },
      { from: 3.5, to: 7.1, bg: { img: 'dart_crate', x0: 0, y0: 0, s0: 1.02, x1: 0, y1: -20, s1: 1.12 }, layers: [
        { at: 0.1, style: 'bottom:620px;font-size:86px;font-weight:800;line-height:1.05', html: 'This is the spacecraft that did it.' },
        { at: 0.7, style: 'bottom:470px;font-size:44px;color:#E9E9EC;line-height:1.3', html: 'NASA’s DART, arriving at Vandenberg in its shipping crate, October 2021.' },
        credit('USSF 30th Space Wing, via NASA · Oct 2, 2021'),
      ] },
      { from: 7, to: 10.6, bg: { img: 'dart_all', x0: 0, y0: 0, s0: 1.0, x1: 0, y1: 0, s1: 1.25 }, layers: [
        { at: 0.1, style: 'top:250px;font-size:100px;font-weight:900;letter-spacing:-.03em', html: '26 September 2022.' },
        { at: 0.4, cls: 'lab', style: 'bottom:470px', html: 'Dimorphos, 11 seconds before impact, from 68 km away' },
        credit('NASA / Johns Hopkins APL'),
      ] },
      { from: 10.5, to: 12.6, bg: { img: 'dart_pen', x0: 0, y0: 0, s0: 1.0, x1: 0, y1: 0, s1: 1.6 }, layers: [
        { at: 0.1, cls: 'lab', style: 'bottom:470px', html: '2 seconds before impact' },
        credit('NASA / Johns Hopkins APL'),
      ] },
      { from: 12.6, to: 13.6, bg: { img: 'dart_final', x0: 0, y0: 0, s0: 1.0, x1: 0, y1: 0, s1: 1.0, noshade: true }, hard: true, layers: [
        { at: 0.0, cls: 'lab', style: 'bottom:470px', html: 'The last image. The signal stopped at impact.' },
        credit('NASA / Johns Hopkins APL'),
      ] },
      { from: 13.6, to: 17.1, bg: { color: '#000' }, hard: true, layers: [
        { at: 0.2, style: 'top:560px;font-size:96px;font-weight:900;line-height:1.04;letter-spacing:-.03em', html: 'It hit Dimorphos on purpose.' },
        { at: 1.2, style: 'top:820px;font-size:56px;color:#C8CAD0;line-height:1.3', html: 'Dimorphos is a small moon of the asteroid Didymos. The impact shortened its orbit.' },
        src('Date: NASA Science, “Didymos &amp; Dimorphos”. Orbit change: PNAS, 2023. Images: NASA, “DART’s Final Images Prior to Impact”.'),
      ] },
      { from: 17, to: 19.1, bg: { color: '#000' }, layers: [
        { at: 0.1, style: 'top:600px;font-size:70px;font-weight:800;line-height:1.1;letter-spacing:-.02em', html: 'NASA estimates less than half of the near-Earth objects 140 m or bigger have been found.' },
        src('NASA, Near-Earth Object Observations Program'),
      ] },
      endCard(19, 'Earth protected from asteroid impacts'),
    ],
  }),
  moxie: () => ({
    dur: 21.2,
    audio: { key: 48, chords: [[0, [0, 7, 12, 16]], [4, [-3, 4, 9, 12]], [9, [-5, 2, 7, 11]], [14, [-1, 6, 11, 14]], [17, [0, 7, 12, 19]]], fx: [[0, 'hit'], [4, 'whoosh'], [9, 'whoosh'], [14, 'whoosh'], [17, 'chime']], clips: [[local('moxie_sound'), 4.2, 8, 9.6, 0.55]] },
    scenes: [
      { from: 0, to: 4.1, bg: { img: 'percy_selfie', x0: 120, y0: 0, s0: 1.0, x1: 60, y1: -10, s1: 1.08 }, layers: [
        { at: 0, style: 'top:240px;font-size:128px;font-weight:900;line-height:1.0;letter-spacing:-.035em', html: 'We’ve already made oxygen on Mars.' },
        { at: 0.4, cls: 'lab', style: 'bottom:470px', html: 'Real photo: NASA’s Perseverance rover on Mars, April 2021' },
        credit('NASA/JPL-Caltech/MSSS'),
      ] },
      { from: 4, to: 9.1, bg: { img: 'moxie_lower', x0: 0, y0: 0, s0: 1.0, x1: -30, y1: 0, s1: 1.12 }, layers: [
        { at: 0.1, style: 'top:250px;font-size:100px;font-weight:900;letter-spacing:-.03em', html: '20 April 2021.' },
        { at: 0.6, style: 'bottom:660px;font-size:48px;color:#F3F3F4;line-height:1.3', html: 'A small device inside NASA’s Perseverance rover, called MOXIE, split carbon dioxide from Martian air to make a small amount of oxygen.' },
        { at: 0.3, cls: 'lab', style: 'bottom:462px', html: 'MOXIE being lowered into Perseverance (NASA/JPL-Caltech) · Sound: MOXIE on Mars, recorded 27 May 2021 (NASA/JPL-Caltech/CNES/IRAP)' },
        src('Date: NASA, “NASA’s Perseverance Mars Rover Extracts First Oxygen from Red Planet”, 21 Apr 2021'),
        credit('NASA/JPL-Caltech · sound NASA/JPL-Caltech/CNES/IRAP'),
      ] },
      { from: 9, to: 14.1, bg: { img: 'percy_selfie', x0: -200, y0: 40, s0: 1.15, x1: -260, y1: 20, s1: 1.25 }, layers: [
        { at: 0.1, style: 'top:250px;font-size:96px;font-weight:900;line-height:1.02;letter-spacing:-.03em', html: 'It did it seven times that year.' },
        { at: 1.0, style: 'bottom:620px;font-size:48px;color:#F3F3F4;line-height:1.3', html: 'A rocket home from Mars needs tens of tons of oxygen. Making it there could cut what has to be launched from Earth.' },
        src('“Mars Oxygen ISRU Experiment (MOXIE): preparing for human Mars exploration”, Science Advances, 2022'),
        credit('NASA/JPL-Caltech/MSSS'),
      ] },
      { from: 14, to: 17.1, bg: { color: '#000' }, layers: [
        { at: 0.1, style: 'top:640px;font-size:86px;font-weight:800;line-height:1.08;letter-spacing:-.02em', html: 'Breathable air is one of the problems between us and Mars.' },
      ] },
      endCard(17, 'Humans living on Mars'),
    ],
  }),
};

// ---------- page ----------
const spineSvg = `<svg id="spine" style="position:absolute;left:810px;top:700px" width="220" height="960" viewBox="0 0 300 1300">${Array.from({ length: 22 }, (_, i) => `<rect x="${95 + Math.sin(i / 3) * 18}" y="${i * 58}" width="110" height="44" rx="16" fill="none" stroke="rgba(255,255,255,${i > 15 ? .9 : .28})" stroke-width="5"/>`).join('')}<path d="M150 0 V1280" stroke="rgba(92,100,240,.55)" stroke-width="6" stroke-dasharray="4 14"/>${Array.from({ length: 6 }, (_, i) => `<circle class="dot" cx="150" cy="${950 + i * 55}" r="12" fill="${A}"/>`).join('')}</svg>`;
const pageHtml = (reel) => {
  const imgs = {};
  for (const s of reel.scenes) if (s.bg.img && !imgs[s.bg.img]) imgs[s.bg.img] = dataUrl(s.bg.img);
  const scenes = reel.scenes.map((s, i) => {
    const bg = s.bg.img ? `<div class="bgi" style="background-image:url(${imgs[s.bg.img]})"></div>${s.bg.noshade ? '' : '<div class="shade"></div>'}`
      : s.bg.color === 'radial' ? `<div class="bgc" style="background:radial-gradient(ellipse at 70% 75%,#141842 0%,#000 65%)"></div>` : `<div class="bgc" style="background:${s.bg.color}"></div>`;
    const layers = s.layers.map((l, j) => `<div class="ly ${l.cls || 't'}" data-at="${l.at}" ${l.grow ? 'data-grow="1"' : ''} style="${l.style || ''}">${l.html}</div>`).join('');
    return `<div class="sc" id="s${i}">${bg}${s.spine !== undefined ? spineSvg : ''}${layers}</div>`;
  }).join('');
  return `<!DOCTYPE html><html><head><meta charset="utf-8"><link href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700;800;900&family=Geist+Mono:wght@400;500&display=swap" rel="stylesheet"><style>
*{box-sizing:border-box;margin:0;padding:0}body{width:${W}px;height:${H}px;overflow:hidden;background:#000;color:#fff;font-family:Geist,Arial,sans-serif;-webkit-font-smoothing:antialiased}
.sc{position:absolute;inset:0;opacity:0;overflow:hidden}.bgi,.bgc{position:absolute;inset:-60px;background-size:cover;background-position:center;will-change:transform}
.shade{position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.72) 0%,rgba(0,0,0,.18) 32%,rgba(0,0,0,.12) 50%,rgba(0,0,0,.82) 76%,rgba(0,0,0,.9) 100%)}
.ly{position:absolute;left:76px;right:170px;opacity:0;text-shadow:0 4px 30px rgba(0,0,0,.45)}
.lab{font-family:'Geist Mono',monospace;font-size:26px;letter-spacing:.02em;color:rgba(255,255,255,.82);background:rgba(0,0,0,.45);padding:10px 16px;border-radius:10px;right:auto;max-width:860px;line-height:1.35}
.cr{left:auto;right:28px;bottom:520px;font-size:20px;color:rgba(255,255,255,.6);writing-mode:vertical-rl;transform:rotate(180deg)}
#corner{position:absolute;left:76px;top:150px;display:flex;align-items:center;gap:12px;font-size:28px;font-weight:600;opacity:.9;text-shadow:0 2px 12px rgba(0,0,0,.5)}#corner img{width:44px;height:44px}
</style></head><body>${scenes}<div id="corner"><img src="${LOGO}">Parallax</div>
<script>
const S=${JSON.stringify(reel.scenes.map((s) => ({ from: s.from, to: s.to, bg: s.bg.img ? s.bg : null, spine: s.spine, hard: !!s.hard, hideCorner: !!s.hideCorner })))};
const ease=x=>x<0?0:x>1?1:x*x*(3-2*x);
window.setT=function(t){
  let corner=1;
  S.forEach((s,i)=>{const el=document.getElementById('s'+i);const X=0.35;const nx=S[i+1];
    const end=nx?(nx.hard?nx.from:nx.from+X):s.to+1;
    let o=(t>=s.from&&t<end)?1:0;
    if(o&&i>0&&!s.hard&&t<s.from+X) o=ease((t-s.from)/X);
    el.style.opacity=o; if(o<=0) return; if(s.hideCorner&&o>0.5) corner=0;
    const p=Math.min(1,Math.max(0,(t-s.from)/(s.to-s.from)));
    if(s.bg){const b=el.querySelector('.bgi');const q=ease(p);const sc=s.bg.s0+(s.bg.s1-s.bg.s0)*q;const x=s.bg.x0+(s.bg.x1-s.bg.x0)*q;const y=s.bg.y0+(s.bg.y1-s.bg.y0)*q;b.style.transform='translate('+x+'px,'+y+'px) scale('+sc+')';}
    el.querySelectorAll('.ly').forEach(l=>{const at=+l.dataset.at;const k=ease((t-s.from-at)/0.45);
      if(i===0&&at===0){l.style.opacity=1;l.style.transform=l.dataset.grow?'scale('+(1.06-0.06*ease(t/1.2))+')':'none';l.style.transformOrigin='left top';return;}
      l.style.opacity=k;l.style.transform='translateY('+(24*(1-k))+'px)';});
    if(s.spine!==undefined){el.querySelectorAll('.dot').forEach((d,j)=>{const a=s.spine*(0.55+0.45*Math.sin(t*6-j*0.7));d.style.opacity=0.25+0.75*Math.max(0,a);});}
  });
  document.getElementById('corner').style.opacity=corner?0.9:0;
};
</script></body></html>`;
};

async function renderReel(name) {
  const reel = REELS[name]();
  const dir = path.join(OUT, name); fs.mkdirSync(dir, { recursive: true });
  // sound
  const cues = path.join(dir, 'cues.json');
  fs.writeFileSync(cues, JSON.stringify({ dur: reel.dur, seed: name.length * 7, ...reel.audio }));
  execFileSync('python3', [path.join(HERE, 'audio.py'), cues, path.join(dir, 'sound.wav')], { stdio: 'inherit' });
  // frames → ffmpeg
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: W, height: H } });
  await page.setContent(pageHtml(reel), { waitUntil: 'networkidle' });
  await page.evaluate(() => document.fonts.ready);
  const mp4 = path.join(OUT, `social-${name}-${VERSION}.mp4`);
  const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-', '-i', path.join(dir, 'sound.wav'),
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-r', String(FPS), '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11', '-c:a', 'aac', '-b:a', '160k', '-ar', '48000', '-shortest', '-movflags', '+faststart', mp4], { stdio: ['pipe', 'inherit', 'inherit'] });
  const n = Math.round(reel.dur * FPS);
  for (let f = 0; f < n; f++) {
    await page.evaluate((t) => window.setT(t), f / FPS);
    const buf = await page.screenshot({ type: 'jpeg', quality: 92 });
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
    if (f === 0) fs.writeFileSync(path.join(OUT, `social-${name}-${VERSION}.jpg`), buf); // cover = frame 1
  }
  ff.stdin.end();
  await new Promise((r, j) => ff.on('close', (c) => (c ? j(new Error('ffmpeg ' + c)) : r())));
  await browser.close();
  console.log('rendered', mp4);
}

for (const name of PICK.length ? PICK : Object.keys(REELS)) await renderReel(name);
