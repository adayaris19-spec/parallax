# Camera response for film_scene.py frames: what a real cinema camera would record from the scene-linear light.
#   exposure that meters the picture and adapts slowly as night falls (never jumps), with the gain (ISO) it needs;
#   sensor noise from that gain (photon noise and read noise, so it rises at night); lens: veiling glare and halation round bright
#   sources, slight lateral colour fringing toward the edges, mild vignetting; a film-like tone curve with a long highlight shoulder
#   (round 2: an AgX-type log curve, so lit white surfaces keep their texture; it reports the largest clipped area in each frame).
# usage: python film_comp.py IN_DIR OUT_DIR first last [count]     env: EVBIAS (stops), MAXGAIN (stops above the day exposure), TAU (s), STILL=1
import os, sys, json, math, numpy as np
os.environ["OPENCV_IO_ENABLE_OPENEXR"] = "1"
import cv2, OpenEXR, Imath
src, dst, A, B = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); NF = int(sys.argv[5]) if len(sys.argv) > 5 else B + 1
E = lambda k, d: float(os.environ.get(k, d)); os.makedirs(dst, exist_ok=True)
def read_exr(path):
    f = OpenEXR.InputFile(path); dw = f.header()["dataWindow"]; W, H = dw.max.x - dw.min.x + 1, dw.max.y - dw.min.y + 1; pt = Imath.PixelType(Imath.PixelType.FLOAT)
    return np.stack([np.frombuffer(f.channel(c, pt), np.float32).reshape(H, W) for c in ("B", "G", "R")], -1).copy()
def meter(img):
    """the scene level the camera puts at mid-grey (log2): 1.5 stops over the ground's log average, but kept so the brightest 0.5% of the picture
    sits between 2 and 6 stops over mid-grey, inside the curve's shoulder: lit white surfaces keep texture instead of clipping"""
    y = img[::4, ::4, :].mean(2); hi = math.log2(max(float(np.percentile(y, E("PCT", 99.5))), 1e-12))
    g = y[y.shape[0] // 3:, :]; avg = float(np.log2(g + 2.0 ** (hi - 18)).mean())
    return min(max(avg + E("KEY", 1.8), hi - E("HEAD", 5.0)), hi - E("FLOOR", 1.2))
# 1) meter every frame (all of them, so each machine computes the same smooth exposure curve)
mfile = f"{src}/meter.json"
if os.path.exists(mfile): M = json.load(open(mfile))
else:
    M = {}
    for i in range(NF):
        p = f"{src}/f_{i:04d}.exr"
        if os.path.exists(p): M[str(i)] = meter(read_exr(p))
    if NF > 1: json.dump(M, open(mfile, "w"))
idx = sorted(int(k) for k in M); m = np.array([M[str(i)] for i in idx]); fps = 24.0
# 2) exposure: aim the meter at a fixed level, but no more than MAXGAIN stops above the brightest frame's exposure (a camera runs out of gain); follow it with a lag
day = E("DAYEV", -m.max()); target = np.clip(-m, day, day + E("MAXGAIN", 12.0)); ev = target.copy()          # DAYEV: a still is given the clip's day exposure
if len(ev) > 1:
    tau = E("TAU", 0.4); a = 1 - math.exp(-1 / (fps * tau)); rate = E("RATE", 8.0) / fps          # a time-lapse camera ramps its exposure smoothly from frame to frame
    for k in range(1, len(ev)):
        step = a * (target[k] - ev[k - 1]); ev[k] = ev[k - 1] + max(-rate, min(rate, step))
    ev = np.convolve(np.pad(ev, 6, mode="edge"), np.ones(13) / 13, mode="valid")          # and no corners in the curve
if E("EVFIX", 99) != 99: ev = np.full(len(ev), E("EVFIX", 0.0))                     # a still exposed as the clip's camera was at the same moment
EV = dict(zip(idx, ev)); GAIN = {i: max(0.0, ev[k] - day - E("IRIS", 6.0)) for k, i in enumerate(idx)}      # the first stops come from opening the iris and dropping the ND filter (no added noise), the rest from sensor gain
def blur(a, s): return cv2.GaussianBlur(a, (0, 0), s)
AGX = np.array([[0.842479062253094, 0.0784335999999992, 0.0792237451477643], [0.0423282422610123, 0.878468636469772, 0.0791661274605434], [0.0423756549057051, 0.0784336, 0.879142973793104]])
AGXI = np.linalg.inv(AGX)
def curve(rgb):
    """AgX-type film curve: a log encoding of about 17.5 stops (mid-grey 0.18 at the middle), then a sigmoid with a long toe and shoulder; input RGB (not BGR)"""
    lo, hi_ = E("MINEV", -13.5), 4.026069; v = np.maximum(rgb @ AGX.T, 1e-10); t = np.clip((np.log2(v) - lo) / (hi_ - lo), 0, 1)
    t2 = t * t; t4 = t2 * t2; y = 15.5 * t4 * t2 - 40.14 * t4 * t + 31.96 * t4 - 6.868 * t2 * t + 0.4298 * t2 + 0.1191 * t - 0.00232
    return np.clip(y @ AGXI.T, 0, 1)
for i in range(A, B + 1):
    p = f"{src}/f_{i:04d}.exr"
    if not os.path.exists(p): continue
    img = np.clip(read_exr(p), 0, 1e5); H, W = img.shape[:2]; k = W / 1080.0
    x = img * 0.18 * 2.0 ** (EV[i] + E("EVBIAS", 0.0)) ; g = GAIN[i]
    # lens: veiling glare and halation from what is far brighter than the picture's white (lamps, the Earth, the Sun's glints), colour kept
    hot = np.clip(x - 8.0, 0, 800.0)                                            # what lies beyond the curve's white (about 5.5 stops over mid-grey)
    x = x + E("GLARE", 1.0) * (0.0004 * blur(hot, 110 * k) + 0.0015 * blur(hot, 24 * k) + 0.008 * blur(hot, 5 * k) + 0.0006 * blur(np.clip(x, 0, 16.0), 60 * k))
    x = x + E("VEIL", 0.006) * blur(np.clip(x, 0, 16.0), 160 * k)          # veiling glare: a lens scatters a little of the light it gets over the whole picture, so shadows next to lit ground are not pure black
    if E("SOFT", 0.45) > 0: x = blur(x, E("SOFT", 0.45) * k)                    # the lens and the sensor's filter are not perfectly sharp
    # lateral colour: red a touch larger, blue a touch smaller, growing toward the edges (about 0.7 px at the corners)
    ca = E("CA", 0.00035)
    for ch, s in ((2, 1 + ca), (0, 1 - ca)):
        Mx = np.float32([[s, 0, (1 - s) * W / 2], [0, s, (1 - s) * H / 2]]); x[:, :, ch] = cv2.warpAffine(x[:, :, ch], Mx, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    yv, xv = np.mgrid[0:H, 0:W].astype(np.float32); r2 = ((xv - W / 2) ** 2 + (yv - H / 2) ** 2) / ((W / 2) ** 2 + (H / 2) ** 2); x *= (1 - 0.22 * r2)[:, :, None]
    # sensor noise at this gain: photon noise grows with the square root of the gain, read noise with the gain; slightly soft (demosaicing), weaker in colour
    rng = np.random.default_rng(7000 + i); G = 2.0 ** g
    lum = np.clip(x.mean(2, keepdims=True), 0, 4); sig = np.sqrt(E("SHOT", 0.00008) * G * lum + (E("READ", 0.00045) * G) ** 2)
    nl = rng.normal(0, 1, (H, W, 1)).astype(np.float32); nl = 0.75 * nl + 0.55 * blur(nl, 0.7)[:, :, None]; nc = rng.normal(0, 1, (H, W, 3)).astype(np.float32); nc = blur(nc, 1.2) * 0.9
    x = x + sig * (nl + 0.35 * nc)
    out = curve(np.maximum(x, 0)[:, :, ::-1])[:, :, ::-1]
    lo_ = out.mean(2, keepdims=True); out = np.clip(lo_ + (out - lo_) * E("SAT", 1.25), 0, 1)        # the curve's path to white greys colours; a grade puts some back
    o8 = (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8); cv2.imwrite(f"{dst}/c_{i:04d}.png", o8)
    clipped = (o8.min(2) >= 254).astype(np.uint8); n_, lab_, st_, _ = cv2.connectedComponentsWithStats(clipped, connectivity=8); big = int(st_[1:, cv2.CC_STAT_AREA].max()) if n_ > 1 else 0
    with open(f"{dst}/stats.jsonl", "a") as fh: fh.write(json.dumps({"frame": i, "ev": round(float(EV[i]), 3), "over_day": round(float(EV[i] - day), 3), "gain": round(float(g), 3), "clipped_px": int(clipped.sum()), "largest_clipped_area_px": big}) + "\n")
    print("frame", i, "EV %.2f, %.2f stops over the day exposure, sensor gain %.2f stops, largest clipped area %d px" % (EV[i], EV[i] - day, g, big), flush=True)
