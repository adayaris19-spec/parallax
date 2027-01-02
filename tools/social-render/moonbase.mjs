// Assembles the Moon base "What if" 3D Reel (moon-base v1): the four Blender segments from moonbase.py, joined with
// short dissolves, + Kokoro am_michael narration + 1-3-word pop captions + "Animation · not to scale" + the corner logo
// + an original ambient pad (audio.py) + the 2.2 s goal card read live from the DB.
// Usage: KOKORO_DIR=<dir> node tools/social-render/moonbase.mjs <frames root with A B C D> <out dir> --card <card.json>
// card.json: {"goal":"A permanent human base on the Moon","solved":0,"total":26,"asof":"Jan 2027","extra":"…"}
// The narration timing (LINES[i].at) is what moonbase.py's segment times and camera keys are built around: keep them in step.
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
const ROOT = path.resolve(process.argv[2]); const OUT = path.resolve(process.argv[3] || 'out');
const ci = process.argv.indexOf('--card'); const CARD = ci > 0 ? JSON.parse(fs.readFileSync(process.argv[ci + 1], 'utf8')) : null;
const CARD_S = CARD ? 2.2 : 0;
const C = path.join(OUT, 'moonbase'); fs.mkdirSync(C, { recursive: true });
const W = 1080, H = 1920, FPS = 24, A = '#8B95FF';
const ff = (args) => execFileSync('ffmpeg', ['-v', 'error', '-y', ...args], { stdio: 'inherit' });
const LOGO = 'data:image/svg+xml;base64,' + Buffer.from(fs.readFileSync(path.join(REPO, 'icon.svg'), 'utf8')).toString('base64');

// say: what Kokoro reads; show: the caption words (numbers as digits). Sources in docs/social/reels/moonbase-v1.md.
const LINES = [
  { at: 0.30, say: "Could we live on the Moon? No one's been there since nineteen seventy-two.", show: "Could we live on the Moon? No one's been there since 1972." },
  { at: 4.60, say: 'First, the night. It lasts about three hundred fifty-four hours.', show: 'First, the night. It lasts about 354 hours.' },
  { at: 8.70, say: 'Then, water. There may be ice in craters that never see sunlight. Nobody knows how much.', show: 'Then, water. There may be ice in craters that never see sunlight. Nobody knows how much.' },
  { at: 14.20, say: "But in labs, water's been pulled from fake icy Moon soil, and lasers have turned fake soil into blocks.", show: "But in labs, water's been pulled from fake icy Moon soil, and lasers have turned fake soil into blocks." },
  { at: 21.00, say: 'In April twenty twenty-six, four astronauts flew around the Moon.', show: 'In April 2026, four astronauts flew around the Moon.' },
  { at: 25.00, say: 'The first crewed landing since nineteen seventy-two? Planned for twenty twenty-eight.', show: 'The first crewed landing since 1972? Planned for 2028.' },
];
const EMPH = ['Moon?', '1972.', '1972?', 'night.', '354', 'hours.', 'water.', 'ice', 'sunlight.', 'labs,', 'water', 'lasers', 'blocks.', 'four', 'astronauts', 'crewed', '2028.'];
const SCENE = 29.8; const DUR = SCENE + CARD_S;
// the segments (moonbase.py SEGS) and the dissolves between them
const SEGS = { A: [0.0, 9.0], B: [8.6, 14.5], C: [14.1, 21.0], D: [20.6, 29.8] };
const DIP = ['CD'];   // v2.1: lab -> rim dips through dark, so Orion never shows over the lab (QA)
const FR = path.join(C, 'frames'); fs.mkdirSync(FR, { recursive: true });
execFileSync('python3', ['-c', `
import os,sys,json
from PIL import Image
root,out,S=sys.argv[1],sys.argv[2],json.loads(sys.argv[3]); fps=24
N=round(${SCENE}*fps)
for f in range(1,N+1):
  t=(f-1)/fps; have=[(k,v) for k,v in S.items() if v[0]-1e-6<=t<=v[1]+1e-6 and os.path.exists(f'{root}/{k}/f{f:04d}.png')]
  if not have: raise SystemExit(f'missing frame {f} (t={t:.2f})')
  o=f'{out}/f{f:04d}.png'
  if len(have)==1: im=Image.open(f'{root}/{have[0][0]}/f{f:04d}.png').convert('RGB')
  else:
    (k0,v0),(k1,v1)=sorted(have,key=lambda x:x[1][0]); a,b=v1[0],v0[1]; u=min(1,max(0,(t-a)/(b-a)))
    A_=Image.open(f'{root}/{k0}/f{f:04d}.png').convert('RGB'); B_=Image.open(f'{root}/{k1}/f{f:04d}.png').convert('RGB')
    if k0+k1 in ${JSON.stringify(DIP)}:   # a dip through dark: the first scene fades out, then the next fades in (no overlap)
      blk=Image.new('RGB',A_.size); im=Image.blend(A_,blk,min(1,u*2)) if u<0.5 else Image.blend(blk,B_,(u-0.5)*2)
    else:
      u=u*u*(3-2*u); im=Image.blend(A_,B_,u)
  im.save(o)
`, ROOT, FR, JSON.stringify(SEGS)], { stdio: 'inherit' });
const NF = fs.readdirSync(FR).filter((f) => /^f\d{4}\.png$/.test(f)).sort();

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
#dim{position:absolute;inset:0;background:#05060a;opacity:0}
#card{position:absolute;left:40px;right:40px;top:780px;text-align:center;opacity:0}
#card h1{font-size:68px;font-weight:900;letter-spacing:-.03em;line-height:1.02;text-transform:uppercase}
#card .k{font-size:30px;font-weight:800;letter-spacing:.18em;text-transform:uppercase;color:${A};margin-bottom:18px}
#card p.x{margin-top:14px;font-size:38px;font-weight:600;color:rgba(255,255,255,.85)}
#card p{margin-top:40px;font-size:42px;font-weight:800;color:#fff;white-space:nowrap}#card p em{font-style:normal;color:${A}}
#card .by{margin-top:70px;display:flex;align-items:center;justify-content:center;gap:18px;font-size:34px;font-weight:600;color:rgba(255,255,255,.8)}#card .by img{width:46px;height:46px}
</style></head><body><div id="dim"></div><img id="logo" src="${LOGO}"><div id="lab">Animation · not to scale</div><div id="tag">@parallaxprogress</div><div id="c"></div>${CARD ? `<div id="card"><div class="k">Goal</div><h1>${CARD.goal.replace(/ (from|of|for|to) /i, '<br>$1 ')}</h1><p><em>${CARD.solved} of ${CARD.total}</em> problems solved · as of ${CARD.asof}</p>${CARD.extra ? `<p class="x">${CARD.extra}</p>` : ''}<div class="by"><img src="${LOGO}">Tracked on Parallax · @parallaxprogress</div></div>` : ''}
<script>const K=${JSON.stringify(chunks)},E=${JSON.stringify(EMPH)},D=${DUR},S=${SCENE},CD=${CARD ? 1 : 0};
window.setT=t=>{const c=document.getElementById('c');const k=K.find(x=>t>=x.t0&&t<x.t1);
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
fs.writeFileSync(path.join(C, 'cues.json'), JSON.stringify({ dur: DUR, key: 43, seed: 11,
  chords: [[0, [0, 7, 12, 16]], [4.5, [-3, 4, 9, 12]], [8.6, [-4, 3, 8, 12]], [14.2, [0, 7, 12, 16]], [20.8, [5, 9, 12, 17]], [25.0, [7, 11, 14, 19]]],
  fx: [[8.2, 'whoosh'], [12.0, 'rise'], [14.3, 'hit'], [20.5, 'whoosh'], [29.6, 'chime']] }));
execFileSync('python3', [path.join(HERE, 'audio.py'), path.join(C, 'cues.json'), path.join(C, 'bed.wav')], { stdio: 'inherit' });
const vIn = [], vMix = [];
LINES.forEach((l, i) => { if (l.at < DUR) { vIn.push('-i', path.join(C, `w${i}.wav`)); const d = Math.round(l.at * 1000); vMix.push(`[${vMix.length + 1}:a]adelay=${d}|${d},apad[a${vMix.length}]`); } });
ff(['-i', path.join(C, 'bed.wav'), ...vIn, '-filter_complex',
  `${vMix.join(';')};${vMix.map((_, k) => `[a${k}]`).join('')}amix=inputs=${vMix.length}:normalize=0,atrim=0:${DUR},asplit=2[vo][sc];` +
  `[0:a]volume=0.9[mus];[mus][sc]sidechaincompress=threshold=0.03:ratio=5:attack=20:release=350[duck];[duck][vo]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=9[out]`,
  '-map', '[out]', '-ar', '48000', '-t', String(DUR), path.join(C, 'sound.wav')]);

// ---------- 4. the Reel ----------
const out = path.join(OUT, process.env.OUTNAME || 'social-moonbase-v2.1.mp4');
ff(['-framerate', String(FPS), '-i', path.join(FR, 'f%04d.png'), '-framerate', String(FPS), '-i', path.join(tdir, 't%04d.png'), '-i', path.join(C, 'sound.wav'),
  '-filter_complex', `[0:v]${CARD ? `tpad=stop_mode=clone:stop_duration=${CARD_S},` : ''}noise=alls=2:allf=t[b];[b][1:v]overlay=0:0:format=auto,format=yuv420p[v]`, '-map', '[v]', '-map', '2:a', '-frames:v', String(N),
  '-c:v', 'libx264', '-crf', '16', '-preset', 'slow', '-r', String(FPS), '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out]);
console.log(out);
