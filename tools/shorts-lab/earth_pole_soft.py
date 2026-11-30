# Softens the Earth's face round a pole, where the satellite map's rows meet in a point.
#
# earth_face.py fills the northern polar night (no satellite picture there in January) with the rows just south of it, mirrored. Drawn
# on the globe, those rows all meet at the pole and showed as a pinwheel of streaks near the Earth's lower edge (the face is seen from
# the Moon's south pole, so north is at the bottom). Real clouds do not converge on a point: round it the face is blurred, the more the
# nearer the pole, and left as it was further out. The cover (fourth) channel, if any, is not touched.
#
# usage: python earth_pole_soft.py IN.npy OUT.npy x y [radius] [sigma]
#   x, y: the pole on the face, in its pixels (measured on the face: where the streaks meet). radius: how far the softening reaches
#   (it falls off as a Gaussian of this width; default 14). sigma: the blur at the pole itself (default 2.5).
import sys, numpy as np, cv2
src, dst = sys.argv[1], sys.argv[2]; px, py = float(sys.argv[3]), float(sys.argv[4])
rad = float(sys.argv[5]) if len(sys.argv) > 5 else 14.0; sig = float(sys.argv[6]) if len(sys.argv) > 6 else 2.5
a = np.load(src).astype(np.float32); c = min(a.shape[2], 3)
yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]].astype(np.float32); w = np.exp(-(np.hypot(xx - px, yy - py) / rad) ** 2)[..., None]
n_ = a.shape[0]; cov = a[..., 3] if a.shape[2] > 3 else (np.hypot(xx - (n_ - 1) / 2.0, yy - (n_ - 1) / 2.0) < n_ / 2.0 - 3.0).astype(np.float32)      # the disc (earth_face.py leaves 3 px round it)
bc = cv2.GaussianBlur(cov, (0, 0), sig); b = cv2.GaussianBlur(a[..., :c] * cov[..., None], (0, 0), sig) / np.maximum(bc, 1e-3)[..., None]      # blurred with its cover, so the black outside the disc does not bleed in
out = a.copy(); out[..., :c] = np.where((cov > 0.5)[..., None], a[..., :c] * (1 - w) + b * w, a[..., :c])
np.save(dst, out.astype(np.float32)); print("wrote", dst, out.shape, "changed by up to %.3f" % float(np.abs(out - a).max()))
