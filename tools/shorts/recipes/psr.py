# Recipe "psr": the ground the Sun never reached, lit up softly on a fixed-camera NASA illumination plate (SVS 4770's top-down
# view of the south pole, a year of 2024 sunlight computed from LRO's LOLA terrain). The regions come from the plate itself: every
# pixel's brightest look over the year (the same map `light` uses), and the pixels never lit in that year. So they sit exactly on
# the picture, with no registration step. Not ice: the places cold and dark enough for ice to last.
# Spec: {"kind": "psr", "albedo_span": [38.0, 168.7], "src": [38.2, 41.0], "fade": 0.6, "colour": [0.86, 0.92, 1.0], "strength": 0.55}
#   src: the source seconds during which the regions show (fading in and out over `fade` seconds); outside it nothing changes.
import os
import numpy as np, cv2
from .light import _albedo


class PSR:
    def __init__(self, spec, path, meta, footage):
        W, H = meta["width"], meta["height"]; span = spec.get("albedo_span"); key = os.path.basename(path).rsplit(".", 1)[0]
        a = _albedo(path, W, H, os.path.join(footage, f"albedo_{key}" + (f"_{span[0]:g}-{span[1]:g}" if span else "") + ".png"), span).astype(np.float32) / 255
        never = (a.mean(2) < 0.04).astype(np.uint8)
        never = cv2.morphologyEx(never, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))           # specks out
        self.mask = cv2.GaussianBlur(never.astype(np.float32), (0, 0), max(1.0, W / 1200))      # soft edge
        self.share = float(never.mean()); self.spec = spec; self.window = None
        self.col = np.array(spec.get("colour", [0.86, 0.92, 1.0]), np.float32)
        print(f"[psr] never lit over the span: {self.share * 100:.1f}% of the plate", flush=True)

    def strength(self, t_src):
        if t_src is None: return 0.0
        a, b = self.spec["src"]; f = max(1e-6, float(self.spec.get("fade", 0.6)))
        return float(min(1.0, max(0.0, (t_src - a) / f)) * min(1.0, max(0.0, (b - t_src) / f)))

    def source(self, fr, i, t_src=None):
        k = self.strength(t_src) * float(self.spec.get("strength", 0.55))
        if k <= 0: return fr
        f = fr.astype(np.float32) / 255; m = (self.mask * k)[..., None]
        out = f * (1 - m) + self.col * m * 0.9 + f * m * 0.1
        return np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8)
