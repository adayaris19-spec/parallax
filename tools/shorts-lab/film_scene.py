# Moon base video 1, film-standard test shot: a base on the Connecting Ridge near the lunar south pole at sunset, 19-22 February 2026,
# with the full Earth over the far mountains. Round 3: one clock for everything. Each frame has a sim time; the clip runs in real time, ramps
# into a time-lapse as a filmed one would (the camera rig brakes, then the interval between frames grows), and ramps back to real time at night.
# The Sun, the Earth, shadows, the rover, its wheels, the thrown soil, beacons and lamps all take their state from that sim time.
# Measured: terrain (LOLA 5 m, 40 m, 80 m south polar grids), the Sun's and Earth's directions and sizes (JPL DE421 + lunar orientation),
#           Earth's clouds for the day (NASA GIBS), hardware shapes (NASA 3D Resources).
# Modelled: everything on the ground under 5 m (craters, rocks, pebbles, tracks, bootprints, fillets), the base layout, weathering,
#           lamps and masts, cables, the regolith's reflectance law, the camera, its exposure and its noise.
# usage: python film_scene.py DATA OUT [first last count]
#   env: STILLF (render clip frame k alone, as a still), TH (hours after the clip's start, for a check view), SPP, SCALE, STAGE, LAMPS (0/1 force), CAMT (camera 0..1)
import os, sys, math, time, numpy as np, bpy, bmesh
from mathutils import Vector, Matrix, Euler
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lunar_site as LS
from scipy import ndimage
DATA, OUT = sys.argv[1], sys.argv[2]; ARGS = sys.argv[3:]; E = lambda k, d: float(os.environ.get(k, d)); t0 = time.time(); os.makedirs(OUT, exist_ok=True)
def log(*a): print(f"[{time.time()-t0:6.1f}s]", *a, flush=True)
CX, CY = E("SITEX", -11.76), E("SITEY", -12.66)            # map km: the camera's spot on the Connecting Ridge, toward its north edge
UTC0 = (2026, 2, 19, 18.0); HOURS = E("HOURS", 84.0); FPS = 24; STAGE = int(E("STAGE", 9)); RNG = np.random.default_rng(20260216)
a_, b_, NF = (int(ARGS[0]), int(ARGS[1]), int(ARGS[2])) if ARGS else (0, 0, 1)
if E("STILLF", -1) >= 0: a_ = b_ = int(E("STILLF", 0)); NF = 120                     # a still is one frame of the clip, at that frame's sim time, without motion blur
DUR = NF / FPS if NF > 1 else 5.0
bpy.ops.wm.read_factory_settings(use_empty=True); scene = bpy.context.scene
def dem(window, full, n, step): p = f"{DATA}/{window}"; return LS.Dem(p if os.path.exists(p) else f"{DATA}/{full}", n, step)
d5 = dem("dem5.npz", "ldem_875s_5m.img", 30336, 0.005); d40 = dem("dem40.npz", "ldem_80s_40m.img", 15200, 0.04); d80 = dem("dem80.npz", "ldem_80s_80m.img", 7600, 0.08)
H5, xs5, ys5 = d5.cut(CX - 2.6, CX + 2.6, CY - 2.6, CY + 2.6); H5s = ndimage.gaussian_filter(H5, 1.6)        # 0.5 m height steps in the 5 m grid are smoothed out (about 8 m)
h0 = float(ndimage.map_coordinates(H5s, [[(CY - ys5[0]) / 0.005], [(CX - xs5[0]) / 0.005]], order=3)[0]); site = LS.Site(CX, CY, h0)

# ---------------------------------------------------------------- sky: Sun and Earth for every frame (JPL ephemeris)
from skyfield.api import Loader, PlanetaryConstants
from skyfield.framelib import itrs
load = Loader(f"{DATA}/spice"); eph = load("de421.bsp"); ts = load.timescale(builtin=True); pc = PlanetaryConstants()
pc.read_text(load("moon_080317.tf")); pc.read_text(load("pck00008.tpc")); pc.read_binary(load("moon_pa_de421_1900-2050.bpc")); fr = pc.build_frame_named("MOON_ME_DE421")
obs = eph["moon"] + pc.build_latlon_degrees(fr, site.lat, site.lon); AM = np.array([[0, 1.0, 0], [1.0, 0, 0], [0, 0, -1.0]])
from scipy.interpolate import PchipInterpolator
def sky_at(hrs):
    t = ts.utc(UTC0[0], UTC0[1], UTC0[2], UTC0[3] + hrs); out = {"t": t}
    for b in ("sun", "earth"):
        v = np.array(obs.at(t).observe(eph[b]).apparent().frame_xyz(fr).km); d = np.linalg.norm(v); out[b] = site.B @ (AM @ (v / d)); out[b + "_d"] = d
    out["earth_rot"] = site.B @ AM @ np.array(fr.rotation_at(t)) @ np.array(itrs.rotation_at(t)).T
    return out
def altaz(u): return math.degrees(math.asin(u[2])), math.degrees(math.atan2(u[0], u[1])) % 360

# ---------------------------------------------------------------- terrain
def ss(x, a, b): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
NEAR = (-75.0, 75.0, -30.0, 240.0); NRES = E("NRES", 0.5)          # local box (m): x across, y toward the Earth side
class Craters:
    """a crater population with the size spread seen on old lunar surfaces: N(>D) = K D^-2 per square metre, most of them worn down (modelled)"""
    def __init__(s, box, dmin, dmax, K, seed):
        r = np.random.default_rng(seed); A = (box[1] - box[0] + 2 * dmax) * (box[3] - box[2] + 2 * dmax); n = r.poisson(K * (dmin ** -2 - dmax ** -2) * A); u = r.random(n)
        s.D = (dmin ** -2 - u * (dmin ** -2 - dmax ** -2)) ** -0.5; s.x = r.uniform(box[0] - dmax, box[1] + dmax, n); s.y = r.uniform(box[2] - dmax, box[3] + dmax, n)
        s.age = r.beta(3.2, 1.1, n)                     # 0 fresh .. 1 worn flat
        log("craters", n, "largest %.1f m" % s.D.max() if n else "")
    def apply(s, H, X, Y, res, keepout=None):
        x0, y0 = X[0, 0], Y[0, 0]; ny, nx = H.shape
        for i in np.where(s.D >= 3 * res)[0]:
            D, a = s.D[i], s.age[i]; R = D / 2; w = int(math.ceil(1.6 * D / res)); ic = int(round((s.x[i] - x0) / res)); jc = int(round((s.y[i] - y0) / res))
            i0, i1, j0, j1 = max(ic - w, 0), min(ic + w + 1, nx), max(jc - w, 0), min(jc + w + 1, ny)
            if i0 >= i1 or j0 >= j1: continue
            if keepout is not None and keepout(s.x[i], s.y[i], D): continue
            rho = np.hypot(X[j0:j1, i0:i1] - s.x[i], Y[j0:j1, i0:i1] - s.y[i]) / R
            z = -D * (0.19 - 0.15 * a) * np.exp(-(rho / 0.78) ** (2.6 - 0.8 * a)) + D * (0.035 - 0.03 * a) * np.exp(-((rho - 1.02) / (0.22 + 0.25 * a)) ** 2)
            H[j0:j1, i0:i1] += (z * (1 - ss(rho, 1.6, 2.2))).astype(np.float32)
def fbm(n, beta, seed):
    r = np.random.default_rng(seed); fy = np.fft.fftfreq(n)[:, None]; fx = np.fft.rfftfreq(n)[None, :]; k = np.sqrt(fx * fx + fy * fy); k[0, 0] = 1
    sp = k ** (-beta / 2) * np.exp(2j * np.pi * r.random(k.shape)); sp[0, 0] = 0; t = np.fft.irfft2(sp, s=(n, n)); return (t / t.std()).astype(np.float32)
T_UND = fbm(1024, 3.0, 5)                           # rolling ground between 1 and 60 m (modelled)
def lola(MXkm, MYkm):
    return ndimage.map_coordinates(H5s, [(MYkm - ys5[0]) / 0.005, (MXkm - xs5[0]) / 0.005], order=3, mode="nearest")
# the local frame is a tangent plane; near the site its x and y are the map's directions to within a fraction of a degree, so map metres = local metres here
def ground_grid(x0, x1, y0, y1, res, crater_sets=(), keepout=None, extra=None):
    nx, ny = int(round((x1 - x0) / res)) + 1, int(round((y1 - y0) / res)) + 1; X, Y = np.meshgrid(x0 + np.arange(nx) * res, y0 + np.arange(ny) * res)
    H = lola(CX + X / 1000, CY + Y / 1000).astype(np.float32) - h0
    H += 0.22 * ndimage.map_coordinates(T_UND, [(Y / 0.12) % 1024, (X / 0.12) % 1024], order=1, mode="wrap")         # +-0.2 m swells, 1-60 m across
    for c in crater_sets: c.apply(H, X, Y, res, keepout)
    if extra is not None: H = extra(H, X, Y, res)
    P = site.local(CX + X / 1000, CY + Y / 1000, H + h0); return X, Y, H, P
CR_BIG = Craters((NEAR[0] - 40, NEAR[1] + 40, NEAR[2] - 40, NEAR[3] + 120), 1.6, 45.0, E("CRK", 0.045), 3)

# ---------------------------------------------------------------- mesh helpers
def grid_mesh(name, P, mats, holes=(), XY=None, smooth=True):
    ny, nx, _ = P.shape; me = bpy.data.meshes.new(name); me.vertices.add(ny * nx); me.vertices.foreach_set("co", np.ascontiguousarray(P, np.float32).reshape(-1))
    idx = np.arange(ny * nx, dtype=np.int32).reshape(ny, nx); q = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
    if holes:
        X, Y = XY; xc = ((X[:-1, :-1] + X[1:, 1:]) / 2).reshape(-1); yc = ((Y[:-1, :-1] + Y[1:, 1:]) / 2).reshape(-1); drop = np.zeros(len(q), bool)
        for h in holes: drop |= h(xc, yc)
        q = q[~drop]
    nq = len(q); me.loops.add(nq * 4); me.loops.foreach_set("vertex_index", q.reshape(-1)); me.polygons.add(nq); me.polygons.foreach_set("loop_start", np.arange(0, nq * 4, 4, dtype=np.int32))
    me.update(calc_edges=True)
    if smooth: me.shade_smooth()
    for m in mats: me.materials.append(m)
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob); log(name, P.shape[:2], "faces", nq); return ob
def N_(nt, kind, **kw):
    n = nt.nodes.new(kind)
    for k, v in kw.items():
        if k.startswith("i_"): n.inputs[k[2:].replace("_", " ")].default_value = v
        else: setattr(n, k, v)
    return n
def L_(nt, a, b): nt.links.new(a, b)
def math_(nt, op, a, b=None, clamp=False):
    n = nt.nodes.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
    for k, v in enumerate((a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[k].default_value = v
        else: L_(nt, v, n.inputs[k])
    return n.outputs[0]
def vmath(nt, op, a, b=None):
    n = nt.nodes.new("ShaderNodeVectorMath"); n.operation = op
    for k, v in enumerate((a, b)):
        if v is None: continue
        if isinstance(v, (tuple, list)): n.inputs[k].default_value = v
        else: L_(nt, v, n.inputs[k])
    return n.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else n.outputs[0]

# ---------------------------------------------------------------- regolith: shape below 1.5 m and its reflectance
SUNV = []                                              # nodes holding the Sun's direction (updated every frame)
def crater_field(nt, P, cell, frac, depth, seed, keep_p=0.45):
    """small craters as a procedural field: at most one crater per random cell, sizes and wear spread widely, most of them old and soft; returns (height, freshness)"""
    v = N_(nt, "ShaderNodeTexVoronoi", voronoi_dimensions="2D", feature="F1", i_Scale=1.0 / cell, i_Randomness=0.85); off = vmath(nt, "ADD", P, (seed * 17.3, seed * 41.1, 0)); L_(nt, off, v.inputs["Vector"])
    sep = N_(nt, "ShaderNodeSeparateColor"); L_(nt, v.outputs["Color"], sep.inputs[0])
    r = math_(nt, "MULTIPLY", math_(nt, "ADD", math_(nt, "MULTIPLY", math_(nt, "POWER", sep.outputs[0], 2.2), frac * 0.85), frac * 0.15), cell)       # radius from 0.15 to 1 x frac cells, small ones commoner
    nb = N_(nt, "ShaderNodeTexNoise", noise_dimensions="2D", i_Scale=2.6 / cell, i_Detail=4.0, i_Roughness=0.6); L_(nt, off, nb.inputs["Vector"])     # outlines and rims broken up
    rho = math_(nt, "DIVIDE", math_(nt, "MULTIPLY", v.outputs["Distance"], cell), math_(nt, "MULTIPLY", r, math_(nt, "ADD", 0.82, math_(nt, "MULTIPLY", nb.outputs[0], 0.36))))
    age = math_(nt, "POWER", sep.outputs[1], 0.35)                                   # 0 fresh .. 1 worn: most are worn
    q = math_(nt, "SUBTRACT", 1.0, math_(nt, "MINIMUM", math_(nt, "POWER", rho, 2.0), 1.0))
    sh = math_(nt, "ADD", math_(nt, "MULTIPLY", age, 0.6), 1.0)                       # worn craters: wider, flatter-bottomed bowls with soft edges
    bowl = math_(nt, "MULTIPLY", math_(nt, "POWER", q, sh), math_(nt, "MULTIPLY", r, math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", 1.0, math_(nt, "MULTIPLY", age, 0.8)), -2 * depth)))
    rr = math_(nt, "DIVIDE", math_(nt, "SUBTRACT", rho, 1.0), math_(nt, "ADD", 0.16, math_(nt, "MULTIPLY", age, 0.3)))
    rimh = math_(nt, "MULTIPLY", math_(nt, "EXPONENT", math_(nt, "MULTIPLY", math_(nt, "MULTIPLY", rr, rr), -1.0)), math_(nt, "MULTIPLY", r, math_(nt, "MULTIPLY", math_(nt, "POWER", math_(nt, "SUBTRACT", 1.0, age), 2.0), 0.09 * depth / 0.15)))
    rimh = math_(nt, "MULTIPLY", rimh, math_(nt, "SUBTRACT", 1.0, math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", rho, 1.3), 4.0, clamp=True)))
    nr2 = N_(nt, "ShaderNodeTexNoise", noise_dimensions="2D", i_Scale=7.0 / cell, i_Detail=3.0); L_(nt, off, nr2.inputs["Vector"]); rimh = math_(nt, "MULTIPLY", rimh, math_(nt, "MULTIPLY", nr2.outputs[0], 1.8))
    floor_ = math_(nt, "MULTIPLY", r, math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", 1.0, math_(nt, "MULTIPLY", age, 0.8)), -2 * depth)); bowl = math_(nt, "MAXIMUM", bowl, math_(nt, "MULTIPLY", floor_, math_(nt, "SUBTRACT", 0.85, math_(nt, "MULTIPLY", age, 0.45))))      # infill: older floors flatter
    keep = math_(nt, "GREATER_THAN", sep.outputs[2], 1.0 - keep_p)
    h = math_(nt, "MULTIPLY", math_(nt, "ADD", bowl, rimh), keep)
    fresh = math_(nt, "MULTIPLY", math_(nt, "MULTIPLY", math_(nt, "POWER", math_(nt, "SUBTRACT", 1.0, age), 3.0), math_(nt, "LESS_THAN", rho, 1.3)), keep)
    return h, fresh
def regolith_material(name="regolith", displace=True, coarse=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = N_(nt, "ShaderNodeOutputMaterial"); geo = N_(nt, "ShaderNodeNewGeometry"); P = geo.outputs["Position"]
    # shape: craters 4 cm to 1.6 m, clods and pebbles, soil grain (all modelled, no texture repeats)
    hs = []; fr = []
    if not coarse:
        for cell, frac, dep, sd in ((2.2, 0.36, 0.11, 1), (0.9, 0.36, 0.12, 2), (0.37, 0.37, 0.12, 3), (0.15, 0.38, 0.12, 4), (0.06, 0.38, 0.11, 5)):
            h, f = crater_field(nt, P, cell, frac, dep, sd, 0.32 if cell < 0.5 else 0.45); hs.append(h); fr.append(f)
    n1 = N_(nt, "ShaderNodeTexNoise", noise_dimensions="2D", i_Scale=0.9, i_Detail=8.0, i_Roughness=0.58); L_(nt, P, n1.inputs["Vector"])
    n2 = N_(nt, "ShaderNodeTexNoise", noise_dimensions="3D", i_Scale=38.0, i_Detail=4.0, i_Roughness=0.7); L_(nt, P, n2.inputs["Vector"])
    def pebbles(scale, keep_p, seed):
        vp = N_(nt, "ShaderNodeTexVoronoi", voronoi_dimensions="2D", feature="F1", i_Scale=scale, i_Randomness=1.0); off_ = vmath(nt, "ADD", P, (seed * 3.7, seed * 9.1, 0)); L_(nt, off_, vp.inputs["Vector"])
        wn = N_(nt, "ShaderNodeTexWhiteNoise", noise_dimensions="3D"); L_(nt, vp.outputs["Position"], wn.inputs["Vector"]); rs = N_(nt, "ShaderNodeSeparateColor"); L_(nt, wn.outputs["Color"], rs.inputs[0])
        cs = N_(nt, "ShaderNodeSeparateColor"); L_(nt, vp.outputs["Color"], cs.inputs[0])
        d = vmath(nt, "SUBTRACT", off_, vp.outputs["Position"]); dx = N_(nt, "ShaderNodeSeparateXYZ"); L_(nt, d, dx.inputs[0])
        ang = math_(nt, "MULTIPLY", rs.outputs[0], math.pi); ca, sa = math_(nt, "COSINE", ang), math_(nt, "SINE", ang)
        u_ = math_(nt, "ADD", math_(nt, "MULTIPLY", dx.outputs[0], ca), math_(nt, "MULTIPLY", dx.outputs[1], sa)); w_ = math_(nt, "SUBTRACT", math_(nt, "MULTIPLY", dx.outputs[1], ca), math_(nt, "MULTIPLY", dx.outputs[0], sa))
        asp = math_(nt, "ADD", 0.4, math_(nt, "MULTIPLY", rs.outputs[1], 0.6)); w_ = math_(nt, "DIVIDE", w_, asp)
        rad_ = math_(nt, "MULTIPLY", math_(nt, "ADD", 0.05, math_(nt, "MULTIPLY", math_(nt, "POWER", cs.outputs[0], 3.0), 0.33)), 1.0 / scale)
        rho_ = math_(nt, "DIVIDE", math_(nt, "SQRT", math_(nt, "ADD", math_(nt, "MULTIPLY", u_, u_), math_(nt, "MULTIPLY", w_, w_))), rad_)
        q_ = math_(nt, "SUBTRACT", 1.0, math_(nt, "MINIMUM", math_(nt, "POWER", rho_, 2.0), 1.0)); q_ = math_(nt, "POWER", q_, math_(nt, "ADD", 0.3, math_(nt, "MULTIPLY", rs.outputs[2], 0.6)))
        hr = math_(nt, "ADD", 0.12, math_(nt, "MULTIPLY", cs.outputs[2], 0.33))                 # height from an eighth to under half the width: most sit half buried
        return math_(nt, "MULTIPLY", math_(nt, "MULTIPLY", q_, math_(nt, "GREATER_THAN", cs.outputs[1], 1.0 - keep_p)), math_(nt, "MULTIPLY", rad_, hr)), cs
    clod1, vps = pebbles(22.0, 0.05, 1); clod2, _cs2 = pebbles(55.0, 0.06, 2); clod = math_(nt, "MAXIMUM", clod1, clod2)
    hsum = math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", n1.outputs[0], 0.5), 0.05)
    for h in hs: hsum = math_(nt, "ADD", hsum, h)
    hsum = math_(nt, "ADD", hsum, math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", n2.outputs[0], 0.5), 0.0016)); hsum = math_(nt, "ADD", hsum, clod)
    if displace:
        dn = N_(nt, "ShaderNodeDisplacement", i_Midlevel=0.0, i_Scale=1.0); L_(nt, hsum, dn.inputs["Height"]); L_(nt, dn.outputs[0], out.inputs["Displacement"])
    # albedo: highland soil, neutral grey with a faint warm cast; patches at 30 m and 2 m; fresh small craters a little brighter (modelled)
    a1 = N_(nt, "ShaderNodeTexNoise", noise_dimensions="2D", i_Scale=0.03, i_Detail=4.0); L_(nt, P, a1.inputs["Vector"])
    a2 = N_(nt, "ShaderNodeTexNoise", noise_dimensions="2D", i_Scale=0.45, i_Detail=6.0); L_(nt, P, a2.inputs["Vector"])
    alb = math_(nt, "MULTIPLY", math_(nt, "ADD", math_(nt, "MULTIPLY", a1.outputs[0], 0.30), 0.85), math_(nt, "ADD", math_(nt, "MULTIPLY", a2.outputs[0], 0.16), 0.92))
    for f in fr: alb = math_(nt, "ADD", alb, math_(nt, "MULTIPLY", f, 0.10))
    if not coarse: alb = math_(nt, "ADD", alb, math_(nt, "MULTIPLY", math_(nt, "GREATER_THAN", clod, 0.0002), math_(nt, "SUBTRACT", vps.outputs[2], 0.45)))
    alb = math_(nt, "MULTIPLY", alb, math_(nt, "ADD", math_(nt, "MULTIPLY", n2.outputs[0], 0.25), 0.875))
    # opposition surge (Hapke form, B0 = 1, h = 0.06) for what the camera sees, from the angle between the view and the Sun
    sunv = N_(nt, "ShaderNodeCombineXYZ"); SUNV.append(sunv)
    cosg = vmath(nt, "DOT_PRODUCT", geo.outputs["Incoming"], sunv.outputs[0])        # Incoming points back toward the viewer
    g = math_(nt, "ARCCOSINE", math_(nt, "MINIMUM", math_(nt, "MAXIMUM", cosg, -1.0), 1.0))
    B = math_(nt, "DIVIDE", 1.0, math_(nt, "ADD", 1.0, math_(nt, "DIVIDE", math_(nt, "TANGENT", math_(nt, "MULTIPLY", g, 0.5)), 0.06)))
    lp = N_(nt, "ShaderNodeLightPath"); surge = math_(nt, "ADD", 1.0, math_(nt, "MULTIPLY", math_(nt, "MULTIPLY", B, lp.outputs["Is Camera Ray"]), 0.9))
    alb = math_(nt, "MULTIPLY", alb, surge)
    col = N_(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY", i_Factor=1.0); col.inputs[6].default_value = (1, 1, 1, 1); col.inputs[7].default_value = (0.205, 0.192, 0.176, 1)
    cv = N_(nt, "ShaderNodeCombineColor"); [L_(nt, alb, cv.inputs[k]) for k in range(3)]; L_(nt, cv.outputs[0], col.inputs[6])
    d = N_(nt, "ShaderNodeBsdfDiffuse", i_Roughness=1.0); L_(nt, col.outputs[2], d.inputs["Color"])
    bm = N_(nt, "ShaderNodeBump", i_Strength=0.25, i_Distance=0.001); L_(nt, n2.outputs[0], bm.inputs["Height"]); L_(nt, bm.outputs[0], d.inputs["Normal"])
    L_(nt, d.outputs[0], out.inputs["Surface"])
    m.displacement_method = "DISPLACEMENT" if displace else "BUMP"; return m
REG = regolith_material(); REGC = regolith_material("regolith_far", displace=False, coarse=True)

# ---------------------------------------------------------------- ground meshes
LAYOUT = {}                                            # filled by the base layout: things that need clear ground
if STAGE >= 3: exec(open(f"{HERE}/film_base.py").read())          # base layout, tracks, bootprints (defines keep_clear, marks)
keep = LAYOUT.get("keepout"); marks = LAYOUT.get("marks")
X, Y, Hn, P = ground_grid(*NEAR, NRES, (CR_BIG,), keep, marks); NEARH = (X[0, 0], Y[0, 0], NRES, Hn.copy())
near = grid_mesh("near", P, [REG]); del X, Y, P
sd = near.modifiers.new("dice", "SUBSURF"); sd.subdivision_type = "CATMULL_CLARK";            # a smooth limit surface: flat 0.5 m facets would show as blocks of light and shadow under a grazing Sun
sd.use_adaptive_subdivision = True; sd.adaptive_space = "PIXEL"; sd.adaptive_pixel_size = E("PIX", 1.0); sd.levels = sd.render_levels = 6
scene.cycles.max_subdivisions = 12; scene.cycles.offscreen_dicing_scale = 8.0
def in_box(b, m=0.0): return lambda x, y: (x > b[0] + m) & (x < b[1] - m) & (y > b[2] + m) & (y < b[3] - m)
# 5 m LOLA out to 2.5 km (smoothed), the near box cut out of it
MID = (-2500.0, 2500.0, -2500.0, 2500.0)
X, Y = np.meshgrid(np.arange(MID[0], MID[1] + 1, 5.0), np.arange(MID[2], MID[3] + 1, 5.0)); Hm = lola(CX + X / 1000, CY + Y / 1000).astype(np.float32) - h0
Hm += 0.22 * ndimage.map_coordinates(T_UND, [(Y / 0.12) % 1024, (X / 0.12) % 1024], order=1, mode="wrap"); CR_BIG.apply(Hm, X, Y, 5.0, keep)
P = site.local(CX + X / 1000, CY + Y / 1000, Hm + h0); grid_mesh("mid", P, [REGC], [in_box(NEAR, NRES), lambda x, y: np.hypot(x, y) > 2500], (X, Y)); del X, Y, P, Hm
def ground_z(x, y):
    """height of the near ground (local metres) at x, y"""
    x0, y0, res, H = NEARH; fi, fj = (x - x0) / res, (y - y0) / res
    return float(ndimage.map_coordinates(H, [[fj], [fi]], order=1)[0]) if (0 <= fi < H.shape[1] - 1 and 0 <= fj < H.shape[0] - 1) else float(np.ravel(lola(np.atleast_1d(CX + x / 1000), np.atleast_1d(CY + y / 1000)))[0] - h0)
# far: a fan toward the Earth side, fine enough for the skyline (40 m grid to 30 km, 80 m beyond), and coarse terrain all round for shadows and bounce light
def fan(name, az0, az1, r0, r1, nr, naz, dem_, sig):
    hh, xs, ys = dem_.cut(*BOX[name]); hh = ndimage.gaussian_filter(hh, sig) if sig else hh
    r = np.exp(np.linspace(math.log(r0), math.log(r1), nr)); a = np.radians(np.linspace(az0, az1, naz)); R_, A_ = np.meshgrid(r, a, indexing="ij")
    MX = CX + R_ * np.sin(A_); MY = CY + R_ * np.cos(A_); Hf = ndimage.map_coordinates(hh, [(MY - ys[0]) / dem_.s, (MX - xs[0]) / dem_.s], order=1, mode="nearest")
    P_ = site.local(MX, MY, Hf); grid_mesh(name, P_, [REGC]); return P_, np.degrees(a)
BOX = {"fan40": (CX - 31, CX + 31, CY - 31, CY + 31), "fan80": (CX - 290, CX + 290, CY - 40, CY + 300)}
FAN = (-42.0, 42.0)
P40, A40 = fan("fan40", -180.0, 180.0, 2.45, 30.0, 420, 3600, d40, 0.6)          # all round to 30 km
P80, A80 = fan("fan80", FAN[0], FAN[1], 29.5, 290.0, 520, 1700, d80, 0.0)          # toward the far mountains
def skyline(P_): return np.degrees(np.arctan2(P_[..., 2], np.hypot(P_[..., 0], P_[..., 1]))).max(0)
SKY_AZ = A80 % 360; SKY_EL = np.maximum(skyline(P80), np.interp(A80, A40, skyline(P40)))      # the skyline seen from the camera's spot toward the Earth side (degrees)
del P40, P80
X, Y, P = None, None, None
hh, xs, ys = d80.cut(CX - 300, CX + 300, CY - 300, CY + 300); k = 5; a, b = (hh.shape[0] // k) * k, (hh.shape[1] // k) * k
hh = hh[:a, :b].reshape(a // k, k, b // k, k).mean((1, 3)); xs = xs[:b].reshape(-1, k).mean(1); ys = ys[:a].reshape(-1, k).mean(1); MX, MY = np.meshgrid(xs, ys)
def outside_fan(x, y):
    r = np.hypot(x - CX, y - CY); az = (np.degrees(np.arctan2(x - CX, y - CY)) + 180) % 360 - 180; return (r < 29.0) | ((r < 289) & (az > FAN[0] + 1) & (az < FAN[1] - 1))
grid_mesh("far", site.local(MX, MY, hh), [REGC], [outside_fan], (MX, MY)); del hh, MX, MY

# ---------------------------------------------------------------- the Sun, the Earth and Earthshine
SUN = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); scene.collection.objects.link(SUN); SUN.data.energy = 1361.0      # W/m2 at the Moon
ESH = bpy.data.objects.new("earthshine", bpy.data.lights.new("earthshine", "SUN")); scene.collection.objects.link(ESH)
def earth_obj():
    ED = 3.0e6; nlat, nlon = 181, 361; la = np.radians(np.linspace(-90, 90, nlat)); lo = np.radians(np.linspace(-180, 180, nlon)); LO, LA = np.meshgrid(lo, la)
    U = np.stack([np.cos(LA) * np.cos(LO), np.cos(LA) * np.sin(LO), np.sin(LA)], -1)
    me = bpy.data.meshes.new("earth"); me.vertices.add(nlat * nlon); me.vertices.foreach_set("co", (U * 1.0).astype(np.float32).reshape(-1))
    idx = np.arange(nlat * nlon, dtype=np.int32).reshape(nlat, nlon); q = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1); nq = (nlat - 1) * (nlon - 1)
    me.loops.add(nq * 4); me.loops.foreach_set("vertex_index", q); me.polygons.add(nq); me.polygons.foreach_set("loop_start", np.arange(0, nq * 4, 4, dtype=np.int32)); me.update(calc_edges=True); me.shade_smooth()
    uv = np.stack([(LO / (2 * np.pi) + 0.5), (LA / np.pi + 0.5)], -1).reshape(-1, 2)[q]; me.uv_layers.new(name="uv").data.foreach_set("uv", uv.astype(np.float32).reshape(-1))
    m = bpy.data.materials.new("earth"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); out = N_(nt, "ShaderNodeOutputMaterial")
    tex = N_(nt, "ShaderNodeTexImage", extension="EXTEND"); day = os.environ.get("EARTHDAY", "2026-02-21"); p = f"{DATA}/earthglobal/earth_{day}.png"
    tex.image = bpy.data.images.load(p if os.path.exists(p) else f"{DATA}/earthglobal/earth_2026-09-06.png"); log("earth image", tex.image.filepath)
    geo = N_(nt, "ShaderNodeNewGeometry"); sunv = N_(nt, "ShaderNodeCombineXYZ"); SUNV.append(sunv)
    lam = math_(nt, "MAXIMUM", vmath(nt, "DOT_PRODUCT", geo.outputs["Normal"], sunv.outputs[0]), 0.0)          # sunlit side only; Earth is lit by the same Sun
    em = N_(nt, "ShaderNodeEmission"); mul = N_(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY", i_Factor=1.0); L_(nt, tex.outputs[0], mul.inputs[6])
    cv = N_(nt, "ShaderNodeCombineColor"); s_ = math_(nt, "MULTIPLY", lam, 1361.0 / math.pi * 1.25); [L_(nt, s_, cv.inputs[k]) for k in range(3)]; L_(nt, cv.outputs[0], mul.inputs[7]); L_(nt, mul.outputs[2], em.inputs["Color"]); em.inputs["Strength"].default_value = 1.0
    L_(nt, em.outputs[0], out.inputs["Surface"]); me.materials.append(m)
    ob = bpy.data.objects.new("earth", me); scene.collection.objects.link(ob); ob.visible_shadow = False; ob.visible_diffuse = False; ob.visible_glossy = False; ob.visible_transmission = False; ob["ED"] = ED; return ob
EARTH = earth_obj()
w = bpy.data.worlds.new("space"); scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs["Color"].default_value = (0, 0, 0, 1); w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.0
def set_sky(hrs):
    sk = sky_at(hrs); s, e = sk["sun"], sk["earth"]
    SUN.rotation_mode = "QUATERNION"; SUN.rotation_quaternion = Vector(s).to_track_quat("Z", "Y"); SUN.data.angle = 2 * math.asin(695700.0 / sk["sun_d"])
    for n in SUNV: n.inputs[0].default_value, n.inputs[1].default_value, n.inputs[2].default_value = (float(v) for v in s)
    ED = EARTH["ED"]; re_ = 6371.0 / sk["earth_d"] * ED; EARTH.matrix_world = Matrix.Translation(Vector(e) * ED) @ Matrix(sk["earth_rot"].tolist()).to_4x4() @ Matrix.Scale(re_, 4)
    # Earthshine: Earth's geometric albedo 0.367, a Lambert-sphere phase law, its disc share above the skyline (far skyline from LOLA, measured at the camera)
    alpha = math.pi - math.acos(max(-1.0, min(1.0, float(np.dot(s, e)))))
    phi = (math.sin(alpha) + (math.pi - alpha) * math.cos(alpha)) / math.pi
    rr = math.degrees(math.asin(6371.0 / sk["earth_d"])); el, az = altaz(e); sky_el = float(np.interp((az + 180) % 360 - 180, (SKY_AZ + 180) % 360 - 180, SKY_EL))
    x = max(-1.0, min(1.0, (el - sky_el) / rr)); vis = (math.acos(-x) - (-x) * math.sqrt(1 - x * x)) / math.pi
    ESH.rotation_mode = "QUATERNION"; ESH.rotation_quaternion = Vector(e).to_track_quat("Z", "Y"); ESH.data.angle = 2 * math.radians(rr); ESH.data.energy = 1361.0 * 0.367 * phi * (6371.0 / sk["earth_d"]) ** 2          # the terrain itself hides the part of Earth's disc that is below the skyline
    ESH.data.color = (0.92, 0.96, 1.0)
    return dict(sun_el=altaz(s)[0], sun_az=altaz(s)[1], earth_el=el, earth_az=az, earth_lit=(1 + math.cos(alpha)) / 2, earth_vis=vis, earthshine=ESH.data.energy, utc=sk["t"].utc_strftime("%Y-%m-%d %H:%M"))

# ---------------------------------------------------------------- base, rover, lamps (film_base.py)
if STAGE >= 3: build_base()

# ---------------------------------------------------------------- camera: a slow lateral glide with a slight rise, as on a slider or a crane arm
cd = bpy.data.cameras.new("cam"); cd.sensor_fit = "VERTICAL"; cd.sensor_height = 36.0; cd.sensor_width = 20.25; cd.lens = E("LENS", 32.0); cd.clip_start = 0.05; cd.clip_end = 2.0e7
cd.dof.use_dof = E("DOF", 1) > 0; cd.dof.aperture_fstop = E("FSTOP", 5.6); cd.dof.aperture_blades = 7
CAM = bpy.data.objects.new("cam", cd); scene.collection.objects.link(CAM); scene.camera = CAM
CAMP0, CAMP1 = Vector((E("CX0", -3.2), E("CY0", 6.0), 0)), Vector((E("CX1", 2.6), E("CY1", 7.4), 0)); CAMH0, CAMH1 = E("CH0", 1.8), E("CH1", 2.4)
YAW0, YAW1, PITCH = E("YAW0", 20.0), E("YAW1", 3.0), E("PITCH", -10.0); FOCUS = E("FOCUS", 25.0)          # round 2: the camera pans left late in the shot, to Earth high over the horizon
def cam_pose(u):
    s = u; e = 3 * s * s - 2 * s * s * s; s = 0.75 * s + 0.25 * e          # nearly constant speed, eased a little at both ends
    p = CAMP0.lerp(CAMP1, s); z = ground_z(p.x, p.y) + CAMH0 + (CAMH1 - CAMH0) * s
    pu = min(1.0, max(0.0, (u - 0.25) / 0.75)); ps = 0.8 * (3 * pu * pu - 2 * pu ** 3) + 0.2 * pu            # the pan starts after the first second and never quite stops
    yaw = math.radians(YAW0 + (YAW1 - YAW0) * ps); pitch = math.radians(PITCH); d = Vector((math.sin(yaw) * math.cos(pitch), math.cos(yaw) * math.cos(pitch), math.sin(pitch)))
    return Vector((p.x, p.y, z)), d.to_track_quat("-Z", "Y")
def set_cam(u):
    CAM.rotation_mode = "QUATERNION"; CAM.location, CAM.rotation_quaternion = cam_pose(u); cd.dof.focus_distance = FOCUS
# ---------------------------------------------------------------- one clock: frame -> sim time (s after 2026-02-19 18:00 UTC)
# Frames 0..TM_F0 run in real time. Then the camera rig brakes at RIG_A (m/s2) on its track while the interval between frames grows to keep its
# on-screen step; once the rig is down to RIG_V1 the interval ramps on (log steps) to 1 h per frame while the shadow crosses the near ground (8-14 h),
# then to a longer interval for the wait until the base goes dark and night falls; the reverse at the end, back to real time from frame TM_F3,
# which comes HOURS after the start. A time-lapse rig moves the camera between exposures, so during the time-lapse the camera shows no blur.
TM_F0, TM_F3, RIG_A, RIG_V1, TM_P1, TM_P1N = E("TM_F0", 40), E("TM_F3", 107), E("RIG_A", 1.5), 0.02, E("TM_P1", 3600.0), E("TM_P1N", 19.0)
def build_time_map():
    global TM_f, TM_t
    df = 0.01; f = np.arange(0, 119 + df / 2, df); P = np.array([list(cam_pose(x / 119)[0]) for x in f])
    S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); dS = np.gradient(S, df)          # the rig's track length (m) and step per frame
    RT = math.log10(1 / FPS); lr = np.full(len(f), RT); k0 = int(round(TM_F0 / df)); k3 = int(round(TM_F3 / df))
    v = np.sqrt(np.maximum((dS[k0] * FPS) ** 2 - 2 * RIG_A * (S - S[k0]), 0)); kd = k0 + int(np.argmax(v[k0:] < RIG_V1)); lr[k0:kd] = np.log10(dS[k0:kd] / v[k0:kd])
    va = np.sqrt(np.maximum((dS[k3] * FPS) ** 2 - 2 * RIG_A * (S[k3] - S), 0)); ka = k3 - int(np.argmax(va[k3::-1] < RIG_V1)) + 1; lr[ka:k3] = np.log10(dS[ka:k3] / va[ka:k3])
    fd, fa, ld, la, p1 = f[kd], f[ka], lr[kd - 1], lr[ka], math.log10(TM_P1)
    def fill(L):
        kn = [fd, fd + 2.5, fd + 6, fd + TM_P1N, fd + TM_P1N + 4, fa - 6, fa - 2.5, fa]; kv = [ld, ld + 1.6, p1, p1 + 0.08, L, L, la + 1.6, la]
        q = lr.copy(); m = (f >= fd) & (f < fa); q[m] = PchipInterpolator(kn, kv)(f[m]); r = 10 ** q
        return np.concatenate([[0], np.cumsum(0.5 * (r[1:] + r[:-1]) * df)])
    from scipy.optimize import brentq
    L = brentq(lambda L: fill(L)[k3] - HOURS * 3600, p1, 6.0); TM_f, TM_t = f, fill(L)
    log("time map: real time to frame %.0f, rig braked by frame %.2f, longest interval %.2f h, back to real time from frame %.2f (hour %.2f)" % (TM_F0, fd, 10 ** L / 3600, TM_F3, TM_t[k3] / 3600))
def sim_t(fr): return float(np.interp(fr, TM_f, TM_t)) if fr >= 0 else fr / FPS
def frame_at(t): return float(np.interp(t, TM_t, TM_f)) if t >= 0 else t * FPS
def rate_at(fr): a, b = max(fr - 0.01, 0.0), min(fr + 0.01, 119.0); return (sim_t(b) - sim_t(a)) / (b - a)
if E("TOPV", 0):                                     # a check view straight down on the base, to measure shadow directions against the Sun's azimuth
    def set_cam(u):
        cd.type = "ORTHO"; cd.ortho_scale = E("TOPW", 70.0); cd.dof.use_dof = False; CAM.location = Vector((E("TOPX", 0.0), E("TOPY", 60.0), 400.0)); CAM.rotation_mode = "QUATERNION"; CAM.rotation_quaternion = (1, 0, 0, 0)

# ---------------------------------------------------------------- render settings
scene.render.engine = "CYCLES"; cy = scene.cycles; cy.device = "CPU"; cy.samples = int(E("SPP", 128)); cy.use_adaptive_sampling = True; cy.adaptive_threshold = E("ADT", 0.012)
cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"; cy.denoising_input_passes = "RGB_ALBEDO_NORMAL"; cy.denoising_prefilter = "ACCURATE"; cy.denoising_quality = "HIGH"
cy.max_bounces = 6; cy.diffuse_bounces = int(E("DIFB", 3)); cy.glossy_bounces = 3; cy.transmission_bounces = 4; cy.caustics_reflective = False; cy.caustics_refractive = False
cy.light_sampling_threshold = 0.0; cy.sample_clamp_indirect = E("CLAMPI", 10.0); scene.render.use_persistent_data = True
sc = E("SCALE", 1.0); scene.render.resolution_x, scene.render.resolution_y = int(1080 * sc), int(1920 * sc); scene.render.resolution_percentage = 100
if E("TOPV", 0): scene.render.resolution_x = scene.render.resolution_y = 1200
if os.environ.get("BORDER"):                                                  # render only a region (fractions x0,x1,y0,y1 from the bottom left), for 1:1 checks
    bx0, bx1, by0, by1 = (float(v) for v in os.environ["BORDER"].split(",")); scene.render.use_border = True; scene.render.use_crop_to_border = True
    scene.render.border_min_x, scene.render.border_max_x, scene.render.border_min_y, scene.render.border_max_y = bx0, bx1, by0, by1
scene.view_settings.view_transform = "Standard"; scene.render.film_transparent = False
scene.render.image_settings.file_format = "OPEN_EXR"; scene.render.image_settings.color_depth = "16" if E("EXRH", 0) else "32"; scene.render.image_settings.exr_codec = "ZIP"
scene.render.fps = FPS
BLUR = E("BLUR", 1) > 0 and NF > 1
if BLUR: scene.render.use_motion_blur = True; scene.render.motion_blur_shutter = 0.5       # a 180-degree shutter
log("scene built")
if E("CHECK", 0) or E("TESTPOLE", 0): exec(open(f"{HERE}/film_physics.py").read(), globals())
if E("TESTPOLE", 0): place_test_pole()
def linear_keys(ob):
    ad = ob.animation_data if hasattr(ob, "animation_data") else None
    if ad and ad.action:
        for fc in getattr(ad.action, "fcurves", []):
            for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
        for ly in getattr(ad.action, "layers", []):
            for sp in ly.strips:
                for cb in sp.channelbags:
                    for fc in cb.fcurves:
                        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
def key_cam(i, t):
    """the shutter is open for 1/48 s of sim time (180 degrees at 24 fps): keys one frame either side hold the pose 1/24 s of sim time away"""
    for j, tj in ((i - 1, t - 1 / FPS), (i + 1, t + 1 / FPS), (i, t)):
        set_cam(frame_at(tj) / 119); CAM.keyframe_insert("location", frame=j); CAM.keyframe_insert("rotation_quaternion", frame=j)
    linear_keys(CAM)
build_time_map()
import json
for i in range(a_, b_ + 1):
    u = E("CAMT", -1) if E("CAMT", -1) >= 0 else i / max(NF - 1, 1); t = E("TH", -1) * 3600 if E("TH", -1) >= 0 else sim_t(i); hrs = t / 3600
    if os.environ.get("THS"): t = float(os.environ["THS"].split(",")[i - a_]) * 3600; hrs = t / 3600          # check views: one frame per listed hour
    st = set_sky(hrs); st.update(sim_t=round(t, 4), rate=round(rate_at(i), 5))
    if BLUR: CAM.animation_data_clear(); key_cam(i, t)
    set_cam(u)
    if "animate" in globals(): animate(i, t, u, st)
    if BLUR: scene.frame_set(i)
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update(); ve = world_to_camera_view(scene, CAM, EARTH.matrix_world.translation); st["earth_screen"] = [round(ve.x, 3), round(1 - ve.y, 3), round(ve.z / 1000, 1)]
    if E("CHECK", 0): physics_frame(i, t, st)
    if E("NORENDER", 0): log("frame", i, st); continue
    scene.render.filepath = f"{OUT}/f_{i:04d}.exr"; bpy.ops.render.render(write_still=True)
    fw = CAM.matrix_world.to_3x3() @ Vector((0, 0, -1)); st.update(frame=i, cam=list(CAM.location), cam_yaw=math.degrees(math.atan2(fw.x, fw.y))); json.dump(st, open(f"{OUT}/f_{i:04d}.json", "w")); log("frame", i, st)
if E("CHECK", 0): physics_report()
