# Film grade for rendered 3D Reel frames: bloom on highlights (sun glints, lights), a gentle S-curve, warm highlights and
# cool shadows, a soft vignette, and a faint lens flare (a streak and a few ghosts) when the Sun is on screen.
# The Sun's screen position comes from the JSON sidecar solar.py writes next to each frame ({"x","y","front"}; y is up).
# Usage: python3 grade.py <in dir> <out dir> [--only still]   (grades every *.png; skips frames already graded)
import sys, os, json, glob
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

IN, OUT = sys.argv[1], sys.argv[2]
ONLY = sys.argv[sys.argv.index('--only') + 1] if '--only' in sys.argv else ''
os.makedirs(OUT, exist_ok=True)

def lin(a): return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
def srgb(a): a = np.clip(a, 0, 1); return np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)

def bloom(L, H, W):
    lum = L.mean(axis=2, keepdims=True)
    hi = L * np.clip((lum - 0.55) / 0.45, 0, 1)            # only the brightest parts glow
    small = hi[::4, ::4]                                    # blur at quarter size (fast), three radii
    acc = np.zeros_like(small)
    for sig, w in ((2, 0.55), (7, 0.35), (22, 0.25)):
        acc += w * np.stack([gaussian_filter(small[..., c], sig) for c in range(3)], axis=2)
    up_ = np.asarray(Image.fromarray(np.clip(acc * 255 / 4, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32) / 255 * 4
    return up_

def flare(H, W, sx, sy, strength):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    px, py = sx * W, (1 - sy) * H
    out = np.zeros((H, W, 3), np.float32)
    # a thin horizontal streak through the Sun
    d = np.abs(yy - py); streak = np.exp(-(d / 3.0) ** 2) * np.exp(-np.abs(xx - px) / (W * 0.45))
    out += streak[..., None] * np.array([0.9, 0.85, 1.0]) * 0.5
    # ghosts along the line from the Sun through the frame centre
    cx, cy = W / 2, H / 2
    for k, rad, col in ((-0.35, 38, (0.35, 0.6, 1.0)), (-0.7, 90, (1.0, 0.6, 0.3)), (-1.1, 24, (0.6, 1.0, 0.7)), (0.45, 60, (0.7, 0.55, 1.0))):
        gx, gy = cx + (px - cx) * k, cy + (py - cy) * k
        r = np.sqrt((xx - gx) ** 2 + (yy - gy) ** 2)
        g = np.clip(1 - r / rad, 0, 1) ** 1.5 * 0.06
        out += g[..., None] * np.array(col)
    return out * strength

def grade(src, dst):
    a = np.asarray(Image.open(src).convert('RGB'), np.float32) / 255
    H, W, _ = a.shape
    L = lin(a)
    L = L + bloom(L, H, W) * 0.55
    meta = src[:-4] + '.json'
    if os.path.exists(meta):
        m = json.load(open(meta))
        if m.get('front') and -0.1 < m['x'] < 1.1 and -0.1 < m['y'] < 1.1:
            px, py = int(np.clip(m['x'], 0, 0.999) * W), int(np.clip(1 - m['y'], 0, 0.999) * H)
            vis = float(np.clip((a[max(0, py - 3):py + 4, max(0, px - 3):px + 4].mean() - 0.6) / 0.35, 0, 1))   # is the disc actually showing?
            if vis > 0: L = L + flare(H, W, m['x'], m['y'], vis)
    # grade: cool shadows, warm highlights, gentle S-curve, soft vignette
    lum = L.mean(axis=2, keepdims=True)
    L = L * (1 + np.array([0.05, 0.0, -0.06]) * np.clip(lum * 3, 0, 1)) + np.array([-0.002, 0.0, 0.006]) * (1 - np.clip(lum * 6, 0, 1))
    x = srgb(L)
    x = x + 0.10 * (x - 0.5) * (1 - np.abs(2 * x - 1))      # S-curve, strongest in the mids
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    x = x * (1 - 0.22 * np.clip(r - 0.55, 0, 1) ** 1.6)[..., None]
    Image.fromarray((np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)).save(dst)

for f in sorted(glob.glob(os.path.join(IN, '*.png'))):
    name = os.path.basename(f)
    if ONLY and ONLY not in name: continue
    dst = os.path.join(OUT, name)
    if not os.path.exists(dst): grade(f, dst)
