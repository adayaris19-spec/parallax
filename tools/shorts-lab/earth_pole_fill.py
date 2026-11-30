# Fills the Earth's face round a pole, where the satellite map's rows meet in a point, with the face's own texture from further round the disc.
#
# earth_face.py fills the northern polar night (no satellite picture there in January) with the rows just south of it, mirrored. Drawn on the
# globe, those rows all meet at the pole and showed as a pinwheel of streaks near the Earth's lower edge (the face is seen from the Moon's south
# pole, so north is at the bottom). Blurring it (earth_pole_soft.py) left a smooth patch with no detail, about 7% of the disc. Here the face round
# the pole is replaced by the face as it is a given angle further round the disc's centre: the same distance from the limb, so the same
# foreshortening, and clouds that do not meet in a point. Its level is matched to the face round the patch, and it is blended in over a soft edge.
# The cover (fourth) channel, if any, is not touched. The clouds there are not that place's own: there are none to show (the satellite sees
# nothing in the polar night).
#
# usage: python earth_pole_fill.py IN.npy OUT.npy x y [radius] [angle]
#   x, y: the pole on the face, in its pixels. radius: the patch's size (fully replaced to about two thirds of it, blended out to about 1.4
#   times; default 24). angle: how far round the disc's centre the texture is taken from, in degrees (default 40).
import sys, math, numpy as np, cv2
src, dst = sys.argv[1], sys.argv[2]; px, py = float(sys.argv[3]), float(sys.argv[4])
rad = float(sys.argv[5]) if len(sys.argv) > 5 else 24.0; ang = float(sys.argv[6]) if len(sys.argv) > 6 else 40.0
a = np.load(src).astype(np.float32); c = min(a.shape[2], 3); n_ = a.shape[0]; cx = cy = (n_ - 1) / 2.0
yy, xx = np.mgrid[0:n_, 0:a.shape[1]].astype(np.float32)
cov = a[..., 3] if a.shape[2] > 3 else (np.hypot(xx - cx, yy - cy) < n_ / 2.0 - 3.0).astype(np.float32)      # the disc (earth_face.py leaves 3 px round it)
th = math.radians(ang); M = cv2.getRotationMatrix2D((cx, cy), -ang, 1.0)      # the texture at the pole is read from the place "angle" further round (rotated about the disc's centre)
rot = cv2.warpAffine(np.ascontiguousarray(a[..., :c]), M, (a.shape[1], n_), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
d = np.hypot(xx - px, yy - py); w = np.exp(-(d / rad) ** 4)[..., None]           # flat in the middle, soft at its edge
ring = ((d > 0.9 * rad) & (d < 1.5 * rad) & (cov > 0.9))
g = np.array([a[..., k][ring].mean() / max(rot[..., k][ring].mean(), 1e-6) for k in range(c)], np.float32)      # the copied texture at the level of the face round it
out = a.copy(); out[..., :c] = np.where((cov > 0.5)[..., None], a[..., :c] * (1 - w) + rot * g * w, a[..., :c])
np.save(dst, out.astype(np.float32)); print("wrote", dst, out.shape, "level matched by", np.round(g, 3), "changed by up to %.3f" % float(np.abs(out - a).max()))
