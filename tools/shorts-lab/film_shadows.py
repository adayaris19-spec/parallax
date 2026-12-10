# Shadow check for the film shot (round 3), on top views rendered by film_scene.py (TOPV=1, THS=hours): measured from the rendered pixels.
# A solid test pole (0.3 m square, 3 m tall) stands where its shadow falls on sunlit ground (pole.json, from film_physics.place_test_pole).
# - direction: from the pole's foot, the darkest bearing over 2-14 m, against the Sun's azimuth from the ephemeris (plus 180 degrees);
# - penumbra: the 10-90% width of each edge of its shadow at several distances, against distance x the Sun's angular diameter (0.54 deg).
# usage: python film_shadows.py OUT.json TOPX TOPY TOPW DIR [frames...]
import sys, json, math, numpy as np
import OpenEXR, Imath
def read_exr(path):
    f = OpenEXR.InputFile(path); dw = f.header()["dataWindow"]; W, H = dw.max.x - dw.min.x + 1, dw.max.y - dw.min.y + 1; pt = Imath.PixelType(Imath.PixelType.FLOAT)
    return np.stack([np.frombuffer(f.channel(c, pt), np.float32).reshape(H, W) for c in ("R", "G", "B")], -1).mean(2)
out_path, TX, TY, TW, D = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
frames = [int(x) for x in sys.argv[6:]] or [0]
PO = json.load(open(f"{D}/pole.json")); MAST = (PO["x"], PO["y"]); HAB = MAST
def disk_edge_10_90():
    """10-90% width of the light across a straight shadow edge, for a uniform disc of diameter 1 (the Sun)"""
    x = np.linspace(-0.5, 0.5, 20001); a = np.arccos(np.clip(x / 0.5, -1, 1)); seg = (a - np.sin(a) * np.cos(a)) / math.pi       # share of the disc beyond x
    v = 1 - seg; return float(np.interp(0.9, v, x) - np.interp(0.1, v, x))
K = disk_edge_10_90()
res = []
for fr in frames:
    img = read_exr(f"{D}/f_{fr:04d}.exr"); st = json.load(open(f"{D}/f_{fr:04d}.json")); H, W = img.shape; mpp = TW / W
    def px(x, y): return ((x - (TX - TW / 2)) / mpp, (TY + TW / 2 - y) / mpp)               # image column, row (row 0 at the top, +y up)
    def sample(x, y):
        c, r = px(x, y); c = np.clip(c, 0, W - 1.001); r = np.clip(r, 0, H - 1.001); c0, r0 = np.floor(c).astype(int), np.floor(r).astype(int); fc, fr_ = c - c0, r - r0
        return (img[r0, c0] * (1 - fc) * (1 - fr_) + img[r0, c0 + 1] * fc * (1 - fr_) + img[r0 + 1, c0] * (1 - fc) * fr_ + img[r0 + 1, c0 + 1] * fc * fr_)
    az_sun = st["sun_az"]; expect = (az_sun + 180) % 360
    # direction: mean brightness along bearings from the mast foot (bearing: degrees from +y toward +x)
    bs = np.arange(0, 360, 0.25); dd = np.arange(2.0, 14.0, 0.05); prof = []
    for b in bs:
        u = (math.sin(math.radians(b)), math.cos(math.radians(b))); prof.append(float(np.median(sample(MAST[0] + u[0] * dd, MAST[1] + u[1] * dd))))
    prof = np.array(prof); bmin = float(bs[np.argmin(prof)]); err = (bmin - expect + 180) % 360 - 180
    # penumbra: profiles across the habitat shadow's two long edges at distances behind it
    sh = np.array([math.sin(math.radians(expect)), math.cos(math.radians(expect))]); nr = np.array([-sh[1], sh[0]]); pen = []
    for d in (6.0, 12.0, 18.0, 24.0):
        c = np.array(HAB) + sh * d; s = np.arange(-1.2, 1.2, mpp / 4); line = c[None] + s[:, None] * nr[None]
        rows = []
        for o in np.arange(-0.6, 0.61, 0.1):                                       # several parallel cuts, 10 cm apart along the shadow, medianed
            q = line + sh[None] * o; rows.append(sample(q[:, 0], q[:, 1]))
        v = np.median(np.array(rows), 0); lit = float(np.median(v[np.abs(s) > 0.8])); dark = float(v.min()); n = (v - dark) / max(lit - dark, 1e-9)
        widths = []
        for side in (-1, 1):                                                       # each edge: from the shadow's middle outward
            mid = int(np.argmin(np.abs(s))); idx = np.arange(mid, len(s)) if side > 0 else np.arange(mid, -1, -1); w = n[idx]
            try:
                i10 = idx[np.argmax(w > 0.1)]; i90 = idx[np.argmax(w > 0.9)]; widths.append(abs(s[i90] - s[i10]) if (w > 0.9).any() and (w > 0.1).any() else None)
            except Exception: widths.append(None)
        exp_full = d * math.radians(0.539); w0 = PO["w"]; pen.append({"distance_m": d, "edge_10_90_m": widths, "expected_10_90_m": exp_full * K, "expected_full_width_m": exp_full,
                    "darkest_share_of_lit": dark / max(lit, 1e-9), "expected_darkest_share": max(0.0, 1 - w0 / exp_full) if exp_full > w0 else 0.0})
    res.append({"frame": fr, "hour": st.get("sim_t", 0) / 3600, "sun_az_deg": az_sun, "sun_el_deg": st["sun_el"], "shadow_bearing_expected_deg": expect, "shadow_bearing_measured_deg": bmin, "error_deg": err,
                "contrast_on_bearing": float(prof.min() / np.median(prof)), "penumbra": pen, "metres_per_pixel": mpp})
json.dump({"disc_edge_10_90_over_diameter": K, "views": res}, open(out_path, "w"), indent=1); print(json.dumps(res, indent=1))
