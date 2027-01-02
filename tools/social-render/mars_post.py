# Mars Reel post (v3, final pass Jan 2): a colour grade and subtle lens effects on the rendered frames, before assembly (captions go on after).
# Warm highlights and slightly cool shadows (kept subtle, so Mars stays Mars), a soft bloom on bright areas,
# a little chromatic aberration toward the edges, and a light vignette. No content is added or removed.
# Usage: python3 tools/social-render/mars_post.py <in dir> <out dir> [files...]   (default: every .png in <in dir>; skips done ones)
import sys, os
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
IN, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
files = sys.argv[3:] or sorted(f for f in os.listdir(IN) if f.endswith('.png'))
def grade(a):
    a = a.astype(np.float32) / 255.0
    lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    sh = np.clip(1 - lum / 0.35, 0, 1)[..., None]; hi = np.clip((lum - 0.55) / 0.45, 0, 1)[..., None]
    a = a + sh * np.array([-0.012, 0.004, 0.016]) + hi * np.array([0.03, 0.01, -0.025])   # cool shadows, warm highlights
    a = a + 0.09 * (a - 0.45) * (1 - np.abs(2 * np.clip(a, 0, 1) - 1))                  # final: a gentle S-curve (more mid-tone contrast, ends untouched)
    br = np.clip(a - 0.72, 0, None)                                                       # bloom: what is brighter than 0.72, blurred, added back
    a = a + 0.35 * np.stack([gaussian_filter(br[..., c], 18) for c in range(3)], -1)
    a = a + 0.12 * np.stack([gaussian_filter(br[..., c], 60) for c in range(3)], -1) * np.array([1.0, 0.7, 0.45])   # final: a wide warm halo (halation)
    h, w = lum.shape; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); cy, cx = (h - 1) / 2, (w - 1) / 2
    r2 = ((yy - cy) ** 2 + (xx - cx) ** 2) / (cy ** 2 + cx ** 2)
    out = np.empty_like(a)
    for c, k in ((0, 1.0012), (1, 1.0), (2, 0.9988)):                                     # chromatic aberration: red out, blue in (about 1 px at the corners)
        s_ = 1 + (k - 1) * r2
        out[..., c] = map_coordinates(a[..., c], [cy + (yy - cy) * s_, cx + (xx - cx) * s_], order=1, mode='nearest') if k != 1.0 else a[..., c]
    out *= (1 - 0.18 * r2 ** 1.5)[..., None]                                              # light vignette
    return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)
for f in files:
    o = os.path.join(OUT, os.path.basename(f))
    if os.path.exists(o): continue
    Image.fromarray(grade(np.asarray(Image.open(os.path.join(IN, f)).convert('RGB')))).save(o)
