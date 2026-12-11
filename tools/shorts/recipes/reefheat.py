# Made plate "reefheat": NOAA Coral Reef Watch's bleaching-level heat stress laid over NASA's Blue Marble, on the true curved Earth
# (orthographic view from space, close enough that the Earth fills the frame), revealed day by day as it happened.
# Only reef pixels are drawn (NOAA CRW Thermal History v3.7 reef mask, packed in data/crw_reef_mask.npz): every reef shows
# faintly first, then takes its alert colour on the date it was hit. Each 5 km reef pixel appears on the first date it reached its year's highest alert level (CRW annual composites carry that date),
# so nothing shows before it happened; only Bleaching Alert Level 1 and above (heat strong enough to bleach coral) is drawn.
# Source spec (plan "sources"):
#   {"kind": "made", "recipe": "reefheat", "years": [2023, 2024, 2025], "lat": -10, "lon": [128, 136], "height_km": 7000,
#    "seconds": 6.0, "hold": [0.08, 0.12]}      hold: share of the plate before the first date and after the last
# Writes a 2160x3840 24 fps MP4 (9:16 at twice the output size, so a full-height window is never enlarged).
import os, subprocess, datetime, urllib.request
import numpy as np, cv2

CRW = "https://www.star.nesdis.noaa.gov/pub/socd/mecb/crw/data/5km/v3.1_op/nc/v1.0/annual/ct5km_baa5-max_v3.1_{y}.nc"
GIBS = ("https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS={layer}"
        "&CRS=EPSG:4326&BBOX={s},{w},{n},{e}&WIDTH={W}&HEIGHT={H}&FORMAT=image/jpeg")
OW, OH, FPS = 2160, 3840, 24
# NOAA's own alert colours, Alert Level 1 to 5 (coralreefwatch.noaa.gov BAA legend)
ALERT = {3: (255, 0, 0), 4: (150, 0, 0), 5: (120, 0, 120), 6: (190, 70, 190), 7: (255, 160, 255)}
R_KM = 6371.0


def _get(url, dst):
    if not os.path.exists(dst):
        subprocess.run(["curl", "-sSfL", "--retry", "4", "-o", dst + ".part", url], check=True); os.replace(dst + ".part", dst)
    return dst


def _crw(y, cache):
    import h5py
    f = h5py.File(_get(CRW.format(y=y), os.path.join(cache, f"crw_baa5-max_{y}.nc")), "r")
    baa = f["bleaching_alert_area"][0]; date = f["date"][0]
    lat = f["lat"][:]; lon = f["lon"][:]
    return baa, date, lat, lon


def _days(d, y0):
    """yyyymmdd -> days since Jan 1 of y0 (nan where missing)"""
    d = d.astype(np.int64); ok = (d > 19000000) & (d < 21001231)
    out = np.full(d.shape, np.nan, np.float32); yy, mm, dd = d // 10000, d // 100 % 100, d % 100
    ym = ((yy[ok] - 1970) * 12 + mm[ok] - 1).astype("datetime64[M]").astype("datetime64[D]") + (dd[ok] - 1).astype("timedelta64[D]")
    v = (ym - np.datetime64(f"{y0}-01-01")).astype(np.float32)
    out[ok] = v; return out


def build(src, dst, cache):
    years = src.get("years", [2023, 2024, 2025]); lat0 = np.radians(src.get("lat", -10.0)); lons = src.get("lon", [128.0, 136.0])
    hkm = float(src.get("height_km", 7000)); secs = float(src.get("seconds", 6.0)); hold = src.get("hold", [0.08, 0.12])
    n = int(round(secs * FPS)); kmpx = hkm / OH
    # the region the view can reach (with margin), from NASA GIBS at about 1 km a pixel
    half = np.degrees(hkm / 2 / R_KM) * 1.15 + 3; s_, n_ = round(np.degrees(lat0) - half), round(np.degrees(lat0) + half)
    w_, e_ = round(min(lons) - half * 0.9), round(max(lons) + half * 0.9); ppd = int(src.get("ppd", 100))
    layer = src.get("layer", "BlueMarble_ShadedRelief_Bathymetry"); tiles = []                                                                  # 10-degree tiles: GIBS refuses very large requests
    for la in range(int(n_), int(s_), -10):
        row = []
        for lo in range(int(w_), int(e_), 10):
            t = cv2.imread(_get(GIBS.format(s=la - 10, w=lo, n=la, e=lo + 10, W=10 * ppd, H=10 * ppd, layer=layer), os.path.join(cache, f"{layer}{ppd}_{la}_{lo}.jpg")))
            row.append(t)
        tiles.append(np.hstack(row))
    bm = np.vstack(tiles); n_ = int(n_); w_ = int(w_)
    bm = cv2.cvtColor(bm, cv2.COLOR_BGR2RGB).astype(np.float32) / 255
    # heat: per pixel the highest level reached so far, and the day it was reached (days since Jan 1 of the first year)
    lev = None; day = None
    for y in years:
        baa, date, lat, lon = _crw(y, cache)
        r0, r1 = np.searchsorted(-lat, -n_), np.searchsorted(-lat, -s_); c0, c1 = np.searchsorted(lon, w_), np.searchsorted(lon, e_)
        b = baa[r0:r1, c0:c1].astype(np.int16); b[b > 7] = 0
        dd = _days(date[r0:r1, c0:c1], years[0])
        if lev is None: lev = np.zeros(b.shape + (len(years),), np.int16); day = np.full(b.shape + (len(years),), np.nan, np.float32); clat, clon = lat[r0:r1], lon[c0:c1]
        k = years.index(y); lev[..., k] = np.where(b >= 3, b, 0); day[..., k] = np.where(b >= 3, dd, np.nan)
    rmz = np.load(os.path.join(os.path.dirname(__file__), "data", "crw_reef_mask.npz"))
    rm = np.unpackbits(rmz["bits"])[:int(np.prod(rmz["shape"]))].reshape(rmz["shape"]).astype(bool)
    gl = np.zeros((3600, 7200), bool); top = int(round((89.975 - float(rmz["lat_top"])) / 0.05)); gl[top:top + rm.shape[0]] = rm
    reef = gl[r0:r1, c0:c1]; lev[~reef] = 0; day[~reef] = np.nan
    total = float((np.datetime64(f"{years[-1]}-12-31") - np.datetime64(f"{years[0]}-01-01")).astype(int))
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OW}x{OH}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-crf", "12", "-preset", "medium", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                            "-color_trc", "bt709", "-color_range", "tv", "-vf", "scale=out_color_matrix=bt709:out_range=tv", dst + ".part.mp4"], stdin=subprocess.PIPE)
    ys, xs = np.mgrid[0:OH, 0:OW].astype(np.float32); X = (xs - OW / 2) * kmpx / R_KM; Y = -(ys - OH / 2) * kmpx / R_KM
    rho = np.sqrt(X * X + Y * Y); c = np.arcsin(np.clip(rho, 0, 1)); sc, cc = np.sin(c), np.cos(c)
    with np.errstate(invalid="ignore", divide="ignore"):
        la = np.arcsin(cc * np.sin(lat0) + np.where(rho > 0, Y * sc * np.cos(lat0) / rho, 0))
    mu = cc                                                                     # cosine of the view angle: a little haze toward the edge
    dates = []
    for i in range(n):
        u = i / max(1, n - 1); lon0 = lons[0] + (lons[1] - lons[0]) * u
        with np.errstate(invalid="ignore", divide="ignore"):
            lo = np.radians(lon0) + np.arctan2(X * sc, rho * np.cos(lat0) * cc - Y * np.sin(lat0) * sc)
        LA, LO = np.degrees(la), (np.degrees(lo) + 540) % 360 - 180
        mx = ((LO - w_) * ppd).astype(np.float32); my = ((n_ - LA) * ppd).astype(np.float32)
        img = cv2.remap(bm, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        # the date this frame stands for
        v = min(1.0, max(0.0, (u - hold[0]) / (1 - hold[0] - hold[1]))); now = v * total
        seen = np.where(day <= now, lev, 0).max(2)
        col = np.zeros(seen.shape + (3,), np.float32); a = np.zeros(seen.shape, np.float32)
        col[reef] = (0.80, 0.95, 1.0); a[reef] = 0.55                          # every reef, before any heat
        for L, rgb in ALERT.items():
            m = seen == L; col[m] = np.array(rgb, np.float32) / 255; a[m] = 0.95
        cx = ((LO - clon[0]) / (clon[1] - clon[0])).astype(np.float32); cy = ((LA - clat[0]) / (clat[1] - clat[0])).astype(np.float32)
        rgba = np.dstack([col * a[..., None], a]); g = float(src.get("glow", 1.2))
        rgba = np.maximum(rgba, cv2.GaussianBlur(rgba, (0, 0), g) * 1.6)
        ov = cv2.remap(rgba, cx, cy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        img = img * (1 - ov[..., 3:4]) + ov[..., :3]
        img = img * (0.88 + 0.12 * mu[..., None]) + (1 - mu[..., None]) * np.array([0.05, 0.09, 0.16], np.float32) * 0.6
        enc.stdin.write(np.clip(img * 255 + 0.5, 0, 255).astype(np.uint8).tobytes())
        dates.append(str(np.datetime64(f"{years[0]}-01-01") + int(now)))
    enc.stdin.close(); enc.wait(); os.replace(dst + ".part.mp4", dst)
    with open(dst + ".dates.txt", "w") as f: f.write("\n".join(dates))
    return dst
