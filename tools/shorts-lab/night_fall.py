# Night falling on one place, and day coming back, on a real moving shot of that place in sunlight.
#
# What it does to each frame of the source shot:
#   - a shadow edge travels across the ground. The edge is a straight line on the ground, so in the picture it turns about its
#     vanishing point (VP); it starts on the shadow the source shot already has. Ground inside the shadow takes the colour the
#     source's own shadows have (measured: 0.217, 0.228, 0.296 of the sunlit ground), so the new dark matches the old.
#   - the sky, and anything already as dark as a shadow, is left alone.
#   - lamps switch on at places picked on the real objects in one reference frame and followed through the shot. A lamp shows the
#     ground around it as the source shot has it (so the detail is real), tinted with the lamp's colour.
#   - once the ground is dark, the stars a camera would then record come up in the sky: real stars from a catalogue ("stars").
#     A planet's disc in the sky hides them, its dark side included ("discs").
#   - small lights that could really be there: beacons that blink on masts, a spacecraft crossing the sky, a lander's engine ("movers").
# Modelled by us: the moving shadow, how dark the night gets, every lamp and light, where the stars sit. The place, the objects and
# the camera move are the source's.
#
# The picture worked on can be wider than a phone frame ("size"). With "path" the output is a 1080x1920 frame travelling across it
# like a camera, pixel for pixel, eased and blurred along the move as a film shutter would; only the part in view is computed.
# "order": "pingpong" runs the source forwards, then backwards, and so on, so one take can last longer than the source.
# The camera can also tilt up past the top of the source ("sky_ext" rows of sky are made above it: the sky's own tone, the
# stars, NASA's Milky Way map), a planet can be redrawn with the phase the Sun's place in the picture gives it ("earth"), a
# foreground shot with a black sky can be stood in front of the view ("overlay"), and everything ends in one shared pass of
# softness, grain and lens fall-off so nothing looks laid on top.
# The source frames can be cleaned first (fuse_frames.py: each rebuilt from itself and its neighbours; point FRAME_CACHE_DIR at
# the cleaned copy). Their own fine detail can then be drawn more firmly ("clarity") and the source's coloured lens rims taken
# off the grey ground ("chroma_soft").
#
# usage: python night_fall.py SOURCE.mp4 SPEC.json OUT.mp4 [frame numbers to write as stills instead, e.g. 0,60,120]
#   PART=a,b        render output frames a to b-1 only (several runs side by side, joined afterwards)
#   PREPARE=1       decode the source and follow the lamps, then stop (do this once before runs side by side)
#   FRAME_CACHE_DIR where the decoded source frames and the lamp tracks are kept between runs (default /tmp)
import os, sys, json, math, gzip, csv, hashlib, subprocess, numpy as np, cv2
src, spec, out = sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3]; stills = [int(v) for v in sys.argv[4].split(",")] if len(sys.argv) > 4 else None
HERE = os.path.dirname(os.path.abspath(sys.argv[2]))
W, H = spec.get("size", [1080, 1920]); FPS = 24; OW = 1080; x0, y0 = spec["window"]; f0, f1, REF = spec["source_frames"][0], spec["source_frames"][1], spec["ref_frame"]; order = spec.get("order", "forward")
CD = os.environ.get("FRAME_CACHE_DIR", "/tmp"); cache = os.path.join(CD, f"nf_{os.path.basename(src)}_{x0}_{y0}_{W}x{H}_{f0}_{f1}.raw")
if not os.path.exists(cache):                                            # the source frames are decoded once and shared by every run
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", src, "-vf", f"select=between(n\\,{f0}\\,{f1}),crop={W}:{H}:{x0}:{y0}", "-vsync", "0", "-f", "rawvideo", "-pix_fmt", "bgr24", cache + ".part"], check=True); os.replace(cache + ".part", cache)
F = np.memmap(cache, np.uint8, "r").reshape(-1, H, W, 3); n = len(F); print("source frames", n, "size", W, H, flush=True)
class MedianRepair:
    """"repair_median": each frame in "repair_frames" (NASA's keyframes, where its file breaks) is, pixel by pixel, the middle of itself and its two neighbours, each lined up on it by the
    motion measured between them. A keyframe holds more than the frames round it: its poles' and panels' thin light lines were brighter and its pebbles darker by up to 16 levels, and
    below the far crest the repair took only what the break dimmed, so the masts flashed sharper for one frame (0.46 and 1.79 s; 13.7 levels at the 95th percentile against the neighbours'
    blend there, 2 to 3 for the frames round it). The middle of three drops the keyframe's own outliers and keeps it where the motion measured is wrong (the two neighbours then disagree)"""
    def __init__(s, base, rep):
        s.b = base; s.rep = set(int(v) for v in rep); s.c = {}; s.shape = base.shape; s.dtype = base.dtype
    def __len__(s): return len(s.b)
    def frame(s, i):
        i = int(i)
        if i not in s.rep or not (0 < i < len(s.b) - 1): return s.b[i]
        if i not in s.c:
            a_ = np.ascontiguousarray(s.b[i]); g_ = cv2.cvtColor(a_, cv2.COLOR_BGR2GRAY); gy_, gx_ = np.mgrid[0:a_.shape[0], 0:a_.shape[1]].astype(np.float32); st_ = [a_]
            for k_ in (i - 1, i + 1):
                b_ = np.ascontiguousarray(s.b[k_]); fl_ = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(g_, cv2.cvtColor(b_, cv2.COLOR_BGR2GRAY), None)
                st_.append(cv2.remap(b_, gx_ + fl_[..., 0], gy_ + fl_[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE))
            if len(s.c) >= 6: s.c.pop(next(iter(s.c)))
            s.c[i] = np.median(np.stack(st_, 0), 0).astype(np.uint8)
        return s.c[i]
    def __getitem__(s, key):
        if isinstance(key, tuple): return s.frame(key[0])[key[1:]]
        return s.frame(key)
if spec.get("repair_median"): F = MedianRepair(F, list(spec.get("repair_frames", [])) + (list(spec["repair_median"]) if isinstance(spec["repair_median"], list) else []) + ([k_ for k_ in range(n) if k_ % int(spec["repair_median_every"][0]) == int(spec["repair_median_every"][1])] if spec.get("repair_median_every") else []))      # (a list: these frames too; "repair_median_every" [n, k]: and every n-th frame from k. NASA's file stores one frame in four (its P frames) more sharply than the three between, its keyframes most: frames 115, 127 and 131 still flashed on the masts, 10 to 12% more fine detail than the frames either side, 0.125 to 0.79 s)
def grey(i): return cv2.cvtColor(np.ascontiguousarray(F[i]), cv2.COLOR_BGR2GRAY)

# ---------- follow the lamp places and a few far points through the shot, both ways from the frame each was picked in
L = spec["lamps"]; nl = len(L); far0 = spec.get("far_points", []); pts0 = []
for l in L: pts0 += [l["at"], l.get("ground", l["at"])]
P0 = np.array(pts0 + far0, np.float32).reshape(-1, 2); refs = np.array([l.get("ref", REF) for l in L for _ in (0, 1)] + [REF] * len(far0)); r = REF - f0
tfile = cache + ".track_" + hashlib.md5((P0.tobytes() + refs.tobytes())).hexdigest()[:10] + ".npy"
if os.path.exists(tfile): T = np.load(tfile)
else:
    T = np.zeros((n, len(P0), 2), np.float32); lk = dict(winSize=(41, 41), maxLevel=4, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 40, 0.01))
    for rf in np.unique(refs):
        idx = np.nonzero(refs == rf)[0]; r_ = int(rf) - f0; T[r_, idx] = P0[idx]
        for rng in (range(r_ + 1, n), range(r_ - 1, -1, -1)):
            gp = grey(r_); p = P0[idx].reshape(-1, 1, 2).copy()
            for i in rng:
                gi = grey(i); q, st, _ = cv2.calcOpticalFlowPyrLK(gp, gi, p, None, **lk); d = (q - p)[:, 0]; med = np.median(d[st[:, 0] == 1], 0) if st.any() else np.zeros(2)
                bad = (st[:, 0] == 0) | (np.linalg.norm(d - med, axis=1) > 6.0); q[bad, 0] = p[bad, 0] + med          # a point that slips is carried along with the rest
                T[i, idx] = q[:, 0]; p = q; gp = gi
    np.save(tfile, T)
far = T[:, 2 * nl:]
if spec.get("vp_track"):                                                 # the same shadow in every framing of one take: the point's place in each source frame, in the source's own pixels (written with WRITE_TRACK)
    tr = json.load(open(os.path.join(HERE, spec["vp_track"]))); vp = np.array([tr["vp"][str(f)] for f in range(f0, f1 + 1)], np.float32) - np.array([x0, y0], np.float32)[None]
else: vp = np.array(spec["vp"], np.float32)[None] + np.median(far - far[r][None], 1)      # the vanishing point moves as the far ground does
if os.environ.get("WRITE_TRACK"): json.dump({"source": os.path.basename(src), "vp": {str(f0 + i): [round(float(vp[i, 0] + x0), 2), round(float(vp[i, 1] + y0), 2)] for i in range(n)}}, open(os.environ["WRITE_TRACK"], "w")); print("wrote track", os.environ["WRITE_TRACK"]); sys.exit()
if spec.get("track_repair"):                                              # "track_repair": at the frames NASA's file breaks (repair_frames) the tracks were measured on the broken frame, and stood off: the base's by 0.4 px at frame 91
    for i_ in spec.get("repair_frames", []):                                # (the ridge's texture and the lamps, placed by it, twitched for that frame at 9.38 s), 0.15 to 0.25 px at the others. There they are put halfway between their neighbours
        if 0 < i_ < n - 1: vp[i_] = 0.5 * (vp[i_ - 1] + vp[i_ + 1]); T[i_] = 0.5 * (T[i_ - 1] + T[i_ + 1])      # (the frame shown there is made halfway between them, and matches NASA's own frame to 0.07 px)
if spec.get("vp_steady"):                                                 # "vp_steady" (frames): the base point's track is smoothed over that many frames. It alternated by 0.1 to 0.15 px from one frame to the next (its steps went -0.41, -0.27,
    sg_ = float(spec["vp_steady"]); k_ = int(3 * sg_); w_ = np.exp(-np.arange(-k_, k_ + 1) ** 2 / (2 * sg_ * sg_)); w_ /= w_.sum()      # -0.34, -0.27 px at 2.2 to 2.8 s) where NASA's plain and the lamps move evenly, and everything placed by it (the ridge's band, the night's texture on the plain) juddered with it
    b_ = np.vstack([2 * vp[0] - vp[k_:0:-1], vp, 2 * vp[-1] - vp[-2:-k_ - 2:-1]]); vp = np.stack([np.convolve(b_[:, c_], w_, "valid") for c_ in range(2)], 1).astype(np.float32)
spread = lambda a: np.linalg.norm(a - a.mean(0), axis=1).mean(); scale = np.array([spread(T[i, :2 * nl]) for i in range(n)]) / spread(T[r, :2 * nl])
print("lamp places moved up to %.0f px; scale %.2f to %.2f; vanishing point from" % (np.abs(T - T[r][None]).max(), scale.min(), scale.max()), vp[0].round(0), "to", vp[-1].round(0), flush=True)
REPAIR = {}                                                               # "repair_frames": decoded frames whose far ground is taken from the frame before, moved onto its place. In NASA's file thin lit ridge lines break up for single frames, every 16th or 32nd
RROWS = spec.get("repair_rows", [900, 1050])                              # only down to these rows (all, none): the near ground moves differently from the far ground between frames, so it is left as it is
for i_ in spec.get("repair_frames", []):
    A_, _ = cv2.estimateAffinePartial2D(T[i_ - 1].reshape(-1, 1, 2), T[i_].reshape(-1, 1, 2), method=cv2.RANSAC, ransacReprojThreshold=1.0); REPAIR[i_] = A_
def src(i, ya, yb, xa, xb):
    """a piece of source frame i"""
    own = np.ascontiguousarray(F[i][ya:yb, xa:xb])
    def dip_(o_):                                                           # "dip_fill" {rows, from, dim}: on these source rows (the far crest), a pixel darker than both its neighbours, each moved half way along the measured motion,
        df_ = spec.get("dip_fill")                                          # by over "dim" levels where both are brighter than "from", is raised toward the dimmer of the two (never past what both show). NASA's file dims
        if not df_ or i in REPAIR or not (0 < i < n - 1): return o_          # the crest's thin lit lines in single frames beyond the ones listed as broken: at 19.0 and 19.5 s (its frame 7) pieces of the line dropped
        r0_, r1_ = max(ya, int(df_["rows"][0])), min(yb, int(df_["rows"][1]))      # 20 to 30% for one frame, and in the pans single short pieces dimmed by 40 levels and more (360 such in the whole film)
        if r1_ - r0_ < 8: return o_
        pa_, pb_, qa_, qb_ = max(r0_ - 6, 0), min(r1_ + 6, H), max(xa - 6, 0), min(xb + 6, W)
        A9_, B9_ = np.ascontiguousarray(F[i - 1][pa_:pb_, qa_:qb_]), np.ascontiguousarray(F[i + 1][pa_:pb_, qa_:qb_])
        fl9_ = cv2.GaussianBlur(cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(cv2.cvtColor(A9_, cv2.COLOR_BGR2GRAY), cv2.cvtColor(B9_, cv2.COLOR_BGR2GRAY), None), (0, 0), float(df_.get("sigma", 4.0)))
        gy9_, gx9_ = np.mgrid[0:pb_ - pa_, 0:qb_ - qa_].astype(np.float32); sl9_ = (slice(r0_ - pa_, r1_ - pa_), slice(xa - qa_, xa - qa_ + (xb - xa)))
        a9_ = cv2.remap(A9_, gx9_ - 0.5 * fl9_[..., 0], gy9_ - 0.5 * fl9_[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)[sl9_]
        b9_ = cv2.remap(B9_, gx9_ + 0.5 * fl9_[..., 0], gy9_ + 0.5 * fl9_[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)[sl9_]
        la9_, lb9_ = a9_.mean(2), b9_.mean(2); nr9_ = np.where((la9_ < lb9_)[..., None], a9_, b9_); ln9_ = np.minimum(la9_, lb9_)
        ow9_ = o_[r0_ - ya:r1_ - ya].astype(np.float32); dm9_ = float(df_["dim"])
        w9_ = np.clip((ln9_ - ow9_.mean(2) - dm9_) / dm9_, 0, 1) * np.clip((ln9_ - float(df_["from"])) / 30.0, 0, 1)
        o_ = o_.copy(); o_[r0_ - ya:r1_ - ya] = np.clip(np.round(ow9_ + (nr9_ - ow9_) * w9_[..., None]), 0, 255).astype(np.uint8); return o_
    if spec.get("repair_dim") and i in spec["repair_dim"]["frames"] and i not in REPAIR and 0 < i < n - 1 and "turn_flow" in globals():      # "repair_dim" {frames, from, dim}: in these frames only what the break dimmed is taken from the neighbours (made as for "repair_flow"):
        rd_ = spec["repair_dim"]; pa, pb, qa, qb = max(ya - 6, 0), min(yb + 6, H), max(xa - 6, 0), min(xb + 6, W); fl_ = np.asarray(turn_flow(i - 1, i + 1)[pa:pb, qa:qb], np.float32)      # where they make a pixel brighter
        gy_, gx_ = np.mgrid[pa:pb, qa:qb].astype(np.float32)      # than "from" and the frame has it darker by over "dim" levels. Short pieces of the crest's lit line went dark for one frame (80 to 128 levels: 0.125, 1.46, 2.46, 19, 19.5, 22.4, 23.4 s)
        a_ = cv2.remap(np.ascontiguousarray(F[i - 1]), gx_ - 0.5 * fl_[..., 0], gy_ - 0.5 * fl_[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
        b_ = cv2.remap(np.ascontiguousarray(F[i + 1]), gx_ + 0.5 * fl_[..., 0], gy_ + 0.5 * fl_[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
        far_ = np.maximum(a_, b_)[ya - pa:ya - pa + (yb - ya), xa - qa:xa - qa + (xb - xa)]; ow_ = own.astype(np.float32); lm_ = far_.mean(2); dd_ = lm_ - ow_.mean(2)      # (the brighter of the two: their mean, half a px apart, gave back only half of a 1 px line)
        wd_ = np.clip((dd_ - float(rd_["dim"])) / float(rd_["dim"]), 0, 1) * np.clip((lm_ - float(rd_["from"])) / 30.0, 0, 1); wd_ = cv2.GaussianBlur(cv2.dilate(wd_, np.ones((3, 3), np.uint8)), (0, 0), 0.7)      # (widened a px before softening: softened alone, a 1 px line kept only half its weight)
        return dip_(np.clip(np.round(ow_ + (far_ - ow_) * wd_[..., None]), 0, 255).astype(np.uint8))
    if i not in REPAIR or (ya >= RROWS[1] and not spec.get("repair_near")): return dip_(own)
    if spec.get("repair_flow") and 0 < i < n - 1 and "turn_flow" in globals():      # "repair_flow": the broken frame is made from both its neighbours, each moved half way along the measured motion between them, pixel by pixel.
        pa, pb, qa, qb = max(ya - 6, 0), min(yb + 6, H), max(xa - 6, 0), min(xb + 6, W); fl_ = np.asarray(turn_flow(i - 1, i + 1)[pa:pb, qa:qb], np.float32)      # Taken from the frame before alone, moved as the base's lamps move, the ridge's lower rows stood 0.5 to 0.7 px off for that one frame
        gy_, gx_ = np.mgrid[pa:pb, qa:qb].astype(np.float32)      # (a twitch of the ridge at 9.38 and 18.12 s), and the frame before's own small wobble was carried into it
        rfi_ = cv2.INTER_LANCZOS4 if spec.get("repair_interp") == "lanczos4" else cv2.INTER_CUBIC      # "repair_interp": the neighbours read with Lanczos: with cubic, half a pixel off, the crest's thin lines lost a fifth of their fine detail in the rebuilt frame
        a_ = cv2.remap(np.ascontiguousarray(F[i - 1]), gx_ - 0.5 * fl_[..., 0], gy_ - 0.5 * fl_[..., 1], rfi_, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
        b_ = cv2.remap(np.ascontiguousarray(F[i + 1]), gx_ + 0.5 * fl_[..., 0], gy_ + 0.5 * fl_[..., 1], rfi_, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
        far_ = (0.5 * (a_ + b_))[ya - pa:ya - pa + (yb - ya), xa - qa:xa - qa + (xb - xa)]
        w_ = np.clip((RROWS[1] - np.arange(ya, yb, dtype=np.float32)) / (RROWS[1] - RROWS[0]), 0, 1)[:, None, None]; out_ = far_ * w_ + own * (1 - w_)
        if spec.get("repair_near"):                                         # "repair_near" [from level, dim]: below those rows only what the break dimmed is taken from its neighbours: where they make a pixel brighter than "from" and the frame has it
            rn_ = spec["repair_near"]; ow_ = own.astype(np.float32); lm_ = far_.mean(2); dd_ = lm_ - ow_.mean(2)      # darker by over "dim" levels. Its thin lit lines dim there too (by 16 levels on average): the near rock's lit rim dropped 12 levels for one frame (0.46 and 1.79 s)
            wd_ = np.clip((dd_ - float(rn_[1])) / float(rn_[1]), 0, 1) * np.clip((lm_ - float(rn_[0])) / 30.0, 0, 1); wd_ = cv2.GaussianBlur(wd_, (0, 0), 1.0) * (1 - w_[..., 0]); out_ = out_ + (far_ - ow_) * wd_[..., None]
        return np.clip(np.round(out_), 0, 255).astype(np.uint8)
    pa, pb, qa, qb = max(ya - 6, 0), min(yb + 6, H), max(xa - 6, 0), min(xb + 6, W); A_ = REPAIR[i].copy(); A_[:, 2] += A_[:, :2] @ [qa, pa] - [xa, ya]
    far_ = cv2.warpAffine(np.ascontiguousarray(F[i - 1][pa:pb, qa:qb]), A_, (xb - xa, yb - ya), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    if spec.get("repair_ridge_rows") and SKYTR is not None and ya < spec["repair_ridge_rows"][1]:      # "repair_ridge_rows": the ridge above these rows is moved as the crest moves (followed through the source), not as the base's lamps do: moved as the lamps, the crest
        d_ = SKYTR[i] - SKYTR[i - 1]; A2_ = np.float32([[1, 0, d_[0] + qa - xa], [0, 1, d_[1] + pa - ya]])      # stood 0.9 px off for the one repaired frame and bobbed (18.125 s)
        f2_ = cv2.warpAffine(np.ascontiguousarray(F[i - 1][pa:pb, qa:qb]), A2_, (xb - xa, yb - ya), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); rr0_, rr1_ = spec["repair_ridge_rows"]
        w2_ = np.clip((rr1_ - np.arange(ya, yb, dtype=np.float32)) / float(rr1_ - rr0_), 0, 1)[:, None, None]; far_ = (f2_.astype(np.float32) * w2_ + far_.astype(np.float32) * (1 - w2_)).astype(np.uint8)
    w_ = np.clip((RROWS[1] - np.arange(ya, yb, dtype=np.float32)) / (RROWS[1] - RROWS[0]), 0, 1)[:, None, None]; return np.clip(far_ * w_ + own * (1 - w_), 0, 255).astype(np.uint8)

# ---------- the timeline: values at times
def key(track, t):
    """straight lines between the keys, with the corners rounded over 0.7 s, so nothing starts or stops with a jerk"""
    k = np.array(spec[track], float); return float(np.interp(t + np.linspace(-0.35, 0.35, 15), k[:, 0], k[:, 1]).mean())
def glide(keys, t, rmp=None):
    """a camera move: between two keys it eases out of the first and into the second"""
    k = np.array(keys, float)
    if t <= k[0, 0]: return float(k[0, 1])
    if t >= k[-1, 0]: return float(k[-1, 1])
    j = int(np.searchsorted(k[:, 0], t, side="right") - 1); T_ = k[j + 1, 0] - k[j, 0]; tau = t - k[j, 0]; D_ = k[j + 1, 1] - k[j, 1]; rr_ = min(float(PATH.get("ramp", 0) if rmp is None else rmp), T_ / 2) if PATH else 0.0
    if rr_ > 0:                                                             # "ramp": seconds to get up to speed and to slow down; in between the speed is steady. The top speed is then travel / (time - ramp), where an S-curve over the whole move peaks at 1.9 times the mean
        vm = D_ / (T_ - rr_); s3 = lambda x_: x_ ** 3 - x_ ** 4 / 2
        return float(k[j, 1] + (vm * rr_ * s3(tau / rr_) if tau < rr_ else D_ - vm * rr_ * s3((T_ - tau) / rr_) if tau > T_ - rr_ else vm * (tau - rr_ / 2)))
    u = tau / T_; u = u * u * u * (u * (6 * u - 15) + 10); return float(k[j, 1] + D_ * u)
PATH = spec.get("path"); PAD = 180
def glide_x(t):
    """the pan; "x_through": spans of time over which a stop at a key between two moves the same way is replaced by one smooth curve with the speeds the moves have on either side
    (the pan stopped dead at 7.1 s and set off again; NASA's own camera drifts on under it, so for 0.3 s the view went backwards)"""
    for ta_, tb_ in PATH.get("x_through", []):
        if ta_ < t < tb_:
            e_ = 1e-3; pa_, pb_ = glide(PATH["x"], ta_), glide(PATH["x"], tb_); va_ = (glide(PATH["x"], ta_) - glide(PATH["x"], ta_ - e_)) / e_; vb_ = (glide(PATH["x"], tb_ + e_) - glide(PATH["x"], tb_)) / e_
            T_ = tb_ - ta_; s_ = (t - ta_) / T_; return float((2 * s_ ** 3 - 3 * s_ ** 2 + 1) * pa_ + (s_ ** 3 - 2 * s_ ** 2 + s_) * T_ * va_ + (-2 * s_ ** 3 + 3 * s_ ** 2) * pb_ + (s_ ** 3 - s_ ** 2) * T_ * vb_)
    return glide(PATH["x"], t)
def cam(t): return float(np.clip(glide_x(t) + PATH.get("sway", 0.0) * (math.sin(t * 1.9 + 0.4) + 0.45 * math.sin(t * 4.3 + 1.7)), 0, W - OW))      # sway: the frame is never held perfectly still
def camy(t): return float(np.clip(glide(PATH["y"], t, PATH.get("ramp_y")), -EXT + 6, 0)) if PATH and PATH.get("y") else 0.0      # "ramp_y": the same for the tilt
K = np.array(spec.get("shadow_rgb", [0.217, 0.228, 0.296]), np.float32)[::-1]; SOFT = spec.get("edge_soft_deg", 30.0); SOFTK = spec.get("edge_soft_k"); EXT = int(spec.get("sky_ext", 0)); YY, XX = np.mgrid[-EXT:H, 0:W].astype(np.float32)
SOFTR = spec.get("edge_soft_range", [5.0, 32.0]); RELIEF = spec.get("edge_relief_deg", 0.0)
def softness(rad): return np.clip(SOFTK / np.maximum(rad, 1.0), SOFTR[0], SOFTR[1]) if SOFTK else SOFT      # an edge of one width on the ground looks wider, in degrees, the nearer it is to the vanishing point
rs = np.random.default_rng(spec.get("seed", 4)); WAVES = [(rs.uniform(1.4, 4.2), rs.uniform(0, 6.28), a) for a in (2.2, 1.5, 1.0, 0.6)]      # the edge is the shadow of a ridge line, not of a ruler: it wanders by a few degrees along its length
def wander(rad): lr = np.log(np.maximum(rad, 8.0)); return sum(a * np.sin(f * lr * 2.2 + ph) for f, ph, a in WAVES)
def cover(ang, rad, A, along=None):
    m = np.clip((A - ang - spec.get("edge_wander", 1.0) * wander(rad if along is None else along) * np.minimum(softness(rad) / 30.0 * 2.0, 1.0)) / softness(rad) + 0.5, 0, 1); return m * m * (3 - 2 * m)
BANDS = spec.get("bands", [{"lead": "edge_deg"}])      # a shadow has a front edge ("lead") and may have a back edge ("trail") that follows it across the ground the same way: the light comes back from the side the dark came from
FING = spec.get("edge_fingers"); FX = np.arange(-20.0, 200.0, 0.004); FT = np.zeros(len(FX), np.float32)
if FING:                                                                    # the skyline that casts the shadow, as a height along the horizon: broad masses, saddles, single peaks. Low sunlight comes through the saddles in long streaks
    rf = np.random.default_rng(FING.get("seed", 11))
    for per, amp in FING.get("octaves", ((11.0, 1.0), (4.6, 0.8), (1.9, 0.6), (0.8, 0.4))):
        kx = np.arange(-20.0 - per, 200.0 + 2 * per, per); kv = rf.uniform(-1, 1, len(kx))
        j_ = np.clip(np.searchsorted(kx, FX) - 1, 0, len(kx) - 2); u = (FX - kx[j_]) / per; u = u * u * (3 - 2 * u); w_ = kv[j_] * (1 - u) + kv[j_ + 1] * u
        if FING.get("peaked"): w_ = 1.0 - 2.0 * np.abs(w_) ** FING["peaked"]      # a skyline is made of peaks, pointed at the top and rounded between: each peak's shadow is a long pointed finger. (Smooth waves gave the edge round lobes, like a cloud's shadow.)
        FT += (amp * w_).astype(np.float32)
    FT = np.convolve(FT, np.ones(133, np.float32) / 133, "same"); FT = FT - np.median(FT); FT = FT / np.abs(FT).max()      # the Sun is half a degree wide: anything on the skyline narrower than that is smeared out in its shadow
def leadv(name, t):
    """where a shadow's edge stands at time t. "@sun": worked out from the Sun's height above the crest ("sun_height"), as a ridge's shadow must be: a bit of ground
    falls into the shadow when the Sun, seen from it, drops to the crest. Its distance from the ridge's foot over its distance from the camera, u, is then
    crest / (Sun's height above the crest), the crest's height above the horizon being "front.crest_px" (both in pixels as seen from the camera). So the Sun stands
    on the crest exactly when the shadow reaches the camera, and the edge crosses the far plain slowly and the near plain fast."""
    if name != "@sun": return key(name, t)
    h_ = key("sun_height", t)
    if h_ <= 0.5: return 1e4
    ec_ = FRONT["crest_px"]
    if FRONT.get("camera_height"):                                          # the edge lies where the crest, seen from the ground there, stands as high as the Sun
        df_, D_, Hc_, ppd_, yf_, yh_, yt_ = cam_model(); de_ = D_ - Hc_ / math.tan(math.radians((h_ + ec_) / ppd_)); u_ = ((yh_ + math.degrees(math.atan(1.0 / de_)) * ppd_) - yf_) / (yf_ - yt_) if de_ > 1e-3 else 1e4
    elif FRONT.get("h_foot"):                                               # the crest stands well behind the ridge's foot: its shadow reaches the foot only once the Sun is "h_foot" above the crest (NASA's picture, with its Sun 305 px up, shows the plain lit right to the foot).
        hf_ = FRONT["h_foot"]; u_ = hf_ * (ec_ + h_) / (h_ * (ec_ + hf_)) - 1.0      # With the camera at 0 and the crest at 1 along the line of sight, the edge lies at h / (crest + h), and the foot at h_foot / (crest + h_foot)
    else: u_ = ec_ / h_
    return FRONT.get("scale", 200.0) * np.sign(u_) * (abs(u_) / UREF) ** FRONT.get("power", 1.0)
def disc_hidden(hh):
    """the part of the Sun's disc hidden by a straight crest, its centre hh radii above it (hh <= -1: all hidden; hh >= 1: none)"""
    hh = np.clip(hh, -1.0, 1.0); return (np.arccos(hh) - hh * np.sqrt(1.0 - hh * hh)) / np.pi
def in_light(mh):
    """the share of the way from lit to shadowed picture levels that a hidden share mh of the Sun's light takes the ground: mixed as light (levels go as light to the power 1/2.2), not as levels. Half the Sun
    leaves the ground at about three quarters of its lit level, not half way to the shadow: the light holds until the last sliver and then goes"""
    k_ = float(np.mean(K)); kg_ = k_ ** 2.2; lv_ = (1.0 - (1.0 - kg_) * mh) ** (1.0 / 2.2); return ((1.0 - lv_) / (1.0 - k_)).astype(np.float32)
CAMH = [None]
def cam_model():
    """"camera_height": the camera stands above the plain (the plain is seen 1.9 to 10 degrees below the horizon), so a bit of ground at distance d (in camera heights) is in the crest's shadow when
    the crest, seen from it, stands higher than the Sun: Hc / (D - d) > tan(e). The crest's distance D and height Hc follow from its height above the horizon as the camera sees it (tan(ec) = (Hc - 1) / D)
    and from NASA's own picture, whose shadow ends "edge_y" (just below the traced foot) with its Sun "h_src" px above the crest. Ground at the foot is 1 / tan(its depth below the horizon) away"""
    if CAMH[0] is None:
        cm = FRONT["camera_height"]; ppd_ = spec["stars"].get("px_per_deg", 105.0); ec_ = math.radians(FRONT["crest_px"] / ppd_); yh_ = float(SUNG[1]); yf_ = float(np.interp(FRONT["sun_x"], GT_[:, 0], GT_[:, 1]))
        df_ = 1.0 / math.tan(math.radians((yf_ - yh_) / ppd_)); d0_ = 1.0 / math.tan(math.radians((float(cm["edge_y"]) - yh_) / ppd_))
        t0_ = math.tan(math.radians((float(cm["h_src"]) + FRONT["crest_px"]) / ppd_)); D_ = (1.0 + d0_ * t0_) / (t0_ - math.tan(ec_)); Hc_ = 1.0 + D_ * math.tan(ec_)
        CAMH[0] = (df_, D_, Hc_, ppd_, yf_, yh_, float(vp[r, 1])); print("ridge: crest %.1f camera heights away, %.2f high; the foot %.1f away" % (D_, Hc_, df_), flush=True)
    return CAMH[0]
def front_threshold(u, hca=None):
    """the Sun's height above the crest (px, as the camera sees it) at which the Sun's centre touches the crest as seen from ground u (the edge's place, see shadow_coord).
    hca: how much higher (in camera heights) the crest point up-ray from each bit of ground stands than the crest under the Sun"""
    if FRONT.get("camera_height"):
        df_, D_, Hc_, ppd_, yf_, yh_, yt_ = cam_model(); yp_ = yf_ + u * (yf_ - yt_); dp_ = 1.0 / np.tan(np.radians(np.maximum(yp_ - yh_, 0.05) / ppd_)); ok_ = dp_ < D_ - 1e-3      # (u is measured as shadow_coord does, against the tracked point's height: back to the picture's row, then to distance below the true horizon)
        Hx_ = Hc_ + (hca if hca is not None else 0.0)
        return np.where(ok_, (np.degrees(np.arctan(Hx_ / np.maximum(D_ - dp_, 1e-3))) * ppd_ - FRONT["crest_px"]), 1e5)
    ec_, hf_ = FRONT["crest_px"], FRONT["h_foot"]; k_ = (ec_ + hf_) / hf_; d_ = (u + 1.0) * k_ - 1.0
    return np.where(d_ > 1e-4, ec_ / np.maximum(d_, 1e-4), 1e5)
def shade(ang, rad, t, rel=0.0, along=None):
    if FRONT and FRONT.get("disc_penumbra") and FRONT.get("h_foot") and spec.get("sun_height") and BANDS[0]["lead"] == "@sun":      # the ridge's shadow, exactly: how much of the Sun's disc the crest hides as seen from each bit of ground. Its edge is sharp near the ridge while the Sun is high and widens into a long gradient as the Sun nears the crest (when the Sun is within its own width of the crest, the whole plain is in the penumbra)
        a_ = ang + rel; u_ = np.sign(a_) * UREF * (np.abs(a_) / FRONT.get("scale", 200.0)) ** (1.0 / FRONT.get("power", 1.0))
        return in_light(disc_hidden((key("sun_height", t) - front_threshold(u_, CRESTH[0] if (CRESTH[0] is not None and np.shape(ang) == CRESTH[0].shape) else None)) / float(spec["sky_clean"].get("disc", 28.0))))
    """rel: how much each bit of ground faces the Sun, in degrees of the edge's travel. Ground turned to the Sun keeps the light longer and gets it back sooner; hollows the other way round. That is what makes a real shadow edge ragged."""
    m = 0.0
    for b in BANDS:
        c = cover(ang + rel, rad, leadv(b["lead"], t), along)
        if b.get("trail"): c = c * (1 - cover(ang - rel * spec.get("trail_fingers", 1.0), rad + 137.0, key(b["trail"], t), along))
        m = np.maximum(m, c)
    return m
def crest_dark(t):
    """the high far ground keeps the light longest and gets it back first"""
    c = 0.0
    for b in BANDS: c = max(c, float(np.clip((leadv(b["lead"], t) - 150.0) / 40.0, 0, 1)) * (1 - float(np.clip((key(b["trail"], t) + 10.0) / 30.0, 0, 1)) if b.get("trail") else 1.0))
    return c
FRONT = spec.get("front"); GT_ = np.array(spec["ground_top"], np.float32) if spec.get("ground_top") else None
UREF = (H - float(np.mean(GT_[:, 1]))) / (float(np.mean(GT_[:, 1])) - vp[r, 1]) if (FRONT and GT_ is not None) else 1.0
OBJFT = [None]; SELEV = [None]
def obj_feet():
    """for each pixel inside a traced object (long_shadows.objects, reference frame), the row of that object's foot in its column (its outline's lowest row there); -1 elsewhere"""
    if OBJFT[0] is None:
        ft_ = np.full((H, W), -1.0, np.float32); ot_ = FRONT["object_tops"]; eg_ = float(ot_[1]) if isinstance(ot_, (list, tuple)) and len(ot_) > 1 else 0.0
        if eg_ > 0:                                                         # the outlines are traced loosely (ground between and above the modules inside them): what inside an outline joins the ground just outside it
            g9_ = cv2.GaussianBlur(grey(r).astype(np.float32), (0, 0), 1.0); ed9_ = cv2.dilate((np.hypot(cv2.Sobel(g9_, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(g9_, cv2.CV_32F, 0, 1, ksize=3)) > eg_).astype(np.uint8), np.ones((int(ot_[2]) if len(ot_) > 2 else 3,) * 2, np.uint8))      # without
        for poly_ in spec["long_shadows"].get("objects", []):              # crossing an edge steeper than "edge gradient" in NASA's reference frame is ground, and left out (the lit wedges of ground round a cluster, with straight sides, went with it)
            pm_ = np.zeros((H, W), np.uint8); cv2.fillPoly(pm_, [np.round(np.array(poly_, np.float32) * 8).astype(np.int32)], 1, lineType=cv2.LINE_8, shift=3)
            if eg_ > 0 and pm_.any():
                ys9_, xs9_ = np.nonzero(pm_); ya9_, yb9_, xa9_, xb9_ = max(ys9_.min() - 2, 0), min(ys9_.max() + 3, H), max(xs9_.min() - 2, 0), min(xs9_.max() + 3, W); pc9_ = pm_[ya9_:yb9_, xa9_:xb9_]
                rg9_ = cv2.dilate(pc9_, np.ones((3, 3), np.uint8)) - pc9_; fr9_ = ((pc9_ > 0) | (rg9_ > 0)) & (ed9_[ya9_:yb9_, xa9_:xb9_] == 0)
                _, lb9_ = cv2.connectedComponents(fr9_.astype(np.uint8), connectivity=4); oc9_ = np.unique(lb9_[(rg9_ > 0) & fr9_]); oc9_ = oc9_[oc9_ > 0]
                pm_[ya9_:yb9_, xa9_:xb9_] = ((pc9_ > 0) & ~np.isin(lb9_, oc9_)).astype(np.uint8)
            cols_ = np.nonzero(pm_.any(0))[0]
            if len(cols_) == 0: continue
            bot_ = (H - 1 - np.argmax(pm_[::-1][:, cols_], 0)).astype(np.float32); sub_ = ft_[:, cols_]; ft_[:, cols_] = np.where(pm_[:, cols_] > 0, np.maximum(sub_, bot_[None]), sub_)
        OBJFT[0] = ft_
    return OBJFT[0]
def shadow_coord(x, y, i):
    """where a bit of ground stands in the shadow's travel: (ang, rad, along, ridge) for shade().
    Without "front": the angle round the vanishing point (0 = to the right along the horizon, 90 = straight down), as in every earlier version.
    With "front": the ridge's shadow lies on the plain from the ridge's foot toward the camera, as a shadow cast by a ridge must: the ground at the foot is the
    first to lose the Sun and the last to get it back. Each bit of ground is placed by how far it is from the ridge's foot along the Sun's direction (the line
    to the point on the horizon under the Sun, "sun_x"): on flat ground seen from a height, distance goes as 1 / (rows below the horizon), so it is
    (its row - the foot's row where that line meets the foot) / (the foot's row - the horizon's row). "scale" is the value at the bottom of the picture.
    The softness of the edge grows with that distance ("soft", a part of it): the Sun is 0.53 degrees wide, so its shadow's edge widens the farther it falls."""
    if not FRONT:
        ang_ = np.degrees(np.arctan2(y - vp[i, 1], x - vp[i, 0])); return ang_, np.hypot(x - vp[i, 0], y - vp[i, 1]), None, None
    if spec.get("front_ground_map") and i != r:                             # "front_ground_map": the point is first carried onto the reference frame as ground (the lamps' homography, as the masts' shadows are), and placed there.
        Hg_ = ls_to_ref(i); x = np.asarray(x, np.float64); y = np.asarray(y, np.float64); w_ = Hg_[2, 0] * x + Hg_[2, 1] * y + Hg_[2, 2]      # Carried by the base point's shift alone, the plain stood 13 to 36 px off where NASA's camera had moved most (the second sunset):
        x, y = ((Hg_[0, 0] * x + Hg_[0, 1] * y + Hg_[0, 2]) / w_).astype(np.float32), ((Hg_[1, 0] * x + Hg_[1, 1] * y + Hg_[1, 2]) / w_).astype(np.float32); i = r      # the ridge's shadow and the masts' then told of different Suns
    if FRONT.get("object_tops") and np.ndim(x) == 2 and SELEV[0] is not None and spec.get("long_shadows", {}).get("objects"):      # "object_tops" [floor]: a point of a thing standing on the plain (a module, a vehicle; the traced outlines),
        yf9_ = cv2.remap(obj_feet(), np.asarray(x, np.float32), np.asarray(y, np.float32), cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=-1.0); dl9_ = yf9_ - y      # dl9_ px over its foot, is in the ridge's
        ob9_ = (yf9_ >= 0) & (dl9_ > 0)                                     # shadow when the ground at the tip of its own shadow is: the shadow's edge is a sheet sloping down from the crest at the Sun's height, so it
        if ob9_.any():                                                      # covers the ground first and a module's top last (and at dawn leaves the top first). Placed by its picture as ground, a module's top
            yh9_ = float(vp[i, 1]); xv9_ = FRONT["sun_x"] + float(vp[i, 0] - vp[r, 0]); ft9_ = float(spec["stars"].get("px_per_deg", 105.0)) * 57.29578 * math.tan(math.radians(max(SELEV[0], 0.3)))      # stood for ground farther off
            a9_ = np.maximum(yf9_ - yh9_, 1.0); yt9_ = yh9_ + a9_ / np.maximum(1.0 - dl9_ / ft9_, float(FRONT["object_tops"][0] if isinstance(FRONT["object_tops"], (list, tuple)) else FRONT["object_tops"]))      # and went dark before the ground at its foot (2.8 to 3 s, 20.8 to 21 s; at 16.3 to 16.4 s it lit after it).
            x = np.where(ob9_, xv9_ + (x - xv9_) * (yt9_ - yh9_) / a9_, x).astype(np.float32); y = np.where(ob9_, yt9_, y).astype(np.float32)      # Its tip: a / (1 - dl / (f tan e)) under the horizon (a: the foot's), on the ray from the point under the Sun
    dx_, dy_ = vp[i, 0] - vp[r, 0], vp[i, 1] - vp[r, 1]; yh = vp[i, 1]; xv = FRONT["sun_x"] + dx_
    yg = np.interp(x - dx_, GT_[:, 0], GT_[:, 1]) + dy_; ridge = y < yg; yp = np.maximum(y, yg + 0.5)
    xq = x + (yp - yg) / np.maximum(yp - yh, 1.0) * (xv - x); ygq = np.interp(xq - dx_, GT_[:, 0], GT_[:, 1]) + dy_      # where the line toward the Sun meets the foot
    u = (yp - ygq) / np.maximum(ygq - yh, 1.0)
    ang_ = FRONT.get("scale", 200.0) * np.sign(u) * (np.abs(u) / UREF) ** FRONT.get("power", 1.0)
    rad_ = SOFTK / np.maximum(FRONT.get("soft", 0.1) * np.abs(ang_), 1e-3) if SOFTK else np.full_like(ang_, 1.0)
    return ang_, rad_, 200.0 + np.abs(x - xv), ridge
def lamp_on(k_, i, t):
    """a lamp switches itself on a moment after the shadow reaches it, and off when the sunlight is back; a beacon ("blink": [period, part of it lit, offset]) flashes all the time"""
    if L[k_].get("blink"): per, duty, ph = L[k_]["blink"]; return 1.0 if ((t + ph) % per) < duty * per else 0.0
    gx, gy = T[i, 2 * k_ + 1]; d = 0.16 + 0.09 * ((k_ * 7) % 5); a, rad, al_, _ = shadow_coord(np.float32(gx), np.float32(gy), i)
    return float(np.clip((float(shade(np.float32(a), np.float32(rad), t - d, 0.0, al_)) - 0.72) / 0.08, 0, 1))
START = spec.get("start", 0)            # the first output frame is this many source frames into the decoded range (the range must hold ref_frame)
SKYMAX = spec.get("sky_max", 30.0)      # the sky is whatever is darker than this and reaches the top edge; raise it where lens glare lifts the sky (a number, or [[x, value], ...] across the picture)
if isinstance(SKYMAX, list): sm = np.array(SKYMAX, np.float32); SKYMAX = np.interp(np.arange(W), sm[:, 0], sm[:, 1]).astype(np.float32)[None]
else: SKYMAX = np.full((1, W), SKYMAX, np.float32)
EL7 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)); EL5 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)); SMALL = spec.get("old_shadow_max_px", 70000)
def sun_elev(t):
    """the Sun's height above the horizon in degrees at time t: its height above the crest ("sun_height", px) plus the crest's above the horizon ("front.crest_px"), over the lens's px per degree"""
    if spec.get("sun_height") and FRONT: return max((key("sun_height", t) + FRONT["crest_px"]) / spec["stars"].get("px_per_deg", 105.0), 0.05)
    return spec.get("sun_elev_deg", 4.5)
def stretch_shadows(sh, cx, cy, f, fade):
    """sh: the source's shadows on the ground (0/1, window pixels). Each is drawn out along the Sun's ray, away from (cx, cy), the point on the horizon under the Sun, to f times its length on the ground.
    On flat ground seen from a height, depth along such a ray goes as 1 / (distance from that point), so a shadow from base radius rb to tip rt on the picture becomes one from rb to
    1 / (1/rb - f (1/rb - 1/rt)). The added part fades over its last "fade" share: the Sun is a disc, so a long shadow's tip is soft. Returns the added part only."""
    h_, w_ = sh.shape; R_ = int(np.ceil(max(np.hypot(cx - xx_, cy - yy_) for xx_ in (0, w_) for yy_ in (0, h_)))) + 2; NA = 3600
    P = cv2.warpPolar(sh.astype(np.float32), (R_, NA), (float(cx), float(cy)), R_, cv2.WARP_POLAR_LINEAR + cv2.INTER_LINEAR) > 0.5
    st_ = P & ~np.pad(P, ((0, 0), (1, 0)))[:, :-1]; en_ = P & ~np.pad(P, ((0, 0), (0, 1)))[:, 1:]
    rs, cs = np.nonzero(st_); re_, ce = np.nonzero(en_); out = np.zeros(P.shape, np.float32)
    if len(rs) == 0 or len(rs) != len(re_): return np.zeros_like(sh, np.float32)
    rb = np.maximum(cs, 1).astype(np.float64); rt = np.maximum(ce + 1, rb + 1).astype(np.float64); den = 1.0 / rb - f * (1.0 / rb - 1.0 / rt)
    ne = np.where(den > 1.0 / (R_ * 4.0), 1.0 / np.maximum(den, 1e-9), R_ * 4.0); ne = np.minimum(ne, R_ - 1)
    for k in range(len(rs)):
        a_, b_ = int(ce[k]) + 1, int(ne[k])
        if b_ <= a_: continue
        L_ = b_ - a_; fl_ = max(fade * L_, 1.0); out[rs[k], a_:b_] = np.clip((b_ - np.arange(a_, b_)) / fl_, 0, 1)
    back = cv2.warpPolar(out, (w_, h_), (float(cx), float(cy)), R_, cv2.WARP_POLAR_LINEAR + cv2.WARP_INVERSE_MAP + cv2.INTER_LINEAR)
    return back
def shift_x(a, d):
    """a moved d px to the right; what comes in from outside is 0"""
    o_ = np.zeros_like(a)
    if d > 0: o_[:, d:] = a[:, :-d]
    elif d < 0: o_[:, :d] = a[:, -d:]
    else: o_[:] = a
    return o_
def level_of(num_, w_, sig_):
    """the level round each pixel of what num_ (already weighted) holds, weighted by w_, over a blur of sig_ px. "level_support" {min, sigmas}: where less than "min" of w_
    lies within that reach, the level comes from wider round, by "sigmas" in turn. Read off the few pixels in reach it jumped from frame to frame: under the middle cluster
    the old-shadow fill at the bottom edge fell from 45 to 13 in one frame (10.7 and 13.4 s), and a lamp's pool there stepped 51, 43, 49, 43 (10 to 10.6 s)"""
    s_ = blur_big(w_, sig_); l_ = blur_big(num_, sig_) / np.maximum(s_, 1e-3); ls_ = spec.get("level_support")
    if not ls_: return l_
    mn_ = float(ls_.get("min", 0.15)); lw_ = None
    for sg_ in sorted([float(v) for v in ls_.get("sigmas", [72.0, 200.0])], reverse=True):
        s2_ = blur_big(w_, sg_); l2_ = blur_big(num_, sg_) / np.maximum(s2_, 1e-3); c2_ = np.clip(s2_ / mn_, 0, 1); lw_ = l2_ if lw_ is None else l2_ * c2_ + lw_ * (1 - c2_)
    c_ = np.clip(s_ / mn_, 0, 1); return l_ * c_ + lw_ * (1 - c_)

def blur_big(a, sig):                                                     # a wide blur done on a quarter-size copy: same result to the eye, a fraction of the time
    h_, w_ = a.shape[:2]; return cv2.resize(cv2.GaussianBlur(cv2.resize(a, (max(w_ // 4, 1), max(h_ // 4, 1)), interpolation=cv2.INTER_AREA), (0, 0), sig / 4.0), (w_, h_), interpolation=cv2.INTER_LINEAR)

def near_edge(l, en, reach):
    """0 to 1: how near a hard edge each pixel is. en [from, full]: the brightness spanning this much over 5 by 5 px is an edge; the weight reaches "reach" px out from it, softly"""
    l9_ = l.astype(np.float32); rg9_ = cv2.dilate(l9_, np.ones((5, 5), np.uint8)) - cv2.erode(l9_, np.ones((5, 5), np.uint8))
    w9_ = np.clip((rg9_ - float(en[0])) / (float(en[1]) - float(en[0])), 0, 1); r9_ = max(int(round(reach)), 1)
    return cv2.GaussianBlur(cv2.dilate(w9_, np.ones((2 * r9_ + 1, 2 * r9_ + 1), np.uint8)), (0, 0), r9_ / 2.0)

def clarity(a, cl):
    """what to add to a picture to draw its own fine detail more firmly: "bands" of [size in px, strength], each band's detail held under "limit" levels.
    Worked on brightness only and added to all three colours alike: done colour by colour it would also draw out the thin coloured rims a lens leaves on hard edges."""
    lim_ = float(cl.get("limit", 14.0)); l_ = a @ np.array([0.114, 0.587, 0.299], np.float32); add_ = np.zeros_like(l_)
    ek_ = cl.get("edge_keep")                                                # "edge_keep" (levels): each size's detail is measured against a base that leaves out what differs from a pixel by much more than this (an edge-keeping blur).
    for sg_, am_ in cl["bands"]:                                            # Against a plain blur, every dark thing on the sunlit plain (a mast's panel, a rock, a rover) got a light outline 2 to 4 px wide, 15 to 27 levels
        if ek_ and sg_ < 5: bs_ = cv2.bilateralFilter(l_.astype(np.float32), 0, float(ek_), float(sg_))      # over the plain (the limit holds each size's detail, but three sizes added up), and the near rock its light fringe at night
        elif ek_: q_ = cv2.resize(l_.astype(np.float32), (max(l_.shape[1] // 4, 1), max(l_.shape[0] // 4, 1)), interpolation=cv2.INTER_AREA); bs_ = cv2.resize(cv2.bilateralFilter(q_, 0, float(ek_), sg_ / 4.0), (l_.shape[1], l_.shape[0]), interpolation=cv2.INTER_LINEAR)
        else: bs_ = cv2.GaussianBlur(l_, (0, 0), sg_) if sg_ < 5 else blur_big(l_, sg_)
        if ek_ and cl.get("edge_near"):                                     # "edge_near" [from, full, reach]: the edge-keeping base only near a hard edge (out to reach x the size); on open ground the plain blur as before.
            en_ = cl["edge_near"]; bg9_ = cv2.GaussianBlur(l_, (0, 0), sg_) if sg_ < 5 else blur_big(l_, sg_)      # Everywhere, it measured the plain's small stones and grain against a base that follows them a little,
            bs_ = bg9_ + (bs_ - bg9_) * near_edge(l_, en_, float(en_[2]) * sg_ + 1.0)      # and their relief came out 3 to 6% weaker than before (0.5 to 2.5 s)
        dt9_ = l_ - bs_
        if ek_: dg9_ = l_ - (cv2.GaussianBlur(l_, (0, 0), sg_) if sg_ < 5 else blur_big(l_, sg_)); dt9_ = np.where(dg9_ < 0, dg9_, dt9_)      # (only what is lighter than its surroundings is measured against the edge-keeping base: a dark speck on the plain
        add_ += am_ * lim_ * np.tanh(dt9_ / lim_)                           # is darkened as before, measured against the edge-keeping base it kept none of it and the plain's small stones went soft)
    if cl.get("edge_range"):                                                # "edge_range" [full, none]: where the brightness spans more than this over 5 by 5 px (a hard edge) the detail is left as it is. NASA's lens leaves the plain
        er_ = cl["edge_range"]; l9_ = l_.astype(np.float32); rg9_ = cv2.dilate(l9_, np.ones((5, 5), np.uint8)) - cv2.erode(l9_, np.ones((5, 5), np.uint8))      # beside a dark thing a little less blue and 6 to 8 levels lighter; drawn more firmly it was a light outline
        add_ = np.where(add_ > 0, add_ * np.clip((float(er_[1]) - rg9_) / (float(er_[1]) - float(er_[0])), 0, 1), add_)      # 13 to 15 levels over the plain round a mast's panel (0 s). (Only the lightening: the dark side of an edge is darkened as before)
    return add_[..., None]
# ---------- the stars a camera exposed for dark ground would record: real ones, from the HYG catalogue (Hipparcos, Yale, Gliese)
STARS = None
if spec.get("stars"):
    sp = spec["stars"]; ppd = sp["px_per_deg"]; sx, sy = sp["sun_xy"]; lam_s = sp["sun_ecl_lon"]; eps = math.radians(23.4393); lim = sp.get("mag_limit", 9.5)
    # the view: from the south pole the horizon runs along the ecliptic, south is up, and ecliptic longitude grows to the right. The Sun fixes the place; the date (its longitude) is our choice, the source gives none.
    layer = np.zeros((H + EXT + 200, W + 200, 3), np.float32); cnt = 0
    cat = os.path.join(os.environ.get("STAR_CATALOGUE_DIR", HERE), sp["catalogue"])      # the catalogue file is not kept in the repository (13 MB): github.com/astronexus/HYG-Database, hyg/v3/hyg_v38.csv.gz, CC BY-SA 4.0
    def put_point(px, py, mag, ci, planet=False):
        col = np.clip(np.array([1.0 + 0.25 * (0.6 - ci), 1.0, 1.0 - 0.22 * (0.6 - ci)], np.float32), 0.7, 1.25)      # blue stars a little blue, red ones a little warm (BGR)
        flux = sp.get("gain", 1.0) * 1.7 * 10 ** (-0.4 * 0.6 * (mag - 4.0)); sig = 0.75 + 0.35 * max(0.0, 4.0 - mag) ** 0.5; rad_ = int(3 * sig) + 2; ix, iy = int(px), int(py)      # a camera's response is compressed: faint stars still register
        if sp.get("psf_min") and sig < float(sp["psf_min"]): flux = flux * (sig / float(sp["psf_min"])) ** 2; sig = float(sp["psf_min"]); rad_ = int(3 * sig) + 2      # "psf_min": no star drawn narrower, its light kept. At 0.75 px a faint star's brightest pixel swung by up to a third as the slowly drifting view put it on a pixel or between pixels: it twinkled (4% a frame typically, 17 to 19% for one in ten)
        g = np.exp(-(((np.arange(ix - rad_, ix + rad_ + 1) - px)[None] ** 2 + (np.arange(iy - rad_, iy + rad_ + 1) - py)[:, None] ** 2) / (2 * sig * sig)))
        layer[iy - rad_:iy + rad_ + 1, ix - rad_:ix + rad_ + 1] += ((300.0 if planet else min(flux, 6.0) * 150.0) * g)[..., None] * (col / col.max() if planet else col)      # a planet is held just under white at its centre, so its colour shows
    with gzip.open(cat, "rt") as fh:
        for row in csv.DictReader(fh):
            try: mag = float(row["mag"]); ra = math.radians(float(row["ra"]) * 15.0); dec = math.radians(float(row["dec"]))
            except ValueError: continue
            if mag > lim or mag < -2: continue
            sb = math.sin(dec) * math.cos(eps) - math.cos(dec) * math.sin(eps) * math.sin(ra); beta = math.degrees(math.asin(sb))
            lam = math.degrees(math.atan2(math.sin(ra) * math.cos(eps) + math.tan(dec) * math.sin(eps), math.cos(ra))) % 360.0
            dl = (lam - lam_s + 180.0) % 360.0 - 180.0; px = sx + dl * ppd * math.cos(math.radians(beta)) + 100; py = sy + beta * ppd + 100 + EXT
            if not (4 <= px < W + 196 and 4 <= py < H + EXT + 196): continue
            try: ci = float(row["ci"])
            except ValueError: ci = 0.6
            put_point(px, py, mag, ci); cnt += 1
    for pl in sp.get("planets", []):                                       # planets where the ephemeris puts them on the take's date (earth_face.py prints them): steady points on the ecliptic
        px = sx + pl["dlon"] * ppd * math.cos(math.radians(pl["lat"])) + 100; py = sy + pl["lat"] * ppd + 100 + EXT
        if 4 <= px < W + 196 and 4 <= py < H + EXT + 196: put_point(px, py, pl["mag"], pl.get("ci", 0.8), True); print("planet", pl["name"], "at", round(px - 100), round(py - 100 - EXT), flush=True)
    STARS = np.clip(layer, 0, 255); print("stars placed", cnt, flush=True)
MILKY = None
if spec.get("stars") and spec["stars"].get("sky_map"):                     # the faint stars and the Milky Way they make up: NASA's Deep Star Maps 2020 (svs.gsfc.nasa.gov/4851), drawn from the Gaia, Hipparcos and Tycho catalogues. The part of the sky in view
    sm_ = spec["stars"]["sky_map"]; mp_ = os.path.join(os.environ.get("STAR_CATALOGUE_DIR", HERE), sm_["file"]); mw = np.load(mp_).astype(np.float32)[..., ::-1]      # is cut out of the map beforehand (sky_cut.py); the map is the whole sky, right ascension leftwards from the middle, north up
    mt = json.load(open(mp_ + ".json")) if os.path.exists(mp_ + ".json") else {"full_w": mw.shape[1], "full_h": mw.shape[0], "col0": 0, "row0": 0}
    if mt["full_w"] / 360.0 > 1.25 * ppd: zs_ = ppd / (mt["full_w"] / 360.0); mw = cv2.resize(np.ascontiguousarray(mw), None, fx=zs_, fy=zs_, interpolation=cv2.INTER_AREA); mt = {k_: v_ * zs_ for k_, v_ in mt.items()}      # a finer map than the take needs: brought down by area
    ly, lx_ = np.mgrid[0:H + EXT + 200, 0:W + 200].astype(np.float32); beta_ = np.radians((ly - 100 - EXT - sy) / ppd); lam_ = np.radians(lam_s) + np.radians((lx_ - 100 - sx) / ppd) / np.maximum(np.cos(beta_), 0.2)
    xe, ye, ze = np.cos(beta_) * np.cos(lam_), np.cos(beta_) * np.sin(lam_), np.sin(beta_); yq = ye * math.cos(eps) - ze * math.sin(eps); zq = ye * math.sin(eps) + ze * math.cos(eps)
    ra_ = np.mod(np.arctan2(yq, xe), 2 * math.pi); dec_ = np.arcsin(np.clip(zq, -1, 1)); mcol = (np.mod(0.5 - ra_ / (2 * math.pi), 1.0) * mt["full_w"] - 0.5 - mt["col0"]).astype(np.float32); mrow = ((0.5 - dec_ / math.pi) * mt["full_h"] - 0.5 - mt["row0"]).astype(np.float32)
    g_ = cv2.remap(mw, mcol, mrow, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT); g_ = g_.mean(2, keepdims=True) + (g_ - g_.mean(2, keepdims=True)) * sm_.get("colour", 1.0); del mw, beta_, lam_, xe, ye, ze, yq, zq, ra_, dec_, mcol, mrow
    per_s10 = sm_.get("f10", 0.0) / (ppd * ppd)                             # the map's value for one S10 unit (a 10th-magnitude star spread over a square degree). f10: the map's sum for a 10th-magnitude star, measured on catalogue stars
    if sm_.get("zodiacal"):                                                 # the zodiacal light, in the same units: on the ecliptic s10 / sin(angle from the Sun) ^ power, as Clementine's star trackers measured it from lunar orbit (arXiv astro-ph/0204111, eq. 5; 3 to 30 degrees).
        zz = sm_["zodiacal"]; zfac = 1.0
        if zz.get("shape"):                                                 # off the ecliptic: the same paper's dust model (zodi_shape.py works it out), as a part of the ecliptic's brightness at the same angle from the Sun
            zt = json.load(open(os.path.join(HERE, zz["shape"]))); zr = np.array(zt["ratio"], np.float32); bd = np.abs(ly - 100 - EXT - sy) / ppd; ld = np.abs(lx_ - 100 - sx) / ppd / np.maximum(np.cos(np.radians(bd)), 0.2)
            ee = np.clip(np.degrees(np.arccos(np.clip(np.cos(np.radians(ld)) * np.cos(np.radians(bd)), -1, 1))), zz.get("min_deg", 3.0), 89.0)
            zfac = cv2.remap(zr, np.clip(ld / (zt["lon_deg"][1] - zt["lon_deg"][0]), 0, zr.shape[1] - 1).astype(np.float32), np.clip(bd / (zt["lat_deg"][1] - zt["lat_deg"][0]), 0, zr.shape[0] - 1).astype(np.float32), cv2.INTER_LINEAR); del bd, ld
        else: ee = np.clip(np.hypot((lx_ - 100 - sx) / ppd, (ly - 100 - EXT - sy) / ppd / zz.get("flatten", 0.6)), zz.get("min_deg", 3.0), 89.0)      # without the model it is taken to fall as if the glow were flattened by "flatten": an assumption
        g_ = g_ + (zz["s10"] / np.sin(np.radians(ee)) ** zz["power"] * zfac * per_s10)[..., None] * np.array(zz.get("colour", [1.0, 0.95, 0.86]), np.float32)[::-1]; del ee, zfac
    if sm_.get("earth_night"):                                              # the Earth's night side, lit by the Moon the camera stands on (earth_face.py makes the face turned to the Moon). It hides the sky behind it
        en = sm_["earth_night"]; tx = np.load(os.path.join(os.environ.get("STAR_CATALOGUE_DIR", HERE), en["file"])); h2 = tx.shape[0]; ex0 = int(round(en["at"][0] + 100 - h2 / 2.0)); ey0 = int(round(en["at"][1] + 100 + EXT - h2 / 2.0))
        if en.get("limb_fill"):                                             # "limb_fill" px: the face's last few px in from its edge take the colour from that far in, along the same radius. earth_face.py's map runs on past the disc, stretched
            c_ = (h2 - 1) / 2.0; yq_, xq_ = np.mgrid[0:h2, 0:h2].astype(np.float32); dqx_, dqy_ = xq_ - c_, yq_ - c_; rq_ = np.hypot(dqx_, dqy_)      # and bright, and the edge pixels took some of it: a thin light ring round the night side's limb, 6 to 15 levels over the face inside it (12 s)
            r0_ = float(np.sqrt((tx[..., 3] > 0.5).sum() / np.pi)) - float(en["limb_fill"]); s_ = np.minimum(1.0, r0_ / np.maximum(rq_, 1e-3)).astype(np.float32); tx = tx.copy()
            if en.get("limb_squeeze"):                                       # "limb_squeeze" px: those pixels and that many inside them take the texture of that inner band, drawn out toward the edge. Mirrored in, a dark sea at the limb
                kq_ = float(en["limb_squeeze"]); aq_ = r0_ - kq_; rq9_ = r0_ + float(en["limb_fill"]); s_ = np.where(rq_ > aq_, np.minimum(aq_ + (rq_ - aq_) * kq_ / max(rq9_ - aq_, 1e-3), r0_) / np.maximum(rq_, 1e-3), 1.0).astype(np.float32)      # closed into a dark oval with a light rim 2 px wide (12 s)
            elif en.get("limb_mirror"): s_ = np.where(rq_ > r0_, np.maximum(2.0 * r0_ - rq_, 0.0) / np.maximum(rq_, 1e-3), 1.0).astype(np.float32)      # "limb_mirror": those pixels take the face's own texture mirrored in from that radius; one colour carried out along each radius was a fringe of short streaks (12 s)
            tx[..., :3] = cv2.remap(np.ascontiguousarray(tx[..., :3]), (c_ + dqx_ * s_).astype(np.float32), (c_ + dqy_ * s_).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        if en.get("sea_floor"):                                             # "sea_floor" [share, sharpness]: the face no darker than that share of its clouds' light (its 90th percentile), in the sea's colour. The map's seas are near black, about a
            sf9_ = en["sea_floor"]; tx = tx.copy(); a9_ = tx[..., 3] > 0.5; c9_ = np.array(en.get("sea_colour", [0.55, 0.8, 1.0]), np.float32)      # hundredth of its clouds, where sea is about a tenth (albedo near 0.06 against 0.5 to 0.8): a dark sea reaching the limb read as the sky (24, 20, 17 against 24, 21, 17)
            p9_ = float(np.percentile((tx[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32))[a9_], 90)); fl9_ = float(sf9_[0]) * p9_ * c9_ / float(c9_ @ np.array([0.299, 0.587, 0.114], np.float32)); q9_ = float(sf9_[1])      # and dented the disc's round outline by 2.5 to 4 px (12 s)
            tx[..., :3] = (np.maximum(tx[..., :3], 0) ** q9_ + fl9_ ** q9_) ** (1.0 / q9_)
        if en.get("limb_haze"):                                             # "limb_haze" [share, cap]: the moonlit air over the night side, its light growing toward the limb as the path through it (1 / cos of the angle the line of sight meets the
            lh9_ = en["limb_haze"]; tx = tx.copy(); a9_ = tx[..., 3] > 0.5; c9_ = np.array(en.get("sea_colour", [0.45, 0.6, 1.0]), np.float32); c9_ = c9_ / float(c9_ @ np.array([0.299, 0.587, 0.114], np.float32))      # ground at, up to "cap"),
            p9_ = float(np.percentile((tx[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32))[a9_], 90)); R9_ = float(np.sqrt(a9_.sum() / np.pi)); c_ = (h2 - 1) / 2.0      # "share" of its clouds' light (90th percentile) where the line of sight is straight down, in the sky's blue. A dark sea reaching the limb read as the sky (24, 20, 17
            yq_, xq_ = np.mgrid[0:h2, 0:h2].astype(np.float32); mu9_ = np.sqrt(np.clip(1.0 - (np.hypot(xq_ - c_, yq_ - c_) / R9_) ** 2, 1e-4, 1.0))      # against 24, 21, 17) and dented the disc's round outline by 2.5 to 4 px (12 s)
            tx[..., :3] = tx[..., :3] + (np.minimum(1.0 / mu9_, float(lh9_[1])) * float(lh9_[0]) * p9_)[..., None] * c9_
        g_[ey0:ey0 + h2, ex0:ex0 + h2] = g_[ey0:ey0 + h2, ex0:ex0 + h2] * (1 - tx[..., 3:]) + tx[..., 2::-1] * (en["s10_white"] * per_s10) * tx[..., 3:]
        if en.get("lights"):                                                # the lights of its cities, where it is night there (NASA's Black Marble map through earth_face.py). Their strength against the moonlit clouds is our choice
            lg = np.load(os.path.join(os.environ.get("STAR_CATALOGUE_DIR", HERE), en["lights"])); g_[ey0:ey0 + h2, ex0:ex0 + h2] += lg[..., None] * (en.get("lights_s10", 30000.0) * per_s10) * np.array(en.get("lights_colour", [1.0, 0.82, 0.55]), np.float32)[::-1]
    x_ = np.power(np.clip(sm_.get("gain", 2.5) * g_, 0, None), sm_.get("power", 0.7)); sh_ = float(sm_.get("shoulder", 0)); MILKY = (255.0 * ((1 - np.exp(-sh_ * x_)) / sh_ if sh_ else np.clip(x_, 0, 1))).astype(np.float16); del ly, lx_, g_, x_      # shoulder: bright parts are pressed together as film does, so the moonlit Earth does not burn out
    print("sky map laid in, mean level %.1f" % float(MILKY.astype(np.float32).mean()), flush=True)
ZOD = None
if spec.get("stars") and spec["stars"].get("zodiacal"):                    # the zodiacal light: sunlight scattered by the dust between the planets, a lens-shaped glow along the ecliptic that brightens steeply toward the Sun
    zo = spec["stars"]["zodiacal"]; ly, lx_ = np.mgrid[0:H + EXT + 200, 0:W + 200].astype(np.float32); bz = (ly - 100 - EXT - sy) / ppd; ez = np.maximum(np.hypot((lx_ - 100 - sx) / ppd, bz), zo.get("inner_deg", 9.0))      # (photographed from lunar orbit by Clementine's star trackers, arXiv astro-ph/0204111). Its shape is modelled here, its strength is our choice
    ZOD = (zo.get("level", 30.0) * (ez / 20.0) ** -zo.get("slope", 2.3) * np.exp(-0.5 * (bz / (zo.get("width_deg", 3.5) + zo.get("flare", 0.16) * ez)) ** 2)).astype(np.float32); ZOD = np.minimum(ZOD, zo.get("max", 70.0)); del ly, lx_, bz, ez
# ---------- a planet redrawn with the phase its angle from the Sun gives it (the source's crescent is thicker than that angle allows)
EARTH = None; ETR = None
if spec.get("earth"):
    ea = spec["earth"]; er = float(ea["r"]); efile = cache + ".earth_%d_%d.npy" % (int(ea["at"][0]), int(ea["at"][1]))
    if os.path.exists(efile): ETR = np.load(efile)
    else:                                                                   # where the planet is in every source frame: a circle through its lit limb
        ETR = np.zeros((n, 2), np.float32); cx_, cy_ = ea["at"]
        for i_ in list(range(r, n)) + list(range(r - 1, -1, -1)):
            if i_ == r - 1: cx_, cy_ = ETR[r]
            xa_, ya_ = int(cx_ - er - 40), int(max(cy_ - er - 40, 0)); gq = cv2.cvtColor(np.ascontiguousarray(F[i_][ya_:int(cy_ + er + 40), xa_:int(cx_ + er + 40)]), cv2.COLOR_BGR2GRAY); ys_, xs_ = np.nonzero(gq > 70)
            if len(ys_) > 50:
                P_ = np.array([(xs_[ys_ == y_].max(), y_) for y_ in np.unique(ys_)], np.float64); A_ = np.c_[2 * P_[:, 0], 2 * P_[:, 1], np.ones(len(P_))]; c_ = np.linalg.lstsq(A_, (P_ ** 2).sum(1), rcond=None)[0]
                if abs(math.sqrt(max(c_[2] + c_[0] ** 2 + c_[1] ** 2, 0)) - er) < 4: cx_, cy_ = c_[0] + xa_, c_[1] + ya_
            ETR[i_] = (cx_, cy_)
        np.save(efile, ETR)
    q_ = 4; n_e = int(2 * (er + 14)) * q_; gy_, gx_ = np.mgrid[0:n_e, 0:n_e].astype(np.float32); u_ = (gx_ - n_e / 2 + 0.5) / (er * q_); v_e = (gy_ - n_e / 2 + 0.5) / (er * q_); rho = np.hypot(u_, v_e)
    tl_e = math.radians(float(ea.get("tilt_deg", 0.0))); ur_ = u_ * math.cos(tl_e) + v_e * math.sin(tl_e); vr_ = v_e * math.cos(tl_e) - u_ * math.sin(tl_e)      # ("tilt_deg": the Sun stands that much below the Earth's right, so its lit limb faces down-right by that much)
    el = math.radians(ea["elong_deg"]); z_e = np.sqrt(np.clip(1 - rho * rho, 0, 1)); lam_i = np.clip((ur_ * math.sin(el) - z_e * math.cos(el)) / math.sin(el), 0, 1) * (rho <= 1)      # sunlight on a sphere, the Sun at that angle to the right and far behind it
    th_ = np.degrees(np.arctan2(vr_, ur_)); rim = np.exp(-((rho - 1.0) / 0.012) ** 2) * (0.5 * np.clip(np.cos(np.radians(th_)), 0, 1) ** 1.2 + 0.10 * np.exp(-np.maximum(np.abs(th_) - 90.0, 0) / 8.0) * (np.abs(th_) > 75))      # the air at the limb: a thin blue line that carries the horns of the crescent a little way round
    # its colours are the source's own: sea, cloud and land read along the source's crescent, a few pixels in from the limb
    tk = np.arange(-120, 121, 1.0); ref8 = np.ascontiguousarray(F[r]).astype(np.float32); C_ = np.zeros((len(tk), 3), np.float32)
    for rr_ in np.arange(er - 9.0, er - 3.0, 1.0): C_ += cv2.remap(ref8, (ETR[r, 0] + rr_ * np.cos(np.radians(tk))).astype(np.float32)[None], (ETR[r, 1] + rr_ * np.sin(np.radians(tk))).astype(np.float32)[None], cv2.INTER_LINEAR)[0]
    ok_ = C_.max(1) > 0.35 * C_.max(); C_ = np.stack([np.interp(tk, tk[ok_], C_[ok_, c]) for c in range(3)], 1); C_ = cv2.GaussianBlur(C_[None].astype(np.float32), (0, 0), 1.5)[0]; C_ = C_ / C_.max()      # past the ends of the source's crescent: the colour at its ends
    C_ = np.clip(C_ * 1.25, 0, 1) ** 0.8; hue = np.stack([np.interp(th_, tk, C_[:, c]) for c in range(3)], -1)
    if ea.get("face_day"):                                                  # the colours of the face it turns to the Moon at the take's moment (earth_face.py), in place of the source's colours
        fd = np.load(os.path.join(os.environ.get("STAR_CATALOGUE_DIR", HERE), ea["face_day"])); hf = fd.shape[0]; hue = cv2.remap(np.ascontiguousarray(fd[..., ::-1]), (u_ * er + hf / 2.0 - 0.5).astype(np.float32), (v_e * er + hf / 2.0 - 0.5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        rd_ = ea.get("terminator_red", [0.4, 0.6, 0.35]); hue = np.clip(hue * 1.15 + 0.12, 0, 1) * (1 - (1 - np.clip(lam_i / float(rd_[0]), 0, 1))[..., None] ** 2 * np.array([float(rd_[1]), float(rd_[2]), 0.0], np.float32))      # ("terminator_red" [width, blue, green]: seen from space the reddening is a thin line; drawn wide it read as an orange fringe)      # near the day-night line the Sun is setting there: its light has come through a long path of air and is red
    ecol = (lam_i ** 0.45)[..., None] * hue * 255.0 + rim[..., None] * np.array([255, 228, 196], np.float32); lum_e = np.clip(lam_i ** 0.45 + rim, 0, 1)
    EARTH = (cv2.resize(np.clip(ecol, 0, 255), (n_e // q_, n_e // q_), interpolation=cv2.INTER_AREA), cv2.resize(np.clip(lum_e * 1.6, 0, 1), (n_e // q_, n_e // q_), interpolation=cv2.INTER_AREA))
def steady(a, sig=4.0):
    """a followed point's path with the measuring noise taken out"""
    k = int(3 * sig); b_ = np.vstack([2 * a[0] - a[k:0:-1], a, 2 * a[-1] - a[-2:-k - 2:-1]]); w_ = np.exp(-np.arange(-k, k + 1) ** 2 / (2 * sig * sig)); w_ /= w_.sum(); return np.stack([np.convolve(b_[:, c], w_, "valid") for c in range(a.shape[1])], 1).astype(np.float32)
ETS = steady(ETR) if ETR is not None else None; EOFF = np.array(spec["earth"].get("offset", [0.0, 0.0]), np.float32) if spec.get("earth") else None      # offset: from where the source drew the planet to where it stood on the take's date
SKYTR = None
if spec.get("sky_track"):                                                  # the crest near the Sun, followed through the source (the far terrain there is what the Sun sets behind); cached
    stf_ = cache + (".skytrack_m_%d_%d_%d_%d.npy" if spec["sky_track"].get("match") else ".skytrack_%d_%d_%d_%d.npy") % tuple(spec["sky_track"]["box"])
    if os.path.exists(stf_): SKYTR = np.load(stf_)
    elif spec["sky_track"].get("match"):                                    # "match": the reference frame's crest found in each frame by its best normalised match, to a fraction of a pixel. The phase correlation of edges (below) lost the crest
        ya_, yb_, xa_, xb_ = spec["sky_track"]["box"]; mg_ = int(spec["sky_track"]["match"])      # for 16 source frames (93 to 108, where a lens flare crosses the box) and put it up to 7 px across and 5 px up off its true place; the sky, the ridge's texture and the skyline went with it
        T_ = cv2.cvtColor(np.ascontiguousarray(F[r, ya_ + 25:yb_ - 25, xa_ + mg_:xb_ - mg_]), cv2.COLOR_BGR2GRAY).astype(np.float32); SKYTR = np.zeros((n, 2), np.float32)
        def pk_(c_, l_, r_): d_ = l_ - 2 * c_ + r_; return 0.0 if d_ == 0 else 0.5 * (l_ - r_) / d_
        for i_ in range(n):
            R_ = cv2.matchTemplate(cv2.cvtColor(np.ascontiguousarray(F[i_, ya_ + 25 - mg_:yb_ - 25 + mg_, xa_:xb_]), cv2.COLOR_BGR2GRAY).astype(np.float32), T_, cv2.TM_CCOEFF_NORMED); _, _, _, (px_, py_) = cv2.minMaxLoc(R_)
            sx_ = pk_(R_[py_, px_], R_[py_, px_ - 1], R_[py_, px_ + 1]) if 0 < px_ < R_.shape[1] - 1 else 0.0; sy_ = pk_(R_[py_, px_], R_[py_ - 1, px_], R_[py_ + 1, px_]) if 0 < py_ < R_.shape[0] - 1 else 0.0
            SKYTR[i_] = (px_ + sx_ - mg_, py_ + sy_ - mg_)
        tmp_ = stf_ + ".%d.npy" % os.getpid(); np.save(tmp_, SKYTR); os.replace(tmp_, stf_)
    else:
        ya_, yb_, xa_, xb_ = spec["sky_track"]["box"]; bd_ = lambda i_: cv2.GaussianBlur(cv2.Sobel(cv2.cvtColor(np.ascontiguousarray(F[i_, ya_:yb_, xa_:xb_]), cv2.COLOR_BGR2GRAY).astype(np.float32), cv2.CV_32F, 0, 1, ksize=3), (0, 0), 1.0)
        B0_ = bd_(r); hw_ = cv2.createHanningWindow((B0_.shape[1], B0_.shape[0]), cv2.CV_32F); SKYTR = np.array([cv2.phaseCorrelate(B0_, bd_(i_), hw_)[0] for i_ in range(n)], np.float32); np.save(stf_, SKYTR)
    SKYTR = steady(SKYTR)
MIDTR = None
if spec.get("ridge_track") and spec["ridge_track"].get("mid"):              # "ridge_track.mid" {box, x, match}: a ridge between the base and the crest by the Sun followed the same way (left of the crest's notch the skyline is a nearer ridge,
    md_ = spec["ridge_track"]["mid"]; mtf_ = cache + ".ridgetrack_m_%d_%d_%d_%d.npy" % tuple(md_["box"])      # which moved 3 px less than the crest by the Sun at 22.75 to 24.75 s: the face's texture under it, moved as that crest, slid against it)
    if os.path.exists(mtf_): MIDTR = np.load(mtf_)
    else:
        ya_, yb_, xa_, xb_ = md_["box"]; mg_ = int(md_.get("match", 90)); T_ = cv2.cvtColor(np.ascontiguousarray(F[r, ya_ + 25:yb_ - 25, xa_ + mg_:xb_ - mg_]), cv2.COLOR_BGR2GRAY).astype(np.float32); MIDTR = np.zeros((n, 2), np.float32)
        def pk2_(c_, l_, r_): d_ = l_ - 2 * c_ + r_; return 0.0 if d_ == 0 else 0.5 * (l_ - r_) / d_
        for i_ in range(n):
            R_ = cv2.matchTemplate(cv2.cvtColor(np.ascontiguousarray(F[i_, ya_ + 25 - mg_:yb_ - 25 + mg_, xa_:xb_]), cv2.COLOR_BGR2GRAY).astype(np.float32), T_, cv2.TM_CCOEFF_NORMED); _, _, _, (px_, py_) = cv2.minMaxLoc(R_)
            sx_ = pk2_(R_[py_, px_], R_[py_, px_ - 1], R_[py_, px_ + 1]) if 0 < px_ < R_.shape[1] - 1 else 0.0; sy_ = pk2_(R_[py_, px_], R_[py_ - 1, px_], R_[py_ + 1, px_]) if 0 < py_ < R_.shape[0] - 1 else 0.0
            MIDTR[i_] = (px_ + sx_ - mg_, py_ + sy_ - mg_)
        tmp_ = mtf_ + ".%d.npy" % os.getpid(); np.save(tmp_, MIDTR); os.replace(tmp_, mtf_)
    MIDTR = steady(MIDTR)
def off(px, py, i):
    """how far something in the sky has moved from where it was picked in the reference frame. The sky is infinitely far, so all of it moves as the planet does (followed in the source); without a planet, as the far horizon does"""
    if ETS is not None and SKYTR is not None:                               # NASA's camera zooms as it moves, so the sky does not shift the same everywhere: by the Earth's track on its side of the picture, by the crest's own motion near the Sun, in between in proportion
        st_ = spec["sky_track"]; w_ = float(np.clip((px - st_["x_earth"]) / (st_["x_sun"] - st_["x_earth"]), 0, 1))
        return float((1 - w_) * (ETS[i, 0] - ETS[r, 0]) + w_ * (SKYTR[i, 0] - SKYTR[r, 0])), float((1 - w_) * (ETS[i, 1] - ETS[r, 1]) + w_ * (SKYTR[i, 1] - SKYTR[r, 1]))
    if ETS is not None: return float(ETS[i, 0] - ETS[r, 0]), float(ETS[i, 1] - ETS[r, 1])
    return float(vp[i, 0] - vp[r, 0]), float(vp[i, 1] - vp[r, 1])
# ---------- where the sky really ends, and the glare the source lays over everything
SKYL = np.array(spec["skyline"], np.float32) if spec.get("skyline") else None      # "skyline": the top of the ground across the wide picture in the reference frame, traced by hand. Where a far ridge is unlit it is as dark as the sky,
SKYM = np.interp(np.arange(W), [0, spec.get("skyline_near_x", 1170) - 60, spec.get("skyline_near_x", 1170)], [40.0, 40.0, 3.0]).astype(np.float32) if SKYL is not None else None      # and only this line tells them apart: without it stars were drawn on the mountain. (Left of "skyline_near_x" the ground is a near, sunlit hill that finds its own edge; there the line only has to lie below it.)
SKYL0 = SKYL; SKYFIT = None; SKFB = None; SKXS = np.arange(0.0, W + 8.0, 8.0, dtype=np.float32)
if spec.get("skyline_fit") and SKYL is not None:                           # "skyline_fit" {bin, rows, search, search_x, min_score}: the traced skyline is moved through the take as the ridge is (the tracked points above),
    sfp_ = spec["skyline_fit"]; bw_ = int(sfp_.get("bin", 160)); rw_ = int(sfp_.get("rows", 26)); sr_ = int(sfp_.get("search", 14)); sx_ = int(sfp_.get("search_x", 6))      # but the crest between them is farther than the base and nearer than the crest by the Sun, and slid off the line by up to about 12 px
    SKFB = np.arange(bw_ / 2.0, W - bw_ / 2.0 + 1.0, bw_ / 2.0, dtype=np.float32)      # (12 s, left of the base: the lit rim above the line was taken for sky, the face's top under it was left a dark strip). So each stretch of the
    sff_ = cache + ".skyfit_" + hashlib.md5(SKYL.tobytes() + json.dumps([sfp_, spec.get("ridge_track"), spec.get("sky_track")], sort_keys=True).encode()).hexdigest()[:10] + ".npy"      # reference frame's crest (a strip round the line) is found
    if os.path.exists(sff_): SKYFIT = np.load(sff_)                         # in every frame near where the tracked motion puts it, and what is left over is added to the line (cached)
    else:
        def rmove_(i_, xq_):
            dx_, dy_ = float(vp[i_, 0] - vp[r, 0]), float(vp[i_, 1] - vp[r, 1]); rt_ = spec.get("ridge_track")
            if SKYTR is None or not rt_: return dx_, dy_
            if MIDTR is not None: xs_ = [rt_["x_base"], float(rt_["mid"]["x"]), rt_["x_crest"]]; return float(np.interp(xq_, xs_, [dx_, MIDTR[i_, 0] - MIDTR[r, 0], SKYTR[i_, 0] - SKYTR[r, 0]])), float(np.interp(xq_, xs_, [dy_, MIDTR[i_, 1] - MIDTR[r, 1], SKYTR[i_, 1] - SKYTR[r, 1]]))
            wc_ = float(np.clip((xq_ - rt_["x_base"]) / (rt_["x_crest"] - rt_["x_base"]), 0, 1)); return (1 - wc_) * dx_ + wc_ * float(SKYTR[i_, 0] - SKYTR[r, 0]), (1 - wc_) * dy_ + wc_ * float(SKYTR[i_, 1] - SKYTR[r, 1])
        g0_ = grey(r).astype(np.float32); SKYFIT = np.full((n, len(SKFB)), np.nan, np.float32); boxes_ = []
        for xc_ in SKFB:
            xa_, xb_ = int(xc_ - bw_ / 2), int(xc_ + bw_ / 2); ysl_ = np.interp(np.arange(xa_, xb_), SKYL[:, 0], SKYL[:, 1]); ya_, yb_ = int(ysl_.min()) - rw_, int(ysl_.max()) + rw_
            ok_ = ya_ - sr_ - 40 > 0 and yb_ + sr_ + 40 < H and xa_ - sx_ - 60 > 0 and xb_ + sx_ + 60 < W and float(g0_[ya_:yb_, xa_:xb_].std()) > 4.0
            boxes_.append((xa_, xb_, ya_, yb_, ok_))
        def pk3_(c_, l_, r_): d_ = l_ - 2 * c_ + r_; return 0.0 if d_ == 0 else 0.5 * (l_ - r_) / d_
        for i_ in range(n):
            gi_ = grey(i_).astype(np.float32)
            for b_, (xa_, xb_, ya_, yb_, ok_) in enumerate(boxes_):
                if not ok_: continue
                mx_, my_ = rmove_(i_, 0.5 * (xa_ + xb_) + float(vp[i_, 0] - vp[r, 0])); ox_, oy_ = int(round(mx_)), int(round(my_))
                R_ = cv2.matchTemplate(gi_[ya_ + oy_ - sr_:yb_ + oy_ + sr_, xa_ + ox_ - sx_:xb_ + ox_ + sx_], g0_[ya_:yb_, xa_:xb_], cv2.TM_CCOEFF_NORMED); _, mv_, _, (px_, py_) = cv2.minMaxLoc(R_)
                if mv_ < float(sfp_.get("min_score", 0.6)) or not (0 < py_ < R_.shape[0] - 1): continue
                SKYFIT[i_, b_] = py_ + pk3_(R_[py_, px_], R_[py_ - 1, px_], R_[py_ + 1, px_]) - sr_ + oy_ - my_
        tmp_ = sff_ + ".%d.npy" % os.getpid(); np.save(tmp_, SKYFIT); os.replace(tmp_, sff_)
    for i_ in range(n):                                                     # stretches with no crest to find (too even, or matched poorly) take their neighbours' value; then steadied through the take
        ok_ = np.isfinite(SKYFIT[i_]); SKYFIT[i_] = np.interp(SKFB, SKFB[ok_], SKYFIT[i_, ok_]) if ok_.sum() >= 2 else 0.0
    SKYFIT = steady(SKYFIT, float(sfp_.get("steady", 2.0))).astype(np.float32)
    print("skyline fit: left over after the tracked motion, by stretch: largest %.1f px, median %.1f px" % (float(np.abs(SKYFIT).max()), float(np.median(np.abs(SKYFIT)))), flush=True)
VEIL = None
if spec.get("sky_clean") and SKYL is not None:                              # The source has a lens glow round the Sun that is strongly blue and reaches across the whole frame (blue 83, red 41 at 4 degrees from the Sun): it reads as air, and the Moon has none.
    sc_ = spec["sky_clean"]; vfile = cache + ".veil_" + hashlib.md5((SKYL.tobytes() + json.dumps(sc_, sort_keys=True).encode())).hexdigest()[:10] + ".npy"; RB = np.arange(0.0, 4200.0, 12.0)      # How strong it is at each distance from the Sun is read from the sky itself (the middle value of all sky pixels at that distance: the sky has nothing else in it),
    if os.path.exists(vfile): VEIL = np.load(vfile)
    else:                                                                   # frame by frame, on a quarter-size copy
        VEIL = np.zeros((n, len(RB), 3), np.float32); q4 = 4; ys4, xs4 = np.mgrid[0:H // q4, 0:W // q4].astype(np.float32) * q4 + q4 / 2
        for i_ in range(n):
            f4 = cv2.resize(np.ascontiguousarray(F[i_]), (W // q4, H // q4), interpolation=cv2.INTER_AREA).astype(np.float32); ddx, ddy = float(vp[i_, 0] - vp[r, 0]), float(vp[i_, 1] - vp[r, 1]); ox_, oy_ = off(0, 0, i_)
            sk4 = ys4 < np.interp(xs4[0] - ddx, SKYL[:, 0], SKYL[:, 1])[None] + ddy - 12
            if ETR is not None: sk4 &= np.hypot(xs4 - ETR[i_, 0], ys4 - ETR[i_, 1]) > spec["earth"]["r"] + 26
            rr4 = np.hypot(xs4 - spec["stars"]["sun_xy"][0] - ox_, ys4 - spec["stars"]["sun_xy"][1] - oy_); bi = np.clip((rr4[sk4] / 12.0).astype(int), 0, len(RB) - 1); v4 = f4[sk4]; order_ = np.argsort(bi, kind="stable"); bi, v4 = bi[order_], v4[order_]; cuts_ = np.searchsorted(bi, np.arange(len(RB) + 1))
            got = np.array([cuts_[b_ + 1] - cuts_[b_] >= 20 for b_ in range(len(RB))]); med_ = np.array([np.median(v4[cuts_[b_]:cuts_[b_ + 1]], 0) if got[b_] else np.zeros(3) for b_ in range(len(RB))], np.float32)
            for c_ in range(3): VEIL[i_, :, c_] = np.minimum.accumulate(np.interp(RB, RB[got], med_[got, c_]))      # it only falls with distance
        VEIL = cv2.GaussianBlur(VEIL, (0, 0), sigmaX=1.5, sigmaY=2.0); np.save(vfile, VEIL)      # steadied along distance and from frame to frame
    print("glare read from the sky: at 4 degrees from the Sun (blue, green, red) %s, at 12 degrees %s" % (VEIL[r, int(420 / 12)].round(0), VEIL[r, int(1260 / 12)].round(0)), flush=True)
# ---------- a foreground shot (black sky behind its subject) stood in front of the view
OV = None; VIG = None
MOVERS = spec.get("movers", [])
if os.environ.get("PREPARE"): print("prepared"); sys.exit()
def lander_sprite(tilt_deg, side, px=26, lit_part=0.5, flame=0.0):
    """a small crewed lander as it would look from kilometres away: cabin, body with a foil band, legs, engine bell, an aerial; lit from one side. Returns colour and cover, 26 px square.
    lit_part: how much of its width the Sun lights. Seen at right angles to the Sun that is half; seen nearly toward the Sun (the Sun a few degrees off behind it) only a thin edge is lit and the rest is in its own shadow.
    flame: with the engine burning, its light falls on the bell, the legs and the underside."""
    q = 8; n_ = 26 * q; im = np.zeros((n_, n_, 3), np.float32); al = np.zeros((n_, n_), np.float32); P = lambda pts: np.round(np.array(pts, np.float32) * q).astype(np.int32)
    def poly(pts, col, a=1.0): cv2.fillPoly(im, [P(pts)], col, lineType=cv2.LINE_AA); cv2.fillPoly(al, [P(pts)], a, lineType=cv2.LINE_AA)
    def line(a_, b_, col, th): cv2.line(im, tuple(P([a_])[0]), tuple(P([b_])[0]), col, int(th * q), cv2.LINE_AA); cv2.line(al, tuple(P([a_])[0]), tuple(P([b_])[0]), 1.0, int(th * q), cv2.LINE_AA)
    lit, mid, dim = (236, 236, 232), (150, 150, 152), (70, 72, 78); back = float(np.clip((0.5 - lit_part) / 0.5, 0, 1))
    def tone(pts, col): cv2.fillPoly(im, [P(pts)], col, lineType=cv2.LINE_AA)      # colour only: what it covers is already drawn
    for fx in (-1, 1): line((13 + fx * 3.6, 15.2), (13 + fx * 7.2, 20.6), mid, 0.5); line((13 + fx * 6.4, 20.8), (13 + fx * 8.2, 20.8), lit, 0.5)      # legs and footpads
    poly([(11.6, 15.6), (14.4, 15.6), (15.2, 18.2), (10.8, 18.2)], dim)                                       # engine bell
    poly([(8.0, 11.6), (9.6, 10.2), (16.4, 10.2), (18.0, 11.6), (18.0, 14.6), (16.6, 15.8), (9.4, 15.8), (8.0, 14.6)], mid)      # descent stage
    poly([(13.0, 10.2), (16.4, 10.2), (18.0, 11.6), (18.0, 14.6), (16.6, 15.8), (13.0, 15.8)] if side > 0 else [(13.0, 10.2), (9.6, 10.2), (8.0, 11.6), (8.0, 14.6), (9.4, 15.8), (13.0, 15.8)], lit)      # its sunlit half
    poly([(8.0, 12.9), (18.0, 12.9), (18.0, 14.0), (8.0, 14.0)], (70, 150, 205))                              # a band of gold foil
    poly([(10.4, 5.6), (15.6, 5.6), (16.4, 7.0), (16.4, 10.2), (9.6, 10.2), (9.6, 7.0)], mid)                # cabin
    poly([(13.0, 5.6), (15.6, 5.6), (16.4, 7.0), (16.4, 10.2), (13.0, 10.2)] if side > 0 else [(13.0, 5.6), (10.4, 5.6), (9.6, 7.0), (9.6, 10.2), (13.0, 10.2)], lit)
    poly([(11.0, 7.0), (12.6, 7.0), (12.6, 8.4), (11.0, 8.4)], (40, 34, 30)); line((14.6, 5.6), (16.6, 2.6), mid, 0.35)      # a window, an aerial
    poly([(12.2, 4.7), (13.8, 4.7), (13.8, 5.6), (12.2, 5.6)], mid); line((10.6, 5.8), (8.9, 3.9), mid, 0.3); cv2.ellipse(im, tuple(P([(8.5, 3.5)])[0]), (int(1.2 * q), int(0.8 * q)), -40, 0, 360, lit, -1, cv2.LINE_AA); cv2.ellipse(al, tuple(P([(8.5, 3.5)])[0]), (int(1.2 * q), int(0.8 * q)), -40, 0, 360, 1.0, -1, cv2.LINE_AA)      # a docking port on top, a dish on a short boom
    for fx in (-1, 1): line((13 + fx * 3.9, 8.0), (13 + fx * 4.7, 8.0), dim, 0.3); line((13 + fx * 4.3, 7.5), (13 + fx * 4.3, 8.5), dim, 0.3); line((13 + fx * 2.0, 15.8), (13 + fx * 7.0, 20.5), dim, 0.25)      # thruster clusters on the cabin's sides, a second strut on each leg
    line((10.5, 10.4), (10.5, 15.6), dim, 0.2); line((15.5, 10.4), (15.5, 15.6), dim, 0.2); line((13.4, 10.2), (13 + side * 5.6, 19.4), dim, 0.22)      # panel seams, a ladder down the sunward leg
    if back > 0:                                                            # seen toward the Sun: everything but the edge turned to it is in the craft's own shadow, lit only by the grey ground far below
        xe = 13 + side * 5.0 - side * 10.0 * lit_part; keep = im.copy(); im *= (1 - 0.72 * back) * np.array([1.06, 1.0, 0.95], np.float32)
        edge = np.clip(((np.arange(n_, dtype=np.float32) / q - xe) * side) / 0.5 + 0.5, 0, 1)[None, :, None]; im = im * (1 - edge) + keep * edge
    if flame > 0:                                                           # the engine's own light from below: warm, strongest on the bell and the legs, fading up the body
        up_ = np.clip((np.arange(n_, dtype=np.float32) / q - 9.0) / 9.0, 0, 1)[:, None, None] ** 1.5; im = im + flame * up_ * al[..., None] * np.array([120.0, 165.0, 205.0], np.float32)
    for fx in (-1, 1): cv2.circle(im, tuple(P([(13 + fx * 2.9, 16.0)])[0]), int(0.45 * q), (225, 240, 252), -1, cv2.LINE_AA)      # two landing lights under the body
    M = cv2.getRotationMatrix2D((13 * q, 16.5 * q), tilt_deg, 1.0); im = cv2.warpAffine(im, M, (n_, n_), flags=cv2.INTER_LINEAR); al = cv2.warpAffine(al, M, (n_, n_), flags=cv2.INTER_LINEAR)
    return cv2.resize(im, (px, px), interpolation=cv2.INTER_AREA), cv2.resize(al, (px, px), interpolation=cv2.INTER_AREA)
def person_sprite(step, face, side, lean=0.0, kneel=0.0, hi=False):
    """someone in a pressure suit seen from far off: helmet and visor, a backpack, arms, legs in mid-stride; lit from one side. Returns colour and cover, 16 x 24 px (the figure is 20 px tall).
    Proportions are those measured on a photograph of a suited astronaut standing on the Moon (NASA AS11-40-5903): helmet 0.22 of the body's height, each leg 0.13, shoulders with arms about 0.4 seen from the side.
    lean: degrees the body is bent forward at the hips, arms reaching down (someone working at something on the ground). kneel: 0 standing to 1 down on the knees."""
    q = 8; wq, hq = 16 * q, 24 * q; im = np.zeros((hq, wq, 3), np.float32); al = np.zeros((hq, wq), np.float32); P = lambda pts: np.round(np.array(pts, np.float32) * q).astype(np.int32)
    def poly(pts, col): cv2.fillPoly(im, [P(pts)], col, lineType=cv2.LINE_AA); cv2.fillPoly(al, [P(pts)], 1.0, lineType=cv2.LINE_AA)
    def line(a_, b_, col, th): cv2.line(im, tuple(P([a_])[0]), tuple(P([b_])[0]), col, max(int(th * q), 1), cv2.LINE_AA); cv2.line(al, tuple(P([a_])[0]), tuple(P([b_])[0]), 1.0, max(int(th * q), 1), cv2.LINE_AA)
    suit, pack, boot = (232, 232, 230), (205, 206, 208), (150, 150, 152); ca_, sa_ = math.cos(math.radians(lean) * face), math.sin(math.radians(lean) * face)
    dk_ = 4.6 * kneel; B = lambda pt: (8 + (pt[0] - 8) * ca_ - (pt[1] - 13.8) * sa_, 13.8 + dk_ + (pt[0] - 8) * sa_ + (pt[1] - 13.8) * ca_)      # the body above the hips, turned about them; kneeling, the hips come down
    for sg in (-1, 1):
        if kneel > 0.02: kn_ = (8 + sg * 1.0 + face * 3.0 * kneel, 13.8 + dk_ + (21.0 - 13.8 - dk_) * (0.55 + 0.45 * kneel)); ft_ = (8 + sg * 1.0 - face * 2.2 * kneel, 21.3); line((8 + sg * 1.0, 13.8 + dk_), kn_, suit, 2.5); line(kn_, ft_, suit, 2.2); line((ft_[0] - 0.4, 21.6), (ft_[0] + 0.5, 21.6), boot, 1.0)      # thigh forward to the knee, shin back along the ground
        else: line((8 + sg * 1.2, 13.8), (8 + sg * 1.2 + sg * step * 1.9, 21.2), suit, 2.5); line((8 + sg * 1.2 + sg * step * 1.9 - 0.5, 21.5), (8 + sg * 1.2 + sg * step * 1.9 + 1.1 * face, 21.5), boot, 1.2)      # legs and boots, in step
    poly([B(v_) for v_ in [(8 - face * 5.2, 4.4), (8 - face * 2.2, 4.4), (8 - face * 2.2, 14.0), (8 - face * 5.2, 14.0)]], pack)        # the backpack, behind
    poly([B(v_) for v_ in [(5.2, 6.3), (10.8, 6.3), (11.0, 14.4), (5.0, 14.4)]], suit)                                                  # body
    rch = min(lean / 40.0, 1.0)                                              # bent over, the arms hang toward the ground ahead
    for sg in (-1, 1): sh_ = B((8 + sg * 2.7, 7.6)); hd_ = B((8 + sg * 3.3 - sg * step * 0.9, 12.8)); line(sh_, (hd_[0] * (1 - rch) + (sh_[0] + face * 1.2) * rch, hd_[1] * (1 - rch) + min(sh_[1] + 5.6, 20.6) * rch), suit, 2.0)      # arms
    hc_ = B((8, 3.9)); cv2.circle(im, tuple(P([hc_])[0]), int(2.35 * q), suit, -1, cv2.LINE_AA); cv2.circle(al, tuple(P([hc_])[0]), int(2.35 * q), 1.0, -1, cv2.LINE_AA)      # helmet
    cv2.ellipse(im, tuple(P([B((8 + face * 1.0, 4.1))])[0]), (int(1.45 * q), int(1.35 * q)), 0, 0, 360, (38, 74, 112), -1, cv2.LINE_AA)                                 # gold visor, turned the way they walk
    ramp = np.clip(0.5 + side * (np.arange(wq, dtype=np.float32) / q - 8.0) / 5.0, 0, 1)[None, :, None]; im = im * (0.55 + 0.45 * ramp) * np.where(ramp > 0.5, 1.0, np.array([1.06, 1.0, 0.94], np.float32))      # the side away from the Sun is dimmer and a little blue
    if hi: return im, al                                                    # (hi: the drawing itself, 8 times the size)
    return cv2.resize(im, (16, 24), interpolation=cv2.INTER_AREA), cv2.resize(al, (16, 24), interpolation=cv2.INTER_AREA)
def figure_place(step, face, side, lean_, kneel_, zs, px_, py_, bw_, bh_):
    """"figure_ss" [times]: a figure placed from its 8-times drawing, drawn at that many times the picture's size and averaged over each pixel's area, so it looks the same wherever it falls
    between pixels. Its 16 x 24 px sprite placed by reading between pixels (warpAffine takes INTER_AREA as linear) was crisp where it fell on whole pixels and soft or doubled between: a walker
    a third of a pixel a frame was sharp every third frame (9.25 to 9.9 s). Over a pixel's phase its fine detail now varies 4% (it varied 11%), as crisp as at its best before"""
    im8_, al8_ = person_sprite(step, face, side, lean_, kneel_, hi=True); ss_, q_ = int(spec["figure_ss"]), 8.0
    x0_ = max(int(math.floor(px_ - 8.0 * zs)) - 2, 0); x1_ = min(int(math.ceil(px_ + 8.0 * zs)) + 3, bw_); y0_ = max(int(math.floor(py_ - 21.9 * zs)) - 2, 0); y1_ = min(int(math.ceil(py_ + 2.1 * zs)) + 3, bh_)
    pc_ = np.zeros((bh_, bw_, 3), np.float32); pa_ = np.zeros((bh_, bw_), np.float32)
    if x1_ <= x0_ or y1_ <= y0_: return pc_, pa_
    sc_ = zs * ss_ / q_; of_ = (ss_ - 1) / 2.0 + ss_ * zs * (0.5 / q_ - 0.5)      # (pixel centres: the 8-times drawing's at (k + 0.5) / 8 - 0.5 of the sprite's, the picture's at (k + 0.5) * times - 0.5 of the fine grid's)
    M_ = np.float32([[sc_, 0, ss_ * (px_ - x0_ - 8.0 * zs) + of_], [0, sc_, ss_ * (py_ - y0_ - 21.9 * zs) + of_]]); dw_, dh_ = (x1_ - x0_) * ss_, (y1_ - y0_) * ss_
    pc_[y0_:y1_, x0_:x1_] = cv2.resize(cv2.warpAffine(im8_, M_, (dw_, dh_), flags=cv2.INTER_LINEAR), (x1_ - x0_, y1_ - y0_), interpolation=cv2.INTER_AREA)
    pa_[y0_:y1_, x0_:x1_] = cv2.resize(cv2.warpAffine(al8_, M_, (dw_, dh_), flags=cv2.INTER_LINEAR), (x1_ - x0_, y1_ - y0_), interpolation=cv2.INTER_AREA)
    return pc_, pa_
SUNG = spec.get("sun_ground") or (FING or {}).get("sun_ground")           # the point on the horizon under the Sun: shadows on the ground point away from it
ONSET = {}
def src_index(j):
    q = j + START
    if order == "forward": return q
    if order == "reverse": return n - 1 - q
    p_ = 2 * (n - 1); q = q % p_; return q if q < n else p_ - q                 # pingpong: there and back, never the same frame twice in a row
EASE = float(spec.get("turn_ease", 0))                                    # frames over which the source slows, stops and starts back where it turns round (pingpong), instead of reversing in one frame
def src_pos(j):
    """where in the source output frame j is, as a number that need not be whole"""
    if not EASE or order != "pingpong": return float(src_index(j))
    p_ = 2 * (n - 1); q = (j + START + np.linspace(-EASE / 2, EASE / 2, 41)) % p_; return float(np.where(q < n, q, p_ - q).mean())
def ksinc_(f_):
    x_ = np.arange(-11, 13, dtype=np.float64) - f_; k_ = np.sinc(x_) * np.i0(7.0 * np.sqrt(np.clip(1.0 - (x_ / 12.0) ** 2, 0, 1))) / np.i0(7.0); return (k_ / k_.sum()).astype(np.float32)
def up2_(a_):
    """a_ at twice the size, its new pixels read half way between the old with the 24-tap sinc (index 2x is a_ at x). In the turn each frame is moved pixel by pixel along the measured motion,
    by a different fraction in each frame: read with Lanczos, the crest's thin line was 6 to 20% crisper in the frame moved least (19.0 and 19.5 s)"""
    k_ = ksinc_(0.5); one_ = np.ones(1, np.float32); hh_, ww_ = a_.shape[:2]
    c_ = np.empty((hh_, 2 * ww_) + a_.shape[2:], np.float32); c_[:, 0::2] = a_; c_[:, 1::2] = cv2.sepFilter2D(a_, -1, k_, one_, anchor=(11, 0), borderType=cv2.BORDER_REPLICATE)
    d_ = np.empty((2 * hh_, 2 * ww_) + a_.shape[2:], np.float32); d_[0::2] = c_; d_[1::2] = cv2.sepFilter2D(c_, -1, one_, k_, anchor=(0, 11), borderType=cv2.BORDER_REPLICATE); return d_
def edge_floor_soft_(lm_, ef_, sg_):
    """the "edge_floor" a dark pixel is held at, from each bright pixel within reach: its share of that level, falling off past 1 px as a Gaussian of width sg_, the shells of equal distance taken in turn"""
    R_ = int(ef_[1]) + 1; sh_ = {}
    for dy_ in range(-R_, R_ + 1):
        for dx_ in range(-R_, R_ + 1):
            d_ = math.hypot(dx_, dy_)
            if d_ <= R_ + 1e-6: sh_.setdefault(round(d_, 4), []).append((dy_, dx_))
    fl_ = np.zeros_like(lm_, dtype=np.float32)
    for d_, of_ in sh_.items():
        w_ = 1.0 if d_ <= 1.0 else math.exp(-0.5 * ((d_ - 1.0) / sg_) ** 2)
        if w_ < 0.02: continue
        k_ = np.zeros((2 * R_ + 1, 2 * R_ + 1), np.uint8)
        for dy_, dx_ in of_: k_[R_ + dy_, R_ + dx_] = 1
        lx_ = cv2.dilate(lm_.astype(np.float32), k_); fl_ = np.maximum(fl_, np.where(lx_ >= float(ef_[0]), lx_ * float(ef_[2]) * w_, 0.0).astype(np.float32))
    return fl_
def skyline_level_(fr, sc_, crim_, ox_, yw_, spk_=None):
    """the rows along the night skyline held to the levels round them: NASA's lit rim, its top 2 to 3 px, stayed a faint line over both the sky and the face at night (green 24 against 22, 11 to 12 s),
    and in places a row 2 px over the line sat 1.8 levels under the sky. Each row's level along the line (smoothed over some 8 px, stars and lights left out) is brought inside the range of the sky's and the face's
    levels beside it, colour by colour; what varies about that level, the rock's own texture and any star, is kept"""
    ab_, bl_, mg_ = int(sc_[0]), int(sc_[1]), float(sc_[2]); _, mr_, skr_ = crim_; wO_ = fr.shape[1]; xs_ = np.arange(wO_)
    s_ = np.interp(xs_ + ox_, np.arange(np.asarray(skr_).size), np.asarray(skr_, np.float64).ravel()) - yw_; m_ = np.interp(xs_ + ox_, np.arange(np.asarray(mr_).size), np.asarray(mr_, np.float64).ravel())
    if float(m_.max()) <= 0.02 or s_.max() < 0 or s_.min() > fr.shape[0]: return fr
    k_ = cv2.getGaussianKernel(49, 8.0).ravel().astype(np.float64); sm_ = lambda v_: np.convolve(np.pad(v_, 24, mode="edge"), k_, mode="valid")
    def row_(d_): yi_ = np.clip(np.round(s_ + d_).astype(np.int64), 0, fr.shape[0] - 1); return yi_, fr[yi_, xs_].astype(np.float64)
    # a 6th number (px): the rows within that many of the Sun's level-long spike, where it is drawn more than 0.75 levels, are left as they are and not read for any level. As the Sun
    # neared the crest (24.3 to 24.96 s) the spike ran through the rows the sky's level is read from, 10 to 17 px over the line: that level came out 5 to 6 over the sky's own, and the
    # rows under it were raised to it, a flat band 9 to 11 rows tall with a hard straight top between the spike and the crest
    if spk_ is not None and len(sc_) > 5: sk9_ = spk_[2] * np.exp(-np.abs(xs_ - spk_[0]) / spk_[3]) > 0.75; ex_ = lambda yi_: (sk9_ & (np.abs(yi_ - spk_[1]) <= float(sc_[5]))).astype(np.float64)
    else: ex_ = lambda yi_: np.zeros(yi_.shape, np.float64)
    def lev_(ds_):
        rs9_ = [row_(d_) for d_ in ds_]; vs_ = np.stack([r_[1] for r_ in rs9_]); lm_ = vs_.mean(2); ok_ = (lm_ < np.median(lm_, 0)[None] + 6.0).astype(np.float64) * (1.0 - np.stack([ex_(r_[0]) for r_ in rs9_]))
        dn_ = sm_(ok_.sum(0)); return np.stack([sm_((vs_[..., c_] * ok_).sum(0)) for c_ in range(3)], 1) / np.maximum(dn_, 1e-3)[:, None], dn_
    sr_, sn_ = lev_(range(-ab_ - 9, -ab_ - 2)); fc_, fn_ = lev_(range(bl_ + 3, bl_ + 11))
    hi_ = np.maximum(sr_, fc_) + mg_; lo_ = np.minimum(sr_, fc_) - mg_; w_ = (m_ * np.clip(np.minimum(sn_, fn_) / 2.0, 0, 1))[:, None]
    fr = fr.copy()
    for d_ in range(-ab_, bl_ + 1):
        yi_, v_ = row_(d_); lm_ = v_.mean(1); kp9_ = 1.0 - ex_(yi_); ok_ = (lm_ < sm_(lm_) + 6.0).astype(np.float64) * kp9_; wr9_ = w_ * kp9_[:, None]
        rl_ = np.stack([sm_(v_[:, c_] * ok_) for c_ in range(3)], 1) / np.maximum(sm_(ok_), 1e-3)[:, None]
        if len(sc_) > 3 and float(sc_[3]) > 0 and d_ >= -3:                 # a 4th number: how far over its row's level a pixel there may stand, as the face's own grain does (softly, levels; from 3 px over the traced line down,
            dl_ = float(sc_[3]); dv_ = np.maximum(v_ - rl_, 0.0); v_ = v_ - (dv_ - dl_ * np.tanh(dv_ / dl_)) * wr9_      # so the stars above keep theirs). NASA's dimmed rim left single pixels and dashes 10 to 25 levels over the row (31 to 53 against the sky's 21 and the face's 22 to 27, 11 to 12.5 s): a faint dashed line
        fr[yi_, xs_] = (v_ - (rl_ - np.clip(rl_, lo_, hi_)) * wr9_).astype(fr.dtype)
    if len(sc_) > 4 and float(sc_[4]) > 0:                                  # a 5th number (levels): then, column by column, no pixel within 6 rows of the line stands more than that over the lighter of the pixels just above and under it, or
        tc9_ = float(sc_[4])                                                # under the darker (a smooth edge, each pixel between its neighbours, is left as it is; twice, so a light line and the dark one beside it both go). NASA's rim
        for _ in range(2):                                                  # left a light line one pixel high along the night skyline, a darker one just over it, broken into dashes where the slanting line steps a row
            vs9_ = {d_: row_(d_)[1] for d_ in range(-7, 8)}                 # (in 54 to 61% of the columns against 37 to 39% inside the face; 11 to 12.5 s)
            for d_ in range(-6, 7):
                up_, dn_, v_ = vs9_[d_ - 1], vs9_[d_ + 1], vs9_[d_]; cl_ = np.clip(v_, np.minimum(up_, dn_) - tc9_, np.maximum(up_, dn_) + tc9_)
                yi_ = row_(d_)[0]; fr[yi_, xs_] = (v_ + (cl_ - v_) * w_ * (1.0 - ex_(yi_))[:, None]).astype(fr.dtype)
        vs9_ = {d_: row_(d_)[1] for d_ in range(-12, -5)}                   # and 7 to 10 rows over the line (where the rock's edge stands that far over the traced line, at the left of the night view), only light pixels in a run of 3 or more along
        for d_ in range(-10, -6):                                           # the row: a star is a point, a dash of the rim is a run (render 52 kept 24 to 35 dashed columns at x 0 to 120, 11 to 12 s)
            up_, dn_, v_ = vs9_[d_ - 1], vs9_[d_ + 1], vs9_[d_]; hi9_ = np.maximum(up_, dn_) + tc9_; ov9_ = (v_.mean(1) > hi9_.mean(1)).astype(np.uint8)
            rn9_ = cv2.dilate((ov9_ & np.roll(ov9_, 1) & np.roll(ov9_, -1))[None], np.ones((1, 3), np.uint8))[0].astype(np.float32)[:, None]
            yi_ = row_(d_)[0]; fr[yi_, xs_] = (v_ + (np.minimum(v_, hi9_) - v_) * w_ * rn9_ * (1.0 - ex_(yi_))[:, None]).astype(fr.dtype)
        if len(sc_) > 10 and float(sc_[10]) > 0:                            # an 11th number (levels): within 6 rows of the line no pixel stands more than that over the lighter of the darker of the 2 pixels above it and of the 2 under it
            for _ in range(2):                                              # (twice): a light dash 2 px tall, each of its pixels beside the other, stayed 16 to 20 levels over the sky and the face (12.67 s, x 110 to 160) where the rule for single pixels
                vs9_ = {d_: row_(d_)[1] for d_ in range(-8, 9)}             # left it
                for d_ in range(-6, 7):
                    hb9_ = np.maximum(np.minimum(vs9_[d_ - 1], vs9_[d_ - 2]), np.minimum(vs9_[d_ + 1], vs9_[d_ + 2])) + float(sc_[10]); v_ = vs9_[d_]
                    yi_ = row_(d_)[0]; fr[yi_, xs_] = (v_ + (np.minimum(v_, hb9_) - v_) * w_ * SUNDOWN[0] * (1.0 - ex_(yi_))[:, None]).astype(fr.dtype)      # (at night only: by day it took up to 84 levels off sunlit facets on the crest, 1 to 20 s)
        if len(sc_) > 7 and float(sc_[7]) > 0:                              # an 8th number (levels): within 6 rows of the line no pixel stands more than that under the lower of the lightest of the 2 pixels above it and
            for _ in range(2):                                              # of the 2 under it (twice). A dark line 2 px tall under the crest's faded rim dashes left of the Sun read 14 to 20 against the sky's 24 and the face's
                vs9_ = {d_: row_(d_)[1] for d_ in range(-8, 9)}             # 26 to 36 (22.75 to 24.25 s): the rule for single pixels left it, each of its pixels lying between its neighbours
                for d_ in range(-6, 7):
                    lb9_ = np.minimum(np.maximum(vs9_[d_ - 1], vs9_[d_ - 2]), np.maximum(vs9_[d_ + 1], vs9_[d_ + 2])) - float(sc_[7]); v_ = vs9_[d_]      # (in the Sun's spike's rows too: it only raises,
                    yi_ = row_(d_)[0]; fr[yi_, xs_] = (v_ + (np.maximum(v_, lb9_) - v_) * w_).astype(fr.dtype)      # and the dark dashes left of the Sun lay within 6 rows of the spike, 15 to 19 against 28 to 32, 22.5 to 25 s)
        if len(sc_) > 14 and float(sc_[14]) > 0:                            # a 14th number (rows) and a 15th (levels): from 7 rows under the line to that many, a dip deeper than the 15th number under the lower of the
            for _ in range(2):                                              # lightest of the 2 pixels above it and of the 2 under it is raised to that (the face's own grain troughs, 1.5 to 3 levels, are left).
                vs9_ = {d_: row_(d_)[1] for d_ in range(5, int(sc_[13]) + 3)}      # A dark line under the crest's faded rim dashes left of the Sun lay 7 rows under the line: 15 to 19 against 28 to 32 (22.5 to 25 s)
                for d_ in range(7, int(sc_[13]) + 1):
                    lb9_ = np.minimum(np.maximum(vs9_[d_ - 1], vs9_[d_ - 2]), np.maximum(vs9_[d_ + 1], vs9_[d_ + 2])) - float(sc_[14]); v_ = vs9_[d_]
                    yi_ = row_(d_)[0]; fr[yi_, xs_] = (v_ + (np.maximum(v_, lb9_) - v_) * w_ * (lb9_ < 40.0)).astype(fr.dtype)      # (only where the ground round it is dark: by day a sunlit facet's dark gaps are its own)
        if len(sc_) > 6 and float(sc_[6]) > 0:                              # a 7th number (levels): 7 to 10 rows over the line, a pixel with the face within 3 rows under it (a row there that much over the sky's level) is held
            rf9_ = int(sc_[8]) if len(sc_) > 8 else 3; dt9_ = int(sc_[9]) if len(sc_) > 9 else 10      # (a 9th number: how many rows under it the face is looked for; a 10th: how far over the line, rows)
            vs9_ = {d_: row_(d_)[1] for d_ in range(-dt9_ - 2, -6 + rf9_ + 1)}  # as within 6 rows: no more than the 5th number over the lighter of the pixels just above and under it. At the left of the night view the rock's real
            for d_ in range(-dt9_, -6):                                     # edge stands 7 to 12 rows over the traced line, and the rim's 1 to 2 px dashes there kept 10 to 21 levels over both neighbours (12 s, x 0 to 20); with a dark
                up_, dn_, v_ = vs9_[d_ - 1], vs9_[d_ + 1], vs9_[d_]; fb9_ = (np.max(np.stack([vs9_[d_ + k_].mean(1) for k_ in range(1, rf9_ + 1)]), 0) > sr_.mean(1) + float(sc_[6])).astype(np.float32)[:, None]      # gap of 3 to 6 rows
                                                                            # under them (render 54: 31 to 41 against the sky's 18 to 22, 3 to 5 dots a frame at x 0 to 80, 11 to 13 s), 12 rows over the line and the face 8 under. A star has sky under it
                cl_ = np.clip(v_, np.minimum(up_, dn_) - tc9_, np.maximum(up_, dn_) + tc9_); yi_ = row_(d_)[0]; fr[yi_, xs_] = (v_ + (cl_ - v_) * w_ * fb9_ * (1.0 - ex_(yi_))[:, None]).astype(fr.dtype)
    if len(sc_) > 12 and float(sc_[12]) > 0 and KEEPSKY[0] is not None and SUNDOWN[0] > 0.01:      # (at night only)     # a 12th number (rows) and a 13th (levels): from 7 rows to that many over the line, a light dot or dash 1 to 2 px tall whose neighbours 2 rows
        ks9_, ky9_ = KEEPSKY[0]; ra9_ = int(sc_[11]); t13_ = float(sc_[12])  # above and under are at the sky's level (within 3) is brought to them, unless a star, planet or craft of ours lies within 3 px. Where the rock's
        for _ in range(2):                                                  # real edge stands 15 to 20 rows over the traced line (left of the night view), NASA's rim left a dashed light line there, single pixels 29 to
            vs9_ = {d_: row_(d_)[1] for d_ in range(-ra9_ - 2, -4)}         # 38 against the sky's 17 to 21 (11.1 to 12.9 s, x 0 to 200); a star has the same shape, so ours are known by where we drew them
            for d_ in range(-ra9_, -6):
                nb9_ = np.maximum(np.minimum(vs9_[d_ - 1], vs9_[d_ - 2]), np.minimum(vs9_[d_ + 1], vs9_[d_ + 2])); v_ = vs9_[d_]; yi_ = row_(d_)[0]
                sy9_ = (nb9_.mean(1) < sr_.mean(1) + 3.0).astype(np.float64); kp9_ = ks9_[np.clip(yi_ + int(round(yw_)) - int(ky9_), 0, ks9_.shape[0] - 1), np.clip(xs_ + int(round(ox_)), 0, ks9_.shape[1] - 1)].astype(np.float64)
                fr[yi_, xs_] = (v_ + (np.minimum(v_, nb9_ + t13_) - v_) * w_ * SUNDOWN[0] * (sy9_ * (1.0 - kp9_) * (1.0 - ex_(yi_)))[:, None]).astype(fr.dtype)
    return fr
def place_frame(a_, sx_, sy_):
    """the frame the camera sees, a_ read at (x + sx, y + sy). "place_interp" "kaiser12": a 24-tap sinc in a Kaiser window (beta 7), across and then down, and whole pixels taken: at every
    fraction of a pixel it keeps the detail flat to 0.85 of the finest (0.98 there, 0.86 at 0.9), where Lanczos's 8 taps kept 0.64 and 0.45 at half a pixel and all of it on whole pixels. A thin
    dark thing (a module's legs, 9.3 to 9.9 s) was crisp only on the frames the pan put on whole pixels: every third frame at 9.67 px a frame. Its ringing at a hard step is Lanczos's (13%)"""
    if spec.get("place_interp") != "kaiser12": return cv2.warpAffine(a_, np.float32([[1, 0, -sx_], [0, 1, -sy_]]), (OW, 1920), flags=PLACEI, borderMode=cv2.BORDER_REPLICATE)
    ix_, iy_ = int(math.floor(sx_)), int(math.floor(sy_)); hh_, ww_ = a_.shape[:2]; P_ = 16 + max(0, -iy_, iy_ + 1920 - hh_, -ix_, ix_ + OW - ww_)
    b_ = cv2.sepFilter2D(cv2.copyMakeBorder(a_, P_, P_, P_, P_, cv2.BORDER_REPLICATE), -1, ksinc_(sx_ - ix_), ksinc_(sy_ - iy_), anchor=(11, 11), borderType=cv2.BORDER_REPLICATE)
    return np.ascontiguousarray(b_[iy_ + P_:iy_ + P_ + 1920, ix_ + P_:ix_ + P_ + OW])
def sky_piece(layer, dx, dy, y0r, Hh, c0, c1):
    """the part of a sky layer in view, placed to a fraction of a pixel (placed to whole pixels, the whole sky moved in steps)"""
    fx, fy = 100.0 - dx, 100.0 - dy + EXT + y0r; ix, iy = int(math.floor(fx)), int(math.floor(fy))
    a = np.ascontiguousarray(layer[iy - 3:iy + Hh + 4, ix + c0 - 3:ix + c1 + 4]).astype(np.float32)
    return np.maximum(cv2.warpAffine(a, np.float32([[1, 0, -(3 + fx - ix)], [0, 1, -(3 + fy - iy)]]), (c1 - c0, Hh), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE), 0)
ZTX = [None]; TURNF = {}; ROCKU = [None]; ROCKX = [None]; RKW9 = [None]; ZRO = [None]; SUNDISC = [None]; SUNOUT = [None]; SUNNEU = [None]; SUNGLW = [None]; SUNHAL = [None]; OVALPHA = [None]; EHS = [None]
def turn_flow(i_, nb_):
    """the source's own motion, pixel by pixel, from frame i_ to its neighbour nb_ (kept on disk: several runs share it)"""
    if (i_, nb_) in TURNF: return TURNF[(i_, nb_)]
    p_ = os.path.join(CD, "nf_flow_%s_%d_%d_%d_%d.npy" % (os.path.basename(sys.argv[1]), f0, f1, i_, nb_))
    if not os.path.exists(p_):
        fl_ = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(grey(i_), grey(nb_), None)
        fl_ = cv2.GaussianBlur(fl_, (0, 0), float(spec["turn_flow"].get("sigma", 4.0))); tmp_ = p_ + ".%d.npy" % os.getpid(); np.save(tmp_, fl_.astype(np.float16)); os.replace(tmp_, p_)
    TURNF[(i_, nb_)] = np.load(p_, mmap_mode="r"); return TURNF[(i_, nb_)]
OVF = {}
def over_flow(k_):
    """the astronaut's own motion, pixel by pixel, from his cut frame k_ to the next (kept on disk: several runs share it)"""
    if k_ in OVF: return OVF[k_]
    ov_ = spec["overlay"]; p_ = os.path.join(CD, "nf_ovflow_%s_%d.npy" % (os.path.splitext(ov_["cut"])[0], k_))
    if not os.path.exists(p_):
        g_ = [cv2.cvtColor(np.clip(np.asarray(OVC[q_][..., :3], np.float32) * (np.asarray(OVC[q_][..., 3:4], np.float32) / 255.0), 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY) for q_ in (k_, k_ + 1)]
        fl_ = cv2.GaussianBlur(cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(g_[0], g_[1], None), (0, 0), float(ov_["between"].get("sigma", 2.0)))
        tmp_ = p_ + ".%d.npy" % os.getpid(); np.save(tmp_, fl_.astype(np.float16)); os.replace(tmp_, p_)
    OVF[k_] = np.load(p_).astype(np.float32); return OVF[k_]
OVFIX = {}
def ovc_(k_):
    """his cut frame k_; with "matte_fill" (levels), a hole in its matte where both frames either side hold him by that much more is filled from them: the cut lost the backpack's
    lower edge in frames 52 and 54 (213 and 243 px), and its pale end vanished for a frame and came back below (22.83 and 22.96 s)"""
    if k_ in OVFIX: return OVFIX[k_]
    a_ = np.asarray(OVC[k_], np.float32); mf_ = spec["overlay"].get("matte_fill")
    for mg9_ in spec["overlay"].get("matte_grow", []):                     # "matte_grow" [[x0, y0, x1, y1, from, to], ...]: in that box of his shot, what is lighter than "from" (fully at "to") and touches his matte is taken in.
        x09_, y09_, x19_, y19_ = int(mg9_[0]), int(mg9_[1]), int(mg9_[2]), int(mg9_[3]); lo9_, hi9_ = float(mg9_[4]), float(mg9_[5])      # The backpack's edge is a white strip 10 px wide (lum 226 to 236) beside the dark ground: the cut's matte ran
        lb9_ = a_[y09_:y19_, x09_:x19_, :3].mean(2); nc9_, lc9_ = cv2.connectedComponents((lb9_ > lo9_).astype(np.uint8), connectivity=8)      # through it, taking a different piece of it in each frame (a pale knob that came and went, and the arm's
        tc9_ = np.unique(lc9_[(cv2.dilate((a_[y09_:y19_, x09_:x19_, 3] > 128).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & (lc9_ > 0)])      # light edge jumping 35 px when its frame 48 took in more of it, 22.6 s)
        ad9_ = np.clip((lb9_ - lo9_) / (hi9_ - lo9_), 0, 1) * np.isin(lc9_, tc9_) * 255.0
        if float(ad9_.max()) > 0: a_ = a_.copy(); a_[y09_:y19_, x09_:x19_, 3] = np.maximum(a_[y09_:y19_, x09_:x19_, 3], ad9_)
    if mf_ and 0 < k_ < len(OVC) - 1:
        p_, q_ = np.asarray(OVC[k_ - 1], np.float32), np.asarray(OVC[k_ + 1], np.float32); mn_ = np.minimum(p_[..., 3], q_[..., 3])
        h_ = np.clip((mn_ - a_[..., 3] - float(mf_)) / 20.0, 0, 1)[..., None]
        if float(h_.max()) > 0: a_ = a_.copy(); a_[..., :3] = a_[..., :3] * (1 - h_) + 0.5 * (p_[..., :3] + q_[..., :3]) * h_; a_[..., 3:] = a_[..., 3:] + (mn_[..., None] - a_[..., 3:]) * h_
    for me9_ in spec["overlay"].get("matte_ease", []):                     # "matte_ease" [[x0, y0, x1, y1, half, k0, k1], ...]: in that box of his shot, frames k0 to k1 are each the mean of the frames "half" either side
        ha9_ = int(me9_[4])                                                 # (the colour weighted by the matte). The cut's matte at the backpack's lower edge takes in more of it from frame 48 on, all at once: the edge's
        k09_, k19_ = (int(me9_[5]), int(me9_[6])) if len(me9_) > 6 else (ha9_, len(OVC) - 1 - ha9_)   # pale end jumped 21 px in one frame (22.58 to 22.63 s). Only the frames either side of the step: eased in every frame,
        if max(ha9_, k09_) <= k_ <= min(len(OVC) - 1 - ha9_, k19_):         # the small knob on the arm's edge, whose outline changes from frame to frame, was left half see-through (22.75 to 23.04 s)
            x09_, y09_, x19_, y19_ = int(me9_[0]), int(me9_[1]), int(me9_[2]), int(me9_[3]); wb9_ = [np.asarray(OVC[q_][y09_:y19_, x09_:x19_], np.float32) for q_ in range(k_ - ha9_, k_ + ha9_ + 1)]
            sa9_ = np.sum([w_[..., 3:] for w_ in wb9_], 0); mb9_ = np.concatenate([np.sum([w_[..., :3] * w_[..., 3:] for w_ in wb9_], 0) / np.maximum(sa9_, 1e-3), sa9_ / len(wb9_)], 2)
            mb9_[..., :3] = np.where(sa9_ > 1e-3, mb9_[..., :3], np.asarray(a_[y09_:y19_, x09_:x19_, :3], np.float32))
            fe9_ = np.zeros((y19_ - y09_, x19_ - x09_), np.float32); fe9_[4:-4, 4:-4] = 1.0; fe9_ = cv2.GaussianBlur(fe9_, (0, 0), 2.0)[..., None]
            a_ = a_.copy() if a_.base is not None or not a_.flags.writeable else a_; a_[y09_:y19_, x09_:x19_] = a_[y09_:y19_, x09_:x19_] * (1 - fe9_) + mb9_ * fe9_
    if len(OVFIX) > 6: OVFIX.clear()
    OVFIX[k_] = a_; return a_
def rockM(i):
    """the foreground rock's place in source frame i (in the turn, where the frame shown lies between two source frames, the place between them, given in frame i's terms)"""
    if ROCKU[0] is not None and ROCKU[0][0] == i: return ROCKU[0][1]
    return np.array(ROCK[str(i)], float)
PLACEI = cv2.INTER_LANCZOS4 if spec.get("place_interp") in ("lanczos4", "kaiser12") else cv2.INTER_CUBIC      # "place_interp": the frame placed to a fraction of a pixel with Lanczos (8 by 8) in place of cubic: at half a pixel cubic keeps 80% of the fine detail, Lanczos 91%, and a pan at a third of a pixel a frame made the detail pulse every 3 frames (9.25 to 9.9 s)
def POOLX(l_, r_):
    """what a lamp's pool adds over the ground: "lamp_exposure" "soft" [share]: a smooth maximum (over a share of the ground's level), so the pool fades out where its light falls under the ground's, not in a line"""
    sf_ = (spec.get("lamp_exposure") or {}).get("soft")
    if not sf_: return np.maximum(l_ - r_, 0)
    s_ = float(sf_) * np.maximum(r_, 1.0); return s_ * (np.logaddexp(0.0, (l_ - r_) / s_) - np.logaddexp(0.0, -r_ / s_))
KEEPSKY = [None]; SUNDOWN = [1.0]; ESF = [None]; RC7 = [None]; ZONEW = [None]; TZW = [None]; DPW = [None]; SGP = [None]; SGW = [None]; EARTHW = [None]; ECR = [None]; FLANK = [None]; FLANKN = [None]; CRIM = [None]; SUNSPK = [None]; LENSB = [None]; SUNVIS = [1.0]; SUNPOS = [None]; PLAINLIT = [1.0]
def sky_screen(j):
    """where a point of the sky shows on output frame j, less where it was picked (the stars' layer offset less the window's place)"""
    u = src_pos(j); i = int(min(max(round(u), 0), n - 1)); t = j / FPS; i0_ = int(min(max(math.floor(u), 0), n - 2)); part = (vp[i0_] * (1 - (u - i0_)) + vp[i0_ + 1] * (u - i0_)) - vp[i]
    xw = cam(t) - float(part[0]) if PATH else 0.0; yw = camy(t) - float(part[1]) if PATH else 0.0; sd_ = off(xw + 0.5 * OW, 0.0, i); return np.array([sd_[0] - xw, sd_[1] - yw])
def sky_motion(j):
    """the sky's motion on the output picture at frame j, px a frame"""
    return 0.5 * (sky_screen(min(j + 1, total - 1)) - sky_screen(max(j - 1, 0)))
WIDE9 = [None]
def frame(j):
    """j: output frame number"""
    KEEPSKY[0] = None; SUNDOWN[0] = 1.0; ECR[0] = None                                        # (the Earth drawn in this frame: left over from an earlier frame, its crescent was drawn again where the Earth is not)
    ESF[0] = None; FLANK[0] = None; FLANKN[0] = None; LENSB[0] = None; SUNSPK[0] = None; ROCKU[0] = None; ROCKX[0] = None; RKW9[0] = None; SUNDISC[0] = None; SUNOUT[0] = None; SUNNEU[0] = None; SUNGLW[0] = None; SUNHAL[0] = None; OVALPHA[0] = None; ZRO[0] = None; EHS[0] = None
    u = src_pos(j); i = int(min(max(round(u), 0), n - 1)); t = j / FPS; dx, dy = float(vp[i, 0] - vp[r, 0]), float(vp[i, 1] - vp[r, 1])
    global SKYL
    if SKYFIT is not None: SKYL = np.stack([SKXS, np.interp(SKXS, SKYL0[:, 0], SKYL0[:, 1]) + np.interp(SKXS, SKFB, SKYFIT[i])], 1).astype(np.float32)      # this frame's skyline (see "skyline_fit")
    i0_ = int(min(max(math.floor(u), 0), n - 2)); part = (vp[i0_] * (1 - (u - i0_)) + vp[i0_ + 1] * (u - i0_)) - vp[i]      # between two source frames: the nearer one is used, moved by the part of the camera's move that is missing
    if PATH: xw = cam(t) - float(part[0]); yw = camy(t) - float(part[1]); c0 = int(max(0, math.floor(xw) - PAD)); c1 = int(min(W, math.floor(xw) + OW + PAD + 1))
    else: xw = yw = 0.0; c0, c1 = 0, W
    y0r = max(-EXT, int(math.floor(yw)) - 2) if yw < 0 else 0; y1r = min(H, y0r + 1920 + int(spec.get("rows_margin", 5))) if yw < 0 else H; Hh = y1r - y0r      # ("rows_margin": rows read past the view's bottom when it tilts up: the turn's pixel-by-pixel move reads up to a few rows under the view, and with 5 the last 2 rows read the border and flickered 5 levels frame to frame, 12.08 to 12.75 s) the rows in view: some may lie above the source, in the made sky
    cw = c1 - c0; xx = XX[EXT + y0r:EXT + y1r, c0:c1]; yy = YY[EXT + y0r:EXT + y1r, c0:c1]; rng_ = np.random.default_rng(1000 + j)
    dxr = np.full(cw, dx, np.float32); dyr = np.full(cw, dy, np.float32)
    if SKYTR is not None and spec.get("ridge_track"):                      # the ridge's own motion across the picture: as the tracked base point (on the ridge's face) on its side, as the crest by the Sun on the other, in between in proportion
        rt_ = spec["ridge_track"]; wc_ = np.clip((xx[0] - rt_["x_base"]) / (rt_["x_crest"] - rt_["x_base"]), 0, 1).astype(np.float32)
        dxr = ((1 - wc_) * dx + wc_ * float(SKYTR[i, 0] - SKYTR[r, 0])).astype(np.float32); dyr = ((1 - wc_) * dy + wc_ * float(SKYTR[i, 1] - SKYTR[r, 1])).astype(np.float32)
        if MIDTR is not None:                                               # with a middle track: from the base to it, and from it to the crest by the Sun, each in proportion
            xm_ = float(rt_["mid"]["x"]); xs_ = np.array([rt_["x_base"], xm_, rt_["x_crest"]], np.float32)
            dxr = np.interp(xx[0], xs_, [dx, float(MIDTR[i, 0] - MIDTR[r, 0]), float(SKYTR[i, 0] - SKYTR[r, 0])]).astype(np.float32); dyr = np.interp(xx[0], xs_, [dy, float(MIDTR[i, 1] - MIDTR[r, 1]), float(SKYTR[i, 1] - SKYTR[r, 1])]).astype(np.float32)
    o8 = src(i, max(y0r, 0), y1r, c0, c1)
    if y0r < 0:                                                             # sky above the source: the tone of the source's own top rows, thinning upward, with the same grain
        base = cv2.blur(src(i, 0, 8, c0, c1).astype(np.float32).mean(0)[None], (61, 1))[0]; fall = np.exp(yy[:-y0r, :1] / 900.0)
        ext = base[None] * fall[..., None] + rng_.normal(0, 1.6, (-y0r, cw, 1)).astype(np.float32); o8 = np.vstack([np.clip(ext, 0, 255).astype(np.uint8), o8])
    if EARTH is not None:                                                   # the source's Earth out, ours in, in the source picture itself, so everything after treats it as part of the shot
        ecx, ecy = float(ETR[i, 0]) - c0, float(ETR[i, 1]) - y0r; ncx, ncy = float(ETS[i, 0] + EOFF[0]) - c0, float(ETS[i, 1] + EOFF[1]) - y0r; er = spec["earth"]["r"]      # where the source has it; where ours goes
        if spec["earth"].get("with_sky") and spec.get("discs"): os_ = off(0.5 * (c0 + c1), 0.0, i); ncx, ncy = float(spec["discs"][0][0]) + os_[0] - c0, float(spec["discs"][0][1]) + os_[1] - y0r      # (moved as the sky piece its night side is drawn in: by its own track it stood up to 4 px off its night side, which showed as a ring outside the crescent)
        ea_, eb_, ec_, ed_ = int(max(min(ecx, ncx) - er - 44, 0)), int(min(max(ecx, ncx) + er + 44, cw)), int(max(min(ecy, ncy) - er - 44, 0)), int(min(max(ecy, ncy) + er + 44, Hh))
        if eb_ > ea_ and ed_ > ec_:
            reg = o8[ec_:ed_, ea_:eb_].astype(np.float32); rr_ = np.hypot(xx[ec_:ed_, ea_:eb_] - c0 - ecx, yy[ec_:ed_, ea_:eb_] - y0r - ecy); ring = (rr_ > er + 24) & (rr_ < er + 40); skyc = reg[ring].mean(0) if ring.any() else np.array([14, 10, 8], np.float32)
            hole = np.clip((er + 19 - rr_) / 4.0, 0, 1)[..., None]; skyc = np.array(spec["earth"]["hole_fill"], np.float32)[::-1] if spec["earth"].get("hole_fill") else skyc; reg = reg + (skyc[None, None] + rng_.normal(0, 1.6, reg.shape[:2] + (1,)).astype(np.float32) - reg) * hole
            ecol, eal = EARTH; hs = ecol.shape[0] / 2.0; Me = np.float32([[1, 0, ncx - ea_ - hs], [0, 1, ncy - ec_ - hs]]); pc = cv2.warpAffine(ecol, Me, (eb_ - ea_, ed_ - ec_), flags=cv2.INTER_LINEAR); pa = cv2.warpAffine(eal, Me, (eb_ - ea_, ed_ - ec_), flags=cv2.INTER_LINEAR)[..., None]
            o8[ec_:ed_, ea_:eb_] = np.clip(reg * (1 - pa) + pc, 0, 255).astype(np.uint8); ECR[0] = (pc, ea_, eb_, ec_, ed_)
    if spec.get("dark_clean"):                                              # the source carries a lens effect of thin, faint, slanting streaks, a few levels bright, which show in the sky and on the mountain's dark face as scratches.
        dc = spec["dark_clean"]; md = cv2.medianBlur(o8, int(dc.get("size", 9))); lm_ = cv2.cvtColor(md, cv2.COLOR_BGR2GRAY).astype(np.float32); l0_ = cv2.cvtColor(o8, cv2.COLOR_BGR2GRAY).astype(np.float32)      # Where the picture is dark and a pixel differs only a little from its surroundings' middle value, it takes that value: thin faint lines go,
        wd_ = np.clip((dc.get("below", 70.0) - lm_) / 12.0, 0, 1) * np.clip((dc.get("faint", 14.0) - np.abs(l0_ - lm_)) / 5.0, 0, 1)      # smooth shading stays, and anything clearly brighter (a lit ridge line, the crescent) is left alone
        o8 = np.clip(o8 * (1 - wd_[..., None]) + md * wd_[..., None], 0, 255).astype(np.uint8)
    o = o8.astype(np.float32); lum = cv2.cvtColor(o8, cv2.COLOR_BGR2GRAY).astype(np.float32)
    dark = (lum < SKYMAX[:, c0:c1]).astype(np.uint8); _, lab = cv2.connectedComponents(dark, connectivity=4); top = np.unique(lab[0][dark[0] > 0]); sky = np.isin(lab, top) & (dark > 0)       # the sky: the dark that reaches the top edge
    if SKYL is not None: sky &= yy < (np.interp(xx[0] - dxr, SKYL[:, 0], SKYL[:, 1]) + np.interp(xx[0] - dxr, np.arange(W), SKYM) + dyr)[None]      # nothing below the traced skyline is sky, however dark it is
    if VEIL is not None:
        sc_ = spec["sky_clean"]; sox, soy = off(spec["stars"]["sun_xy"][0], spec["stars"]["sun_xy"][1], i); rsun = np.hypot(xx - spec["stars"]["sun_xy"][0] - sox, yy - spec["stars"]["sun_xy"][1] - soy); fl_ = np.array(sc_.get("floor", [8.0, 6.0, 6.0]), np.float32)
        kv_ = 1.0 / (1.0 + (rsun / sc_.get("core", 75.0)) ** 2); wv_ = (1.0 - kv_).astype(np.float32)      # close round the Sun a glow stays, because a lens does make one: all of it at the Sun, half at "core" pixels from it, a twentieth at four times that. The rest comes off everything, sky and ground alike (it is laid over both),
        vv_ = np.stack([np.interp(rsun, RB, VEIL[i, :, c_]) for c_ in range(3)], -1).astype(np.float32); o = np.maximum(o - (vv_ - fl_) * (wv_ * sc_.get("amount", 1.0))[..., None], 0)
        drop_ = key("sun_drop", t) if spec.get("sun_drop") else 0.0
        if spec.get("sun_height") and SKYL is not None:                      # "sun_height": the same, given as the height of the Sun's centre above the skyline where it stands, in pixels of this frame (the source frame and the traced skyline do not sit exactly as the reference frame has them, so a drop given in the reference frame's pixels missed the crest by up to 25 px)
            dxs_ = float(np.interp(spec["stars"]["sun_xy"][0] + sox, xx[0], dxr)); dys_ = float(np.interp(spec["stars"]["sun_xy"][0] + sox, xx[0], dyr))
            drop_ = float(np.interp(spec["stars"]["sun_xy"][0] + sox - dxs_, SKYL[:, 0], SKYL[:, 1]) + dys_ - 6.5 - key("sun_height", t) - spec["stars"]["sun_xy"][1] - soy)      # (6.5 px: the sky starts that far above the traced line)
        # "sun_drop": how far below the source's place the Sun stands, in pixels, through the take. A ridge's shadow can only grow over the plain if the Sun sinks toward that ridge; the source's Sun never moves.
        rdr_ = np.hypot(xx - spec["stars"]["sun_xy"][0] - sox, yy - spec["stars"]["sun_xy"][1] - soy - drop_) if (drop_ or spec.get("sun_height")) else rsun; kd_ = 1.0 / (1.0 + (rdr_ / sc_.get("core", 75.0)) ** 2)      # So the sky is drawn with the Sun where the shadow says it is (the ridge hides whatever of it is below the skyline)
        SUNPOS[0] = (float(spec["stars"]["sun_xy"][0] + sox), float(spec["stars"]["sun_xy"][1] + soy + drop_))      # where the Sun is drawn, on the wide picture
        vis_ = 1.0                                                          # how much of the Sun's disc is above the ridge, as a part of it. There is no air on the Moon: every glow round the Sun is made in the lens, by the part of the Sun the lens sees
        if spec.get("sun_height") and SKYL is not None: hh_ = float(np.clip(key("sun_height", t) / float(sc_.get("disc", 28.0)), -1, 1)); vis_ = (1.0 - (np.arccos(hh_) - hh_ * np.sqrt(1.0 - hh_ * hh_)) / np.pi) ** 0.45; SUNVIS[0] = vis_ ** (1 / 0.45)      # (to the power 0.45: the glow is drawn in the picture's levels, which follow light to about that power)
        rdv_ = rdr_ * (1.0 + (float(sc_.get("core_squeeze", 1.0)) - 1.0) * np.clip((120.0 - rdr_) / 90.0, 0, 1))      # "core_squeeze": the measured glow drawn tighter near the Sun only, so what is blown out is about the disc and a little lens spread, not twice the disc (the outer glow is unchanged)
        sky0_ = fl_ + (np.stack([np.interp(rdv_, RB, VEIL[i, :, c_]) for c_ in range(3)], -1).astype(np.float32) - fl_) * (kd_ * vis_)[..., None] if (drop_ or spec.get("sun_height")) else fl_ + (vv_ - fl_) * kv_[..., None]      # the sky near the Sun, as the glow alone would have it: smooth, without the source's coloured lens spots and streaks
        sline = (np.interp(xx[0] - dxr, SKYL[:, 0], SKYL[:, 1]) + dyr)[None]; above = np.clip((sline - 5.0 - yy) / 3.0, 0, 1) * (xx[0] - dx >= spec.get("skyline_near_x", 1170) - 60)[None]      # the sky itself holds nothing but that glare, the source's coloured lens spots and its streaks: all of it above the traced line is set to black
        for (px, py, pr) in spec.get("discs", []): eox, eoy = off(px, py, i); above = above * np.clip((np.hypot(xx - px - eox, yy - py - eoy) - pr - 8.0) / 3.0, 0, 1)      # (not the Earth)
        sw_s = np.maximum(sky.astype(np.float32), above) * (1.0 if (spec.get("sun_drop") or spec.get("sun_height")) else np.clip((rsun - 30.0) / 30.0, 0, 1))
        tz9_ = np.clip((yy - sline + 3.0) / 3.0, 0, 1).astype(np.float32) * sw_s if sc_.get("strip_as_face") else 0.0      # "strip_as_face": NASA's sky reaches a few px under the traced line (4.5 rows on average left of the Sun at 24.96 s), where the face is drawn.
        skf9_ = sky0_ + (fl_ - sky0_) * tz9_[..., None] if sc_.get("strip_as_face") else sky0_     # Those rows took the glow as sky, then the face's fill, but neither the sky's floor (left off what is drawn as terrain) nor the glow laid over the ground:
        o = o * (1 - sw_s[..., None]) + skf9_ * sw_s[..., None]             # a dark stepped line along the crest left of the Sun, 3 to 16 levels under both sides (22.5 to 24.96 s). They are drawn as face throughout: no glow as sky, the ground's glow over them
        gk_ = np.clip(8.0 * np.maximum(kv_, 1.0 / (1.0 + (rdr_ / sc_.get("core", 75.0)) ** 2)), 0, 1)[..., None]; o = o + (o.mean(2, keepdims=True) - o) * gk_ * sc_.get("neutral", 0.7)      # what is left of the glow is made white: it was blue
        if sc_.get("disc"):                                                 # the Sun itself: a white disc of its true size (0.53 degrees) with the bright bloom a lens gives it, drawn on sky only
            tb_ = vis_ * float(sc_.get("bloom_amp", 150.0)) * np.exp(-(rdr_ / (float(sc_.get("bloom_w", 1.9)) * float(sc_["disc"]))) ** 2)      # the bright bloom close round the disc: on the sky, so the crest cuts it flat with the disc, and only a little of it over the ridge
            dsc = 255.0 * np.clip((float(sc_["disc"]) - rdr_) / 3.0 + 1.0, 0, 1) + tb_; o = np.maximum(o, np.minimum(o + dsc[..., None], 255.0) * sw_s[..., None])
            if sc_.get("core_white"): SUNDISC[0] = ((np.clip((float(sc_["disc"]) - 2.0 - rdr_) / 1.5, 0, 1) * sw_s).astype(np.float32), c0, y0r)      # (its core, for "core_white" at the finish)
            if sc_.get("disc_neutral"): SUNNEU[0] = ((np.clip((float(sc_["disc"]) + 2.0 - rdr_) / 4.0, 0, 1) * sw_s).astype(np.float32), c0, y0r)      # (the whole disc, for "disc_neutral")
            if sc_.get("glow_neutral"): SUNGLW[0] = ((np.clip((float(sc_["disc"]) + float(sc_["glow_neutral"][0]) - rdr_) / 8.0, 0, 1) * sw_s).astype(np.float32), c0, y0r)      # (the glow round it, for "glow_neutral")
            if sc_.get("halation_neutral"): SUNHAL[0] = (np.clip((float(sc_["disc"]) + float(sc_["halation_neutral"][0]) - rdr_) / float(sc_["halation_neutral"][1]), 0, 1).astype(np.float32), c0, y0r)      # (round the disc, over sky and ground alike, for "halation_neutral")
            LENSB[0] = vis_ * 26.0 * np.exp(-(rdr_ / (5.5 * float(sc_["disc"]))) ** 2) + tb_ * sc_.get("bloom_spill", 0.2) * (1 - sw_s) if vis_ > 0.002 else None      # the wide glare over everything
            if LENSB[0] is not None and (spec.get("sun_drop") or spec.get("sun_height")): LENSB[0] = LENSB[0] + ((sky0_ - fl_).mean(2) * (1 - sw_s + tz9_))      # the wide glow drawn on the sky (the measured lens glare) goes over the ground in front of the Sun too, not only up to the crest
            if LENSB[0] is not None and spec.get("sun_spikes"):             # the same lens that gives every lamp a four-pointed star gives the Sun one too, far longer: [length in px, level]
                sl_, sv_ = spec["sun_spikes"]; ex_ = np.abs(xx - spec["stars"]["sun_xy"][0] - sox); ey_ = np.abs(yy - spec["stars"]["sun_xy"][1] - soy - drop_)
                scx_, scy_ = spec["stars"]["sun_xy"][0] + sox, spec["stars"]["sun_xy"][1] + soy + drop_; out_ = max(xw - scx_, scx_ - (xw + OW), yw - scy_, scy_ - (yw + 1920), 0.0); inf_ = float(np.exp(-(out_ / (5.5 * float(sc_["disc"]))) ** 2)) if spec.get("sun_spikes_out") == "glow" else float(np.clip(1.0 - out_ / 30.0, 0, 1))      # ("sun_spikes_out" "glow": outside the picture they fade with the Sun's distance from it as the wide glow does. Cut within 30 px, they went from 28 levels to none as the disc slid out while the glow at the edge still read 255 to 115, 1.0 to 1.42 s and 21.33 to 21.58 s.) Otherwise only while the Sun's image falls on the picture: from outside it drew a hairline across the sky
                SUNSPK[0] = (float(scx_), float(scy_), float(inf_ * vis_ * sv_), float(sl_))      # (where its level-long arm runs, for "skyline_level" to leave alone)
                LENSB[0] = LENSB[0] + inf_ * vis_ * sv_ * (np.exp(-ex_ / sl_) * np.exp(-(ey_ / 2.0) ** 2) + np.exp(-ey_ / (0.6 * sl_)) * np.exp(-(ex_ / 2.0) ** 2))      # its bloom is the lens's: laid over the finished picture, sky and ground alike (so it spills over the crest), in proportion to the part of the disc in view
        if sc_.get("flank") and spec.get("ground_top"):                     # the unlit flank of the far ridge, between the skyline and the plain: in the source it is the sky's glare plus about a dozen levels of its own light, with no texture. What is left on it after
            gt_ = np.array(spec["ground_top"], np.float32); fk = np.clip((yy - sline - 2.0) / 4.0, 0, 1) * np.clip((np.interp(xx[0] - dx, gt_[:, 0], gt_[:, 1])[None] + dy + 30.0 - yy) / 30.0, 0, 1) * np.clip((xx[0] - dx - spec.get("skyline_near_x", 1170) + 300.0) / 300.0, 0, 1)[None]; FLANK[0] = fk; FLANKN[0] = fk if not sc_["flank"].get("night_all") else np.clip((yy - sline - 2.0) / 4.0, 0, 1) * np.clip((np.interp(xx[0] - dx, gt_[:, 0], gt_[:, 1])[None] + dy + 30.0 - yy) / 30.0, 0, 1)      # the glare comes off is uneven (the glare is not quite round) and tinted.
            l_ = o @ np.array([0.114, 0.587, 0.299], np.float32); fk = fk * np.clip((sc_["flank"].get("dark_under", 70.0) - cv2.GaussianBlur(l_, (0, 0), 2.0)) / 20.0, 0, 1) * wv_      # Its dark parts are made even and grey at the level of its own light; its sunlit parts are left as they are
            lv_ = np.minimum(l_, float(sc_["flank"].get("level", 19.0))); o = o + (lv_[..., None] - o) * fk[..., None]
        if sc_.get("dark_neutral", 0) > 0:                                  # the glare is not quite the same everywhere at one distance from the Sun, so taking it off leaves dark things a little tinted (brown where too much blue went). What is dark is made grey
            l_ = (o @ np.array([0.114, 0.587, 0.299], np.float32))[..., None]; o = o + (l_ - o) * (np.clip((80.0 - l_) / 40.0, 0, 1) * sc_["dark_neutral"] * wv_[..., None])
        o = o.astype(np.float32); lum = (o @ np.array([0.114, 0.587, 0.299], np.float32)).astype(np.float32)
    ng, glab, st, _ = cv2.connectedComponentsWithStats((~sky).astype(np.uint8), connectivity=4); big = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    gm = np.isin(glab, [c for c in range(1, ng) if c == big or st[c, cv2.CC_STAT_TOP] > 0]).astype(np.float32)   # the ground: everything that is not sky, except what touches the top edge
    for (px, py, pr) in spec.get("protect", []): ox_, oy_ = off(px, py, i); cv2.circle(gm, (int(round(px + ox_ - c0)), int(round(py + oy_ - y0r))), int(pr), 0.0, -1)      # the Earth or the Sun in the sky: never touched
    if spec.get("ground_top") and not (FRONT and FRONT.get("ridge_face_first")):      # nothing above this line is ground the shadow can reach (the flank of a far ridge is higher and keeps its light)
        gt = np.array(spec["ground_top"], np.float32); above = yy < np.interp(xx[0] - dx, gt[:, 0], gt[:, 1])[None] + dy
        if spec.get("ground_top_from"): xa_, xb_ = spec["ground_top_from"]; u_ = np.clip((xx[0] - dx - xa_) / (xb_ - xa_), 0, 1); gm = gm * (1 - (u_ * u_ * (3 - 2 * u_))[None] * above)      # the rule comes in gradually across the picture, so it leaves no edge
        else: gm[above] = 0.0
    if SKYL is not None and spec.get("sky_clean"): gm = gm * np.clip((yy - ((np.interp(xx[0] - dxr, SKYL[:, 0], SKYL[:, 1]) + dyr)[None]) + 3.0) / 3.0, 0, 1)      # nothing above the traced skyline is ground, however bright the source is there (its glare round its own Sun was taken for ground and darkened at night)
    ground = np.maximum(cv2.GaussianBlur(gm, (0, 0), 2.0), gm)
    if spec.get("defringe", 0) > 0:                                        # the source's lens effect puts thin green, purple and orange rims on hard edges; a film lens does this far less
        mx_ = o.max(2); sat_ = (mx_ - o.min(2)) / np.maximum(mx_, 1.0); edge = cv2.dilate((np.abs(cv2.Sobel(lum, cv2.CV_32F, 1, 0, ksize=3)) + np.abs(cv2.Sobel(lum, cv2.CV_32F, 0, 1, ksize=3)) > 90).astype(np.float32), EL7)
        o = o + (lum[..., None] - o) * (np.clip((sat_ - 0.25) / 0.2, 0, 1) * edge * ground * spec["defringe"])[..., None]
    farw = 1.0
    if spec.get("highlight"):                                               # the brightest sunlit ground is brought down a little (above "from", by "slope"): its texture was close to white, where nothing can be seen, and the Sun has to be the brightest thing in the picture
        hl = spec["highlight"]; l_ = (o @ np.array([0.114, 0.587, 0.299], np.float32)).astype(np.float32)
        if hl.get("edge_keep"):                                             # "edge_keep" (levels): the broad brightness leaves out what differs by much more than this (an edge-keeping blur).
            lb9_ = cv2.bilateralFilter(l_, 0, float(hl["edge_keep"]), float(hl.get("base_px", 6.0)))      # Read through a plain blur, a dark thing
            if hl.get("edge_near"): lg9_ = cv2.GaussianBlur(l_, (0, 0), hl.get("base_px", 6.0)); lb9_ = lg9_ + (lb9_ - lg9_) * near_edge(l_, hl["edge_near"], float(hl["edge_near"][2]))      # ("edge_near" [from, full, px]: only near a hard edge; on open ground the plain blur, which keeps the ground's texture as before)
            l_ = lb9_
        else: l_ = cv2.GaussianBlur(l_, (0, 0), hl.get("base_px", 6.0))      # pulled it down beside itself, and the plain there was brought down less: a light outline round every mast panel, rock and rover in the sun (15 to 20 levels, 0 to 2.6 s and 16.5 to 20.5 s)
        o = o - (np.clip(l_ - hl["from"], 0, None) * (1 - hl["slope"]) * ground)[..., None]      # taken off the broad brightness only, as the same amount from all three colours: the fine detail on top keeps its full strength
    if spec.get("chroma_soft", 0) > 0:                                      # the Moon's ground is grey: colour that changes from one pixel to the next on it is the source's lens effect (yellow and purple rims on every small ridge, strongest toward the corners).
        l3_ = (o @ np.array([0.114, 0.587, 0.299], np.float32))[..., None]; c_ = o - l3_; o = l3_ + c_ + (cv2.GaussianBlur(c_, (0, 0), spec["chroma_soft"]) - c_) * ground[..., None]      # Colour is kept only as it varies over a few pixels and more; brightness is untouched
    if spec.get("chroma_edge"):                                             # "chroma_edge" [gradient, px]: on the ground, a pixel on a strong edge between dark and light takes the colour of the ground either side of the edge (read
        ce_ = spec["chroma_edge"]; l4_ = (o @ np.array([0.114, 0.587, 0.299], np.float32)).astype(np.float32); g4_ = cv2.GaussianBlur(l4_, (0, 0), 1.0); gm4_ = np.hypot(cv2.Sobel(g4_, cv2.CV_32F, 1, 0), cv2.Sobel(g4_, cv2.CV_32F, 0, 1)) / 8.0      # over "px", the edge's own
        e4_ = cv2.GaussianBlur(cv2.dilate(np.clip(gm4_ / float(ce_[0]), 0, 1).astype(np.float32), np.ones((5, 5), np.uint8)), (0, 0), 1.0) * ground; k4_ = 1.0 - e4_      # pixels left out). NASA's edges carry its lens's warm rim: along the near mound against sunlit soil the edge read red
        c4_ = o - l4_[..., None]; cw4_ = cv2.GaussianBlur(c4_ * k4_[..., None], (0, 0), float(ce_[1])) / np.maximum(cv2.GaussianBlur(k4_, (0, 0), float(ce_[1])), 1e-3)[..., None]      # minus blue +15 (90th percentile +22), the soil beside it +4 and the mound -2 (18.8 to 20.2 s)
        o = l4_[..., None] + c4_ + (cw4_ - c4_) * e4_[..., None]
    if spec.get("clarity"):                                                 # the ground's and the base's own fine detail drawn more firmly, at several sizes. Each size's detail is held under "limit" levels, so a hard edge (a module against its shadow, the skyline) gets no halo.
        cw_ = ground                                                        # This is only safe on frames whose noise has been taken out first (fuse_frames.py); on single frames it draws the noise more firmly too
        if spec["clarity"].get("far"): fa_ = spec["clarity"]["far"]; farw = fa_["amount"] + (1 - fa_["amount"]) * np.clip((yy - dy - fa_["above_y"]) / fa_.get("soft", 150.0), 0, 1); cw_ = ground * farw      # the far hillside is drawn from a stretched texture in the source (long level streaks): it gets less, so the streaks are not what is drawn out
        o = np.clip(o + clarity(o, spec["clarity"]) * cw_[..., None], 0, 255)
    SELEV[0] = sun_elev(t); deep = key("deep", t); ang, rad_s, along_s, ridge_s = shadow_coord(xx, yy, i)                         # 0 = to the right along the horizon, 90 = straight down
    rel = 0.0
    if RELIEF:                                                              # the ground's own relief, read from its shading in the source: brighter than its surroundings = turned to the Sun
        l1 = cv2.GaussianBlur(lum, (0, 0), 1.6); l2 = blur_big(lum, 16.0); l3 = blur_big(lum, 60.0); rel = RELIEF * np.clip(0.6 * (l1 - l2) / np.maximum(l2, 24.0) + 0.9 * (l2 - l3) / np.maximum(l3, 24.0), -1.0, 1.0)
        if spec.get("edge_relief_soft"): rel = cv2.GaussianBlur(rel, (0, 0), float(spec["edge_relief_soft"]))      # (where bright ground meets something dark this jumps from one end of its range to the other, and cut the shadow's edge there as with a knife)
    if FING:                                                                # each bit of ground looks back along its ray to one place on that skyline
        sgx, sgy = FING["sun_ground"][0] + dx, FING["sun_ground"][1] + dy; phi = np.degrees(np.arctan2(yy - sgy, sgx - xx))
        rel = rel + FING["deg"] * np.interp(phi, FX, FT).astype(np.float32) * np.clip((np.hypot(xx - sgx, yy - sgy) - FING.get("near", 500.0)) / FING.get("grow", 1100.0), 0, 1)      # far ground under the Sun is seen too edge-on for the streaks to show
    if FRONT and isinstance(rel, np.ndarray): rel = rel * np.clip(ang / float(FRONT.get("rel_grow", 60.0)), 0, 1)      # a peak lengthens the ridge's shadow by a part of its length: the lobes (and the ground's own relief) grow with the distance from the foot, and are nothing at the foot itself
    CRESTH[0] = None
    if FRONT and FRONT.get("camera_height") and FRONT.get("crest_profile") and SKYL is not None:      # the crest is not one height: each bit of ground is shaded by the crest point up-ray from it (toward the point under the Sun), as high as the traced skyline is there. A higher part casts a longer shadow, so the edge follows the crest's own profile, not a level line
        df_, D_, Hc_, ppd_, yf_, yh_, yt_ = cam_model(); hx_, hy_ = float(SUNG[0]) + dx, float(SUNG[1]) + dy; yD_ = hy_ + ppd_ * math.degrees(math.atan(1.0 / D_))
        xc_ = hx_ + (xx - hx_) * (yD_ - hy_) / np.maximum(yy - hy_, 1.0); cy0_ = float(np.interp(FRONT["sun_x"], SKYL[:, 0], SKYL[:, 1]))
        dpx_ = np.clip(cy0_ - np.interp(xc_ - dx, SKYL[:, 0], SKYL[:, 1]), -float(FRONT["crest_profile"]), float(FRONT["crest_profile"]))
        CRESTH[0] = (D_ * np.tan(np.radians(dpx_ / ppd_))).astype(np.float32)
    m = shade(ang, rad_s, t, rel, along_s)
    if ridge_s is not None: m = np.where(ridge_s, 0.0, m).astype(np.float32)      # the ridge itself (above its foot) follows "crest_dark" below
    if ROCK and spec["overlay"]["rock"].get("in_sun"):                       # the rock by the camera stands above the plain: when the plain is in the ridge's shadow it is still in the sunlight the camera itself is in (the camera sees the Sun). Its lit top keeps its light
        rk_ = rock_mask(i, c0, y0r, float(spec["overlay"]["rock"]["in_sun"]), 0.0, m.shape)
        if rk_.max() > 0 and y1r == H:                                      # the rock itself, not the plain beside it: the dark that reaches the bottom of the picture inside the traced outline, and the lit rim just above that dark
            if spec["overlay"]["rock"].get("in_sun_ref"):                      # (decided once, on the reference frame, and carried with the rock's tracked motion: decided on each frame, a dark patch of plain joining the rock's dark for some frames lit 100 px of plain beside it, on and off)
                if INSUN[0] is None:
                    rr_ = rock_mask(r, 0.0, 0.0, float(spec["overlay"]["rock"]["in_sun"]), 0.0, (H, W)); nk, kl, ks, _ = cv2.connectedComponentsWithStats(((cv2.GaussianBlur(grey(r).astype(np.float32), (0, 0), 1.5) < 60.0) & (rr_ > 0.5)).astype(np.uint8), connectivity=4); ids_ = np.unique(kl[-1])
                    INSUN[0] = cv2.dilate(np.isin(kl, [c for c in ids_ if c != 0 and ks[c, cv2.CC_STAT_AREA] > 4000]).astype(np.uint8), np.ones((2 * int(spec["overlay"]["rock"].get("in_sun_rim", 26)) + 1, 7), np.uint8)).astype(np.float32) * rr_
                Ai_ = np.vstack([np.array(ROCK[str(i)], np.float64), [0, 0, 1]]) @ np.linalg.inv(np.vstack([np.array(ROCK[str(r)], np.float64), [0, 0, 1]])); Ai_ = Ai_[:2].copy(); Ai_[:, 2] -= [c0, y0r]
                dkk_ = cv2.warpAffine(INSUN[0], Ai_, (m.shape[1], m.shape[0]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0) * rk_
            else:
                nk, kl, ks, _ = cv2.connectedComponentsWithStats(((cv2.GaussianBlur(lum, (0, 0), 1.5) < 60.0) & (rk_ > 0.5)).astype(np.uint8), connectivity=4); ids_ = np.unique(kl[-1])
                dkk_ = cv2.dilate(np.isin(kl, [c for c in ids_ if c != 0 and ks[c, cv2.CC_STAT_AREA] > 4000]).astype(np.uint8), np.ones((2 * int(spec["overlay"]["rock"].get("in_sun_rim", 26)) + 1, 7), np.uint8)).astype(np.float32) * rk_
            rockw_ = cv2.GaussianBlur(np.maximum(dkk_, rock_mask(i, c0, y0r, -10.0, 0.0, m.shape)), (0, 0), 3.0)      # (everything under the traced line is rock, its sunlit facets too; above the line only what touches its dark)
            rh_ = spec["overlay"]["rock"].get("rim_hold")
            if rh_ and t >= float(rh_["from_t"]):                           # "rim_hold": once the Sun starts down the rock's lit parts get no brighter than they were then. NASA's camera closes in on the rock there and its rim lights up in the source
                kh_ = int(min(max(round(src_pos(int(round(float(rh_["from_t"]) * FPS)))), 0), n - 1))      # (about 65 to 150 to 220 on its left part, 20.9 to 22.6 s), which here is while the Sun sinks: the rim brightened 2.6 times as the Sun went
                Ah_ = np.vstack([np.array(ROCK[str(i)], np.float64), [0, 0, 1]]) @ np.linalg.inv(np.vstack([np.array(ROCK[str(kh_)], np.float64), [0, 0, 1]])); Ah_ = Ah_[:2].copy()
                Ah_[:, 2] -= [c0, y0r]
                cap_ = cv2.dilate(cv2.warpAffine(np.ascontiguousarray(F[kh_]).astype(np.float32), Ah_, (m.shape[1], m.shape[0]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE), np.ones((5, 5), np.uint8))      # (that frame carried with the rock's tracked motion; widened 2 px so a rim lit in both is untouched)
                wh_ = (rockw_ * np.clip((lum - float(rh_.get("from_level", 70.0))) / 30.0, 0, 1)).astype(np.float32)[..., None]
                o = o + (np.minimum(o, cap_) - o) * wh_
            rl_ = spec["overlay"]["rock"].get("rim_lift")
            if rl_ and float(rl_["from_t"]) <= t < float(rl_["to_t"]):      # ("fade_in" s: eased in from from_t; begun in one frame, the rim lit up at once at 21.0 s, its brightest pixels up 17 to 40 levels)
                # "rim_lift" {from_t, to_t, level}: as the rock comes into the frame its rim is lifted to how it is at to_t (carried with the rock's tracked motion). NASA's rim lights up as its camera closes in
                kl_ = int(min(max(round(src_pos(int(round(float(rl_["to_t"]) * FPS)))), 0), n - 1))      # (65 to 150 on its left part, 20.9 to 22 s): it lit up again while the Sun sank, with the whole disc above the crest (the rim's brightest 1% 58 to 118, 21.25 to 22 s)
                Al_ = np.vstack([np.array(ROCK[str(i)], np.float64), [0, 0, 1]]) @ np.linalg.inv(np.vstack([np.array(ROCK[str(kl_)], np.float64), [0, 0, 1]])); Al_ = Al_[:2].copy(); Al_[:, 2] -= [c0, y0r]
                lc_ = cv2.warpAffine(np.ascontiguousarray(F[kl_]).astype(np.float32), Al_, (m.shape[1], m.shape[0]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
                if rh_ and t >= float(rh_["from_t"]):                       # (that level held down by "rim_hold" as the live rim is from to_t on: lifted to the source's own rim, it switched off in one frame at to_t, 155 to 94)
                    lc_ = lc_ + (np.minimum(lc_, cap_) - lc_) * (rockw_ * np.clip((cv2.cvtColor(lc_, cv2.COLOR_BGR2GRAY) - float(rh_.get("from_level", 70.0))) / 30.0, 0, 1)).astype(np.float32)[..., None]
                wl_ = (rockw_ * np.clip((lc_.mean(2) - float(rl_.get("level", 60.0))) / 30.0, 0, 1) * (float(np.clip((float(rl_["to_t"]) - t) / float(rl_["fade"]), 0, 1)) if rl_.get("fade") else 1.0) * (float(np.clip((t - float(rl_["from_t"])) / float(rl_["fade_in"]), 0, 1)) if rl_.get("fade_in") else 1.0)).astype(np.float32)[..., None]; o = o + (np.maximum(o, lc_) - o) * wl_      # ("fade": eased out over its last seconds; ended in one frame, the hold took 2 to 3 levels off the lit slope below the rim at once)
            fe8_ = spec["overlay"]["rock"].get("face_extend")
            if fe8_ and float(rockw_.max()) > 0.5:                          # "face_extend" {reach, dark, join, ridge}: as NASA's camera closes in, the rock's left face and the lit ridge beside it come into view left of the traced line
                b8_ = (rockw_ > 0.5).astype(np.uint8); ol8_ = cv2.GaussianBlur(o @ K3_, (0, 0), 2.0); rc8_ = np.zeros_like(b8_); rch8_ = int(fe8_.get("reach", 80))      # (the track moves the line flat, the rock is not flat). Counted as plain, they were drawn as plain in the ridge's shadow at night:
                for s8_ in range(0, rch8_ + 1, 4): rc8_[:, :b8_.shape[1] - s8_] |= b8_[:, s8_:]      # the face a dark band and NASA's lit ridge a thin pale line beside it that never dimmed as the Sun went (49 to 50, 22 to 24.96 s).
                rc8_ = rc8_ & (1 - b8_)                                     # So: what lies within reach to the rock's left, darker than "dark" of the plain there and joined to the rock, is rock, and so is the lit ridge between it and the rock
                if rc8_.any():
                    pl8_ = float(np.percentile(ol8_[rc8_ > 0], 75)); dk8_ = cv2.morphologyEx(((ol8_ < float(fe8_.get("dark", 0.5)) * pl8_) & (rc8_ > 0)).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
                    nl8_, lb8_ = cv2.connectedComponents(dk8_ | b8_, connectivity=8); kp8_ = np.unique(lb8_[b8_ > 0]); fc8_ = (np.isin(lb8_, kp8_[kp8_ > 0]) & (dk8_ > 0)).astype(np.uint8)      # (tracks across the plain, thin, are opened away first)
                    if fc8_.any():
                        jn8_ = int(fe8_.get("join", 31)); ex8_ = cv2.morphologyEx(fc8_ | b8_, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (jn8_, jn8_))) & (1 - b8_) & (cv2.dilate(fc8_, np.ones((jn8_, jn8_), np.uint8)) > 0)
                        ew8_ = cv2.GaussianBlur(ex8_.astype(np.float32), (0, 0), 3.0) * (1.0 - rockw_)
                        if float(ew8_.max()) > 0.05:
                            lu8_ = o @ K3_; rf8_ = float(np.percentile(lu8_[(rockw_ > 0.5) & (lu8_ > float(fe8_.get("ridge", 40.0)))], 99.5)) if ((rockw_ > 0.5) & (lu8_ > float(fe8_.get("ridge", 40.0)))).any() else float(fe8_.get("ridge", 40.0))
                            bd8_ = float(np.median(lu8_[(rockw_ > 0.5) & (lu8_ < float(fe8_.get("ridge", 40.0)))])) if ((rockw_ > 0.5) & (lu8_ < float(fe8_.get("ridge", 40.0)))).any() else float(fe8_.get("ridge", 40.0))
                            wr8_ = np.clip((lu8_ - float(fe8_.get("lit", 120.0))) / 40.0, 0, 1); tg8_ = wr8_ * np.minimum(lu8_, rf8_) + (1 - wr8_) * np.minimum(lu8_, bd8_)      # its lit ridge (NASA's level over "lit") held to the level the rock's own held rim reaches (settled: the rim held to its look at 20.5 s), and dimmed with it as the Sun goes;
                            o = o + (o * (tg8_ / np.maximum(lu8_, 1.0))[..., None] - o) * ew8_[..., None]      # the face itself, turned from the Sun like the rock's body, to the body's own level (NASA lit it 59 to 90 against the body's 23: left so, it was a smooth pale wedge), so the dark fill gives it the body's grain
                            ROCKX[0] = cv2.GaussianBlur(ex8_.astype(np.float32), (0, 0), 3.0)      # (joined to the rock as a union, not the larger of the two: each was partial along the ridge between them, the larger only half,
                            rockw_ = np.clip(rockw_ + ew8_, 0, 1).astype(np.float32)            # and that half drew the ridge as plain in full sunlight, a pale line that never dimmed: 46 to 52 against 25 to 41, 22 to 25 s)
            RKW9[0] = (rockw_, c0, y0r)
            if spec["overlay"].get("cast_shadow", {}).get("rock_close"):         # "rock_close" px: the body (under the traced line) and the face beside it ("face_extend") were each partial along the seam between them,
                kc9_ = int(spec["overlay"]["cast_shadow"]["rock_close"]); RKW9[0] = (cv2.morphologyEx(np.ascontiguousarray(rockw_, np.float32), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kc9_, kc9_))), c0, y0r)      # their sum 0.75 to 0.8 there: a fifth of the rock's lit ridge (140 to 156 before his shadow) showed through it as a thin line, 5 to 16 over the face (22 to 25 s)                                     # (what this frame counts as rock, for the figure's shadow: see "rock_weight")
            rl9_ = rockw_
            if spec["overlay"]["rock"].get("base_ramp") and t < float(spec["overlay"]["rock"]["base_ramp"][1]):      # "base_ramp" [px, until s]: below the traced line the outline is only carried on straight to the picture's edge, and there it crossed the ground
                rl9_ = rockw_ * rock_base_ramp(i, c0, y0r, -10.0, float(spec["overlay"]["rock"]["base_ramp"][0]), m.shape)      # the camera stands on: lit as the rock, a hard edge swept across that slope at 3.5 to 5.7 s. Ground there rises toward the camera, and the Sun's disc spans most of its rise: it comes into the light over that many px
            m = m * (1 - rl9_) + (rl9_ * float(in_light(np.float32(1.0 - SUNVIS[0]))) if spec["overlay"]["rock"].get("by_disc") else 0.0)      # "by_disc": it has as much of the Sun as shows above the ridge: half the disc hidden, half the light (mixed as light)
    if spec.get("crest_edge"):                                              # where the high ground's light ends: not a level line drawn with a ruler but an edge that follows the ground, lower where a slope faces the Sun, and a few pixels soft
        ce = spec["crest_edge"]; up_ = np.clip((vp[i, 1] + ce.get("ragged", 1.2) * rel - yy) / ce.get("soft", 10.0) + 0.5, 0, 1)
        m = np.maximum(m * (1 - up_), crest_dark(t) * np.maximum(up_, (((ang >= 0) & (ang < 6)) if ridge_s is None else ridge_s).astype(np.float32))) * ground
    else: m[ang < 0] = 0.0; m = np.maximum(m, crest_dark(t) * (ang < 6)) * ground
    if ridge_s is not None and FRONT.get("ridge_face_first", False) and SKYL is not None:      # the ridge's face, between its foot and its crest. It faces away from the Sun, so only its facets turned to the Sun are lit (the source's bright patches on it),
        sk_ = (np.interp(xx[0] - dxr, SKYL[:, 0], SKYL[:, 1]) + dyr)[None]; ft_ = (np.interp(xx[0] - dxr, GT_[:, 0], GT_[:, 1]) + dyr)[None]      # and each loses the Sun when the crest behind it hides it: the shadow climbs the face from its foot (at the same moment as the plain's foot, "h_foot")
        qf_ = np.clip((ft_ - yy) / np.maximum(ft_ - sk_, 8.0), 0, 1); wv_f = 1.0 + 0.12 * np.sin((xx - dx) / 97.0 + 0.7) + 0.07 * np.sin((xx - dx) / 41.0 + 2.1) + 0.05 * np.sin((xx - dx) / 17.0 + 4.0)      # to the crest, which keeps the light until the Sun reaches it; at dawn it comes down the same way. (The edge wanders a little along the face: it is the outline of the crest behind)
        hfe_ = float(front_threshold(np.array([0.0]))[0]) if FRONT.get("camera_height") else FRONT["h_foot"]      # (the face at its foot goes dark with the plain there: with the plain's threshold from the camera's height and the face's from the old one, a lit spur stood over a dark plain)
        hth_ = hfe_ * (1.0 - qf_) ** FRONT.get("face_power", 1.5) * (1.0 + (wv_f - 1.0) * np.minimum(qf_ * 3.0, 1.0)); sh_h = key("sun_height", t); sfh_ = 4.0 + 0.08 * hth_      # (no wander at the very foot, where it meets the plain's edge exactly) sh_h = key("sun_height", t); sfh_ = 4.0 + 0.08 * hth_
        if FRONT.get("disc_penumbra"): mf_ = in_light(disc_hidden((sh_h - hth_) / float(spec["sky_clean"].get("disc", 28.0))))      # how much of the Sun's disc the crest behind it hides
        else: mf_ = np.clip((hth_ - sh_h) / sfh_ + 0.5, 0, 1); mf_ = mf_ * mf_ * (3 - 2 * mf_)
        m = np.where(ridge_s, mf_, m).astype(np.float32) * ground
    CRIM[0] = None
    if spec.get("crest_rim") and SKYL is not None and SUNPOS[0] is not None and SUNG is not None and FRONT and FRONT.get("camera_height"):      # "crest_rim" {above, below, slope_px}: the crest's top, lit or not as its own slope allows. Where the camera sees the
        cr_ = spec["crest_rim"]; ppd_ = float(spec["stars"].get("px_per_deg", 105.0)); skr_ = (np.interp(xx[0] - dxr, SKYL[:, 0], SKYL[:, 1]) + dyr).astype(np.float32)      # skyline, the ground turns away from it: that line is lit only if the Sun stands above the plane
        sks_ = cv2.GaussianBlur(skr_[None], (0, 0), float(cr_.get("slope_px", 25.0)), borderType=cv2.BORDER_REPLICATE)[0]; sl_ = np.gradient(sks_).astype(np.float64)      # through the line of sight and the skyline's own direction. Close to the Sun's bearing that is
        ev_ = np.radians((float(SUNG[1]) + dy - sks_) / ppd_); dl_ = np.radians((float(SUNPOS[0][0]) - xx[0]) / ppd_)      # the Sun standing above the crest as the camera sees it (no lit rim on a crest the Sun has set behind: there is no air to light one);
        def ab_(e_):                                                        # farther off, a skyline that falls toward the Sun's side turns its top to the Sun and keeps a lit rim, one that rises toward it does not.
            ns_ = -np.tan(ev_) * math.cos(e_) * np.cos(dl_) + sl_ * math.cos(e_) * np.sin(dl_) + math.sin(e_); return np.degrees(np.arcsin(np.clip(ns_ / np.sqrt(np.tan(ev_) ** 2 + sl_ ** 2 + 1.0), -1, 1)))
        el9_ = sun_elev(t); ns9_ = np.array(cr_.get("night_sun", [[0.0, 90.0]]), np.float64)      # "night_sun" [[t, degrees], ...]: the Sun's true height through the night, where it is lower than the track above (held just under the crest all night, the rim
        if ns9_[0, 0] <= t <= ns9_[-1, 0]: el9_ = min(el9_, float(np.interp(t, ns9_[:, 0], ns9_[:, 1])))      # stayed lit all night; near 85 degrees south the Sun sinks to about 4.5 degrees under the horizon at midnight, and no ground in view is sunlit then)
        an_ = ab_(math.radians(el9_)); a0_ = ab_(math.radians((float(FRONT["camera_height"]["h_src"]) + FRONT["crest_px"]) / ppd_))      # the Sun's height over that plane now, and NASA's (whose light the source's rim shows)
        fr_ = np.where(a0_ > 0.05, np.clip((1.0 - disc_hidden(an_ / 0.265)) * np.maximum(an_, 0.1) / np.maximum(a0_, 0.1), 0, 1), 1.0) * (1.0 - disc_hidden((el9_ + float(cr_.get("far_dip", 0.0))) / 0.265))      # (and only the part of the disc above the
        # ground beyond the crest, which falls away from it no lower than "far_dip" degrees under the horizon)      # its light: the part of the disc above that plane, at the slant it falls at (as the sine of its height), against NASA's
        SUNDOWN[0] = float(np.clip(2.0 * disc_hidden((el9_ + float(cr_.get("far_dip", 0.0))) / 0.265), 0, 1))      # (1 all night, until half the Sun's disc is over the far ground: with the share itself the rim's dots came back at 12.79 s, before the rim relit)
        mr_ = in_light(np.float32(1.0) - fr_.astype(np.float32))[None]; ab2_, bl2_ = float(cr_.get("above", 16.0)), float(cr_.get("below", 5.0))
        wbd_ = (np.clip((yy - (skr_[None] - ab2_)) / 2.0, 0, 1) * np.clip((skr_[None] + bl2_ - yy) / 2.0, 0, 1) * (1.0 - sky.astype(np.float32))).astype(np.float32)      # the crest's own pixels round the traced line (the source's rim stands up to 16 px above it in places; the sky is left out)
        wbd_ = wbd_ * (np.hypot(xx - SUNPOS[0][0], yy - SUNPOS[0][1]) > float(spec["sky_clean"].get("disc", 28.0)) + 4.0)
        m = (m + (mr_ - m) * wbd_).astype(np.float32); CRIM[0] = (wbd_, mr_, skr_)
    # ground that is sunlit takes the shadow colour. What is already dark stays: the black foreground as it is; an old shadow of an
    # object is raised to the level of the ground around it, because with the Sun gone there is nothing left to cast it.
    # The few pixels where dark and sunlit meet are a mix, and the source has thin coloured rims there, so they are filled in from both sides.
    lb = cv2.GaussianBlur(lum, (0, 0), 1.0); wb = np.clip((lb - 48.0) / 20.0, 0, 1); dm = (lb < 58.0).astype(np.uint8)
    if spec.get("old_shadow_rel"):                                          # a shadow is dark for where it lies: on the far plain NASA's shadows are lighter (70 of 255 against ground at 170) and were taken for lit ground, which the night then dimmed to black.
        bgl_ = cv2.GaussianBlur(cv2.dilate(cv2.GaussianBlur(lum, (0, 0), 3.0), np.ones((31, 31), np.uint8)), (0, 0), 15.0); rr_ = lb / np.maximum(bgl_, 1.0); r0_ = float(spec["old_shadow_rel"])      # So darkness is also judged against the lit ground close by
        wb = np.minimum(wb, np.clip((rr_ - r0_ + 0.06) / 0.12, 0, 1) * (bgl_ > 90.0) + (bgl_ <= 90.0)); dm = np.maximum(dm, ((rr_ < r0_) & (bgl_ > 90.0)).astype(np.uint8))
    if spec.get("old_shadow_black"):                                        # "old_shadow_black" [level, px]: NASA's black (the slope by the camera, under "level") and "px" round it are not part of any old shadow. A shadow on the plain
        ob9_ = spec["old_shadow_black"]; dm = (dm * (cv2.dilate((lb < float(ob9_[0])).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(ob9_[1]) + 1,) * 2)) == 0)).astype(np.uint8)      # touching that black thinly in one frame was judged with it as one huge patch and left unfilled, and filled in the next: a patch at the bottom edge rose 8 to 17 levels in one frame (7.42 s). NASA's black there reads 7 to 14 with a grey rim to about 28, its shadows 22 to 53
    if spec.get("old_shadow_bottom") and y1r == H:                         # "old_shadow_bottom" [rows, share]: in the last rows of the source, what is darker than that share of the lit ground close by is old shadow too. A shadow
        osb_ = spec["old_shadow_bottom"]; bgb_ = cv2.GaussianBlur(cv2.dilate(cv2.GaussianBlur(lum, (0, 0), 3.0), np.ones((31, 31), np.uint8)), (0, 0), 15.0)      # leaving the picture leaves by its dark core first: its half-lit rim (70 to 108 against
        rwb_ = np.zeros_like(dm); rwb_[-int(osb_[0]):] = 1
        if spec.get("old_shadow_black"): ob8_ = spec["old_shadow_black"]; rwb_ = rwb_ * (cv2.dilate((lb < float(ob8_[0])).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(ob8_[1]) + 1,) * 2)) == 0)      # (NASA's black kept out, as above)
        shb_ = float(osb_[1])
        if len(osb_) > 2: shb_ = np.zeros((dm.shape[0], 1), np.float32) + float(osb_[1]); shb_[-int(osb_[0]):, 0] = np.linspace(float(osb_[1]), float(osb_[2]), int(osb_[0]))      # a 3rd number: the share rises to that at the last row. At 0.65 throughout, the rim's last pixels read 0.67 to 0.69 in one frame (filled at 0.56 to 0.59 in the frame before) and went 10 levels dark for that frame (7.38 and 7.79 s); rising row by row, no row is cut off from the one above
        dm = np.maximum(dm, ((lb < shb_ * bgb_) & (bgb_ > 90.0) & (rwb_ > 0)).astype(np.uint8))      # ground at 186) was over the dark limit and within reach of no filled core, and stayed dark for one frame: 10 to 19 levels in the last rows, 6.9 to 8.2 s
    nc, dl, dst, _ = cv2.connectedComponentsWithStats(dm, connectivity=4); small = np.isin(dl, [c for c in range(1, nc) if dst[c, cv2.CC_STAT_AREA] < SMALL]).astype(np.float32) * ground
    arE_ = dst[:, cv2.CC_STAT_AREA].astype(np.float64)
    if spec.get("old_shadow_whole"):                                        # "old_shadow_whole": a dark patch cut by the edge of the part in view is judged by its size in the whole source frame. Judged by the part in view, the dark slope by the camera
        bdg_ = np.zeros(nc, bool); bdg_[np.unique(dl[0])] = True; bdg_[np.unique(dl[-1])] = True; bdg_[np.unique(dl[:, 0])] = True; bdg_[np.unique(dl[:, -1])] = True; bdg_[0] = False      # shrank below the limit as the camera moved and was lifted in one frame (7.29 s),
        bdg_ &= arE_ < SMALL * (1 + float(spec.get("old_shadow_band", 0.0)))      # and two patches at the bottom joined and parted at the edge (4.92 s). In the whole frame they are one dark foreground, far over the limit, all through
        if bdg_.any():
            gF_ = cv2.GaussianBlur(grey(i), (0, 0), 1.0); dmF_ = (gF_ < 58).astype(np.uint8)
            if spec.get("old_shadow_black"): dmF_ = (dmF_ * (cv2.dilate((gF_ < float(spec["old_shadow_black"][0])).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(spec["old_shadow_black"][1]) + 1,) * 2)) == 0)).astype(np.uint8)      # (the same black taken out of the whole frame: there the patch still joined the slope)
            ncF_, dlF_, dsF_, _ = cv2.connectedComponentsWithStats(dmF_, connectivity=4); aF_ = dsF_[:, cv2.CC_STAT_AREA].astype(np.float64); aF_[0] = 0.0
            ya_ = max(y0r, 0); crop_ = np.full((Hh, cw), 1e9); crop_[ya_ - y0r:] = aF_[dlF_[ya_:y1r, c0:c1]]; sel_ = bdg_[dl]; eff_ = np.zeros(nc); np.maximum.at(eff_, dl[sel_], crop_[sel_])
            arE_ = np.where(bdg_, np.maximum(arE_, eff_), arE_)
        small = np.isin(dl, [c for c in range(1, nc) if arE_[c] < SMALL]).astype(np.float32) * ground
    if spec.get("old_shadow_band"):                                         # "old_shadow_band": a dark patch counts as an old shadow by degrees across this share either side of the size limit (where patches join or part in view, the change is spread)
        bd_ = float(spec["old_shadow_band"]); wsz_ = np.clip((SMALL * (1 + bd_) - arE_) / (2 * bd_ * SMALL), 0, 1).astype(np.float32); wsz_[0] = 0.0
        small = wsz_[dl] * ground
    mx = o.max(2); sat = (np.clip(((mx - o.min(2)) / np.maximum(mx, 1.0) - 0.22) / 0.2, 0, 1) * np.maximum(wb, cv2.dilate(small, EL7)))[..., None]; on = o + (lum[..., None] - o) * sat      # strong colour on grey ground, and on small dark things such as posts (the source's lens fringes them blue and red), is an artefact; large dark things keep the colour the lens glare gives them
    soft = cv2.bilateralFilter(on, int(spec["lift_bilateral"][0]), float(spec["lift_bilateral"][1]), float(spec["lift_bilateral"][2])) if spec.get("lift_bilateral") else cv2.GaussianBlur(on, (0, 0), float(spec.get("lift_soft", 1.4))); on_n = on      # what an old shadow is raised from: smoothed, because raising it raises its noise too ("lift_bilateral" [size, levels, px] smooths only what differs by less than "levels", so the edges of things in it stay sharp)
    if spec.get("night_rims"):                                              # a module's edge that catches the Sun is a thin bright rim in the source. Dimmed like everything else it stayed a pale outline round each module at night, with no Sun left to make it.
        nr = spec["night_rims"]; l_ = on @ np.array([0.114, 0.587, 0.299], np.float32); dv_ = l_ - cv2.GaussianBlur(l_, (0, 0), float(nr.get("size", 4.0))); lp_ = float(nr.get("limit", 18.0))      # In the night's version of the picture, what stands out brighter than its surroundings is held to "limit" levels;
        pos_ = np.maximum(dv_, 0) - lp_ * np.tanh(np.maximum(dv_, 0) / lp_); near_ = cv2.GaussianBlur(cv2.dilate((pos_ > 4.0).astype(np.float32), EL7), (0, 0), 1.5); neg_ = np.maximum(-dv_, 0) - lp_ * np.tanh(np.maximum(-dv_, 0) / lp_)
        on_n = on - pos_[..., None] + (neg_ * near_)[..., None]              # (the thin dark line that sharpening and the source's own shading leave beside such a rim goes with it: alone it outlined every module like a pencil). Lamp light still shows the rims: the lamps stand on the Sun's side
    lit = on_n * K[None, None]; ws = wb * ground; nlm = lit.mean(2)
    gl = level_of(nlm * ws, ws, 22.0); dk = blur_big(soft.mean(2) * small, 22.0) / np.maximum(blur_big(small, 22.0), 1e-3)
    lift = 1 + (np.clip(gl / np.maximum(dk, 1.0), 1.0, 2.4) - 1) * cv2.GaussianBlur(small, (0, 0), 1.0)
    if spec.get("hollows"):                                                 # two kinds of old shadow. The ground's own small hollows ("max_px" and under): with the Sun gone they are ground like the ground round them, so they are raised further ("lift") and take
        hw = spec["hollows"]; ar_ = dst[:, cv2.CC_STAT_AREA]; tiny = np.clip((2.0 * hw["max_px"] - ar_) / hw["max_px"], 0, 1).astype(np.float32)[dl] * (dl > 0) * small; tb = cv2.GaussianBlur(tiny, (0, 0), 1.0); ob = cv2.GaussianBlur(small - tiny, (0, 0), 1.0)      # the night ground's own colour (left as they were, they stood out as olive blotches with black cores on the blue ground). A patch between "max_px" and twice that is treated as part one, part the other, so a patch whose size wavers from frame to frame does not jump.
        rt_ = gl / np.maximum(dk, 1.0); lift = 1 + (np.clip(rt_, 1.0, hw.get("lift", 3.5)) - 1) * tb + (np.clip(rt_, 1.0, hw.get("object_lift", 2.4)) - 1) * (cv2.GaussianBlur(ob, (0, 0), hw["object_soft"]) if hw.get("object_soft") else ob)      # The shadows of things that stand on the ground ("object_lift"): lamps on masts now light the yard from the Sun's side, so those shadows are still cast, and are raised less.
        hv_ = np.clip(blur_big(ws, 22.0) / 0.1, 0, 1); cg_ = blur_big(lit * ws[..., None], 22.0) / np.maximum(blur_big(nlm * ws, 22.0), 1e-3)[..., None]; soft = soft + (soft.mean(2, keepdims=True) * cg_ - soft) * (np.clip(tb + ob, 0, 1) * hv_)[..., None]      # both kinds take the night ground's colour: the source's small shadows are greyer than its large ones, and showed as grey patches on blue ground
    night = (lit * wb[..., None] + soft * (lift * (1 - wb))[..., None]) * deep
    FILL = None
    if spec.get("shadow_fill"):                                             # the Sun's old shadows on the ground. NASA's are already about as dark as the night's ground (0.24 of lit ground), so at night they did not stand out by their level: they stood out
        sf = spec["shadow_fill"]; ok_ = [c for c in range(1, nc) if arE_[c] < SMALL and dst[c, cv2.CC_STAT_WIDTH] >= sf.get("flat", 1.6) * dst[c, cv2.CC_STAT_HEIGHT] and (dst[c, cv2.CC_STAT_TOP] + dst[c, cv2.CC_STAT_HEIGHT] < Hh - 2 or dst[c, cv2.CC_STAT_HEIGHT] < sf.get("bottom_max_h", 0))]      # ("bottom_max_h": a low, flat shadow cut by the picture's bottom edge is still a shadow; the test was meant for the tall rock by the camera. As the camera rose a module's shadow touched the edge from 11.08 to 12.96 s and was left dark, with a hard edge)      # as smooth patches with no texture and a dark rim, in the shape of the Sun's shadows. A shadow on the ground is a dark patch wider than tall (a post is taller than wide) that does not reach the bottom (the dark rock does)
        shm_ = np.isin(dl, ok_).astype(np.float32)
        if spec.get("old_shadow_band"):                                     # the same by degrees: size, flatness, and the height of a patch cut by the bottom edge
            ar0_ = dst[:, cv2.CC_STAT_AREA].astype(np.float32); hh0_ = np.maximum(dst[:, cv2.CC_STAT_HEIGHT], 1).astype(np.float32); ww0_ = dst[:, cv2.CC_STAT_WIDTH].astype(np.float32)
            wfl_ = np.clip((ww0_ / hh0_ - sf.get("flat", 1.6)) / 0.4 + 0.5, 0, 1); bot_ = (dst[:, cv2.CC_STAT_TOP] + dst[:, cv2.CC_STAT_HEIGHT]) >= Hh - 2
            wbt_ = np.where(bot_, np.clip((float(sf.get("bottom_max_h", 0)) - hh0_) / 60.0 + 0.5, 0, 1), 1.0)
            if sf.get("bottom_any_shape"): wfl_ = np.where(bot_, 1.0, wfl_)      # "bottom_any_shape": a patch cut by the picture's bottom edge is not judged by its shape: what is left in view of a shadow leaving the picture is any shape (one
            wok_ = (wsz_ * wfl_ * wbt_).astype(np.float32); wok_[0] = 0.0       # 162 px across left as pieces of 67, 23 and 15 px, too tall for "flat", and the bottom rows darkened 8 levels in one frame, 7.63 s; again 4.6 levels at 7.83 s)
            if sf.get("min_px"): wok_ = (wok_ * np.where(bot_ & bool(sf.get("bottom_any_shape")), 1.0, np.clip((ar0_ - float(sf["min_px"][0])) / float(sf["min_px"][1]), 0, 1))).astype(np.float32); wok_[0] = 0.0      # (with "bottom_any_shape", nor by its size: what is left in view of an old shadow leaving the picture shrinks below the size limit, lost its fill there and darkened the last rows by 4 to 16 levels in small spots, 6.9 to 8.2 s)      # "min_px" [from, over]: a patch counts by degrees from that many px over that many more. A fleck of 3 to 10 px beside a module's legs (NASA's noise at the darkness limit) read 0.75 wide for its height in one frame and 2.0 in the next: taken as a flat old shadow and widened by "reach_px", a 25 px blob came and went every third frame there, a dark figure seeming to walk (9.3 to 9.9 s)
            if sf.get("join_px"):                                           # "join_px": a dark patch within that many px of an accepted old shadow is taken with it, whatever its own shape. Where a thin light gap parted them for a frame,
                ac9_ = (wok_[dl] > 0.9).astype(np.uint8); jp9_ = int(sf["join_px"]); nb9_ = cv2.dilate(ac9_, np.ones((2 * jp9_ + 1, 2 * jp9_ + 1), np.uint8)) > 0      # the patch was judged alone (89 by 60 px: too tall for "flat") and held a module's dark hull
                tc9_ = np.unique(dl[nb9_ & (ac9_ == 0) & (dl > 0)]); wok_[tc9_] = np.maximum(wok_[tc9_], wsz_[tc9_] * wbt_[tc9_]); wok_[0] = 0.0      # 13% darker than the frames either side, its right side a straight edge (9.875 s)
            shm_ = wok_[dl]
        zg9_ = None; ZRO[0] = None; ZTX[0] = None
        for zn_ in sf.get("zones", []):                                     # "zones": places traced on the reference frame where the Sun's shadows are lighter than the "dark" test catches ({"poly": [[x, y], ...], "rel": 0.6}): there a pixel darker than "rel" of the sunlit ground close by is shadow. (Judged that way everywhere, it also took the modules' grey hulls for shadows.)
            pr_ = np.array(zn_["poly"], np.float32); gr_ = T[r, 1::2]; ka_ = int(np.argmin(np.hypot(gr_[:, 0] - pr_[:, 0].mean(), gr_[:, 1] - pr_[:, 1].mean())))      # it moves with the tracked lamp nearest to it (the vanishing point's motion is not the motion of things at this depth)
            pz_ = pr_ + (T[i, 2 * ka_ + 1] - T[r, 2 * ka_ + 1]).astype(np.float32) - np.float32([c0, y0r]); bx0_, by0_ = int(max(pz_[:, 0].min() - 40, 0)), int(max(pz_[:, 1].min() - 40, 0)); bx1_, by1_ = int(min(pz_[:, 0].max() + 40, cw)), int(min(pz_[:, 1].max() + 40, Hh))
            if bx1_ - bx0_ < 8 or by1_ - by0_ < 8: continue
            zm_ = np.zeros((by1_ - by0_, bx1_ - bx0_), np.uint8); cv2.fillPoly(zm_, [np.round(pz_ - np.float32([bx0_, by0_])).astype(np.int32)], 1)
            lz_ = lum[by0_:by1_, bx0_:bx1_]; bgz_ = cv2.GaussianBlur(cv2.dilate(cv2.GaussianBlur(lz_, (0, 0), 3.0), np.ones((31, 31), np.uint8)), (0, 0), 15.0)
            zp_ = ((cv2.GaussianBlur(lz_, (0, 0), 1.0) < zn_.get("rel", 0.6) * bgz_) & (zm_ > 0)).astype(np.uint8)
            if zn_.get("gain"):                                             # "gain": the fill's level there, against the plain round it. The far rover's old shadow took in the darker ground in the rover's own shade above it and stayed 2 levels under the plain below (4%): its outline still showed
                zg9_ = np.ones_like(shm_) if zg9_ is None else zg9_; zg9_[by0_:by1_, bx0_:bx1_] = np.maximum(zg9_[by0_:by1_, bx0_:bx1_], 1.0 + (float(zn_["gain"]) - 1.0) * (np.clip(cv2.GaussianBlur(zm_.astype(np.float32), (0, 0), float(zn_["gain_soft"])) * 2.0 - 0.5, 0, 1) if zn_.get("gain_soft") else np.clip(cv2.GaussianBlur(cv2.dilate(zm_, np.ones((15, 15), np.uint8)).astype(np.float32), (0, 0), 6.0) * 1.5, 0, 1)))      # ("gain_soft" px: inside the zone only, eased over that; spread 15 px past it, the fill's soft rim below it stood 2.5 to 3 levels over the plain)
            if zn_.get("reach"): zp_ = cv2.dilate(zp_, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(zn_["reach"]) + 1,) * 2))      # "reach" px: the zone's shadow taken that much further out (the far rover's light shadow has a soft rim the test leaves: its outline still showed)
            if zn_.get("reach_down"):                                       # "reach_down" px: and that much further down only. The night's relief, added back from NASA's frame, has a light lobe on the lit side of the old shadow's sharp lower edge:
                rd_ = int(zn_["reach_down"]); kd_ = np.zeros((2 * rd_ + 1, 3), np.uint8); kd_[:rd_ + 1] = 1; zp0_ = zp_.copy(); zp_ = cv2.dilate(zp_, kd_)
                if zn_.get("gain_core") and zg9_ is not None:                # "gain_core": the zone's gain is held to its old shadow; the strip below is filled at the level round it. With the gain, that strip
                    st9_ = cv2.GaussianBlur(((zp_ > 0) & (zp0_ == 0)).astype(np.float32), (0, 0), 1.5); zg9_[by0_:by1_, bx0_:bx1_] = 1.0 + (zg9_[by0_:by1_, bx0_:bx1_] - 1.0) * (1.0 - st9_)      # stood 2 to 3 levels over the plain (rows 1348 to 1354, 22 s)      # under the far rover a light band 8 to 10 px wide, 2.5 to 3 levels over the plain on both sides of it (22 to 25 s)
            shm_[by0_:by1_, bx0_:bx1_] = np.maximum(shm_[by0_:by1_, bx0_:bx1_], zp_.astype(np.float32))
            if zn_.get("relief_off"):                                       # "relief_off": in the strip "reach_down" adds (and the old shadow's last 2 rows) the source's own relief is not added back at night. Its old shadow's sharp
                ZRO[0] = np.zeros_like(shm_) if ZRO[0] is None else ZRO[0]; ZRO[0][by0_:by1_, bx0_:bx1_] = np.maximum(ZRO[0][by0_:by1_, bx0_:bx1_], ((zp_ > 0) & ~(cv2.erode(zp0_, np.ones((5, 1), np.uint8)) > 0)).astype(np.float32) if zn_.get("reach_down") else zp_.astype(np.float32))      # lower edge, drawn out, was a light band 2.5 to 3 levels over the plain (22 to 25 s)
            if zn_.get("relief_match"):                                     # "relief_match" [largest gain]: see after the night's relief
                ZTX[0] = np.zeros_like(shm_) if ZTX[0] is None else ZTX[0]; ZTX[0][by0_:by1_, bx0_:bx1_] = np.maximum(ZTX[0][by0_:by1_, bx0_:bx1_], cv2.GaussianBlur(zp_.astype(np.float32), (0, 0), 1.5)); ZTX.append(float(zn_["relief_match"])) if len(ZTX) < 2 else None
        om9_ = None
        if sf.get("off_objects") and spec.get("long_shadows", {}).get("objects"):      # "off_objects": the traced things standing on the plain (modules, vehicles, the lander) are not ground, and their dark sides are not old shadows: none of the fill goes on them.
            if OBJM[0] is None: OBJM[0] = ls_objects().astype(np.float32)      # Judged patch by patch in each frame, a module's dark end beside a lamp was taken for an old shadow in single frames and filled lighter (11.42 and 12.08 s: the lamp's glow rose 5 to 10% for a frame)
            Xg9_, Yg9_ = ground_to_ref(i, xx, yy); om9_ = np.clip(cv2.remap(OBJM[0], Xg9_.astype(np.float32), Yg9_.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0.0), 0, 1)
            if isinstance(sf["off_objects"], list):                        # [from, to]: within the traced outline only what is lighter than these levels in NASA's frame is the thing itself. The outline is drawn loosely round a cluster and takes in the ground under it
                oo9_ = sf["off_objects"]; om9_ = (om9_ * np.clip((cv2.GaussianBlur(lum, (0, 0), 1.0) - float(oo9_[0])) / (float(oo9_[1]) - float(oo9_[0])), 0, 1)).astype(np.float32)      # (the gaps between the legs, the old shadow below them): left unfilled there, that ground kept the Sun's pattern at night, pale gaps ringed with dark lines like a pencil drawing (10 to 14 s, lower left). NASA's hulls in shade are 37 to 57 there, the shadow under them 19 to 23
                if len(oo9_) > 2:                                           # a 3rd number: nor the outline's last rows above its lower edge, which runs along the feet. The shadow's top rows just under the feet are 35 to 39 there, as light as a hull, and its sharp edge against a gap between the legs is 4 to 70:
                    kb9_ = int(oo9_[2]); dn9_ = np.zeros_like(om9_); dn9_[:-kb9_] = om9_[kb9_:]; om9_ = np.minimum(om9_, dn9_)      # neither is told from a hull by its level (the lamp-lit ground between them showed as pale panes ringed by a dark line)
                if len(oo9_) > 3:                                           # a 4th number: nor within that many px of NASA's deepest shadow (under the 1st level). Where sunlit ground under a module meets its shadow inside the outline, the sharp edge between them
                    rd9_ = int(oo9_[3]); nd9_, ld9_, sd9_, _ = cv2.connectedComponentsWithStats((lum < float(oo9_[0])).astype(np.uint8), connectivity=8); bd9_ = (sd9_[:, cv2.CC_STAT_AREA] >= int(oo9_[4] if len(oo9_) > 4 else 1)).astype(np.uint8); bd9_[0] = 0      # stayed as a dark line with a light one beside it (12 s, under the round node at lower left)
                    om9_ = (om9_ * (1.0 - cv2.dilate(bd9_[ld9_], cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * rd9_ + 1,) * 2)).astype(np.float32))).astype(np.float32)      # a 5th: only a dark patch of that many px or more counts (a ground shadow). A 9 px fleck on the end of the module beside the edge lamp, in the frames NASA repaired before them, brought back its one-frame glow (11.42, 12.08 s)
            shm_ = (shm_ * (1.0 - om9_)).astype(np.float32)
        sh_ = cv2.GaussianBlur(cv2.dilate(shm_, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(sf.get("reach_px", 3)) + 1,) * 2)).astype(np.float32), (0, 0), 1.5 + 0.3 * sf.get("reach_px", 3)) * ground
        if om9_ is not None: sh_ = (sh_ * (1.0 - np.clip(cv2.GaussianBlur(om9_, (0, 0), 1.0), 0, 1))).astype(np.float32)      # "reach_px": how far past the dark the fill goes (a shadow's soft edge is wider than its dark core)
        if sh_.max() > 0:
            gm_ = np.hypot(cv2.Sobel(lb, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(lb, cv2.CV_32F, 0, 1, ksize=3)); sh_ = sh_ * np.clip(1.0 - (cv2.GaussianBlur(gm_ * (1 - np.maximum(small, cv2.dilate(shm_, np.ones((9, 9), np.uint8)).astype(np.float32))), (0, 0), 2.0) - 60.0) / 80.0, 0, 1)      # (the shadow's own soft edge is not such an edge)      # (the hard edge of a thing standing in its own shadow is kept)
            hp_ = lum - cv2.GaussianBlur(lum, (0, 0), float(sf.get("texture_px", 3.0))); okl_ = wb * (1 - np.clip(cv2.dilate(small, EL7), 0, 1)) * ground; fh_ = np.zeros_like(lum); got_ = np.zeros_like(lum)
            if sf.get("texture_edge"):                                      # "texture_edge" [gradient, clear px, limit]: the texture is not taken from within "clear" px of an edge steeper than "gradient" (a module's outline, a shadow's edge, a rover),
                te_ = sf["texture_edge"]; okl_ = okl_ * (cv2.dilate((gm_ > float(te_[0])).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(te_[1]) + 1,) * 2)) == 0)      # and what is left is held under "limit" levels: those edges, 130 to 780 px to the side, were copied into the filled shadows
                hp_ = float(te_[2]) * np.tanh(hp_ / float(te_[2]))                # as thin pale lines, loops and a Y inside the lifted module shadows (up to 57 levels; 3.5 to 13 s)
            for off_ in sf.get("offsets", [260, -260, 130, -130, 390, -390, 520, -520, 650, -650, 780, -780]):      # the ground's own fine texture, taken from sunlit ground on the same rows (so it has the same perspective), a little way to the side
                tk_ = (1 - got_) * shift_x(okl_, off_); fh_ += shift_x(hp_, off_) * tk_; got_ += tk_      # (shifted, not wrapped round: a wrap brought texture from the other end of the picture and left a seam)
            fh_ = fh_ * np.clip(got_, 0, 1); kk_ = float(K.mean()); FILL = (sh_, fh_, gl, kk_)
            if os.environ.get("DUMP_FILL"): np.savez_compressed(os.environ["DUMP_FILL"], sh=sh_, shm=shm_, c0=c0, y0r=y0r, dx=dx, dy=dy, lum=lum, small=small, got=got_, fh=fh_, okl=okl_)
            nl_ = night.mean(2); out_ = (1.0 - np.clip(sh_ * 3.0, 0, 1)) * ground
            if sf.get("level_any"):                                         # "level_any" (weight): the ground round an old shadow is judged without any patch that counts as one by that much or more, whatever its own share.
                rp9_ = int(sf.get("reach_px", 3)); ex9_ = cv2.GaussianBlur(cv2.dilate(np.clip(shm_ / float(sf["level_any"]), 0, 1).astype(np.float32), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * rp9_ + 1,) * 2)), (0, 0), 1.5 + 0.3 * rp9_) * ground      # Left out by
                out_ = (out_ * (1.0 - np.clip(ex9_ * 3.0, 0, 1))).astype(np.float32)      # three times its share, the band in front of the mound (filled by 0.30 in one source frame, 0.35 in the next) still counted as its own ground in one and not in the other: its fill's level rose 12 and the band 4 levels in one frame (5.38, 5.83 s)
            lev_ = level_of(nl_ * out_, out_, 18.0)      # at the level of the night's ground round it, as it actually is there
            if sf.get("level_robust"):                                    # "level_robust": what is darker than that share of the level round it (a vehicle's body, a module's hull) does not count toward it.
                out_ = out_ * np.clip((nl_ - float(sf["level_robust"]) * lev_) / np.maximum(0.1 * lev_, 1e-3), 0, 1); lev_ = level_of(nl_ * out_, out_, 18.0)      # The far rover's old shadow was filled from ground that took in its dark body, and stayed 10% under the plain (22 s)
            if zg9_ is not None: lev_ = lev_ * zg9_
            if sf.get("colour"):                                             # "colour": the fill takes the night ground's colour round it as well as its level. Added as the same amount to every colour, it kept the old shadow's warm cast
                cgf_ = np.stack([level_of(night[..., c_] * out_, out_, 18.0) for c_ in range(3)], 2) / np.maximum(level_of(nl_ * out_, out_, 18.0), 1e-3)[..., None]      # (NASA's shadows are warmer than the night's blue ground): a flat tan shape with hard edges beside the near rover at 3.5 to 4 s
                night = night + ((lev_ + fh_ * kk_ * (1.0 + spec.get("night_detail", 0.0)) * deep)[..., None] * cgf_ - night) * sh_[..., None]
            else: night = night + ((lev_ + fh_ * kk_ * (1.0 + spec.get("night_detail", 0.0)) * deep - nl_) * sh_)[..., None]
            FILL = (sh_, fh_, lev_ / np.maximum(deep, 1e-3), kk_)
    if os.environ.get("DUMP_NIGHT"): np.savez_compressed(os.environ["DUMP_NIGHT"], small=small, lift=lift, wb=wb, night=night, lit=lit, soft=soft, m=m, c0=c0, y0r=y0r, ground=ground, ridge=(ridge_s if ridge_s is not None else 0), dx=dx, dy=dy)
    if FLANKN[0] is not None and spec["sky_clean"]["flank"].get("night", 1.0) < 1.0: night = night * (1 - (1 - spec["sky_clean"]["flank"]["night"]) * FLANKN[0])[..., None]      # ("night_all": the whole face, the near hill left of the far slope too: its sunlit specks stayed 20 to 34 levels over the face at night)      # the far slope at night: its sunlit crest and patches go down to the level of the slope itself, not of the plain (they were left as pale dashes)
    if spec.get("night_detail", 0) > 0:                                     # the ground's fine relief (tracks, small craters, stones) is the source's own; in the dark it is shown a little more strongly than the dimming alone leaves it.
        nl_ = on @ np.array([0.114, 0.587, 0.299], np.float32); nh_ = nl_ - cv2.GaussianBlur(nl_, (0, 0), 2.2); nlim = float(spec.get("night_detail_limit", 12.0)); nh_ = nlim * np.tanh(nh_ / nlim)
        sm8_ = np.maximum(small > 0.5, (FILL[0] > 0.3) if FILL is not None else False).astype(np.uint8); nh_ = nh_ * (1.0 - cv2.GaussianBlur((cv2.dilate(sm8_, EL7) - cv2.erode(sm8_, EL5)).astype(np.float32), (0, 0), 1.5))      # (not along the edge of an old Sun shadow: drawn out at night it outlined the shadow it was meant to hide)      # Brightness only, and held under a limit: without it every hard edge (a module against the ground) got a pale outline at night
        if ZRO[0] is not None: nh_ = nh_ * (1.0 - np.clip(cv2.GaussianBlur(ZRO[0], (0, 0), 1.5) * 1.5, 0, 1))
        night = night + nh_[..., None] * K[None, None] * ((deep * spec["night_detail"] * farw)[..., None] if isinstance(farw, np.ndarray) else deep * spec["night_detail"])
    if ZTX[0] is not None and float(ZTX[0].max()) > 0.05:                  # zones "relief_match": the filled old shadow is given the fine relief of the plain beside it (the same rows, up to 40 px to each side), and its level
        zt9_ = ZTX[0]; lz9_ = night.mean(2).astype(np.float32); hz9_ = lz9_ - cv2.GaussianBlur(lz9_, (0, 0), 2.0); zb9_ = (zt9_ > 0.05).astype(np.uint8); in9_ = zt9_ > 0.8      # row by row. Filled from texture taken
        rg9_ = cv2.dilate(lz9_, np.ones((9, 9), np.uint8)) - cv2.erode(lz9_, np.ones((9, 9), np.uint8))      # off to the side, the far rover's old shadow kept about half the plain's fine relief (2.5 against 4.7, 22 s) and its lower rows
        rn9_ = (cv2.dilate(zb9_, np.ones((1, 81), np.uint8)) > 0) & ~(cv2.dilate(zb9_, np.ones((9, 9), np.uint8)) > 0) & (ground > 0.5) & (rg9_ < 40.0)      # stood 2 to 4 levels over the plain round it: a smooth,
        if in9_.sum() > 50 and rn9_.sum() > 200:                            # lighter patch under the rover. (Edges, the rover's body and what is not ground are left out of the measure)
            md9_ = lambda v_: float(np.median(np.abs(v_ - np.median(v_))))
            g9_ = float(np.clip(md9_(hz9_[rn9_]) / max(md9_(hz9_[in9_]), 0.2), 1.0, ZTX[1] if len(ZTX) > 1 else 2.0))
            cr9_ = rn9_.sum(1).astype(np.float32); ci9_ = in9_.sum(1).astype(np.float32); ok9_ = ((cr9_ > 20) & (ci9_ > 5)).astype(np.float32)
            of9_ = np.where(ok9_ > 0, (lz9_ * rn9_).sum(1) / np.maximum(cr9_, 1.0) - (lz9_ * in9_).sum(1) / np.maximum(ci9_, 1.0), 0.0).astype(np.float32)
            sw9_ = cv2.GaussianBlur(ok9_[:, None], (1, 0), sigmaX=0.1, sigmaY=0.8)[:, 0]; of9_ = cv2.GaussianBlur((of9_ * ok9_)[:, None], (1, 0), sigmaX=0.1, sigmaY=0.8)[:, 0] / np.maximum(sw9_, 1e-3)
            night = night + ((hz9_ * (g9_ - 1.0) + of9_[:, None]) * zt9_)[..., None]
            if os.environ.get("DEBUG_LS"): print("relief_match: gain %.2f, level change %.1f to %.1f" % (g9_, float(of9_[ok9_ > 0].min()) if ok9_.any() else 0, float(of9_[ok9_ > 0].max()) if ok9_.any() else 0), flush=True)
    band = (cv2.dilate(dm, EL7) > 0) & (cv2.erode(dm, EL5) == 0); w = (~band).astype(np.float32)
    fill = cv2.GaussianBlur(night * w[..., None], (0, 0), 2.5) / np.maximum(cv2.GaussianBlur(w, (0, 0), 2.5), 1e-3)[..., None]
    bs = cv2.GaussianBlur(band.astype(np.float32), (0, 0), 0.7)[..., None]; night = night + (fill - night) * bs
    LIFTG[0] = None
    if spec.get("long_shadows") and SUNG:                                   # the source's shadows fit its own Sun, 4.6 degrees up ("source_elev_deg": each mast's panel shadow lies where that Sun puts it, to a few pixels).
        ls_ = spec["long_shadows"]; fct = min(math.tan(math.radians(ls_["source_elev_deg"])) / math.tan(math.radians(sun_elev(t))), ls_.get("max_factor", 6.0))      # The Sun shown sinks below that: on the ground each shadow is then tan(4.6) / tan(height) as long, measured from its foot
        fct = max(fct, 1.0)
        if fct > 1.01 or ls_.get("casters"):
            ts_ = max(0.53 / sun_elev(t) - 0.53 / ls_["source_elev_deg"], 0.0)      # its tip softer by the share the lower Sun's penumbra adds (0.53 degrees over the Sun's height, of the length)
            rat_, ob_ = ls_window(i, fct, ts_, xx, yy); wls_ = ground * (1.0 - np.clip(ob_, 0, 1)) * ls_.get("strength", 1.0) * (1.0 - m); lw_ = np.ones_like(rat_)
            lwn_ = np.ones_like(rat_)
            if (ZONEW[0] is not None and float(ZONEW[0].max()) > 0.05) or (ls_.get("night_lift_always") and ls_.get("night_no_sun_shadows") and DPW[0] is not None and ZONEW[0] is not None):      # ("night_lift_always": the night's lifting of the Sun's old shadows runs whether or not a caster's stripes are in view: tied to them, it stopped in one frame when the last left the view, 5.42 s, and every old shadow darkened 8 to 16% at once)
            # the casters' old stripes: each pixel in their band darker than a shade under the bare ground round it is lifted to that, in this frame's own picture (cables and tracks across the band were left out of it)
                def zlift_(img_, zb_, lo_=0.6, col_=False, ex_=None, sig_=12.0, wsig_=0.7, lmax_=None, wide_=0.0):                                       # (the day's picture and the night's each measured on itself: the night's own fill had already lifted part of them, and lifted again by the day's measure they turned into pale patches)
                    lu_ = img_[..., 2] * 0.299 + img_[..., 1] * 0.587 + img_[..., 0] * 0.114; md_ = cv2.medianBlur(np.clip(lu_, 0, 255).astype(np.uint8), 21).astype(np.float32)
                    okw_ = ((~zb_) & (lu_ > float(ls_.get("zone_ground_min", 0.85)) * md_) & ((~ex_) if ex_ is not None else True)).astype(np.float32); bk_ = cv2.GaussianBlur(okw_, (0, 0), sig_); gw_ = cv2.GaussianBlur(lu_ * okw_, (0, 0), sig_) / np.maximum(bk_, 1e-3)      # ("ex_": things standing on the plain are not its ground: a rover's dark body counted in, its old shadow was lifted 15% short)
                    if wide_ > 0:                                             # ("night_wide": where no bare ground lies within reach (crowded among the modules, the band and the objects all round), the ground's level is taken from farther off.
                        bkw_ = cv2.GaussianBlur(okw_, (0, 0), sig_ * wide_); gww_ = cv2.GaussianBlur(lu_ * okw_, (0, 0), sig_ * wide_) / np.maximum(bkw_, 1e-3); tw_ = np.clip(bk_ / 0.05, 0, 1)      # Judged only by ground close by, NASA's module shadows there had none to go by and stayed at 0.5 to 0.7 of the plain in the ridge's shadow at 3 to 6.5 s)
                        gw_ = (gw_ * tw_ + gww_ * (1 - tw_)).astype(np.float32); bk_ = np.maximum(bk_, np.where(bkw_ > 0.002, 0.05, 0.0)).astype(np.float32); WIDE9[0] = (bkw_, tw_)
                    tz_ = np.clip(1.0 + float(ls_.get("zone_texture", 0.0)) * TZW[0], 0.7, 1.3) if (TZW[0] is not None and ls_.get("zone_texture")) else 1.0      # (with the ground's own grain: lifted to a flat level, the bands read as pale smooth stripes)
                    th_ = (lu_ > lo_ * gw_) | (cv2.medianBlur(np.clip(lu_, 0, 255).astype(np.uint8), 5).astype(np.float32) > lo_ * gw_) if ls_.get("zone_thin") else (lu_ > lo_ * gw_)      # ("zone_thin": a thin dark line or dot in the band, under the share but with the ground round it, is a slat's edge and is lifted with it; rows of 1 px dots stayed on the stripes' edges)
                    lz_ = np.where(zb_ & (bk_ > 0.02) & th_, np.clip(float(ls_.get("zone_level", 0.96)) * gw_ * tz_ / np.maximum(lu_, 1.0), 1.0, float(ls_.get("lift_max", 1.6) if lmax_ is None else lmax_)), 1.0).astype(np.float32)
                    wz_ = np.clip(cv2.GaussianBlur(zb_.astype(np.float32), (0, 0), wsig_) * 2.0, 0, 1)
                    if col_:                                                  # ("zone_colour": lifted in the bare ground's own colour, not the old shadow's: lifted by one factor they kept the shadow's warm grey on the blue night ground)
                        gc_ = cv2.GaussianBlur(img_ * okw_[..., None], (0, 0), sig_) / np.maximum(cv2.GaussianBlur(okw_, (0, 0), sig_), 1e-3)[..., None]
                        if wide_ > 0: gc_ = gc_ * WIDE9[0][1][..., None] + (cv2.GaussianBlur(img_ * okw_[..., None], (0, 0), sig_ * wide_) / np.maximum(WIDE9[0][0], 1e-3)[..., None]) * (1 - WIDE9[0][1][..., None])
                        gcl_ = gc_[..., 2] * 0.299 + gc_[..., 1] * 0.587 + gc_[..., 0] * 0.114
                        tg3_ = (float(ls_.get("zone_level", 0.96)) * gw_ * tz_)[..., None] * gc_ / np.maximum(gcl_, 1.0)[..., None]
                        if ls_.get("zone_copy"):                              # and with the ground's own fine relief (ripples, tracks' edges), taken from bare ground on the same rows a little to the side: NASA's shadows have none, and lifted they read as smooth plates
                            hp3_ = lu_ - cv2.GaussianBlur(lu_, (0, 0), 3.0); okc_ = okw_ * (lu_ > 0.6 * gw_); tx3_ = np.zeros_like(lu_); gt3_ = np.zeros_like(lu_)
                            if ls_.get("zone_copy_clear"):                    # ("zone_copy_clear" px: the relief is taken only from ground that far from the band and from things on the plain. Taken from right beside an old shadow,
                                cc3_ = 2 * int(ls_["zone_copy_clear"]) + 1; okc_ = okc_ * (cv2.dilate((zb_ | ((ex_) if ex_ is not None else False)).astype(np.uint8), np.ones((cc3_, cc3_), np.uint8)) == 0)      # it carried that shadow's lit edge, and 70 px over it showed as a thin pale line inside the lifted shadow, parallel to its edge, 3.5 to 13 s)
                            for of3_ in (70, -70, 140, -140, 210, -210, 280, -280):
                                tk3_ = (1 - gt3_) * shift_x(okc_, of3_); tx3_ += shift_x(hp3_, of3_) * tk3_; gt3_ += tk3_
                            tg3_ = tg3_ * np.clip(1.0 + float(ls_["zone_copy"]) * tx3_ * np.clip(gt3_, 0, 1) / np.maximum(gw_, 1.0), 0.5, 1.6)[..., None]
                        lz3_ = np.where((zb_ & (bk_ > 0.02) & (lu_ > lo_ * gw_) & (lz_ > 1.0))[..., None], np.clip(tg3_ / np.maximum(img_, 1.0), 0.6, float(ls_.get("lift_max", 1.6) if lmax_ is None else lmax_)), 1.0).astype(np.float32)
                        return 1.0 + (lz3_ - 1.0) * wz_[..., None]
                    return 1.0 + (lz_ - 1.0) * wz_
                zb0_ = ZONEW[0] > 0.3; lw_ = zlift_(o, zb0_)
                if ls_.get("night_no_sun_shadows") and DPW[0] is not None:   # at night there are no Sun shadows at all: every shadow found in the source (the mast bases', the rover's) is lifted out of the night's picture, measured on it (its own fill had already taken out most); the Earth's own are drawn after
                    zbn_ = (cv2.dilate(zb0_.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0) | (cv2.dilate((DPW[0] < 0.85).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0) & (ob_ < 0.5)
                    if ls_.get("night_reach"):                                # ("night_reach" px: beside a thing on the plain, an old shadow's tip the map found from the reference frame missed by up to 14 px, and the rover's dark wedge stayed at night: there the band reaches further)
                        rch_ = int(ls_["night_reach"]); zbn_ |= (cv2.dilate((DPW[0] < 0.85).astype(np.uint8), np.ones((rch_, rch_), np.uint8)) > 0) & (cv2.dilate((ob_ > 0.3).astype(np.uint8), np.ones((2 * rch_ + 1, 2 * rch_ + 1), np.uint8)) > 0) & (ob_ < 0.5)
                    exn_ = cv2.dilate((ob_ > 0.3).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0 if ls_.get("zone_objects_out") else None
                    zkw_ = dict(col_=bool(ls_.get("zone_colour")), ex_=exn_, sig_=float(ls_.get("zone_sigma", 12.0)), wsig_=float(ls_.get("zone_edge", 0.7)), lmax_=ls_.get("night_lift_max"), wide_=float(ls_.get("night_wide", 0.0))); lwn_ = zlift_(night, zbn_, 0.15, **zkw_)      # ("night_lift_max": at night no Sun shadow is left, however dark: held to 1.6 times, the rover's dark wedge kept a third of its dark); LIFTG[0] = (zlift_, zbn_, ground * (1.0 - np.clip(ob_, 0, 1)), zkw_)      # (dark ones too: by day the darkest are kept as real shadows; at night none is. The masts' bands widened a little: the bases' own dark marks touch the cables and were left out of them)
                    if os.environ.get("DUMP_NL"): np.savez_compressed(os.environ["DUMP_NL"], dpw=DPW[0], zbn=zbn_, lwn=lwn_, night=night, o=o, m=m, ground=ground, ob=ob_)
                else: lwn_ = zlift_(night, zb0_)
            gw3_ = ground * (1.0 - np.clip(ob_, 0, 1))
            if ls_.get("night_edge_soft") and OBSOFT[0] is not None and ls_.get("night_no_sun_shadows"):      # "night_edge_soft" [[objects], px]: beside those objects the lift of their old shadow eases in over that many px from the outline. Stopped at it,
                es9_ = float(ls_["night_edge_soft"][1]); dto9_ = cv2.distanceTransform((OBSOFT[0] < 0.5).astype(np.uint8), cv2.DIST_L2, 3)      # the near rover's dark underside met the lifted ground in a straight step of 12 to 18 levels along its outline's bottom and left side (3.5 to 6 s):
                gw3_ = gw3_ * cv2.GaussianBlur(np.clip(dto9_ / es9_, 0, 1).astype(np.float32), (0, 0), 1.0)      # at night the ground right beside a vehicle also has less of the sky over it
            lwx_ = lwn_ if ls_.get("night_no_sun_shadows") else (np.maximum(rat_, 1.0)[..., None] if lwn_.ndim == 3 else np.maximum(rat_, 1.0)) * lwn_
            fz_ = 1.0 + (lwx_ - 1.0) * (gw3_[..., None] if lwx_.ndim == 3 else gw3_); night = night * (fz_ if fz_.ndim == 3 else fz_[..., None])      # (the night measured on itself only: the day's ratio now also softens the old shadows' edges, and on the night, which has no such shadows, it left light patches)
            if spec.get("earth_shadows") and EARTHW[0] is not None:          # the Earth's shadows on the night's ground (the lamps' light is added after, so under a lamp they are lit as before); never pitch black: the light the plain sends back stays
                esm_ = np.clip(m, 0, 1) ** float(spec["earth_shadows"].get("sun_power", 1.0)) if spec["earth_shadows"].get("sun_power") else 1.0      # ("sun_power": the night's picture is mixed in as the sunlight goes; the Earth's light is a ten-thousandth of the Sun's, so its shadows go as soon as any sunlight lands.
                if spec["earth_shadows"].get("exposure"):                     # "exposure" {day, power}: the Earth's shadows show only in the night's exposure (the stars' level, "star_level", from its daytime value "day" up to 1, to "power").
                    ex7_ = spec["earth_shadows"]["exposure"]; esm_ = esm_ * float(np.clip((key("star_level", t) - float(ex7_.get("day", 0.35))) / (1.0 - float(ex7_.get("day", 0.35))), 0, 1)) ** float(ex7_.get("power", 2.0))      # While any terrain in view is sunlit the frame is exposed for it, and the shaded plain's light is mostly sunlight sent on by that terrain, which casts no Earth shadows: the crescent Earth's light is about a millionth of sunlight (they showed at night strength at 3 to 6.5 s and 21 to 25 s)
                obx_ = 0.0 if spec["earth_shadows"].get("others_on_objects") else np.clip(ob_, 0, 1)      # ("others_on_objects": a thing standing in another's shadow is in it too; the map keeps each one's own shadow off it)
                es9_ = (1.0 - float(spec["earth_shadows"].get("strength", 0.45)) * EARTHW[0] * esm_ * ground * (1.0 - obx_)).astype(np.float32); night = night * es9_[..., None]; ESF[0] = es9_ if ESF[0] is None else ESF[0] * es9_
                esw9_ = (EARTHW[0] * esm_ * ground * (1.0 - obx_)).astype(np.float32)      # (where they lie, for the dark fill below)      # Faded only with that mix, they showed at a fifth on ground the rising Sun already lit, 16.0 s)
            if spec.get("earth_shadows") and spec["earth_shadows"].get("ridge") and FRONT and FRONT.get("camera_height"):      # the ridge hides the Earth from the plain near its foot (the crest under the Earth stands about as high as under the Sun): from a bit of ground d camera heights out the crest stands at atan(Hc / (D - d)), and the part of the Earth's disc below that is hidden
                df_, D_, Hc_, ppd_, yf_, yh_, yt_ = cam_model(); eE_ = (float(SUNG[1]) - float(spec["discs"][0][1])) / ppd_; rE_ = 0.5 * float(spec["earth_shadows"].get("disc_deg", 1.9))
                dp_ = 1.0 / np.tan(np.radians(np.maximum((yy - (float(SUNG[1]) + dy)) / ppd_, 0.05))); ecr_ = np.degrees(np.arctan(Hc_ / np.maximum(D_ - dp_, 1e-3))); ecr_ = np.where(dp_ < D_, ecr_, 90.0)
                hid_ = disc_hidden((eE_ - ecr_) / rE_).astype(np.float32) * np.clip((yy - (np.interp(xx[0] - dxr, GT_[:, 0], GT_[:, 1]) + dyr)[None]) / float(spec["earth_shadows"].get("foot_ramp", 4.0)), 0, 1)      # ("foot_ramp": the shadow comes in over this many pixels below the traced foot. A real foot is a curve from slope to plain; over 4 px it was a straight line across the picture)      # (on the plain only, from the ridge's foot: its face is turned from the Earth anyway and has its own light from the plain; applied from the horizon line down, it drew a straight seam across the face's lower part)
                eh9_ = np.asarray((1.0 - float(spec["earth_shadows"].get("strength", 0.45)) * hid_ * (np.clip(m, 0, 1) ** float(spec["earth_shadows"].get("sun_power", 1.0))) * ((float(np.clip((key("star_level", t) - float(spec["earth_shadows"]["exposure"].get("day", 0.35))) / (1.0 - float(spec["earth_shadows"]["exposure"].get("day", 0.35))), 0, 1)) ** float(spec["earth_shadows"]["exposure"].get("power", 2.0))) if spec["earth_shadows"].get("exposure") else 1.0) * ground * (1.0 - np.clip(ob_, 0, 1))), np.float32); night = night * eh9_[..., None]; ESF[0] = eh9_ if ESF[0] is None else ESF[0] * eh9_      # the masts' old pale panel shadows are taken out of the night's picture too: with no Sun there are no Sun shadows (too faint for the night's own clean-up, they stayed)      # not on the things standing on the plain, and where the ridge's shadow already lies, nothing to add
            rat_ = cv2.GaussianBlur(rat_, (0, 0), 0.7) * lw_; sa_ = (np.clip((1.0 - rat_) / 0.6, 0, 1) * wls_)[..., None]      # ground newly in shadow has no direct light: the fine shading that light drew on it mostly goes, as in the source's own shadows
            ob_obj_ = ob_; fpx_ls_ = spec["stars"].get("px_per_deg", 105.0) * 180.0 / math.pi
            ob_ = cv2.GaussianBlur(o, (0, 0), 2.0); det_ = float(ls_.get("shade_detail", 0.35)) * (o - ob_); o = o + ((ob_ + det_) - o) * sa_; RC7[0] = None
            if ls_.get("no_double"):                                        # "no_double" {ratio, core_sigma}: a shadow drawn longer never darkens ground that is in shadow already, and its added length is no darker than the shadow's own core beside it.
                nd7_ = ls_["no_double"]; fc7_ = (1.0 + (rat_ - 1.0) * wls_).astype(np.float32); lp7_ = o.mean(2); lb7_ = cv2.GaussianBlur(lp7_, (0, 0), 1.5)      # The shadow carried from the reference frame is not always the shape of NASA's own in this frame (the near rover's, at 19.5 to 20.25 s, reaches
                lt7_ = cv2.GaussianBlur(cv2.dilate(cv2.GaussianBlur(lp7_, (0, 0), 3.0), np.ones((31, 31), np.uint8)), (0, 0), 15.0); q7_ = lb7_ / np.maximum(lt7_, 1.0)      # further toward its tip than the carried one): the added length began inside NASA's shadow and darkened it again, a dark seam along its edge, and it was drawn at 57 to 63 beside a core of 70 to 74
                th7_ = float(nd7_.get("ratio", 0.5)); sh7_ = np.clip((th7_ + 0.1 - q7_) / 0.2, 0, 1); cm7_ = ((q7_ < th7_) & (wls_ > 0.5)).astype(np.float32); cs7_ = float(nd7_.get("core_sigma", 25.0))
                cb7_ = cv2.GaussianBlur(cm7_, (0, 0), cs7_); rc7_ = np.where(cb7_ > 0.02, cv2.GaussianBlur(q7_ * cm7_, (0, 0), cs7_) / np.maximum(cb7_, 1e-6), 0.0).astype(np.float32); RC7[0] = rc7_      # (the core: what is darker than "ratio" of the lit ground round it, averaged nearby)
                fl7_ = np.where(fc7_ < 1.0, np.maximum(fc7_, rc7_), fc7_); fs7_ = np.where(fc7_ < 1.0, np.maximum(fc7_, np.minimum(1.0, fl7_ * lt7_ / np.maximum(lp7_, 1.0))), fc7_)
                o = o * (fl7_ * (1.0 - sh7_) + fs7_ * sh7_)[..., None]
            else: o = o * (1.0 + (rat_ - 1.0) * wls_)[..., None]
            ow_ = cv2.GaussianBlur(OUTW[0], (0, 0), 0.7); lit_l = cv2.GaussianBlur(cv2.dilate(cv2.GaussianBlur(o, (0, 0), 3.0), np.ones((31, 31), np.uint8)), (0, 0), 15.0)      # and wherever the longer shadow lies, nothing is brighter than its level times the lit ground close by
            cap_ = (np.maximum(ow_, RC7[0]) if RC7[0] is not None else ow_)[..., None] * (lit_l + det_); s2_ = (np.clip((1.0 - ow_) / 0.6, 0, 1) * wls_)[..., None]      # (the old edge's bright rim, from the source and from sharpening, stayed as a lit seam across it)
            o = o + (np.minimum(o, cap_) - o) * s2_
            if ls_.get("old_edge_px") and DPW[0] is not None:               # where a shadow drawn longer now covers both sides of the source's old edge, that edge's thin dark line (the source's own, deepened by sharpening) is no edge any more: it is smoothed into the shadow round it
                oe_ = (DPW[0] < 0.8).astype(np.uint8); kd_ = np.ones((2 * int(ls_["old_edge_px"]) + 1,) * 2, np.uint8); be_ = (cv2.dilate(oe_, kd_) - cv2.erode(oe_, kd_)).astype(np.float32)
                be_ = cv2.GaussianBlur(be_ * (cv2.erode((ow_ < 0.85).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0) * wls_, (0, 0), 1.0)[..., None]; o = o + (np.maximum(o, cv2.GaussianBlur(o, (0, 0), 2.0)) - o) * be_      # the added length is the source's own shadow, so the same neutral dark as the part it drew, not the night's colour
            if ls_.get("edge_line") and DPW[0] is not None:                 # and along every old edge, the sides too: a shadow's edge runs from its inside's level up to the lit ground's, never under its inside. NASA's edges carry a thin dark line (57 against 80 inside), which read as an outline drawn round every shadow
                oe2_ = (DPW[0] < 0.8).astype(np.uint8); kd2_ = np.ones((2 * int(ls_["edge_line"]) + 1,) * 2, np.uint8); bd2_ = (cv2.dilate(oe2_, kd2_) - cv2.erode(oe2_, kd2_)).astype(np.float32) * wls_
                in2_ = cv2.erode(oe2_, np.ones((7, 7), np.uint8)).astype(np.float32); ib2_ = cv2.GaussianBlur(in2_, (0, 0), 6.0); lo2_ = o.mean(2); il2_ = cv2.GaussianBlur(lo2_ * in2_, (0, 0), 6.0) / np.maximum(ib2_, 1e-3)
                nd2_ = np.clip((0.97 * il2_ - lo2_) / np.maximum(lo2_, 1.0), 0, 1.5) * cv2.GaussianBlur(bd2_, (0, 0), 0.6) * (ib2_ > 0.05); o = o * (1.0 + nd2_)[..., None]
            if ls_.get("edge_soft") and DPW[0] is not None and ob_obj_ is not None:      # NASA's shadows are hard to the pixel; the Sun's 0.53 degrees soften an edge by about 0.00925 of its distance from what casts it: on the picture 0.00925 f d / r px for a point d px from the thing along the ray, r px from the point under the Sun. Multiplying the picture by a soft factor leaves a hard step a hard step, so the edge itself is blurred, that much, on the plain only
                es_ = ls_["edge_soft"]; oe3_ = (DPW[0] < 0.8).astype(np.uint8); bd3_ = (cv2.dilate(oe3_, np.ones((2 * int(es_[2]) + 1,) * 2, np.uint8)) - cv2.erode(oe3_, np.ones((2 * int(es_[2]) + 1,) * 2, np.uint8))).astype(np.float32)      # (only a band "es_[2]" px either side of the edge: the shadow's inside keeps its texture)
                if SGW[0] is not None: sg3_ = np.clip(cv2.dilate(SGW[0], np.ones((9, 9), np.uint8)), 0, float(es_[1])) * cv2.GaussianBlur(bd3_, (0, 0), 1.0) * wls_ * np.clip(cv2.distanceTransform((ob_obj_ < 0.5).astype(np.uint8), cv2.DIST_L2, 5) / 30.0, 0.35, 1.0)      # (right by a module the sunlit gaps under it are cast by its underside, close to the ground: sharp)      # (the width the construction gives each shadow: for a box, its sides are cast by its top edge, a shadow's length away, so as soft as its tip all along)
                else: dob_ = cv2.distanceTransform((ob_obj_ < 0.5).astype(np.uint8), cv2.DIST_L2, 5); rH_ = np.hypot(xx - (float(SUNG[0]) + dx), yy - (float(SUNG[1]) + dy)); sg3_ = np.clip(0.00925 * fpx_ls_ * dob_ / np.maximum(rH_, 50.0) / 3.2, 0, float(es_[1])) * cv2.GaussianBlur(bd3_, (0, 0), 2.0) * wls_
                if sg3_.max() > 0.3:
                    lv3_ = [0.0, 0.7, 1.4, 2.8, float(es_[1])]; st3_ = [o] + [cv2.GaussianBlur(o, (0, 0), s3_) for s3_ in lv3_[1:]]; o3_ = o.copy()
                    for a3_ in range(len(lv3_) - 1):
                        w3_ = np.clip((sg3_ - lv3_[a3_]) / (lv3_[a3_ + 1] - lv3_[a3_]), 0, 1)[..., None]; sl3_ = ((sg3_ > lv3_[a3_]) & (sg3_ <= lv3_[a3_ + 1]))[..., None]; o3_ = np.where(sl3_, st3_[a3_] * (1 - w3_) + st3_[a3_ + 1] * w3_, o3_)
                    o = (o + (o3_ - o) * float(es_[0])).astype(np.float32)
            ext_ = np.clip((1.0 - rat_) / 0.7, 0, 1) * wls_; mls_ = np.maximum(m, ext_).astype(np.float32)
            if os.environ.get("DUMP_LS"): np.savez_compressed(os.environ["DUMP_LS"], rat=rat_, wls=wls_, ob=ob_)
            if os.environ.get("DEBUG_LS"): print("long shadows t %.2f: Sun %.2f deg, factor %.2f, tip %.2f, darker px %d, lighter px %d" % (t, sun_elev(t), fct, ts_, int(((rat_ < 0.8) & (wls_ > 0.5)).sum()), int(((rat_ > 1.1) & (wls_ > 0.5)).sum())), flush=True)
    if "mls_" not in locals(): mls_ = m
    gw_ = ground * (yy > vp[i, 1] + 250.0); PLAINLIT[0] = float(1.0 - (m * gw_).sum() / max(float(gw_.sum()), 1.0))      # how much of the plain this side of the ridge is in sunlight: what lights a figure's side turned to us
    if "rockw_" in locals() and spec["overlay"]["rock"].get("by_disc"):     # the rock's face turned from the Sun only loses light as the Sun goes: the night's tone never lifts it. Held down by brightness, in the night's own colour
        ol5_ = o @ K3_; hd5_ = ol5_
        if spec["overlay"]["rock"].get("lit_fade"):                       # "lit_fade" [from, span]: the rock's parts the Sun lights (brighter than "from" on the picture, fully at from + span) are held, as the Sun goes, to the level of
            lf5_ = spec["overlay"]["rock"]["lit_fade"]; md5_ = np.minimum(cv2.medianBlur(np.clip(ol5_, 0, 255).astype(np.uint8), 21).astype(np.float32), ol5_)      # the shade round them (its median over 21 px), not to their own: held to their own, NASA's thin lit ridge on the rock's shaded left slope stayed at
            wl5_ = np.clip((ol5_ - float(lf5_[0])) / float(lf5_[1]), 0, 1); hd5_ = ol5_ * (1 - wl5_) + md5_ * wl5_      # 49 to 50 from 22 to 24.96 s while half the Sun's disc went (the visor's gold fell to 0.55 in light). The shade itself keeps its own levels
        night = night + (night * np.minimum(1.0, hd5_ / np.maximum(night @ K3_, 1e-3))[..., None] - night) * rockw_[..., None]      # (held down channel by channel, the source's olive rock kept its cast under the blue night: green over blue by 3, at 5.25 to 6.7 s)
    res = o + (night - o) * m[..., None]
    tr9_ = None; tx9_ = None
    if SHADEF:                                                              # terrain the source left black gets the light the sunlit plain sends back (by day) or the Earth's (by night), with ground texture: it is dark, never pitch black
        sf = SHADEF; tf_, tn_ = shade_tex(); txx_ = (xx - dxr[None] + 200.0).astype(np.float32); tyy_ = (yy - dyr[None] + 200.0).astype(np.float32); wtf_ = None
        if sf.get("tie_foot") and GT_ is not None and spec.get("long_shadows"):      # the far texture moves with the far terrain; from just above the ridge's foot down it moves with the plain (the ground's own motion, from the tracked lamps): at the foot the two are the same ground, and a texture moving with the sky there slid against the plain below it
            ftf_ = (np.interp(xx[0] - dxr, GT_[:, 0], GT_[:, 1]) + dyr)[None]; wt_ = np.clip((yy - ftf_ + float(sf["tie_foot"])) / float(sf["tie_foot"]), 0, 1).astype(np.float32)
            if float(wt_.max()) > 0:
                xg_, yg_ = ground_to_ref(i, xx, yy)
                if sf.get("tie_near") and sf.get("near_track"):             # "tie_near" [row, over] (picture rows): below that row (eased in over "over") the texture moves as one piece with NASA's near ground (see near_track). The mound by the
                    tn9_ = sf["tie_near"]; NT9_ = near_track(); ya9_ = float(yw) + float(tn9_[0]); bl9_ = np.clip((yy - ya9_ + float(tn9_[1])) / float(tn9_[1]), 0, 1).astype(np.float32)      # camera: mapped as plain, its texture moved 1 px a frame where NASA's camera carried the plain and the mound's outline 3 to 3.5 (6.0 to 6.7 s), its bands sliding against each other
                    xg_ = (xg_ * (1 - bl9_) + (xx - float(NT9_[i, 0])) * bl9_).astype(np.float32); yg_ = (yg_ * (1 - bl9_) + (yy - float(NT9_[i, 1])) * bl9_).astype(np.float32)
                txx_ = (txx_ * (1 - wt_) + (xg_ + 200.0) * wt_).astype(np.float32); tyy_ = (tyy_ * (1 - wt_) + (yg_ + 200.0) * wt_).astype(np.float32); wtf_ = wt_
        if sf.get("exact_shift"):                                           # "exact_shift": the face's texture is moved down each column by the ridge's own motion as an exact shift and read on whole rows. Read between rows (linear), it
            Tw = shade_place(tf_, xx, yy, dxr, dyr)                         # lost 28% of its fine grain at half a row: the face moves about half a row a frame against the plain at 1.6 to 2.3 s, and its grain went sharp and soft on alternate frames (40%)
            if wtf_ is not None and float(wtf_.max()) > 0: Tw = np.where(wtf_ > 0, cv2.remap(tf_, txx_, tyy_, cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT), Tw)      # (from just above the ridge's foot, where it changes over to the plain's motion: Lanczos, 6% at most)
        else: Tw = cv2.remap(tf_, txx_, tyy_, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        if ROCK:                                                            # the rock by the camera moves as the rock does
            Mi_ = cv2.invertAffineTransform(np.array(ROCK[str(i)], np.float64)); Xr_ = (Mi_[0, 0] * xx + Mi_[0, 1] * yy + Mi_[0, 2] + 200.0).astype(np.float32); Yr_ = (Mi_[1, 0] * xx + Mi_[1, 1] * yy + Mi_[1, 2] + 200.0).astype(np.float32)
            rkw_ = rock_mask(i, c0, y0r, -6.0, 5.0, Tw.shape); rkw_ = (rkw_ + ROCKX[0] * (1.0 - rkw_)) if (ROCKX[0] is not None and np.shape(ROCKX[0]) == rkw_.shape) else rkw_; Tw = Tw * (1 - rkw_) + cv2.remap(tn_, Xr_, Yr_, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT) * rkw_
        pl_ = float(np.clip(PLAINLIT[0], 0, 1)); lev_ = float(sf["night"]) + (float(sf["day"]) - float(sf["night"])) * pl_
        tday_ = np.array(sf.get("day_tint", [1.05, 1.0, 0.95]), np.float32); tnig_ = (K / max(float(np.mean(K)), 1e-6)).astype(np.float32); tint_ = tday_ * pl_ + tnig_ * (1 - pl_)
        if sf.get("night_tint"): tnig_ = np.array(sf["night_tint"], np.float32)[::-1]; tnig_ = tnig_ / float(np.mean(tnig_)); tint_ = tday_ * pl_ + tnig_ * (1 - pl_)      # (at night the colour of the Earth-lit plain itself: with the night's shadow colour the dark face came out a little magenta beside the blue plain)
        tgt_ = (lev_ * np.clip(1.0 + float(sf.get("amount", 0.28)) * Tw, float(sf.get("trough", 0.55)), 2.0))[..., None] * tint_[None, None]
        if sf.get("objects_own") and "ob_obj_" in locals() and ob_obj_ is not None and np.shape(ob_obj_) == tgt_.shape[:2]:      # "objects_own" [power]: on the things standing on the plain (the traced modules, vehicles, lander) the fill keeps their own relief, not the ground's:
            wo9_ = np.clip(cv2.GaussianBlur(np.asarray(ob_obj_, np.float32), (0, 0), 1.0), 0, 1)      # given the ground's mottle, a module's shaded side read as a cloudy mass with no panels in the ridge's shadow and at night (4.5 s, 16 s); NASA's own shading of it is kept, raised to the same level
            if float(wo9_.max()) > 0.01:
                ol9_ = o @ np.array([0.114, 0.587, 0.299], np.float32); dt9_ = np.clip(ol9_ / np.maximum(cv2.GaussianBlur(ol9_, (0, 0), 5.0), 2.0), 0.4, 2.5) ** float(sf["objects_own"])
                tgt_ = tgt_ + ((lev_ * dt9_)[..., None] * tint_[None, None] - tgt_) * wo9_[..., None]
        if sf.get("slope_shade") and SKYL is not None and GT_ is not None:   # the ridge's face sees more of the lit plain toward its foot than toward its crest: a little lighter low, a little darker high
            sk2_ = (np.interp(xx[0] - dxr, SKYL[:, 0], SKYL[:, 1]) + dyr)[None]; ft2_ = (np.interp(xx[0] - dxr, GT_[:, 0], GT_[:, 1]) + dyr)[None]; u2_ = np.clip((yy - sk2_) / np.maximum(ft2_ - sk2_, 1.0), 0, 1)
            ss_ = sf["slope_shade"]; tgt_ = tgt_ * np.where(yy < ft2_, ss_[0] + (ss_[1] - ss_[0]) * u2_, 1.0)[..., None]      # (its deepest troughs held above "trough" of the level: no black specks)
        terr_ = np.clip((yy - ((np.interp(xx[0] - dxr, SKYL[:, 0], SKYL[:, 1]) + dyr)[None]) + 3.0) / 3.0, 0, 1) if SKYL is not None else ground      # all terrain below the traced skyline, the dark rock and slope by the camera too (the ground mask leaves out dark that reaches the sky)
        if spec.get("terrain_to_sky") and SKYL is not None:               # "terrain_to_sky" px: and up to NASA's own sky, as far as that over the traced line, where the picture is dark and at least 0.9 of the face's level under the line (fully at its level).
            ts9_ = float(spec["terrain_to_sky"]); tl9_ = (np.interp(xx[0] - dxr, SKYL[:, 0], SKYL[:, 1]) + dyr)[None]; lm9_ = res.mean(2).astype(np.float32)      # In places the traced line runs 5 to 13 px under the rock's real edge; those rows of rock were drawn as sky,
            wf9_ = ((yy - tl9_ > 2.0) & (yy - tl9_ < 14.0)).astype(np.float32); fl9_ = cv2.GaussianBlur(lm9_ * wf9_, (0, 0), 8.0) / np.maximum(cv2.GaussianBlur(wf9_, (0, 0), 8.0), 1e-3)      # and the sky's floor and tint over the rock's own light made a band
            ex9_ = ((1.0 - np.clip(sky.astype(np.float32), 0, 1)) * np.clip((yy - (tl9_ - ts9_)) / 2.0, 0, 1) * (yy < tl9_ + 1.0) * np.clip((50.0 - lm9_) / 15.0, 0, 1) * np.clip((lm9_ / np.maximum(fl9_, 1.0) - 0.9) / 0.1, 0, 1)).astype(np.float32); ex9_[1:] = np.minimum(ex9_[1:], ex9_[:-1]); terr_ = np.maximum(terr_, ex9_)      # in the sky's colour along the night skyline, 2 to 3 levels over it. (NASA's own edge, part black sky, stays sky: the top row is left out)
        if sf.get("lit_out"):                                               # "lit_out" [full, none]: only terrain the source shows dark (its level under "full", easing out to "none"). NASA's sunlit plain, dimmed for the night, came
            lo9_ = sf["lit_out"]; lf9_ = np.clip((float(lo9_[1]) - cv2.GaussianBlur(lum, (0, 0), 2.0)) / (float(lo9_[1]) - float(lo9_[0])), 0, 1)      # close to the fill's level after the second sunset, and the drawn texture's light blotches rose through it: soft bluish patches 30 px across, +7 levels in blue (21.5 to 25 s).
            if GT_ is not None: lf9_ = 1.0 - (1.0 - lf9_) * np.clip((yy - ((np.interp(xx[0] - dxr, GT_[:, 0], GT_[:, 1]) + dyr)[None] + 10.0)) / 20.0, 0, 1)      # Below the ridge's foot only: the face keeps its fill where NASA lit it (without it the face went 6 to 20 levels darker at night)
            terr_ = (terr_ * lf9_).astype(np.float32)
        if sf.get("old_out") and FILL is not None and np.shape(FILL[0]) == terr_.shape:      # "old_out": not on NASA's old shadows, which the fill above has already brought to the night ground round them in its colour. NASA shows
            fo9_ = np.clip(FILL[0], 0, 1).astype(np.float32); go9_ = np.zeros_like(fo9_)      # them dark, so this fill laid its own fixed tint over them too: bluer than the bare ground by 2 to 5 in blue minus red, the shapes of the old shadows showing (7.5 to 13 s)
            if isinstance(sf["old_out"], list):                             # [from, to]: only where the ground round the old shadow is not itself being lifted by this fill (its lift, a share of the level, under "from"; fully
                ol9_ = sf["old_out"]; tl9_ = tgt_.mean(2); rl9_ = res.mean(2); sm9_ = 0.06 * np.maximum(tl9_, 1.0)      # kept at "to"). On the ridge's face and the slope by the camera the whole face is lifted; its old shadows left out stayed at the plain's
                lf9_ = ((tl9_ + sm9_ * np.logaddexp(0.0, (rl9_ - tl9_) / sm9_) - rl9_) / np.maximum(tl9_, 1.0) * terr_).astype(np.float32); nf9_ = ((1.0 - fo9_) * terr_).astype(np.float32)      # night level and showed as near-black streaks
                su9_ = level_of(lf9_ * nf9_, nf9_, 18.0); go9_ = np.clip((su9_ - float(ol9_[0])) / (float(ol9_[1]) - float(ol9_[0])), 0, 1).astype(np.float32)      # along its foot, by day too (1 to 3.5 s, 19 to 20 s; 20 to 90 levels)
                go9_ = np.maximum(go9_, pl_).astype(np.float32)               # and only at night (by day NASA's shadows are real, and the fill lifted them; left out, the shaded slope by the camera fell 37 to 30, 18.29 s)
                if GT_ is not None: go9_ = np.maximum(go9_, 1.0 - np.clip((yy - ((np.interp(xx[0] - dxr, GT_[:, 0], GT_[:, 1]) + dyr)[None] + 10.0)) / 20.0, 0, 1)).astype(np.float32)      # and never above the ridge's foot (the plain's own lift at night, 0.11 to 0.19, is near the face's lowest)
                if os.environ.get("DUMP_OLDOUT"): np.savez_compressed(os.environ["DUMP_OLDOUT"] + "_%d.npz" % j, fo=fo9_, su=su9_, lf=lf9_, terr=terr_)
            terr_ = (terr_ * (1.0 - fo9_ * (1.0 - go9_))).astype(np.float32)
        tl_ = tgt_.mean(2); rl_ = res.mean(2); wsf_ = np.clip((tl_ - rl_) / np.maximum(tl_, 1.0), 0, 1) * terr_
        if SKYL is not None: tr9_ = terr_.astype(np.float32)
        if sf.get("smooth_max"):                                            # a smooth maximum: what is darker than the level is brought to it with the texture's colour, what is lit keeps its own (blended by how far under it a pixel was, faces the source left faintly lit by its glare stayed at about two thirds of the level)
            sm2_ = 0.06 * np.maximum(tl_, 1.0); ln2_ = tl_ + sm2_ * np.logaddexp(0.0, (rl_ - tl_) / sm2_); a2_ = np.clip((rl_ / np.maximum(tl_, 1.0) - 0.9) / 0.4, 0, 1)[..., None]
            if sf.get("own_dark_tint"):                                     # "own_dark_tint" [dark level]: what the source shows dark (a slope's or rock's own shaded side) is not lit, however far over the level: as the plain goes dark it takes
                a2_ = a2_ * (1.0 - np.clip((float(sf["own_dark_tint"]) - cv2.GaussianBlur(o @ K3_, (0, 0), 2.0)) / 20.0, 0, 1) * (1.0 - pl_))[..., None]      # the fill's colour too. It kept NASA's own near-grey (a daylight bounce) beside the blue night: an olive smear along the bottom at 6 to 7 s
            if sf.get("earth_shadow_out") and "esw9_" in locals() and np.shape(esw9_) == terr_.shape: terr_ = (terr_ * (1.0 - np.clip(esw9_ * m, 0, 1))).astype(np.float32)      # "earth_shadow_out": not where the Earth's shadows lie: the plain in the main cluster's shadow fell just under the fill's level,
            cu2_ = (tgt_ / np.maximum(tl_, 1.0)[..., None]) * (1 - a2_) + (res / np.maximum(rl_, 1e-3)[..., None]) * a2_; res = res + (cu2_ * ln2_[..., None] - res) * terr_[..., None]      # and the fill's own texture took the ground's place wherever it rose over it: smoky pale blotches with no ripples, 7.5 to 10.5 s. The shadow is the ground's, a little darker
            tx9_ = ((1.0 - a2_[..., 0]) * terr_).astype(np.float32)          # (the share of the drawn texture in each pixel, for the turns below)
        else: res = res + (tgt_ - res) * wsf_[..., None]
        if sf.get("old_colour") and FILL is not None and np.shape(FILL[0]) == terr_.shape:      # "old_colour": NASA's old shadows take the colour of the bare ground round them (each pixel keeps its own brightness and texture). Brought to the
            fo8_ = np.clip(FILL[0], 0, 1).astype(np.float32) * np.clip(terr_ * 4.0, 0, 1) * (1.0 - pl_); lm8_ = res.mean(2); nf8_ = ((1.0 - np.clip(FILL[0] * 2.0, 0, 1)) * terr_).astype(np.float32)      # night ground's level, they kept the fill's own blue
            if float(fo8_.max()) > 0.01:                                    # where this fill lifts the ground round them too, 2.6 to 4.7 in blue minus red over bare ground as bright (7.5 to 13 s)
                dn8_ = level_of(lm8_ * nf8_, nf8_, 18.0); cr8_ = np.stack([level_of(res[..., c_] * nf8_, nf8_, 18.0) for c_ in range(3)], 2) / np.maximum(dn8_, 1e-3)[..., None]
                res = res + (lm8_[..., None] * cr8_ - res) * fo8_[..., None]
        SHF[0] = (lev_, tint_)
        if ROCK and sf.get("rock_relief"):                                  # and the rest of that rock (its top, which the source draws smooth) has the same relief, a little, on the light it has
            res = res * (1.0 + float(sf["rock_relief"]) * cv2.remap(tn_, Xr_, Yr_, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT) * rkw_ * (1.0 - wsf_))[..., None]
    if CRIM[0] is not None and float((CRIM[0][0] * CRIM[0][1]).max()) > 0.02:      # where the rim is out of the Sun it is the face's own dark: the source's lit rim above the traced line was only dimmed with the rest, so it is brought to the level of the face just under it (its texture kept)
        wbd_, mr_, skr_ = CRIM[0]; rl3_ = res.mean(2); dd_ = yy - skr_[None]; wf4_ = ((dd_ > 4.0) & (dd_ < 24.0)).astype(np.float32) * ground; wb4_ = (wbd_ > 0.5).astype(np.float32)
        lf4_ = cv2.GaussianBlur(rl3_ * wf4_, (0, 0), 10.0) / np.maximum(cv2.GaussianBlur(wf4_, (0, 0), 10.0), 1e-3); lb4_ = cv2.GaussianBlur(rl3_ * wb4_, (0, 0), 10.0) / np.maximum(cv2.GaussianBlur(wb4_, (0, 0), 10.0), 1e-3)
        sc4_ = np.clip(lf4_ / np.maximum(lb4_, 1.0), 0.2, 1.0); res = res * (1.0 + (sc4_ - 1.0) * wbd_ * mr_)[..., None]
        if spec["crest_rim"].get("night_rows"):                             # "night_rows": then each row of the band, colour by colour, to the face's own (read along the skyline over some 8 px, 0.7 px up and down).
            nb9_ = float(spec["crest_rim"].get("night_below", 0.0) or 0.0)
            if nb9_ > 0:                                                    # "night_below" px: the levelling takes the face down to this far under the traced line (the band stops 3 to 5 px under it, and a line 2 to 4 px
                wbd_ = np.maximum(wbd_, (np.clip((skr_[None] + nb9_ - yy) / 2.0, 0, 1) * np.clip(yy - skr_[None] + 1.0, 0, 1) * (1.0 - sky.astype(np.float32)) * (np.hypot(xx - SUNPOS[0][0], yy - SUNPOS[0][1]) > float(spec["sky_clean"].get("disc", 28.0)) + 4.0)).astype(np.float32))      # under the silhouette
                wb4_ = (wbd_ > 0.5).astype(np.float32); wf4_ = ((dd_ > nb9_ + 1.0) & (dd_ < nb9_ + 21.0)).astype(np.float32) * ground      # stayed 3 to 7 levels over the face at 10 s), and reads the face under that
            sb9_ = cv2.GaussianBlur(wb4_, (0, 0), sigmaX=8.0, sigmaY=0.7); sf9_ = cv2.GaussianBlur(wf4_, (0, 0), 10.0)      # Measured over the whole band, the rim's thin line (4 to 5 px of it) stayed a smooth grey line over the face all night: 30 to 31 against 27 (12 s), up to 40 (10 s), and greyer
            for c_ in range(3):
                rc9_ = res[..., c_]; lfc_ = cv2.GaussianBlur(rc9_ * wf4_, (0, 0), 10.0) / np.maximum(sf9_, 1e-3); lbc_ = cv2.GaussianBlur(rc9_ * wb4_, (0, 0), sigmaX=8.0, sigmaY=0.7) / np.maximum(sb9_, 1e-3)
                res[..., c_] = rc9_ * (1.0 + (np.clip(lfc_ / np.maximum(lbc_, 1.0), 0.2, 1.0) - 1.0) * wbd_ * mr_)
    # ---------- the sky: stars and the Milky Way come up as the exposure opens for dark ground, and never through glare or through a planet; then the lights that travel across it
    if STARS is not None or MOVERS:
        skyw = np.maximum(cv2.GaussianBlur(sky.astype(np.float32), (0, 0), 1.2), sky.astype(np.float32))
        if SKYL is not None and spec.get("sky_floor"):                     # the sky is everything above the traced skyline, the glare taken off it too (judged by brightness alone, those parts were left out: black blots with no stars)
            skl_ = (np.interp(xx[0] - dxr, SKYL[:, 0], SKYL[:, 1]) + dyr)[None] - 6.5; skyw = np.maximum(skyw, np.clip((skl_ - yy) / 3.0, 0, 1)).astype(np.float32)
        if spec.get("sky_off_terrain") and tr9_ is not None: skyw = (skyw * (1.0 - tr9_)).astype(np.float32)      # "sky_off_terrain": what is drawn as terrain (the ridge's face, down from the traced skyline) takes none of the sky's own light. Where NASA's dark sky reached
        if STARS is not None:
            sdx, sdy = off(0.5 * (c0 + c1), 0.0, i); sw0 = key("star_level", t) * skyw * np.clip(1.0 - lb / spec["stars"].get("glare_lum", 46.0), 0, 1) ** 1.5; sw_ = sw0
            for (px, py, pr) in spec.get("discs", []): sw_ = sw_ * np.clip((np.hypot(xx - px - sdx, yy - py - sdy) - pr) / 2.0, 0, 1)      # the whole disc of the Earth hides the stars behind it, the unlit part too
            stp_ = sky_piece(STARS, sdx, sdy, y0r, Hh, c0, c1)
            if spec["stars"].get("shutter"):                                # "shutter": the stars smear along their motion for that part of a frame's time, as the ground does in the source's fast tilts (they jumped 10 px a frame as sharp dots there)
                v_ = sky_motion(j); L_ = float(spec["stars"]["shutter"]) * math.hypot(v_[0], v_[1])
                if L_ > 0.7:
                    kn_ = int(math.ceil(L_)) | 1; kn_ += 2; ker_ = np.zeros((kn_ * 4, kn_ * 4), np.float32); cc_ = kn_ * 2.0; ux_, uy_ = v_[0] / math.hypot(v_[0], v_[1]), v_[1] / math.hypot(v_[0], v_[1])
                    cv2.line(ker_, (int(round((cc_ - 2 * L_ * ux_) * 1)), int(round(cc_ - 2 * L_ * uy_))), (int(round(cc_ + 2 * L_ * ux_)), int(round(cc_ + 2 * L_ * uy_))), 1.0, 1, cv2.LINE_AA)
                    ker_ = cv2.resize(ker_, (kn_, kn_), interpolation=cv2.INTER_AREA); stp_ = cv2.filter2D(stp_, -1, ker_ / max(float(ker_.sum()), 1e-6))
            res = res + stp_ * sw_[..., None]
            KEEPSKY[0] = (cv2.dilate(((stp_.mean(2) * sw_) > 1.0).astype(np.uint8), np.ones((7, 7), np.uint8)), y0r)      # where a star or planet of ours is drawn (within 3 px): the skyline's rules leave it
            ex_ = key("sky_exposure", t) if spec.get("sky_exposure") else 1.0     # the faint sky comes up as the camera leaves the lamps and its exposure opens, and goes down again when it returns to them
            if MILKY is not None:
                sdf_ = 1.0
                if spec.get("sky_diffuse") is not None:                    # the sky between the stars (the Milky Way's glow, the zodiacal light) is far fainter than the ground the Earth lights: held below it. The Earth's own disc keeps its level
                    sdf_ = float(spec["sky_diffuse"]) * np.ones_like(sw0)
                    dpd_, drm_ = (float(spec["disc_sky_pad"]), 2.0) if spec.get("disc_sky_pad") is not None else (4.0, 4.0)      # ("disc_sky_pad" px: how far past the disc's set radius the Earth's own weight reaches, over 2 px. 4 px past it, over 4, reached 5 px past the face itself,
                    for (px, py, pr) in spec.get("discs", []): sdf_ = np.maximum(sdf_, np.clip((pr + dpd_ - np.hypot(xx - px - sdx, yy - py - sdy)) / drm_, 0, 1))      # and there the sky's glow was not held down: a thin warm ring round the night side's limb, 6 to 15 levels over the face, 12 s)
                wm_ = (sw0 if spec["stars"]["sky_map"].get("earth_night") else sw_) * ex_ * sdf_
                if spec.get("earth") and spec["earth"].get("fixed_night") and spec.get("discs"):      # "fixed_night": the Earth's disc is not faint like the stars. Nothing that hides them hides it, and it lights the plain, which keeps its level through the night: so its night side
                    for (px, py, pr) in spec["discs"]:                      # keeps one level too (it followed the stars' curve and faded to 0.43 as the Sun came back, while the plain it lights did not change)
                        dd_ = np.hypot(xx - px - sdx, yy - py - sdy); dsk_ = np.clip((pr + (float(spec["disc_sky_pad"]) if spec.get("disc_sky_pad") is not None else 4.0) - dd_) / (2.0 if spec.get("disc_sky_pad") is not None else 4.0), 0, 1); fw_ = sw0 / max(key("star_level", t), 1e-3)
                        if spec["earth"].get("face_whole"): fw_ = np.maximum(fw_, float(spec["earth"]["face_whole"]) * min(key("star_level", t) / 1e-3, 1.0) * np.clip((pr - dd_) / 2.0, 0, 1))      # "face_whole": on the disc itself its night side keeps at least this weight, the one it has over the dark fill (0.886 by the glare rule). Beside the crescent the glare rule cut it to nothing, 1 to 2 px short of it: a dark line just inside the crescent
                        wm_ = wm_ * (1 - dsk_) + fw_ * float(spec["earth"]["fixed_night"]) * dsk_
                res = res + sky_piece(MILKY, sdx, sdy, y0r, Hh, c0, c1) * wm_[..., None]
            if spec.get("earth") and spec["earth"].get("night_gain") and ECR[0] is not None:      # the Earth's sunlit crescent is in full sunlight: as the exposure opens for the night it only gets brighter, past white (the night's grading had dimmed it with everything else, to 93 to 130)
                pc_, a1_, b1_, c1_, d1_ = ECR[0]; wn_ = 1.0 if spec["earth"].get("fixed_night") else float(np.clip((key("star_level", t) - 0.35) / 0.65, 0, 1)); gn_ = 1.0 + (float(spec["earth"]["night_gain"]) - 1.0) * wn_
                if wn_ > 0: res[c1_:d1_, a1_:b1_] = np.maximum(res[c1_:d1_, a1_:b1_], np.minimum(pc_ * gn_, 255.0))
            if spec.get("earth") and spec["earth"].get("bloom") and key("star_level", t) > 0.02:      # in an exposure deep enough for the Milky Way the Earth's sunlit crescent is far over white, and spills light round itself
                ecx_, ecy_ = float(ETS[i, 0] + EOFF[0]) - c0, float(ETS[i, 1] + EOFF[1]) - y0r
                if spec["earth"].get("with_sky") and spec.get("discs"): ecx_, ecy_ = float(spec["discs"][0][0]) + sdx - c0, float(spec["discs"][0][1]) + sdy - y0r
                ea_, eb_, ec_, ed_ = int(max(ecx_ - 260, 0)), int(min(ecx_ + 260, cw)), int(max(ecy_ - 260, 0)), int(min(ecy_ + 260, Hh))
                if eb_ > ea_ + 8 and ed_ > ec_ + 8:
                    hot_ = np.clip((lum[ec_:ed_, ea_:eb_] - 150.0) / 60.0, 0, 1) * (np.hypot(xx[ec_:ed_, ea_:eb_] - c0 - ecx_, yy[ec_:ed_, ea_:eb_] - y0r - ecy_) < spec["earth"]["r"] + 6)
                    res[ec_:ed_, ea_:eb_] += ((cv2.GaussianBlur(hot_.astype(np.float32), (0, 0), 5.0) * 2.2 + cv2.GaussianBlur(hot_.astype(np.float32), (0, 0), 22.0) * 3.0) * 255.0 * spec["earth"]["bloom"] * (float(spec["earth"]["fixed_night"]) if spec["earth"].get("fixed_night") else key("star_level", t) * ex_))[..., None] * np.array([1.0, 0.97, 0.94], np.float32)
            if ZOD is not None: res = res + (sky_piece(ZOD, sdx, sdy, y0r, Hh, c0, c1) * sw_ * ex_)[..., None] * np.array([0.84, 0.93, 1.0], np.float32)
        if spec.get("sky_floor") and SKYL is not None: skyw = np.maximum(skyw, np.clip(((np.interp(xx[0] - dxr, SKYL[:, 0], SKYL[:, 1]) + dyr)[None] + 1.0 - yy) / 2.0, 0, 1)).astype(np.float32)
        if spec.get("sky_off_terrain") and tr9_ is not None: skyw = (skyw * (1.0 - tr9_)).astype(np.float32)      # a few px under the traced line, the face's texture there also got the Milky Way and the zodiacal light, and then the sky's tint: a pale greenish line along the night skyline (31 against the face's 25)      # (down to the traced crest: the floor only lifts what is darker than it, so the lit rim is untouched)
        if spec.get("sky_floor"):                                            # the sky is never pitch black: a real lens spreads a little of the frame's light over everything (veiling glare), more while the plain is sunlit, and the stars show through it
            sfl_ = np.array(spec["sky_floor"], np.float32) * (float(spec.get("sky_floor_night", 1.0)) + (1.0 - float(spec.get("sky_floor_night", 1.0))) * float(np.clip(PLAINLIT[0], 0, 1)))
            sfl_ = sfl_[None, None] * np.ones((1, 1, 1), np.float32)
            if SKYL is not None and spec.get("sky_floor_grad"):              # and it is a little lighter toward the horizon, where the bright ground's glare is nearest
                ge_, gs_ = spec["sky_floor_grad"]; skg_ = (np.interp(xx[0] - dxr, SKYL[:, 0], SKYL[:, 1]) + dyr)[None]
                gr7_ = float(ge_) * np.clip(1.0 - (skg_ - yy) / float(gs_), 0, 1)
                if spec.get("sky_floor_grad_neutral"):                        # "sky_floor_grad_neutral" [night share]: that glare is the ground's light spread by the lens, so it is grey, not more of the sky's blue (the sky turned cyan toward the horizon:
                    gn7_ = float(spec["sky_floor_grad_neutral"]); sfl_ = sfl_ + (float(np.mean(spec["sky_floor"])) * (gn7_ + (1.0 - gn7_) * float(np.clip(PLAINLIT[0], 0, 1))) * gr7_)[..., None] * np.ones((1, 1, 3), np.float32)      # blue over green 3.6 to 4.7, red under green 4 to 6), and as strong as the ground below is bright: at night, with the plain lit only by the Earth, only the given share of it
                else: sfl_ = sfl_ * (1.0 + gr7_)[..., None]
            lf_ = sfl_.mean(2); lr_ = res.mean(2); sm_ = 0.04 * np.maximum(lf_, 1.0); ln_ = lf_ + sm_ * np.logaddexp(0.0, (lr_ - lf_) / sm_)      # a smooth maximum: never under the floor, and no dip where the Sun's glow fades into it (a blend weighted by how far under it a pixel is left a faint dark ring there)
            a_ = np.clip((lr_ / np.maximum(lf_, 1.0) - 1.2) / 0.8, 0, 1)[..., None]; cu_ = (sfl_ / np.maximum(lf_, 1.0)[..., None]) * (1 - a_) + (res / np.maximum(lr_, 1e-3)[..., None]) * a_      # dim sky takes the floor's colour (the Milky Way's faint warm glow showed as a brown stain); stars, the Sun's glow and the Earth keep their own      # (by brightness, not channel by channel: where the Sun's warm glow met the bluish floor, a channel-wise max drew a purple ring)
            kt_ = 1 - a_
            if spec.get("sky_floor_tint_keep") and SUNPOS[0] is not None:     # "sky_floor_tint_keep" [power, radius, fade]: round the Sun the floor's tint thins as the glare's light is added to it, (floor / level) to the power
                tk_ = spec["sky_floor_tint_keep"]; ws_ = np.clip((float(tk_[1]) - np.hypot(xx - SUNPOS[0][0], yy - SUNPOS[0][1])) / float(tk_[2]), 0, 1)[..., None]      # (1.22 for levels that follow light to the 0.45), and is not taken off: taken off between 1.2 and 2 times the floor's level,
                kt_ = kt_ * (1 - ws_) + np.clip(lf_ / np.maximum(ln_, 1e-3), 0, 1)[..., None] ** float(tk_[0]) * ws_      # the glow was exactly neutral out to 120 px from the Sun and its tint turned to the sky's within 50 px (22.5 s). Elsewhere (the Earth, the stars) as before
            if spec.get("sky_floor_offset"): cu_ = ln_[..., None] + (sfl_ - lf_[..., None]) * kt_ + (res / np.maximum(lr_, 1e-3)[..., None] - 1.0) * ln_[..., None] * a_      # "sky_floor_offset": the floor's tint is light of its own, so it keeps its own strength and fades out where the glow takes over.
            else: cu_ = cu_ * ln_[..., None]                                 # (scaled with the glow's brightness, where the glow was 1.2 to 2 times the floor, it made a ring half again as blue as the night sky round the Sun)
            if spec.get("sky_glare_add"):                                   # "sky_glare_add" [share, colour kept, night share]: the floor is the lens's veiling glare, light added over the sky, not a level the sky is raised to.
                ga_ = spec["sky_glare_add"]; kc_ = float(ga_[1]); gn9_ = float(ga_[2]) if len(ga_) > 2 else 1.0      # Raised to a floor, everything in the sky dimmer than it (the Milky Way's lanes, faint stars) was one flat colour; added, it keeps its own shape.
                g9_ = sfl_ * float(ga_[0]) * (gn9_ + (1.0 - gn9_) * float(np.clip(PLAINLIT[0], 0, 1))); tl9_ = lr_ + g9_.mean(2)      # The glare is the share of the floor, less at night (with no sunlit ground in view there is less light to spread)
                cd9_ = (sfl_ / np.maximum(lf_, 1.0)[..., None] * (1.0 - kc_) + res / np.maximum(lr_, 1e-3)[..., None] * kc_) * tl9_[..., None]      # dim sky: its own brightness and the glare, in the floor's colour with a part of its own
                cu_ = cd9_ * (1 - a_) + (res + g9_) * a_                    # stars, the Sun's glow and the Earth keep their own colour, with the glare over them
            res = res + (cu_ - res) * skyw[..., None]
            if spec.get("crest_floor") and SKYL is not None and PLAINLIT[0] < 0.1:      # "crest_floor" [depth, share, face band, sigma]: at night (the plain out of the Sun) the strip under the crest, down to depth px, is lifted (multiplied: its texture stays) to at least share of the face's level just under it.
                cf_ = spec["crest_floor"]; dpt_ = float(cf_[0]); sgf_ = float(cf_[3]); dy3_ = yy - (np.interp(xx[0] - dxr, SKYL[:, 0], SKYL[:, 1]) + dyr)[None]      # NASA's face is darker in a band up to about 27 px tall right under the crest (about 16 against the face's 24 at 10 to 13 s), too tall for the seam's closing below
                wb3_ = (np.clip(dy3_ / 2.0, 0, 1) * np.clip((dpt_ - dy3_) / 6.0, 0, 1)).astype(np.float32); wb3_ = np.maximum(wb3_, (tr9_ * (dy3_ < 2.0)).astype(np.float32)) if spec.get("terrain_to_sky") and tr9_ is not None else wb3_; wf3_ = ((dy3_ > dpt_) & (dy3_ < dpt_ + float(cf_[2]))).astype(np.float32); lr3_ = res.mean(2).astype(np.float32)
                mf3_ = cv2.GaussianBlur(lr3_ * wf3_, (0, 0), 2.0 * sgf_) / np.maximum(cv2.GaussianBlur(wf3_, (0, 0), 2.0 * sgf_), 1e-3); mb3_ = cv2.GaussianBlur(np.minimum(lr3_, 1.2 * mf3_) * wb3_, (0, 0), sgf_) / np.maximum(cv2.GaussianBlur(wb3_, (0, 0), sgf_), 1e-3)      # (the crest's lit rim left out of the strip's level: counted in, it hid a dark patch beside it)
                gn3_ = np.clip(float(cf_[1]) * mf3_ / np.maximum(mb3_, 2.0), 1.0, 2.5); res = res * (1.0 + (gn3_ - 1.0) * wb3_ * (np.clip(m, 0, 1) if spec.get("crest_floor_shaded") else 1.0) * (1.0 - float(PLAINLIT[0]) / 0.1))[..., None]      # ("crest_floor_shaded": only where the strip is in shade. While the crest's top was sunlit and the plain still dark, 13 to 15.8 s, its lit streaks were lifted too, to 255 and over, and dropped back in 3 frames as the plain lit)
            if spec.get("crest_seam") and SKYL is not None:
                cs_ = spec["crest_seam"]; skc_ = (np.interp(xx[0] - dxr, SKYL[:, 0], SKYL[:, 1]) + dyr)[None]; bnd_ = (np.clip((yy - skc_ + float(cs_[0])) / 1.0, 0, 1) * np.clip((skc_ + float(cs_[1]) - yy) / float(cs_[3] if len(cs_) > 3 else 1.0), 0, 1)).astype(np.float32)      # (a 4th number: its foot soft over that many px; cut off hard 12 px down, it left a 2 px dark line along it)
                lr2_ = res.mean(2).astype(np.float32); cl_ = cv2.morphologyEx(lr2_, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (int(cs_[4]) if len(cs_) > 4 else 1, 2 * int(cs_[2]) + 1)))      # (a 5th number: closed that many columns wide; closed column by column, it left blocks with straight sides)
                g2_ = np.clip(np.minimum(cl_, lf_) - lr2_, 0, None) * bnd_
                if len(cs_) > 5: g2_ = cv2.morphologyEx(g2_, cv2.MORPH_OPEN, np.ones((1, int(cs_[5])), np.uint8))      # (a 6th number: only a dip that runs on that many px along the crest is a seam; a fleck of the face's texture is left. Filled, a far hill's face under the notch at 0 to 2 s and 21.5 to 25 s was flattened into a smooth grey dome)
                res = res * np.clip((lr2_ + g2_) / np.maximum(lr2_, 4.0), 1.0, 4.0)[..., None]
        for mv in MOVERS:
            pth = np.array(mv["path"], float)
            if mv["type"] == "person" and mv.get("trail") and t > pth[0, 0]:      # trodden ground: where someone has walked the surface is left a little darker (the paths of the Apollo crews still show from orbit as dark lines). It stays after they have gone
                tb0, tb1 = T[i, 2 * mv["anchor"] + 1]; tt_ = np.r_[pth[pth[:, 0] < min(t, pth[-1, 0]), 0], min(t, pth[-1, 0])]; pts_ = np.c_[tb0 + np.interp(tt_, pth[:, 0], pth[:, 1]) - c0, tb1 + np.interp(tt_, pth[:, 0], pth[:, 2]) - y0r]
                if len(pts_) > 1 and pts_[:, 0].max() > -50 and pts_[:, 0].min() < cw + 50:
                    xa_, ya_ = int(max(pts_[:, 0].min() - 6, 0)), int(max(pts_[:, 1].min() - 6, 0)); xb_, yb_ = int(min(pts_[:, 0].max() + 6, cw)), int(min(pts_[:, 1].max() + 6, Hh))
                    if xb_ > xa_ + 2 and yb_ > ya_ + 2:
                        tm_ = np.zeros((yb_ - ya_, xb_ - xa_), np.float32); cv2.polylines(tm_, [np.round((pts_ - [xa_, ya_]) * 8).astype(np.int32)], False, 1.0, max(1, int(round(0.09 * mv.get("height", 16.0) * float(scale[i])))), cv2.LINE_AA, 3)
                        res[ya_:yb_, xa_:xb_] *= (1 - float(mv["trail"]) * cv2.GaussianBlur(tm_, (0, 0), 0.7) * ground[ya_:yb_, xa_:xb_])[..., None]
            if not (pth[0, 0] <= t <= pth[-1, 0]): continue
            if mv["type"] == "person":                                      # someone on foot. In sunlight: a figure in a white suit with the long shadow the low Sun gives. In the dark: the suit at the night's level and a helmet lamp
                bx0, by0 = T[i, 2 * mv["anchor"] + 1]; fx = bx0 + float(np.interp(t, pth[:, 0], pth[:, 1])) - c0; fy = by0 + float(np.interp(t, pth[:, 0], pth[:, 2])) - y0r; hh = mv.get("height", 16.0) * float(scale[i]); zs = hh / 20.3
                vx_ = float(np.interp(t + 0.15, pth[:, 0], pth[:, 1]) - np.interp(t - 0.15, pth[:, 0], pth[:, 1])); vy_ = float(np.interp(t + 0.15, pth[:, 0], pth[:, 2]) - np.interp(t - 0.15, pth[:, 0], pth[:, 2])); moving = math.hypot(vx_, vy_) > 0.25
                step = math.sin(t * mv.get("pace", 5.2) + mv["anchor"]) if moving else 0.15; face = (1.0 if vx_ >= 0 else -1.0) if moving else mv.get("face", 1.0)
                if spec.get("figure_turn"):                              # "figure_turn" s: they turn round over that long. Set by the way they walk, the facing flipped in one frame as a figure set off
                    def fz_(tq_): vq_ = (float(np.interp(tq_ + 0.15, pth[:, 0], pth[:, 1]) - np.interp(tq_ - 0.15, pth[:, 0], pth[:, 1])), float(np.interp(tq_ + 0.15, pth[:, 0], pth[:, 2]) - np.interp(tq_ - 0.15, pth[:, 0], pth[:, 2]))); return (1.0 if vq_[0] >= 0 else -1.0) if math.hypot(*vq_) > 0.25 else mv.get("face", 1.0)
                    face = float(np.mean([fz_(t + d_) for d_ in np.linspace(-0.5, 0.5, 13) * float(spec["figure_turn"])]))      # (the helmet lamp jumped 4 px across the head at 14.08 s); midway they face the camera
                xa, xb, ya, yb = fx - 5.5 * hh, fx + 5.5 * hh, fy - 2.2 * hh, fy + 2.6 * hh
                if SUNG:                                                    # the box drawn in holds the whole shadow, however long the low Sun makes it
                    ux0, uy0 = fx + c0 - (SUNG[0] + dx), fy + y0r - (SUNG[1] + dy); nu0 = math.hypot(ux0, uy0); q0 = min(hh / math.tan(math.radians(sun_elev(t))) / (spec["stars"]["px_per_deg"] * 180.0 / math.pi), 0.85); L0 = nu0 * q0 / (1.0 - q0)
                    L0 = L0 * 1.35; xa, xb, ya, yb = min(xa, fx + ux0 / nu0 * L0 - hh), max(xb, fx + ux0 / nu0 * L0 + hh), ya, max(yb, fy + uy0 / nu0 * L0 + hh)      # (and its soft tip: the Sun's 0.53 degrees over its height, of the length)
                xa, xb, ya, yb = int(max(xa, 0)), int(min(xb, cw)), int(max(ya, 0)), int(min(yb, Hh))
                if xb <= xa or yb <= ya or not (0 <= fx < cw and 0 <= fy < Hh): continue
                if os.environ.get("DUMP_MOVERS"): print("person", MOVERS.index(mv), "anchor", mv["anchor"], "frame x %.0f y %.0f" % (fx + c0 - xw, fy + y0r - yw), "height %.1f" % hh)
                X, Y = xx[ya:yb, xa:xb] - c0 - fx, yy[ya:yb, xa:xb] - y0r - fy; sun = (1.0 - float(mls_[int(fy), int(fx)])) * float(wb[max(int(fy) - 2, 0):int(fy) + 3, max(int(fx) - 3, 0):int(fx) + 4].mean()); gfa = min(1.0, (t - pth[0, 0]) / 0.4, (pth[-1, 0] - t) / 0.4) if mv.get("fade", True) else 1.0
                lean_ = 0.0; kneel_ = 0.0
                if mv.get("work") and not moving:                           # "work": [seconds per round, offset, degrees]: they bend to something on the ground, stay down a while, and straighten, each over about a second
                    wp_ = ((t + mv["work"][1]) % mv["work"][0]) / mv["work"][0]; sm_w = lambda a_, b_, x_: float(np.clip((x_ - a_) / (b_ - a_), 0, 1)) ** 2 * (3 - 2 * float(np.clip((x_ - a_) / (b_ - a_), 0, 1))); dn_ = sm_w(0.18, 0.34, wp_) * (1 - sm_w(0.66, 0.82, wp_)); lean_ = (mv["work"][2] if len(mv["work"]) > 2 else 40.0) * dn_; kneel_ = (mv["work"][3] if len(mv["work"]) > 3 else 0.0) * dn_      # a fourth number: how far they go down on their knees (0 to 1)
                pf_ = (8.1 * (1 - 0.57 * kneel_) + 12.7 * math.cos(math.radians(lean_))) / 20.8      # how tall the figure stands in this pose, against upright: its shadow is that much shorter
                if SUNG and sun > 0.02:                                     # the shadow: a body's width at the feet, drawn out along the Sun's ray and softer toward its far end. Its length is the body's height over the tangent of the Sun's height,
                    ux, uy = fx + c0 - (SUNG[0] + dx), fy + y0r - (SUNG[1] + dy); nu = math.hypot(ux, uy); ux, uy = ux / nu, uy / nu; pd_ = spec["stars"]["px_per_deg"] if spec.get("stars") else 105.0      # seen as foreshortened as the ground is there: least when the Sun is off to the side, most when the shadow points at the camera
                    daz, dep = math.radians(abs(ux * nu) / pd_), math.radians(max(uy * nu, 0.0) / pd_); qq_ = min(spec.get("drawn_shadow_scale", 1.0) * hh * pf_ / math.tan(math.radians(sun_elev(t))) * math.cos(daz) / (pd_ * 180.0 / math.pi), 0.85); Ls = nu * qq_ / (1.0 - qq_); Pp = X * ux + Y * uy; Qq = -X * uy + Y * ux      # exactly: along the ray, distance from the point under the Sun goes as 1 / depth, so the tip is at nu / (1 - h cot(e) / f)
                    if os.environ.get("DEBUG_LS"): print("figure %d t %.2f: foot %.0f,%.0f height %.1f nu %.0f Sun %.2f deg shadow %.1f px sun %.2f" % (MOVERS.index(mv), t, fx + c0 - xw, fy + y0r - yw, hh, nu, sun_elev(t), Ls, sun), flush=True)
                    pen_ = min(0.53 / sun_elev(t), 0.6); a_sh = np.clip(Pp / 1.5 + 0.6, 0, 1) * np.clip((Ls * (1 + pen_ / 2) - Pp) / (pen_ * Ls), 0, 1) * np.exp(-(Qq / (0.13 * hh + 0.012 * np.maximum(Pp, 0))) ** 2) * 0.9 * sun * gfa * (1 - mls_[ya:yb, xa:xb]) * ground[ya:yb, xa:xb] * wb[ya:yb, xa:xb]
                    if OUTW[0] is not None and OUTW[0].shape == res.shape[:2]: lv0_ = spec.get("drawn_shadow_level", 0.25); a_sh = a_sh * np.clip((OUTW[0][ya:yb, xa:xb] - lv0_) / (1.0 - lv0_), 0, 1)      # (where it falls inside a mast's or a module's longer shadow it takes no more light away: the ground there has none)
                    res[ya:yb, xa:xb] -= res[ya:yb, xa:xb] * ((1.0 - spec.get("drawn_shadow_level", 0.25)) * a_sh)[..., None]      # the same neutral dark as the source's own shadows, not the night's colour
                spr, sal = person_sprite(step, face, 1.0 if not SUNG or SUNG[0] + dx > fx + c0 else -1.0, lean_, kneel_); Mp = np.float32([[zs, 0, fx - xa - 8.0 * zs], [0, zs, fy - ya - 21.9 * zs]])
                if spec.get("figure_ss"): pc, pa = figure_place(step, face, 1.0 if not SUNG or SUNG[0] + dx > fx + c0 else -1.0, lean_, kneel_, zs, fx - xa, fy - ya, xb - xa, yb - ya); pa = (pa * gfa)[..., None]
                else: pc = cv2.warpAffine(spr, Mp, (xb - xa, yb - ya), flags=cv2.INTER_AREA); pa = (cv2.warpAffine(sal, Mp, (xb - xa, yb - ya), flags=cv2.INTER_AREA) * gfa)[..., None]
                res[ya:yb, xa:xb] = res[ya:yb, xa:xb] * (1 - pa) + pc * (sun + (1 - sun) * K[None, None] * deep * 1.15) * pa
                if sun < 0.6:                                               # the helmet lamp, and the ground it lights a few steps ahead
                    gl_ = (1 - sun / 0.6) * gfa; ln_ = math.radians(lean_); hx, hy = face * (2.2 * math.cos(ln_) + 8.1 * math.sin(ln_)) * zs, (-8.1 + 4.6 * kneel_ + 2.2 * math.sin(ln_) - 8.1 * math.cos(ln_)) * zs; dot_ = 235.0 * np.exp(-((X - hx) ** 2 + (Y - hy) ** 2) / (2 * (0.5 + 0.045 * hh) ** 2)); pl_ = (0.36 + 0.3 * math.sin(ln_)) * np.exp(-(((X - face * (0.9 - 0.45 * math.sin(ln_)) * hh) / ((0.9 - 0.4 * math.sin(ln_)) * hh)) ** 2 + (Y / (0.26 * hh)) ** 2))      # bent over, the lamp points down: a smaller, brighter pool just ahead of the feet
                    if spec.get("lamp_exposure", {}).get("helmets"):        # ("helmets": the ground a helmet lamp lights shows only in the night's exposure, as the base lamps' pools do; the lamp itself shows in both.
                        le9_ = spec["lamp_exposure"]; pl_ = pl_ * float(np.clip((key("star_level", t) - float(le9_.get("day", 0.35))) / (1.0 - float(le9_.get("day", 0.35))), 0, 1)) ** float(le9_.get("power", 2.0))      # By day, with sunlit terrain in view, they lit pools 20 levels over the shaded plain at 22 to 25 s)
                    res[ya:yb, xa:xb] += (gl_ * dot_)[..., None] * np.array([0.92, 0.97, 1.0], np.float32) + np.maximum(o[ya:yb, xa:xb] * 0.8 - res[ya:yb, xa:xb], 0) * (gl_ * pl_ * ground[ya:yb, xa:xb])[..., None]
                continue
            if mv["type"] in ("walker", "rover"):                           # a light carried over the ground: it keeps its place by a lamp that is followed through the shot ("anchor"), bobs with each step, and throws a small pool ahead of itself
                bx0, by0 = T[i, 2 * mv["anchor"] + 1]; wx = bx0 + float(np.interp(t, pth[:, 0], pth[:, 1])) - c0; wy = by0 + float(np.interp(t, pth[:, 0], pth[:, 2])) + (0.7 * math.sin(t * 11.0 + mv["anchor"]) if mv["type"] == "walker" else 0.0) - y0r
                ahead = 1.0 if pth[-1, 1] >= pth[0, 1] else -1.0; big_ = mv["type"] == "rover"; xa, xb, ya, yb = int(max(wx - 60, 0)), int(min(wx + 60, cw)), int(max(wy - 30, 0)), int(min(wy + 30, Hh))
                if xb <= xa or yb <= ya: continue
                X, Y = xx[ya:yb, xa:xb] - c0 - wx, yy[ya:yb, xa:xb] - y0r - wy; g_ = mv.get("gain", 1.0) * min(1.0, (t - pth[0, 0]) / 0.5, (pth[-1, 0] - t) / 0.5) * float(m[int(np.clip(wy, 0, Hh - 1)), int(np.clip(wx, 0, cw - 1))])
                dot_ = 230.0 * np.exp(-(X * X + (Y + (3 if big_ else 5)) ** 2) / (2 * (1.5 if big_ else 1.1) ** 2)); pl_ = (0.5 if big_ else 0.34) * np.exp(-(((X - ahead * (16 if big_ else 9)) / (20 if big_ else 11)) ** 2 + (Y / (5 if big_ else 3.5)) ** 2))
                res[ya:yb, xa:xb] += (g_ * dot_)[..., None] * np.array([0.92, 0.97, 1.0], np.float32) + np.maximum(o[ya:yb, xa:xb] * 0.8 - res[ya:yb, xa:xb], 0) * (g_ * pl_)[..., None]
                continue
            if mv["type"] == "lander":                                      # a craft does not change speed in an instant: its path between the keys is rounded over about a second
                glide_ = lambda tt, c_: float(np.interp(tt + np.linspace(-0.5, 0.5, 11), pth[:, 0], pth[:, c_]).mean()); px = glide_(t, 1) + dx; py = glide_(t, 2) + dy
            else: px = float(np.interp(t, pth[:, 0], pth[:, 1])) + dx; py = float(np.interp(t, pth[:, 0], pth[:, 2])) + dy
            R_ = {"dust": 300, "lander": 420, "station": 60}.get(mv["type"], 40)
            xa, xb, ya, yb = int(max(px - R_ - c0, 0)), int(min(px + R_ - c0, cw)), int(max(py - R_ - y0r, 0)), int(min(py + R_ - y0r, Hh))
            if xb <= xa or yb <= ya: continue
            if KEEPSKY[0] is not None: cv2.circle(KEEPSKY[0][0], (int(round(px - c0)), int(round(py - y0r))), 8, 1, -1)      # (and a craft in the sky)
            X, Y = xx[ya:yb, xa:xb] - px, yy[ya:yb, xa:xb] - py; g_ = mv.get("gain", 1.0) * min(1.0, (t - pth[0, 0]) / 0.3, (pth[-1, 0] - t) / 0.3); on_sky = skyw[ya:yb, xa:xb]
            if mv["type"] in ("orbiter", "station") and spec.get("star_level"): g_ *= float(np.clip(key("star_level", t) / 0.5, 0, 1))      # a spacecraft in orbit is a point like a star: an exposure for sunlit ground does not show it
            if mv["type"] == "lander":
                # the exhaust leaves down and ahead (the engine is braking and holding the lander up at once); in vacuum it spreads into a wide, thin fan that the Sun lights
                vx_ = glide_(t + 0.1, 1) - glide_(t - 0.1, 1); vy_ = glide_(t + 0.1, 2) - glide_(t - 0.1, 2); nv = math.hypot(vx_, vy_) + 1e-6
                ax_, ay_ = 0.5 * vx_ / nv, 0.5 * vy_ / nv + 0.5; na = math.hypot(ax_, ay_); ax_, ay_ = ax_ / na, ay_ / na; s_ = X * ax_ + Y * ay_; d_ = -X * ay_ + Y * ax_; sp_ = np.maximum(s_, 0)
                flick = 1.0 + 0.05 * math.sin(t * 7.3) + 0.03 * math.sin(t * 12.1)          # the flame breathes slowly; nothing here changes faster than 24 frames a second can show
                streak_ = 1.0 + 0.22 * np.sin(d_ / (1.6 + 0.05 * sp_) + t * 2.0) * np.clip(sp_ / 40.0, 0, 1)      # the fan is not smooth: it is drawn out in fine streaks that drift
                th_p = np.arctan2(np.abs(d_), s_); rho_p = np.hypot(s_, d_)      # with nothing round it to hold it in, exhaust opens into a wide soft fan (here to about 60 degrees either side of its axis) and thins with the square of the distance: no beams, no edges
                v_ = mv.get("core", 1.0) * (255.0 * np.exp(-(X * X + Y * Y) / (2 * 2.2 ** 2)) + 60.0 * flick * np.exp(-(X * X + Y * Y) / (2 * 7.0 ** 2))) + mv.get("plume", 1.0) * flick * (1.0 + 0.06 * (streak_ - 1.0)) * 120.0 * np.exp(-(th_p / mv.get("fan", 0.55)) ** 2) / (1.0 + (rho_p / 20.0) ** 2) * np.exp(-rho_p / 260.0)
                colr = np.array([1.0, 0.93, 0.86], np.float32)
                # the craft itself, as small as it would be from here, leaning the way its engine pushes; and a strobe that flashes
                bx, by = X + ax_ * 16.0, Y + ay_ * 16.0; strobe = 255.0 * np.exp(-(bx ** 2 + by ** 2) / (2 * 1.3 ** 2)) * (1.0 if ((t + 0.55) % 1.1) < 0.13 else 0.0); v_ = v_ + strobe
                jp_ = (t * 0.55 + mv["path"][0][0] * 0.37) % 1.0                    # now and then a small jet to one side keeps it upright: a short sunlit puff (a quarter of a second, rising and falling smoothly)
                if jp_ < 0.14 and mv.get("jets", True):
                    je_ = math.sin(math.pi * jp_ / 0.14) ** 2; js_ = 1.0 if int(t * 0.55 + mv["path"][0][0] * 0.37) % 2 else -1.0; jx_, jy_ = X + ax_ * 21.0, Y + ay_ * 21.0; ja_ = (-jx_ * ay_ + jy_ * ax_) * js_; jc_ = jx_ * ax_ + jy_ * ay_
                    v_ = v_ + 85.0 * je_ * np.exp(-(jc_ / (1.2 + 0.32 * np.maximum(ja_, 0))) ** 2) * np.exp(-np.maximum(ja_, 0) / 13.0) * (ja_ > 2.5)
                sz_ = mv.get("size", 1.0); spr, sal = lander_sprite(-math.degrees(math.atan2(ax_, ay_)), mv.get("sun_side", 1.0), int(round(26 * sz_)), mv.get("lit_part", 0.5), mv.get("flame_light", 0.0) * flick); ox_, oy_ = px - ax_ * 1.0 - 13.0 * sz_, py - ay_ * 1.0 - 17.5 * sz_      # the engine bell sits on the light
                Ms = np.float32([[1, 0, ox_ - c0 - xa], [0, 1, oy_ - y0r - ya]]); big_s = cv2.warpAffine(spr, Ms, (xb - xa, yb - ya), flags=cv2.INTER_LINEAR); big_a = cv2.warpAffine(sal, Ms, (xb - xa, yb - ya), flags=cv2.INTER_LINEAR) * on_sky * g_
                if mv.get("clip_y") is not None: big_a = big_a * np.clip((mv["clip_y"] + dy - yy[ya:yb, xa:xb]) / 3.0, 0, 1)
                res[ya:yb, xa:xb] = res[ya:yb, xa:xb] * (1 - big_a[..., None]) + big_s * big_a[..., None]
                if mv.get("clip_y") is not None and mv.get("pool", True):   # near the ground its flame lights the ground under it: a pool that grows and tightens as it comes down
                    near = float(np.clip(1 - (mv["clip_y"] + dy - py) / 150.0, 0, 1))
                    if near > 0:
                        gy0 = mv["clip_y"] + dy + 16; gxa, gxb, gya, gyb = int(max(px - 260 - c0, 0)), int(min(px + 260 - c0, cw)), int(max(gy0 - 60 - y0r, 0)), int(min(gy0 + 90 - y0r, Hh))
                        if gxb > gxa and gyb > gya:
                            GX, GY = xx[gya:gyb, gxa:gxb] - px, yy[gya:gyb, gxa:gxb] - gy0; pool_ = 120.0 * near ** 1.5 * g_ * flick * np.exp(-((GX / (190 - 110 * near)) ** 2 + (GY / (34 - 14 * near)) ** 2))
                            res[gya:gyb, gxa:gxb] += (pool_ * (1 - skyw[gya:gyb, gxa:gxb]))[..., None] * np.array([1.0, 0.95, 0.9], np.float32)
            elif mv["type"] == "dust":                                      # touchdown beyond a ridge: sunlit dust thrown up in a low, wide fan, seen only where it rises above the ridge line; it spreads and thins in seconds
                a_ = (t - pth[0, 0]) / (pth[-1, 0] - pth[0, 0]); rx, ry = 30 + 190 * a_ ** 0.6, 10 + 55 * a_ ** 0.6
                v_ = 115.0 * (1 - a_) ** 1.6 * min(1.0, a_ / 0.08) * np.exp(-((X / rx) ** 2 + (Y / ry) ** 2)); colr = np.array([0.95, 0.97, 1.0], np.float32); g_ = mv.get("gain", 1.0)      # centred just below the ridge line: the ridge itself cuts it off
            elif mv["type"] == "station":                                   # a station in orbit, large enough to show a shape: a lit body with solar wings either side, turning slowly end over end as it crosses
                ca, sa = math.cos(0.5 + 0.12 * t), math.sin(0.5 + 0.12 * t); z_ = mv.get("size", 0.45); U, V = (X * ca + Y * sa) / z_, (-X * sa + Y * ca) / z_
                v_ = 250.0 * np.exp(-((U / 2.6) ** 4 + (V / 1.5) ** 4)) + 170.0 * np.exp(-(((np.abs(U) - 4.6) / 2.6) ** 4 + (V / 2.4) ** 4)) + 26.0 * np.exp(-(X * X + Y * Y) / (2 * 6.0 ** 2)); colr = np.array([0.93, 0.97, 1.0], np.float32)
            else:                                                           # a spacecraft in orbit in sunlight: a steady point
                v_ = 235.0 * np.exp(-(X * X + Y * Y) / (2 * 1.15 ** 2)) + 18.0 * np.exp(-(X * X + Y * Y) / (2 * 4.0 ** 2)); colr = np.array([0.96, 0.98, 1.0], np.float32)
            if mv.get("clip_y") is not None: v_ = v_ * np.clip((mv["clip_y"] + dy - yy[ya:yb, xa:xb]) / 3.0, 0, 1)      # a ridge line it goes behind
            res[ya:yb, xa:xb] += (g_ * v_ * on_sky)[..., None] * colr      # the light is only drawn on sky
    pool = np.zeros((Hh, cw, 3), np.float32); pooly = np.zeros((Hh, cw, 3), np.float32); core = np.zeros((Hh, cw, 3), np.float32); s = float(scale[i]); lx = xx - c0; ly_ = yy - y0r
    for k_, l in enumerate(L):
        if l.get("glint"):                                                  # foil or glass that flashes for a moment as the edge of the sunlight crosses it
            ggx, ggy = T[i, 2 * k_ + 1]; ga_, gr_, gl_, _ = shadow_coord(np.float32(ggx), np.float32(ggy), i); mm_ = float(shade(np.float32(ga_), np.float32(gr_), t, 0.0, gl_)); v = l["glint"] * math.exp(-((mm_ - 0.35) / 0.2) ** 2) * (mm_ < 0.97) * (mm_ > 0.01); ON[k_].append(0.0)
        else: v = lamp_on(k_, i, t); ON[k_].append(v)
        if v <= 0: continue
        if not l.get("blink") and not l.get("glint"):
            v *= 1.0 + 0.02 * math.sin(t * (1.3 + 0.21 * (k_ % 9)) + k_)   # a lamp comes up as the dark reaches it and then drifts a little, slowly. (It used to stutter as it struck and shimmer; on a phone that read as a fault in the picture.)
        (ax, ay), (gx, gy) = T[i, 2 * k_], T[i, 2 * k_ + 1]
        if not (c0 - 400 < ax < c1 + 400): continue
        ax, gx, ay, gy = ax - c0, gx - c0, ay - y0r, gy - y0r; R = l.get("reach", 90.0) * s; col = np.array(l.get("color", [1.0, 0.86, 0.66]), np.float32)[::-1]
        x_a, x_b, y_a, y_b = int(max(gx - 3.2 * R, 0)), int(min(gx + 3.2 * R, cw)), int(max(gy - 1.6 * R, 0)), int(min(gy + 1.6 * R, Hh))
        if x_b > x_a and y_b > y_a and R > 0:
            q9_ = ((lx[y_a:y_b, x_a:x_b] - gx) / R) ** 2 + ((ly_[y_a:y_b, x_a:x_b] - gy) / (l.get("tall", 0.34) * R)) ** 2; g = np.exp(-q9_ * 1.6)
            if spec.get("lamp_falloff"): lf9_ = spec["lamp_falloff"]; g = g * (1.0 - 0.3 * float(lf9_[0])) + float(lf9_[0]) * (1.0 + q9_ / float(lf9_[1]) ** 2) ** -1.5      # "lamp_falloff" [share, height]: light from a point at that height (in reaches) falls off with the cube of the slant distance: a bright spot under the lamp. A pool drawn as a soft ellipse alone read flat
            (pooly if l.get("keep_shadows") else pool)[y_a:y_b, x_a:x_b] += (0.55 * v * l.get("gain", 1.0) * g)[..., None] * col
        rr = l.get("glow", 34.0) * s; x_a, x_b, y_a, y_b = int(max(ax - 3 * rr, 0)), int(min(ax + 3 * rr, cw)), int(max(ay - 3 * rr, 0)), int(min(ay + 3 * rr, Hh))
        if x_b > x_a and y_b > y_a:
            d2 = (lx[y_a:y_b, x_a:x_b] - ax) ** 2 + (ly_[y_a:y_b, x_a:x_b] - ay) ** 2; pool[y_a:y_b, x_a:x_b] += (0.38 * v * l.get("gain", 1.0) * np.exp(-d2 / (rr * rr)))[..., None] * col
            c = np.exp(-d2 / (2 * (l.get("size", 3.0) * s * 0.8) ** 2)) + 0.16 * np.exp(-d2 / (2 * (l.get("size", 3.0) * s * 4.0) ** 2))      # a hard small source and a little lens bloom round it, not a soft ball
            if l.get("spikes"): ex_, ey_ = np.abs(lx[y_a:y_b, x_a:x_b] - ax), np.abs(ly_[y_a:y_b, x_a:x_b] - ay); c = c + 0.42 * (np.exp(-ex_ / l["spikes"]) * np.exp(-(ey_ / 0.8) ** 2) + np.exp(-ey_ / (0.6 * l["spikes"])) * np.exp(-(ex_ / 0.8) ** 2))
            core[y_a:y_b, x_a:x_b] += (255.0 * v * c)[..., None] * (0.55 + 0.45 * col)
    gfree = on_n * wb[..., None] + np.minimum(soft * lift[..., None] / K[None, None], 255.0) * (1 - wb[..., None])      # the ground as the source has it, with the Sun's shadows of objects lifted out: a lamp beside a module lights the ground where the Sun's shadow of that module lay
    if FILL is not None: gfree = gfree + ((FILL[2] / FILL[3] + FILL[1] * (1.0 + spec.get("night_detail", 0.0)) - gfree.mean(2)) * FILL[0])[..., None]      # under a lamp too, an old shadow is ground like the ground round it
    if LIFTG[0] is not None and spec["long_shadows"].get("lamp_lift"):    # and the Sun's old shadows lifted out of the night are lifted out of what the lamps light too (a rover's own lamp showed its old Sun shadow as a hard dark wedge)
        lg_ = LIFTG[0][0](gfree, LIFTG[0][1], 0.15, **LIFTG[0][3]); fg3_ = 1.0 + (lg_ - 1.0) * (LIFTG[0][2][..., None] if lg_.ndim == 3 else LIFTG[0][2]); gfree = gfree * (fg3_ if fg3_.ndim == 3 else fg3_[..., None])
    lex_ = 1.0
    if spec.get("lamp_exposure"):                                           # "lamp_exposure" {day, power}: the light the lamps throw on the ground shows only in the night's exposure, as the Earth's shadows do. While sunlit terrain is in view the frame is exposed
        le_ = spec["lamp_exposure"]; lex_ = float(np.clip((key("star_level", t) - float(le_.get("day", 0.35))) / (1.0 - float(le_.get("day", 0.35))), 0, 1)) ** float(le_.get("power", 2.0))      # for it, and a lamp's pool is a few hundredths of the light the shaded plain gets from that terrain (the pools read the same by day as at night). The lamps themselves still show
    lxa_, lxw_ = (1.0, lex_) if spec.get("lamp_exposure", {}).get("excess") else (lex_, 1.0)      # "excess": what a pool adds over the dim ground goes with the exposure, in proportion. Scaling the lamp's light instead,
    amount = 0.72 * lxa_ * (1 - np.exp(-1.5 * pool.max(2, keepdims=True))); tint = pool / np.maximum(pool.max(2, keepdims=True), 1e-6); rf9_ = res / np.maximum(ESF[0], 0.3)[..., None] if (ESF[0] is not None and spec["earth_shadows"].get("lamps_through")) else res; res = res + POOLX(gfree * tint * amount, rf9_) * (m * ground * lxw_)[..., None]      # ("lamps_through": what a lamp adds is measured against the ground as it would be without the Earth's shadows: they take away Earthlight only. Measured against the darker ground in them, a pool stopped in a straight line where they began, 7.3 to 13 s)      # the pools were gone once it fell under the ground's own level, at three quarters of the exposure (12.6 to 13.2 s)      # lamp light is added to the dim ground, and shows it as the source shot has it
    if pooly.max() > 0:                                                    # a lamp marked "keep_shadows" stands on the Sun's side of everything it lights, low and far off: the shadows it casts fall where the Sun's fell, so under it the source's picture is shown with them
        amount = 0.72 * lxa_ * (1 - np.exp(-1.5 * pooly.max(2, keepdims=True))); tint = pooly / np.maximum(pooly.max(2, keepdims=True), 1e-6); res = res + POOLX(o * tint * amount, res / np.maximum(ESF[0], 0.3)[..., None] if (ESF[0] is not None and spec["earth_shadows"].get("lamps_through")) else res) * (m * ground * lxw_)[..., None]
    if spec.get("lamp_shutter") and core.max() > 0:                         # "lamp_shutter": a lamp is far brighter than the picture can show, so while the view moves fast it streaks at full brightness for that part of a frame's time (as the stars smear).
        def tu_(u_): k0_ = int(min(max(math.floor(u_), 0), n - 2)); f_ = u_ - k0_; return T[k0_, 0:2 * nl:2] * (1 - f_) + T[k0_ + 1, 0:2 * nl:2] * f_      # Its point, drawn barely over full scale, was only spread by the frame's blur, dimmed rather than streaked: a round dot on the smeared modules of the fast tilt (10 s).
        v_ = np.median(0.5 * (tu_(src_pos(min(j + 1, total - 1))) - tu_(src_pos(max(j - 1, 0)))), 0)      # its motion on the picture: its own in the source, less the view's
        if PATH: v_ = v_ - 0.5 * np.array([cam(t + 1.0 / FPS) - cam(t - 1.0 / FPS), camy(t + 1.0 / FPS) - camy(t - 1.0 / FPS)])
        L_ = float(spec["lamp_shutter"]) * math.hypot(float(v_[0]), float(v_[1]))
        if spec.get("lamp_shutter_smooth") and L_ > 1e-3:                   # "lamp_shutter_smooth": the streak grows and shrinks by fractions of a pixel, its end points weighted by how much of them it reaches.
            ux_, uy_ = float(v_[0]) / math.hypot(float(v_[0]), float(v_[1])), float(v_[1]) / math.hypot(float(v_[0]), float(v_[1])); st_ = core.copy()      # Drawn in whole pixels, it stepped as the view slowed, and when it fell under a pixel it went in one frame: every lamp's glow dropped a fifth (22.46 s)
            for k_ in range(1, int(math.ceil(0.5 * L_ + 0.5)) + 1):
                w_ = float(np.clip(0.5 * L_ - k_ + 0.5, 0, 1))
                if w_ > 0:
                    for sg_ in (-1.0, 1.0): st_ = np.maximum(st_, w_ * cv2.warpAffine(core, np.float32([[1, 0, sg_ * k_ * ux_], [0, 1, sg_ * k_ * uy_]]), (core.shape[1], core.shape[0]), flags=cv2.INTER_LINEAR))
            core = st_
        elif L_ > 1.0:                                                      # (its light kept where it is brightest, drawn out along the motion: the frame's own blur after softens the streak's ends)
            kn_ = 2 * int(math.ceil(L_ / 2.0)) + 1; ker_ = np.zeros((kn_, kn_), np.uint8); c2_ = kn_ // 2; ux_, uy_ = float(v_[0]) / math.hypot(float(v_[0]), float(v_[1])), float(v_[1]) / math.hypot(float(v_[0]), float(v_[1]))
            cv2.line(ker_, (int(round(c2_ - 0.5 * L_ * ux_)), int(round(c2_ - 0.5 * L_ * uy_))), (int(round(c2_ + 0.5 * L_ * ux_)), int(round(c2_ + 0.5 * L_ * uy_))), 1, 1, cv2.LINE_8); core = cv2.dilate(core, ker_)
    res = res + core * (0.25 + 0.75 * m[..., None])                                                         # a lamp in full sunlight hardly shows
    if LENSB[0] is not None: res = res + LENSB[0][..., None] * np.array([0.97, 0.99, 1.0], np.float32)      # the Sun's bloom in the lens (see sky_clean), over everything
    fdf9_ = 1.0 if y1r >= H else (float(np.clip(1.0 - (H - y1r) / float(spec["foreground_soft"]["tilt_fade"]), 0, 1)) if spec.get("foreground_soft") and spec["foreground_soft"].get("tilt_fade") else 0.0)      # "tilt_fade" (px): as the view tilts up off the source's bottom rows, the softness fades over that many px instead of
    if spec.get("foreground_soft") and (y1r == H or fdf9_ > 0):             # stopping when the bottom row leaves the frame: it switched off in one frame at 8.58 s and on at 15.46 s (detail in the last 40 rows 1.39 then 2.19). What is nearest the camera (the dark rock and slope that reach the bottom of the picture, with their sunlit rims) is a little out of focus, as it is for a lens focused on the base.
        fs = spec["foreground_soft"]; nk, kl, ks, _ = cv2.connectedComponentsWithStats((cv2.GaussianBlur(lum, (0, 0), 1.5) < fs.get("dark", 60.0)).astype(np.uint8), connectivity=4); ids_ = np.unique(kl[-1])      # (The source draws those rims as hard-edged blocks and ragged fringes.)
        fg_ = np.isin(kl, [c for c in ids_ if c != 0 and ks[c, cv2.CC_STAT_AREA] > 4000]).astype(np.uint8)
        if fg_.any() or fs.get("tilt_fade"):
            fg_ = cv2.GaussianBlur(cv2.dilate(fg_, np.ones((2 * int(fs.get("rim", 30)) + 1, 2 * int(fs.get("rim", 30)) + 1), np.uint8)).astype(np.float32), (0, 0), 8.0) if fg_.any() else np.zeros(fg_.shape, np.float32)
            if ROCK: fg_ = np.maximum(fg_, rock_mask(i, c0, y0r, 30.0, 8.0, fg_.shape))
            fg_ = fg_ * fdf9_                                                # (the dark slope and the rock fade with the tilt; the last rows below, by where they are in the source, go out of the frame as it tilts)
            if fs.get("rows_from"): fg_ = np.maximum(fg_, np.clip((yy - fs["rows_from"]) / fs.get("rows_over", 110.0), 0, 1) * fs.get("rows_amount", 0.8))      # the last rows of the picture are the ground nearest the camera
            res = res + (cv2.GaussianBlur(res, (0, 0), float(fs.get("sigma", 2.4))) - res) * fg_[..., None]
    if not PATH: return np.clip(np.round(res), 0, 255).astype(np.uint8)
    fq_ = abs(u - i); nb_ = i + 1 if u > i else i - 1
    if spec.get("turn_flow") and fq_ > 0.02 and 0 <= nb_ < n and y1r > 0:      # "turn_flow": where the source slows and turns round, the frame shown lies between two source frames. Only the nearer one is drawn, moved by the far ground's share of the
        ya_ = max(y0r, 0); D_ = np.zeros((Hh, cw, 2), np.float32)              # move it misses (above); the near ground moves more than the far, so it stood still for frames and then jumped. Each pixel is now also moved by the rest of its own share
        D_[ya_ - y0r:] = np.asarray(turn_flow(i, nb_)[ya_:y1r, c0:c1], np.float32) * fq_ - np.asarray(part, np.float32)[None, None]      # (the source's own motion to the next frame, measured pixel by pixel, times the share)
        ec9_ = np.ones((Hh, cw), np.float32)
        if spec["turn_flow"].get("edge_keep"):                              # "edge_keep" [gradient]: where the source has a clear edge the measured motion is kept, whatever else would set it. The near slope's dark edge left of the rock (moving 3.85 px a
            gs9_ = np.asarray(grey(i)[ya_:y1r, c0:c1], np.float32); gs9_ = cv2.GaussianBlur(gs9_, (0, 0), 1.5); gm9_ = np.hypot(cv2.Sobel(gs9_, cv2.CV_32F, 1, 0), cv2.Sobel(gs9_, cv2.CV_32F, 0, 1)) / 8.0      # source frame) was moved there by the rock's track (1.5 px) and the
            ec9_[ya_ - y0r:] = 1.0 - np.clip(cv2.GaussianBlur(gm9_, (0, 0), 3.0) / float(spec["turn_flow"]["edge_keep"]), 0, 1)      # ground's, and jumped up to 1.2 px in the turn at 18.9 to 19.7 s; the measured motion follows an edge well (on black it does not)
        if spec["turn_flow"].get("ridge_tracks") and GT_ is not None:        # "ridge_tracks": the ridge's face (down to its foot) is moved by the ridge's own tracks, not by the measured motion: NASA's face is black, so the motion measured there
            def rdxy_(k_):                                                  # was its neighbours', and the face's drawn texture (placed by the ridge's tracks) jumped 0.4 to 0.5 px back and forth against the plain in the turn at 5.2 to 5.95 s
                bx_, by_ = float(vp[k_, 0] - vp[r, 0]), float(vp[k_, 1] - vp[r, 1])
                if SKYTR is not None and spec.get("ridge_track") and MIDTR is not None:
                    rt9_ = spec["ridge_track"]; xs9_ = np.array([rt9_["x_base"], float(rt9_["mid"]["x"]), rt9_["x_crest"]], np.float32)
                    return np.interp(xx[0], xs9_, [bx_, float(MIDTR[k_, 0] - MIDTR[r, 0]), float(SKYTR[k_, 0] - SKYTR[r, 0])]), np.interp(xx[0], xs9_, [by_, float(MIDTR[k_, 1] - MIDTR[r, 1]), float(SKYTR[k_, 1] - SKYTR[r, 1])])
                if SKYTR is not None and spec.get("ridge_track"):
                    rt9_ = spec["ridge_track"]; wc9_ = np.clip((xx[0] - rt9_["x_base"]) / (rt9_["x_crest"] - rt9_["x_base"]), 0, 1)
                    return (1 - wc9_) * bx_ + wc9_ * float(SKYTR[k_, 0] - SKYTR[r, 0]), (1 - wc9_) * by_ + wc9_ * float(SKYTR[k_, 1] - SKYTR[r, 1])
                return np.full(cw, bx_), np.full(cw, by_)
            ax9_, ay9_ = rdxy_(i); bx9_, by9_ = rdxy_(nb_); tf9_ = float((SHADEF or {}).get("tie_foot", 30.0))
            ft9_ = (np.interp(xx[0] - dxr, GT_[:, 0], GT_[:, 1]) + dyr)[None]; wr9_ = np.clip((ft9_ - yy) / max(tf9_, 1.0), 0, 1).astype(np.float32)[..., None]      # (from the foot down, the plain's measured motion is kept; the face's texture changes over to the plain's there too)
            Dr9_ = np.stack([np.broadcast_to(((bx9_ - ax9_) * fq_ - float(part[0]))[None], (Hh, cw)), np.broadcast_to(((by9_ - ay9_) * fq_ - float(part[1]))[None], (Hh, cw))], -1).astype(np.float32)
            D_ = D_ * (1 - wr9_) + Dr9_ * wr9_
            if spec["turn_flow"].get("ground_texture") and tx9_ is not None:  # "ground_texture": below the ridge's foot, where the drawn texture shows (the source black: the slope by the camera), it is moved as it is placed, by the ground's own
                gxi_, gyi_ = ground_to_ref(i, xx, yy); gxn_, gyn_ = ground_to_ref(nb_, xx, yy)      # mapping in the two frames: the motion measured on black there was noise, and the near slope jumped up to 1 px in the turn at 18.9 to 19.7 s
                Dg9_ = np.stack([-(gxn_ - gxi_) * fq_ - float(part[0]), -(gyn_ - gyi_) * fq_ - float(part[1])], -1).astype(np.float32); wg9_ = (np.clip(tx9_, 0, 1) * (1 - wr9_[..., 0]) * ec9_)[..., None]
                if SHADEF and SHADEF.get("tie_near") and SHADEF.get("near_track"):      # (below the tie row, by the near ground's own track, as the texture is placed: by the mapping, between two source frames it moved 3 px a frame while the plain moved 0 to 2, 5.9 to 6.1 s)
                    NT9_ = near_track(); tn9_ = SHADEF["tie_near"]; bn9_ = np.clip((yy - (float(yw) + float(tn9_[0])) + float(tn9_[1])) / float(tn9_[1]), 0, 1).astype(np.float32)[..., None]
                    Dn9_ = np.stack([np.full_like(yy, (float(NT9_[nb_, 0]) - float(NT9_[i, 0])) * fq_ - float(part[0])), np.full_like(yy, (float(NT9_[nb_, 1]) - float(NT9_[i, 1])) * fq_ - float(part[1]))], -1).astype(np.float32)
                    Dg9_ = (Dg9_ * (1 - bn9_) + Dn9_ * bn9_).astype(np.float32)
                D_ = D_ * (1 - wg9_) + Dg9_ * wg9_
        if SKYL is not None: D_ *= np.clip((yy - (np.interp(xx[0] - dxr, SKYL[:, 0], SKYL[:, 1]) + dyr)[None] - 4.0) / 12.0, 0, 1)[..., None]      # the ground only: the sky has its own tracks
        if ROCK is not None and spec["turn_flow"].get("rock_pose"):          # "rock_pose": the rock by the camera is moved by its own tracked place in the two frames, not by the measured motion: the source is black over most of it (its texture is drawn
            Ar_ = (np.vstack([np.array(ROCK[str(nb_)], np.float64), [0, 0, 1]]) @ np.linalg.inv(np.vstack([np.array(ROCK[str(i)], np.float64), [0, 0, 1]])))[:2]      # in), so the measured motion there was the plain's, and the rock's texture jumped 0.6 to 0.8 px back and forth in the turn at 19.2 to 19.6 s
            rk_ = rock_mask(i, c0, y0r, -6.0, 5.0, (Hh, cw)) * ec9_; fqp_ = np.asarray(part, np.float32)
            D_[..., 0] = D_[..., 0] * (1 - rk_) + (((Ar_[0, 0] - 1.0) * xx + Ar_[0, 1] * yy + Ar_[0, 2]) * fq_ - fqp_[0]).astype(np.float32) * rk_
            D_[..., 1] = D_[..., 1] * (1 - rk_) + ((Ar_[1, 0] * xx + (Ar_[1, 1] - 1.0) * yy + Ar_[1, 2]) * fq_ - fqp_[1]).astype(np.float32) * rk_
        yo_, xo_ = np.mgrid[0:1920, 0:OW].astype(np.float32); xs_ = xo_ + float(xw - c0); ys_ = yo_ + float(yw - y0r)
        Dx_ = cv2.remap(D_[..., 0], xs_, ys_, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); Dy_ = cv2.remap(D_[..., 1], xs_, ys_, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        if spec.get("place_interp") == "kaiser12": fr = np.clip(cv2.remap(up2_(np.clip(res, 0, 255).astype(np.float32)), 2.0 * (xs_ - Dx_), 2.0 * (ys_ - Dy_), cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE), 0, 255)      # (moved pixel by pixel, from a copy at twice the size: there Lanczos is flat over all the picture holds)
        else: fr = np.clip(cv2.remap(np.clip(res, 0, 255).astype(np.float32), xs_ - Dx_, ys_ - Dy_, PLACEI, borderMode=cv2.BORDER_REPLICATE), 0, 255)
        if ROCK is not None:                                                # the foreground figure and its rock are placed between the two frames too
            Mu_ = np.array(ROCK[str(i)], float) * (1 - fq_) + np.array(ROCK[str(nb_)], float) * fq_; Mu_[:, 2] -= np.asarray(part, float); ROCKU[0] = (i, Mu_)
        if os.environ.get("DEBUG_LS"): print("turn: frame %d at source %.2f, %d moved toward %d by %.2f; largest move %.2f px" % (j, u, i, nb_, fq_, float(np.hypot(Dx_, Dy_).max())), flush=True)
    else: fr = np.clip(place_frame(np.clip(res, 0, 255).astype(np.float32), float(xw - c0), float(yw - y0r)), 0, 255)      # the frame the camera sees, placed to a fraction of a pixel      # (placed in full precision: rounded to whole levels here and again after the grain, the sky's smooth gradient came out in bands of colour, and as the light changed its colour moved in steps of 1 to 2.5 levels)
    Lx_ = abs(cam(t + 1.0 / FPS) - cam(t - 1.0 / FPS)) / 2 * PATH.get("shutter", 0.5); Ly_ = abs(camy(t + 1.0 / FPS) - camy(t - 1.0 / FPS)) / 2 * PATH.get("shutter", 0.5)
    def mbk_(L_):                                                           # a box as long as the pan's travel while the shutter is open, its end cells partly weighted: the blur grows smoothly with speed (switched on whole pixels, it popped on and off as the speed crossed a step)
        n_ = 2 * int(math.ceil(max(L_ - 1.0, 0.0) / 2.0)) + 1; o_ = np.arange(n_) - n_ // 2; k_ = np.clip(L_ / 2.0 + 0.5 - np.abs(o_), 0, 1).astype(np.float32); return k_ / k_.sum()
    def mbt_(L_):                                                           # "blur_tent": the box of the travel taken over the picture's own pixels (the mean of copies shifted along it, read between pixels): the blur starts from none at rest
        if L_ < 1e-3: return np.ones(1, np.float32)                         # and grows smoothly with the speed. With the box alone, under 2 px a frame of travel there was no blur at all, and it rose to its full softness of the finest
        h_ = int(math.ceil(L_ / 2.0 + 3.0)); o_ = np.arange(-h_, h_ + 1, dtype=np.float64); s_ = ((np.arange(64) + 0.5) / 64.0 - 0.5) * L_      # detail over the next 2 px: as a tilt slowed through those speeds the near ground's fine detail jumped 25% in one frame (11.21 s, 12.92 s)
        x_ = o_[:, None] - s_[None]; k_ = (np.sinc(x_) * np.sinc(x_ / 3.0) * (np.abs(x_) < 3.0)).mean(1); return (k_ / k_.sum()).astype(np.float32)      # (each shifted copy read with Lanczos: read as a tent, a slow drift of 1.3 px a frame already took a quarter of the finest detail)
    if PATH.get("blur_tent"):
        if Lx_ > 0.02 or Ly_ > 0.02: fr = cv2.sepFilter2D(fr, -1, mbt_(Lx_), mbt_(Ly_), borderType=cv2.BORDER_REPLICATE)
    elif Lx_ > 1.0 or Ly_ > 1.0: fr = cv2.sepFilter2D(fr, -1, mbk_(max(Lx_, 1.0)), mbk_(max(Ly_, 1.0)), borderType=cv2.BORDER_REPLICATE)
    fr = fr.astype(np.float32)
    if os.environ.get("DUMP_STAGES"): cv2.imwrite(os.environ["DUMP_STAGES"] + "_%03d_pre.png" % j, np.clip(fr, 0, 255).astype(np.uint8))
    if spec.get("overlay") and t >= spec["overlay"].get("show_from", spec["overlay"]["from_t"]) - 1e-6: fr = stand_behind(fr, t, xw, yw, i) if spec["overlay"].get("cut") else stand_in_front(fr, t, xw)
    # (done after the astronaut and his shadow are drawn: before them, the plain's pixels the rock's outline partly covers held some of its lit ridge, and taken down there they no longer
    # counted as lit, so his shadow passed over them: the rock's top corner turned light, 30 to 45, 24 s)
    if spec.get("overlay") and spec["overlay"].get("rock", {}).get("edge_halo") and RKW9[0] is not None and t > float(spec["overlay"]["rock"]["edge_halo"][3]) - 0.25:      # "edge_halo" [px, gap, margin, from s]: from then on (faded in over half a second), the plain within "px" of the rock's outline is no brighter than the plain beyond it (by "margin").
        eh_ = spec["overlay"]["rock"]["edge_halo"]; rwh_ = cv2.warpAffine(np.ascontiguousarray(RKW9[0][0], np.float32), np.float32([[1, 0, RKW9[0][1] - xw], [0, 1, RKW9[0][2] - yw]]), (fr.shape[1], fr.shape[0]), flags=cv2.INTER_LINEAR, borderValue=0)      # The source has a light fringe there, the plain rising 10 to 12% over its last 3 to 4 px before the rock (a sharpening halo round a dark shape)
        ins_ = (rwh_ > (float(eh_[5]) if len(eh_) > 5 else 0.5)).astype(np.uint8); bp_, gp_ = int(eh_[0]), int(eh_[1]); el_ = lambda r_: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r_ + 1, 2 * r_ + 1))
        d1_ = cv2.dilate(ins_, el_(bp_)) > 0; bd_ = (d1_ & (ins_ == 0)).astype(np.float32); rf_ = ((cv2.dilate(ins_, el_(bp_ + gp_)) > 0) & ~d1_).astype(np.float32)
        # [6th] the rock weight its outline is drawn at: the weight is soft (the rock is out of focus) and is 0.5 some 2 to 4 px inside the edge one sees, where it is about 0.2;
        # measured from there, the band missed the fringe's last pixels and read its plain from the fringe's outer flank (+4 to +4.5 over the plain, 23 to 24.96 s)
        if OVALPHA[0] is not None: fg9_ = (cv2.dilate((OVALPHA[0] > (float(eh_[8]) if len(eh_) > 8 else 0.02)).astype(np.uint8), el_(3)) == 0).astype(np.float32); bd_ = bd_ * fg9_; rf_ = rf_ * fg9_      # [9th] the astronaut's alpha its margin is drawn from (its faint outer edge, under 0.3, is mostly the plain: from 0.02 the band missed the plain under his boot)      # (the astronaut is not the plain)
        if bd_.max() > 0 and rf_.max() > 0:
            if len(eh_) > 6 and eh_[6]: EHS[0] = (ins_, bd_, rf_, eh_, t)      # [7th] "after_sharpen": done in the finish, after the sharpening (whose overshoot at the rock's dark outline was the last +1 to +2 of the fringe)
            else: fr = edge_halo_fix(fr, ins_, bd_, rf_, eh_, t)
    if os.environ.get("DUMP_STAGES"): cv2.imwrite(os.environ["DUMP_STAGES"] + "_%03d_ov.png" % j, np.clip(fr, 0, 255).astype(np.uint8))
    if SUNHAL[0] is not None: SUNHAL[0] = cv2.warpAffine(SUNHAL[0][0], np.float32([[1, 0, SUNHAL[0][1] - xw], [0, 1, SUNHAL[0][2] - yw]]), (OW, 1920), flags=cv2.INTER_LINEAR, borderValue=0)
    if SUNGLW[0] is not None: SUNGLW[0] = cv2.warpAffine(SUNGLW[0][0], np.float32([[1, 0, SUNGLW[0][1] - xw], [0, 1, SUNGLW[0][2] - yw]]), (OW, 1920), flags=cv2.INTER_LINEAR, borderValue=0)
    if SUNNEU[0] is not None: SUNNEU[0] = cv2.warpAffine(SUNNEU[0][0], np.float32([[1, 0, SUNNEU[0][1] - xw], [0, 1, SUNNEU[0][2] - yw]]), (OW, 1920), flags=cv2.INTER_LINEAR, borderValue=0)
    if SUNDISC[0] is not None: SUNOUT[0] = cv2.warpAffine(SUNDISC[0][0], np.float32([[1, 0, SUNDISC[0][1] - xw], [0, 1, SUNDISC[0][2] - yw]]), (OW, 1920), flags=cv2.INTER_LINEAR, borderValue=0)
    if spec.get("skyline_level") and CRIM[0] is not None:                  # "skyline_level" [above, below, margin] px, px, levels: where the crest is out of the Sun, each row along the skyline (from "above" px over the traced line
        fr = skyline_level_(fr, spec["skyline_level"], CRIM[0], float(xw - c0), float(yw), (SUNSPK[0][0] - xw, SUNSPK[0][1] - yw, SUNSPK[0][2], SUNSPK[0][3]) if (SUNSPK[0] is not None and len(spec["skyline_level"]) > 5) else None)      # to "below" under it) keeps its own texture, but its level along the line is held between the sky's just above and the face's just under it
    return finish(fr, rng_)
OVC = None; ROCK = json.load(open(os.path.join(HERE, spec["overlay"]["rock"]["track"])))["move"] if spec.get("overlay") and spec["overlay"].get("rock") else None
if ROCK and spec["overlay"]["rock"].get("track_fix"):                    # "track_fix" {outlier_px, window}: the rock's track had single frames off by 0.4 to 1.4 px (the tracker lost the dark rock's edge), where the source's rock moves evenly.
    tf_ = spec["overlay"]["rock"]["track_fix"]; nR_ = len(ROCK); MR_ = np.array([ROCK[str(k_)] for k_ in range(nR_)], np.float64).reshape(nR_, 6)      # Everything carried with it (its lit rim, its outline, the astronaut tied to it) jerked by that much for a frame (4.75, 5.7 to 5.9, 18.42, 19.4 to 19.6 s).
    PR_ = np.array([[2300, 1800, 1], [2700, 1650, 1], [3000, 1600, 1], [3300, 1750, 1]], np.float64).T      # Each frame further than outlier_px from halfway between its neighbours (at points across the rock) is put halfway, the worst first;
    for _ in range(4 * nR_):
        pp_ = np.stack([MR_[k_].reshape(2, 3) @ PR_ for k_ in range(nR_)]); dv_ = np.abs(pp_[1:-1] - 0.5 * (pp_[:-2] + pp_[2:])).max(axis=(1, 2))
        if dv_.max() < float(tf_.get("outlier_px", 0.3)): break
        k_ = int(np.argmax(dv_)) + 1; MR_[k_] = 0.5 * (MR_[k_ - 1] + MR_[k_ + 1])
    wf_ = int(tf_.get("window", 9)); MS_ = MR_.copy()                     # then the track is smoothed over "window" frames (a second-order fit about each frame; at the ends, over the first or last window)
    for k_ in range(nR_):
        a_ = int(np.clip(k_ - wf_ // 2, 0, nR_ - wf_)); xs_ = np.arange(a_, a_ + wf_, dtype=np.float64) - k_
        for c_ in range(6): MS_[k_, c_] = np.polyval(np.polyfit(xs_, MR_[a_:a_ + wf_, c_], 2), 0.0)
    ROCK = {str(k_): MS_[k_].reshape(2, 3).tolist() for k_ in range(nR_)}
K3_ = np.array([0.114, 0.587, 0.299], np.float32)                         # brightness of a BGR pixel
def rock_base_ramp(i, xw, yw, raise_px, W, size):
    """0 on the straight run of the rock's outline below its traced line (see rock_mask), rising to 1 over W px inside it; 1 everywhere else"""
    c_ = np.array(spec["overlay"]["rock"]["crest"], float); q_ = np.c_[c_[:2], np.ones(2)] @ rockM(i).T - [xw, yw + raise_px]
    u_ = q_[0] - q_[1]; u_ = u_ / max(float(np.hypot(u_[0], u_[1])), 1e-6); n_ = np.array([-u_[1], u_[0]]); n_ = n_ if n_[1] > 0 else -n_      # (straight below the first traced point lies inside)
    yy_, xx_ = np.mgrid[0:size[0], 0:size[1]].astype(np.float32); px_, py_ = xx_ - float(q_[0][0]), yy_ - float(q_[0][1])
    s_ = px_ * float(u_[0]) + py_ * float(u_[1]); d_ = px_ * float(n_[0]) + py_ * float(n_[1]); on_ = np.clip(s_ / 30.0, 0, 1)
    return (np.clip(d_ / W, 0, 1) * on_ + (1.0 - on_)).astype(np.float32)

def rock_mask(i, xw, yw, raise_px, soft, size):
    """the foreground rock in a picture whose top-left corner is (xw, yw) of the wide one: everything under its traced top line, lifted by raise_px"""
    c_ = np.array(spec["overlay"]["rock"]["crest"], float)
    if c_[0, 1] < H + 60 and c_[0, 1] > c_[1, 1]: c_ = np.vstack([c_[0] + (c_[0] - c_[1]) * (H + 60 - c_[0, 1]) / (c_[0, 1] - c_[1, 1]), c_])      # the traced line starts above the bottom of the picture: the rock's edge runs on down to it at the same slope (closing the outline straight down left a chip of plain inside it)
    if spec["overlay"]["rock"].get("crest_rough"):                         # the traced line, between its points, was straight; a rock's top is not. Fixed small bumps along it (the same in every frame)
        xs_ = np.arange(c_[0, 0], c_[-1, 0], 5.0); ys_ = np.interp(xs_, c_[:, 0], c_[:, 1]); a_ = float(spec["overlay"]["rock"]["crest_rough"])
        c_ = np.c_[xs_, ys_ + a_ * (0.6 * np.sin(xs_ / 23.0 + 1.3) + 0.35 * np.sin(xs_ / 9.7 + 0.4) + 0.2 * np.sin(xs_ / 4.3 + 2.2))]
    cr = np.c_[c_, np.ones(len(c_))] @ rockM(i).T - [xw, yw + raise_px]
    poly = np.vstack([cr, [[cr[-1, 0] + 4000, cr[-1, 1]], [cr[-1, 0] + 4000, 9000], [cr[0, 0], 9000]]]); mk = np.zeros(size, np.float32); cv2.fillPoly(mk, [np.round(poly * 8).astype(np.int32)], 1.0, lineType=cv2.LINE_AA, shift=3)
    return cv2.GaussianBlur(mk, (0, 0), soft) if soft > 0 else mk
OBJM = [None]; LSRUNS = {}; LSH = {}; VEHP = [None]; OUTW = [None]; INSUN = [None]; LIFTG = [None]; CRESTH = [None]; OBSOFT = [None, None]
SHADEF = spec.get("shade_fill"); TEXF = [None, None]; SHF = [None]
def shade_tex():
    """ground texture for terrain the source left black (the ridge's face turned from the Sun, the band at its foot, the faces of the rocks): there NASA drew no light at all, though the sunlit
    plain sends some back (about 3 to 4% of sunlight for regolith that reflects 12%) and the Earth some more at night. Fractal noise, the sum of several sizes of grain, made once on the wide
    picture: for the far ground ("far") drawn out level near the horizon as the ground is seen there, and coarser for the rock by the camera ("near")"""
    if TEXF[0] is None:
        sf = SHADEF; Hp, Wp = H + 400, W + 400; rng0 = np.random.default_rng(int(sf.get("seed", 7)))
        def fbm(octs, aspects):
            outs = []
            for asp_ in aspects:
                acc_ = np.zeros((Hp, Wp), np.float32)
                for s_, a_ in octs:
                    n_ = rng0.standard_normal((Hp, Wp)).astype(np.float32); b_ = cv2.GaussianBlur(n_, (0, 0), sigmaX=float(s_), sigmaY=float(max(s_ * asp_, 0.5))); acc_ += a_ * b_ / (b_.std() + 1e-6)
                outs.append(acc_ / (acc_.std() + 1e-6))
            return outs
        aspects = [0.18, 0.35, 0.6, 1.0]; bands = fbm(sf.get("octaves", [[1.0, 0.3], [2.5, 0.55], [6.0, 0.8], [15.0, 1.0], [40.0, 0.7]]), aspects)
        yh_ = float(vp[r, 1]) + 200.0; rows_ = np.arange(Hp, dtype=np.float32)
        asp_r = np.where(rows_ > yh_ + 20, np.clip((rows_ - yh_) / float(sf.get("depth_px", 900.0)), aspects[0], 1.0), float(sf.get("ridge_aspect", 0.35)))      # below the horizon the ground is seen more edge-on the farther it is; the ridge's face is a slope seen at an angle
        if sf.get("aspect_blend"):                                          # "aspect_blend": the change from the face's grain to the plain's spread over this many rows either side. Made in one row, two unrelated grains met
            ab_ = float(sf["aspect_blend"]); bl_ = np.clip((rows_ - (yh_ + 20.0 - ab_)) / (2.0 * ab_), 0, 1); bl_ = bl_ * bl_ * (3 - 2 * bl_)      # in a straight line just under the crest left of the base (a step of 6 to 7 levels at night, 12 s), with the face's grain dark above it there
            asp_r = (float(sf.get("ridge_aspect", 0.35)) * (1 - bl_) + np.clip((rows_ - yh_) / float(sf.get("depth_px", 900.0)), aspects[0], 1.0) * bl_).astype(np.float32)
        far_ = np.zeros((Hp, Wp), np.float32)
        for k_ in range(len(aspects)):
            lo_ = aspects[k_ - 1] if k_ > 0 else -1.0; hi_ = aspects[k_ + 1] if k_ + 1 < len(aspects) else 2.0
            wgt_ = np.where(asp_r <= aspects[k_], np.clip((asp_r - lo_) / max(aspects[k_] - lo_, 1e-6), 0, 1), np.clip((hi_ - asp_r) / max(hi_ - aspects[k_], 1e-6), 0, 1)) if 0 < k_ < len(aspects) - 1 else (np.clip((aspects[1] - asp_r) / (aspects[1] - aspects[0]), 0, 1) if k_ == 0 else np.clip((asp_r - aspects[-2]) / (aspects[-1] - aspects[-2]), 0, 1))
            far_ += bands[k_] * wgt_[:, None]
        if sf.get("face_relief"):                                           # "face_relief" (share): on the ridge's face the texture is relief, the fractal taken as a surface lit from the plain below it (facets turned down catch the light; the surface a little smoothed first, so the relief has the size of bumps, not ripples),
            fh_ = far_; hb9_ = cv2.GaussianBlur(fh_, (0, 0), 1.5); rl9_ = 0.8 * cv2.Sobel(hb9_, cv2.CV_32F, 0, 1, ksize=3) - 0.3 * cv2.Sobel(hb9_, cv2.CV_32F, 1, 0, ksize=3); rl9_ *= fh_.std() / (rl9_.std() + 1e-6)      # as the rock by the camera has it. As soft noise alone the face read as smeared cloud
            fw9_ = float(sf["face_relief"]) * (1.0 - np.clip((rows_ - (yh_ + 20.0 - float(sf.get("aspect_blend", 1.0)))) / (2.0 * float(sf.get("aspect_blend", 1.0))), 0, 1))[:, None]      # (on the face only: below it the plain's grain is as before)
            far_ = (fh_ * (1.0 - fw9_) + (0.6 * rl9_ + 0.4 * fh_) / math.sqrt(0.52) * fw9_).astype(np.float32)      # (the two are near unrelated: mixed 0.6 to 0.4 at the same strength as the grain)
        TEXF[0] = far_; TEXF[1] = fbm(sf.get("near_octaves", [[1.5, 0.3], [4.0, 0.6], [10.0, 0.9], [25.0, 1.0], [60.0, 0.6]]), [1.0])[0]
        if sf.get("rock_relief"):                                           # the rock by the camera: not cloudy noise but relief, a fractal surface lit from above (facets turned up catch what light there is, those turned down are darker), with a fine grain of its own
            hn_ = fbm(sf.get("rock_octaves", [[2.0, 0.12], [5.0, 0.35], [12.0, 1.0], [30.0, 2.0], [70.0, 3.0]]), [1.0])[0]
            rel_ = 0.8 * cv2.Sobel(hn_, cv2.CV_32F, 0, 1, ksize=3) - 0.3 * cv2.Sobel(hn_, cv2.CV_32F, 1, 0, ksize=3); rel_ /= rel_.std() + 1e-6
            alb_ = fbm([[1.2, 0.5], [3.0, 0.6]], [1.0])[0]; tr_ = 0.85 * rel_ + 0.35 * alb_; TEXF[1] = (tr_ / (tr_.std() + 1e-6)).astype(np.float32)
    return TEXF
def shade_place(tf_, xx, yy, dxr, dyr):
    """the shade texture as the picture reads it at (xx - dxr + 200, yy - dyr + 200): each texture column shifted down by its own amount beyond a whole-row offset, as a phase ramp
    (exact for the grain at every fraction of a row), then read on whole rows; across, with Lanczos (the move across a frame is 9 to 10 px, so its fraction drifts and does not alternate)"""
    u_ = (xx[0] - dxr + 200.0).astype(np.float64); S_ = (200.0 - dyr).astype(np.float64); K_ = int(round(float(np.median(S_)))); o_ = np.argsort(u_)
    ua_ = max(int(math.floor(u_.min())) - 8, 0); ub_ = min(int(math.ceil(u_.max())) + 9, tf_.shape[1]); d_ = np.interp(np.arange(ua_, ub_, dtype=np.float64), u_[o_], S_[o_]) - K_
    sub_ = np.ascontiguousarray(tf_[:, ua_:ub_], np.float32); w_ = np.fft.rfftfreq(sub_.shape[0])[:, None]
    sh_ = np.fft.irfft(np.fft.rfft(sub_, axis=0) * np.exp(2j * np.pi * w_ * d_[None]), n=sub_.shape[0], axis=0).astype(np.float32)      # sh_[y, u] = tf_[y + d(u), u]
    return cv2.remap(sh_, np.ascontiguousarray(np.broadcast_to((u_ - ua_).astype(np.float32)[None], (yy.shape[0], u_.size))), np.ascontiguousarray(np.broadcast_to(yy[:, :1] + float(K_), (yy.shape[0], u_.size))).astype(np.float32), cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
def ls_to_ref(i):
    """the ground-plane motion from source frame i to the reference frame: a homography fitted to the tracked points (lamps on the ground), so shadows found once on the reference frame move with the ground"""
    if i not in LSH:
        Hm_, _ = cv2.findHomography(T[i].astype(np.float32), T[r].astype(np.float32), cv2.RANSAC, 3.0) if i != r else (np.eye(3), None); LSH[i] = Hm_ if Hm_ is not None else np.eye(3)
    if spec.get("ground_steady") and LSH.get("steady") is None:            # "ground_steady" (frames): the homography is fitted to each frame's tracks on its own, and the set of lamps it keeps changes from frame to frame:
        hw_ = int(spec["ground_steady"]); gx_, gy_ = np.meshgrid(np.linspace(200.0, W - 200.0, 9), np.linspace(min(float(np.median(GT_[:, 1])), H - 400.0), H - 20.0, 6))      # the plain it gives jumped 1 to 5 px for single frames (source frames 1 to 17, 114 to 116, 134 to 154),
        G_ = np.stack([gx_.ravel(), gy_.ravel()], 1).astype(np.float32); LSH["steady"] = {}      # and the ridge's shadow, placed by it, stood still for a frame (0.79 s, 19.63 s). NASA's camera moves smoothly, so a grid of ground points
        for k_ in [k_ for k_ in range(n) if k_ not in LSH and k_ != r]: Hm_, _ = cv2.findHomography(T[k_].astype(np.float32), T[r].astype(np.float32), cv2.RANSAC, 3.0); LSH[k_] = Hm_ if Hm_ is not None else np.eye(3)      # is carried by each frame's fit, each point's path through the take is fitted, frame by frame, with a curve over the frames round it
        LSH[r] = np.eye(3); Q_ = np.stack([cv2.perspectiveTransform(G_[None], LSH[k_])[0] for k_ in range(n)]).astype(np.float64); Qs_ = np.empty_like(Q_)      # (a second-degree curve, weighted to the nearer frames, frames that stray far from it left out), and the homography refitted to the curves
        for k_ in range(n):
            a_, b_ = max(0, k_ - hw_), min(n, k_ + hw_ + 1); x_ = np.arange(a_, b_, dtype=np.float64) - k_; A_ = np.stack([np.ones_like(x_), x_, x_ * x_], 1); Y_ = Q_[a_:b_].reshape(b_ - a_, -1); w_ = np.ones(b_ - a_)
            for it_ in range(4):
                sw_ = np.sqrt(w_ * np.exp(-0.5 * (x_ / (0.6 * hw_)) ** 2)); c_ = np.linalg.lstsq(A_ * sw_[:, None], Y_ * sw_[:, None], rcond=None)[0]
                res_ = np.linalg.norm((Y_ - A_ @ c_).reshape(b_ - a_, -1, 2), axis=2).max(1); s_ = max(1.4826 * float(np.median(res_)), 0.25); w_ = np.clip(1 - (res_ / (4.0 * s_)) ** 2, 0, 1) ** 2
            Qs_[k_] = c_[0].reshape(-1, 2)
        Qs_ -= (Qs_[r] - G_)[None]                                          # (the reference frame stays exactly itself)
        for k_ in range(n): LSH["steady"][k_] = np.eye(3) if k_ == r else cv2.findHomography(G_, Qs_[k_].astype(np.float32), 0)[0]
        print("ground_steady: the plain's per-frame fit moved by up to %.1f px (median %.2f)" % (float(np.linalg.norm(Qs_ - Q_, axis=2).max()), float(np.median(np.linalg.norm(Qs_ - Q_, axis=2)))), flush=True)
    if spec.get("ground_steady"): return LSH["steady"][i]
    return LSH[i]
GFP = [None]; GFLD = {}; GFS = {}; NEART = [None]
def near_track():
    """NASA's near ground, its place in each source frame against the reference frame (canvas px): the step between neighbouring frames, measured by phase correlation over a wide band
    of the plain near the bottom ("near_track" [row from, row to, col from, col to] on the canvas), added up from the reference frame. The ground's own mapping (the lamps' homography and its
    correction) follows the far plain, and where no feature is tracked it lagged NASA's camera near the bottom by half or more (1 to 1.5 px a frame against 3 to 3.5 at 6 to 6.7 s)"""
    if NEART[0] is None and spec["shade_fill"].get("near_edge"):          # "near_edge" [row from, row to, col from, col to, black, band, sigma, rows from, lit reach, lit level]: the near mound itself, by its own outline. NASA's near ground does
        ne_ = spec["shade_fill"]["near_edge"]; y0_, y1_, x0_, x1_, bk_, bd_ = [int(v) for v in ne_[:6]]; rf_, lr_, ll_ = (int(ne_[7]), int(ne_[8]), float(ne_[9])) if len(ne_) > 9 else (y0_, 0, 0.0)      # not move as one piece: by the mound (left) it
        p_ = cache[:-4] + "_nearedge_%d_%d_%d_%d_%d_%d%s.npy" % (y0_, y1_, x0_, x1_, bk_, bd_, "_%d_%d_%d" % (rf_, lr_, int(ll_)) if len(ne_) > 9 else "")      # moves twice as fast as on the plain to the right, and the wide band's one step fell to 1.4 px a frame while
        if os.path.exists(p_): st_ = np.load(p_)                            # the mound's outline still moved 2.2 (its texture's lower bands lagged its upper ones 1 px a frame, 7 to 8 s). Only the outline's rows where the mound is seen ("rows from") count, with the lit ground
        # within "lit reach" px of it (over "lit level"): the outline higher up is further off and moves slower (all rows: 3.25 to 2.71 px a frame at source frames 16 to 58; from row 1700: 3.89 to 3.02, the lit ground beside it 3.94 to 2.89)
        else:
            st_ = np.zeros((n, 2)); R7_ = 7; k9_ = np.ones((2 * bd_ + 1, 2 * bd_ + 1), np.uint8)
            def gq_(k_): return cv2.GaussianBlur(grey(k_)[y0_:y1_, x0_:x1_].astype(np.float32), (0, 0), 1.0)
            a_ = gq_(0)
            for k_ in range(n - 1):
                c_ = gq_(k_ + 1); bl_ = (cv2.GaussianBlur(a_, (0, 0), 2.0) < float(bk_)).astype(np.uint8); nl_, lb_, ls_, _ = cv2.connectedComponentsWithStats(bl_, connectivity=8)
                if nl_ < 2: a_ = c_; continue
                mb_ = (lb_ == 1 + int(np.argmax(ls_[1:, cv2.CC_STAT_AREA]))).astype(np.uint8); w_ = (cv2.dilate(mb_, k9_) - cv2.erode(mb_, k9_)).astype(np.float32)      # a band round the largest black patch's outline
                if len(ne_) > 9:
                    rw_ = (np.arange(y0_, y1_) >= rf_).astype(np.float32)[:, None]; lt_ = ((cv2.dilate(mb_, np.ones((2 * lr_ + 1, 2 * lr_ + 1), np.uint8)) > 0) & (mb_ == 0) & (cv2.GaussianBlur(a_, (0, 0), 2.0) > ll_)).astype(np.float32)
                    w_ = np.maximum(w_, lt_) * rw_
                ys_, xs_ = np.nonzero(w_[R7_:-R7_, R7_:-R7_]); ys_ += R7_; xs_ += R7_; av_ = a_[ys_, xs_]; E_ = np.zeros((2 * R7_ + 1, 2 * R7_ + 1))
                for dy_ in range(-R7_, R7_ + 1):
                    for dx_ in range(-R7_, R7_ + 1): E_[dy_ + R7_, dx_ + R7_] = float(((av_ - c_[ys_ + dy_, xs_ + dx_]) ** 2).mean())
                iy_, ix_ = np.unravel_index(int(np.argmin(E_)), E_.shape)
                def pq_(m_, o_, q_): d_ = m_ - 2 * o_ + q_; return 0.0 if d_ <= 0 else 0.5 * (m_ - q_) / d_
                st_[k_ + 1] = (ix_ - R7_ + (pq_(E_[iy_, ix_ - 1], E_[iy_, ix_], E_[iy_, ix_ + 1]) if 0 < ix_ < 2 * R7_ else 0.0), iy_ - R7_ + (pq_(E_[iy_ - 1, ix_], E_[iy_, ix_], E_[iy_ + 1, ix_]) if 0 < iy_ < 2 * R7_ else 0.0))
                a_ = c_
            tmp_ = p_ + ".%d.npy" % os.getpid(); np.save(tmp_, st_); os.replace(tmp_, p_)
        sg_ = float(ne_[6]) if len(ne_) > 6 else 0.0                       # the camera moves smoothly: the steps are smoothed over the source frames (where the black patch splits or joins, the step along its outline jumped 0.5 px)
        if sg_ > 0:
            ks_ = np.arange(-int(3 * sg_), int(3 * sg_) + 1); kw_ = np.exp(-0.5 * (ks_ / sg_) ** 2); sm_ = np.zeros_like(st_)
            for k_ in range(1, n):
                ix9_ = np.clip(k_ + ks_, 1, n - 1); sm_[k_] = (st_[ix9_] * kw_[:, None]).sum(0) / kw_.sum()
            st_ = sm_
        cum_ = np.cumsum(st_, 0); NEART[0] = (cum_ - cum_[r]).astype(np.float32)
    if NEART[0] is None:
        b_ = spec["shade_fill"]["near_track"]; p_ = cache[:-4] + "_near_%d_%d_%d_%d.npy" % tuple(int(v) for v in b_)
        if os.path.exists(p_): NEART[0] = np.load(p_)
        else:
            y0_, y1_, x0_, x1_ = [int(v) for v in b_]; hw_ = cv2.createHanningWindow((x1_ - x0_, y1_ - y0_), cv2.CV_32F); st_ = np.zeros((n, 2))
            for k_ in range(n - 1):
                a_ = cv2.GaussianBlur(grey(k_)[y0_:y1_, x0_:x1_].astype(np.float32), (0, 0), 1.0); c_ = cv2.GaussianBlur(grey(k_ + 1)[y0_:y1_, x0_:x1_].astype(np.float32), (0, 0), 1.0)
                (dx_, dy_), _ = cv2.phaseCorrelate(a_ - a_.mean(), c_ - c_.mean(), hw_); st_[k_ + 1] = (dx_, dy_)
            cum_ = np.cumsum(st_, 0); NEART[0] = (cum_ - cum_[r]).astype(np.float32); tmp_ = p_ + ".%d.npy" % os.getpid(); np.save(tmp_, NEART[0]); os.replace(tmp_, p_)
    return NEART[0]
def ground_to_ref(i, X, Y):
    """canvas points (X, Y) of source frame i on the reference frame, as ground. The lamps stand on the base, far off: their homography put the plain by the camera 5 to 8 px
    off at 20 s and up to 25 px at the start (the near rover's shadow was drawn longer beside its own, with a lit gap between). "ground_fit": features on the reference frame's
    plain (below the ridge's foot, off the traced objects and the rock) are found again in each frame, by optical flow from where the lamps' homography puts them, kept only if
    they track both ways to half a pixel and move like their neighbours, and what is left between them and the homography is spread smoothly over the frame and taken off"""
    Hm_ = ls_to_ref(i); gf_ = spec["long_shadows"].get("ground_fit")
    if gf_ and i != r:
        if GFP[0] is None:
            ft_ = np.interp(np.arange(W), GT_[:, 0], GT_[:, 1]); mk_ = (np.arange(H)[:, None] > ft_[None] + 25.0).astype(np.uint8); mk_[H - 12:] = 0
            mk_[cv2.dilate(ls_objects(), np.ones((15, 15), np.uint8)) > 0] = 0
            if ROCK: mk_[rock_mask(r, 0.0, 0.0, 30.0, 0.0, (H, W)) > 0.5] = 0
            GFP[0] = cv2.goodFeaturesToTrack(grey(r), int(gf_.get("points", 1500)), 0.005, int(gf_.get("min_dist", 24)), mask=mk_, blockSize=9)[:, 0]
        def gf_raw_(i):                                                    # one frame's own field
            if i == r: return (np.zeros((H // 8 + 1, W // 8 + 1), np.float32), np.zeros((H // 8 + 1, W // 8 + 1), np.float32))
            Hm_ = ls_to_ref(i)
            if i not in GFLD:
                pts_ = GFP[0]; Hi_ = np.linalg.inv(Hm_); wr_ = cv2.warpPerspective(grey(r), Hi_, (W, H)); gi_ = grey(i); lk_ = dict(winSize=(31, 31), maxLevel=3, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 40, 0.01))
                p_ = cv2.perspectiveTransform(pts_[None].astype(np.float64), Hi_)[0].astype(np.float32); ok_ = (p_[:, 0] > 20) & (p_[:, 0] < W - 20) & (p_[:, 1] > 20) & (p_[:, 1] < H - 20); p_ = p_[ok_]
                sc_ = 8; h8_, w8_ = H // sc_ + 1, W // sc_ + 1; acc_ = np.zeros((h8_, w8_, 3), np.float32)
                if len(p_) > 12:
                    q_, s1_, _ = cv2.calcOpticalFlowPyrLK(wr_, gi_, p_.reshape(-1, 1, 2), None, **lk_); b_, s2_, _ = cv2.calcOpticalFlowPyrLK(gi_, wr_, q_, None, **lk_)
                    q_ = q_[:, 0]; ok_ = (s1_[:, 0] == 1) & (s2_[:, 0] == 1) & (np.linalg.norm(b_[:, 0] - p_, axis=1) < 0.5); q_ = q_[ok_]; d_ = q_ - p_[ok_]
                    if len(q_) > 12:
                        nb_ = np.argsort(((q_[:, None] - q_[None]) ** 2).sum(-1), 1)[:, 1:13]; ok_ = np.linalg.norm(d_ - np.median(d_[nb_], 1), axis=1) < 1.5; q_ = q_[ok_]; d_ = d_[ok_]
                        xi_ = np.clip(np.round(q_[:, 0] / sc_).astype(int), 0, w8_ - 1); yi_ = np.clip(np.round(q_[:, 1] / sc_).astype(int), 0, h8_ - 1); np.add.at(acc_, (yi_, xi_), np.c_[d_, np.ones(len(d_))].astype(np.float32))
                sg_ = float(gf_.get("sigma", 48.0)) / sc_; a_ = cv2.GaussianBlur(acc_, (0, 0), sg_); bb_ = cv2.GaussianBlur(acc_, (0, 0), 4.0 * sg_); den_ = a_[..., 2] + 0.05 * bb_[..., 2]      # (far from any point, the broad mean of those round it)
                GFLD[i] = (np.where(den_ > 1e-6, (a_[..., 0] + 0.05 * bb_[..., 0]) / np.maximum(den_, 1e-6), 0.0).astype(np.float32), np.where(den_ > 1e-6, (a_[..., 1] + 0.05 * bb_[..., 1]) / np.maximum(den_, 1e-6), 0.0).astype(np.float32))
            return GFLD[i]
        ts9_ = float(gf_.get("time_sigma", 0.0))
        if ts9_ > 0:                                                        # "time_sigma" (frames): each frame's field is the mean of its neighbours' (a Gaussian over source frames). Where no feature is near (the slope by the camera,
            if i not in GFS:                                                # reached only by the broad mean) a frame's own field stepped 5 to 10 px from frame to frame (-20.9, -23.6, -25.6, -20.1, -27.3 px down at the bottom left corner, source frames 6 to 10),
                R9_ = int(math.ceil(2.5 * ts9_)); ks9_ = list(range(max(i - R9_, 0), min(i + R9_ + 1, n)))      # and the drawn texture placed by it there jumped up and down by up to 10 px a frame at 5.9 to 7.5 s
                w9_ = np.array([math.exp(-0.5 * ((k9_ - i) / ts9_) ** 2) for k9_ in ks9_]); t9_ = np.array([float(k9_ - i) for k9_ in ks9_])
                sw9_, st9_, stt9_ = w9_.sum(), (w9_ * t9_).sum(), (w9_ * t9_ * t9_).sum(); dn9_ = sw9_ * stt9_ - st9_ * st9_
                c9_ = (stt9_ - st9_ * t9_) * w9_ / dn9_ if dn9_ > 1e-9 else w9_ / sw9_      # a straight line through them, read at this frame: at the clip's two ends, where the neighbours lie on one side only, a plain mean lagged the trend by some 2 px
                fs9_ = [gf_raw_(k9_) for k9_ in ks9_]
                GFS[i] = (sum(c_ * f_[0] for c_, f_ in zip(c9_, fs9_)).astype(np.float32), sum(c_ * f_[1] for c_, f_ in zip(c9_, fs9_)).astype(np.float32))
            Dx_, Dy_ = GFS[i]
        else: Dx_, Dy_ = gf_raw_(i)
        X8_ = (np.asarray(X, np.float32) / 8.0).astype(np.float32); Y8_ = (np.asarray(Y, np.float32) / 8.0).astype(np.float32)
        X = X - cv2.remap(Dx_, X8_, Y8_, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); Y = Y - cv2.remap(Dy_, X8_, Y8_, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    w_ = Hm_[2, 0] * X + Hm_[2, 1] * Y + Hm_[2, 2]; w_ = np.where(np.abs(w_) < 1e-6, 1e-6, w_)
    return ((Hm_[0, 0] * X + Hm_[0, 1] * Y + Hm_[0, 2]) / w_).astype(np.float32), ((Hm_[1, 0] * X + Hm_[1, 1] * Y + Hm_[1, 2]) / w_).astype(np.float32)
def ls_objects():
    """the things that stand on the plain (modules, vehicles, the lander), as outlines traced on the reference frame: their own shaded sides are not shadows on the ground, and a shadow drawn longer is not painted across them"""
    mk_ = np.zeros((H, W), np.uint8)
    for poly_ in spec["long_shadows"].get("objects", []): cv2.fillPoly(mk_, [np.round(np.array(poly_, np.float32) * 8).astype(np.int32)], 1, lineType=cv2.LINE_8, shift=3)
    return mk_
def ls_runs(i):
    """the source's shadows on the plain, found once on the reference frame (found anew on each frame, borderline patches came and went, and whole shadows with them) and carried to the others by
    ls_to_ref, as a polar picture round the point on the horizon under the Sun (rows: direction, columns: distance from it). On flat ground every shadow lies along such a ray.
    A shadow is a patch darker than "rel" of the sunlit ground close by, on the plain below the ridge's foot, outside the traced objects (their shaded sides face the camera and are as dark as a shadow),
    and drawn out along the ray. Its darkness (its own level against the lit ground round it, 0.2 to 0.5 in the source) is kept as a pattern, so a longer shadow keeps its gaps between legs and its soft tip.
    "casters": a thin thing (a mast, a post) whose shadow does not touch it: the panel's shadow lies apart from the mast's foot, and moves away from it as the Sun sinks. For those the shadow found in a
    band along its ray (fainter than the others, "caster_rel") is measured from the foot."""
    i = r
    if i in LSRUNS: return LSRUNS[i]
    ls_ = spec["long_shadows"]; cx, cy = float(SUNG[0]), float(SUNG[1] if ls_.get("horizon_vp") else vp[r, 1])      # ("horizon_vp": the point on the horizon under the Sun, where the Sun's height is measured from and the figures' shadows point from; the tracked base point stands 65 px higher, and rays from it turned the masts' shadows 4 to 5 degrees and set their length for the wrong Sun)
    lum_ = cv2.cvtColor(src(i, 0, H, 0, W), cv2.COLOR_BGR2GRAY).astype(np.float32); lb_ = cv2.GaussianBlur(lum_, (0, 0), 1.0)
    bgl_ = cv2.GaussianBlur(cv2.dilate(cv2.GaussianBlur(lum_, (0, 0), 3.0), np.ones((int(ls_.get("lit_reach", 31)),) * 2, np.uint8)), (0, 0), float(ls_.get("lit_reach", 31)) / 2.0)      # the sunlit ground round a patch: far enough to reach past the middle of the widest shadow ("lit_reach" px), or its middle is not seen as shadow and is darkened again
    foot_ = np.interp(np.arange(W), GT_[:, 0], GT_[:, 1]); Yc = np.arange(H, dtype=np.float32)[:, None]; Xc = np.arange(W, dtype=np.float32)[None]
    obj_ = cv2.dilate(ls_objects(), np.ones((5, 5), np.uint8)) > 0; sb_ = int(ls_.get("skip_bottom", 260))
    cand_ = ((lb_ < ls_.get("rel", 0.5) * bgl_) & (bgl_ > 90.0) & (Yc > foot_[None] + 6) & ~obj_).astype(np.uint8); cand_[H - sb_:] = 0
    for v4_ in ls_.get("vehicles", []):                                     # a 4th number: round that object a patch darker than that share of the lit ground is shadow too (a pyramid rock's shadow narrows to a soft tail, lighter than half the ground:
        if len(v4_) > 3:                                                    # found only to where it is thick, it was drawn longer from there, and its tail stayed where NASA's Sun put it)
            pm4_ = np.zeros((H, W), np.uint8); cv2.fillPoly(pm4_, [np.array(ls_["objects"][v4_[0]], np.int32)], 1); nr4_ = cv2.dilate(pm4_, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (81, 81))) > 0
            cand_ |= (nr4_ & (lb_ < float(v4_[3]) * bgl_) & (bgl_ > 90.0) & (Yc > foot_[None] + 6) & ~obj_).astype(np.uint8)
    for vo_, vr_ in ls_.get("vehicle_rel", {}).items():                    # "vehicle_rel" {object: share}: round that vehicle, darker than that share of the lit ground is shadow too. The far rover's shadow has a lighter left tip (120 to 150 against
        pm4_ = np.zeros((H, W), np.uint8); cv2.fillPoly(pm4_, [np.array(ls_["objects"][int(vo_)], np.int32)], 1); nr4_ = cv2.dilate(pm4_, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (81, 81))) > 0      # its body's 104 to 116, the line at half the ground 118):
        cand_ |= (nr4_ & (lb_ < float(vr_) * bgl_) & (bgl_ > 90.0) & (Yc > foot_[None] + 6) & ~obj_).astype(np.uint8)      # left out, it was never drawn longer and stayed where NASA's Sun put it
    if ROCK: rk0_ = rock_mask(i, 0.0, 0.0, 40.0, 0.0, (H, W)) > 0.5; cand_[rk0_] = 0
    nc_, dlc_, dstc_, _ = cv2.connectedComponentsWithStats(cand_, connectivity=8); keep_ = np.zeros(nc_, bool); SPLIT_ = np.zeros((H, W), bool)
    for c_ in range(1, nc_):
        x_, y_, w_, h_, a_ = dstc_[c_]
        if a_ < ls_.get("min_px", 6) or a_ > ls_.get("max_px", 60000) or y_ + h_ >= H - sb_ - 1: continue
        if a_ < 40: keep_[c_] = True; continue
        ys_, xs_ = np.nonzero(dlc_[y_:y_ + h_, x_:x_ + w_] == c_); pts_ = np.c_[xs_ + x_, ys_ + y_].astype(np.float64); mu_ = pts_.mean(0); _, sv_, vt_ = np.linalg.svd(pts_ - mu_, full_matrices=False)
        ray_ = np.array([mu_[0] - cx, mu_[1] - cy]); ray_ /= np.linalg.norm(ray_) + 1e-9
        keep_[c_] = abs(float(vt_[0] @ ray_)) > math.cos(math.radians(ls_.get("max_angle", 28.0))) or sv_[0] < 1.6 * sv_[1]
        if not keep_[c_] and a_ >= 200 and ls_.get("split_joined", True):      # a shadow joined to a cable or a track running another way (the rover's, by its cable) failed the direction test as one patch and was never drawn longer: the thin joins are cut and its body judged on its own
            sub_ = (dlc_[y_:y_ + h_, x_:x_ + w_] == c_).astype(np.uint8); op_ = cv2.morphologyEx(sub_, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
            n2_, l2_, s2_, _ = cv2.connectedComponentsWithStats(op_, connectivity=8)
            for c2_ in range(1, n2_):
                if s2_[c2_, 4] < 120: continue
                b_ = (cv2.dilate((l2_ == c2_).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0) & (sub_ > 0); ys_, xs_ = np.nonzero(b_); pts_ = np.c_[xs_ + x_, ys_ + y_].astype(np.float64); mu_ = pts_.mean(0); _, sv_, vt_ = np.linalg.svd(pts_ - mu_, full_matrices=False)
                ray_ = np.array([mu_[0] - cx, mu_[1] - cy]); ray_ /= np.linalg.norm(ray_) + 1e-9
                if abs(float(vt_[0] @ ray_)) > math.cos(math.radians(ls_.get("max_angle", 28.0))) or sv_[0] < 1.6 * sv_[1] or sv_[1] / math.sqrt(len(pts_)) > 4.0: SPLIT_[y_:y_ + h_, x_:x_ + w_] |= b_      # (a thick patch is a wide thing's shadow, whichever way it lies: the rover is wider than its shadow is long; tracks and cables are thin)
    shs_ = keep_[dlc_] | SPLIT_; shs0_ = shs_.copy(); rf_ = np.zeros((H, W), np.float32)
    fpx_ = spec["stars"].get("px_per_deg", 105.0) * 180.0 / math.pi; cot_s = 1.0 / math.tan(math.radians(ls_["source_elev_deg"]))
    med_ = cv2.medianBlur(np.clip(lb_, 0, 255).astype(np.uint8), 21).astype(np.float32); LINES = []
    fpx0_ = spec["stars"].get("px_per_deg", 105.0) * 180.0 / math.pi; cot_s0 = 1.0 / math.tan(math.radians(ls_["source_elev_deg"])); zw_ = float(ls_.get("zone_pad", 6.0)); ZONES_ = np.zeros((H, W), bool); rr0_ = np.hypot(Xc - cx, Yc - cy); an0_ = np.arctan2(Yc - cy, Xc - cx)
    for cs0_ in ls_.get("casters", []):                                     # every caster's band along its ray, from its foot to past where the source's Sun put its tip
        if len(cs0_) > 7 and not cs0_[7]: continue
        fx_, fy_, ty_, hw_ = cs0_[:4]; rf0 = math.hypot(fx_ - cx, fy_ - cy); af_ = math.atan2(fy_ - cy, fx_ - cx); rt0 = rf0 / max(1.0 - (fy_ - ty_) * cot_s0 / fpx0_, 0.2)
        ZONES_ |= (np.abs(np.angle(np.exp(1j * (an0_ - af_)))) * rr0_ <= hw_ + zw_) & (rr0_ > rf0 + 2.0) & (rr0_ < rt0 + 14.0)
    ok_ = (~ZONES_ & ~shs0_ & ~obj_).astype(np.float32); gnd_ = cv2.GaussianBlur(lb_ * ok_, (0, 0), 12.0) / np.maximum(cv2.GaussianBlur(ok_, (0, 0), 12.0), 1e-3)      # the bare ground round a caster's band, the band itself left out: NASA's panel shadows are pale slatted stripes, and judged against a median taken over them the light slats were not seen as shadow and stayed
    gnd_ = np.where(cv2.GaussianBlur(ok_, (0, 0), 12.0) > 0.02, gnd_, med_).astype(np.float32)
    dkz_ = ((lb_ < 0.8 * gnd_) & cv2.dilate(ZONES_.astype(np.uint8), np.ones((31, 31), np.uint8)).astype(bool)).astype(np.uint8); nk_, kl_, _, _ = cv2.connectedComponentsWithStats(dkz_, connectivity=8)
    outz_ = np.bincount(kl_[(dkz_ > 0) & ~cv2.dilate(ZONES_.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)], minlength=nk_)      # a cable or track crossing the band runs on outside it: it is kept, not lifted (a cable broken at every mast's foot would show)
    CABLE_ = cv2.dilate(((outz_ >= 30)[kl_] & (kl_ > 0)).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool); zl_ = float(ls_.get("zone_level", 0.96)) if ls_.get("zone_ground") else 1.0      # a caster's faint shadow is judged against the ground's typical level round it, not its brightest (judged against the brightest, plain ground counted as shadow and was lifted too bright)
    for cs0_ in ls_.get("casters", []):                                     # [foot x, foot y, top y, half width, line top y, line half width, line dark, zone] on the reference frame
        fx_, fy_, ty_, hw_ = cs0_[:4]; rf0 = math.hypot(fx_ - cx, fy_ - cy); af_ = math.atan2(fy_ - cy, fx_ - cx)
        if len(cs0_) > 4 and cs0_[4] is not None: LINES.append((rf0, af_, (fy_ - cs0_[4]) * cot_s / fpx_, float(cs0_[5]), float(cs0_[6]), (fy_ - cs0_[4]), ((fy_ - cs0_[8]) * cot_s / fpx_) if len(cs0_) > 8 else 0.0))      # the pole or post itself: NASA drew no shadow for it (a 9th number: the piece starts that high, as a panel on a pole does)
        if len(cs0_) > 7 and not cs0_[7]: continue
        q_ = (fy_ - ty_) * cot_s / fpx_; rt0 = rf0 / max(1.0 - q_, 0.2)      # where the source's Sun puts the tip: r_tip = r_foot / (1 - h cot(e) / f)
        rr_ = np.hypot(Xc - cx, Yc - cy); da_ = np.abs(np.angle(np.exp(1j * (np.arctan2(Yc - cy, Xc - cx) - af_)))) * rr_
        zone_ = (da_ <= hw_ + (zw_ if ls_.get("zone_ground") else 4.0)) & (rr_ > rf0 + 2.0) & (rr_ < rt0 + 14.0) & ~obj_
        cz_ = zone_ & (lb_ < (zl_ * gnd_ if ls_.get("zone_ground") else ls_.get("caster_rel", 0.85) * med_)) & ~shs0_ & ~((cand_ > 0) if ls_.get("zone_ground") else np.zeros_like(shs0_)) & ~(CABLE_ if ls_.get("zone_ground") else np.zeros_like(CABLE_)); shs_ = shs_ | cz_; rf_[cz_] = rf0      # (a patch already found as some other thing's shadow keeps its own foot)
    dm_ = np.where(shs_, np.clip(lb_ / np.maximum(bgl_, 1.0), 0.05, 1.0), 1.0).astype(np.float32); dmc_ = dm_.copy()
    for c_ in np.nonzero(keep_)[0]:                                         # the part drawn longer is each shadow's own lighter typical dark ("level_pct"), no darker: on flat ground a shadow is evenly dark; the source's deeper dark right under a module
        x_, y_, w_, h_, a_ = dstc_[c_]; sl_ = (slice(y_, y_ + h_), slice(x_, x_ + w_)); in_ = dlc_[sl_] == c_      # (where it meets the ground and its legs hide the lit ground's glow) stays where it is and is not dragged out into a stain
        dmc_[sl_][in_] = np.maximum(dm_[sl_][in_], np.percentile(dm_[sl_][in_], float(ls_.get("level_pct", 75))))
    czall_ = shs_ & (rf_ > 0); dm_[czall_] = np.clip(lb_[czall_] / np.maximum((zl_ * gnd_ if ls_.get("zone_ground") else med_)[czall_], 1.0), 0.05, 1.0); dmc_[czall_] = dm_[czall_]      # (lifted to a shade under the bare ground's typical level: NASA's slats go, and the ground's own lighter grain in the band stays)
    LIFTR = np.zeros((H, W), np.float32)
    if ls_.get("zone_ground") and ls_.get("replace_casters"):              # the slats are 2 to 3 px apart: on the polar map (2048 directions, 3 px apart out here) they were smoothed away and only lifted as a whole, so they stayed. They are lifted on a map at full size,
        LIFTR = cv2.dilate((czall_ & ~CABLE_).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32); dm_[czall_] = 1.0; dmc_[czall_] = 1.0      # and left out of the polar one: where they lie is carried to each frame, and there each frame's own picture is lifted to its bare ground (a map carried from the reference frame would need to sit to a fraction of a pixel, or it lifts beside each slat)
    VEHM_ = np.zeros((H, W), np.uint8)
    for v4_ in ls_.get("vehicles", []):
        vk_, vfx_, vfy_ = v4_[:3]                         # "vehicles" [object, foot x, foot y]: a vehicle's shadow starts where it shows beside the body, not at the wheels. Drawn longer from where it shows, it hardly grew
        pm_ = np.zeros((H, W), np.uint8); cv2.fillPoly(pm_, [np.array(ls_["objects"][vk_], np.int32)], 1); near_ = cv2.dilate(pm_, np.ones((15, 15), np.uint8)) > 0      # (24 px at 0 s, 25 at 20 s, where it should be about a fifth longer): it is drawn longer from the vehicle's foot, as everything else is
        ids_ = np.unique(dlc_[near_ & shs0_]); ids_ = ids_[ids_ > 0]; rv_ = math.hypot(vfx_ - cx, vfy_ - cy)
        if len(ids_) and ls_.get("vehicle_foot_line") and len(v4_) == 3:     # "vehicle_foot_line": a wide vehicle's foot is a line across the rays, not one point. Each ray of its shadow is drawn longer from a foot as far before
            sel_ = np.isin(dlc_, ids_) & shs0_; ys7_, xs7_ = np.nonzero(sel_); r7_ = rr0_[ys7_, xs7_]; ub7_, iv7_ = np.unique(np.round(np.degrees(np.arctan2(ys7_ - cy, xs7_ - cx)) / 0.05).astype(np.int64), return_inverse=True)      # that ray's own start as the given foot is before the start on its own ray
            mn7_ = np.full(len(ub7_), 1e9); np.minimum.at(mn7_, iv7_, r7_); d7_ = max(float(np.interp(math.degrees(math.atan2(vfy_ - cy, vfx_ - cx)), ub7_ * 0.05, mn7_)) - rv_, 2.0)      # (with one foot, the rays whose shadow starts nearer the Sun's point than it took their own start as foot and hardly grew:
            if vk_ in ls_.get("vehicle_foot_contour", []):                  # "vehicle_foot_contour" [objects]: each ray's foot is where it meets the vehicle's own ground line (the bottom of its outline, carried on level beyond its ends). Taken from where each ray's shadow
                cl7_ = np.nonzero(pm_.any(0))[0]; yb7_ = (pm_.shape[0] - 1 - np.argmax(pm_[::-1, cl7_], axis=0)).astype(np.float64); a7_ = np.radians(ub7_ * 0.05); r7s_ = rv_ + np.arange(-200.0, 200.0, 0.25)      # starts, a part cast by the body over the light under it (the left tip, beyond a lit gap) had its foot past that gap and hardly grew
                xr7_ = cx + r7s_[None] * np.cos(a7_)[:, None]; yr7_ = cy + r7s_[None] * np.sin(a7_)[:, None]; bl7_ = yr7_ >= np.interp(xr7_, cl7_.astype(np.float64), yb7_)
                rc7_ = np.where(bl7_.any(1), r7s_[np.argmax(bl7_, axis=1)], mn7_ - d7_); rf_[ys7_, xs7_] = np.minimum(rc7_, mn7_ - 2.0)[iv7_]; VEHM_[ys7_, xs7_] = 1
            else: rf_[ys7_, xs7_] = mn7_[iv7_] - d7_; VEHM_[ys7_, xs7_] = 1                # the far rover's left tip stayed where NASA's Sun put it, and its shadow grew only along its lower edge)
        elif len(ids_): sel_ = np.isin(dlc_, ids_) & shs0_ & (rr0_ > rv_); rf_[sel_] = rv_      # (after the casters' zones are taken: a vehicle's shadow is drawn longer, not lifted as a caster's old stripes are)
    R_ = int(np.ceil(max(np.hypot(cx - x_, cy - y_) for x_ in (0, W) for y_ in (0, H)))) + 2; NA = int(ls_.get("directions", 2048))
    Dp = cv2.warpPolar(dm_, (R_, NA), (cx, cy), R_, cv2.WARP_FILL_OUTLIERS + cv2.WARP_POLAR_LINEAR + cv2.INTER_LINEAR); Dpc = cv2.warpPolar(dmc_, (R_, NA), (cx, cy), R_, cv2.WARP_FILL_OUTLIERS + cv2.WARP_POLAR_LINEAR + cv2.INTER_LINEAR)
    CFp = cv2.warpPolar(czall_.astype(np.float32), (R_, NA), (cx, cy), R_, cv2.WARP_FILL_OUTLIERS + cv2.WARP_POLAR_LINEAR + cv2.INTER_LINEAR) > 0.5
    CIDp = cv2.warpPolar(np.where(shs0_, dlc_, 0).astype(np.float32), (R_, NA), (cx, cy), R_, cv2.WARP_FILL_OUTLIERS + cv2.WARP_POLAR_LINEAR + cv2.INTER_NEAREST)      # which source shadow each place belongs to
    P0_ = cv2.warpPolar(shs_.astype(np.float32), (R_, NA), (cx, cy), R_, cv2.WARP_FILL_OUTLIERS + cv2.WARP_POLAR_LINEAR + cv2.INTER_LINEAR) > 0.5
    gk_ = int(ls_.get("close_px", 7)); P = cv2.morphologyEx(P0_.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((1, gk_), np.uint8)) > 0      # a lit gap of a few pixels across a shadow (a track's bright edge) is closed: drawn longer, it became a lit seam through the shadow
    gap_ = P & ~P0_; Dpc = np.where(gap_, cv2.erode(Dpc, np.ones((1, gk_), np.uint8)), Dpc)      # (its old place there keeps its own level, so it is darkened with the rest)
    RFp = cv2.warpPolar(rf_, (R_, NA), (cx, cy), R_, cv2.WARP_FILL_OUTLIERS + cv2.WARP_POLAR_LINEAR + cv2.INTER_NEAREST)
    VEHP[0] = cv2.warpPolar(VEHM_.astype(np.float32), (R_, NA), (cx, cy), R_, cv2.WARP_FILL_OUTLIERS + cv2.WARP_POLAR_LINEAR + cv2.INTER_NEAREST) if VEHM_.any() else None
    st_ = P & ~np.pad(P, ((0, 0), (1, 0)))[:, :-1]; en_ = P & ~np.pad(P, ((0, 0), (0, 1)))[:, 1:]; rs, cs = np.nonzero(st_); _, ce = np.nonzero(en_)
    rfk = RFp[rs, cs]; rfk = np.where((rfk > 0) & (rfk < cs), rfk, cs).astype(np.float64)      # the foot: the caster's, or the shadow's own start where it touches what casts it
    Dp = np.where(P, Dp, 1.0).astype(np.float32); Dpc = np.where(P, Dpc, 1.0).astype(np.float32)
    if os.environ.get("DEBUG_LS"): print("long shadows: %d runs, %d from casters' feet" % (len(rs), int((rfk < cs).sum())), flush=True)
    if os.environ.get("DUMP_LSREF"): np.savez_compressed(os.environ["DUMP_LSREF"], lb=lb_, bgl=bgl_, cand=cand_, shs=shs_, shs0=shs0_, zones=ZONES_, gnd=gnd_, cable=CABLE_, split=SPLIT_, obj=obj_, zonemap=LIFTR, czall=czall_)
    LSRUNS[i] = (cx, cy, R_, NA, rs.astype(np.int32), cs.astype(np.int32), ce.astype(np.int32), rfk, Dp, Dpc, CFp, ls_objects().astype(np.float32), LINES, CIDp, LIFTR); return LSRUNS[i]
ESH = [None]
def earth_shadows():
    """at night the only light on the plain besides the lamps is the Earth's, from low in the sky ahead (about 4 degrees up, 22 degrees left of the Sun): every thing standing on the plain casts a long
    shadow away from the point on the horizon under the Earth, very soft, since the Earth's disc is 1.9 degrees across. Built once on the reference frame by the same construction as the Sun's (the tip
    where the line from the Earth through the top meets the line from that point through the foot): the masts and posts from their measured feet and tops, the traced objects as upright cards on their
    outline's lower edge, column by column. Its value is the share of the Earth's light taken away (0 to 1)"""
    if ESH[0] is not None: return ESH[0]
    es = spec["earth_shadows"]; ex_, ey_ = float(spec["discs"][0][0]), float(spec["discs"][0][1]); vx_, vy_ = ex_, float(SUNG[1] if spec["long_shadows"].get("horizon_vp") else vp[r, 1]); fpx_ = spec["stars"].get("px_per_deg", 105.0) * 180.0 / math.pi
    ee_ = (vy_ - ey_) / spec["stars"].get("px_per_deg", 105.0); te_ = math.tan(math.radians(ee_)); hd_ = 0.5 * float(es.get("disc_deg", 1.9))
    klo_ = te_ / math.tan(math.radians(ee_ + hd_)); khi_ = te_ / math.tan(math.radians(max(ee_ - hd_, 0.05)))      # full shadow to klo of the length, none past khi
    PE_ = int(es.get("pad", 0)); acc_ = np.zeros((H + 2 * PE_, W + 2 * PE_), np.float32); us_ = np.linspace(0.0, khi_, int(es.get("steps", 64)))      # ("steps": far out the stamps along a long shadow were too far apart and left it striped)      # ("pad": the map reaches that far past the reference frame's edges; it stopped at them, and where a frame shows ground past them a long shadow ended in a straight line)
    OWN_ = [-1]; stamps_ = []                                                            # (each stamp drawn over the last, a short module's faint tip drawn after a tall one's full shadow lightened it there: smoky pale blotches in the main cluster's shadow, 7.5 to 10.5 s. Drawn palest first, each pixel keeps the darkest that covers it)
    def cast_(fx_, fy_, hb_, ht_, w_):                                       # an upright piece at foot (fx, fy) from height hb to ht (px on the picture), half width w
        rF_ = math.hypot(fx_ - vx_, fy_ - vy_); 
        if rF_ < 1.0 or fy_ <= vy_: return
        ux_, uy_ = (fx_ - vx_) / rF_, (fy_ - vy_) / rF_; q_ = ht_ * (1.0 / te_) / fpx_; den_ = (1.0 / rF_) * q_      # 1/rF - 1/r_tip
        qb_ = hb_ / max(ht_, 1e-6)
        for u_ in us_:
            iv_ = 1.0 / rF_ - u_ * den_
            if iv_ <= 1.0 / (3 * W): break
            rr_ = 1.0 / iv_; cov_ = float(np.clip((khi_ - u_) / (khi_ - klo_), 0, 1)) * (float(np.clip((u_ - qb_ * klo_) / max(qb_ * (khi_ - klo_), 1e-6), 0, 1)) if qb_ > 0 else 1.0)
            if cov_ <= 0: continue
            px_, py_ = vx_ + ux_ * rr_, vy_ + uy_ * rr_; ww_ = max(w_ * rr_ / rF_, 0.6)
            if -PE_ <= px_ < W + PE_ and -PE_ <= py_ < H + PE_: stamps_.append((float(cov_), int(round(px_)) + PE_, int(round(py_)) + PE_, int(math.ceil(ww_)), OWN_[0]))      # (stamped as the max: one thing's shadow is no darker where its own pieces overlap)
    hk_ = es.get("height_k", {})                                            # "height_k" {object: k}: that object's height is at most k times its foot's depth under the horizon (on flat ground a thing's height on the picture is its height over the camera's, times that depth).
    for k_, poly_ in enumerate(spec["long_shadows"].get("objects", [])):    # The base's middle cluster is traced as one outline over three rows of modules: its outline stood 0.33 of the depth tall where each module is 0.12 to 0.13, and its shadows ran 2.5 to 4 times too far
        pm_ = np.zeros((H, W), np.uint8); cv2.fillPoly(pm_, [np.round(np.array(poly_, np.float32)).astype(np.int32)], 1); cols_ = np.nonzero(pm_.any(0))[0]
        for x_ in cols_[::2]:
            ys_ = np.nonzero(pm_[:, x_])[0]; ht_ = float(ys_.max() - ys_.min())
            if str(k_) in hk_: ht_ = min(ht_, float(hk_[str(k_)]) * max(float(ys_.max()) - vy_, 0.0))
            OWN_[0] = k_; cast_(float(x_), float(ys_.max()), 0.0, ht_, 1.5)
    OWN_[0] = -1
    for cs0_ in spec["long_shadows"].get("casters", []):
        fx_, fy_ = cs0_[:2]
        if len(cs0_) > 4 and cs0_[4] is not None: cast_(float(fx_), float(fy_), float(fy_ - cs0_[8]) if len(cs0_) > 8 else 0.0, float(fy_ - cs0_[4]), float(cs0_[5]))
    for cv_, px_, py_, ww_, _ in sorted(stamps_): cv2.circle(acc_, (px_, py_), ww_, cv_, -1)
    sg_ = es.get("soft_px", [6.0, 18.0]); acc_ = 0.5 * cv2.GaussianBlur(acc_, (0, 0), sg_[0]) + 0.5 * cv2.GaussianBlur(acc_, (0, 0), sg_[1])      # (its sides as soft as the Earth's disc makes them: tens of px out on the plain)
    ESH[0] = (np.clip(acc_, 0, 1) * (1.0 - np.pad(cv2.dilate(ls_objects(), np.ones((5, 5), np.uint8)).astype(np.float32), PE_))).astype(np.float32)
    if es.get("others_on_objects"):                                         # "others_on_objects": a traced thing is kept out of its own shadow only; the others' shadows fall on it and on the ground its outline takes in.
        mg_ = int(3 * max(sg_)) + 2                                         # Kept out of every shadow, a rover standing in a module's Earth shadow showed a pale box, its outline's shape, round it all night (15 levels over the ground beside it)
        for k_, poly_ in enumerate(spec["long_shadows"].get("objects", [])):
            mk_ = np.zeros((H, W), np.uint8); cv2.fillPoly(mk_, [np.round(np.array(poly_, np.float32) * 8).astype(np.int32)], 1, lineType=cv2.LINE_8, shift=3); mk_ = cv2.dilate(mk_, np.ones((5, 5), np.uint8))
            ys_, xs_ = np.nonzero(mk_)
            if not len(ys_): continue
            ya_, yb_, xa_, xb_ = ys_.min() + PE_ - mg_, ys_.max() + PE_ + mg_ + 1, xs_.min() + PE_ - mg_, xs_.max() + PE_ + mg_ + 1; ac2_ = np.zeros((yb_ - ya_, xb_ - xa_), np.float32)
            for cv_, px_, py_, ww_, ow_ in sorted(stamps_):
                if ow_ != k_ and xa_ - ww_ <= px_ < xb_ + ww_ and ya_ - ww_ <= py_ < yb_ + ww_: cv2.circle(ac2_, (px_ - xa_, py_ - ya_), ww_, cv_, -1)
            ac2_ = 0.5 * cv2.GaussianBlur(ac2_, (0, 0), sg_[0]) + 0.5 * cv2.GaussianBlur(ac2_, (0, 0), sg_[1]);
            sub_ = ESH[0][ya_:yb_, xa_:xb_]; mm_ = np.pad(mk_, PE_)[ya_:yb_, xa_:xb_] > 0
            sub_[mm_] = np.maximum(sub_[mm_], np.clip(ac2_[mm_], 0, 1)); print("earth shadows: object %d takes the others' shadows, %.2f on average over it" % (k_, float(np.clip(ac2_[mm_], 0, 1).mean())), flush=True)
    return ESH[0]
VMOV = [None]
def vehicle_moves(cx, cy):
    """"vehicle_track" {objects, pad, reach}: NASA's near rover drives (25 px across the ground beside it from the first source frame to the reference frame, then still); its shadow,
    carried from the reference frame with the ground, stood 16 to 18 px from the rover's own at 19 to 20 s, a second shadow beside the first. For each such object: where its body is in
    each frame against the ground right beside it (both found by matching the reference frame), steadied, and the part of the reference frame its shadow can lie in (the object and the
    ground behind it along the Sun's rays, "reach" px, widened by "pad" px)"""
    if VMOV[0] is None:
        vt_ = spec["long_shadows"]["vehicle_track"]; VMOV[0] = []; g0_ = grey(r)
        for vk_ in vt_.get("objects", []):
            poly_ = np.array(spec["long_shadows"]["objects"][vk_], np.int32); bx_, by_, bw_, bh_ = cv2.boundingRect(poly_)
            vf_ = cache + ".vtrack_%d_%d_%d_%d_%d.npy" % (vk_, bx_, by_, bw_, bh_)
            if os.path.exists(vf_): dv_ = np.load(vf_)
            else:
                gys_ = by_ + bh_ // 2 - 20; gbs_ = [(gys_, bx_ + bw_ + 12), (gys_, bx_ - 72)]; dv_ = np.zeros((n, 2), np.float32)
                def lc_(g_, T_, y_, x_, m_=100):
                    ya_, xa_ = max(y_ - m_, 0), max(x_ - m_, 0); R_ = cv2.matchTemplate(g_[ya_:y_ + T_.shape[0] + m_, xa_:x_ + T_.shape[1] + m_], T_, cv2.TM_CCOEFF_NORMED); _, mv_, _, (px_, py_) = cv2.minMaxLoc(R_)
                    sx_ = 0.0 if not 0 < px_ < R_.shape[1] - 1 else 0.5 * (R_[py_, px_ - 1] - R_[py_, px_ + 1]) / min(R_[py_, px_ - 1] - 2 * R_[py_, px_] + R_[py_, px_ + 1], -1e-6)
                    sy_ = 0.0 if not 0 < py_ < R_.shape[0] - 1 else 0.5 * (R_[py_ - 1, px_] - R_[py_ + 1, px_]) / min(R_[py_ - 1, px_] - 2 * R_[py_, px_] + R_[py_ + 1, px_], -1e-6)
                    return np.array([px_ + xa_ - x_ + sx_, py_ + ya_ - y_ + sy_]), mv_
                for i_ in range(n):
                    gi_ = grey(i_); b_, _ = lc_(gi_, g0_[by_:by_ + bh_, bx_:bx_ + bw_], by_, bx_); gs_ = [lc_(gi_, g0_[yy_:yy_ + 40, xg_:xg_ + 60], yy_, xg_) for yy_, xg_ in gbs_]
                    gw_ = np.array([max(q_[1], 1e-3) ** 4 for q_ in gs_]); dv_[i_] = b_ - (gw_[:, None] * np.array([q_[0] for q_ in gs_])).sum(0) / gw_.sum()
                dv_ = dv_ - dv_[r]; tmp_ = vf_ + ".%d.npy" % os.getpid(); np.save(tmp_, dv_); os.replace(tmp_, vf_)
            dv_ = steady(dv_, 3.0); wm_ = np.zeros((H, W), np.uint8); cv2.fillPoly(wm_, [poly_], 1); rv_ = np.hypot(np.arange(W, dtype=np.float32)[None] - cx, np.arange(H, dtype=np.float32)[:, None] - cy)
            an_ = np.arctan2(np.arange(H, dtype=np.float32)[:, None] - cy, np.arange(W, dtype=np.float32)[None] - cx); pa_ = np.arctan2(poly_[:, 1] - cy, poly_[:, 0] - cx); pr_ = np.hypot(poly_[:, 0] - cx, poly_[:, 1] - cy)
            cone_ = (an_ >= pa_.min()) & (an_ <= pa_.max()) & (rv_ >= pr_.min()) & (rv_ <= pr_.max() + float(vt_.get("reach", 200.0)))
            pd_ = int(vt_.get("pad", 30)); wv_ = cv2.dilate((cone_ | (wm_ > 0)).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * pd_ + 1, 2 * pd_ + 1))).astype(np.float32)
            VMOV[0].append((vk_, cv2.GaussianBlur(wv_, (0, 0), pd_ / 3.0), dv_))
            print("vehicle %d: drives up to %.1f px against the ground beside it (from the reference frame)" % (vk_, float(np.abs(dv_).max())), flush=True)
    return VMOV[0]
def ls_window(i, f, tipsoft, X, Y):
    """the source's shadows drawn f times as long on the ground (f = tan(source Sun's height) / tan(this Sun's height)), at the window's pixels (canvas coordinates X, Y), as a factor on the picture:
    under 1 where a shadow now lies that did not, over 1 where a caster's old shadow no longer lies, 1 elsewhere. On flat ground seen from a height, depth along a ray from the point on the horizon
    under the Sun goes as 1 / (distance from it): a point of a shadow at r from a foot at rF moves to 1 / (1/rF - f (1/rF - 1/r)), so each shadow's own pattern is redrawn from its foot.
    "tipsoft": the share of the new length over which its tip is softer than the source's (the Sun's disc is 0.53 degrees: the tip's penumbra is that over the Sun's height, of the length).
    Also returns the traced objects at those pixels."""
    cx, cy, R_, NA, rs, cs, ce, rfk, Dp, Dpc, CFp, objm, LINES, CIDp, LIFTR = ls_runs(i); out = np.ones((NA, R_), np.float32); SGP[0] = None
    rF = rfk; rb_ = cs.astype(np.float64); rt_ = ce.astype(np.float64) + 1.0
    def fwd(rr): den_ = 1.0 / rF - f * (1.0 / rF - 1.0 / rr); return np.where(den_ > 1.0 / (4.0 * R_), 1.0 / np.maximum(den_, 1e-9), 4.0 * R_)
    na_ = np.minimum(fwd(rb_), R_ - 1).astype(np.int64); nb_ = np.minimum(fwd(rt_), R_ - 1).astype(np.int64)
    rv_ = np.array([math.hypot(v_[1] - cx, v_[2] - cy) for v_ in spec["long_shadows"].get("vehicles", [])] + [-1e9]); vrun_ = (rF < rb_) & ((np.abs(rF[:, None] - rv_[None]) < 0.05).any(1) | ((VEHP[0][rs, np.minimum(cs, R_ - 1)] > 0.5) if VEHP[0] is not None else False))      # a vehicle's shadow (its foot is at its wheels, under the body): kept from where it starts beside the body, its tip moved as its foot gives
    na_ = np.where(vrun_, rb_.astype(np.int64), na_)
    redraw_ = ~((rF < rb_) & ~vrun_ & bool(spec["long_shadows"].get("replace_casters")))      # "replace_casters": a caster's old shadow (NASA's pale stripes for an opaque panel, 20% short and turned 5 to 10 degrees from the Sun's ray) is lifted, not redrawn: its line pieces draw it anew
    pen_ = bool(spec["long_shadows"].get("penumbra")); es_ = float(spec["long_shadows"]["source_elev_deg"]); en_ = math.degrees(math.atan(math.tan(math.radians(es_)) / max(f, 1e-6))); hs_ = 0.265      # the Sun's height now, and half its disc
    tE_ = math.tan(math.radians(en_)); fpxl_ = spec["stars"].get("px_per_deg", 105.0) * 180.0 / math.pi
    kf_ = lambda e_: (math.tan(math.radians(e_)) / math.tan(math.radians(e_ + hs_)), math.tan(math.radians(e_)) / math.tan(math.radians(max(e_ - hs_, 0.02))))      # a shadow edge cast from a height h spans h / tan(e + 0.265) to h / tan(e - 0.265): these over h / tan(e)
    kl_, kh_ = kf_(en_); kl0_, kh0_ = kf_(es_); dadd_ = ((kh_ - kl_) if spec["long_shadows"].get("penumbra_full") else math.sqrt(max((kh_ - kl_) ** 2 - (kh0_ - kl0_) ** 2, 0.0))) if pen_ else 0.0      # ("penumbra_full": NASA's own shadows are hard, so the whole penumbra is drawn, not only what the lower Sun adds)
    osh_ = np.ones((NA, R_), np.float32) if pen_ else None                # the shadows as drawn before any softening, so that softening can lift inside an old edge as well as darken outside it      # the tip's penumbra the lower Sun adds to the source's own (drawn longer, the source's tip keeps its share of the length)
    FOOTp = np.zeros((NA, R_), np.float32) if pen_ else None
    for k in np.nonzero((nb_ > na_) & redraw_)[0]:
        bx_ = dadd_ * nb_[k] * (nb_[k] / rF[k] - 1.0) if pen_ else 0.0; ex_ = int(math.ceil(0.5 * bx_)) + 1 if bx_ > 1.5 else 0; nbe_ = int(min(nb_[k] + ex_, R_ - 1))
        rr = np.arange(na_[k], nbe_, dtype=np.float64) + 0.5; g_ = 1.0 / (1.0 / rF[k] - (1.0 / rF[k] - 1.0 / rr) / f)      # where on the old shadow each new point comes from
        if vrun_[k]: g_ = rb_[k] + (rr - rb_[k]) * (rt_[k] - rb_[k]) / max(float(nb_[k]) - rb_[k], 1.0)      # (a vehicle's: its old shadow stretched from its start to the new tip)
        v_ = np.interp(g_, np.arange(R_, dtype=np.float64), Dpc[rs[k]]).astype(np.float32); v_ = np.where((g_ >= rb_[k] - 0.5) & (g_ <= rt_[k] + 0.5), v_, 1.0)
        if vrun_[k] and spec["long_shadows"].get("vehicle_body_tip") and rt_[k] - rb_[k] >= 3:      # "vehicle_body_tip": the length a vehicle's (or rock's) shadow gains is as dark as its body, its tip softened by the Sun's disc only (below).
            sg4_ = Dpc[rs[k], int(rb_[k]):int(rt_[k])]; bl4_ = float(np.percentile(sg4_[:max(int(0.8 * len(sg4_)), 1)], 50))      # Stretched, NASA's own pale tip (0.6 to 0.9 of the ground) became most of the new length: the pyramid rock's shadow
            v_ = np.where((rr > rt_[k]) & (rr < nb_[k]), np.minimum(v_, bl4_), v_).astype(np.float32)      # read 64 px long at 2 s where its peak puts the tip at 77, and grew by half what the masts' did
        if pen_:
            osh_[rs[k], na_[k]:nbe_] = np.minimum(osh_[rs[k], na_[k]:nbe_], np.where((np.interp(1.0 / (1.0 / rF[k] - (1.0 / rF[k] - 1.0 / rr) / f), np.arange(R_, dtype=np.float64), np.ones(R_)) > 0) & (CIDp[rs[k], na_[k]:nbe_] == 0) | (CIDp[rs[k], na_[k]:nbe_] == CIDp[rs[k], min(cs[k], R_ - 1)]), v_, 1.0))
            if bx_ > 1.5:                                                    # the tip's penumbra straddles the tip (half in, half out), as wide as the Sun's disc makes it at this height: the dark is spread along the ray over that width
                L_ = int(round(bx_)) | 1; d_ = np.pad(1.0 - v_, (L_, L_), mode="constant"); d_[:L_] = d_[L_]; v_ = (1.0 - np.convolve(d_, np.ones(L_, np.float32) / L_, mode="same")[L_:-L_]).astype(np.float32)
        elif tipsoft > 0: fl_ = max(tipsoft * (nb_[k] - rF[k]), 1.0); v_ = 1.0 - (1.0 - v_) * np.clip((nb_[k] - rr) / fl_, 0, 1).astype(np.float32)
        cid_ = CIDp[rs[k], na_[k]:nbe_]; own_ = CIDp[rs[k], min(cs[k], R_ - 1)]; v_ = np.where((cid_ == 0) | (cid_ == own_), v_, 1.0)      # a shadow drawn longer covers its own old place and bare ground, never another thing's shadow: a second shadow of the same Sun does not make ground darker (laid over a lighter one, it left dark blots)
        out[rs[k], na_[k]:nbe_] = np.minimum(out[rs[k], na_[k]:nbe_], v_)
        if pen_: c0_ = int(na_[k]) if spec["long_shadows"].get("penumbra_full") else int(max(rt_[k], na_[k])); fe_ = (np.arange(c0_, nbe_, dtype=np.float32) * float(rF[k]) / float(max(nb_[k], rF[k] + 1.0))) if spec["long_shadows"].get("sides_from_tip") else float(rF[k]); FOOTp[rs[k], c0_:nbe_] = np.where(v_[c0_ - na_[k]:] < 0.999, fe_, FOOTp[rs[k], c0_:nbe_])      # ("sides_from_tip": a thing with height, a module or a vehicle, casts its shadow's sides with its top edge, about as far away as the tip's: they are as soft near it as at the tip)      # (the part beyond the old tip is new ground: its sides soften with distance from the foot)
    if pen_ and FOOTp.any():                                                 # a point at ground distance L from where the shadow starts is shaded by an edge about L away, so the Sun's 0.53 degrees blur its sides over 0.00925 L: on the picture 0.00925 f (r / rF - 1) px, the same at any height of the Sun
        colp_ = np.arange(R_, dtype=np.float32)[None]; sgp_ = np.where(FOOTp > 0, 0.00925 * fpxl_ * (colp_ / np.maximum(FOOTp, 1.0) - 1.0) / 3.2, 0.0) / np.maximum(colp_, 1.0) * (NA / (2.0 * np.pi))      # (a Gaussian of a third of that width, in rows of the polar map)
        sgp_ = cv2.dilate(sgp_.astype(np.float32), np.ones((17, 1), np.uint8)); lv_ = [0.0, 0.5, 1.0, 2.0, 4.0] + ([float(spec["long_shadows"]["side_soft_max"])] if spec["long_shadows"].get("side_soft_max") else [])      # ("side_soft_max": the Gaussian may grow past 4 px: held at 4, a panel's shadow near the camera kept a 13 px side edge where the Sun's disc gives 17, 20 s)
        SGP[0] = cv2.dilate(np.where(FOOTp > 0, 0.00925 * fpxl_ * (colp_ / np.maximum(FOOTp, 1.0) - 1.0) / 3.2, 0.0).astype(np.float32), np.ones((17, 1), np.uint8))      # (the same width in px, for blurring the edge itself on the frame)
        st_ = [out] + [cv2.GaussianBlur(out, (1, 2 * int(math.ceil(3 * s_)) + 1), 0, sigmaY=s_) for s_ in lv_[1:]]
        sgc_ = np.clip(sgp_, 0, lv_[-1]); ob2_ = out.copy()
        for a_ in range(len(lv_) - 1):
            w_ = np.clip((sgc_ - lv_[a_]) / (lv_[a_ + 1] - lv_[a_]), 0, 1); sel_ = (sgc_ > lv_[a_]) & (sgc_ <= lv_[a_ + 1]); ob2_ = np.where(sel_, st_[a_] * (1 - w_) + st_[a_ + 1] * w_, ob2_)
        out = np.where(sgc_ > 0, ob2_, out).astype(np.float32)
    cot_r = f / math.tan(math.radians(spec["long_shadows"]["source_elev_deg"]))      # this Sun's cot(height)
    def Gt_(x_, a_, b_):                                                    # the integral of a trapezoid of height 1 (flat to |x| = a, falling to 0 at |x| = b) from far left to x
        bw_ = np.maximum(b_ - a_, 1e-6); return np.where(x_ <= -b_, 0.0, np.where(x_ <= -a_, (x_ + b_) ** 2 / (2 * bw_), np.where(x_ <= a_, bw_ / 2 + (x_ + a_), np.where(x_ <= b_, bw_ / 2 + 2 * a_ + bw_ / 2 - (b_ - x_) ** 2 / (2 * bw_), a_ + b_))))
    Fd_ = lambda y_: (y_ * np.sqrt(np.clip(1 - y_ * y_, 0, 1)) + np.arcsin(y_)) / np.pi + 0.5      # the share of the Sun's disc below a line at y (in disc radii from its centre)
    DL_ = np.zeros((NA, R_), np.float32); DLA_ = np.zeros((NA, R_), np.float32); prev_ = None
    def line_pj_(af_, rr_):                                                 # "line_projected": a thing's width lies across its shadow on the ground; on the picture, square to the shadow's run, that width shows foreshortened as the ground is:
        if not spec["long_shadows"].get("line_projected"): return 1.0         # sqrt(sin^2 a + (d cos a)^2) of its width across the picture, a the run's angle from the horizontal and d = (depth under the horizon) / focal length, the ground's
        sa_, ca_ = abs(math.sin(af_)), abs(math.cos(af_)); d_ = rr_ * sa_ / fpxl_; return np.sqrt(sa_ * sa_ + (d_ * ca_) ** 2)      # squeeze. Drawn at the full width, the towers' shadows at 16.5 degrees (16.5 to 20.5 s) were 3 to 4 times too wide, and the twin towers' ran into one
    def lines_direct_(rtf_, rrf_, aaf_, ibf_):                              # "line_direct": the thin things' shadows drawn at the frame's own pixels by the same construction (their darks add within one thing, the darker
        anf_ = aaf_.astype(np.float64) * (2.0 * np.pi / NA); rrd_ = rrf_.astype(np.float64); Lf_ = np.zeros(rrf_.shape, np.float32); dl9_ = np.zeros(rrf_.shape, np.float32); pv9_ = None      # of two things wins); on the polar map,
        for rf0, af_, q_, hw_, d0_, hp_, q0_ in sorted(LINES, key=lambda l_: (round(l_[0], 3), round(l_[1], 6))):      # whose directions lie 3 to 5 px apart out at the towers, a 3 px shadow was spread over a bin and kept a third of its dark
            if pv9_ is not None and (round(rf0, 3), round(af_, 6)) != pv9_: Lf_ = np.maximum(Lf_, dl9_); dl9_[:] = 0.0
            pv9_ = (round(rf0, 3), round(af_, 6)); qr_ = q0_ / q_ if q_ > 0 else 0.0; den_ = (1.0 / rf0) * f * q_
            if den_ <= 0: continue
            u0_ = tE_ * qr_ / math.tan(math.radians(en_ + hs_)) if qr_ > 0 else 0.0; u1_ = tE_ / math.tan(math.radians(max(en_ - hs_, 0.02)))
            rlo_ = max(1.0 / max(1.0 / rf0 - u0_ * den_, 1.0 / (R_ - 2.0)), rf0 + 1.0); rhi_ = min(1.0 / max(1.0 / rf0 - u1_ * den_, 1.0 / (R_ - 2.0)), R_ - 2.0)
            if rhi_ <= rlo_ + 1.0: continue
            bm_ = (hw_ * rhi_ / rf0 + 0.00925 * fpxl_ * (rhi_ / rf0 - 1.0)) * float(np.max(line_pj_(af_, np.array([rlo_, rhi_])))) + 2.0
            tt_ = (np.mod(anf_ - af_ + np.pi, 2.0 * np.pi) - np.pi) * rrd_; sel_ = (rrd_ >= rlo_) & (rrd_ <= rhi_) & (np.abs(tt_) <= bm_)
            if not sel_.any(): continue
            r_ = rrd_[sel_]; t_ = tt_[sel_]; u_ = np.maximum((1.0 / rf0 - 1.0 / r_) / den_, 1e-6)
            yt_ = np.clip((np.degrees(np.arctan(tE_ / u_)) - en_) / hs_, -1, 1); yb_ = np.clip((np.degrees(np.arctan(tE_ * qr_ / u_)) - en_) / hs_, -1, 1) if qr_ > 0 else -np.ones_like(u_)
            covv_ = np.clip(Fd_(yt_) - Fd_(yb_), 0, 1); pj_ = line_pj_(af_, r_); w0_ = hw_ * r_ / rf0 * pj_; pw_ = 0.00925 * fpxl_ * (r_ / rf0 - 1.0) * pj_
            a_ = np.abs(w0_ - pw_ / 2); b_ = w0_ + pw_ / 2; pk_ = np.minimum(1.0, 2 * w0_ / np.maximum(pw_, 1e-6))
            dl9_[sel_] += ((1.0 - d0_) * covv_ * pk_ * (Gt_(t_ + 0.5, a_, b_) - Gt_(t_ - 0.5, a_, b_))).astype(np.float32)      # (each pixel's share of the profile across its own width)
        Lf_ = np.clip(np.maximum(Lf_, dl9_), 0, 1) * (1.0 if spec["long_shadows"].get("past_edge") else ibf_)      # (with "past_edge", laid past the reference frame's edge too)
        if float(Lf_.max()) <= 1e-3: return rtf_
        o0_ = cv2.remap(out, rrf_, aaf_, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=1.0); s0_ = cv2.remap(osh_, rrf_, aaf_, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=1.0)
        dp0_ = cv2.remap(Dp, rrf_, aaf_, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=1.0)
        if spec["long_shadows"].get("past_edge"): dp0_ = dp0_ * ibf_ + (1.0 - ibf_)      # (past the edge NASA's own shadow is not known: none)
        cf0_ = cv2.remap(np.asarray(CFp, np.float32), rrf_, aaf_, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0.0) > 0.5
        o1_ = np.minimum(o0_, 1.0 - Lf_); s1_ = np.minimum(s0_, 1.0 - Lf_); lm9_ = np.where(cf0_, float(spec["long_shadows"].get("lift_max", 1.6)), 1.0)
        if spec["long_shadows"].get("penumbra_full"): r1_ = np.clip(s1_ / np.maximum(dp0_, 0.05), 0.05, lm9_) * np.clip(o1_ / np.maximum(s1_, 0.05), 0.2, 3.0)
        else: r1_ = np.clip(o1_ / np.maximum(dp0_, 0.05), 0.05, lm9_)
        wl_ = np.clip(Lf_ / 0.02, 0, 1); OUTW[0] = (OUTW[0] * (1 - wl_) + (1.0 + (o1_ - 1.0) * ibf_) * wl_).astype(np.float32)
        return (rtf_ * (1 - wl_) + r1_ * wl_).astype(np.float32)
    for rf0, af_, q_, hw_, d0_, hp_, q0_ in ([] if spec["long_shadows"].get("line_direct") and pen_ else sorted(LINES, key=lambda l_: (round(l_[0], 3), round(l_[1], 6)))):      # (one caster's pole and panel cover different parts of the Sun's disc, so their darks add; two casters' shadows that overlap are no darker than the darker of them)
        if pen_ and prev_ is not None and (round(rf0, 3), round(af_, 6)) != prev_: DLA_ = np.maximum(DLA_, DL_); DL_[:] = 0.0
        prev_ = (round(rf0, 3), round(af_, 6))                               # the shadow of a pole, post or panel, by construction from its foot (r_end = rF / (1 - f q) for its top)
        if not pen_:
            re_ = min(rf0 / max(1.0 - f * q_, 0.05), R_ - 2.0); rs_ = rf0 / max(1.0 - f * q0_, 0.05); rr = np.arange(rs_ + 1.0, re_, 1.0)      # as wide as it is, growing with nearness. A thin pole's shadow is fully dark only as far as its
            if len(rr) < 2: continue                                            # width over the Sun's 0.53 degrees reaches; beyond, the Sun shows round it and the shadow spreads and fades (its dark falls as 1 / distance)
            u_ = (1.0 / rf0 - 1.0 / rr) / (1.0 / rf0 - 1.0 / re_); ua_ = min(1.0, (2.0 * hw_ / hp_) / (math.radians(0.53) * cot_r)); spread_ = np.maximum(u_ / ua_, 1.0)
            wd_ = hw_ * rr / rf0 * spread_ * line_pj_(af_, rr); con_ = (1.0 - d0_) / spread_ * np.clip((re_ - rr) / max(0.15 * (re_ - rf0), 1.0), 0, 1)      # (and its tip is soft)
            ac_ = af_ % (2 * np.pi) * NA / (2 * np.pi); hr_ = wd_ / rr * NA / (2 * np.pi); K_ = int(np.ceil(hr_.max())) + 1; ri_ = rr.astype(np.int64)
            for k_ in range(int(math.floor(ac_)) - K_, int(math.floor(ac_)) + K_ + 2):
                cov_ = np.clip(np.minimum(k_ + 0.5, ac_ + hr_) - np.maximum(k_ - 0.5, ac_ - hr_), 0, 1)
                if cov_.max() <= 0: continue
                row_ = k_ % NA; out[row_, ri_] = np.minimum(out[row_, ri_], (1.0 - con_ * cov_).astype(np.float32))
            continue
        qr_ = q0_ / q_ if q_ > 0 else 0.0; den_ = (1.0 / rf0) * f * q_      # (1/rF - 1/r_tip): ground distance from the foot goes as 1/rF - 1/r, the top's shadow at u = 1
        r_of = lambda u_: 1.0 / max(1.0 / rf0 - u_ * den_, 1.0 / (R_ - 2.0))
        u0_ = tE_ * qr_ / math.tan(math.radians(en_ + hs_)) if qr_ > 0 else 0.0; u1_ = tE_ / math.tan(math.radians(max(en_ - hs_, 0.02)))
        rr = np.arange(max(r_of(u0_), rf0 + 1.0), min(r_of(u1_), R_ - 2.0), 1.0)
        if len(rr) < 2: continue
        u_ = np.maximum((1.0 / rf0 - 1.0 / rr) / den_, 1e-6); yt_ = np.clip((np.degrees(np.arctan(tE_ / u_)) - en_) / hs_, -1, 1); yb_ = np.clip((np.degrees(np.arctan(tE_ * qr_ / u_)) - en_) / hs_, -1, 1) if qr_ > 0 else -np.ones_like(u_)
        covv_ = np.clip(Fd_(yt_) - Fd_(yb_), 0, 1)                            # from a point on the ground the thing covers the part of the Sun's disc between the heights of its bottom and top as seen from there: its ends are as soft as the disc makes them, the far one most
        w0_ = hw_ * rr / rf0 * line_pj_(af_, rr); pw_ = 0.00925 * fpxl_ * (rr / rf0 - 1.0) * line_pj_(af_, rr)            # its half width there, and the width of the penumbra at its sides (an edge about as far away as the point is from the foot)
        a_ = np.abs(w0_ - pw_ / 2); b_ = w0_ + pw_ / 2; pk_ = np.minimum(1.0, 2 * w0_ / np.maximum(pw_, 1e-6)); con_ = (1.0 - d0_) * covv_ * pk_      # (narrower than the penumbra, a pole never covers the whole disc: its dark falls as its width over the penumbra's)
        ac_ = af_ % (2 * np.pi) * NA / (2 * np.pi); pxr_ = rr * 2 * np.pi / NA; K_ = int(np.ceil((b_ / pxr_).max())) + 1; ri_ = rr.astype(np.int64)
        for k_ in range(int(math.floor(ac_)) - K_, int(math.floor(ac_)) + K_ + 2):
            lo_ = (k_ - 0.5 - ac_) * pxr_; hi_ = (k_ + 0.5 - ac_) * pxr_; cov_ = (Gt_(hi_, a_, b_) - Gt_(lo_, a_, b_)) / np.maximum(hi_ - lo_, 1e-6)
            if cov_.max() <= 0: continue
            row_ = k_ % NA; DL_[row_, ri_] += (con_ * cov_).astype(np.float32)      # (a pole's and its panel's shadows cover different parts of the disc: their darks add where they meet)
    if pen_: DLA_ = np.maximum(DLA_, DL_); out = np.minimum(out, 1.0 - np.clip(DLA_, 0, 1)); osh_ = np.minimum(osh_, 1.0 - np.clip(DLA_, 0, 1))
    if pen_ and spec["long_shadows"].get("penumbra_full"): ratio = np.clip(osh_ / np.maximum(Dp, 0.05), 0.05, np.where(CFp, float(spec["long_shadows"].get("lift_max", 1.6)), 1.0)) * np.clip(out / np.maximum(osh_, 0.05), 0.2, 3.0)      # (the hard shadow against the source's, then the softening on top: inside an old edge it lifts, outside it darkens)
    else: ratio = np.clip(out / np.maximum(Dp, 0.05), 0.05, np.where(CFp, float(spec["long_shadows"].get("lift_max", 1.6)), 1.0))      # new darkness over the old. Only a caster's old shadow is lifted where the new one no longer lies; a shadow that touches what casts it keeps all its old dark

    Xr, Yr = ground_to_ref(i, X, Y)
    if spec["long_shadows"].get("vehicle_track") and i != r:              # a vehicle that drives: its shadow goes with it, not with the ground under it
        for vk_, wv_, dv_ in vehicle_moves(cx, cy):
            if abs(float(dv_[i, 0])) + abs(float(dv_[i, 1])) < 0.2: continue
            ww_ = cv2.remap(wv_, Xr.astype(np.float32), Yr.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0.0)
            if float(ww_.max()) > 0: Xr, Yr = ground_to_ref(i, X - float(dv_[i, 0]) * ww_, Y - float(dv_[i, 1]) * ww_)
    rr_ = np.hypot(Xr - cx, Yr - cy).astype(np.float32); aa_ = (np.mod(np.arctan2(Yr - cy, Xr - cx), 2 * np.pi) * (NA / (2 * np.pi))).astype(np.float32)
    if os.environ.get("DUMP_LS"): np.savez_compressed(os.environ["DUMP_LS"] + ".polar.npz", Dp=cv2.remap(Dp, rr_, aa_, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=1.0), out=cv2.remap(out, rr_, aa_, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=1.0), Xr=Xr, Yr=Yr, rr=rr_)
    inside_ = ((Xr >= 0) & (Xr <= W - 1) & (Yr >= 0) & (Yr <= H - 1)).astype(np.float32)      # where this frame shows ground the reference frame does not (past its edge), nothing was found and nothing is changed (the maps read 0 there: a black band)
    ib_ = cv2.GaussianBlur(inside_, (0, 0), 1.0); OUTW[0] = 1.0 + (cv2.remap(out, rr_, aa_, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=1.0) - 1.0) * ib_      # (the new shadow's own level, for the frame)
    DPW[0] = cv2.remap(Dp, rr_, aa_, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=1.0)      # (the source's own shadows, in this frame)
    SGW[0] = cv2.remap(SGP[0], rr_, aa_, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0.0) * ib_ if SGP[0] is not None else None
    if spec.get("earth_shadows"):
        pe_ = int(spec["earth_shadows"].get("pad", 0)); ibe_ = cv2.GaussianBlur(((Xr >= -pe_) & (Xr <= W - 1 + pe_) & (Yr >= -pe_) & (Yr <= H - 1 + pe_)).astype(np.float32), (0, 0), 1.0) if pe_ else ib_
        EARTHW[0] = cv2.remap(earth_shadows(), Xr + pe_, Yr + pe_, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0.0) * ibe_      # (read past the reference frame's edges as far as the map was drawn)
    if spec["long_shadows"].get("zone_texture") and SHADEF: TZW[0] = cv2.remap(shade_tex()[0], Xr + 200.0, Yr + 200.0, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    ZONEW[0] = cv2.remap(LIFTR, Xr, Yr, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0.0) * ib_      # (where the casters' old stripes lie, in this frame)
    if spec["long_shadows"].get("night_edge_soft"):                         # (the objects whose outline the night's lift eases in from, in this frame: see "night_edge_soft")
        if OBSOFT[1] is None:
            OBSOFT[1] = np.zeros((H, W), np.float32)
            for k9_ in spec["long_shadows"]["night_edge_soft"][0]: cv2.fillPoly(OBSOFT[1], [np.round(np.array(spec["long_shadows"]["objects"][k9_], np.float32) * 8).astype(np.int32)], 1.0, lineType=cv2.LINE_8, shift=3)
        OBSOFT[0] = cv2.remap(OBSOFT[1], Xr, Yr, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0.0)
    rtf_ = cv2.remap(ratio, rr_, aa_, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=1.0)
    if spec["long_shadows"].get("past_edge"):                               # "past_edge": where this frame shows ground past the reference frame's edge, the new shadows drawn along their rays are still laid there (only darkening:
        rtf_ = rtf_ * ib_ + np.minimum(cv2.remap(out, rr_, aa_, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=1.0), 1.0) * (1.0 - ib_)      # NASA's own shadows there are not known, and are taken as none). The near mast's shadow stopped in a straight cut where the tilt brought the bank by the camera into view (19.8 to 20.4 s)
    if spec["long_shadows"].get("line_direct") and pen_ and LINES: rtf_ = lines_direct_(rtf_, rr_, aa_, ib_)
    if spec["long_shadows"].get("past_edge"): ib_ = np.ones_like(ib_)
    return (1.0 + (rtf_ - 1.0) * ib_, cv2.remap(objm, Xr, Yr, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0.0))
def stand_behind(fr, t, xw, yw, i):
    """a figure cut out beforehand (astro_stab.py, astro_cut.py: held still, its sky and ground removed) stands at one place in the wide picture, behind something near that hides
    its lower part (a rock, followed through the source by rock_track.py). It keeps its own shot's light. Because it is tied to the picture and to the rock, it moves only as they do."""
    global OVC
    ov = spec["overlay"]
    if OVC is None: OVC = np.load(os.path.join(os.environ.get("OVERLAY_DIR", HERE), ov["cut"]), mmap_mode="r")
    nC = len(OVC); x_ = (t - ov["from_t"]) * FPS * float(ov.get("rate", 1.0)); r_ = ov.get("turn_soft", 6.0); kf_ = (nC - 1) - (math.sqrt((x_ - (nC - 1)) ** 2 + r_ * r_) - r_)      # its frames run to the end, turn softly and run back ("rate": his frames to one of the film's)
    if ov.get("between"):                                                   # "between": a moment between two of his own frames is made from both, each moved part way along the motion between them, pixel by pixel.
        rs_ = float(ov["between"].get("start_soft", 0.0)); kf_ = 0.5 * (kf_ + math.sqrt(kf_ * kf_ + rs_ * rs_)) if rs_ else kf_      # Rounded to whole frames, a frame came twice in a row wherever his frames ran slower than the film (toward the turn), and he froze for five frames at it.
        kf_ = float(np.clip(kf_, 0, nC - 1)); k0_ = int(min(math.floor(kf_), nC - 2)); fq_ = kf_ - k0_; a8 = ovc_(k0_)      # "start_soft": he starts as softly as he turns (from his first frame he had started at full speed in one frame)
        if fq_ > 1e-3:
            fl_ = over_flow(k0_); gy_, gx_ = np.mgrid[0:a8.shape[0], 0:a8.shape[1]].astype(np.float32)
            w09_ = cv2.remap(a8, gx_ - fq_ * fl_[..., 0], gy_ - fq_ * fl_[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            w19_ = cv2.remap(ovc_(k0_ + 1), gx_ + (1 - fq_) * fl_[..., 0], gy_ + (1 - fq_) * fl_[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            a80_ = a8; a8 = np.clip(w09_ * (1 - fq_) + w19_ * fq_, 0, 255)
            if ov["between"].get("mismatch"):                               # "mismatch" [from, full] (levels): where his two frames, each moved along the measured motion, still disagree by that much, the nearer frame is shown as
                mm9_ = ov["between"]["mismatch"]; dd9_ = cv2.GaussianBlur(np.abs(w09_ - w19_)[..., :3].mean(2), (0, 0), 1.0)      # it is. The motion between them was wrong at the backpack's lower edge against his shot's dark ground: the two copies,
                mw9_ = np.clip((dd9_ - float(mm9_[0])) / (float(mm9_[1]) - float(mm9_[0])), 0, 1)[..., None]      # 150 to 175 levels apart there, blended into a smear, and the edge's pale end vanished for a frame and came back (22.83 and 22.96 s)
                if float(mw9_.max()) > 0: a8 = a8 * (1 - mw9_) + (a80_ if fq_ < 0.5 else ovc_(k0_ + 1)) * mw9_
            if ov["between"].get("lamp_nearest"):                           # "lamp_nearest" (level): where a lamp's core (all channels over that) is in either of his two frames, the nearer frame is shown as it is.
                hm9_ = (np.maximum(w09_[..., :3].min(2), w19_[..., :3].min(2)) > float(ov["between"]["lamp_nearest"])).astype(np.uint8)      # Blended, a small lamp moved a little wrong halved its core, which then fell under the lamps' own
                if hm9_.any():                                              # level and was shaded like the suit: the helmet's side lamp blinked for 2 to 3 frames (22.33 and 23.92 s)
                    lw9_ = cv2.GaussianBlur(cv2.dilate(hm9_, np.ones((7, 7), np.uint8)).astype(np.float32), (0, 0), 1.5)[..., None]; a8 = a8 * (1 - lw9_) + (a80_ if fq_ < 0.5 else ovc_(k0_ + 1)) * lw9_
    else: a8 = ovc_(int(np.clip(round(kf_), 0, nC - 1))) if ov.get("matte_fill") else np.ascontiguousarray(OVC[int(np.clip(round(kf_), 0, nC - 1))])
    sub = a8[..., :3].astype(np.float32); alpha = a8[..., 3].astype(np.float32) / 255.0
    mb9_ = cv2.GaussianBlur(sub.min(2), (0, 0), 1.2); hot = np.clip((mb9_ - ov.get("lamp_min", 246.0)) / 6.0, 0, 1)      # its own lamps stay as bright as they are
    if ov.get("lamp_max_px"):                                               # a lamp is a small spot. A large white patch is suit that its own shot lit to white: that is shaded like the rest of the suit
        nh, hl, hs, _ = cv2.connectedComponentsWithStats((hot > 0.3).astype(np.uint8), connectivity=8); pk9_ = np.zeros(nh); np.maximum.at(pk9_, hl.ravel(), mb9_.ravel())      # "lamp_core": and only a spot whose core reaches that level. With the ramp
        hot = hot * np.isin(hl, [c for c in range(1, nh) if hs[c, cv2.CC_STAT_AREA] <= ov["lamp_max_px"] and pk9_[c] > float(ov.get("lamp_core", 0.0))])      # from 246, the helmet's side lamp, its core 250 to 251 in his frames 42, 43 and 72 to 75 against 253 to 254, lost a third of its weight and was shaded like the suit for those frames: it blinked (22.33, 23.92 s)
    hy_, hx_ = np.mgrid[0:sub.shape[0], 0:sub.shape[1]].astype(np.float32)
    if ov.get("visor"):                                                     # its lamps sit on the helmet's rim, round the visor. A white spot anywhere else (a glove, a reflection in the visor) is not a lamp
        en_ = np.hypot((hx_ - ov["visor"]["at"][0]) / ov["visor"]["radius"][0], (hy_ - ov["visor"]["at"][1]) / ov["visor"]["radius"][1]); hot = hot * ((en_ > float(ov["visor"].get("lamps_from", 0.93))) & (en_ < ov["visor"].get("lamps_to", 1.75)) & ((hy_ - ov["visor"]["at"][1]) / ov["visor"]["radius"][1] < float(ov["visor"].get("lamps_below", 9.0))) | np.any([np.hypot(hx_ - float(q_[0]), hy_ - float(q_[1])) < float(q_[2]) for q_ in ov["visor"].get("lamps_at", [])] or [np.zeros_like(hx_, bool)], axis=0))      # "lamps_at" [[x, y, r], ...]: lamps of his own shot inside that band's inner edge (the helmet's side lamp sits at 0.94 of the visor's radius; left out, it was shaded like the suit and blinked with the suit's evening out, 22.33 and 23.92 s)      # (and not below the visor's lower edge: a white spot on his shoulder, his shot's own sunlit fabric, was kept unshaded as if it were a lamp)
    hot = np.maximum(hot, 1.5 * cv2.GaussianBlur(hot, (0, 0), 6.0)).clip(0, 1)[..., None]
    if ov.get("edge_in"): alpha = cv2.GaussianBlur(cv2.erode(alpha, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(ov["edge_in"]) + 1, 2 * int(ov["edge_in"]) + 1))), (0, 0), 0.8)      # the outermost pixels of the cut are part suit, part the black of its own shot: a thin dark line down its edges
    if ov.get("clarity"): sub = np.clip(sub + clarity(sub, ov["clarity"]), 0, 255)
    if ov.get("flatten"):                                                   # his own shot was lit hard from one side: here he is lit by what the ground in front of him sends back, which is broad. The shot's large-scale light is evened out (its folds and seams stay)
        fl = ov["flatten"]; lu_ = sub.mean(2); aw_ = (alpha > 0.5).astype(np.float32) * (1.0 - hot[..., 0] if hot.ndim == 3 else 1.0 - hot)
        lb_ = cv2.GaussianBlur(lu_ * aw_, (0, 0), float(fl.get("sigma", 40.0))) / np.maximum(cv2.GaussianBlur(aw_, (0, 0), float(fl.get("sigma", 40.0))), 1e-3); mu_ = float((lu_ * aw_).sum() / max(aw_.sum(), 1.0))
        gn_ = np.clip((mu_ / np.maximum(lb_, 1.0)) ** float(fl.get("amount", 0.6)), 1.0 / float(fl.get("max_gain", 2.5)), float(fl.get("max_gain", 2.5)))
        sub = sub * (gn_[..., None] * (1 - hot) + hot) if hot.ndim == 3 else sub * gn_[..., None]
    if ov.get("highlight_cap") and ov.get("visor"):                        # "highlight_cap" {ratio, sigma, from}: beyond the helmet ("from" visor radii out), nothing on the suit is lighter than "ratio" of the fabric round it (over "sigma" px,
        hc_ = ov["highlight_cap"]; sgc_ = float(hc_.get("sigma", 30.0)); luc_ = sub.mean(2); wc_ = ((alpha > 0.9) & ((hot[..., 0] if hot.ndim == 3 else hot) < 0.05)).astype(np.float32)      # its own lighter parts left out). His front gets only the broad light
        bc0_ = cv2.GaussianBlur(luc_ * wc_, (0, 0), sgc_) / np.maximum(cv2.GaussianBlur(wc_, (0, 0), sgc_), 1e-3); wc2_ = wc_ * (luc_ < 1.2 * bc0_)      # the plain sends back: a near-white patch on his right shoulder, lit by his own shot's light
        bsc_ = cv2.GaussianBlur(luc_ * wc2_, (0, 0), sgc_) / np.maximum(cv2.GaussianBlur(wc2_, (0, 0), sgc_), 1e-3)      # and raised by the evening out above, read 190 to 200 against the fabric's 62 to 83 and wore away in place as he turned (21.6 to 24.1 s)
        enc_ = np.hypot((hx_ - ov["visor"]["at"][0]) / ov["visor"]["radius"][0], (hy_ - ov["visor"]["at"][1]) / ov["visor"]["radius"][1]); znc_ = np.clip((enc_ - float(hc_.get("from", 1.3))) / 0.1, 0, 1) * (1.0 - np.clip((hot[..., 0] if hot.ndim == 3 else hot) * 3.0, 0, 1)) * (alpha > 0.5)
        if hc_.get("inpaint"):                                              # "inpaint" [ratio, px, x, y, rx, ry]: in that ellipse of his own shot, a solid patch (what survives 3 px taken off all round) over "ratio" of the
            ip9_ = hc_["inpaint"]; rt9_ = cv2.GaussianBlur(luc_, (0, 0), 1.5) / np.maximum(bsc_, 1.0)      # fabric round it is filled from the fabric round it (and "px" round it). His own shot's light left a glint on a smooth
            zi9_ = (((hx_ - float(ip9_[2])) / float(ip9_[4])) ** 2 + ((hy_ - float(ip9_[3])) / float(ip9_[5])) ** 2 < 1.0)      # patch by his right shoulder, clipped near white in his shot (224 against the fabric's 75): held to 1.1 times the
            mk9_ = ((rt9_ > float(ip9_[0])) & (znc_ > 0.5) & zi9_).astype(np.uint8)      # fabric round it, (all of it in the ellipse: kept to solid parts, its last thin sliver came back for 4 frames, 24.04 to 24.21 s)
            if mk9_.any():                                                  # it kept its flat inside and hard outline, 1.3 to 1.4 times the fabric beside it (22 to 24 s). It moves little in his shot (x 691 to 735,
                wf9_ = cv2.GaussianBlur(cv2.dilate(mk9_, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(ip9_[1]) + 1,) * 2)).astype(np.float32), (0, 0), 1.0)[..., None]      # y 591 to 637). Filled by
                hp9_ = (sub - cv2.GaussianBlur(sub, (0, 0), 2.0)) * (float(ip9_[6]) if len(ip9_) > 6 else 1.0); hp9_ = cv2.warpAffine(hp9_, np.float32([[1, 0, -float(ip9_[4])], [0, 1, 0]]), (sub.shape[1], sub.shape[0]), borderMode=cv2.BORDER_REFLECT)      # (with the fabric's weave
                if len(ip9_) > 8 and float(ip9_[8]) > 0:                    # a 9th number: the weave is scaled, frame by frame, to the fine detail of the fabric in a ring round the fill (up to that many times; the
                    hl9_ = (sub - cv2.GaussianBlur(sub, (0, 0), 2.0)).mean(2); rg9_ = (cv2.dilate(mk9_, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21))) > 0) & (cv2.dilate(mk9_, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))) == 0) & (znc_ > 0.5)      # fixed gain left it 0.69 to 0.72
                    if int(rg9_.sum()) > 50 and float((wf9_[..., 0] > 0.5).sum()) > 20:      # of the fabric's at 22.08 to 22.21 s, where the fabric it is taken from, 40 px to the side, is smoother)
                        sd9_ = float(np.std(hp9_.mean(2)[wf9_[..., 0] > 0.5])); hp9_ = hp9_ * float(np.clip(float(np.std(hl9_[rg9_])) / max(sd9_, 1e-3), 0.7, float(ip9_[8])))
                sub = (cv2.inpaint(np.clip(sub, 0, 255).astype(np.uint8), (wf9_[..., 0] > 0.02).astype(np.uint8), 5, cv2.INPAINT_TELEA).astype(np.float32) + hp9_) * wf9_ + sub * (1 - wf9_); luc_ = sub.mean(2)      # brightness alone, (from just beside it: filled smooth, it read as a soft grey blob, its fine detail 1.56 against the fabric's 3.37)
                                                                            # the suit's other light parts went too, and the chest panel's corner smeared
            if len(ip9_) > 7 and float(ip9_[7]) > 0:                        # an 8th number: and in the ellipse no single pixel stands more than that over the median of the 5 by 5 round it. The fabric's own sparkle
                md9_ = cv2.medianBlur(np.clip(luc_, 0, 255).astype(np.uint8), 5).astype(np.float32) * float(ip9_[7])      # (short white dashes 1 to 2 px wide, 107 to 127 against the suit's 70, 23.25 to 23.67 s) is too thin for
                sk9_ = np.where(zi9_ & (znc_ > 0.5) & (luc_ > md9_), md9_ / np.maximum(luc_, 1.0), 1.0).astype(np.float32); sub = sub * sk9_[..., None]; luc_ = luc_ * sk9_      # the patch test, which reads it blurred
        fc_ = 1.0 - (1.0 - np.clip(float(hc_.get("ratio", 1.2)) * bsc_ / np.maximum(cv2.GaussianBlur(luc_, (0, 0), 3.0), 1.0), 0, 1)) * znc_; sub = sub * fc_[..., None]      # (its fine texture kept)
    lit_ = np.array(ov.get("shade", [1.0, 1.0, 1.0]), np.float32)[::-1][None, None]
    if ov.get("shade_night"): lit_ = lit_ + (np.array(ov["shade_night"], np.float32)[::-1][None, None] - lit_) * (1.0 - float(np.clip(PLAINLIT[0], 0, 1)))      # "shade_night" (RGB): with the plain in shadow, his side turned to us is lit by the shaded plain and the Earth, whose light is the blue the plain shows; a grey suit there read as lit by another light
    if os.environ.get("DEBUG_LS"): print("astronaut t %.2f: lit plain %.2f, Sun shown %.2f" % (t, PLAINLIT[0], SUNVIS[0]), flush=True)
    if ov.get("fill_floor") is not None: lit_ = lit_ * (ov["fill_floor"] + (1.0 - ov["fill_floor"]) * PLAINLIT[0])
    if ov.get("relight"):                                                   # his own shot was lit from his left; here the Sun is behind him to the right, so the faces turned left are the darkest, not the brightest: a ramp across him takes that light back
        rl0_ = ov["relight"]; lit_ = lit_ * np.clip(rl0_[2] + (rl0_[3] - rl0_[2]) * (hx_ - rl0_[0]) / max(rl0_[1] - rl0_[0], 1.0), min(rl0_[2], rl0_[3]), max(rl0_[2], rl0_[3]))[..., None]      # its side turned to us is lit by the sunlit plain in front of it: as the ridge's shadow covers the plain, that light goes, down to what the Earth and the rock still send
    if ov.get("lamp_pool"):                                                 # its helmet lamps point where it looks: at its hands and chest. That part is lit by them; the rest of the side turned to us is lit only by what the ground near it sends back
        lp = ov["lamp_pool"]; pool_ = np.exp(-(((hx_ - lp["at"][0]) / lp["radius"][0]) ** 2 + ((hy_ - lp["at"][1]) / lp["radius"][1]) ** 2))[..., None]
        lit_ = lit_ + (np.array(lp.get("colour", [0.95, 0.97, 1.0]), np.float32)[::-1] * lp.get("level", 0.9) - lit_) * pool_
    if ov.get("visor"):                                                     # the visor mirrors the place its own shot was made in, which is not ours: it is held dark, and only the lamps in it stay
        vz = ov["visor"]; vm_ = np.clip(1.6 * (1 - ((hx_ - vz["at"][0]) / vz["radius"][0]) ** 2 - ((hy_ - vz["at"][1]) / vz["radius"][1]) ** 2), 0, 1)[..., None]
        if vz.get("reflect") is not None: lit_ = lit_ * (1 - vm_) + float(vz["reflect"]) * (0.5 + 0.5 * PLAINLIT[0]) * vm_      # a mirror is as bright as what it shows, not as the light on the suit: a gold visor gives back about a third of the ground and sky in front of him, dimmer as that ground goes into shadow (it is never a black hole)
        else: lit_ = lit_ * (1 - (1 - vz.get("level", 0.5)) * vm_)
    sub = sub * lit_ * (1 - hot) + sub * hot
    if ov.get("visor") and ov["visor"].get("mirror"):                      # the gold visor mirrors what is in front of him, behind the camera: sunlit ground (seen with the Sun behind it, regolith is at its brightest) below a curved horizon, black sky above. Gold gives back yellow and red best
        vz = ov["visor"]; mr_ = vz["mirror"]; nx_ = (hx_ - vz["at"][0]) / vz["radius"][0]; ny_ = (hy_ - vz["at"][1]) / vz["radius"][1]
        hz_ = float(mr_.get("horizon", 0.05)) + float(mr_.get("curve", 0.35)) * nx_ * nx_; gd_ = np.clip((ny_ - hz_) / float(mr_.get("soft", 0.08)), 0, 1)
        lv_ = float(mr_["level"]) * (float(mr_.get("floor", 0.4)) + (1.0 - float(mr_.get("floor", 0.4))) * float(np.clip(PLAINLIT[0], 0, 1)))
        bd2_ = np.clip(1.0 - (ny_ - hz_) / float(mr_.get("band", 0.12)), 0, 1) * gd_; lv_ = lv_ + (float(mr_["level"]) - lv_) * bd2_      # (the ground far off, beyond the ridge's shadow, is still sunlit: a thin bright band just under the horizon)
        vl_ = sub.mean(2); dt_ = np.clip(vl_ / np.maximum(cv2.GaussianBlur(vl_, (0, 0), 6.0), 1.0), 0.6, 1.5) ** float(mr_.get("detail", 0.5))      # (the shot's own reflection kept as texture on it)
        syn_ = (gd_ * lv_ * dt_ + (1 - gd_) * float(mr_.get("sky", 8.0)) * dt_ ** float(mr_.get("sky_detail", 0.0)))[..., None] * np.array(mr_.get("gold", [1.0, 0.82, 0.5]), np.float32)[::-1][None, None]
        if mr_.get("sky_floor") and spec.get("sky_floor"):                  # (the veiling glare that keeps the sky off black lies over the visor as over everything in the frame: its sky half is no darker than the sky round him, lighter toward its horizon, with the shot's own reflection as texture)
            sfl2_ = np.array(spec["sky_floor"], np.float32) * (float(spec.get("sky_floor_night", 1.0)) + (1.0 - float(spec.get("sky_floor_night", 1.0))) * float(np.clip(PLAINLIT[0], 0, 1)))
            hg_ = np.clip(1.0 - (hz_ - ny_) / 0.8, 0, 1); syn_ = syn_ + ((1 - gd_) * float(mr_["sky_floor"]) * (1.0 + 0.3 * hg_) * dt_ ** float(mr_.get("sky_detail", 0.0)))[..., None] * sfl2_[None, None]
        vw_ = np.clip((1.03 - np.sqrt(nx_ * nx_ + ny_ * ny_)) / 0.06, 0, 1)[..., None] * (1 - hot); sub = sub * (1 - vw_) + syn_ * vw_      # (to near its rim: the shot's own visor showed at its edge as stray highlights)
    at = np.array(ov["at"], float); dxy = np.array([float(vp[i, 0] - vp[r, 0]), float(vp[i, 1] - vp[r, 1])]); mask = None
    if ROCK:
        Mr = rockM(i); tie = ov["rock"].get("tie", 0.8); dxy = tie * (Mr @ [at[0], at[1], 1.0] - at) + (1 - tie) * dxy      # it stands a little beyond the rock: as the camera rises or sinks it shifts nearly as much as the rock does
        mask = rock_mask(i, xw, yw, -float(ov["rock"].get("lower", 0.0)), 0.0, (1920, OW))
        if ov["rock"].get("outline"):                                      # the traced line is a few straight pieces; the rock's real top is not. Its outline is taken from the source frame itself: the rock is the dark that reaches the bottom of the picture,
            ol = ov["rock"]["outline"]; xa_, ya_ = int(math.floor(xw)), int(max(math.floor(yw) + 1000, 0)); g_ = cv2.GaussianBlur(cv2.cvtColor(src(i, ya_, H, max(xa_, 0), min(xa_ + OW + 2, W)), cv2.COLOR_BGR2GRAY), (0, 0), 1.5)      # and the part of its sunlit rim next to that dark (the rim and the sunlit plain behind it are equally bright, so the rest of the rim cannot be told from the plain)
            nk, kl, ks, _ = cv2.connectedComponentsWithStats((g_ < ol.get("dark", 60.0)).astype(np.uint8), connectivity=4); ids_ = np.unique(kl[-1]); dk = np.isin(kl, [c for c in ids_ if c != 0 and ks[c, cv2.CC_STAT_AREA] > 4000]).astype(np.uint8)
            dk = cv2.dilate(dk, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 2 * int(ol.get("rim", 12)) + 1)) if ol.get("round") else np.ones((2 * int(ol.get("rim", 12)) + 1, 5), np.uint8)).astype(np.float32)      # ("round": a rectangle drew the outline in steps); mask = np.maximum(mask, cv2.warpAffine(dk, np.float32([[1, 0, max(xa_, 0) - xw], [0, 1, ya_ - yw]]), (OW, 1920), flags=cv2.INTER_LINEAR, borderValue=0))
    z_ = ov.get("scale", 1.0); ax_, ay_ = ov["anchor"]; M = np.float32([[z_, 0, at[0] + dxy[0] - xw - z_ * ax_], [0, z_, at[1] + dxy[1] - yw - z_ * ay_]])
    acut_ = alpha; alpha = cv2.warpAffine(alpha, M, (OW, 1920), flags=cv2.INTER_LINEAR, borderValue=0)      # a cut made at the size it is shown (astro_4k.py, "scale": 1.0) is only placed, to a fraction of a pixel, not scaled again
    if alpha.max() < 0.01:                                                  # not in the window yet; but his shadow on the rock in front of him can be (it fell over the rock in one frame at 19.25 s, when his first pixel came in)
        if not (ov.get("cast_shadow") and SUNPOS[0] is not None and SUNVIS[0] > 0.01): return fr
        Mw0_ = M.copy(); Mw0_[0, 2] += 700
        if cv2.warpAffine(acut_, Mw0_, (OW + 1400, 1920), flags=cv2.INTER_NEAREST, borderValue=0).max() < 0.01: return fr
    sub = cv2.warpAffine(sub, M, (OW, 1920), flags=cv2.INTER_CUBIC if abs(z_ - 1.0) < 1e-6 else cv2.INTER_LINEAR, borderValue=0); foc = float(np.interp(t, [p_[0] for p_ in ov["defocus"]], [p_[1] for p_ in ov["defocus"]])) if ov.get("defocus") else 0.0
    if foc > 0.3: fr = cv2.GaussianBlur(fr, (0, 0), foc)
    if ov.get("sun_rim"):                                                   # the Sun is behind it and in view: the edges turned to the Sun catch it. A thin bright line along them, and a wider, weaker light that wraps a little way round, as it does on anything round
        sr = ov["sun_rim"]; sdx, sdy = sr.get("dir", [0.13, -0.99]) if sr.get("dir") != "sun" else [0.0, -1.0]
        if sr.get("dir") == "sun" and SUNPOS[0] is not None:               # the edges lit are those turned toward where the Sun is in the picture, seen from his head
            hx0_, hy0_ = at[0] + dxy[0] - xw, at[1] + dxy[1] - yw; vx0_, vy0_ = SUNPOS[0][0] - xw - hx0_, SUNPOS[0][1] - yw - hy0_; nv0_ = math.hypot(vx0_, vy0_) + 1e-6; sdx, sdy = vx0_ / nv0_, vy0_ / nv0_
        aro_ = cv2.morphologyEx(alpha, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(sr.get("fill_px", 0)) * 2 + 1,) * 2)) if sr.get("fill_px") else alpha      # (his outer outline only: gaps inside the cut, between an arm and the body, took the rim too and showed as a light patch on his shoulder)
        if True: ed = lambda d_: np.clip(aro_ - cv2.warpAffine(aro_, np.float32([[1, 0, -d_ * sdx], [0, 1, -d_ * sdy]]), (OW, 1920), borderMode=cv2.BORDER_REPLICATE), 0, 1)      # (replicated at the picture's edge: where the frame cuts the figure there is no silhouette to light)
        gate = float(np.clip((t - sr.get("from_t", -1.0)) / 0.5, 0, 1)) * (SUNVIS[0] ** 0.45 if spec.get("sun_height") else 1.0)      # (as much rim as there is Sun above the crest, on the picture's levels)
        rim_ = (cv2.GaussianBlur(ed(sr.get("width", 3.0)), (0, 0), 0.9) * sr.get("level", 0.85) + cv2.GaussianBlur(ed(sr.get("wrap_px", 26.0)), (0, 0), 9.0) * sr.get("wrap", 0.15)) * alpha * gate
        own_ = np.clip(cv2.GaussianBlur(sub.max(2), (0, 0), 3.0) / np.maximum(cv2.GaussianBlur(alpha, (0, 0), 3.0), 0.05) / (255.0 * max(float(np.mean(ov.get("shade", [1.0]))), 0.05)), 0.15, 1.0)      # white cloth catches the Sun brightly, dark glass and black fittings hardly
        sub = sub + (rim_ * own_)[..., None] * np.array(sr.get("colour", [250.0, 246.0, 238.0]), np.float32)[::-1]
    if ov.get("soft_white"):                                                # "soft_white" [knee]: what the shading and the Sun's rim take over white is rolled off toward it (each pixel's colours kept in proportion), not cut flat:
        kn9_ = float(ov["soft_white"]); mx9_ = sub.max(2, keepdims=True); sub = np.where(mx9_ > kn9_, sub * (kn9_ + (255.0 - kn9_) * np.tanh((mx9_ - kn9_) / (255.0 - kn9_))) / np.maximum(mx9_, 1e-3), sub)      # the helmet's top read flat 253 to 255 over 520 px at 20.6 to 21 s
    if ov.get("cast_shadow") and mask is not None and SUNPOS[0] is not None and SUNVIS[0] > 0.01:      # its shadow on the rock top in front of it. A point there is in it when the line from the point toward the Sun meets the figure; on the picture that line runs
        cs_ = ov["cast_shadow"]; sx_, sy_ = SUNPOS[0][0] - xw, SUNPOS[0][1] - yw; sh_ = np.zeros_like(alpha)      # from the point to the Sun's place, and it reaches the figure's depth a part "w" of the way (the figure stands a step or two beyond the rock top: w from about a fifth to a half)
        MG_ = 700; Mw_ = M.copy(); Mw_[0, 2] += MG_; aw_ = cv2.warpAffine(acut_, Mw_, (OW + 2 * MG_, 1920), flags=cv2.INTER_LINEAR, borderValue=0)      # (his whole outline, beyond the frame's edges too: with the window's part and its edge column copied outward, a false shadow wiped over the rock as he came into frame)
        for w_ in np.linspace(cs_["w"][0], cs_["w"][1], 8): sh_ = np.maximum(sh_, cv2.warpAffine(aw_, np.float32([[1 - w_, 0, w_ * sx_ + MG_], [0, 1 - w_, w_ * sy_]]), (OW, 1920), flags=cv2.INTER_LINEAR + cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_CONSTANT, borderValue=0))      # (where the frame cuts him, he goes on past its edge: replicated, so the rock top there is not left lit)
        dk_ = ((cv2.GaussianBlur(fr.mean(2), (0, 0), 1.5) < cs_.get("lit_from", 45.0)) * (mask > 0.5)).astype(np.float32); dkb_ = cv2.GaussianBlur(dk_, (0, 0), 16.0)      # only the rock's sunlit facets lose light (its face turned to us has none to lose): in the shadow
        tg_ = cv2.GaussianBlur(fr * dk_[..., None], (0, 0), 16.0) / np.maximum(dkb_, 1e-3)[..., None]; tg_ = np.where((dkb_ > 0.05)[..., None], tg_, fr * 0.15)
        if cs_.get("reach_px"): sh_ = cv2.dilate(sh_, np.ones((2 * int(cs_["reach_px"]) + 1, 1), np.uint8))      # (it reaches the rock's far edge in front of him: a sunlit sliver left there read as a seam under his cut)
        if cs_.get("textured") and SHF[0] is not None and TEXF[1] is not None and ROCK:      # in his shadow the rock top still has its relief, and the light the sunlit rock and plain round it send (never under the level of the rock's shaded face)
            Mi_ = cv2.invertAffineTransform(rockM(i).astype(np.float64)); yyw_, xxw_ = np.mgrid[0:1920, 0:OW].astype(np.float32); Xk_ = xxw_ + xw; Yk_ = yyw_ + yw
            trk_ = cv2.remap(TEXF[1], (Mi_[0, 0] * Xk_ + Mi_[0, 1] * Yk_ + Mi_[0, 2] + 200.0).astype(np.float32), (Mi_[1, 0] * Xk_ + Mi_[1, 1] * Yk_ + Mi_[1, 2] + 200.0).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            lv_, tn2_ = SHF[0]; tgl_ = np.maximum(tg_.mean(2, keepdims=True), 1.0); tg_ = tg_ * np.maximum(1.0, lv_ * float(cs_.get("floor", 1.0)) / tgl_) * np.clip(1.0 + float(SHADEF.get("amount", 0.28)) * trk_, float(SHADEF.get("trough", 0.55)), 2.0)[..., None]      # they take the level of the shaded rock round them (darkened by a factor, their dark rims stayed as outlines)
        if cs_.get("tint_fill") and SHADEF:                                 # "tint_fill": in his shadow the rock top takes the colour of the light on the shaded ground round it (the shade fill's tint: the Earth-lit plain's at night), not NASA's shaded rock's olive grey, which read green against the blue plain at 21.5 to 25 s
            pl3_ = float(np.clip(PLAINLIT[0], 0, 1)); td3_ = np.array(SHADEF.get("day_tint", [1.05, 1.0, 0.95]), np.float32); tn3_ = (K / max(float(np.mean(K)), 1e-6)).astype(np.float32)
            if SHADEF.get("night_tint"): tn3_ = np.array(SHADEF["night_tint"], np.float32)[::-1]; tn3_ = tn3_ / float(np.mean(tn3_))
            tg_ = tg_.mean(2, keepdims=True) * (td3_ * pl3_ + tn3_ * (1 - pl3_))[None, None]
        if cs_.get("focus_px"): tg_ = cv2.GaussianBlur(tg_, (0, 0), 0.5 * float(cs_["focus_px"]))      # (the rock is out of focus: its texture in his shadow is as soft as the rest of it)
        mks_ = cv2.GaussianBlur(mask, (0, 0), float(cs_["focus_px"])) if cs_.get("focus_px") else mask      # (and the shadow's edge along the rock's outline is as soft as the rock's own edge in the source, not a hard cut inside it)
        if cs_.get("edge_full"): mks_ = cv2.GaussianBlur(cv2.dilate((mask > 0.5).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(cs_["edge_full"]) + 1,) * 2)).astype(np.float32), (0, 0), 0.5 * float(cs_.get("focus_px", 2.0)))      # "edge_full": the shadow is whole out to the rock's outline, its softness outside it. Blurred inside the outline it was half strength at the rim, which stayed lit under him (81 to 93 against 103 to 106 in the open)
        if cs_.get("rim_px"):                                               # "rim_px" [px, level]: the rock's sunlit rim, a lit line along its left slope 5 to 8 px outside the traced outline, is rock: the shadow grows into it through pixels brighter than "level"
            rg_ = (mask > 0.5).astype(np.uint8); lf_ = cv2.GaussianBlur(fr.mean(2), (0, 0), 0.8); ex_ = 1.0 - (cv2.dilate(rg_, np.ones((25, 25), np.uint8)) > 0).astype(np.float32)      # and than 1.35 times the plain just beyond it, up to "px" out. Under his arm it stayed lit (80 to 120) while the rock beside it was in his shadow; the plain
            pl4_ = cv2.GaussianBlur(lf_ * ex_, (0, 0), 10.0) / np.maximum(cv2.GaussianBlur(ex_, (0, 0), 10.0), 1e-3); lt_ = ((lf_ > float(cs_["rim_px"][1])) & (lf_ > 1.35 * pl4_)).astype(np.uint8)      # beyond, darker and farther off, is left out (where it is sunlit it is as bright as the rim, and nothing grows)
            for _ in range(int(cs_["rim_px"][0])): rg_ = np.maximum(rg_, cv2.dilate(rg_, np.ones((3, 3), np.uint8)) * lt_)
            mks_ = np.maximum(mks_, cv2.GaussianBlur(rg_.astype(np.float32), (0, 0), 0.8))
        if cs_.get("rock_weight") and RKW9[0] is not None:                 # "rock_weight": his shadow falls on all that the frame counts as rock (its left face and the lit ridge beside it, "face_extend", too), not only inside the traced outline.
            rw9_, c09_, y09_ = RKW9[0]; mks_ = np.maximum(mks_, cv2.warpAffine(np.ascontiguousarray(rw9_, np.float32), np.float32([[1, 0, c09_ - xw], [0, 1, y09_ - yw]]), (OW, 1920), flags=cv2.INTER_LINEAR, borderValue=0))      # The ridge's dim edge just outside it stayed lit as a pale line, 46 to 52 against 25 to 41, that never dimmed with the Sun (22 to 25 s)
        sw2_ = (cs_["level"] * cv2.GaussianBlur(sh_, (0, 0), cs_.get("soft", 2.5)) * mks_)[..., None]; fr = fr + (np.minimum(fr, tg_) - fr) * sw2_
        if cs_.get("reach_px"):                                             # the rock's far edge right under him is in his shadow too: its sunlit rim showed as a bright line along the cut
            rb_ = (cv2.dilate((mask > 0.5).astype(np.uint8), np.ones((2 * int(cs_["reach_px"]) + 3, 1), np.uint8)).astype(np.float32) - (mask > 0.5)) * np.clip(alpha * 2.0, 0, 1)
            fr = fr + (np.minimum(fr, tg_) - fr) * cv2.GaussianBlur(rb_, (0, 0), 0.8)[..., None]      # (in his shadow there is no direct light at any height of the Sun: it does not weaken as the Sun sets)
    if mask is not None:
        edge_ = cv2.GaussianBlur(mask, (0, 0), max(1.4, foc)); sub = sub * (1 - ov["rock"].get("contact", 0.3) * cv2.GaussianBlur(mask, (0, 0), 10.0))[..., None]      # where it meets the rock it is a little darker: the rock stands between it and some of its light
        if ov["rock"].get("spill", 0) > 0 or ov["rock"].get("shadow", 0) > 0:
            top_ = mask * (1 - cv2.warpAffine(mask, np.float32([[1, 0, 0], [0, 1, ov["rock"].get("spill_px", 90)]]), (OW, 1920))); cxs = at[0] + dxy[0] - xw + ov["rock"].get("shadow_dx", 0.0); fall = np.exp(-((np.arange(OW, dtype=np.float32) - cxs) / ov["rock"].get("spill_width", 330.0)) ** 2)[None]
            if ov["rock"].get("spill", 0) > 0: fr = fr * (1 + ov["rock"]["spill"] * cv2.GaussianBlur(top_ * fall, (0, 0), 14.0))[..., None]      # lamp light that falls on the figure also falls on the top of the rock in front of it
            if ov["rock"].get("shadow", 0) > 0: fr = fr * (1 - ov["rock"]["shadow"] * np.clip(cv2.GaussianBlur(top_ * fall, (0, 0), 22.0) * 1.6, 0, 1))[..., None]      # with the Sun behind it, its shadow falls toward us, onto the top of the rock: soft, because the rock top is uneven and seen edge-on
        alpha = alpha * (1 - edge_)
    OVALPHA[0] = alpha; return fr * (1 - alpha[..., None]) + sub * alpha[..., None]
def stand_in_front(fr, t, xw):
    """a foreground shot whose sky is black, stood in front of the view: its sky is cut away, the view behind is thrown a little out of focus as a lens focused near would,
    and the subject is lit as the view says it must be: the Sun is behind it, so it is dark, with a thin rim of sunlight along the edges turned to the Sun. Its own lamps stay lit."""
    global OV
    ov = spec["overlay"]
    if OV is None:
        raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", os.path.join(os.environ.get("OVERLAY_DIR", HERE), ov["clip"]), "-vf", "select=gte(n\\,%d)" % ov.get("from", 0), "-vsync", "0", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True).stdout; OV = np.frombuffer(raw, np.uint8).reshape(-1, 1920, OW, 3)
    k = int(np.clip(round((t - ov["from_t"]) * FPS), 0, len(OV) - 1)); a8 = OV[k]; g = cv2.GaussianBlur(cv2.cvtColor(a8, cv2.COLOR_BGR2GRAY), (0, 0), 1.0)
    def reach(mask, right=False):
        nb, lab, st, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=4); ids = np.unique(np.concatenate([lab[0], lab[:, 0]] + ([lab[:, -1]] if right else []))); return np.isin(lab, [c for c in ids if c != 0 and st[c, cv2.CC_STAT_AREA] > 400])
    sky_ = reach(g < ov.get("sky", 16), True); wide = g < ov.get("key", 50); R_ = ov.get("open", 15)      # the black sky itself; and the glow the subject's bright edges throw into it: dim, and reached from the top or the left without squeezing through anything narrow
    core_ = reach(cv2.erode(wide.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * R_ + 1, 2 * R_ + 1))) > 0); back = sky_ | ((cv2.dilate(core_.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * R_ + 3, 2 * R_ + 3))) > 0) & wide)      # dark inside the subject (a visor, its shaded side) stays
    back = cv2.medianBlur(back.astype(np.uint8), 11) > 0                  # the outline is the subject's, not the glow's ragged rim
    solid = (~back).astype(np.uint8); ns, sl, ss, _ = cv2.connectedComponentsWithStats(solid, connectivity=8); solid = np.isin(sl, [c for c in range(1, ns) if ss[c, cv2.CC_STAT_AREA] >= 500]).astype(np.float32)      # its stars go with its sky
    if ov.get("ground_left"):                                               # the ground of its own shot, to the left of the subject, goes too: on every row the subject starts where the picture first turns suit-white
        run = cv2.erode((g > ov["ground_left"]).astype(np.uint8), np.ones((1, 13), np.uint8)); first = np.where(run.any(1), run.argmax(1), 0).astype(np.float32)
        first = cv2.blur(cv2.medianBlur(np.clip(first, 0, 255).astype(np.uint8)[:, None], 61).astype(np.float32), (1, 25))[:, 0] - 8.0; solid = solid * (np.arange(OW, dtype=np.float32)[None] >= first[:, None])
    alpha = cv2.GaussianBlur(cv2.erode(solid, EL7), (0, 0), 1.3)
    sub = a8.astype(np.float32); hot = np.clip((cv2.GaussianBlur(sub.min(2), (0, 0), 1.2) - ov.get("lamp_min", 246.0)) / 6.0, 0, 1)      # only its lamps are this white
    hot = np.maximum(hot, 0.5 * cv2.GaussianBlur(hot, (0, 0), 7.0) * 3.0).clip(0, 1)[..., None]; dim = np.array(ov.get("shade", [0.2, 0.21, 0.26]), np.float32)[::-1]
    sub = (sub / 255.0) ** ov.get("gamma", 1.15) * 255.0 * dim * (1 - hot) + sub * hot
    sunx, suny = ov.get("sun_dir", [0.8, -0.6]); e1 = np.clip(alpha - cv2.warpAffine(alpha, np.float32([[1, 0, -7 * sunx], [0, 1, -7 * suny]]), (OW, 1920)), 0, 1)      # the edge turned to the Sun
    e1[:, -14:] = 0; e1[-14:] = 0; rim_ = cv2.GaussianBlur(e1, (0, 0), 2.0) * alpha * ov.get("rim", 1.0); sub = sub + rim_[..., None] * np.array([225, 240, 250], np.float32)
    z_ = ov.get("scale", 1.0); M = np.float32([[z_, 0, ov["at_x"] - xw], [0, z_, ov.get("at_y", 0)]])                                # it stands at one place in the wide picture: the camera's own turn brings it into frame
    sub = cv2.warpAffine(sub, M, (OW, 1920), flags=cv2.INTER_AREA if z_ < 1 else cv2.INTER_LINEAR, borderValue=0); alpha = cv2.warpAffine(alpha, M, (OW, 1920), flags=cv2.INTER_AREA if z_ < 1 else cv2.INTER_LINEAR, borderValue=0)[..., None]
    foc = float(np.interp(t, [p_[0] for p_ in ov["defocus"]], [p_[1] for p_ in ov["defocus"]]))
    if foc > 0.3: fr = cv2.GaussianBlur(fr, (0, 0), foc)
    out_ = fr * (1 - alpha) + sub * alpha
    if ov.get("veil", 0) > 0: out_ = out_ + (0.7 * blur_big(fr, 70.0) + 0.3 * blur_big(fr, 320.0)) * alpha * ov["veil"]      # glare happens in the lens, so the bright view behind lifts the dark figure in front of it a little, most where the view is brightest
    return out_
def edge_halo_fix(fr, ins_, bd_, rf_, eh_, t):
    """overlay.rock.edge_halo: the plain within the band round the rock's outline brought to the level of the plain beyond it, bin by bin of distance (see the call)"""
    bp_, gp_ = int(eh_[0]), int(eh_[1])
    lu_ = fr.mean(2); rb_ = cv2.GaussianBlur(rf_, (0, 0), float(gp_)); rl_ = cv2.GaussianBlur(lu_ * rf_, (0, 0), float(gp_)) / np.maximum(rb_, 1e-3); ref_ = lu_
    if len(eh_) > 4:                                                # [5th] "along" px: each pixel is judged by the band's level at its own distance from the rock, read along the outline over that many px, and scaled by
        dt_ = cv2.distanceTransform((ins_ == 0).astype(np.uint8), cv2.DIST_L2, 3); ref_ = lu_.copy(); sa_ = float(eh_[4])      # that level against the plain beyond. Held pixel by pixel to the plain's level, the band lost the top of its texture
        for k_ in range(1, bp_ + 2):                                # (0.7 times the plain's fine detail, 23 to 25 s), and the pixels the rock's outline partly covers, lit by its ridge, were left by the guard (+5, 24.96 s)
            mk_ = (bd_ > 0) & (dt_ > k_ - 1) & (dt_ <= k_)
            if mk_.any(): mkf_ = mk_.astype(np.float32); ref_[mk_] = (cv2.GaussianBlur(lu_ * mkf_, (0, 0), sa_) / np.maximum(cv2.GaussianBlur(mkf_, (0, 0), sa_), 1e-3))[mk_]
        bo_ = ((bd_ > 0) & (dt_ >= 4)).astype(np.float32); sbo_ = cv2.GaussianBlur(bo_, (0, 0), 6.0); lo9_ = cv2.GaussianBlur(lu_ * bo_, (0, 0), 6.0) / np.maximum(sbo_, 1e-3)      # the guard reads the band 4 px out and beyond: a sunlit slope is
        gd_ = np.where(sbo_ > 0.05, lo9_, ref_)                     # bright across the band, the rock's lit ridge spills only into its first pixels (and there switched it off: +5 along the rock's top, 24.96 s)
    else: gd_ = lu_
    rg_ = ((cv2.dilate((bd_ > 0).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0) & (ins_ > 0)).astype(np.float32) if len(eh_) > 5 else 0.0 + 0.0
    if len(eh_) > 5 and OVALPHA[0] is not None: rg_ = rg_ * (cv2.dilate((OVALPHA[0] > (float(eh_[8]) if len(eh_) > 8 else 0.02)).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))) == 0)      # (not on the astronaut)      # (with the outline at the edge one sees, the band's weight runs 2 px into it: blurred at the outline it was 0.75 and 0.45 on the fringe's last 2 px;
    bw_ = cv2.GaussianBlur(np.maximum(bd_, rg_), (0, 0), 0.8) * np.clip(rb_ / 0.05, 0, 1) * float(np.clip((t - float(eh_[3])) / 0.5 + 0.5, 0, 1)) * np.clip((1.35 - gd_ / np.maximum(rl_, 1.0)) / 0.1, 0, 1)      # (only a fringe: what is far brighter than the plain beyond, a sunlit slope by the rock, is left alone; and only once the plain is in shadow:
    fq_ = np.minimum(1.0, rl_ * (1.0 + float(eh_[2])) / np.maximum(ref_, 1.0))
    if len(eh_) > 7 and eh_[7]:                                         # [8th] "by_colour": each colour brought to the plain's own beyond, bin by bin as above. Brought down as a whole, the band kept its
        fq_ = np.ones(fr.shape, np.float32)                                 # greyer colour: blue level with the plain, green and red 3 to 5 over it (24 s), still +3 lighter to the eye
        for c_ in range(3):
            lc_ = fr[..., c_].astype(np.float32); rlc_ = cv2.GaussianBlur(lc_ * rf_, (0, 0), float(gp_)) / np.maximum(rb_, 1e-3); rfc_ = lc_.copy()
            for k_ in range(1, bp_ + 2):
                mk_ = (bd_ > 0) & (dt_ > k_ - 1) & (dt_ <= k_)
                if mk_.any(): mkf_ = mk_.astype(np.float32); rfc_[mk_] = (cv2.GaussianBlur(lc_ * mkf_, (0, 0), sa_) / np.maximum(cv2.GaussianBlur(mkf_, (0, 0), sa_), 1e-3))[mk_]
            fq_[..., c_] = np.minimum(1.0, rlc_ * (1.0 + float(eh_[2])) / np.maximum(rfc_, 1.0))
        return fr * (1.0 + (fq_ - 1.0) * bw_[..., None])      # by day, with the plain beside the rock lit and textured, it took the light off a band along the rock's top, 0 to 1 s)
    return fr * (1.0 + (fq_ - 1.0) * bw_)[..., None]

def finish(fr, rng_):
    """one lens and one film for everything in the frame: a trace of softness, fall-off toward the corners, and grain"""
    global VIG
    fp = spec.get("finish")
    if not fp: return np.clip(np.round(fr), 0, 255).astype(np.uint8)
    if VIG is None: yv, xv = np.mgrid[0:1920, 0:OW].astype(np.float32); VIG = (1 - fp.get("vignette", 0.1) * (np.hypot((xv - OW / 2) / (OW / 2), (yv - 960) / 960) / 1.414) ** 2.6)[..., None]
    if fp.get("soften", 0) > 0: fr = cv2.GaussianBlur(fr, (0, 0), fp["soften"])
    if fp.get("halation", 0) > 0:
        hc_ = np.array([0.22, 0.42, 1.0], np.float32); hv_ = (blur_big(np.clip(fr.max(2) - 185.0, 0, None), 10.0) * fp["halation"])[..., None]
        if isinstance(SUNHAL[0], np.ndarray): hn_ = SUNHAL[0][..., None]; fr = fr + hv_ * (hc_ * (1.0 - hn_) + float(hc_ @ np.array([0.114, 0.587, 0.299], np.float32)) * hn_)      # "halation_neutral" [px, fade] (sky_clean): round the Sun the film's glow is as neutral as the lens's (red 1.2 to 1.9 over green 42 to 54 px out at 22 s; on the crest it sets behind, magenta with the sky's blue, 23.5 to 24.96 s)
        else: fr = fr + hv_ * hc_      # film: a strong light spreads a faint red glow round itself inside the film
    if fp.get("sharpen", 0) > 0:
        fr0_ = fr; sh9_ = (fr - cv2.GaussianBlur(fr, (0, 0), 1.1)) * fp["sharpen"]
        if fp.get("sharpen_limit"):
            lm9_ = float(fp["sharpen_limit"]) * np.tanh(sh9_ / float(fp["sharpen_limit"]))
            if fp.get("sharpen_near"): lm9_ = sh9_ + (lm9_ - sh9_) * near_edge(fr @ np.array([0.114, 0.587, 0.299], np.float32), fp["sharpen_near"], float(fp["sharpen_near"][2]))[..., None]      # ("sharpen_near" [from, full, px]: the limit only near a hard edge; the open ground's grain is sharpened as before)
            sh9_ = lm9_      # "sharpen_limit" (levels): fine detail is drawn firmer by up to this; at a hard edge (a mast's panel on the sunlit plain) it drew a light line 1 px wide, 10 levels over the plain
        fr = fr + sh9_      # and fine edges are drawn a little more firmly
        if fp.get("halo_floor"): fr = np.maximum(fr, cv2.erode(fr0_, np.ones((3, 3), np.uint8)) * float(fp["halo_floor"]))      # (but not into a dark halo: no pixel goes more than this far under the darkest of its neighbours)
    if EHS[0] is not None: fr = edge_halo_fix(fr, *EHS[0])                 # (overlay.rock.edge_halo "after_sharpen")
    fr = fr * VIG
    if fp.get("black_floor"): bf_ = float(fp["black_floor"]); lmn_ = fr.mean(2, keepdims=True); fr = fr + np.clip(bf_ - lmn_, 0, None)      # nothing in the picture is pitch black: the deepest darks are lifted to a floor, keeping what detail they have
    if fp.get("edge_floor"):                                                # "edge_floor" [bright, reach, share]: dark pixels within reach of a bright one are kept at share of its level. The final encode cuts the dark beside a thin bright line
        ef_ = fp["edge_floor"]; lm_ = fr.mean(2); lx_ = cv2.dilate(lm_, np.ones((2 * int(ef_[1]) + 1,) * 2, np.uint8)); fl_ = np.where(lx_ >= float(ef_[0]), lx_ * float(ef_[2]), 0.0).astype(np.float32)
        if fp.get("edge_floor_soft"): fl_ = edge_floor_soft_(lm_, ef_, float(fp["edge_floor_soft"]))      # "edge_floor_soft" (px): the floor falls off past 1 px from the bright pixel (a Gaussian of that width), round: taken over a square at one level, a bright star sat in a hard 5 by 5 px box at a seventh of its peak      # (the crest's lit rim at 215 beside sky at 20) down by 14 levels or more,
        fr = fr * np.minimum(np.maximum(fl_ / np.maximum(lm_, 1.0), 1.0), 3.0)[..., None]; fr = fr + np.clip(fl_ - fr.mean(2), 0, None)[..., None]      # to 6 and under: a 1 px black line. Held at a seventh of the light beside it, it is a faint glow, as a lens gives
    lum_ = fr.mean(2, keepdims=True); gr = rng_.normal(0, 1.0, (1920, OW, 1)).astype(np.float32)      # grain: mostly brightness, a little colour, a little stronger in the dark
    fr = fr + gr * fp.get("grain", 1.8) * (1.15 - 0.55 * lum_ / 255.0) + rng_.normal(0, 1.0, (1920, OW, 3)).astype(np.float32) * fp.get("grain", 1.8) * 0.28
    if fp.get("chroma_dither"):                                             # "chroma_dither" (in the video's colour steps): the colour grain is also given at the video's own colour resolution (2 by 2 px), so a slow change of tint
        cd9_ = cv2.resize(rng_.normal(0, float(fp["chroma_dither"]), (960, OW // 2, 2)).astype(np.float32), (OW, 1920), interpolation=cv2.INTER_NEAREST); db9_, dr9_ = cd9_[..., 0] * 2.02, cd9_[..., 1] * 1.60      # dithers across them: round the Sun the glow's
        fr = fr + np.stack([db9_, -(0.114 * db9_ + 0.299 * dr9_) / 0.587, dr9_], -1)      # tint went to the sky's in two flat steps (0 to 126 px, then -3.7, then -7.2), the video's colour steps of about 2 levels. Brightness is unchanged
    if SUNOUT[0] is not None:                                              # "core_white" (sky_clean): the Sun's core is as white as the picture goes, whatever the lens and film did round it. A sensor is filled there many times over;
        wc_ = SUNOUT[0] * np.clip((fr.mean(2) - 215.0) / 20.0, 0, 1); fr = fr + (255.0 - fr) * wc_[..., None]
    if isinstance(SUNNEU[0], np.ndarray):                                # "disc_neutral" (sky_clean): out to its edge the disc is as neutral as its core. The film's red glow left a faint pink ring at its edge (red 5 to 6 over green and blue, 26 to 28 px out)
        mx_ = fr.max(2, keepdims=True); wn_ = SUNNEU[0] * np.clip((mx_[..., 0] - 200.0) / 20.0, 0, 1); fr = fr + (mx_ - fr) * wn_[..., None]
    if isinstance(SUNGLW[0], np.ndarray):                                # "glow_neutral" [px, from level] (sky_clean): the glow round the disc, out to that many px past its edge and where it is brighter than "from", as neutral
        gl9_ = float(spec["sky_clean"]["glow_neutral"][1]); mx_ = fr.max(2); wg_ = SUNGLW[0] * np.clip((mx_ - gl9_) / 30.0, 0, 1); fr = fr + (fr.mean(2, keepdims=True) - fr) * wg_[..., None]      # as the lens spreads white sunlight: the film's red glow
        # and the encode's blue lift round 200 left it pink, red 3 to 5 over blue 27 to 31 px out (22 s), green lowest 31 to 40 px out (0 s)      # the fall-off toward the corners and the red glow left it 241, 243, 253 at the first sunset (the Sun near the top) and near white at the second
    if fp.get("toe"):                                                       # "toe" [level, softness]: under this level the grain's dark tail is eased in, as a sensor's black is, so it never reaches pitch black: a pixel
        t0_, ts_ = float(fp["toe"][0]), float(fp["toe"][1]); fr = np.where(fr < t0_, t0_ - ts_ * (1.0 - np.exp(-np.maximum(t0_ - fr, 0.0) / ts_)), fr)      # goes at most "softness" under the level. With it the black floor can sit lower and the darks keep their grain
    return np.clip(np.round(fr), 0, 255).astype(np.uint8)      # (rounded: cut down to whole levels, every pixel lost half a level on average)
total = spec.get("frames", n - START); ON = [[] for _ in L]; OWd = OW if PATH else W
PART = [int(v) for v in os.environ["PART"].split(",")] if os.environ.get("PART") else [0, total]      # PART=a,b renders output frames a to b-1 only, so a long take can be made by several runs side by side and joined
if stills:
    for j in stills: cv2.imwrite(f"{os.path.splitext(out)[0]}_{j:03d}.png", frame(j))
    print("wrote stills", stills)
else:
    ff = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{OWd}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-qp", "0", "-preset", "fast", "-bf", "0", "-sws_flags", "accurate_rnd+full_chroma_int", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)      # (without loss: at "-crf" 8 each chunk's first frame, a keyframe, kept 3% more fine detail than the rest and the frames after it lost it by degrees, a soft-then-sharp pair every 50 frames, 4 to 5%; no B-frames: their lower quality made the grain's sharpness pulse every 4th frame, about 6%; rounded accurately: the default conversion from the raw frames took 2.2, 1.3 and 2.5 levels off blue, green and red, and dark blue-grey came out olive)
    for j in range(PART[0], PART[1]):
        ff.stdin.write(frame(j).tobytes())
        if j % 20 == 0: print("frame", j, flush=True)
    ff.stdin.close(); ff.wait(); print("wrote", out, PART[1] - PART[0], "frames")
    sw = [[round((j + PART[0]) / FPS, 2) for j in range(1, len(v)) if (v[j] > 0.5) != (v[j - 1] > 0.5)] for k_, v in enumerate(ON) if not L[k_].get("blink") and not L[k_].get("silent") and not L[k_].get("glint")]; json.dump({"switch_times": sw}, open(os.path.splitext(out)[0] + "_lamps.json", "w")); print("lamp switch times", sw)
