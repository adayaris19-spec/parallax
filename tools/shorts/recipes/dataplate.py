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
#   A journey from orbit to the ground: "orbit": true with "plate": "hls" (Blue Marble far out, then HLS at 450, 900, 1800 and 3600
#   px a degree as the camera descends, each level faded in before the coarser one would be enlarged; below about 60 km tall
#   there is no sharper public-domain imagery and the gate fails). "zoom_from": share of the plate the camera holds first;
#   "ease": "in" keeps it speeding up at the end, for a dissolve into the next leg; "drift_lon": degrees the Earth turns over the
#   plate; "data_fade_km": [from, to] fades the data out as the frame height falls from `from` to `to` km.
#   "base_fade_km": [from, to] (crw_alert_from_dhw) fades the faint reef base the same way, default [1300, 900].
#   "seconds": "leg" makes the plate exactly as long as its leg (fetch.py reads voice.py's timeline).
#   hls adds "views": ["2023-12-01", "2024-03-31"] (the period to take clear views from) and "max_views": 7.
# Writes a 2160x3840 24 fps MP4 and, next to it, the date each frame stands for (<file>.dates.txt; the "ticker" graphic reads it).
import os, subprocess, io, csv, urllib.request, json, math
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


def _get(url, dst, tries=4, delay=3):
    if not os.path.exists(dst):
        subprocess.run(["curl", "-sSfL", "--retry", str(tries), "--retry-delay", str(delay), "--retry-all-errors", "-o", dst + ".part", url], check=True); os.replace(dst + ".part", dst)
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
    if src.get("waypoints"):
        # a path through waypoints: smooth through every view (shape-preserving), travel spread evenly in log height
        from scipy.interpolate import PchipInterpolator
        vs = [src["view"]] + list(src["waypoints"]) + [src["to"]]
        lh = np.log([q["height_km"] for q in vs]); seg = np.abs(np.diff(lh)) + 0.15; kn = np.concatenate([[0], np.cumsum(seg)]) / seg.sum()
        e = u * u * (3 - 2 * u) if src.get("ease", "inout") == "inout" else u
        lon0 = vs[0]["lon"]; lons = [lon0 + ((q["lon"] - lon0 + 180) % 360 - 180) for q in vs]
        f = lambda ys: float(PchipInterpolator(kn, ys)(e))
        return {"lat": f([q["lat"] for q in vs]), "lon": f(lons), "height_km": math.exp(f(lh)),
                "heading": float(src.get("heading_drift_deg", 0.0)) * u}
    a, b = src["view"], src.get("to", src["view"]); z0 = float(src.get("zoom_from", 0.0))
    v = min(1.0, max(0.0, (u - z0) / max(1e-6, 1 - z0)))                     # the camera holds until zoom_from, then travels
    e = v * v if src.get("ease", "inout") == "in" else v * v * (3 - 2 * v)       # "in": still speeding up at the end (a dissolve can sit there)
    lon_b = a["lon"] + ((b["lon"] - a["lon"] + 180) % 360 - 180)
    drift = float(src.get("drift_lon", 0.0)) * u                                # a slow turn of the Earth throughout
    return {"lat": a["lat"] + (b["lat"] - a["lat"]) * e, "lon": a["lon"] + (lon_b - a["lon"]) * e + drift,
            "height_km": a["height_km"] * (b["height_km"] / a["height_km"]) ** e, "heading": float(src.get("heading_drift_deg", 0.0)) * u}


def _ortho(v, step=1):
    """latitude and longitude (degrees) of every output pixel for view v; nan off the Earth"""
    kmpx = v["height_km"] / OH; lat0 = np.radians(v["lat"])
    ys, xs = np.mgrid[0:OH:step, 0:OW:step].astype(np.float32)
    X = (xs - OW / 2) * kmpx / R_KM; Y = -(ys - OH / 2) * kmpx / R_KM
    hd = math.radians(v.get("heading", 0.0))
    if hd: X, Y = X * math.cos(hd) - Y * math.sin(hd), X * math.sin(hd) + Y * math.cos(hd)   # the camera slowly turning
    rho = np.sqrt(X * X + Y * Y)
    c = np.arcsin(np.clip(rho, 0, 1)); sc, cc = np.sin(c), np.cos(c)
    with np.errstate(invalid="ignore", divide="ignore"):
        la = np.arcsin(cc * np.sin(lat0) + np.where(rho > 0, Y * sc * np.cos(lat0) / rho, 0))
        lo = np.radians(v["lon"]) + np.arctan2(X * sc, rho * np.cos(lat0) * cc - Y * np.sin(lat0) * sc)
    la, lo = np.degrees(la), (np.degrees(lo) + 540) % 360 - 180
    off = rho > 1; la[off] = np.nan; lo[off] = np.nan
    return la, lo, cc


def _extent(src, us=None):
    """the ground the frames at us (default: the whole move) can see (s, w, n, e), from a coarse pass"""
    S, Wd, N, E = 90, 180, -90, -180; lons = []
    us = np.linspace(0, 1, 9) if us is None else us
    for u in us:
        la, lo, _ = _ortho(_view_at(src, u), step=60)
        S, N = min(S, np.nanmin(la)), max(N, np.nanmax(la)); lons.append(lo[np.isfinite(lo)])
    lo = np.concatenate(lons); c = _view_at(src, float(np.mean(us)))["lon"]; rel = (lo - c + 180) % 360 - 180
    return S - 0.3, c + rel.min() - 0.3, N + 0.3, c + rel.max() + 0.3       # west/east may pass +-180: kept continuous


# ---------- imagery
def _tiles(layer, s, w, n, e, ppd, cache, time="", tile=None, workers=8):
    tile = tile or max(0.1, min(10.0, 2000 / ppd))
    las = np.arange(np.ceil(n / tile) * tile, s - 1e-9, -tile)          # from the tile edge at or north of n (ceil: n may be negative)
    los = np.arange(np.floor(w / tile) * tile, e, tile)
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


_VIEWS = {}
def _hls_views(src, s, w, n, e, cache):
    """the HLS views (date, layer) to combine: greedily the clearest views until every point is seen clear at least twice"""
    key = (s, w, n, e)
    if key in _VIEWS: return _VIEWS[key]
    a, b = src["views"]; cands = [(str(d), l) for d in _dates(a, b, 1) for l in ("HLS_S30_Nadir_BRDF_Adjusted_Reflectance", "HLS_L30_Nadir_BRDF_Adjusted_Reflectance")]
    OWv = 384; OHv = max(48, int(OWv * (n - s) / (e - w)))
    def look(c):
        d, layer = c; f = os.path.join(cache, f"ov_{layer}_{d}_{s:.2f}_{w:.2f}_{n:.2f}_{e:.2f}.jpg")
        try: _get(GIBS.format(layer=layer, s=s, w=(w + 180) % 360 - 180, n=n, e=(w + 180) % 360 - 180 + (e - w), W=OWv, H=OHv, time=f"&TIME={d}"), f, tries=2)
        except Exception: return c, None
        im = cv2.imread(f)
        return c, None if im is None else ~((im.max(2) < 4) | (im.min(2) > 165))
    with ThreadPoolExecutor(8) as ex: looks = [(c, m) for c, m in ex.map(look, cands) if m is not None and m.mean() > 0.05]
    looks.sort(key=lambda x: -x[1].mean()); seen = np.zeros(looks[0][1].shape, np.int16) if looks else None; chosen = []
    for c, m in looks:
        if len(chosen) >= int(src.get("max_views", 12)): break
        gain = ((seen < 2) & m).mean()
        if gain > 0.01: chosen.append(c); seen += m
        if (seen >= 2).mean() > 0.995: break
    assert chosen, "no clear HLS view in the period"
    cover = float((seen >= 1).mean())
    print(f"[dataplate] HLS {len(chosen)} views ({', '.join(f'{d} {l[4:7]}' for d, l in chosen)}); clear coverage {cover * 100:.1f}%", flush=True)
    _VIEWS[key] = (chosen, cover); return _VIEWS[key]


def _hls(src, s, w, n, e, cache, ppd, views_box=None):
    """per-pixel median of the chosen HLS views at `ppd` pixels a degree over the box: clouds and gaps drop out"""
    views, cover = _hls_views(src, *(views_box or (s, w, n, e)), cache)
    stack = []; n0 = w0 = None
    for d, layer in views:
        im, n0, w0 = _tiles(layer, s, w, n, e, ppd, cache, time=d); stack.append(im)
    # each view weighted by its own clear area, feathered at its edges (cloud and swath edges dilated, then softened), so views
    # taken on different dates blend without seams; clouds and gaps never count
    acc = np.zeros(stack[0].shape, np.float32); wsum = np.zeros(stack[0].shape[:2], np.float32)
    k = np.ones((9, 9), np.uint8); H_, W_ = stack[0].shape[:2]; sm = 8; fe = max(1.0, 0.12 * ppd / sm)   # feather about 0.12 degree
    for im in stack:
        bad = ((im.max(2) < 4) | (im.min(2) > 165)).astype(np.uint8)
        good = 1.0 - cv2.dilate(bad, k).astype(np.float32)
        g_s = cv2.resize(cv2.erode(good, k), (max(1, W_ // sm), max(1, H_ // sm)), interpolation=cv2.INTER_AREA)
        wv = cv2.resize(cv2.GaussianBlur(g_s, (0, 0), fe), (W_, H_), interpolation=cv2.INTER_LINEAR) * good
        acc += im.astype(np.float32) * wv[..., None]; wsum += wv
    ok = np.clip(wsum, 0, 1).astype(np.float32)
    out = np.clip(acc / np.maximum(wsum, 1e-6)[..., None], 0, 255).astype(np.uint8)
    return out, n0, w0, ok


def _s2(src, s, w, n, e, cache, ppd):
    """Sentinel-2 L2A true colour (10 m, Copernicus, via the free Earth Search archive on AWS), the clearest scenes in the `views`
    period mosaicked onto a lat/lon grid at `ppd` px/degree; each pixel from the clearest scene that sees it. Returns the image,
    its top-left corner, and where it has data"""
    import rasterio
    from rasterio.warp import reproject, Resampling
    from rasterio.transform import from_origin
    a, b = src.get("views", ["2024-06-01", "2024-10-31"])
    feats, nxt = [], None
    for _ in range(10):                                                         # every page of results, not only the first
        q = {"collections": ["sentinel-2-l2a"], "bbox": [w, s, e, n], "datetime": f"{a}T00:00:00Z/{b}T23:59:59Z",
             "query": {"eo:cloud_cover": {"lt": float(src.get("max_cloud", 10))}}, "limit": 100}
        if nxt: q["next"] = nxt
        req = urllib.request.Request("https://earth-search.aws.element84.com/v1/search", data=json.dumps(q).encode(), headers={"content-type": "application/json"})
        page = json.load(urllib.request.urlopen(req, timeout=120)); feats += page.get("features", [])
        nxt = next((l.get("body", {}).get("next") for l in page.get("links", []) if l.get("rel") == "next"), None)
        if not nxt: break
    # the clearest scene for each Sentinel-2 tile first (newer processing preferred on ties), then the rest as fill
    feats.sort(key=lambda f: (f["properties"].get("eo:cloud_cover", 100), -int(f["id"].rsplit("_", 2)[-2] == "1")))
    seen_t, first, rest = set(), [], []
    for f in feats:
        tile = f["properties"].get("s2:mgrs_tile") or f["id"].split("_")[1]
        (rest if tile in seen_t else first).append(f); seen_t.add(tile)
    feats = first + rest
    W_, H_ = int(round((e - w) * ppd)), int(round((n - s) * ppd)); tr = from_origin(w, n, 1.0 / ppd, 1.0 / ppd)
    out = np.zeros((3, H_, W_), np.uint8); have = np.zeros((H_, W_), bool); used = []; sid = np.zeros((H_, W_), np.uint8)
    for f in feats[: int(src.get("max_scenes", 80))]:
        href = (f.get("assets", {}).get("visual") or {}).get("href", "")
        if not (href.startswith("https://") and href.endswith(".tif")): continue      # only the open COG copy (some items point at a closed archive)
        res_m = 111320.0 / ppd; ov = int(max(-1, math.floor(math.log2(max(res_m / 10.0, 1.0))) - 1))   # the COG's own overview near the target scale
        ca = os.environ.get("CURL_CA_BUNDLE") or ("/root/.ccr/ca-bundle.crt" if os.path.exists("/root/.ccr/ca-bundle.crt") else None)
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", **({"CURL_CA_BUNDLE": ca} if ca else {})):
            try:
                with rasterio.open(href, **({"overview_level": ov} if ov >= 0 else {})) as ds:
                    dst = np.zeros((3, H_, W_), np.uint8)
                    for bnd in range(3):
                        reproject(rasterio.band(ds, bnd + 1), dst[bnd], dst_transform=tr, dst_crs="EPSG:4326", resampling=Resampling.average, dst_nodata=0)
            except Exception as ex:                                             # a scene that will not open is skipped, not fatal
                print(f"[dataplate] Sentinel-2 scene {f['id']} skipped: {str(ex)[:100]}", flush=True); continue
        val = dst.max(0) > 0; got = val & ~have
        if got.mean() < 1e-4: continue
        ov_ = val & have                                                        # tiles overlap: match this scene's tone to the mosaic there
        if ov_.sum() > 500:
            g = out[:, ov_].reshape(3, -1).mean(1) / np.maximum(dst[:, ov_].reshape(3, -1).mean(1), 1.0)
            dst = np.clip(dst.astype(np.float32) * np.clip(g, 0.7, 1.4)[:, None, None], 0, 255).astype(np.uint8)
        out[:, got] = dst[:, got]; have |= got; sid[got] = len(used) + 1; used.append(f["id"])
        if have.mean() > 0.995: break
    if len(used) > 1:                                                           # scene edges: soften the step over a few km, no straight lines
        R = max(6.0, ppd * float(src.get("s2_seam_km", 3.0)) / 111.32)
        edge = (cv2.morphologyEx(sid, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0) & have
        wgt = np.clip(1.0 - cv2.distanceTransform((~edge).astype(np.uint8), cv2.DIST_L2, 5) / R, 0, 1)
        wgt = (wgt * wgt * (3 - 2 * wgt))[None]; hv = have.astype(np.float32)
        blur = np.stack([cv2.GaussianBlur(out[b].astype(np.float32) * hv, (0, 0), R) for b in range(3)]) / (cv2.GaussianBlur(hv, (0, 0), R)[None] + 1e-4)
        out = np.where(have[None], np.clip(out * (1 - wgt) + blur * wgt, 0, 255), out).astype(np.uint8)
    print(f"[dataplate] Sentinel-2 at {ppd} px/degree: {len(used)} scenes, {have.mean() * 100:.0f}% of the area ({', '.join(used[:6])})", flush=True)
    return np.ascontiguousarray(out.transpose(1, 2, 0)), n, w, have.astype(np.float32)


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
    """Degree Heating Weeks at each sampled date from NOAA's ERDDAP (binary netCDF, fetched in chunks of dates), over the plan's
    `region` ({"lat": [north, south], "lon": [west, east]}) or else the ground the move can see"""
    from scipy.io import netcdf_file
    if src.get("region"): (n, s), (w, e) = src["region"]["lat"], src["region"]["lon"]
    step = int(src.get("step_days", 2)); ds = _dates(src["start"], src["end"], step); cubes, days = [], []
    for k in range(0, len(ds), 10):
        a, b = str(ds[k]), str(ds[min(len(ds) - 1, k + 9)])
        q = (f"{ERDDAP}/noaacrwdhwDaily.nc?degree_heating_week%5B({a}T12:00:00Z):{step}:({b}T12:00:00Z)%5D"
             f"%5B({n:.3f}):1:({s:.3f})%5D%5B({w:.3f}):1:({e:.3f})%5D")
        f = os.path.join(cache, f"dhw_{a}_{b}_{step}_{s:.2f}_{w:.2f}_{n:.2f}_{e:.2f}.nc")
        try:
            _get(q, f, tries=6, delay=20)                                       # ERDDAP answers 503 when busy: wait and try again
            nc = netcdf_file(f, "r", mmap=False); v = nc.variables["degree_heating_week"].data.astype(np.float32)
            tt = [np.datetime64(int(t), "s").astype("datetime64[D]") for t in nc.variables["time"].data]
            lat = np.array(nc.variables["latitude"].data, float); lon = np.array(nc.variables["longitude"].data, float); nc.close()
        except Exception as ex:                                                 # then NOAA STAR's daily global files, same product
            print(f"[dataplate] ERDDAP failed for {a}..{b} ({str(ex)[:80]}); using NOAA STAR daily files", flush=True)
            v, tt, lat, lon = _dhw_star(ds[k:k + 10], s, w, n, e, cache)
        v[(v < -100) | (v > 200)] = np.nan; cubes.append(v)
        if lat[0] < lat[-1]: lat, v = lat[::-1], v[:, ::-1]; cubes[-1] = v
        days += [float((d - np.datetime64(src["start"])).astype(int)) for d in tt]
    cube = np.concatenate(cubes)
    if src.get("reef_only"):
        gl = _reef_mask(); rr = np.round((89.975 - lat) / 0.05).astype(int); cc_ = np.round((lon + 179.975) / 0.05).astype(int) % 7200
        reef_grid = gl[rr][:, cc_].astype(np.float32)
    else: reef_grid = None
    return {"cube": cube, "days": np.array(days, np.float32), "lat": lat, "lon": lon, "reef": reef_grid}


def _dhw_star(dates, s, w, n, e, cache):
    """the same daily 5 km DHW from NOAA STAR's global files, cut to the box (north to south, west to east)"""
    import h5py
    r0, r1 = int(round((89.975 - n) / 0.05)), int(round((89.975 - s) / 0.05)) + 1
    c0, c1 = int(round((w + 179.975) / 0.05)), int(round((e + 179.975) / 0.05)) + 1
    out = []
    for d in dates:
        y, ymd = str(d)[:4], str(d).replace("-", "")
        f = _get(f"{STAR}/daily/dhw/{y}/ct5km_dhw_v3.1_{ymd}.nc", os.path.join(cache, f"crw_dhw_{ymd}.nc"), tries=6, delay=20)
        with h5py.File(f, "r") as h:
            v = h["degree_heating_week"][0, r0:r1, c0:c1].astype(np.float32); sc = h["degree_heating_week"].attrs.get("scale_factor", [1.0])[0]
            fill = h["degree_heating_week"].attrs.get("_FillValue", [None])[0]
            if fill is not None: v[v == fill] = np.nan
            out.append(v * float(sc))
    lat = 89.975 - 0.05 * np.arange(r0, r1); lon = -179.975 + 0.05 * np.arange(c0, c1)
    return np.stack(out), [np.datetime64(str(d)) for d in dates], lat, lon


def series(src, box, cache, reef_only=True):
    """the data's own story for a box ({"lat": [n, s], "lon": [w, e]}): mean and 90th percentile DHW over its reef pixels at each
    sampled date. A script's claims about timing ("peaks in March 2024") are checked against this before the plan is approved."""
    D = _crw_dhw_daily(src, 0, 0, 0, 0, cache)
    (n, s), (w, e) = box["lat"], box["lon"]
    ri = (D["lat"] <= n) & (D["lat"] >= s); ci = (D["lon"] >= w) & (D["lon"] <= e)
    sub = D["cube"][:, ri][:, :, ci]
    if reef_only:
        gl = _reef_mask(); rows = np.round((89.975 - D["lat"][ri]) / 0.05).astype(int); cols = np.round((D["lon"][ci] + 179.975) / 0.05).astype(int) % 7200
        m = gl[rows][:, cols]; sub = sub[:, m]
    else: sub = sub.reshape(len(sub), -1)
    out = []
    for d, row in zip(D["days"], sub):
        ok = row[np.isfinite(row)]
        out.append((str(np.datetime64(src["start"]) + int(d)), float(ok.mean()) if ok.size else float("nan"), float(np.percentile(ok, 90)) if ok.size else float("nan"), int(ok.size)))
    return out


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
    # imagery: a pyramid of levels, each used only while it is at least as sharp as the frame needs (never enlarged); the next
    # sharper level dissolves in during the zoom before the coarser one would run out of detail
    us = np.linspace(0, 1, n); need = np.array([111.32 * float(src.get("out_px", 1920)) / _view_at(src, u)["height_km"] for u in us])   # pixels a degree the frame needs
    if src.get("plate_low") == "hls": src = dict(src, plate="hls", orbit=True)          # Blue Marble high up, HLS near the ground
    if src.get("plate_low") == "s2": src = dict(src, plate="s2", orbit=True)            # Blue Marble high up, Sentinel-2 10 m near the ground
    if src.get("plate", "bluemarble") == "hls" and not src.get("orbit"):
        steps = [("hls", p) for p in (450, 900, 1800, 3600)]
    else:
        steps = [("bm", 200)] + ([("s2", p) for p in (900, 2700, 8100)] if src.get("plate") == "s2" else
                                 [("hls", p) for p in (450, 900, 1800, 3600)] if src.get("plate") == "hls" or src.get("orbit") else [])
    if src.get("hls_levels"):                                                    # e.g. [1800]: sharp imagery only for the close-up;
        # above it Blue Marble is shown beyond its own detail (it says so: the frames count as fallback in the gate's warning)
        steps = [st_ for st_ in steps if st_[0] != "hls" or st_[1] in src["hls_levels"]]
    levels = []
    for k, (kind_, ppd_) in enumerate(steps):
        lo_ = 0 if k == 0 else steps[k - 1][1] * 0.75                          # frames that need more than 75% of the coarser level
        if src.get("hls_levels") and kind_ == "hls": lo_ = max(lo_, ppd_ * 0.375)   # close-up only: fetched just where it is used
        if kind_ == "s2": lo_ = max(lo_, ppd_ * 0.25)                            # each Sentinel-2 level only where the frame needs it
        sel = [u for u, q in zip(us, need) if q > lo_ and (k == 0 or True)]
        if not sel or (k and need.max() <= lo_): break
        ex = _extent(src, np.array(sel[:: max(1, len(sel) // 9)] + [sel[-1]]))
        ok_ = None
        if kind_ == "bm": im, n0_, w0_ = _tiles("BlueMarble_ShadedRelief_Bathymetry", *ex, ppd_, cache)
        elif kind_ == "s2": im, n0_, w0_, ok_ = _s2(src, *ex, cache, ppd_)
        else: im, n0_, w0_, ok_ = _hls(src, *ex, cache, ppd_, views_box=_extent(src, np.array([u for u, q in zip(us, need) if q > steps[0][1] * 0.75][::max(1, n // 9)] or [1.0])) if steps[0][0] == "bm" else (s, w, nn, e))
        img_ = im.astype(np.float32) / 255
        if ok_ is not None:                                                    # 4th channel: where HLS has clear data
            # the edge of the sharp imagery (a satellite's swath or tile edge at sea) fades over about a frame-sixtieth instead of
            # showing as a straight line; only inside the clear area, so no empty pixel is ever shown
            sig = max(1.0, ppd_ * 0.6 / 60.0)
            okb = cv2.GaussianBlur(cv2.erode(ok_, np.ones((3, 3), np.uint8), iterations=max(1, int(sig))), (0, 0), sig)
            va_ = np.minimum(okb, ok_)
            # and the edge of the fetched area itself (a level's extent) fades too, over about 8% of its size, so no level ends in
            # a straight line inside a frame
            hh_, ww_ = va_.shape; ramp = max(4.0, 0.08 * min(hh_, ww_))
            yy_ = np.minimum(np.arange(hh_), np.arange(hh_)[::-1])[:, None]; xx_ = np.minimum(np.arange(ww_), np.arange(ww_)[::-1])[None, :]
            va_ = va_ * np.clip(np.minimum(yy_, xx_) / ramp, 0, 1).astype(np.float32)
            img_ = np.dstack([img_, va_])
        levels.append({"ppd": ppd_, "img": img_, "n0": n0_, "w0": w0_})
        if need.max() <= ppd_: break
    print(f"[dataplate] imagery levels: {', '.join(str(L['ppd']) for L in levels)} px/degree; the frame needs {need.min():.0f}-{need.max():.0f}", flush=True)
    scale_rows = []; fallback_rows = []; oob_rows = []
    # data
    kind = src["data"]; total = float((np.datetime64(src["end"]) - np.datetime64(src["start"])).astype(int))
    D = _crw_baa_daily(src, s, w, nn, e, cache) if kind == "crw-baa" else _crw_dhw_daily(src, s, w, nn, e, cache)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OW}x{OH}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-crf", "12", "-preset", "medium", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                            "-color_trc", "bt709", "-color_range", "tv", "-vf", "scale=out_color_matrix=bt709:out_range=tv", dst + ".part.mp4"], stdin=subprocess.PIPE)
    dates = []; glow = float(src.get("glow", 1.2 if kind == "crw-baa" else 0))
    for i in range(n):
        u = i / max(1, n - 1); v = _view_at(src, u); LA, LO, mu = _ortho(v)
        oob_now = []
        q = need[i]; j = next((k for k, L in enumerate(levels) if L["ppd"] >= q), len(levels) - 1)
        def samp(L):
            # minified through a mip chain (each level half the last, area-averaged), so a large image shrunk far does not shimmer
            k = int(max(0, math.floor(math.log2(max(1.0, L["ppd"] / max(q, 1e-6))))))
            pyr = L.setdefault("pyr", [L["img"]])
            while len(pyr) <= k: pyr.append(cv2.resize(pyr[-1], (max(1, pyr[-1].shape[1] // 2), max(1, pyr[-1].shape[0] // 2)), interpolation=cv2.INTER_AREA))
            pp = L["ppd"] / 2 ** k
            mx = (((LO - L["w0"]) % 360) * pp).astype(np.float32); my = ((L["n0"] - LA) * pp).astype(np.float32)
            if pyr[k].shape[2] == 4:                                           # sharp imagery: nothing outside its own area (falls back)
                return cv2.remap(pyr[k], mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            # never mirrored or padded: outside the fetched imagery is constant, and every such pixel is counted (a hard fail)
            hh, ww = pyr[k].shape[:2]; outside = (mx < 0) | (my < 0) | (mx > ww - 1) | (my > hh - 1) | ~np.isfinite(mx)
            if L is levels[0]: oob_now.append(float(outside.mean()))
            return cv2.remap(pyr[k], mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        fb = np.zeros(LA.shape, np.float32)
        def look(jj):
            """level jj, with the next coarser level wherever HLS has no data (open ocean beyond the coast it covers)"""
            im_ = samp(levels[jj])
            if im_.shape[2] == 3: return im_, np.zeros(LA.shape, np.float32)
            va = im_[..., 3:4]; rgb = im_[..., :3]
            if jj > 0 and levels[jj]["ppd"] < float(src.get("hls_open_water_from", 1800)) and levels[0]["ppd"] < levels[jj]["ppd"]:
                # mid-height: the sharp imagery only over land and shallow water (reefs, shelf), never over open deep water, where
                # its partial coverage showed as squares and it adds no detail; depth from Blue Marble's own bathymetry shading
                b0 = samp(levels[0])[..., :3]; bl = b0[..., 0] * 0.2126 + b0[..., 1] * 0.7152 + b0[..., 2] * 0.0722
                sh = np.clip((bl - 0.16) / 0.10, 0, 1); sh = sh * sh * (3 - 2 * sh)
                sh = cv2.resize(cv2.GaussianBlur(cv2.resize(sh, (OW // 8, OH // 8), interpolation=cv2.INTER_AREA), (0, 0), 3), (OW, OH))
                va = va * sh[..., None]
            if jj > 0 and src.get("tone_from", "bluemarble") == "bluemarble":
                # HLS comes in Sentinel-2/Landsat granule squares with nothing around them. Its broad tone is replaced by Blue Marble's
                # using only its own clear pixels (normalised blur), before it meets the fallback, so no square edge survives
                b0 = samp(levels[0])[..., :3]; sg_ = OH / 40.0 / 8; dw = (OW // 8, OH // 8)   # broad tone: about a fortieth of the frame
                v_s = cv2.resize(va[..., 0], dw, interpolation=cv2.INTER_AREA)
                own = cv2.GaussianBlur(cv2.resize(rgb * va, dw, interpolation=cv2.INTER_AREA), (0, 0), sg_) / (cv2.GaussianBlur(v_s, (0, 0), sg_)[..., None] + 1e-4)
                bml = cv2.GaussianBlur(cv2.resize(b0, dw, interpolation=cv2.INTER_AREA), (0, 0), sg_)
                rgb = rgb + cv2.resize(bml - own, (OW, OH), interpolation=cv2.INTER_LINEAR)
            if jj == 0 or va.min() > 0.999: return rgb, np.zeros(LA.shape, np.float32)
            lo_, f_ = look(jj - 1); return rgb * va + lo_ * (1 - va), np.maximum(1 - va[..., 0], f_)
        fr, fb = look(j); used = [levels[j]["ppd"]]
        if j + 1 < len(levels) and q > 0.75 * levels[j]["ppd"]:                 # the sharper level fades in before this one runs out
            wf = (q - 0.75 * levels[j]["ppd"]) / (0.25 * levels[j]["ppd"]); wf = wf * wf * (3 - 2 * wf)
            f2, fb2 = look(j + 1); fr = fr * (1 - wf) + f2 * wf; fb = fb * (1 - wf) + fb2 * wf; used.append(levels[j + 1]["ppd"])
        fallback_rows.append(float((fb > 0.5).mean()))
        if not oob_now: samp(levels[0])                                             # the base level is always checked
        oob_rows.append(max(oob_now))
        scale_rows.append(q / min(used))           # imagery pixel / output pixel when the whole plate height is shown at out_px (above 1 = enlarged)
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
            if src.get("colours") == "crw_alert_from_dhw":
                # NOAA's alert levels from DHW: Alert Level 1 from 4 degree heating weeks, Level 2 from 8; reefs below show faintly
                col = np.zeros(LA.shape + (3,), np.float32); a = np.zeros(LA.shape, np.float32)
                # the faint base steps aside as the camera comes down: below base_fade_km NOAA's 5 km cells would read as blocks
                bfk = src.get("base_fade_km", [1300, 900]); bf = min(1.0, max(0.0, (v["height_km"] - bfk[1]) / (bfk[0] - bfk[1])))
                col[:] = (0.80, 0.95, 1.0); a[:] = 0.45 * bf * bf * (3 - 2 * bf)
                l1 = np.clip((val - 3.5) / 1.0, 0, 1); l2 = np.clip((val - 7.5) / 1.0, 0, 1)
                col = col * (1 - l1[..., None]) + np.array(ALERT[3], np.float32) / 255 * l1[..., None]
                col = col * (1 - l2[..., None]) + np.array(ALERT[4], np.float32) / 255 * l2[..., None]
                a = a + (0.95 - a) * l1
            else:
                col, a = _dhw_rgba(np.clip(val, 0, None))
            a = a * float(src.get("opacity", 0.55)) * np.clip((ok - 0.5) * 2, 0, 1)   # nothing on land or where NOAA has no value
            rfk = src.get("reef_fade_km", [150, 60])                           # close in, NOAA's 5 km pixels would be blocks: the real reef takes over
            a = a * min(1.0, max(0.0, (v["height_km"] - rfk[1]) / (rfk[0] - rfk[1])))
            if src.get("reef_only"):                                           # only NOAA's reef pixels, spread a little to read on a phone
                rf = _sample(D["reef"], D["lat"], D["lon"], LA, LO)
                rf = np.maximum(rf, cv2.GaussianBlur(rf, (0, 0), float(src.get("glow", 1.2)) * 4) * 1.6)
                a = a * np.clip(rf, 0, 1)
            rgba = np.dstack([col * a[..., None], a])
        if src.get("data_fade_km"):                                            # close in, the data steps aside for the real reef
            f0, f1 = src["data_fade_km"]; fa = min(1.0, max(0.0, (v["height_km"] - f1) / (f0 - f1))); rgba = rgba * (fa * fa * (3 - 2 * fa))
        fr = fr * (1 - rgba[..., 3:4]) + rgba[..., :3]
        fr = fr * (0.88 + 0.12 * mu[..., None]) + (1 - mu[..., None]) * np.array([0.05, 0.09, 0.16], np.float32) * 0.6
        # never pitch black after the grade: the darkest water is held at `floor` (share of full scale), in deep-sea blue
        fl = float(src.get("floor", 0.08)); tint = np.array([0.55, 0.85, 1.45], np.float32); tint /= float(tint @ [0.2126, 0.7152, 0.0722])
        lum = fr[..., 0] * 0.2126 + fr[..., 1] * 0.7152 + fr[..., 2] * 0.0722
        fr = fr + np.clip(fl - lum, 0, None)[..., None] * tint
        enc.stdin.write(np.clip(np.nan_to_num(fr) * 255 + 0.5, 0, 255).astype(np.uint8).tobytes())
        dates.append(str(np.datetime64(src["start"]) + int(now)))
    enc.stdin.close(); enc.wait(); os.replace(dst + ".part.mp4", dst)
    with open(dst + ".dates.txt", "w") as f: f.write("\n".join(dates))
    with open(dst + ".scale.txt", "w") as f: f.write("\n".join(f"{x:.4f}" for x in scale_rows))
    with open(dst + ".outside.txt", "w") as f: f.write("\n".join(f"{x:.6f}" for x in oob_rows))   # share of each frame outside the imagery
    with open(dst + ".fallback.txt", "w") as f: f.write("\n".join(f"{x:.4f}" for x in fallback_rows))   # share of each frame shown from coarser imagery
    return dst
