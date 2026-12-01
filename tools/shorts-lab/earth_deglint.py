# Takes the sun-glint stripes out of a GIBS VIIRS daily true-colour mosaic before earth_face.py projects it.
# Each orbit's swath carries a light grey stripe of sun glint over the ocean at the latitudes under the Sun (in January about 0 to 45 degrees
# south): a row of stripes about 4 degrees wide, leaning a few degrees from north-south. Seen from the Moon the Earth shows at most one glint
# point, so on the Earth's face they were faint straight streaks across the clouds (render 36, 12 s).
# The glint is light added to everything under it. It is measured on open water only (darker than 150, no redder than blue: land is left alone):
# the floor of the water's level a few pixels across against the floor beyond a stripe's width, kept only where it holds along a stripe for
# many rows (a patch of water between clouds does not), and taken off. Repeated, each pass takes off most of what the last left.
# usage: python earth_deglint.py IN.jpg OUT.png [PASSES=4] [LEAN=0.09 px of x per row]
import sys, numpy as np, cv2
from scipy.ndimage import gaussian_filter

def deglint(im, lean=0.09):
    H, W = im.shape[:2]; B, R = im[..., 0], im[..., 2]; g = im.mean(2)
    lat = 90.0 - (np.arange(H) + 0.5) * 180.0 / H; band = np.clip((lat + 50.0) / 8.0, 0, 1) * np.clip((5.0 - lat) / 8.0, 0, 1)
    ocean = ((g < 150) & (B >= R - 4) & (B > 8)).astype(np.float32)
    def mfilt(a, w, sx, sy): return gaussian_filter(a * w, (sy, sx), mode=("nearest", "wrap")) / np.maximum(gaussian_filter(w, (sy, sx), mode=("nearest", "wrap")), 1e-3)
    lo = ocean * (g <= mfilt(g, ocean, 6, 4) + 2.0)                       # the darker half of the water
    near = mfilt(g, lo, 3.5, 3.0); wide = mfilt(g, lo, 30.0, 3.0); cov = gaussian_filter(lo, (3.0, 3.5), mode=("nearest", "wrap"))
    ex = np.clip(near - wide, 0, None) * np.clip(cov / 0.15, 0, 1)
    L = 61; k = np.zeros((L, 9), np.float32)                              # along the stripes' lean
    for t in range(L):
        x = int(round(4 + (t - L // 2) * lean))
        if 0 <= x < 9: k[t, x] = 1.0
    k /= k.sum(); exs = cv2.filter2D(ex, -1, k, borderType=cv2.BORDER_REPLICATE)
    exs = gaussian_filter(np.minimum(exs, ex * 1.5 + 2.0), (2.0, 1.5)) * band[:, None]
    return np.clip(im - exs[..., None] * np.array([1.0, 0.98, 0.95], np.float32)[None, None], 0, 255), float(exs.max())

if __name__ == "__main__":
    im = cv2.imread(sys.argv[1]).astype(np.float32); passes = int(sys.argv[3]) if len(sys.argv) > 3 else 4; lean = float(sys.argv[4]) if len(sys.argv) > 4 else 0.09
    for p in range(passes):
        im, mx = deglint(im, lean); im = np.floor(im)                         # (each pass reads what the last wrote, as an 8-bit picture)
        print("pass %d: largest change %.1f levels" % (p + 1, mx))
    cv2.imwrite(sys.argv[2], im.astype(np.uint8))
