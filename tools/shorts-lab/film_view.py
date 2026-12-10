# Quick look at a scene-linear frame: exposure set from a bright percentile of the picture, a plain film curve. For checking only.
# usage: python film_view.py IN.exr OUT.png [EV offset] [percentile]
import os, sys, numpy as np
os.environ["OPENCV_IO_ENABLE_OPENEXR"] = "1"
import cv2
import OpenEXR, Imath
def read_exr(path):
    f = OpenEXR.InputFile(path); dw = f.header()["dataWindow"]; W, H = dw.max.x - dw.min.x + 1, dw.max.y - dw.min.y + 1; pt = Imath.PixelType(Imath.PixelType.FLOAT)
    return np.stack([np.frombuffer(f.channel(c, pt), np.float32).reshape(H, W) for c in ("B", "G", "R")], -1).copy()
a = read_exr(sys.argv[1]); ev = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0; pc = float(sys.argv[4]) if len(sys.argv) > 4 else 99.0
lum = a.mean(2); ref = np.percentile(lum[lum > 0] if (lum > 0).any() else lum, pc); x = a / max(ref, 1e-9) * 0.8 * 2 ** ev
y = x / (1 + x * 0.25) * 1.25; y = np.clip(y, 0, 1) ** (1 / 2.2)
cv2.imwrite(sys.argv[2], (y * 255 + 0.5).astype(np.uint8)); print("ref", ref)
