# Bloom + grade for the rockets Reel frames (the pip bpy compositor needs a GPU, so this runs on the PNGs instead).
# Bloom: the bright parts (plume, sun, streak, lights) are blurred at two sizes and added back. Grade: a gentle S-curve,
# warm highlights, slightly teal shadows and a soft vignette; then a slight lens colour fringe at the edges and fine film grain.
# Same look on stills and on every frame.
# Usage: python3 rockets_post.py <in dir> <out dir> [--only still]   (skips frames already done, so it can resume)
import sys, os, glob
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom, map_coordinates
import zlib

def post(a, seed=0):
    a = a.astype(np.float32) / 255.0
    a = fringe(a)
    lin = a ** 2.2
    lum = lin @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    hi = lin * (np.clip((lum - 0.55) / 0.45, 0, 1) ** 1.5)[..., None]
    small = hi[::4, ::4]
    b1 = np.stack([gaussian_filter(small[..., c], 6) for c in range(3)], -1)
    b2 = np.stack([gaussian_filter(small[..., c], 28) for c in range(3)], -1)
    bloom = zoom(0.55 * b1 + 0.45 * b2, (a.shape[0] / small.shape[0], a.shape[1] / small.shape[1], 1), order=1)[:a.shape[0], :a.shape[1]]
    lin = lin + bloom * np.array([1.0, 0.8, 0.6], np.float32) * 0.9
    x = np.clip(lin, 0, None) ** (1 / 2.2)
    x = np.clip(x, 0, 1)
    x = x + 0.06 * (x - 0.5) * (1 - np.abs(2 * x - 1))                   # a gentle S-curve
    l = x.mean(-1, keepdims=True)
    x = x + (l ** 2) * np.array([0.03, 0.012, -0.03], np.float32) + ((1 - l) ** 3) * np.array([-0.012, 0.004, 0.018], np.float32)
    h, w = x.shape[:2]; yy, xx = np.mgrid[0:h, 0:w]
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    x = x * (1 - 0.22 * np.clip((r - 0.55) / 0.75, 0, 1) ** 2)[..., None]
    g = np.random.default_rng(seed).normal(0, 1, (h // 2, w // 2)).astype(np.float32)      # fine film grain, strongest in the midtones
    g = zoom(gaussian_filter(g, 0.6), 2, order=1)[:h, :w]
    x = x + (0.014 * g * (1 - np.abs(2 * l[..., 0] - 1)) ** 0.5)[..., None]
    return (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)

def fringe(a, k=0.0012):
    """A slight lens colour fringe toward the frame edges: red scaled out, blue in, by k at the corners."""
    h, w = a.shape[:2]; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); cy, cx = (h - 1) / 2, (w - 1) / 2
    out = a.copy()
    for c, s_ in ((0, 1 + k), (2, 1 - k)):
        out[..., c] = map_coordinates(a[..., c], [cy + (yy - cy) / s_, cx + (xx - cx) / s_], order=1, mode='nearest')
    return out

if __name__ == '__main__':
    ind, outd = sys.argv[1], sys.argv[2]; os.makedirs(outd, exist_ok=True)
    pat = 'still_*.png' if '--only' in sys.argv else 'f*.png'
    for f in sorted(glob.glob(os.path.join(ind, pat))):
        o = os.path.join(outd, os.path.basename(f))
        if os.path.exists(o) and os.path.getmtime(o) >= os.path.getmtime(f): continue
        Image.fromarray(post(np.asarray(Image.open(f).convert('RGB')), zlib.crc32(os.path.basename(f).encode()))).save(o)
