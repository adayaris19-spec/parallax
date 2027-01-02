// Assembles the "Life beyond Earth" 3D Reel (v1): Blender frames (life.py, graded with mars_post.py) + Kokoro am_michael narration
// + 1-3-word pop captions + "Animation · not to scale" + an "Enceladus · moon of Saturn" label + an original pad and effects
// (audio.py), then the 2D goal card. Lines and sources: docs/social/reels/life-v1.md. Built from mars.mjs.
// Usage: KOKORO_DIR=<dir> node tools/social-render/life.mjs <frames dir> <out dir> --card <card.json>
// card.json (read live from the DB right before assembly): {"goal":"Finding life beyond Earth","solved":0,"total":25,"asof":"Jan 2027","milestone":"..."}
// LINES[i].at are what life.py's shot times are built around (measured Kokoro lengths): keep them in step.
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
const CARD_S = CARD ? 2.4 : 0;
const C = path.join(OUT, 'life'); fs.mkdirSync(C, { recursive: true });
const W = 1080, H = 1920, FPS = 24, A = '#8B95FF';
const ff = (args) => execFileSync('ffmpeg', ['-v', 'error', '-y', ...args], { stdio: 'inherit' });
const LOGO = 'data:image/svg+xml;base64,' + Buffer.from(fs.readFileSync(path.join(REPO, 'icon.svg'), 'utf8')).toString('base64');

// say: what Kokoro reads; show: the caption words (numbers as digits). Sources in docs/social/whatif-v7.md.
const LINES = [
  { at: 0.30, say: 'Under this ice, there may be an ocean.', show: 'Under this ice, there may be an ocean.' },
  { at: 2.45, say: "But water isn't enough. Life needs energy.", show: "But water isn't enough. Life needs energy." },
  { at: 5.35, say: 'Enceladus sprays water from its ocean into space.', show: 'Enceladus sprays water from its ocean into space.' },
  { at: 8.50, say: 'Cassini flew through, and found salts, organics and phosphorus.', show: 'Cassini flew through, and found salts, organics and phosphorus.' },
  { at: 12.42, say: "But it couldn't answer questions about life.", show: "But it couldn't answer questions about life." },
  { at: 14.95, say: "No probe yet can melt through kilometers of Europa's ice.", show: "No probe yet can melt through kilometers of Europa's ice." },
  { at: 18.65, say: 'The ocean could get chemical fuel from its seafloor.', show: 'The ocean could get chemical fuel from its seafloor.' },
  { at: 21.55, say: 'No one has measured it directly.', show: 'No one has measured it directly.' },
  { at: 23.75, say: 'Europa Clipper may start close flybys around twenty thirty.', show: 'Europa Clipper may start close flybys around 2030.' },
  { at: 27.55, say: 'Over the ice. Not through it.', show: 'Over the ice. Not through it.' },
];
const EMPH = ['ice,', 'ocean.', 'energy.', 'sprays', 'space.', 'salts,', 'organics', 'phosphorus.', 'life.', 'melt', 'kilometers', 'fuel', 'seafloor.', 'directly.', '2030.', 'Over', 'Not', 'through'];
const SCENE = TEST ? 3.0 : 29.6; const DUR = SCENE + CARD_S;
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
#mx{position:absolute;left:0;right:0;top:1500px;text-align:center;font-size:34px;font-weight:800;color:#9CC8FF;opacity:0;text-shadow:0 1px 10px rgba(0,0,0,.9)}
#dim{position:absolute;inset:0;background:#05060a;opacity:0}
#card{position:absolute;left:40px;right:40px;top:780px;text-align:center;opacity:0}
#card .k{font-size:34px;font-weight:800;letter-spacing:.18em;color:${A};margin-bottom:22px}
#card .m{margin-top:22px;font-size:36px;font-weight:600;color:rgba(255,255,255,.85);white-space:nowrap}
#card h1{font-size:68px;font-weight:900;letter-spacing:-.03em;line-height:1.02;text-transform:uppercase}
#card p{margin-top:40px;font-size:42px;font-weight:800;color:#fff;white-space:nowrap}#card p em{font-style:normal;color:${A}}
#card .by{margin-top:70px;display:flex;align-items:center;justify-content:center;gap:18px;font-size:34px;font-weight:600;color:rgba(255,255,255,.8)}#card .by img{width:46px;height:46px}
</style></head><body><div id="dim"></div><img id="logo" src="${LOGO}"><div id="lab">Animation · not to scale</div><div id="tag">@parallaxprogress</div><div id="mx">Enceladus · moon of Saturn</div><div id="mx2" style="position:absolute;left:0;right:0;top:1500px;text-align:center;font-size:34px;font-weight:800;color:#9CC8FF;opacity:0;text-shadow:0 1px 10px rgba(0,0,0,.9)">Europa · moon of Jupiter</div><div id="c"></div>${CARD ? `<div id="card"><div class="k">GOAL</div><h1>${CARD.goal.replace(/ (on|from|of|for|to) /i, '<br>$1 ')}</h1><p><em>${CARD.solved} of ${CARD.total}</em> problems solved · as of ${CARD.asof}</p><div class="m">${CARD.milestone}</div><div class="by"><img src="${LOGO}">Tracked on Parallax · @parallaxprogress</div></div>` : ''}
<script>const K=${JSON.stringify(chunks)},E=${JSON.stringify(EMPH)},D=${DUR},S=${SCENE},CD=${CARD ? 1 : 0};
window.setT=t=>{document.getElementById('mx').style.opacity=Math.max(0,Math.min(1,(t-5.4)/0.3,(9.6-t)/0.3));document.getElementById('mx2').style.opacity=Math.max(0,Math.min(1,(t-0.4)/0.3,(4.8-t)/0.3));const c=document.getElementById('c');const k=K.find(x=>t>=x.t0&&t<x.t1);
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
const HIT = 23.5;   // the turn: Europa Clipper
fs.writeFileSync(path.join(C, 'cues.json'), JSON.stringify({ dur: DUR, key: 43, seed: 35,
  chords: [[0, [0, 7, 12, 14]], [5.2, [-3, 4, 9, 12]], [12.4, [-4, 3, 8, 12]], [14.75, [-2, 5, 10, 14]], [18.6, [-5, 2, 7, 10]], [HIT, [0, 7, 12, 16]], [27.5, [5, 9, 12, 17]]],
  silence: [[14.55, 14.9]],
  fx: TEST ? [] : [[5.2, 'whoosh'], [8.6, 'whoosh'], [14.75, 'cut'], [16.6, 'rise'], [18.6, 'hit'], [HIT, 'hit'], [SCENE + 0.1, 'chime']] }));
execFileSync('python3', [path.join(HERE, 'audio.py'), path.join(C, 'cues.json'), path.join(C, 'bed.wav')], { stdio: 'inherit' });
const vIn = [], vMix = [];
LINES.forEach((l, i) => { if (l.at < DUR) { vIn.push('-i', path.join(C, `w${i}.wav`)); const d = Math.round(l.at * 1000); vMix.push(`[${vMix.length + 1}:a]adelay=${d}|${d},apad[a${vMix.length}]`); } });
ff(['-i', path.join(C, 'bed.wav'), ...vIn, '-filter_complex',
  `${vMix.join(';')};${vMix.map((_, k) => `[a${k}]`).join('')}amix=inputs=${vMix.length}:normalize=0,atrim=0:${DUR},asplit=2[vo][sc];` +
  `[0:a]volume=0.9[mus];[mus][sc]sidechaincompress=threshold=0.03:ratio=5:attack=20:release=350[duck];[duck][vo]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=9[out]`,
  '-map', '[out]', '-ar', '48000', '-t', String(DUR), path.join(C, 'sound.wav')]);

// ---------- 4. the Reel ----------
const out = path.join(OUT, TEST ? 'social-life-v1-test.mp4' : 'social-life-v1.mp4');
ff(['-framerate', String(FPS), '-i', path.join(FR, 'f%04d.png'), '-framerate', String(FPS), '-i', path.join(tdir, 't%04d.png'), '-i', path.join(C, 'sound.wav'),
  '-filter_complex', `[0:v]${CARD ? `tpad=stop_mode=clone:stop_duration=${CARD_S},` : ''}noise=alls=2:allf=t[b];[b][1:v]overlay=0:0:format=auto,format=yuv420p[v]`, '-map', '[v]', '-map', '2:a', '-frames:v', String(N),
  '-c:v', 'libx264', '-crf', '16', '-preset', 'slow', '-r', String(FPS), '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out]);
console.log(out);
