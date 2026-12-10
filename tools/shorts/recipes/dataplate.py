# Made plate "dataplate": NOAA Coral Reef Watch data laid over NASA imagery of the true curved Earth (orthographic view, the
# Earth filling the frame), moving from one view to another while the data plays through its real dates.
#
# Data ("data"):
#   "crw-baa"  daily Bleaching Alert Area (7-day max, 5 alert levels), NOAA STAR daily files sampled every `step_days` (7 by
#              default: the product is a 7-day maximum, so no alert is missed; a reef can show up to 6 days late, never early).
#              Shown as the running maximum since `start`: each pixel takes an alert colour from the day it reached that
#              level (Alert Level 1 and above = heat strong enough to bleach coral). Optional "reef_only" (NOAA's reef mask).
#   "crw-dhw"  daily Degree Heating Weeks from NOAA's ERDDAP for the plate's region, every `step_days` (2), interpolated
#              between samples; rises and falls with the data; transparent where the value is 0.
#   "crw-baa-annual"  the annual composites 2023-25 (the first version, kept for plans that use it).
# Imagery ("plate"):
#   "bluemarble"  NASA Blue Marble shaded relief and bathymetry (GIBS), about 0.5 km a pixel.
#   "hls"         NASA Harmonized Landsat Sentinel-2 (GIBS, 30 m): the per-pixel median of the clearest views between two
#                 dates, so clouds drop out. The credit names the period.
# Source spec:
#   {"kind": "made", "recipe": "dataplate", "data": "crw-baa", "plate": "bluemarble", "reef_only": true,
#    "start": "2023-01-01", "end": "2025-09-30", "step_days": 7,
#    "view": {"lat": -12, "lon": 140, "height_km": 9000}, "to": {"lat": -12, "lon": 160, "height_km": 8300},
#    "seconds": 4.0, "hold": [0.05, 0.12]}
#   hls adds "views": ["2023-12-01", "2024-03-31"] (the period to take clear views from) and "max_views": 7.
# Writes a 2160x3840 24 fps MP4 and, next to it, the date each frame stands for (<file>.dates.txt; the "ticker" graphic reads it).
import os, subprocess, io, csv, urllib.request, json
from concurrent.futures import ThreadPoolExecutor
import numpy as np, cv2

STAR = "https://www.star.nesdis.noaa.gov/pub/socd/mecb/crw/data/5km/v3.1_op/nc/v1.0"
ERDDAP = "https://coastwatch.noaa.gov/erddap/griddap"
GIBS = ("https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS={layer}"
        "&CRS=EPSG:4326&BBOX={s},{w},{n},{e}&WIDTH={W}&HEIGHT={H}&FORMAT=image/jpeg{time}")
OW, OH, FPS, R_KM = 2160, 3840, 24, 6371.0
# NOAA's own alert colours, Alert Level 1 to 5 (BAA levels 3-7)
ALERT = {3: (255, 0, 0), 4: (150, 0, 0), 5: (120, 0, 120), 6: (190, 70, 190), 7: (255, 160, 255)}
# NOAA's DHW scale, approximately: (value, colour)
DHW = [(0, (255, 255, 120)), (2, (255, 230, 0)), (4, (255, 150, 0)), (8, (230, 0, 0)), (12, (140, 0, 0)), (16, (130, 0, 160)), (20, (230, 120, 230))]


def _get(url, dst, tries=4):
    if not os.path.exists(dst):
        subprocess.run(["curl", "-sSfL", "--retry", str(tries), "--retry-delay", "3", "-o", dst + ".part", url], check=True); os.replace(dst + ".part", dst)
    return dst


def _dates(a, b, step):
    a, b = np.datetime64(a), np.datetime64(b)
    return [a + np.timedelta64(int(k), "D") for k in range(0, int((b - a).astype(int)) + 1, step)]


def _reef_mask():
    z = np.load(os.path.join(os.path.dirname(__file__), "data", "crw_reef_mask.npz"))
    rm = np.unpackbits(z["bits"])[:int(np.prod(z["shape"]))].reshape(z["shape"]).astype(bool)
    gl = np.zeros((3600, 7200), bool); top = int(round((89.975 - float(z["lat_top"])) / 0.05)); gl[top:top + rm.shape[0]] = rm
    return gl                                                                     # global 0.05-degree grid, row 0 at 89.975 N


# ---------- views: an orthographic camera over (lat, lon), height_km of ground in the frame height
def _view_at(src, u):
    a, b = src["view"], src.get("to", src["view"]); e = u * u * (3 - 2 * u)
    lon_b = a["lon"] + ((b["lon"] - a["lon"] + 180) % 360 - 180)
    return {"lat": a["lat"] + (b["lat"] - a["lat"]) * e, "lon": a["lon"] + (lon_b - a["lon"]) * e,
            "height_km": a["height_km"] * (b["height_km"] / a["height_km"]) ** e}


def _ortho(v, step=1):
    """latitude and longitude (degrees) of every output pixel for view v; nan off the Earth"""
    kmpx = v["height_km"] / OH; lat0 = np.radians(v["lat"])
    ys, xs = np.mgrid[0:OH:step, 0:OW:step].astype(np.float32)
    X = (xs - OW / 2) * kmpx / R_KM; Y = -(ys - OH / 2) * kmpx / R_KM; rho = np.sqrt(X * X + Y * Y)
    c = np.arcsin(np.clip(rho, 0, 1)); sc, cc = np.sin(c), np.cos(c)
    with np.errstate(invalid="ignore", divide="ignore"):
        la = np.arcsin(cc * np.sin(lat0) + np.where(rho > 0, Y * sc * np.cos(lat0) / rho, 0))
        lo = np.radians(v["lon"]) + np.arctan2(X * sc, rho * np.cos(lat0) * cc - Y * np.sin(lat0) * sc)
    la, lo = np.degrees(la), (np.degrees(lo) + 540) % 360 - 180
    off = rho > 1; la[off] = np.nan; lo[off] = np.nan
    return la, lo, cc


def _extent(src):
    """the ground every frame of the move can see (s, w, n, e), from a coarse pass over the whole move"""
    S, Wd, N, E = 90, 180, -90, -180; lons = []
    for u in np.linspace(0, 1, 9):
        la, lo, _ = _ortho(_view_at(src, u), step=60)
        S, N = min(S, np.nanmin(la)), max(N, np.nanmax(la)); lons.append(lo[np.isfinite(lo)])
    lo = np.concatenate(lons); c = _view_at(src, 0.5)["lon"]; rel = (lo - c + 180) % 360 - 180
    return S - 0.3, c + rel.min() - 0.3, N + 0.3, c + rel.max() + 0.3       # west/east may pass +-180: kept continuous


# ---------- imagery
def _tiles(layer, s, w, n, e, ppd, cache, time="", tile=None, workers=8):
    tile = tile or max(0.1, min(10.0, 2000 / ppd))
    las = np.arange(np.floor(n / tile) * tile, s - 1e-9, -tile); los = np.arange(np.floor(w / tile) * tile, e, tile)
    def one(la, lo):
        lw = (lo + 180) % 360 - 180
        url = GIBS.format(layer=layer, s=la - tile, w=lw, n=la, e=lw + tile, W=int(round(tile * ppd)), H=int(round(tile * ppd)), time=f"&TIME={time}" if time else "")
        f = os.path.join(cache, f"{layer}_{time or 'd'}_{ppd}_{la:.3f}_{lw:.3f}.jpg"); _get(url, f)
        im = cv2.imread(f)
        return im if im is not None else np.zeros((int(round(tile * ppd)),) * 2 + (3,), np.uint8)
    with ThreadPoolExecutor(workers) as ex:
        rows = [list(ex.map(lambda lo: one(la, lo), los)) for la in las]
    img = np.vstack([np.hstack(r) for r in rows])
    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB), float(las[0]), float(los[0])  # top-left corner (north, west)


def _hls(src, s, w, n, e, cache):
    """median of the clearest HLS views in the period: clouds and gaps drop out"""
    a, b = src["views"]; cands = []
    for d in _dates(a, b, 1):
        for layer in ("HLS_S30_Nadir_BRDF_Adjusted_Reflectance", "HLS_L30_Nadir_BRDF_Adjusted_Reflectance"):
            cands.append((str(d), layer))
    def score(c):                                                          # a 512 px overview of the whole region
        d, layer = c; f = os.path.join(cache, f"ov_{layer}_{d}_{s:.2f}_{w:.2f}.jpg")
        url = GIBS.format(layer=layer, s=s, w=w, n=n, e=e, W=512, H=max(64, int(512 * (n - s) / (e - w))), time=f"&TIME={d}")
        try: _get(url, f, tries=2)
        except Exception: return (0.0, c)
        im = cv2.imread(f)
        if im is None: return (0.0, c)
        gap = (im.max(2) < 4).mean(); cloud = (im.min(2) > 165).mean()
        return ((1 - gap) * (1 - 3 * cloud), c)
    with ThreadPoolExecutor(8) as ex: sc = sorted(ex.map(score, cands), reverse=True)
    best = [c for v, c in sc[:int(src.get("max_views", 7))] if v > 0.3]
    assert best, "no clear HLS view in the period"
    print(f"[dataplate] HLS views: {', '.join(f'{d} {l[4:7]}' for d, l in best)}", flush=True)
    ppd = int(src.get("ppd", 3600)); stack = []
    for d, layer in best:
        im, n0, w0 = _tiles(layer, s, w, n, e, ppd, cache, time=d, tile=0.25); stack.append(im)
    st = np.stack(stack).astype(np.float32)
    bad = (st.max(3) < 4) | (st.min(3) > 165)                               # no data, or cloud
    st[bad] = np.nan
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore"); med = np.nanmedian(st, axis=0)
    med = np.nan_to_num(med, nan=0.0)
    return med.astype(np.uint8), n0, w0, ppd, best


# ---------- data
def _crw_baa_daily(src, s, w, n, e, cache):
    """running maximum alert level and, per level, the first date it was reached (days since start)"""
    ds = _dates(src["start"], src["end"], int(src.get("step_days", 7))); d0 = np.datetime64(src["start"])
    import h5py
    r0, r1 = int((89.975 - n) / 0.05), int((89.975 - s) / 0.05) + 2
    cols = (np.arange(int((w + 179.975) / 0.05) - 1, int((e + 179.975) / 0.05) + 2)) % 7200
    first = {L: np.full((r1 - r0, len(cols)), np.inf, np.float32) for L in ALERT}
    def load(d):
        y, ymd = str(d)[:4], str(d).replace("-", "")
        f = _get(f"{STAR}/daily/baa5/{y}/ct5km_baa5_v3.1_{ymd}.nc", os.path.join(cache, f"crw_baa5_{ymd}.nc"))
        with h5py.File(f, "r") as h: b = h["bleaching_alert_area"][0, r0:r1][:, cols]
        return d, b
    with ThreadPoolExecutor(6) as ex:
        for d, b in ex.map(load, ds):
            t = float((d - d0).astype(int))
            for L in ALERT: m = (b >= L) & (b <= 7); first[L][m] = np.minimum(first[L][m], t)
    reef = _reef_mask()[r0:r1][:, cols]
    if src.get("reef_only", True):
        for L in ALERT: first[L][~reef] = np.inf
    lat = 89.975 - 0.05 * np.arange(r0, r1); lon = -179.975 + 0.05 * (np.arange(int((w + 179.975) / 0.05) - 1, int((e + 179.975) / 0.05) + 2))
    return {"first": first, "reef": reef.astype(np.float32), "lat": lat, "lon": lon}


def _crw_dhw_daily(src, s, w, n, e, cache):
    """Degree Heating Weeks for the region at each sampled date, from NOAA's ERDDAP"""
    ds = _dates(src["start"], src["end"], int(src.get("step_days", 2))); a, b = str(ds[0]), str(ds[-1])
    q = (f"{ERDDAP}/noaacrwdhwDaily.csv?degree_heating_week%5B({a}T12:00:00Z):{int(src.get('step_days', 2))}:({b}T12:00:00Z)%5D"
         f"%5B({n:.3f}):1:({s:.3f})%5D%5B({w:.3f}):1:({e:.3f})%5D")
    f = _get(q, os.path.join(cache, f"dhw_{a}_{b}_{s:.2f}_{w:.2f}_{n:.2f}_{e:.2f}.csv"))
    rows = list(csv.reader(open(f)))[2:]
    times = sorted({r[0] for r in rows}); lats = sorted({float(r[1]) for r in rows}, reverse=True); lons = sorted({float(r[2]) for r in rows})
    ti, li, oi = {t: k for k, t in enumerate(times)}, {v: k for k, v in enumerate(lats)}, {v: k for k, v in enumerate(lons)}
    cube = np.full((len(times), len(lats), len(lons)), np.nan, np.float32)
    for t, la, lo, v in rows:
        if v != "NaN": cube[ti[t], li[float(la)], oi[float(lo)]] = float(v)
    days = np.array([(np.datetime64(t[:10]) - np.datetime64(src["start"])).astype(int) for t in times], np.float32)
    return {"cube": cube, "days": days, "lat": np.array(lats), "lon": np.array(lons)}


def _dhw_rgba(v):
    v = np.nan_to_num(v, nan=0.0); col = np.zeros(v.shape + (3,), np.float32)
    xs = [p for p, _ in DHW]
    for ch in range(3): col[..., ch] = np.interp(v, xs, [c[ch] / 255 for _, c in DHW])
    a = np.clip(v / 2.0, 0, 1) * 0.85                                         # fades to nothing at 0
    return col, a


def _sample(grid, lat, lon, LA, LO):
    """bilinear sample of a lat/lon grid (rows north to south, columns west to east) at the frame's lat/lon"""
    ry = ((lat[0] - LA) / (lat[0] - lat[1])).astype(np.float32)
    rx = (((LO - lon[0]) % 360) / (lon[1] - lon[0])).astype(np.float32)
    return cv2.remap(grid.astype(np.float32), rx, ry, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)


def build(src, dst, cache):
    if src.get("recipe") == "reefheat" or src.get("data") == "crw-baa-annual":
        from .reefheat import build as annual; return annual(src, dst, cache)
    secs = float(src.get("seconds", 4.0)); hold = src.get("hold", [0.05, 0.12]); n = int(round(secs * FPS))
    s, w, nn, e = _extent(src)
    # imagery
    if src.get("plate", "bluemarble") == "hls":
        img, n0, w0, ppd, views = _hls(src, s, w, nn, e, cache)
    else:
        ppd = int(src.get("ppd", 200)); img, n0, w0 = _tiles("BlueMarble_ShadedRelief_Bathymetry", s, w, nn, e, ppd, cache)
    img = img.astype(np.float32) / 255
    # data
    kind = src["data"]; total = float((np.datetime64(src["end"]) - np.datetime64(src["start"])).astype(int))
    D = _crw_baa_daily(src, s, w, nn, e, cache) if kind == "crw-baa" else _crw_dhw_daily(src, s, w, nn, e, cache)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OW}x{OH}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-crf", "12", "-preset", "medium", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                            "-color_trc", "bt709", "-color_range", "tv", "-vf", "scale=out_color_matrix=bt709:out_range=tv", dst + ".part.mp4"], stdin=subprocess.PIPE)
    dates = []; glow = float(src.get("glow", 1.2 if kind == "crw-baa" else 0))
    for i in range(n):
        u = i / max(1, n - 1); v = _view_at(src, u); LA, LO, mu = _ortho(v)
        mx = (((LO - w0) % 360) * ppd).astype(np.float32); my = ((n0 - LA) * ppd).astype(np.float32)
        fr = cv2.remap(img, mx, my, cv2.INTER_CUBIC if v["height_km"] / OH * 1000 / (111320 / ppd) < 1.5 else cv2.INTER_AREA, borderMode=cv2.BORDER_REFLECT)
        now = min(1.0, max(0.0, (u - hold[0]) / (1 - hold[0] - hold[1]))) * total
        if kind == "crw-baa":
            col = np.zeros(LA.shape + (3,), np.float32); a = np.zeros(LA.shape, np.float32)
            if src.get("reef_only", True):                                       # every reef, faintly, before any heat
                rf = _sample(D["reef"], D["lat"], D["lon"], LA, LO) > 0.5; col[rf] = (0.80, 0.95, 1.0); a[rf] = 0.55
            for L, rgb in ALERT.items():
                hit = _sample((D["first"][L] <= now).astype(np.float32), D["lat"], D["lon"], LA, LO) > 0.5
                col[hit] = np.array(rgb, np.float32) / 255; a[hit] = 0.95
            rgba = np.dstack([col * a[..., None], a])
            if glow: rgba = np.maximum(rgba, cv2.GaussianBlur(rgba, (0, 0), glow * 4) * 1.6)
        else:
            k = np.searchsorted(D["days"], now); k0 = max(0, k - 1); k1 = min(len(D["days"]) - 1, k)
            f = 0.0 if k0 == k1 else (now - D["days"][k0]) / (D["days"][k1] - D["days"][k0])
            grid = D["cube"][k0] * (1 - f) + D["cube"][k1] * f
            val = cv2.remap(np.nan_to_num(grid).astype(np.float32), (((LO - D["lon"][0]) % 360) / (D["lon"][1] - D["lon"][0])).astype(np.float32),
                            ((D["lat"][0] - LA) / (D["lat"][0] - D["lat"][1])).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            ok = cv2.remap(np.isfinite(grid).astype(np.float32), (((LO - D["lon"][0]) % 360) / (D["lon"][1] - D["lon"][0])).astype(np.float32),
                           ((D["lat"][0] - LA) / (D["lat"][0] - D["lat"][1])).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            col, a = _dhw_rgba(np.clip(val, 0, None)); a = a * float(src.get("opacity", 0.55)) * np.clip((ok - 0.5) * 2, 0, 1)   # nothing on land or where NOAA has no value
            rgba = np.dstack([col * a[..., None], a])
        fr = fr * (1 - rgba[..., 3:4]) + rgba[..., :3]
        fr = fr * (0.88 + 0.12 * mu[..., None]) + (1 - mu[..., None]) * np.array([0.05, 0.09, 0.16], np.float32) * 0.6
        enc.stdin.write(np.clip(np.nan_to_num(fr) * 255 + 0.5, 0, 255).astype(np.uint8).tobytes())
        dates.append(str(np.datetime64(src["start"]) + int(now)))
    enc.stdin.close(); enc.wait(); os.replace(dst + ".part.mp4", dst)
    with open(dst + ".dates.txt", "w") as f: f.write("\n".join(dates))
    return dst
