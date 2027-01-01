// "Reveal" Reels (11 s): one real, full-resolution NASA/ESA image, one slow continuous camera move, no cuts,
// at most one line of text, the claim in the caption (docs/social/reveal-v6.md). Built after the owner's
// reference Reel (one continuous 12 s reveal) and the National Geographic study (docs/social/research.md s8-9).
// The camera is rendered frame by frame with a sub-pixel crop (PIL resize with a float box), never above 1:1,
// so the move is smooth and nothing is enlarged. 24 fps, a light film grade, corner logo.
// Two exports: "-slot" (silent, for a sound added in Instagram) and "-preview" (an original ambient pad).
// Usage: node tools/social-render/reveal.mjs <out dir> earthset|deepfield|mars [--line]  (--line adds the one optional line)
// Needs: Node + Playwright (Chromium), ffmpeg, Python 3 with numpy, scipy and Pillow.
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
const REEL = process.argv[3] || 'earthset';
const WITH_LINE = process.argv.includes('--line'); // default: no words on screen (National Geographic rule 1-2); the claim is in the caption
const C = path.join(OUT, 'reveal'); fs.mkdirSync(C, { recursive: true });
const W = 1080, H = 1920, FPS = 24, DUR = 11.0, VERSION = 'v6';
const ff = (args) => execFileSync('ffmpeg', ['-v', 'error', '-y', ...args], { stdio: 'inherit' });
const LOGO = 'data:image/svg+xml;base64,' + Buffer.from(fs.readFileSync(path.join(REPO, 'icon.svg'), 'utf8')).toString('base64');

// ---------- the three Reels ----------
// keys: camera keyframes {t, cx, cy, h}: window centre as fractions of the source, window height in source pixels
// (width = h * 9/16, so h >= 1920 means the output is never enlarged). Eased with a smooth S-curve between keys.
const REELS = {
  earthset: {
    url: 'https://images-assets.nasa.gov/image/art002e021278/art002e021278~orig.jpg', // 5568 x 3712
    credit: 'Photo: NASA / Artemis II crew, 6 Apr 2026',
    keys: [{ t: 0, cx: 0.475, cy: 0.49, h: 1960 }, { t: 8.6, cx: 0.475, cy: 0.5, h: 3712 }, { t: 11, cx: 0.475, cy: 0.5, h: 3600 }],
    line: 'This is a real photo.', lineAt: [0.4, 3.8],
  },
  deepfield: {
    url: 'https://cdn.esawebb.org/archives/images/large/weic2209a.jpg', // 4537 x 4630, Webb's First Deep Field
    credit: 'Image: NASA, ESA, CSA, STScI · James Webb Space Telescope',
    keys: [{ t: 0, cx: 0.55, cy: 0.5, h: 4630 }, { t: 11, cx: 0.615, cy: 0.43, h: 1990 }],
    line: 'This patch of sky is about the size of a grain of sand held at arm’s length.', lineAt: [0.4, 4.4],
  },
  mars: {
    url: 'https://images-assets.nasa.gov/image/PIA24663/PIA24663~orig.jpg', // 23265 x 5165, Van Zyl Overlook
    credit: 'Photo: NASA/JPL-Caltech/ASU/MSSS · Perseverance rover',
    keys: [{ t: 0, cx: 0.40, cy: 0.2, h: 2000 }, { t: 11, cx: 0.525, cy: 0.21, h: 2160 }],
    line: 'Real photos of Mars, stitched by NASA.', lineAt: [0.4, 3.8],
  },
};
const R = REELS[REEL]; if (!R) throw new Error('unknown reel ' + REEL);
const src = path.join(C, REEL + '.jpg');
if (!fs.existsSync(src) || fs.statSync(src).size < 100000) execFileSync('curl', ['-sSL', '--retry', '3', '-o', src, R.url]);

// ---------- 1. the camera: sub-pixel crops, piped to ffmpeg ----------
const N = Math.round(DUR * FPS);
const cam = `
import sys,json,numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
im=Image.open(sys.argv[1]).convert('RGB');IW,IH=im.size
keys=json.loads(sys.argv[2]);N=int(sys.argv[3]);FPS=float(sys.argv[4]);W,H=1080,1920
def ease(u):return u*u*u*(u*(6*u-15)+10)   # smootherstep: zero velocity and acceleration at each key
out=sys.stdout.buffer
for f in range(N):
  t=f/FPS
  for a,b in zip(keys,keys[1:]):
    if a['t']<=t<=b['t'] or b is keys[-1]: break
  u=min(1,max(0,(t-a['t'])/(b['t']-a['t'])));e=ease(u)
  cx=a['cx']+(b['cx']-a['cx'])*e;cy=a['cy']+(b['cy']-a['cy'])*e;h=a['h']+(b['h']-a['h'])*e
  h=min(h,IH);w=h*9/16
  x0=min(max(cx*IW-w/2,0),IW-w);y0=min(max(cy*IH-h/2,0),IH-h)
  out.write(im.resize((W,H),Image.LANCZOS,box=(x0,y0,x0+w,y0+h)).tobytes())
`;
fs.writeFileSync(path.join(C, 'cam.py'), cam);
const minH = Math.min(...R.keys.map((k) => k.h)); if (minH < H) throw new Error(`window ${minH}px tall would enlarge the source`);
const base = path.join(C, `${REEL}-base.mp4`);
execFileSync('bash', ['-c', `python3 ${JSON.stringify(path.join(C, 'cam.py'))} ${JSON.stringify(src)} '${JSON.stringify(R.keys)}' ${N} ${FPS} | ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s ${W}x${H} -r ${FPS} -i - ` +
  `-vf "eq=contrast=1.04:saturation=1.05:gamma=0.98,vignette=PI/6,noise=alls=2:allf=t,format=yuv420p" -c:v libx264 -crf 14 -preset slow ${JSON.stringify(base)}`], { stdio: 'inherit' });

// ---------- 2. the one line, the credit and the corner logo (transparent frames) ----------
const page = `<!DOCTYPE html><html><head><meta charset="utf-8"><link href="https://fonts.googleapis.com/css2?family=Geist:wght@500;600;700&display=swap" rel="stylesheet"><style>
*{box-sizing:border-box;margin:0;padding:0}html,body{background:transparent}body{width:${W}px;height:${H}px;overflow:hidden;color:#fff;font-family:Geist,Arial,sans-serif;-webkit-font-smoothing:antialiased;position:relative}
#tg{position:absolute;left:0;right:0;top:0;height:760px;background:linear-gradient(180deg,rgba(0,0,0,.45) 0%,rgba(0,0,0,.18) 55%,rgba(0,0,0,0) 100%)}
#logo{position:absolute;left:64px;top:190px;width:50px;height:50px;opacity:.85}
#cr{position:absolute;left:30px;top:520px;writing-mode:vertical-rl;transform:rotate(180deg);font-size:22px;font-weight:500;letter-spacing:.02em;color:rgba(255,255,255,.66);white-space:nowrap;text-shadow:0 1px 8px rgba(0,0,0,.7)}
#l{position:absolute;left:64px;right:140px;top:300px;font-size:${R.line.length > 40 ? 66 : 80}px;font-weight:600;line-height:1.08;letter-spacing:-.025em;text-shadow:0 4px 30px rgba(0,0,0,.55);opacity:0}
#tag{position:absolute;left:128px;top:196px;font-size:32px;font-weight:600;color:rgba(255,255,255,.9);text-shadow:0 1px 10px rgba(0,0,0,.6);opacity:0}
</style></head><body><div id="tg"></div><img id="logo" src="${LOGO}"><div id="cr">${R.credit}</div><div id="l">${WITH_LINE ? R.line : ""}</div><div id="tag">@parallaxprogress</div>
<script>const A=${JSON.stringify(R.lineAt)},D=${DUR},WL=${WITH_LINE};const s=x=>x<0?0:x>1?1:x*x*(3-2*x);
window.setT=t=>{const l=document.getElementById('l');l.style.opacity=s((t-A[0])/0.7)*s((A[1]-t)/0.7);l.style.transform='translateY('+(10*(1-s((t-A[0])/0.7)))+'px)';
 document.getElementById('tag').style.opacity=s((t-(D-1.4))/0.5);document.getElementById('tg').style.opacity=WL?Math.max(s((A[1]+0.4-t)/0.8),s((t-(D-1.6))/0.5)):0.55*s((t-(D-1.6))/0.5);};</script></body></html>`;
const fdir = path.join(C, `${REEL}${WITH_LINE ? '-line' : ''}-txt`); fs.rmSync(fdir, { recursive: true, force: true }); fs.mkdirSync(fdir);
{
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: W, height: H } });
  await p.setContent(page, { waitUntil: 'networkidle' }); await p.evaluate(() => document.fonts.ready);
  for (let f = 0; f < N; f++) { await p.evaluate((x) => window.setT(x), f / FPS); await p.screenshot({ path: path.join(fdir, `t${String(f).padStart(4, '0')}.png`), omitBackground: true }); }
  await b.close();
}
const video = path.join(C, `${REEL}${WITH_LINE ? '-line' : ''}-video.mp4`);
ff(['-i', base, '-framerate', String(FPS), '-i', path.join(fdir, 't%04d.png'), '-filter_complex', '[0:v][1:v]overlay=0:0:format=auto,format=yuv420p',
  '-an', '-c:v', 'libx264', '-crf', '15', '-preset', 'slow', '-r', String(FPS), video]);

// ---------- 3. sound: silent slot, and an original ambient pad for the preview (audio.py) ----------
const cues = path.join(C, `${REEL}-cues.json`);
fs.writeFileSync(cues, JSON.stringify({ dur: DUR, key: 50, seed: 3, chords: [[0, [0, 7, 12, 15]], [5.5, [-4, 3, 8, 12]]], fx: [] }));
const pad = path.join(C, `${REEL}-pad.wav`);
execFileSync('python3', [path.join(HERE, 'audio.py'), cues, pad], { stdio: 'inherit' });
for (const tag of ['slot', 'preview']) {
  const out = path.join(OUT, `social-${REEL}-${VERSION}${WITH_LINE ? '-line' : ''}-${tag}.mp4`);
  const aIn = tag === 'slot' ? ['-f', 'lavfi', '-t', String(DUR), '-i', 'anullsrc=r=48000:cl=stereo'] : ['-i', pad];
  const af = tag === 'slot' ? [] : ['-af', 'afade=t=in:d=1.2,loudnorm=I=-18:TP=-2:LRA=7'];
  ff(['-i', video, ...aIn, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', ...af, '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out]);
  console.log(out);
}
