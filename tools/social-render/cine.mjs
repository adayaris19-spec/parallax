// Cinematic short Reels (12-18 s) in the Oct 28 "promise vs reality" style, rebuilt on the settled standards
// (docs/shorts/SUMMARY.md s4-6): full-bleed 4K / high-res NASA sources only, scaled down never up; one slow
// push-in per shot with crossfades; a light film grade at 24 fps; Kokoro am_michael narration at 1.12;
// the score3 "ambient" score (the Moon Reel's sound) ducked under the voice; big sentence-case lines,
// no labels, stamps or cards. The app Reel adds a real screen recording of parallaxprogress.com.
// Usage: node tools/social-render/cine.mjs <out dir> <moon2020|app|app-founder>
// Needs: Node + Playwright (Chromium), ffmpeg, Python 3 with numpy, scipy, kokoro-onnx, soundfile,
// and the Kokoro model files in $KOKORO_DIR (kokoro-v1.0.onnx, voices-v1.0.bin; see tools/watch-render/README.md).
import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { spawn, execFileSync } from 'child_process';
const require = createRequire(import.meta.url);
let chromium;
try { ({ chromium } = require('playwright')); } catch { ({ chromium } = require(path.join(process.cwd(), 'node_modules/playwright'))); }

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(HERE, '../..');
const OUT = path.resolve(process.argv[2] || 'out');
const REEL = process.argv[3] || 'moon2020';
const C = path.join(OUT, 'cine'); fs.mkdirSync(C, { recursive: true });
const W = 1080, H = 1920, FPS = 24, X = 0.5, A = '#8B95FF';
const ff = (args) => execFileSync('ffmpeg', ['-v', 'error', '-y', ...args], { stdio: 'inherit' });
const LOGO = 'data:image/svg+xml;base64,' + Buffer.from(fs.readFileSync(path.join(REPO, 'icon.svg'), 'utf8')).toString('base64');

// ---------- sources: NASA originals only (4K video, 24-45 MP photos) ----------
const NI = (id) => `https://images-assets.nasa.gov/image/${encodeURIComponent(id)}/${encodeURIComponent(id)}~orig.jpg`;
const MEDIA = {
  limb: { url: NI('art002e012632'), credit: 'NASA · Artemis II crew, 6 Apr 2026' },          // the Moon's limb from Orion
  scar: { url: NI('art002e010232'), credit: 'NASA · Artemis II crew, 6 Apr 2026' },          // Orientale basin from Orion
  earthset: { url: NI('art002e021278'), credit: 'NASA · Artemis II crew, 6 Apr 2026' },      // Earthset from Orion
  crescent: { url: NI('art002e015231'), credit: 'NASA · Artemis II crew, 6 Apr 2026' },      // crescent Earth over the far side
  volcanic: { url: NI('art002e012228'), credit: 'NASA · Artemis II crew, 6 Apr 2026' },      // the lit horizon, near side to far side
  eclipse: { url: NI('art002e016318'), credit: 'NASA · Orion camera, 6 Apr 2026' },         // a solar eclipse seen from Orion's solar-array camera
  launch: { url: 'https://images-assets.nasa.gov/video/KSC-04012026-C4829/KSC-04012026-C4829~orig.mp4', ss: 20, t: 40, credit: 'NASA · Artemis II launch, 1 Apr 2026' }, // 3840x2160, 60 fps
};
const local = (k) => {
  const m = MEDIA[k]; const f = path.join(C, k + (m.ss !== undefined ? '.mp4' : '.jpg'));
  if (!fs.existsSync(f) || fs.statSync(f).size < 10000) {
    if (m.ss !== undefined) ff(['-ss', String(m.ss), '-i', m.url, '-t', String(m.t), '-c', 'copy', f]);
    else execFileSync('curl', ['-sSL', '--retry', '3', '-o', f, m.url]);
  }
  return f;
};

// ---------- the three Reels ----------
// line: {say: spoken text, show: on-screen text (same words), shot: media key or 'app', crop: 9:16 window as fractions, z: push-in}
const REELS = {
  moon2020: {
    lines: [
      { say: 'In two thousand five, NASA planned to be back on the Moon by twenty twenty.', show: 'In 2005, NASA planned to be back on the Moon by <em>2020</em>.', shot: 'volcanic', cx: 0.50, z: [1.0, 1.10] },
      { say: 'Twenty twenty came. Nobody went.', show: '2020 came.<br>Nobody went.', shot: 'scar', cx: 0.42, z: [1.06, 1.0] },
      { say: 'In April twenty twenty-six, Artemis Two flew four astronauts around the Moon.', show: 'April 2026: Artemis II flew four astronauts around the Moon.', shot: 'launch', from: 24, cx: 0.50, z: [1.0, 1.08], slow: 1.6 },
      { say: 'They didn’t land.', show: 'They didn’t land.', shot: 'eclipse', cx: 0.62, z: [1.0, 1.07] },
      { say: 'The next try is planned for twenty twenty-eight.', show: 'Next try: <em>2028</em>.', shot: 'earthset', cx: 0.50, z: [1.10, 1.0], tail: 1.0 },
    ],
    end: 'brand',
  },
  app: {
    lines: [
      { say: 'NASA’s next Moon landing is planned for twenty twenty-eight.', show: 'NASA’s next Moon landing is planned for <em>2028</em>.', shot: 'launch', from: 24, cx: 0.50, z: [1.0, 1.08], slow: 1.6 },
      { say: 'Will it happen? Parallax tracks every step.', show: 'Will it happen?<br>Parallax tracks every step.', shot: 'earthset', cx: 0.50, z: [1.0, 1.06] },
      { say: 'Twenty-six problems between us and a Moon base. Solved so far: zero.', show: '', shot: 'app', part: 0 },
      { say: 'And every promise, checked when its date passes.', show: '', shot: 'app', part: 1 },
      { say: '', show: 'Humanity’s biggest goals, tracked.', shot: 'crescent', cx: 0.50, z: [1.08, 1.0], hold: 2.6 },
    ],
    end: 'brand-app',
  },
};
REELS['app-founder'] = { ...REELS.app, lines: [{ say: '', show: 'I built an app that tracks humanity’s biggest goals.', shot: 'launch', from: 24, cx: 0.50, z: [1.0, 1.08], slow: 1.6, hold: 2.8 }, ...REELS.app.lines.slice(1).map((l, i) => (i === 0 ? { ...l, say: 'This is the Moon base goal.', show: 'This is the Moon base goal.' } : l))], end: 'brand-app' };
const R = REELS[REEL]; if (!R) throw new Error('unknown reel ' + REEL);

// ---------- 1. narration (Kokoro am_michael, speed 1.12) ----------
const say = R.lines.map((l) => l.say);
fs.writeFileSync(path.join(C, 'say.json'), JSON.stringify(say));
const tts = `
import json,sys,os,subprocess,numpy as np,soundfile as sf
from kokoro_onnx import Kokoro
d=os.environ.get('KOKORO_DIR','.'); k=Kokoro(d+'/kokoro-v1.0.onnx',d+'/voices-v1.0.bin')
out=[]
for i,t in enumerate(json.load(open(sys.argv[1]))):
  f=sys.argv[2]+f'/v{i}.wav'
  if not t: out.append(0); continue
  a,sr=k.create(t,voice='am_michael',speed=1.12,lang='en-us'); l=np.where(np.abs(a)>0.02)[0]
  a=a[max(0,l[0]-int(.03*sr)):l[-1]+int(.08*sr)]; sf.write(f+'.raw.wav',a,sr)
  subprocess.run(['ffmpeg','-y','-v','error','-i',f+'.raw.wav','-ar','48000','-ac','1',f],check=True); out.append(len(a)/sr)
print(json.dumps(out))`;
fs.writeFileSync(path.join(C, 'tts.py'), tts);
const vdur = JSON.parse(execFileSync('python3', [path.join(C, 'tts.py'), path.join(C, 'say.json'), C]).toString().trim().split('\n').pop());
R.lines.forEach((l, i) => { l.vd = vdur[i]; l.dur = +(l.hold || (Math.max(1.9, vdur[i] + 0.3) + (l.tail || 0) + (i === 0 ? 0.15 : 0))).toFixed(3); });
// (short lines get at least 1.9 s, so the shot lands between crossfades)

// ---------- 2. the app screen recording (real site, phone viewport, 3x = 1080x1920 native) ----------
async function recordApp(parts) {
  const dir = path.join(C, 'app'); fs.mkdirSync(dir, { recursive: true });
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 360, height: 640 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true, colorScheme: 'dark' });
  const p = await ctx.newPage();
  const shots = [];
  const ease = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
  const glide = async (y0, y1, secs, hold) => {
    const n = Math.round(secs * FPS), h = Math.round(hold * FPS);
    for (let f = 0; f < n + h; f++) { const y = y0 + (y1 - y0) * ease(Math.min(1, f / Math.max(1, n))); await p.evaluate((y) => window.scrollTo(0, y), y); await p.waitForTimeout(15); const fn = path.join(dir, `f${String(shots.length).padStart(4, '0')}.jpg`); await p.screenshot({ path: fn, type: 'jpeg', quality: 93 }); shots.push(fn); }
  };
  const posOf = async (text) => p.evaluate((t) => { const el = [...document.querySelectorAll('h1,h2,h3,h4,div,p,span,b')].find((e) => e.childElementCount === 0 && e.textContent.trim().startsWith(t)); return el ? el.getBoundingClientRect().top + window.scrollY : null; }, text);
  const marks = [];
  // part 0: the goal page, down to "0 of 26" problems solved and the thing everything waits on
  await p.goto('https://parallaxprogress.com/#/g/moon-base', { waitUntil: 'networkidle', timeout: 90000 }); await p.waitForTimeout(4500);
  const yRight = (await posOf('RIGHT NOW')) ?? (await posOf('Right now')) ?? 1100;
  marks.push(shots.length);
  await glide(0, 0, 0, 0.7); await glide(0, 430, 0.9, parts[0] * 0.35); await glide(430, Math.max(500, yRight - 90), 1.0, Math.max(0.6, parts[0] - 0.7 - 0.9 - parts[0] * 0.35 - 1.0));
  // part 1: the promises tab, scrolled to a checked promise
  marks.push(shots.length);
  await p.goto('https://parallaxprogress.com/#/g/moon-base/promises', { waitUntil: 'networkidle', timeout: 90000 }); await p.waitForTimeout(3500);
  const yBroken = (await posOf('Astronauts would return')) ?? 1600;
  await glide(0, 380, 0.7, 0.2); await glide(380, Math.max(400, yBroken - 200), 1.2, Math.max(0.8, parts[1] - 2.1));
  await b.close();
  return { dir, marks, n: shots.length };
}

// ---------- 3. shots ----------
const shotFiles = [];
const grade = `eq=contrast=1.05:saturation=1.06:brightness=-0.01,vignette=PI/5,noise=alls=3:allf=t`;
let appRec = null;
if (R.lines.some((l) => l.shot === 'app')) appRec = await recordApp(R.lines.filter((l) => l.shot === 'app').map((l) => l.dur));
let appIdx = 0;
R.lines.forEach((l, i) => {
  const out = path.join(C, `shot${i}.mp4`); const n = Math.round(l.dur * FPS) + Math.round(X * FPS);
  const zp = (z0, z1) => `zoompan=z='${z0}+(${z1}-${z0})*on/${n}':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=${W}x${H}:fps=${FPS}`;
  if (l.shot === 'app') {
    // the phone screen, full-bleed recording inside a thin device frame, over the blurred Earthset
    const start = appRec.marks[l.part]; const end = l.part + 1 < appRec.marks.length ? appRec.marks[l.part + 1] : appRec.n;
    const list = path.join(C, `app${l.part}.txt`);
    const frames = []; for (let k = start; k < end; k++) frames.push(`file '${path.join(appRec.dir, `f${String(k).padStart(4, '0')}.jpg`)}'\nduration ${1 / FPS}`);
    fs.writeFileSync(list, frames.join('\n'));
    const mask = path.join(C, 'mask.png');
    if (!fs.existsSync(mask)) execFileSync('python3', ['-c', `from PIL import Image,ImageDraw;m=Image.new('L',(900,1600),0);ImageDraw.Draw(m).rounded_rectangle((0,0,899,1599),radius=78,fill=255);m.save('${mask}')`]);
    ff(['-loop', '1', '-i', local('earthset'), '-f', 'concat', '-safe', '0', '-i', list, '-loop', '1', '-i', mask, '-filter_complex',
      `[0:v]crop=ih*9/16:ih:(iw-ih*9/16)/2:0,scale=${W}:${H},gblur=sigma=28,eq=brightness=-0.18:saturation=0.8,fps=${FPS}[bg];` +
      `[1:v]fps=${FPS},scale=900:1600,format=rgba[ph];[2:v]format=gray[m];[ph][m]alphamerge[phm];` +
      `[bg][phm]overlay=(W-w)/2:(H-h)/2-10,drawbox=x=88:y=150:w=904:h=1604:color=white@0.10:t=3,format=yuv420p`,
      '-frames:v', String(n), '-an', '-c:v', 'libx264', '-crf', '15', '-preset', 'fast', out]);
  } else if (MEDIA[l.shot].ss !== undefined) {
    // 4K video: a 9:16 window (1215x2160) scaled down to 1080x1920, slowed, pushed in
    const src = local(l.shot);
    ff(['-ss', String(l.from || 0), '-i', src, '-t', String(l.dur * 1.2 + 1), '-vf',
      `setpts=PTS*${l.slow || 1},fps=${FPS},crop=ih*9/16:ih:(iw-ih*9/16)*${l.cx}:0,scale=1215:2160,${zp(l.z[0], l.z[1])},${grade},format=yuv420p`,
      '-frames:v', String(n), '-an', '-c:v', 'libx264', '-crf', '15', '-preset', 'fast', out]);
  } else {
    // photo: a 9:16 window at native resolution (>= 2088 px wide), pushed in, never above 1x
    ff(['-loop', '1', '-i', local(l.shot), '-vf',
      `crop=ih*9/16:ih:(iw-ih*9/16)*${l.cx}:0,scale=1296:2304,${zp(l.z[0], l.z[1])},${grade},format=yuv420p`,
      '-frames:v', String(n), '-an', '-c:v', 'libx264', '-crf', '15', '-preset', 'fast', out]);
  }
  shotFiles.push(out);
});
// one continuous journey: crossfades between every shot
let fc = '', prev = '[0:v]', off = 0; const starts = [0];
for (let j = 1; j < shotFiles.length; j++) { off += R.lines[j - 1].dur; starts.push(off); fc += `${prev}[${j}:v]xfade=transition=fade:duration=${X}:offset=${(off).toFixed(3)}[v${j}];`; prev = `[v${j}]`; }
const TOTAL = +(off + R.lines[R.lines.length - 1].dur + X).toFixed(3);
const base = path.join(C, 'base.mp4');
ff([...shotFiles.flatMap((f) => ['-i', f]), '-filter_complex', fc.replace(/;$/, ''), '-map', prev, '-an', '-c:v', 'libx264', '-crf', '15', '-preset', 'fast', base]);

// ---------- 4. sound: the score under the voice ----------
const py = `
import sys,json; sys.path.insert(0,${JSON.stringify(path.join(REPO, 'tools/watch-render'))})
import score3
cuts=json.loads(sys.argv[1]); total=float(sys.argv[2])
cfg=dict(style='ambient',key=50,prog=[(0,'m'),(8,'M'),(3,'M'),(10,'M'),(5,'m'),(0,'m9'),(8,'M'),(0,'m')][:len(cuts)+1])
mix,_=score3.render(cuts,total,cfg,11); score3.write(mix,sys.argv[3])`;
fs.writeFileSync(path.join(C, 'score.py'), py);
execFileSync('python3', [path.join(C, 'score.py'), JSON.stringify(starts.slice(1).map((s) => s + X / 2)), String(TOTAL), path.join(C, 'score.wav')], { stdio: 'inherit', env: { ...process.env, PYTHONPATH: [path.join(REPO, 'tools/watch-render'), process.env.PYTHONPATH].filter(Boolean).join(path.delimiter) } });
const vIn = [], vMix = [];
R.lines.forEach((l, i) => { if (l.vd) { vIn.push('-i', path.join(C, `v${i}.wav`)); const d = Math.round((starts[i] + (i === 0 ? 0.15 : 0.25)) * 1000); vMix.push(`[${vMix.length + 1}:a]adelay=${d}|${d},apad[a${vMix.length}]`); } });
const vl = vMix.map((_, k) => `[a${k}]`).join('');
ff(['-i', path.join(C, 'score.wav'), ...vIn, '-filter_complex',
  `${vMix.join(';')};${vl}amix=inputs=${vMix.length}:normalize=0,atrim=0:${TOTAL},asplit=2[vo][sc];` +
  `[0:a]volume=0.55[mus];[mus][sc]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=400[duck];[duck][vo]amix=inputs=2:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=9[out]`,
  '-map', '[out]', '-ar', '48000', '-t', String(TOTAL), path.join(C, 'sound.wav')]);

// ---------- 5. the words on screen (transparent overlay) ----------
const L = R.lines.map((l, i) => ({ t0: starts[i] + (i === 0 ? 0 : 0.25), t1: starts[i] + l.dur + (i === R.lines.length - 1 ? X : 0.15), show: l.show }));
const endAt = R.end ? starts[R.lines.length - 1] + Math.max(0.6, R.lines[R.lines.length - 1].dur - 1.7) : TOTAL;
const page = `<!DOCTYPE html><html><head><meta charset="utf-8"><link href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700;800&display=swap" rel="stylesheet"><style>
*{box-sizing:border-box;margin:0;padding:0}html,body{background:transparent}body{width:${W}px;height:${H}px;overflow:hidden;color:#fff;font-family:Geist,Arial,sans-serif;-webkit-font-smoothing:antialiased;position:relative}
.l{position:absolute;left:84px;right:110px;top:300px;font-size:92px;font-weight:700;line-height:1.04;letter-spacing:-.028em;text-shadow:0 6px 40px rgba(0,0,0,.55),0 1px 3px rgba(0,0,0,.35);opacity:0}
.l em{font-style:normal;color:${A}}
#end{position:absolute;left:0;right:0;bottom:330px;text-align:center;opacity:0}
#end .w{display:inline-flex;align-items:center;gap:16px;font-size:46px;font-weight:700;text-shadow:0 2px 20px rgba(0,0,0,.6)}#end img{width:64px;height:64px}
#end .s{font-size:30px;color:rgba(255,255,255,.8);margin-top:10px;text-shadow:0 2px 14px rgba(0,0,0,.6)}
#cr{position:absolute;right:30px;bottom:560px;font-size:20px;color:rgba(255,255,255,.55);writing-mode:vertical-rl;transform:rotate(180deg)}
#tg{position:absolute;left:0;right:0;top:0;height:1000px;background:linear-gradient(180deg,rgba(0,0,0,.5) 0%,rgba(0,0,0,.28) 45%,rgba(0,0,0,0) 100%)}
</style></head><body><div id="tg"></div>${L.map((l, i) => `<div class="l" id="l${i}">${l.show}</div>`).join('')}
<div id="end"><div class="w"><img src="${LOGO}">Parallax</div><div class="s">${R.end === 'brand-app' ? '@parallaxprogress · parallaxprogress.com' : 'Tracking humanity’s biggest goals'}</div></div><div id="cr"></div>
<script>const L=${JSON.stringify(L.map(({ t0, t1 }) => ({ t0, t1 })))};const CR=${JSON.stringify(R.lines.map((l, i) => ({ t0: starts[i], c: l.shot === 'app' ? 'parallaxprogress.com, recorded Jan 2027' : MEDIA[l.shot].credit })))};const END=${endAt};
const e=x=>x<0?0:x>1?1:1-Math.pow(1-x,3);
window.setT=t=>{L.forEach((l,i)=>{const el=document.getElementById('l'+i);if(t<l.t0||t>l.t1){el.style.opacity=0;return;}const p=e((t-l.t0)/0.55),q=Math.min(1,(l.t1-t)/0.3);el.style.opacity=p*q;el.style.transform='translateY('+(26*(1-p))+'px)';});
 const en=document.getElementById('end');const p=e((t-END)/0.7);en.style.opacity=t>=END?p:0;en.style.transform='translateY('+(16*(1-p))+'px)';
 let c='';CR.forEach(x=>{if(t>=x.t0)c=x.c});document.getElementById('cr').textContent=c;};
</script></body></html>`;
const browser = await chromium.launch();
const pg = await browser.newPage({ viewport: { width: W, height: H } });
await pg.setContent(page, { waitUntil: 'networkidle' }); await pg.evaluate(() => document.fonts.ready);
const mp4 = path.join(OUT, `social-${REEL}-v4.mp4`);
const enc = spawn('ffmpeg', ['-v', 'error', '-y', '-i', base, '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'png', '-i', '-', '-i', path.join(C, 'sound.wav'),
  '-filter_complex', '[0:v][1:v]overlay=0:0:format=auto,format=yuv420p[v]', '-map', '[v]', '-map', '2:a',
  '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-profile:v', 'high', '-r', String(FPS), '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', mp4], { stdio: ['pipe', 'inherit', 'inherit'] });
for (let f = 0; f < Math.round(TOTAL * FPS); f++) {
  await pg.evaluate((t) => window.setT(t), f / FPS);
  const buf = await pg.screenshot({ type: 'png', omitBackground: true });
  if (!enc.stdin.write(buf)) await new Promise((r) => enc.stdin.once('drain', r));
}
enc.stdin.end(); await new Promise((r, j) => enc.on('close', (c) => (c ? j(new Error('ffmpeg ' + c)) : r())));
await browser.close();
ff(['-i', mp4, '-frames:v', '1', path.join(OUT, `social-${REEL}-v4.jpg`)]);
console.log('rendered', mp4, TOTAL + ' s');
