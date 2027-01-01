// Assembles the Mars "what if" 3D Reel (v1): Blender frames (mars.py) + Kokoro am_michael narration + 1-3-word pop captions
// at mid-screen + "Animation · not to scale" + a "MOXIE (inside the rover)" label + an original pad and effects (audio.py),
// then the 2D goal card. Lines and sources: docs/social/reels/mars-v1.md.
// Usage: KOKORO_DIR=<dir> node tools/social-render/mars.mjs <frames dir> <out dir> --card <card.json>
// card.json (read live from the DB right before assembly): {"goal":"Humans living on Mars","solved":0,"total":25,"asof":"Jan 2027","milestone":"MOXIE made oxygen on Mars: Apr 2021"}
// LINES[i].at are what mars.py's camera keys are built around (measured Kokoro lengths): keep them in step.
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
const FR = path.resolve(process.argv[2]); const OUT = path.resolve(process.argv[3] || 'out');
const TEST = process.argv.includes('--test');
const ci = process.argv.indexOf('--card'); const CARD = ci > 0 ? JSON.parse(fs.readFileSync(process.argv[ci + 1], 'utf8')) : null;
const CARD_S = CARD ? 2.6 : 0;
const C = path.join(OUT, 'mars'); fs.mkdirSync(C, { recursive: true });
const W = 1080, H = 1920, FPS = 24, A = '#8B95FF';
const ff = (args) => execFileSync('ffmpeg', ['-v', 'error', '-y', ...args], { stdio: 'inherit' });
const LOGO = 'data:image/svg+xml;base64,' + Buffer.from(fs.readFileSync(path.join(REPO, 'icon.svg'), 'utf8')).toString('base64');

// say: what Kokoro reads; show: the caption words (numbers as digits). Sources in docs/social/whatif-v7.md.
const LINES = [
  { at: 0.30, say: 'Could humans survive on Mars?', show: 'Could humans survive on Mars?' },
  { at: 2.40, say: 'First, six to nine months in deep space.', show: 'First, 6 to 9 months in deep space.' },
  { at: 5.10, say: 'Galactic cosmic rays pass through ordinary shielding. Adding more barely helps.', show: 'Galactic cosmic rays pass through ordinary shielding. Adding more barely helps.' },
  { at: 10.20, say: 'And the air on Mars is ninety-six percent carbon dioxide.', show: 'And the air on Mars is 96% carbon dioxide.' },
  { at: 14.60, say: "But in twenty twenty-one, a device on NASA's Perseverance rover made oxygen from that air.", show: "But in 2021, a device on NASA's Perseverance rover made oxygen from that air." },
  { at: 20.30, say: 'A first on another planet.', show: 'A first on another planet.' },
  { at: 22.30, say: 'Scale it up, and crews may make the oxygen to breathe, and to fly home.', show: 'Scale it up, and crews may make the oxygen to breathe, and to fly home.' },
];
const EMPH = ['Mars?', '6', '9', 'months', 'cosmic', 'rays', 'barely', '96%', 'carbon', 'dioxide.', '2021,', 'oxygen', 'first', 'breathe,', 'fly', 'home.'];
const SCENE = TEST ? 3.0 : 27.2; const DUR = SCENE + CARD_S;
const NF = fs.readdirSync(FR).filter((f) => /^f\d{4}\.png$/.test(f)).sort();
if (!NF.length) throw new Error('no frames in ' + FR);

// ---------- 1. narration ----------
const tts = `
import json,sys,os,subprocess,numpy as np,soundfile as sf
from kokoro_onnx import Kokoro
d=os.environ.get('KOKORO_DIR','.'); k=Kokoro(d+'/kokoro-v1.0.onnx',d+'/voices-v1.0.bin'); out=[]
for i,t in enumerate(json.load(open(sys.argv[1]))):
  a,sr=k.create(t,voice='am_michael',speed=1.12,lang='en-us'); l=np.where(np.abs(a)>0.02)[0]; a=a[max(0,l[0]-int(.03*sr)):l[-1]+int(.08*sr)]
  f=sys.argv[2]+f'/w{i}.wav'; sf.write(f+'.raw.wav',a,sr); subprocess.run(['ffmpeg','-y','-v','error','-i',f+'.raw.wav','-ar','48000','-ac','1',f],check=True); out.append(len(a)/sr)
print(json.dumps(out))`;
fs.writeFileSync(path.join(C, 'tts.py'), tts); fs.writeFileSync(path.join(C, 'say.json'), JSON.stringify(LINES.map((l) => l.say)));
const vd = JSON.parse(execFileSync('python3', [path.join(C, 'tts.py'), path.join(C, 'say.json'), C]).toString().trim().split('\n').pop());

// ---------- 2. captions: 1-3 words at a time, timed by each chunk's share of the line's letters ----------
const chunks = [];
LINES.forEach((l, i) => {
  const words = l.show.split(' '); const groups = [];
  for (let k = 0; k < words.length;) { const n = words[k].length > 7 || k + 1 >= words.length ? 1 : (words[k].length + (words[k + 1] || '').length > 10 ? 1 : (k + 2 < words.length && (words[k] + words[k + 1] + words[k + 2]).length <= 11 ? 3 : 2)); let m = 1; while (m < n && !/[.?!]$/.test(words[k + m - 1])) m++; groups.push(words.slice(k, k + m)); k += m; }   // a chunk never runs past a sentence end
  const total = groups.reduce((s, g) => s + g.join(' ').length + 2, 0); let t = l.at;
  groups.forEach((g) => { const d = vd[i] * (g.join(' ').length + 2) / total; chunks.push({ t0: t, t1: t + d, w: g }); t += d; });
});
chunks.forEach((c, k) => { if (chunks[k + 1] && chunks[k + 1].t0 - c.t1 < 0.5) c.t1 = chunks[k + 1].t0; else c.t1 += 0.25; });
const page = `<!DOCTYPE html><html><head><meta charset="utf-8"><link href="https://fonts.googleapis.com/css2?family=Geist:wght@600;800;900&display=swap" rel="stylesheet"><style>
*{box-sizing:border-box;margin:0;padding:0}html,body{background:transparent}body{width:${W}px;height:${H}px;overflow:hidden;color:#fff;font-family:Geist,Arial,sans-serif;-webkit-font-smoothing:antialiased;position:relative}
#c{position:absolute;left:60px;right:60px;top:900px;text-align:center;font-size:104px;font-weight:900;letter-spacing:-.03em;line-height:1.0;text-transform:uppercase;
 text-shadow:0 0 2px #000,0 4px 0 rgba(0,0,0,.55),0 8px 40px rgba(0,0,0,.7)}
#c em{font-style:normal;color:${A}}
#logo{position:absolute;left:60px;top:190px;width:52px;height:52px;opacity:.88}
#lab{position:absolute;left:126px;top:203px;font-size:24px;font-weight:600;color:rgba(255,255,255,.72);text-shadow:0 1px 8px rgba(0,0,0,.8)}
#tag{position:absolute;left:126px;top:199px;font-size:32px;font-weight:800;color:#fff;opacity:0;text-shadow:0 1px 10px rgba(0,0,0,.8)}
#mx{position:absolute;left:0;right:0;top:1290px;text-align:center;font-size:34px;font-weight:800;color:#9CC8FF;opacity:0;text-shadow:0 1px 10px rgba(0,0,0,.9)}
#dim{position:absolute;inset:0;background:#05060a;opacity:0}
#card{position:absolute;left:40px;right:40px;top:780px;text-align:center;opacity:0}
#card .k{font-size:34px;font-weight:800;letter-spacing:.18em;color:${A};margin-bottom:22px}
#card .m{margin-top:22px;font-size:36px;font-weight:600;color:rgba(255,255,255,.85);white-space:nowrap}
#card h1{font-size:68px;font-weight:900;letter-spacing:-.03em;line-height:1.02;text-transform:uppercase}
#card p{margin-top:40px;font-size:42px;font-weight:800;color:#fff;white-space:nowrap}#card p em{font-style:normal;color:${A}}
#card .by{margin-top:70px;display:flex;align-items:center;justify-content:center;gap:18px;font-size:34px;font-weight:600;color:rgba(255,255,255,.8)}#card .by img{width:46px;height:46px}
</style></head><body><div id="dim"></div><img id="logo" src="${LOGO}"><div id="lab">Animation · not to scale</div><div id="tag">@parallaxprogress</div><div id="mx">MOXIE (inside the rover)</div><div id="c"></div>${CARD ? `<div id="card"><div class="k">GOAL</div><h1>${CARD.goal.replace(/ (on|from|of|for|to) /i, '<br>$1 ')}</h1><p><em>${CARD.solved} of ${CARD.total}</em> problems solved · as of ${CARD.asof}</p><div class="m">${CARD.milestone}</div><div class="by"><img src="${LOGO}">Tracked on Parallax · @parallaxprogress</div></div>` : ''}
<script>const K=${JSON.stringify(chunks)},E=${JSON.stringify(EMPH)},D=${DUR},S=${SCENE},CD=${CARD ? 1 : 0};
window.setT=t=>{document.getElementById('mx').style.opacity=Math.max(0,Math.min(1,(t-18.4)/0.3,(22.0-t)/0.3));const c=document.getElementById('c');const k=K.find(x=>t>=x.t0&&t<x.t1);
 if(!k){c.innerHTML='';}else{c.innerHTML=k.w.map(w=>E.includes(w)||E.includes(w.replace(/[.,?]$/,''))?'<em>'+w+'</em>':w).join(' ');const p=Math.min(1,(t-k.t0)/0.09);c.style.transform='scale('+(0.82+0.18*p+0.04*Math.sin(Math.min(1,(t-k.t0)/0.18)*Math.PI))+')';}
 if(CD){const q=Math.max(0,Math.min(1,(t-S)/0.35));document.getElementById('dim').style.opacity=0.8*q;const cd=document.getElementById('card');cd.style.opacity=q;cd.style.transform='translateY('+(24*(1-q))+'px)';
  for(const id of ['lab','logo'])document.getElementById(id).style.opacity=t>=S?0:(id=='logo'?.88:1);return;}
 const e=t>D-1.3;document.getElementById('tag').style.opacity=e?1:0;document.getElementById('lab').style.opacity=e?0:1;};</script></body></html>`;
const tdir = path.join(C, 'txt'); fs.rmSync(tdir, { recursive: true, force: true }); fs.mkdirSync(tdir);
const N = Math.min(NF.length + Math.round(CARD_S * FPS), Math.round(DUR * FPS));
{
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: W, height: H } });
  await p.setContent(page, { waitUntil: 'networkidle' }); await p.evaluate(() => document.fonts.ready);
  for (let f = 0; f < N; f++) { await p.evaluate((x) => window.setT(x), f / FPS); await p.screenshot({ path: path.join(tdir, `t${String(f).padStart(4, '0')}.png`), omitBackground: true }); }
  await b.close();
}

// ---------- 3. sound: narration over an original pad, a low hit at the impact ----------
const HIT = 18.3;   // "made oxygen"
const ticks = [5.4, 5.9, 6.7, 7.2, 7.8, 8.5, 8.9, 9.5].map((t) => [t, 'tick']);
fs.writeFileSync(path.join(C, 'cues.json'), JSON.stringify({ dur: DUR, key: 45, seed: 9,
  chords: [[0, [0, 7, 12, 15]], [5.1, [-4, 3, 8, 12]], [10.2, [-2, 1, 5, 10]], [HIT, [5, 9, 12, 17]], [22.3, [0, 4, 7, 12, 16]]],
  silence: [[14.0, 14.55]],
  fx: TEST ? [] : [[2.4, 'whoosh'], ...ticks, [11.7, 'rise'], [HIT, 'hit'], [21.9, 'whoosh'], [SCENE + 0.1, 'chime']] }));
execFileSync('python3', [path.join(HERE, 'audio.py'), path.join(C, 'cues.json'), path.join(C, 'bed.wav')], { stdio: 'inherit' });
const vIn = [], vMix = [];
LINES.forEach((l, i) => { if (l.at < DUR) { vIn.push('-i', path.join(C, `w${i}.wav`)); const d = Math.round(l.at * 1000); vMix.push(`[${vMix.length + 1}:a]adelay=${d}|${d},apad[a${vMix.length}]`); } });
ff(['-i', path.join(C, 'bed.wav'), ...vIn, '-filter_complex',
  `${vMix.join(';')};${vMix.map((_, k) => `[a${k}]`).join('')}amix=inputs=${vMix.length}:normalize=0,atrim=0:${DUR},asplit=2[vo][sc];` +
  `[0:a]volume=0.9[mus];[mus][sc]sidechaincompress=threshold=0.03:ratio=5:attack=20:release=350[duck];[duck][vo]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=9[out]`,
  '-map', '[out]', '-ar', '48000', '-t', String(DUR), path.join(C, 'sound.wav')]);

// ---------- 4. the Reel ----------
const out = path.join(OUT, TEST ? 'social-mars-v1-test.mp4' : 'social-mars-v1.mp4');
ff(['-framerate', String(FPS), '-i', path.join(FR, 'f%04d.png'), '-framerate', String(FPS), '-i', path.join(tdir, 't%04d.png'), '-i', path.join(C, 'sound.wav'),
  '-filter_complex', `[0:v]${CARD ? `tpad=stop_mode=clone:stop_duration=${CARD_S},` : ''}noise=alls=2:allf=t[b];[b][1:v]overlay=0:0:format=auto,format=yuv420p[v]`, '-map', '[v]', '-map', '2:a', '-frames:v', String(N),
  '-c:v', 'libx264', '-crf', '16', '-preset', 'slow', '-r', String(FPS), '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out]);
console.log(out);
