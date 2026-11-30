# Fills holes in a cut-out figure's matte where the picture itself is plainly the figure.
#
# The astronaut's cut (astro_cut.py) loses the foot of the lamp bracket on his backpack from cut frame 72 on: a few pixels of the backpack's
# top line, where it meets the bracket, get a matte of 0 to 60 while the picture there is the line itself (grey 93 to 115 against the shot's
# dark background, about 45). In the film a dark notch opened between the backpack and the bracket in one frame at 23.375 s. Here, in a box,
# the matte is raised to what the picture's brightness says: none at "lo" and under, whole at "hi" and over. A matte already higher is kept.
#
# usage: python astro_matte_fill.py CUT.npy OUT.npy x0 y0 x1 y1 [lo] [hi]
#   CUT.npy: frames x height x width x 4 (BGR and matte, uint8), as astro_cut.py writes it. The box is in the cut's own pixels.
#   lo, hi: grey levels for no figure and whole figure (default 60 and 90). The box must hold only the figure and its dark background.
import sys, numpy as np, cv2
src, dst = sys.argv[1], sys.argv[2]; x0, y0, x1, y1 = map(int, sys.argv[3:7]); lo = float(sys.argv[7]) if len(sys.argv) > 7 else 60.0; hi = float(sys.argv[8]) if len(sys.argv) > 8 else 90.0
C = np.load(src, mmap_mode="r"); out = np.array(C); ch = 0
for k in range(len(C)):
    g = cv2.GaussianBlur(cv2.cvtColor(np.ascontiguousarray(C[k, y0:y1, x0:x1, :3]), cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 0.6)
    a = C[k, y0:y1, x0:x1, 3].astype(np.float32); want = 255.0 * np.clip((g - lo) / (hi - lo), 0, 1); new = np.maximum(a, want)
    ch = max(ch, float((new - a).max())); out[k, y0:y1, x0:x1, 3] = np.round(new).astype(np.uint8)
np.save(dst, out); print("wrote", dst, out.shape, "matte raised by up to %.0f" % ch)
