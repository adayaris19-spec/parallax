# Mends a cut-out figure's edge where its matte steps while the figure under it holds still.
#
# The astronaut's cut (astro_cut.py) has its backpack's top edge 5 to 7 px too low in cut frames 72 to 84 and 2 to 3 px low after them, while
# the backpack in the picture does not move (its texture moves under 0.2 px a frame). In the film the edge dropped in one frame at 23.375 s
# and rose again at 23.917 s. Here, in a box where the figure's edge lies against its shot's dark background, each column's matte is moved up
# or down so that its half-way point sits where the picture itself crosses from background to figure. The move is smoothed across columns
# and across frames, and fades out toward the box's sides.
#
# usage: python astro_mend.py CUT.npy OUT.npy x0 y0 x1 y1 [threshold] [fade]
#   CUT.npy: frames x height x width x 4 (BGR and matte, uint8), as astro_cut.py writes it. The box is in the cut's own pixels.
#   threshold: the grey level between the background (about 25) and the figure's edge (60 and up); default 45
#   fade: over how many px the move fades out toward the box's sides (default 12); small where a side is where the edge itself ends
#   extend: the edge goes on that many px past the box's right side where the picture's own crossing cannot be read (bright on both sides
#     of the matte's edge): those columns take the box's last column's move, and the box's right side does not fade (default 0)
import sys, numpy as np, cv2
src, dst = sys.argv[1], sys.argv[2]; x0, y0, x1, y1 = map(int, sys.argv[3:7]); th = float(sys.argv[7]) if len(sys.argv) > 7 else 45.0; fd = float(sys.argv[8]) if len(sys.argv) > 8 else 12.0
ext = int(sys.argv[9]) if len(sys.argv) > 9 else 0
C = np.load(src, mmap_mode="r"); n = len(C); out = np.array(C)            # a full copy: the cut is about 480 MB
def crossing(prof, level):
    """the first row (to a fraction) where a column profile rises through level; nan if it never does"""
    above = np.nonzero(prof >= level)[0]
    if len(above) == 0 or above[0] == 0: return np.nan
    k = above[0]; a, b = prof[k - 1], prof[k]; return k - 1 + (level - a) / max(b - a, 1e-6)
A = np.full((n, x1 - x0), np.nan, np.float32); R = np.full((n, x1 - x0), np.nan, np.float32)      # each column's matte edge, and the picture's own edge
for k in range(n):
    g = cv2.GaussianBlur(cv2.cvtColor(np.ascontiguousarray(C[k, y0:y1, x0:x1, :3]), cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 0.7)
    a = C[k, y0:y1, x0:x1, 3].astype(np.float32)
    for c in range(x1 - x0): A[k, c] = crossing(a[:, c], 127.5); R[k, c] = crossing(g[:, c], th)
fill = lambda M: np.where(np.isfinite(M), M, np.nanmedian(M, 0)[None])
A, R = fill(A), fill(R); off = float(np.median(A - R))                     # where the matte is right it sits this far from the picture's crossing (kept)
kk = np.arange(-4, 5); w = np.exp(-kk ** 2 / (2 * 1.5 ** 2)); w /= w.sum()
Rs = np.stack([np.convolve(np.pad(R[:, c], 4, mode="edge"), w, "valid") for c in range(R.shape[1])], 1)      # the picture's edge, its measuring noise smoothed over frames (it moves under 0.2 px a frame)
Dm = A - (Rs + off); Dm = np.stack([np.convolve(np.pad(row, 6, mode="edge"), np.ones(13) / 13.0, "valid") for row in Dm])      # how far the matte is off, smoothed across columns only: a step in time is what is mended
print("matte off the picture's edge: by over 3 px in %d frames (%s), largest %.1f px" % (int((np.abs(Dm).max(1) > 3).sum()), ",".join(str(k) for k in np.nonzero(np.abs(Dm).max(1) > 3)[0]), float(np.abs(Dm).max())))
fade = np.clip((np.minimum(np.arange(x1 - x0), np.arange(x1 - x0)[::-1] + (10 ** 6 if ext else 0)) + 1.0) / fd, 0, 1)
if ext: Dm = np.concatenate([Dm, np.repeat(Dm[:, -1:], ext, 1)], 1); fade = np.r_[fade, np.ones(ext)]; x1 += ext      # (the columns past the box take its last column's move, whole)
yy = np.arange(y1 - y0, dtype=np.float32)
for k in range(n):
    a = C[k, y0:y1, x0:x1, 3].astype(np.float32); m = np.empty_like(a)
    for c in range(x1 - x0): m[:, c] = np.interp(yy + Dm[k, c] * fade[c], yy, a[:, c])
    out[k, y0:y1, x0:x1, 3] = np.clip(np.round(m), 0, 255).astype(np.uint8)
np.save(dst, out); print("wrote", dst, out.shape)
