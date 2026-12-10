# When does the Sun set at a spot on the Connecting Ridge, and behind what? Real terrain (LOLA 5 m, 40 m, 80 m south polar grids)
# and the JPL ephemeris. Prints the spot's horizon toward the Sun and lists sunsets: times when the Sun's disc goes behind the terrain.
# usage: python film_sun.py DATA [start y,m,d] [days]        env: CX, CY (map km), HCAM (metres above ground)
import os, sys, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lunar_site as LS
from scipy import ndimage
DATA = sys.argv[1]; START = tuple(int(v) for v in (sys.argv[2] if len(sys.argv) > 2 else "2026,12,1").split(",")); DAYS = float(sys.argv[3]) if len(sys.argv) > 3 else 120
E = lambda k, d: float(os.environ.get(k, d)); CX, CY = E("CX", -11.82), E("CY", -12.54)
def dem(window, full, n, step): p = f"{DATA}/{window}"; return LS.Dem(p if os.path.exists(p) else f"{DATA}/{full}", n, step)
d5 = dem("dem5.npz", "ldem_875s_5m.img", 30336, 0.005); d40 = dem("dem40.npz", "ldem_80s_40m.img", 15200, 0.04); d80 = dem("dem80.npz", "ldem_80s_80m.img", 7600, 0.08)
h0 = float(ndimage.gaussian_filter(d5.cut(CX - 0.1, CX + 0.1, CY - 0.1, CY + 0.1)[0], 3.0)[20, 20]); site = LS.Site(CX, CY, h0 + E("HCAM", 2.0))
def horizon(nb=7200):
    """elevation angle of the terrain skyline (degrees) in nb azimuth bins, azimuth measured in the local frame from +y (Earth side) toward +x"""
    hz = np.full(nb, -90.0); dist = np.zeros(nb)
    for d, half, k, rmin in ((d5, 4.5, 1, 0.03), (d40, 60.0, 1, 4.0), (d80, 300.0, 1, 55.0)):
        h, xs, ys = d.cut(CX - half, CX + half, CY - half, CY + half)
        if k > 1: h = h[::k, ::k]; xs = xs[::k]; ys = ys[::k]
        X, Y = np.meshgrid(xs, ys); r = np.hypot(X - CX, Y - CY); m = r > rmin
        P = site.local(X[m], Y[m], h[m]).astype(np.float64); el = np.degrees(np.arctan2(P[:, 2], np.hypot(P[:, 0], P[:, 1]))); az = np.degrees(np.arctan2(P[:, 0], P[:, 1])) % 360
        b = (az / 360 * nb).astype(int) % nb; o = np.argsort(el); b, el, rr = b[o], el[o], r[m][o]
        better = el > hz[b]; hz[b[better]] = el[better]; dist[b[better]] = rr[better]          # sorted ascending, so the last write per bin is the highest
    return hz, dist
if __name__ == "__main__":
    hz, dist = horizon(); np.save(f"{DATA}/../out/film/work/horizon.npy", np.stack([hz, dist]))
    from skyfield.api import Loader, PlanetaryConstants
    load = Loader(f"{DATA}/spice"); eph = load("de421.bsp"); ts = load.timescale(builtin=True); pc = PlanetaryConstants()
    pc.read_text(load("moon_080317.tf")); pc.read_text(load("pck00008.tpc")); pc.read_binary(load("moon_pa_de421_1900-2050.bpc")); fr = pc.build_frame_named("MOON_ME_DE421")
    obs = eph["moon"] + pc.build_latlon_degrees(fr, site.lat, site.lon); A = np.array([[0, 1.0, 0], [1.0, 0, 0], [0, 0, -1.0]])
    hours = np.arange(0, DAYS * 24, 0.25); t = ts.utc(START[0], START[1], START[2], hours)
    def local(body):
        v = np.array(obs.at(t).observe(eph[body]).apparent().frame_xyz(fr).km).T; d = np.linalg.norm(v, axis=1); u = (v / d[:, None]) @ A.T @ site.B.T; return u, d
    su, sd = local("sun"); eu, ed = local("earth")
    sel = np.degrees(np.arcsin(su[:, 2])); saz = np.degrees(np.arctan2(su[:, 0], su[:, 1])) % 360; eel = np.degrees(np.arcsin(eu[:, 2])); eaz = np.degrees(np.arctan2(eu[:, 0], eu[:, 1])) % 360
    rs = np.degrees(np.arcsin(695700 / sd)); nb = len(hz)
    def frac(el, az, r):           # share of the Sun's disc above the skyline (the skyline taken as flat across the disc)
        hh = np.interp(az, np.arange(nb) * 360 / nb, hz, period=360); x = np.clip((el - hh) / r, -1, 1); return (np.arccos(-x) - (-x) * np.sqrt(1 - x * x)) / np.pi, hh
    f, hh = frac(sel, saz, rs)
    phase = np.degrees(np.arccos(np.clip(np.sum(su * eu, 1), -1, 1)))          # Sun-Moon-Earth angle seen from here; Earth's lit share is (1 - cos(180 - phase)) / 2
    print("site lat %.4f lon %.3f  ground %.1f m" % (site.lat, site.lon, h0))
    for i in range(1, len(f)):
        if f[i - 1] > 0.999 and f[i] < 0.999 or f[i - 1] > 0.0 and f[i] == 0.0:
            j = i; k = min(len(f) - 1, i + 16)
            print(t[i].utc_strftime("%Y-%m-%d %H:%M"), "vis %.2f->%.2f  sun el %.2f az %.1f  skyline %.2f at %.1f km | earth el %.2f az %.1f  earth lit %.0f%%" % (
                f[i - 1], f[i], sel[i], saz[i], hh[i], dist[int(saz[i] / 360 * nb) % nb], eel[i], eaz[i], 50 * (1 - math.cos(math.radians(180 - phase[i])))))
