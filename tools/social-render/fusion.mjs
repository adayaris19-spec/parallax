// Assembles the fusion "what if" Reel, "Could we build a star on Earth?": Blender frames (fusion.py --shot anim) + Kokoro
// am_michael narration + 1-3-word pop captions + on-screen numbers from the sources + "Animation · not to scale" + the
// corner logo + white/black washes that hide the three set swaps + a soft bloom + an original pad (audio.py) + the v8 goal card.
// Based on the v8 whatif.mjs (the approved template). Lines and sources: docs/social/reels/fusion-v1.md.
// Usage: KOKORO_DIR=<dir> node tools/social-render/fusion.mjs <frames dir> <out dir> --card <card.json>
// card.json: {"goal":"Fusion power on the grid","solved":0,"total":22,"asof":"Jan 2027","extra":"Latest: …"}, read live from the DB
// right before assembling (README query). The narration times (LINES[i].at) are what fusion_anim.py's keys are built on.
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
const CARD_S = CARD ? 2.2 : 0;
const C = path.join(OUT, 'fusion'); fs.mkdirSync(C, { recursive: true });
const W = 1080, H = 1920, FPS = 24, A = '#8B95FF';
const ff = (args) => execFileSync('ffmpeg', ['-v', 'error', '-y', ...args], { stdio: 'inherit' });
const LOGO = 'data:image/svg+xml;base64,' + Buffer.from(fs.readFileSync(path.join(REPO, 'icon.svg'), 'utf8')).toString('base64');

// say: what Kokoro reads; show: the caption words (numbers as digits). Sources in docs/social/reels/fusion-v1.md (QA GO, Jan 1).
const LINES = [
  { at: 0.30, say: 'What if we built a star on Earth?', show: 'What if we built a star on Earth?' },
  { at: 2.15, say: 'The Sun does it at about fifteen million degrees.', show: 'The Sun does it at about 15 million degrees.' },
  { at: 5.45, say: 'We hold it with magnets. Test magnets now top twenty tesla.', show: 'We hold it with magnets. Test magnets now top 20 tesla.' },
  { at: 9.45, say: 'But no experiment had ever got more energy from fusion than the laser energy used to drive it.', show: 'But no experiment had ever got more energy from fusion than the laser energy used to drive it.' },
  { at: 15.70, say: 'Until December twenty twenty-two.', show: 'Until December 2022.' },
  { at: 18.50, say: 'Lasers put two point oh five megajoules into a target. Out came three point one five.', show: 'Lasers put 2.05 megajoules into a target. Out came 3.15.' },
  { at: 24.25, say: 'Eater, in France, is planned to get ten times more out than in.', show: 'ITER, in France, is planned to get 10 times more out than in.' },
  { at: 28.10, say: "We've lit the spark. Keeping it burning is next.", show: "We've lit the spark. Keeping it burning is next." },
];
// on-screen numbers, each as its source states it: [from, to, big line, small line]
const STAMPS = [
  [3.0, 5.1, '15 million °C', "The Sun's core · NASA"],
  [7.6, 9.3, '21.7 tesla', 'Record test magnet · 2025'],
  [19.0, 23.9, '3.15 MJ out', '2.05 MJ laser energy to the target · LLNL, 5 Dec 2022'],
  [25.0, 28.0, '10× (planned)', 'Fusion power vs heating power · F4E'],
];
const EMPH = ['star', 'Earth?', 'Sun', '15', 'million', 'magnets.', '20', 'tesla.', 'never', 'more', 'laser', 'Until', 'December', '2022.', '2.05', '3.15.', 'ITER,', '10', 'spark.', 'burning'];
const WASH = [[5.0, 5.35, 5.8, '#fff'], [15.15, 15.65, 16.05, '#000'], [23.65, 24.0, 24.45, '#fff']];   // [in, peak (the set swap), out, colour]
// final grade: a horizontal lens streak on the brightest parts at the flash (17.8 s), fading over about 1 s
const STREAK = "(1.0*exp(-max(T-17.8,0)/0.45)*gte(T,17.77)*lte(T,19.6))";
const SCENE = TEST ? 3.0 : 31.4; const DUR = SCENE + CARD_S;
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
#lab{position:absolute;left:114px;top:197px;padding:5px 12px;border-radius:16px;background:rgba(0,0,0,.55);font-size:24px;font-weight:600;color:rgba(255,255,255,.8);text-shadow:0 1px 8px rgba(0,0,0,.8)}
#tag{position:absolute;left:126px;top:199px;font-size:32px;font-weight:800;color:#fff;opacity:0;text-shadow:0 1px 10px rgba(0,0,0,.8)}
#st{position:absolute;left:0;right:0;top:1230px;text-align:center;opacity:0;text-shadow:0 2px 20px rgba(0,0,0,.8)}#st b{display:block;font-size:84px;font-weight:900;color:${A};letter-spacing:-.02em}#st i{display:block;font-style:normal;font-size:38px;font-weight:700;color:rgba(255,255,255,.9);margin-top:14px;padding:0 70px}
#wash{position:absolute;inset:0;opacity:0}
#dim{position:absolute;inset:0;background:#05060a;opacity:0}
#card{position:absolute;left:40px;right:40px;top:780px;text-align:center;opacity:0}
#card h1{font-size:68px;font-weight:900;letter-spacing:-.03em;line-height:1.02;text-transform:uppercase}
#card .k{font-size:30px;font-weight:800;letter-spacing:.18em;text-transform:uppercase;color:${A};margin-bottom:18px}
#card p.x{margin:14px auto 0;max-width:900px;white-space:normal;line-height:1.3;font-size:38px;font-weight:600;color:rgba(255,255,255,.85)}
#card p{margin-top:40px;font-size:42px;font-weight:800;color:#fff;white-space:nowrap}#card p em{font-style:normal;color:${A}}
#card .by{margin-top:70px;display:flex;align-items:center;justify-content:center;gap:18px;font-size:34px;font-weight:600;color:rgba(255,255,255,.8)}#card .by img{width:46px;height:46px}
</style></head><body><div id="wash"></div><div id="dim"></div><img id="logo" src="${LOGO}"><div id="lab">Animation · not to scale</div><div id="tag">@parallaxprogress</div><div id="c"></div><div id="st"><b></b><i></i></div>${CARD ? `<div id="card"><div class="k">Goal</div><h1>${CARD.goal.replace(/ (from|of|for|to) /i, '<br>$1 ')}</h1><p><em>${CARD.solved} of ${CARD.total}</em> problems solved · as of ${CARD.asof}</p>${CARD.extra ? `<p class="x">${CARD.extra}</p>` : ''}<div class="by"><img src="${LOGO}">Tracked on Parallax · @parallaxprogress</div></div>` : ''}
<script>const WA=${JSON.stringify(WASH)},ST=${JSON.stringify(STAMPS)},K=${JSON.stringify(chunks)},E=${JSON.stringify(EMPH)},D=${DUR},S=${SCENE},CD=${CARD ? 1 : 0};
window.setT=t=>{{const w=document.getElementById('wash');let o=0;for(const x of WA){if(t>=x[0]&&t<x[2]){o=t<x[1]?(t-x[0])/(x[1]-x[0]):1-(t-x[1])/(x[2]-x[1]);w.style.background=x[3];}}w.style.opacity=Math.max(0,Math.min(1,o))**0.8;}
 {const st=document.getElementById('st'),B=st.querySelector('b'),I=st.querySelector('i');const f=x=>Math.max(0,Math.min(1,(t-x[0])/0.2,(x[1]-t)/0.2));
 let ob=0,os=0;for(const x of ST){if(t<x[0]||t>=x[1])continue;if(x[2]!==null){B.textContent=x[2];ob=f(x);}if(x[3]){I.textContent=x[3];os=f(x);}}
 st.style.opacity=1;B.style.opacity=ob;I.style.opacity=os;}
 const c=document.getElementById('c');const k=K.find(x=>t>=x.t0&&t<x.t1);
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
const FLASH = 17.8, HUSH = 0.4;   // the flash, a short silence, then the boom
fs.writeFileSync(path.join(C, 'cues.json'), JSON.stringify({ dur: DUR, key: 45, seed: 11,
  chords: [[0, [0, 7, 12, 15]], [5.35, [-4, 3, 8, 12]], [9.45, [-5, 2, 7, 11]], [FLASH + HUSH, [-2, 5, 10, 14]], [24.0, [0, 7, 12, 16]], [28.1, [-3, 4, 9, 12, 16]]],
  fx: TEST ? [] : [[5.0, 'whoosh'], [12.9, 'rise'], [16.2, 'rise'], [FLASH + HUSH, 'hit'], [23.7, 'whoosh']] }));
execFileSync('python3', [path.join(HERE, 'audio.py'), path.join(C, 'cues.json'), path.join(C, 'bed.wav')], { stdio: 'inherit' });
const vIn = [], vMix = [];
LINES.forEach((l, i) => { if (l.at < DUR) { vIn.push('-i', path.join(C, `w${i}.wav`)); const d = Math.round(l.at * 1000); vMix.push(`[${vMix.length + 1}:a]adelay=${d}|${d},apad[a${vMix.length}]`); } });
ff(['-i', path.join(C, 'bed.wav'), ...vIn, '-filter_complex',
  `${vMix.join(';')};${vMix.map((_, k) => `[a${k}]`).join('')}amix=inputs=${vMix.length}:normalize=0,atrim=0:${DUR},asplit=2[vo][sc];` +
  `[0:a]volume=0.9,volume=0:enable='between(t,15.1,15.7)+between(t,${FLASH},${FLASH + HUSH})'[mus];[mus][sc]sidechaincompress=threshold=0.03:ratio=5:attack=20:release=350[duck];[duck][vo]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=9[out]`,
  '-map', '[out]', '-ar', '48000', '-t', String(DUR), path.join(C, 'sound.wav')]);

// ---------- 4. the Reel ----------
const out = path.join(OUT, TEST ? 'social-fusion-v1-test.mp4' : 'social-fusion-v1.mp4');
ff(['-framerate', String(FPS), '-i', path.join(FR, 'f%04d.png'), '-framerate', String(FPS), '-i', path.join(tdir, 't%04d.png'), '-i', path.join(C, 'sound.wav'),
  '-filter_complex', `[0:v]${CARD ? `tpad=stop_mode=clone:stop_duration=${CARD_S},` : ''}format=gbrp,split=3[s0][s1][s2];[s1]scale=270:480,gblur=sigma=10,scale=1080:1920[gl];[s2]scale=540:960,curves=all='0/0 0.86/0 1/1',gblur=sigma=90:sigmaV=0.8,scale=1080:1920[sk];[s0][gl]blend=all_mode=screen:all_opacity=0.34[bl];[bl][sk]blend=all_expr='min(255,A+B*${STREAK}*(255-A)/255)'[fx];[fx]rgbashift=rh=-2:bh=2,colorbalance=rs=-0.025:bs=0.035:rh=0.025:bh=-0.02,eq=contrast=1.05:saturation=1.07,vignette=angle=0.5,noise=alls=2:allf=t[b];[b][1:v]overlay=0:0:format=auto,format=yuv420p[v]`, '-map', '[v]', '-map', '2:a', '-frames:v', String(N),
  '-c:v', 'libx264', '-crf', '16', '-preset', 'slow', '-r', String(FPS), '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out]);
console.log(out);
