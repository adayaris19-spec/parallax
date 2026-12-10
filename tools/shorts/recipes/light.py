# Recipe "light": shadowed ground on an agency plate lifted to the light it really gets, never pitch black.
# Ground in shadow on the Moon is lit by sunlit ground nearby (scattered light) and by Earthshine. Its texture comes from the
# plate itself: for an illumination plate with a fixed camera (NASA's year-long polar animations) every pixel's own sunlit look
# over the whole video ("albedo" map); its colour from the plate's own sunlit ground, cooled slightly for Earthshine.
# Ground that the plate never shows sunlit (permanently shadowed floors) gets the scattered light alone, smoothed from its rim.
# Spec (in a shot's "recipes" list):
#   {"kind": "light", "scatter": 0.22, "earthshine": 0.08, "radius": 0.035, "tint": [0.93, 0.97, 1.05]}
#   scatter: share of nearby sunlit brightness that reaches shadow; earthshine: floor, as a share of typical sunlit brightness;
#   radius: reach of scattered light, as a share of the frame width; floor: the darkest a shadow may be (0.08 of full scale,
#   about 20 levels: the grade takes 14 levels down to about 6, 18 to about 11).
#   "clean": "graticule" removes the thin teal latitude/longitude lines NASA's SVS polar plates carry (found in the albedo map
#   by their colour, replaced by the median of the ground around them).
import os, subprocess, json
import numpy as np, cv2

def _albedo(path, W, H, cache, span=None):
    """per-pixel brightest look over the plate (fixed camera; `span` [from, to] seconds limits it to the part where the camera is
    still), sampled at 2 frames a second; cached next to the footage"""
    if os.path.exists(cache): return cv2.cvtColor(cv2.imread(cache), cv2.COLOR_BGR2RGB)
    cut = ["-ss", f"{span[0]:.3f}", "-t", f"{span[1] - span[0]:.3f}"] if span else []
    p = subprocess.Popen(["ffmpeg", "-v", "error", *cut, "-i", path, "-an", "-vf", "fps=2,scale=in_color_matrix=bt709:in_range=tv:out_range=full,format=rgb24", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    mx = None; size = W * H * 3
    while True:
        b = p.stdout.read(size)
        if len(b) < size: break
        f = np.frombuffer(b, np.uint8).reshape(H, W, 3); mx = f.copy() if mx is None else np.maximum(mx, f)
    p.wait(); cv2.imwrite(cache, cv2.cvtColor(mx, cv2.COLOR_RGB2BGR)); return mx

class Light:
    def __init__(self, spec, path, meta, footage):
        W, H = meta["width"], meta["height"]; self.spec = spec
        key = os.path.basename(path).rsplit(".", 1)[0]; span = spec.get("albedo_span")
        self.window = spec.get("src"); self.fade = float(spec.get("fade", 1.0))   # source seconds this light applies to, and its fade
        if spec.get("fill_from") == "plate_own_shadows":
            # a moving camera: no per-pixel sunlit look to borrow. Shadow takes the scattered light and Earthshine alone, with the
            # plate's own shadow colour (neutral grey on NASA's renders); the floor keeps it above black after the grade
            a = np.full((H, W, 3), 0.5, np.float32)
        else:
            a = _albedo(path, W, H, os.path.join(footage, f"albedo_{key}" + (f"_{span[0]:g}-{span[1]:g}" if span else "") + ".png"), span).astype(np.float32) / 255
        lum = a.mean(2); lit = lum > 0.04
        ref = float(np.median(lum[lit])) if lit.any() else 0.5
        self.lum_ref = ref
        # where the plate never shows the ground sunlit (permanently shadowed floors), a flat albedo near typical, faded in from the
        # rim so there is no dark ring at the edge of the plate's own texture
        never = cv2.GaussianBlur((~lit).astype(np.float32), (0, 0), W * 0.003)
        self.alb = np.maximum(a / ref, (0.85 * never)[..., None]).astype(np.float32)
        self.small = 0.125; self.W, self.H = W, H
        self.tint = np.array(spec.get("tint", [0.93, 0.97, 1.05]), np.float32)
        self.clean = None
        if spec.get("clean") == "graticule":
            ai = (a * 255).astype(np.int16); m = ((ai[..., 2] - ai[..., 0]) > 10) & ((ai[..., 1] - ai[..., 0]) > 6)
            # the lines are straight rows, columns and rings about the pole: complete them where bright ground hid their colour
            full = np.zeros_like(m)
            for c in np.nonzero(m.sum(0) > 0.25 * H)[0]: full[:, c] = True
            for r_ in np.nonzero(m.sum(1) > 0.25 * W)[0]: full[r_, :] = True
            ys, xs = np.nonzero(m & ~cv2.dilate(full.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool))
            if len(xs):
                cx = float(np.median(np.nonzero(full.any(0))[0])) if full.any(0).any() else W / 2
                cy = float(np.median(np.nonzero(full.any(1))[0])) if full.any(1).any() else H / 2
                d = np.hypot(xs - cx, ys - cy); hist = np.bincount(d.astype(int)); yy, xx = np.mgrid[0:H, 0:W]; dd = np.hypot(xx - cx, yy - cy)
                for rad in np.nonzero(hist > 0.15 * hist.max())[0]: full |= np.abs(dd - rad) < 1.0
            self.clean = cv2.dilate((m | full).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
            # the lines also brightened the albedo map: take them out there as well
            self.keep = (~self.clean).astype(np.float32); self.keep_b = cv2.GaussianBlur(self.keep, (0, 0), 3) + 1e-6
            self.alb[self.clean] = self._fill(self.alb)[self.clean]

    def _fill(self, img):
        """each line pixel from the ground around it only (normalised convolution: the line itself never leaks into the fill)"""
        f = img.astype(np.float32) * self.keep[..., None]
        return (cv2.GaussianBlur(f, (0, 0), 3) / self.keep_b[..., None]).astype(img.dtype)

    def weight(self, t_src):
        """how much this light applies at source time t_src (1 inside its window, fading over `fade` seconds at its edges)"""
        if not self.window or t_src is None: return 1.0
        a, b = self.window; f = max(1e-6, self.fade)
        return float(min(1.0, max(0.0, (t_src - a) / f + 0.5)) * min(1.0, max(0.0, (b - t_src) / f + 0.5)))

    def source(self, fr, i):
        if self.clean is not None:
            fr = fr.copy(); fr[self.clean] = self._fill(fr)[self.clean]
        s = self.spec; f = fr.astype(np.float32) / 255; ref = self.lum_ref
        lum = f.mean(2)
        sm = cv2.resize(lum, None, fx=self.small, fy=self.small, interpolation=cv2.INTER_AREA)
        sig = s.get("radius", 0.035) * self.W * self.small
        near = cv2.GaussianBlur(sm, (0, 0), sig)                       # sunlit brightness around each point
        near = cv2.resize(near, (self.W, self.H), interpolation=cv2.INTER_LINEAR)
        irr = s.get("scatter", 0.22) * near + s.get("earthshine", 0.08) * ref
        lift = self.alb * irr[..., None] * self.tint
        # never pitch black, after the grade too: the darkest shadow sits at `floor` (share of full scale) before the grade, which
        # darkens deep shadows by a few levels (template picture.grade: contrast 1.04, gamma 0.98)
        tex = np.clip(self.alb / max(1e-6, float(np.median(self.alb))), 0.9, 1.6)      # the ground's own texture, kept in the floor (never below it)
        lift = np.maximum(lift, float(s.get("floor", 0.08)) * tex * self.tint)
        out = np.maximum(f, lift)
        return np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8)
