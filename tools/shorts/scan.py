# A quick look at a candidate original before it goes into a plan: one small frame every N seconds, with its time,
# plus the times of the cuts inside it (so a shot's "in" and "out" can be set between cuts). Reads over HTTP; nothing is downloaded whole.
# usage: python scan.py URL_OR_FILE OUT.png [--every 3] [--from 0] [--to END] [--cols 8]
import json, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
from common import probe
from pregate import font

src, out = sys.argv[1], sys.argv[2]
arg = lambda k, d: float(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
pr = probe(src); every = arg("--every", 3.0); a = arg("--from", 0.0); b = min(arg("--to", pr["duration"]), pr["duration"]); cols = int(arg("--cols", 8))
tw = 240; th = int(tw * pr["height"] / pr["width"])
# low-rate decode of the whole span: frame-to-frame jumps mark the cuts
raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a), "-i", src, "-t", str(b - a), "-an", "-vf", f"fps=6,scale={tw}:{th},format=rgb24", "-f", "rawvideo", "-"], capture_output=True).stdout
f = np.frombuffer(raw[: len(raw) // (tw * th * 3) * tw * th * 3], np.uint8).reshape(-1, th, tw, 3)
d = np.abs(np.diff(f.astype(np.float32), axis=0)).mean(axis=(1, 2, 3)) if len(f) > 1 else np.zeros(0)
med = float(np.median(d)) if len(d) else 0
cuts = [round(a + (i + 1) / 6, 2) for i, v in enumerate(d) if v > 25 and v > 4 * max(med, 1)]
times = np.arange(a, b, every); rows = (len(times) + cols - 1) // cols
im = Image.new("RGB", (cols * (tw + 4) + 4, 40 + rows * (th + 22)), (20, 20, 20)); dr = ImageDraw.Draw(im)
dr.text((6, 8), f"{src.rsplit('/', 1)[-1][:80]}  {pr['width']}x{pr['height']} {pr['fps']} fps {pr['duration']:.0f} s · cuts at {cuts[:30]}", font=font(14), fill=(230, 230, 230))
for k, t in enumerate(times):
    i = min(int((t - a) * 6), len(f) - 1)
    if i < 0: break
    x, y = 4 + (k % cols) * (tw + 4), 40 + (k // cols) * (th + 22)
    im.paste(Image.fromarray(f[i]), (x, y)); dr.text((x + 2, y + th + 3), f"{t:.1f} s", font=font(13), fill=(230, 230, 230))
im.save(out)
print(json.dumps({"size": [pr["width"], pr["height"]], "fps": pr["fps"], "duration": pr["duration"], "cuts": cuts}))
