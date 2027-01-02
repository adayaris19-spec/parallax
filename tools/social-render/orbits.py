# Clean orbits 3D Reel (v1): "One centimetre". A Blender (bpy) scene rendered headless with Cycles on CPU.
# One continuous camera: a satellite over Earth's night side -> a fragment streaks past -> fragments everywhere -> two satellites
# collide (2009) and a debris cloud spreads along their orbits -> Earth wrapped in a thickening shell -> a chaser craft closes on a
# tumbling dead rocket stage (approach only, no capture). Beats, lines and sources: docs/social/reels/orbits-v1.md.
# Textures (public domain): Earth by day = NASA SVS 3615 Blue Marble 8k (earth_8k.jpg); at night = NASA Earth Observatory Black Marble
# 2016 (night_8k.jpg, resized from the 3 km file); stars = NASA SVS 4851 Deep Star Maps 2020 (starmap_2020_4k.exr).
# Satellites, chaser, rocket stage and fragments are procedural and generic (no real vehicle, no logos). "Animation · not to scale".
# Usage: python3 tools/social-render/orbits.py <tex dir> <out frames dir> [--samples S] [--preview] [--at t1,t2,...] [--start N --end M]
import bpy, bmesh, math, sys, os, random
from mathutils import Vector, Quaternion, Matrix, Euler

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
TEX, OUTD = args[0], args[1]
def opt(k, d):
    return type(d)(args[args.index(k) + 1]) if k in args else d
SAMPLES = opt('--samples', 8)
FPS = 24
END = 28.8                                          # the 3D scene; the goal card follows in assembly (orbits.mjs)
# v1.1: the scene is authored in story time (the v1 narration) and warped onto the measured v1.1 narration (QA's fixed lines):
# every keyframe goes through T(), and per-frame code maps a frame's real time back to story time with TO().
WARP = [(0.0, 0.0), (4.1, 4.12), (4.5, 4.35), (7.7, 9.53), (8.2, 9.8), (10.15, 12.1), (13.6, 15.15), (17.0, 18.05), (20.7, 21.71),
        (21.5, 22.35), (26.2, 26.85), (28.8, 30.2)]
def _pl(x, pts):
    if x <= pts[0][0]: return pts[0][1] + (x - pts[0][0])
    for (a0, b0), (a1, b1) in zip(pts, pts[1:]):
        if x <= a1: return b0 + (b1 - b0) * (x - a0) / (a1 - a0)
    return pts[-1][1] + (x - pts[-1][0])
W = lambda t: _pl(t, WARP)                             # story time -> real time
TO = lambda t: _pl(t, [(b, a) for a, b in WARP])       # real time -> story time
T = lambda t: 1 + round(W(t) * FPS)
V = lambda *a: Vector(a)
smooth = lambda x: (lambda u: u * u * (3 - 2 * u))(min(1.0, max(0.0, x)))
def seg(t, a, b): return smooth((t - a) / (b - a))
def lerp(a, b, u): return a + (b - a) * u
T_HIT = 10.15                                       # "collided" (measured narration, orbits.mjs)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.max_bounces = 4
sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transmission_bounces = 2; sc.cycles.transparent_max_bounces = 6; sc.cycles.volume_bounces = 0
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.03; sc.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; sc.cycles.denoising_prefilter = 'ACCURATE'
sc.render.use_persistent_data = True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, 100
sc.render.fps = FPS; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.4
sc.render.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
sc.frame_start, sc.frame_end = 1, T(END) - 1
img = lambda n: bpy.data.images.load(os.path.join(TEX, n))
def keyv(sock, t, v):
    sock.default_value = v; sock.keyframe_insert('default_value', frame=T(t))
def linear(o):
    if o.animation_data and o.animation_data.action:
        act = o.animation_data.action
        curves = act.fcurves if hasattr(act, 'fcurves') else [c for l in act.layers for st in l.strips for cb in st.channelbags for c in cb.fcurves]
        for fc in curves:
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

# ---------- geometry of the story ----------
# Earth's centre is the origin; the orbit plane is XZ; the hook happens above the pole of that plane (+Z), so "up" on screen is radial.
R_E = 100.0; R_O = R_E * (6371 + 776) / 6371      # 776 km: the 2009 collision's altitude (ESA), the one thing here to scale
def orb(a, r=R_O): return V(math.sin(a), 0, math.cos(a)) * r          # a point on the orbit at angle a (radians) from +Z toward +X
SUN_DIR = V(0.76, 0.56, -0.06).normalized()        # from the scene toward the sun: low over the dawn limb, out of frame to the right
A0, AW = math.radians(-9.0), 0.0042                # satellite A: start angle, angular speed (rad/s; not to scale: slow)
def sat_a(t): return orb(A0 + AW * t)
P_HIT = orb(math.radians(-3.6))                    # where the two satellites meet, ahead of A (sunlit)
P_ST = orb(math.radians(52.0), R_O + 1.5)          # the dead rocket stage, over the day side
U_H = P_HIT.normalized(); F_H = V(math.cos(math.radians(-3.6)), 0, -math.sin(math.radians(-3.6))); C_H = F_H.cross(U_H)
U_S = P_ST.normalized(); F_S = V(math.cos(math.radians(52)), 0, -math.sin(math.radians(52)))

# ---------- the camera path (defined first: fragments are kept off it) ----------
def crom(ts, vals, t):
    """Non-uniform Catmull-Rom through (ts, vals) at t (vals: floats or Vectors)."""
    if t <= ts[0]: return vals[0]
    if t >= ts[-1]: return vals[-1]
    i = max(k for k in range(len(ts) - 1) if ts[k] <= t); t0, t1 = ts[i], ts[i + 1]; p0, p1 = vals[i], vals[i + 1]
    m0 = (vals[i + 1] - vals[i - 1]) / (ts[i + 1] - ts[i - 1]) if i > 0 else (p1 - p0) / (t1 - t0)
    m1 = (vals[i + 2] - vals[i]) / (ts[i + 2] - ts[i]) if i + 2 < len(ts) else (p1 - p0) / (t1 - t0)
    h = t1 - t0; u = (t - t0) / h
    return (2 * u**3 - 3 * u**2 + 1) * p0 + (u**3 - 2 * u**2 + u) * h * m0 + (-2 * u**3 + 3 * u**2) * p1 + (u**3 - u**2) * h * m1
U0 = sat_a(0).normalized(); F0 = V(math.cos(A0), 0, -math.sin(A0)); C0 = F0.cross(U0)
def dirn(f, c, u): return (F0 * f + C0 * c + U0 * u).normalized()
# keys: (time, target, direction from target to camera, distance, up vector)
KEYS = [
    (0.0,  lambda t: sat_a(t) + F0 * 0.4 - U0 * 0.3, dirn(0.5, -0.66, 0.42), 7.0),
    (2.6,  lambda t: sat_a(t) + F0 * 0.5 - U0 * 0.4, dirn(0.38, -0.78, 0.45), 6.2),
    (4.6,  lambda t: sat_a(t) + F0 * 1.5 - U0 * 0.8, dirn(0.2, -0.75, 0.6), 9.5),
    (7.4,  lambda t: sat_a(t) + F0 * 5.0 - U0 * 1.2, dirn(-0.45, -0.55, 0.7), 17.0),
    (9.3,  lambda t: P_HIT - F_H * 1.0, dirn(-0.2, -0.55, 0.8), 14.0),
    (10.6, lambda t: P_HIT, dirn(-0.2, -0.55, 0.8), 14.5),
    (13.4, lambda t: P_HIT + F_H * 4.0, dirn(-0.25, -0.6, 0.76), 42.0),
    (16.6, lambda t: P_HIT * 0.5, dirn(-0.1, -0.8, 0.6), 260.0),
    (20.4, lambda t: V(0, 0, 0), V(-0.3, 0.85, 0.43).normalized(), 340.0),
    (23.6, lambda t: P_ST + U_S * 0.5, (F_S.cross(U_S) * 0.75 + U_S * 0.5 - F_S * 0.45).normalized(), 24.0),
    (26.0, lambda t: P_ST - F_S * 2.8 + U_S * 0.6, (F_S.cross(U_S) * 0.85 + U_S * 0.35 - F_S * 0.4).normalized(), 15.0),
    (END,  lambda t: P_ST - F_S * 3.2 + U_S * 0.6, (F_S.cross(U_S) * 0.8 + U_S * 0.3 - F_S * 0.5).normalized(), 13.0),
]
def cam_at(t):
    ts = [k[0] for k in KEYS]
    tg = crom(ts, [k[1](t) for k in KEYS], t)
    dr = crom(ts, [k[2] for k in KEYS], t).normalized()
    ds = math.exp(crom(ts, [math.log(k[3]) for k in KEYS], t))
    return tg + dr * ds, tg
def up_at(t, c):
    return c.normalized()                              # "up" on screen is away from Earth's centre
import numpy as np
CAMPTS = np.array([tuple(cam_at(TO((f - 1) / FPS))[0]) for f in range(T(0), T(END) + 1)], np.float32)
def keep_off(items, rad, rot_at=None):
    """Drops fragments that come within rad of the camera (in the fragments' own moving frame)."""
    if not items: return items
    P = np.array([i[1] for i in items], np.float32); ts = [TO(x / FPS) for x in range(len(CAMPTS))]
    C = CAMPTS if rot_at is None else np.einsum('nji,nj->ni', np.array([np.array(rot_at(t)) for t in ts], np.float32), CAMPTS)
    keep = np.ones(len(P), bool)
    for c in C[::2]: keep &= ((P - c) ** 2).sum(1) > rad * rad
    return [it for it, k in zip(items, keep) if k]

# ---------- sun and world ----------
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 5.0; sun.data.angle = math.radians(0.53); sun.data.color = (1.0, 0.97, 0.93)
sun.rotation_euler = (-SUN_DIR).to_track_quat('-Z', 'Y').to_euler()
w = bpy.data.worlds.new('stars'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); n = nt.nodes; L = nt.links
env = n.new('ShaderNodeTexEnvironment'); env.image = img('starmap_2020_4k.exr')
bg = n.new('ShaderNodeBackground'); bg.inputs['Strength'].default_value = 0.32; L.new(env.outputs['Color'], bg.inputs['Color'])
dim = n.new('ShaderNodeBackground'); dim.inputs['Strength'].default_value = 0.003; L.new(env.outputs['Color'], dim.inputs['Color'])
lp = n.new('ShaderNodeLightPath'); wm = n.new('ShaderNodeMixShader'); o = n.new('ShaderNodeOutputWorld')
L.new(lp.outputs['Is Camera Ray'], wm.inputs['Fac']); L.new(dim.outputs['Background'], wm.inputs[1]); L.new(bg.outputs['Background'], wm.inputs[2]); L.new(wm.outputs['Shader'], o.inputs['Surface'])

def sun_dot(nt, lo, hi, pos=False):
    """Node: maps dot(world normal or position dir, sun) from [lo, hi] to [0, 1]."""
    n = nt.nodes; geo = n.new('ShaderNodeNewGeometry'); dot = n.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
    dot.inputs[1].default_value = tuple(SUN_DIR)
    if pos:
        nr = n.new('ShaderNodeVectorMath'); nr.operation = 'NORMALIZE'; nt.links.new(geo.outputs['Position'], nr.inputs[0]); nt.links.new(nr.outputs['Vector'], dot.inputs[0])
    else: nt.links.new(geo.outputs['Normal'], dot.inputs[0])
    mr = n.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = lo; mr.inputs['From Max'].default_value = hi
    nt.links.new(dot.outputs['Value'], mr.inputs['Value']); return mr.outputs['Result']
def lonlat(nt):
    """Equirectangular UV from object coordinates: u = 0.5 + lon/2pi (lon = atan2(y, x)), v = 0.5 + lat/pi."""
    n, L = nt.nodes, nt.links; tc = n.new('ShaderNodeTexCoord')
    nrm = n.new('ShaderNodeVectorMath'); nrm.operation = 'NORMALIZE'; L.new(tc.outputs['Object'], nrm.inputs[0])
    s = n.new('ShaderNodeSeparateXYZ'); L.new(nrm.outputs['Vector'], s.inputs[0])
    at = n.new('ShaderNodeMath'); at.operation = 'ARCTAN2'; L.new(s.outputs['Y'], at.inputs[0]); L.new(s.outputs['X'], at.inputs[1])
    u = n.new('ShaderNodeMath'); u.operation = 'MULTIPLY_ADD'; L.new(at.outputs[0], u.inputs[0]); u.inputs[1].default_value = 1 / (2 * math.pi); u.inputs[2].default_value = 0.5
    asn = n.new('ShaderNodeMath'); asn.operation = 'ARCSINE'; L.new(s.outputs['Z'], asn.inputs[0])
    v = n.new('ShaderNodeMath'); v.operation = 'MULTIPLY_ADD'; L.new(asn.outputs[0], v.inputs[0]); v.inputs[1].default_value = 1 / math.pi; v.inputs[2].default_value = 0.5
    c = n.new('ShaderNodeCombineXYZ'); L.new(u.outputs[0], c.inputs[0]); L.new(v.outputs[0], c.inputs[1]); return c.outputs[0]

# ---------- Earth: Blue Marble by day (glossy oceans), Black Marble city lights by night, a warm terminator, an atmosphere rim ----------
bpy.ops.mesh.primitive_uv_sphere_add(segments=512, ring_count=256, radius=R_E); earth = bpy.context.active_object; earth.name = 'earth'; bpy.ops.object.shade_smooth()
m = bpy.data.materials.new('earth'); m.use_nodes = True; nt = m.node_tree; n = nt.nodes; L = nt.links; bs = n['Principled BSDF']
uv = lonlat(nt)
day = n.new('ShaderNodeTexImage'); day.image = img('earth_8k.jpg'); day.interpolation = 'Cubic'; L.new(uv, day.inputs['Vector'])
nig = n.new('ShaderNodeTexImage'); nig.image = img(opt('--night', 'night_3km.jpg')); nig.interpolation = 'Cubic'; L.new(uv, nig.inputs['Vector'])
L.new(day.outputs['Color'], bs.inputs['Base Color'])
sep = n.new('ShaderNodeSeparateColor'); L.new(day.outputs['Color'], sep.inputs[0])       # water: blue above red, and dark
wb = n.new('ShaderNodeMath'); wb.operation = 'SUBTRACT'; L.new(sep.outputs[2], wb.inputs[0]); L.new(sep.outputs[0], wb.inputs[1])
wr = n.new('ShaderNodeMapRange'); wr.inputs['From Min'].default_value = 0.02; wr.inputs['From Max'].default_value = 0.08; wr.inputs['To Min'].default_value = 0.85; wr.inputs['To Max'].default_value = 0.32
L.new(wb.outputs[0], wr.inputs['Value']); L.new(wr.outputs['Result'], bs.inputs['Roughness'])
bs.inputs['Specular IOR Level'].default_value = 0.6
iso = n.new('ShaderNodeValToRGB'); iso.color_ramp.elements[0].position = 0.04; iso.color_ramp.elements[0].color = (0, 0, 0, 1); iso.color_ramp.interpolation = 'EASE'
iso.color_ramp.elements[1].position = 1.0; iso.color_ramp.elements[1].color = (1.0, 0.66, 0.32, 1); L.new(nig.outputs['Color'], iso.inputs['Fac'])
night = sun_dot(nt, 0.02, -0.16)
ms = n.new('ShaderNodeMath'); ms.operation = 'MULTIPLY'; ms.inputs[1].default_value = float(opt('--lights', 3.2)); L.new(night, ms.inputs[0])
L.new(iso.outputs['Color'], bs.inputs['Emission Color']); L.new(ms.outputs['Value'], bs.inputs['Emission Strength'])
earth.data.materials.append(m)
# which part of Earth is under the hook: Europe at night, the dawn coming from the east (lat, lon of the point under +Z)
LAT0, LON0 = math.radians(opt('--lat', 47.0)), math.radians(opt('--lon', 8.0))
d0 = V(math.cos(LAT0) * math.cos(LON0), math.cos(LAT0) * math.sin(LON0), math.sin(LAT0))
q1 = d0.rotation_difference(V(0, 0, 1)); north = q1 @ V(0, 0, 1); north_t = (north - V(0, 0, 1) * north.z).normalized()
q2 = north_t.rotation_difference(V(-1, 0, 0) if opt('--north', 0) else V(0, -1, 0))   # north toward -Y: the orbit runs west to east, toward the sun
earth.rotation_mode = 'QUATERNION'; earth.rotation_quaternion = q2 @ q1
# atmosphere: a thin blue limb on the day side, a warm band along the terminator
bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=R_E * float(opt('--atmr', 1.012))); atm = bpy.context.active_object; atm.name = 'atm'; bpy.ops.object.shade_smooth()
ma = bpy.data.materials.new('atm'); ma.use_nodes = True; nt = ma.node_tree; n = nt.nodes; L = nt.links; n.clear()
# each camera ray's closest approach to Earth's centre gives its tangent altitude h; the glow falls off as exp(-h / H)
geo_ = n.new('ShaderNodeNewGeometry')
inc_ = n.new('ShaderNodeVectorMath'); inc_.operation = 'NORMALIZE'; L.new(geo_.outputs['Incoming'], inc_.inputs[0])
crs = n.new('ShaderNodeVectorMath'); crs.operation = 'CROSS_PRODUCT'; L.new(geo_.outputs['Position'], crs.inputs[0]); L.new(inc_.outputs['Vector'], crs.inputs[1])
ln_ = n.new('ShaderNodeVectorMath'); ln_.operation = 'LENGTH'; L.new(crs.outputs['Vector'], ln_.inputs[0])
hh = n.new('ShaderNodeMath'); hh.operation = 'SUBTRACT'; L.new(ln_.outputs['Value'], hh.inputs[0]); hh.inputs[1].default_value = R_E
hm = n.new('ShaderNodeMath'); hm.operation = 'MAXIMUM'; L.new(hh.outputs[0], hm.inputs[0]); hm.inputs[1].default_value = 0.0
hs = n.new('ShaderNodeMath'); hs.operation = 'MULTIPLY'; L.new(hm.outputs[0], hs.inputs[0]); hs.inputs[1].default_value = -1.0 / float(opt('--atmh', 0.09))
ex_ = n.new('ShaderNodeMath'); ex_.operation = 'EXPONENT'; L.new(hs.outputs[0], ex_.inputs[0])
ong = n.new('ShaderNodeMath'); ong.operation = 'LESS_THAN'; L.new(hh.outputs[0], ong.inputs[0]); ong.inputs[1].default_value = 0.0        # rays that hit Earth: a faint haze only
gsub = n.new('ShaderNodeMath'); gsub.operation = 'MULTIPLY_ADD'; L.new(ong.outputs[0], gsub.inputs[0]); gsub.inputs[1].default_value = -1.0; gsub.inputs[2].default_value = 1.0
glow = n.new('ShaderNodeMath'); glow.operation = 'MULTIPLY'; L.new(ex_.outputs[0], glow.inputs[0]); L.new(gsub.outputs[0], glow.inputs[1])
dl = sun_dot(nt, -0.2, 0.3, pos=True)
cr = n.new('ShaderNodeValToRGB'); L.new(dl, cr.inputs['Fac'])
cr.color_ramp.elements[0].position = 0.0; cr.color_ramp.elements[0].color = (0, 0, 0, 1)
e1 = cr.color_ramp.elements.new(0.3); e1.color = (0.9, 0.3, 0.08, 1)
e2 = cr.color_ramp.elements.new(0.5); e2.color = (0.5, 0.5, 0.8, 1)
cr.color_ramp.elements[-1].position = 1.0; cr.color_ramp.elements[-1].color = (0.2, 0.45, 1.0, 1)
cam_only = n.new('ShaderNodeLightPath'); bgeo = n.new('ShaderNodeNewGeometry')
fr = n.new('ShaderNodeMath'); fr.operation = 'SUBTRACT'; fr.inputs[0].default_value = 1.0; L.new(bgeo.outputs['Backfacing'], fr.inputs[1])
mf = n.new('ShaderNodeMath'); mf.operation = 'MULTIPLY'; L.new(glow.outputs[0], mf.inputs[0]); L.new(fr.outputs[0], mf.inputs[1])
mc = n.new('ShaderNodeMath'); mc.operation = 'MULTIPLY'; L.new(mf.outputs[0], mc.inputs[0]); L.new(cam_only.outputs['Is Camera Ray'], mc.inputs[1])
em = n.new('ShaderNodeEmission'); L.new(cr.outputs['Color'], em.inputs['Color'])
es_ = n.new('ShaderNodeMath'); es_.operation = 'MULTIPLY'; es_.inputs[1].default_value = float(opt('--atm', 4.0)); L.new(mc.outputs[0], es_.inputs[0]); L.new(es_.outputs[0], em.inputs['Strength'])
tr = n.new('ShaderNodeBsdfTransparent'); ad = n.new('ShaderNodeAddShader'); o = n.new('ShaderNodeOutputMaterial')
L.new(tr.outputs['BSDF'], ad.inputs[0]); L.new(em.outputs['Emission'], ad.inputs[1]); L.new(ad.outputs['Shader'], o.inputs['Surface'])
atm.data.materials.append(ma); atm.visible_shadow = False; atm.visible_diffuse = False; atm.visible_glossy = False

# ---------- materials: worn, physically based ----------
def oc(nt): return nt.nodes.new('ShaderNodeTexCoord').outputs['Object']
def mat(name, col, metal, rough, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = col; b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.05
    return m
def wear(m, scale, lo, hi, grime=0.82):
    """Uneven roughness (specular breakup) and soft grime from object-space noise; keeps whatever feeds the colour."""
    nt = m.node_tree; n = nt.nodes; L = nt.links; b = n['Principled BSDF']
    wn = n.new('ShaderNodeTexNoise'); wn.inputs['Scale'].default_value = scale; wn.inputs['Detail'].default_value = 10; wn.inputs['Roughness'].default_value = 0.62; L.new(oc(nt), wn.inputs['Vector'])
    rr = n.new('ShaderNodeMapRange'); rr.inputs['From Min'].default_value = 0.35; rr.inputs['From Max'].default_value = 0.7; rr.inputs['To Min'].default_value = lo; rr.inputs['To Max'].default_value = hi
    L.new(wn.outputs['Fac'], rr.inputs['Value']); L.new(rr.outputs['Result'], b.inputs['Roughness'])
    gr = n.new('ShaderNodeMapRange'); gr.inputs['From Min'].default_value = 0.42; gr.inputs['From Max'].default_value = 0.72; gr.inputs['To Min'].default_value = 1.0; gr.inputs['To Max'].default_value = grime
    L.new(wn.outputs['Fac'], gr.inputs['Value'])
    mul = n.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
    src = b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].links else None
    if src: L.new(src, mul.inputs['A'])
    else: mul.inputs['A'].default_value = b.inputs['Base Color'].default_value
    cc = n.new('ShaderNodeCombineColor'); [L.new(gr.outputs['Result'], cc.inputs[i]) for i in range(3)]; L.new(cc.outputs['Color'], mul.inputs['B'])
    L.new(mul.outputs['Result'], b.inputs['Base Color']); return m
def crinkle(m, scale, strength):
    nt = m.node_tree; n = nt.nodes; L = nt.links; b = n['Principled BSDF']
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale * 0.5; nz.inputs['Detail'].default_value = 8; nz.inputs['Distortion'].default_value = 3.0; L.new(oc(nt), nz.inputs['Vector'])
    vo = n.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = scale; L.new(nz.outputs['Color'], vo.inputs['Vector'])
    bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength; bp.inputs['Distance'].default_value = 0.02; L.new(vo.outputs['Distance'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    rr = n.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.08; rr.inputs['To Max'].default_value = 0.34; L.new(nz.outputs['Fac'], rr.inputs['Value']); L.new(rr.outputs['Result'], b.inputs['Roughness'])
    cv = n.new('ShaderNodeMix'); cv.data_type = 'RGBA'; cv.blend_type = 'MULTIPLY'; cv.inputs['Factor'].default_value = 1.0; cv.inputs['A'].default_value = b.inputs['Base Color'].default_value
    cm = n.new('ShaderNodeMapRange'); cm.inputs['To Min'].default_value = 0.7; cm.inputs['To Max'].default_value = 1.12; L.new(vo.outputs['Distance'], cm.inputs['Value'])
    cc = n.new('ShaderNodeCombineColor'); [L.new(cm.outputs['Result'], cc.inputs[i]) for i in range(3)]; L.new(cc.outputs['Color'], cv.inputs['B'])
    L.new(cv.outputs['Result'], b.inputs['Base Color']); return m
def cells(m, scale):
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; br = nt.nodes.new('ShaderNodeTexBrick')
    br.inputs['Scale'].default_value = scale; br.inputs['Mortar Size'].default_value = 0.03; br.offset = 0.0
    br.inputs['Color1'].default_value = (0.03, 0.05, 0.17, 1); br.inputs['Color2'].default_value = (0.04, 0.065, 0.22, 1); br.inputs['Mortar'].default_value = (0.42, 0.43, 0.46, 1)
    nt.links.new(oc(nt), br.inputs['Vector']); nt.links.new(br.outputs['Color'], b.inputs['Base Color']); return m
def panels(m, scale):
    """Panel seams (darker, slightly bumped) on object coordinates."""
    nt = m.node_tree; n = nt.nodes; L = nt.links; b = n['Principled BSDF']
    br = n.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = scale; br.inputs['Mortar Size'].default_value = 0.012; L.new(oc(nt), br.inputs['Vector'])
    bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.35; bp.inputs['Distance'].default_value = 0.01; L.new(br.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    sd = n.new('ShaderNodeMapRange'); sd.inputs['To Min'].default_value = 0.6; sd.inputs['To Max'].default_value = 1.0; L.new(br.outputs['Fac'], sd.inputs['Value'])
    mul = n.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0; mul.inputs['A'].default_value = b.inputs['Base Color'].default_value
    cc = n.new('ShaderNodeCombineColor'); [L.new(sd.outputs['Result'], cc.inputs[i]) for i in range(3)]; L.new(cc.outputs['Color'], mul.inputs['B']); L.new(mul.outputs['Result'], b.inputs['Base Color']); return m
M = {
    'gold': crinkle(mat('gold', (0.86, 0.58, 0.2, 1), 1.0, 0.25), 15.0, 0.55),
    'silver': crinkle(mat('silver', (0.8, 0.8, 0.82, 1), 1.0, 0.22), 13.0, 0.5),
    'white': wear(panels(mat('white', (0.74, 0.74, 0.72, 1), 0.0, 0.45), 2.2), 9.0, 0.3, 0.62),
    'grey': wear(mat('grey', (0.3, 0.3, 0.32, 1), 0.85, 0.38), 16.0, 0.25, 0.55),
    'cell': cells(mat('cell', (0.03, 0.05, 0.16, 1), 0.35, 0.18, coat=1.0), 34.0),
    'frame': wear(mat('frame', (0.5, 0.5, 0.52, 1), 0.9, 0.32), 20.0, 0.22, 0.5),
    'dark': wear(mat('dark', (0.04, 0.04, 0.045, 1), 0.3, 0.5), 12.0, 0.35, 0.7),
    'stage': wear(panels(mat('stage', (0.68, 0.67, 0.63, 1), 0.0, 0.5), 0.9), 3.0, 0.35, 0.75, grime=0.62),
    'nozzle': wear(mat('nozzle', (0.16, 0.12, 0.1, 1), 1.0, 0.42), 6.0, 0.3, 0.65, grime=0.55),
}

def scorch(m, z0, z1, col=(0.045, 0.036, 0.03, 1)):
    """Soot and heat staining toward the engine end (object Z from z0, full, to z1, none), in streaks along the body."""
    nt = m.node_tree; n = nt.nodes; L = nt.links; b = n['Principled BSDF']; src = b.inputs['Base Color'].links[0].from_socket
    tc = n.new('ShaderNodeTexCoord'); sz = n.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sz.inputs[0])
    gr = n.new('ShaderNodeMapRange'); gr.inputs['From Min'].default_value = z0; gr.inputs['From Max'].default_value = z1; L.new(sz.outputs['Z'], gr.inputs['Value'])
    mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (6.0, 6.0, 0.35); L.new(tc.outputs['Object'], mp.inputs['Vector'])
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 8; L.new(mp.outputs['Vector'], nz.inputs['Vector'])
    nr = n.new('ShaderNodeMapRange'); nr.inputs['From Min'].default_value = 0.35; nr.inputs['From Max'].default_value = 0.65; L.new(nz.outputs['Fac'], nr.inputs['Value'])
    f = n.new('ShaderNodeMath'); f.operation = 'MULTIPLY'; f.use_clamp = True; L.new(gr.outputs['Result'], f.inputs[0]); L.new(nr.outputs['Result'], f.inputs[1])
    f2 = n.new('ShaderNodeMath'); f2.operation = 'MAXIMUM'; L.new(f.outputs[0], f2.inputs[0]); f2.inputs[1].default_value = 0.0
    mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L.new(src, mx.inputs['A']); mx.inputs['B'].default_value = col; L.new(f2.outputs[0], mx.inputs['Factor']); L.new(mx.outputs['Result'], b.inputs['Base Color'])
    return m
scorch(M['stage'], -1.0, 4.0)      # unit cylinder coordinates (the body is scaled by 3.2): the lower part is sooted
def part(parent, op, m, scale, loc, rot=(0, 0, 0), **kw):
    op(**kw); o = bpy.context.active_object; o.scale = scale; o.location = loc; o.rotation_euler = rot; o.parent = parent
    o.data.materials.append(M[m]); bpy.ops.object.shade_smooth(); return o
cube, cyl, cone, sph, tor = (bpy.ops.mesh.primitive_cube_add, bpy.ops.mesh.primitive_cylinder_add, bpy.ops.mesh.primitive_cone_add,
                             bpy.ops.mesh.primitive_uv_sphere_add, bpy.ops.mesh.primitive_torus_add)

# ---------- a generic satellite: box bus in gold and silver MLI, two framed solar wings on booms, a dish, thrusters, greebles ----------
def satellite(name, seed, wings=2.6):
    r = random.Random(seed); root = bpy.data.objects.new(name, None); sc.collection.objects.link(root)
    part(root, cube, 'gold', (0.42, 0.55, 0.42), (0, 0, 0), size=1)                              # bus (+Y forward)
    part(root, cube, 'silver', (0.43, 0.2, 0.43), (0, 0.2, 0), size=1)
    part(root, cube, 'white', (0.44, 0.03, 0.44), (0, -0.28, 0), size=1)
    root['pivots'] = []
    for s in (-1, 1):
        part(root, cyl, 'frame', (0.012, 0.012, 0.18), (s * 0.38, 0, 0), (0, math.radians(90), 0), vertices=10)
        pv = bpy.data.objects.new(f'{name}_wing{s}', None); sc.collection.objects.link(pv); pv.parent = root; pv.location = (s * (0.47 + wings / 2), 0, 0)
        part(pv, cube, 'cell', (wings, 0.5, 0.012), (0, 0, 0), size=1)
        part(pv, cube, 'white', (wings * 0.99, 0.49, 0.006), (0, 0, -0.009), size=1)                  # the wing's pale back
        for y_ in (-0.25, 0.25): part(pv, cube, 'frame', (wings + 0.02, 0.015, 0.02), (0, y_, 0), size=1)
        for k in range(5): part(pv, cube, 'frame', (0.015, 0.5, 0.02), (-wings / 2 + k * wings / 4, 0, 0), size=1)
        root['pivots'] = list(root['pivots']) + [pv.name]
    part(root, cyl, 'frame', (0.012, 0.012, 0.2), (0, 0.05, 0.31), vertices=8)
    part(root, sph, 'white', (0.26, 0.26, 0.07), (0, 0.05, 0.43), (math.radians(20), 0, 0), segments=32, ring_count=12)   # dish
    part(root, cyl, 'grey', (0.05, 0.05, 0.06), (0.1, 0.29, 0.1), (math.radians(90), 0, 0), vertices=16)              # star tracker
    for s in (-1, 1):
        for z_ in (-1, 1): part(root, cone, 'nozzle', (0.03, 0.03, 0.04), (s * 0.2, -0.3, z_ * 0.2), (math.radians(90), 0, 0), vertices=12, radius1=1, radius2=0.5, depth=1)
    for k in range(16):
        f = r.choice(((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1))); sz = r.uniform(0.03, 0.08)
        loc = V(*f) * (0.21 + sz / 2) + V(r.uniform(-0.15, 0.15) * (1 - abs(f[0])), r.uniform(-0.2, 0.2), r.uniform(-0.15, 0.15) * (1 - abs(f[2])))
        part(root, cube, r.choice(('grey', 'white', 'silver', 'frame')), (sz, sz * r.uniform(1, 2.2), sz), tuple(loc), size=1)
    return root
def aim(o, fwd, up):
    """Point the object's +Y along fwd, +Z toward up."""
    fwd = fwd.normalized(); x = fwd.cross(up).normalized(); z = x.cross(fwd)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Matrix((x, fwd, z)).transposed().to_quaternion()

# satellite A (the hook): flying along the orbit, wings across the track, lit by the low sun
satA = satellite('satA', 1)
for f in range(T(0), T(14.0) + 1):
    t = TO((f - 1) / FPS); p = sat_a(t); satA.location = p; satA.keyframe_insert('location', frame=f)
aim(satA, V(math.cos(A0), 0, -math.sin(A0)), sat_a(0).normalized()); satA.rotation_quaternion = Quaternion(satA.rotation_quaternion) @ Quaternion((0, 1, 0), math.radians(-18))
satA.keyframe_insert('rotation_quaternion', frame=T(0)); satA.rotation_quaternion = Quaternion(satA.rotation_quaternion) @ Quaternion((0, 1, 0), math.radians(4)); satA.keyframe_insert('rotation_quaternion', frame=T(14))

# ---------- fragments: irregular shards (bent foil, panel chips, cell shards, bolts) ----------
FRAG_M = ['fgold', 'fsilver', 'fwhite', 'fgrey', 'fcell', 'fframe']
for k in ('gold', 'silver', 'white', 'grey', 'cell', 'frame'):
    M['f' + k] = M[k].copy(); _b = M['f' + k].node_tree.nodes['Principled BSDF']; _b.inputs['Metallic'].default_value = min(_b.inputs['Metallic'].default_value, 0.45)
    if not _b.inputs['Roughness'].links: _b.inputs['Roughness'].default_value = 0.5
def shard(bm, r, size, loc, rot):
    """Adds one shard to a bmesh: a jittered, flattened icosphere. Returns its faces."""
    res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    vs = res['verts']; flat = r.choice((0.12, 0.2, 0.35, 0.6, 1.0)); sx, sy = r.uniform(0.5, 1.6), r.uniform(0.5, 1.6)
    for v in vs:
        v.co = V(v.co.x * sx * (1 + r.uniform(-.25, .25)), v.co.y * sy * (1 + r.uniform(-.25, .25)), v.co.z * flat * (1 + r.uniform(-.3, .3))) * size
        v.co = rot @ v.co + loc
    return list({f for v in vs for f in v.link_faces})
import numpy as np
_bm = bmesh.new(); bmesh.ops.create_icosphere(_bm, subdivisions=1, radius=1.0)
ICO_V = np.array([v.co[:] for v in _bm.verts], np.float32); ICO_F = np.array([[v.index for v in f.verts] for f in _bm.faces], np.int32); _bm.free()
def _rotm(rng, n):
    q = rng.normal(size=(n, 4)); q /= np.linalg.norm(q, axis=1, keepdims=True); w, x, y, z = q.T
    return np.stack([np.stack([1 - 2 * (y*y + z*z), 2 * (x*y - z*w), 2 * (x*z + y*w)], -1),
                     np.stack([2 * (x*y + z*w), 1 - 2 * (x*x + z*z), 2 * (y*z - x*w)], -1),
                     np.stack([2 * (x*z - y*w), 2 * (y*z + x*w), 1 - 2 * (x*x + y*y)], -1)], 1)
def frag_obj(name, items, attr=True, smooth_=False):
    """items: [(size, loc, seed)] -> one mesh object of shards (jittered, flattened icosahedra: foil, panel chips, cell shards, bolts),
    a material per shard, and a per-shard random value 'rnd' for reveals. Built with numpy in one go."""
    n = len(items); rng = np.random.default_rng(abs(hash(name)) % 2**32 if not items else items[0][2] + 17)
    size = np.array([i[0] for i in items], np.float32); loc = np.array([i[1] for i in items], np.float32)
    flat = rng.choice([0.12, 0.2, 0.35, 0.6, 1.0], n); sx, sy = rng.uniform(0.5, 1.6, n), rng.uniform(0.5, 1.6, n)
    v = np.broadcast_to(ICO_V, (n,) + ICO_V.shape).copy() * (1 + rng.uniform(-0.28, 0.28, (n, len(ICO_V), 3)))
    v *= np.stack([sx, sy, flat], -1)[:, None, :] * size[:, None, None]
    v = np.einsum('nij,nvj->nvi', _rotm(rng, n), v) + loc[:, None, :]
    f = (ICO_F[None] + (np.arange(n) * len(ICO_V))[:, None, None]).reshape(-1, 3)
    me = bpy.data.meshes.new(name); me.from_pydata(v.reshape(-1, 3).tolist(), [], f.tolist())
    nf = len(ICO_F); mi = rng.choice([0, 0, 1, 1, 2, 2, 3, 3, 4, 5], n)
    me.polygons.foreach_set('material_index', np.repeat(mi, nf).astype(np.int32)); me.polygons.foreach_set('use_smooth', np.full(n * nf, smooth_))
    if attr:
        a = me.attributes.new('rnd', 'FLOAT', 'FACE'); a.data.foreach_set('value', np.repeat(rng.random(n), nf).astype(np.float32))
    me.update(); ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    for k in FRAG_M: me.materials.append(M[k])
    return ob

# the streak: one fragment rushing past the camera on "catastrophic" (about 10 km/s relative, blurred)
streak = frag_obj('streak', [(0.045, (0, 0, 0), 7)], attr=False)
# a sparse field of fragments round A's orbit (beats 1-2), drifting slowly relative to A
random.seed(3); near = []
for i in range(int(opt('--near', 2600))):
    a = A0 + random.uniform(-0.05, 0.16); rr_ = R_O + random.gauss(0, 2.2); y = random.gauss(0, 6.0)
    p = V(math.sin(a) * rr_, y, math.cos(a) * rr_)
    if (p - sat_a(2.0)).length < 1.4: continue
    near.append((random.uniform(0.012, 0.05) * (1 + 2.5 * random.random() ** 6), tuple(p), i))
near = keep_off(near, 2.2, lambda t: Matrix.Rotation(AW * 0.55 * t, 3, 'Y'))
field = frag_obj('field', near)
field.rotation_euler = (0, 0, 0); field.keyframe_insert('rotation_euler', frame=T(0)); field.rotation_euler = (0, AW * 0.55 * END, 0); field.keyframe_insert('rotation_euler', frame=T(END)); linear(field)

# ---------- the 2009 collision: two generic satellites on crossing orbits meet at P_HIT ----------
DB = (F_H * 0.55 + C_H * 0.83).normalized(); DC = (F_H * 0.55 - C_H * 0.83).normalized()   # about 113 degrees apart (crossing orbits)
VS = 7.5                                              # units/s on screen (slowed, not to scale)
satB = satellite('satB', 2, wings=2.0); satC = satellite('satC', 5, wings=1.8)
for s_, d_, up_ in ((satB, DB, U_H), (satC, DC, U_H)):
    aim(s_, d_, up_)
    s_.location = P_HIT - d_ * VS * (T_HIT - 7.2); s_.keyframe_insert('location', frame=T(7.2))
    s_.location = P_HIT - d_ * 0.25; s_.keyframe_insert('location', frame=T(T_HIT)); linear(s_)
    for ob in [s_] + list(s_.children_recursive):
        ob.hide_render = True; ob.keyframe_insert('hide_render', frame=T(6.8)); ob.hide_render = False; ob.keyframe_insert('hide_render', frame=T(6.8) + 1)
        ob.keyframe_insert('hide_render', frame=T(T_HIT)); ob.hide_render = True; ob.keyframe_insert('hide_render', frame=T(T_HIT) + 1)
# the flash: a white-hot core and a point light
def emit_mat(name, col, s=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nn = m.node_tree.nodes; nn.clear()
    e = nn.new('ShaderNodeEmission'); e.inputs['Color'].default_value = col; e.inputs['Strength'].default_value = s; o = nn.new('ShaderNodeOutputMaterial')
    m.node_tree.links.new(e.outputs['Emission'], o.inputs['Surface']); return m, e
sph(radius=1, segments=32, ring_count=16, location=tuple(P_HIT)); flash = bpy.context.active_object
mfl, efl = emit_mat('flash', (1.0, 0.88, 0.7, 1), 60.0); flash.data.materials.append(mfl); flash.visible_shadow = False
for t_, s_ in ((T_HIT - 0.01, 0.001), (T_HIT + 0.06, 0.45), (T_HIT + 0.35, 0.18), (T_HIT + 0.9, 0.001)):
    flash.scale = (s_,) * 3; flash.keyframe_insert('scale', frame=T(t_))
hl = bpy.data.objects.new('hitlight', bpy.data.lights.new('hitlight', 'POINT')); sc.collection.objects.link(hl); hl.location = tuple(P_HIT); hl.data.color = (1, 0.85, 0.65)
for t_, e_ in ((T_HIT - 0.01, 0), (T_HIT + 0.05, 9000), (T_HIT + 1.0, 0)):
    hl.data.energy = e_; hl.data.keyframe_insert('energy', frame=T(t_))
# the debris cloud: two lobes, each carrying on along its parent's path, spreading (separate objects, linear motion)
random.seed(9); CLOUD = []
proto = [frag_obj(f'cproto{k}', [(1.0, (0, 0, 0), 100 + k)], attr=False) for k in range(8)]
for pr in proto: pr.hide_render = True; pr.hide_viewport = True
M['hot'] = M['fgrey'].copy(); _hb = M['hot'].node_tree.nodes['Principled BSDF']
_hb.inputs['Emission Color'].default_value = (1.0, 0.42, 0.1, 1); HOT = _hb.inputs['Emission Strength']
for t_, e_ in ((T_HIT - 0.01, 0.0), (T_HIT + 0.02, 40.0), (T_HIT + 0.5, 10.0), (T_HIT + 1.6, 1.2), (T_HIT + 3.0, 0.0)): keyv(HOT, t_, e_)
hot_proto = [frag_obj(f'hproto{k}', [(1.0, (0, 0, 0), 300 + k)], attr=False) for k in range(3)]
for pr in hot_proto:
    pr.hide_render = True; pr.hide_viewport = True
    for k in range(len(pr.data.materials)): pr.data.materials[k] = M['hot']
sph(radius=1, segments=48, ring_count=24, location=tuple(P_HIT)); shock = bpy.context.active_object
ms_ = bpy.data.materials.new('shock'); ms_.use_nodes = True; nt = ms_.node_tree; n = nt.nodes; L = nt.links; n.clear()
lw_ = n.new('ShaderNodeLayerWeight'); lw_.inputs['Blend'].default_value = 0.35
se_ = n.new('ShaderNodeEmission'); se_.inputs['Color'].default_value = (1.0, 0.72, 0.45, 1); SHOCK = se_.inputs['Strength']
sm_ = n.new('ShaderNodeMath'); sm_.operation = 'POWER'; sm_.inputs[1].default_value = 3.0; L.new(lw_.outputs['Facing'], sm_.inputs[0])
tr_ = n.new('ShaderNodeBsdfTransparent'); mx_ = n.new('ShaderNodeMixShader'); L.new(sm_.outputs[0], mx_.inputs['Fac']); L.new(tr_.outputs['BSDF'], mx_.inputs[1]); L.new(se_.outputs['Emission'], mx_.inputs[2])
o_ = n.new('ShaderNodeOutputMaterial'); L.new(mx_.outputs['Shader'], o_.inputs['Surface']); shock.data.materials.append(ms_); shock.visible_shadow = False
shock.hide_render = True                                                                  # v1.1: read as a solid ball; the flash, hot shards and bloom carry it
for t_, sc_, e_ in ((T_HIT - 0.01, 0.001, 0.0), (T_HIT + 0.03, 0.3, 0.0), (T_HIT + 1.1, 3.4, 0.0)):
    shock.scale = (sc_,) * 3; shock.keyframe_insert('scale', frame=T(t_)); keyv(SHOCK, t_, e_)
for t_, v_ in ((0, 0.4), (T_HIT - 0.3, 0.4), (T_HIT - 0.05, 1.0), (T_HIT + 1.4, 1.0), (T_HIT + 2.0, 0.4)):
    sc.render.motion_blur_shutter = v_; sc.render.keyframe_insert('motion_blur_shutter', frame=T(t_))
for i in range(int(opt('--cloud', 1400))):
    d_ = DB if i % 2 else DC
    v = d_ * VS * random.uniform(0.35, 0.85) + V(random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1)) * random.uniform(0.6, 2.6)
    _tt = np.arange(T(T_HIT), T(END) + 1, 3); _pp = np.array(tuple(P_HIT), np.float32) + np.outer((_tt - T(T_HIT)) / FPS, np.array(tuple(v), np.float32))
    if (((_pp - CAMPTS[_tt - 1]) ** 2).sum(1) < 3.5 ** 2).any(): continue          # never through the lens
    ob = bpy.data.objects.new(f'c{i}', (hot_proto[i % 3] if i % 6 == 0 else proto[i % 8]).data); sc.collection.objects.link(ob); s_ = random.uniform(0.02, 0.07) * (1 + 3 * random.random() ** 8)
    ob.scale = (0.0001,) * 3; ob.location = P_HIT; ob.keyframe_insert('scale', frame=T(T_HIT)); ob.keyframe_insert('location', frame=T(T_HIT))
    ob.scale = (s_,) * 3; ob.keyframe_insert('scale', frame=T(T_HIT) + 1)
    ob.location = P_HIT + v * (END - T_HIT); ob.keyframe_insert('location', frame=T(END))
    ob.rotation_euler = (0, 0, 0); ob.keyframe_insert('rotation_euler', frame=T(T_HIT)); ob.rotation_euler = tuple(random.uniform(-14, 14) for _ in range(3)); ob.keyframe_insert('rotation_euler', frame=T(END))
    linear(ob); CLOUD.append(ob)

# ---------- the shell: fragments in low orbit all round Earth, thickening over time (density exaggerated) ----------
random.seed(21); SHELLS = []
for k, (inc, spin) in enumerate(((0.0, 0.9), (0.9, -0.6), (1.7, 0.7), (2.5, -0.8))):
    items = []
    for i in range(int(opt('--shell', 24000))):
        z = random.uniform(-1, 1); ph = random.uniform(0, 2 * math.pi); rr_ = R_E + 3 + abs(random.gauss(0, 1)) * 11 + random.uniform(0, 4)
        dvec = V(math.sqrt(1 - z * z) * math.cos(ph), math.sqrt(1 - z * z) * math.sin(ph), z) * rr_
        if (dvec - P_ST).length < 6 or (dvec - sat_a(0)).length < 30 or (dvec - P_HIT).length < 20: continue     # keep the close shots clear
        items.append((random.uniform(0.05, 0.13), tuple(dvec), 5000 * k + i))
    items = keep_off(items, 9.0, lambda t, inc=inc, spin=spin: Euler((inc, 0, math.radians(spin * t)), 'XYZ').to_matrix())
    ob = frag_obj(f'shell{k}', items); ob.rotation_mode = 'XYZ'
    ob.rotation_euler = (inc, 0, 0); ob.keyframe_insert('rotation_euler', frame=T(0)); ob.rotation_euler = (inc, 0, math.radians(spin * END)); ob.keyframe_insert('rotation_euler', frame=T(END)); linear(ob)
    SHELLS.append(ob)
# the reveal: shards with rnd above a keyed threshold are transparent; far away, sunlit shards glint (emission on the day side only)
REVEAL, GLINT = [], []
for k in FRAG_M:
    nt = M[k].node_tree; n = nt.nodes; L = nt.links; out = n['Material Output']; surf = out.inputs['Surface'].links[0].from_socket
    at = n.new('ShaderNodeAttribute'); at.attribute_type = 'GEOMETRY'; at.attribute_name = 'rnd'
    th = n.new('ShaderNodeValue'); th.outputs[0].default_value = 1.0; REVEAL.append(th.outputs[0])
    gt = n.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; L.new(at.outputs['Fac'], gt.inputs[0]); L.new(th.outputs[0], gt.inputs[1])
    gl = n.new('ShaderNodeValue'); gl.outputs[0].default_value = 0.0; GLINT.append(gl.outputs[0])
    lit = sun_dot(nt, -0.05, 0.3, pos=True)
    gm = n.new('ShaderNodeMath'); gm.operation = 'MULTIPLY'; L.new(lit, gm.inputs[0]); L.new(gl.outputs[0], gm.inputs[1])
    ge = n.new('ShaderNodeEmission'); ge.inputs['Color'].default_value = (0.95, 0.92, 0.85, 1); L.new(gm.outputs[0], ge.inputs['Strength'])
    ad = n.new('ShaderNodeAddShader'); L.new(surf, ad.inputs[0]); L.new(ge.outputs['Emission'], ad.inputs[1])
    tr = n.new('ShaderNodeBsdfTransparent'); mx = n.new('ShaderNodeMixShader'); L.new(gt.outputs[0], mx.inputs['Fac']); L.new(ad.outputs['Shader'], mx.inputs[1]); L.new(tr.outputs['BSDF'], mx.inputs[2])
    L.new(mx.outputs['Shader'], out.inputs['Surface'])
# shards without the attribute (the satellites use other materials; the streak and cloud protos) read rnd = 0: always shown
for t_, v_ in ((0, 0.0), (14.0, 0.0), (16.5, 0.3), (20.6, 1.0), (21.4, 1.0), (23.0, 0.02), (END, 0.02)):
    for s_ in REVEAL: keyv(s_, t_, v_)
for t_, v_ in ((0, 0.0), (T_HIT, 0.0), (T_HIT + 0.8, 2.0), (14.5, 2.5), (17.5, float(opt('--glint', 6.0))), (21.0, float(opt('--glint', 6.0))), (23.0, 0.0)):
    for s_ in GLINT: keyv(s_, t_, v_)

# ---------- the dead rocket stage, tumbling, and a generic chaser closing on it (approach only; no capture) ----------
stage = bpy.data.objects.new('stage', None); sc.collection.objects.link(stage); stage.location = P_ST
part(stage, cyl, 'stage', (1.2, 1.2, 3.2), (0, 0, 0), vertices=96)
part(stage, cyl, 'dark', (1.205, 1.205, 0.18), (0, 0, 1.6), vertices=96)
part(stage, cone, 'stage', (1.2, 1.2, 0.5), (0, 0, 3.45), vertices=96, radius1=1, radius2=0.55, depth=1)      # dome / adapter
part(stage, cyl, 'grey', (0.66, 0.66, 0.3), (0, 0, 4.0), vertices=64)                                         # payload adapter ring
part(stage, cone, 'nozzle', (0.75, 0.75, 1.3), (0, 0, -3.75), vertices=64, radius1=1, radius2=0.32, depth=1)  # engine bell
part(stage, cyl, 'nozzle', (0.35, 0.35, 0.35), (0, 0, -3.1), vertices=32)
for k in range(4):
    a = k * math.pi / 2 + 0.4
    part(stage, cube, 'silver', (0.5, 0.06, 1.6), (math.cos(a) * 1.22, math.sin(a) * 1.22, -1.0), (0, 0, a), size=1)   # MLI-wrapped tunnels
    part(stage, cyl, 'grey', (0.18, 0.18, 0.3), (math.cos(a + 0.7) * 1.1, math.sin(a + 0.7) * 1.1, -2.9), vertices=16)   # small tanks
for z_ in (-2.6, -0.2, 2.2): part(stage, tor, 'frame', (1, 1, 1), (0, 0, z_), major_radius=1.205, minor_radius=0.03, major_segments=96, minor_segments=8)
stage.rotation_mode = 'QUATERNION'; TUMBLE = V(0.4, 0.75, 0.52).normalized()
for f in range(T(17.0), T(END) + 1):
    t = TO((f - 1) / FPS); stage.rotation_quaternion = Quaternion(TUMBLE, math.radians(float(opt('--tumble', 24.0))) * t) @ Quaternion((1, 0, 0), math.radians(70)); stage.keyframe_insert('rotation_quaternion', frame=f)
chaser = satellite('chaser', 9, wings=1.6); chaser.scale = (1.8, 1.8, 1.8)
part(chaser, cyl, 'grey', (0.12, 0.12, 0.3), (0, 0.46, 0), (math.radians(90), 0, 0), vertices=24)          # capture-mechanism housing
# a robotic capture arm (shoulder, two booms, wrist, three-finger gripper) reaching forward, and a net canister beside it
part(chaser, sph, 'grey', (0.07, 0.07, 0.07), (0.12, 0.3, 0.24), segments=16, ring_count=8)
part(chaser, cyl, 'white', (0.028, 0.028, 0.26), (0.14, 0.42, 0.42), (math.radians(-45), 0, 0), vertices=16)
part(chaser, sph, 'grey', (0.05, 0.05, 0.05), (0.15, 0.6, 0.6), segments=16, ring_count=8)
part(chaser, cyl, 'white', (0.024, 0.024, 0.24), (0.15, 0.82, 0.56), (math.radians(-100), 0, 0), vertices=16)
part(chaser, cyl, 'grey', (0.04, 0.04, 0.05), (0.15, 1.05, 0.52), (math.radians(-100), 0, 0), vertices=16)
for k in range(3):
    a_ = k * 2 * math.pi / 3
    part(chaser, cube, 'frame', (0.012, 0.09, 0.012), (0.15 + 0.035 * math.cos(a_), 1.12, 0.52 + 0.035 * math.sin(a_)), (0, 0, 0), size=1)
part(chaser, cyl, 'silver', (0.09, 0.09, 0.16), (-0.14, 0.38, 0.2), (math.radians(90), 0, 0), vertices=24)         # net canister
part(chaser, cyl, 'dark', (0.075, 0.075, 0.01), (-0.14, 0.54, 0.2), (math.radians(90), 0, 0), vertices=24)
part(chaser, tor, 'frame', (1, 1, 1), (-0.14, 0.54, 0.2), (math.radians(90), 0, 0), major_radius=0.085, minor_radius=0.008, major_segments=24, minor_segments=6)
def chaser_at(t): return P_ST - F_S * lerp(13.0, 6.8, seg(t, 20.5, 28.8)) + U_S * 1.0 - F_S.cross(U_S) * 0.6
for f in range(T(17.0), T(END) + 1):
    t = TO((f - 1) / FPS); chaser.location = chaser_at(t); chaser.keyframe_insert('location', frame=f)
aim(chaser, (P_ST - chaser_at(24)).normalized(), U_S)
# thruster pulses: short faint blue-white jets (stylised)
jets = []
for s in (-1, 1):
    cone(vertices=16, radius1=0.001, radius2=0.08, depth=0.6, location=(s * 0.2, -0.55, 0.2), rotation=(math.radians(90), 0, 0)); j = bpy.context.active_object; j.parent = chaser
    mj, ej = emit_mat(f'jet{s}', (0.55, 0.75, 1.0, 1), 0.0); j.data.materials.append(mj); j.visible_shadow = False; jets.append(ej)
for ej in jets:
    for t0 in (22.2, 24.6, 27.1):
        keyv(ej.inputs['Strength'], t0 - 0.02, 0.0); keyv(ej.inputs['Strength'], t0 + 0.05, 4.0); keyv(ej.inputs['Strength'], t0 + 0.35, 0.0)

# the wings turn to face the sun about their long axis, as real arrays track it
def face_sun(root):
    R = root.rotation_quaternion.to_matrix() if root.rotation_mode == 'QUATERNION' else root.rotation_euler.to_matrix()
    l = R.transposed() @ SUN_DIR; th = math.atan2(-l.y, l.z)
    for nm in root['pivots']: bpy.data.objects[nm].rotation_euler = (th, 0, 0)
for r_ in (satA, satB, satC, chaser): face_sun(r_)
# ---------- cinematic light: a cool rim on the hero objects (light linking), a faint Earthshine fill ----------
def rim_light(name, objs, col, energy, keys):
    li = bpy.data.objects.new(name, bpy.data.lights.new(name, 'SUN')); sc.collection.objects.link(li); li.data.angle = math.radians(3); li.data.color = col
    rx = bpy.data.collections.new(name + '_rx')
    for o in objs: rx.objects.link(o)
    li.light_linking.receiver_collection = rx; li.data.energy = energy; return li
def kids(o): return [c for c in o.children_recursive if c.type == 'MESH']
rimA = rim_light('rimA', kids(satA) + kids(satB) + kids(satC), (0.62, 0.8, 1.0), 6.0, None)
rimS = rim_light('rimS', kids(stage) + kids(chaser), (0.66, 0.82, 1.0), 5.0, None)
es = bpy.data.objects.new('earthshine', bpy.data.lights.new('earthshine', 'SUN')); sc.collection.objects.link(es); es.data.angle = math.radians(40); es.data.color = (0.5, 0.66, 1.0)

# ---------- the camera: one continuous path, computed per frame (non-uniform Catmull-Rom on target, direction and log distance) ----------
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 26; cam.data.clip_start = 0.01; cam.data.clip_end = 6000; cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 36
for f in range(T(0), T(END) + 1):
    t = TO((f - 1) / FPS); c, l = cam_at(t); cam.location = c
    fwd = (l - c).normalized(); up = up_at(t, c); x = fwd.cross(up).normalized(); y = x.cross(fwd)
    cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = Matrix((x, y, -fwd)).transposed().to_quaternion()
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f)
    cam.data.dof.focus_distance = (l - c).length; cam.data.keyframe_insert('dof.focus_distance', frame=f)
    # rim lights: from behind the subject as seen by the camera, a little above
    bk = (c - l).normalized(); rimA.rotation_euler = (bk - up * 0.5).normalized().to_track_quat('-Z', 'Y').to_euler(); rimA.keyframe_insert('rotation_euler', frame=f)
    rimS.rotation_euler = (bk - up * 0.5).normalized().to_track_quat('-Z', 'Y').to_euler(); rimS.keyframe_insert('rotation_euler', frame=f)
    es.rotation_euler = (c.normalized()).to_track_quat('-Z', 'Y').to_euler(); es.keyframe_insert('rotation_euler', frame=f)
    if abs(t - 2.55) < 0.6:                            # the streak: crosses just in front of the camera, right to left
        u = (t - 2.55) / 0.6; streak.location = c + fwd * 1.1 + x * (-u * 7.0) + y * (0.25 - u * 0.5)
        streak.rotation_euler = (t * 30, t * 21, t * 11)
    else: streak.location = V(0, 0, -5000)
    streak.keyframe_insert('location', frame=f); streak.keyframe_insert('rotation_euler', frame=f)
cam.data.dof.use_dof = True
for t_, v_ in ((0, 5.6), (7.0, 11.0), (9.0, 22.0), (14.0, 64.0), (23.0, 64.0), (25.0, 11.0), (END, 11.0)):
    cam.data.dof.aperture_fstop = v_; cam.data.dof.keyframe_insert('aperture_fstop', frame=T(t_))
for t_, e_ in ((0, 0.25), (14, 0.25), (16, 0.0), (22, 0.0), (24, 0.35)):
    es.data.energy = e_; es.data.keyframe_insert('energy', frame=T(t_))
# hide what is far away and finished, so it costs nothing (and isn't seen through the shell)
for ob in [satA] + kids(satA):
    ob.hide_render = False; ob.keyframe_insert('hide_render', frame=T(8.4)); ob.hide_render = True; ob.keyframe_insert('hide_render', frame=T(8.4) + 1)
for ob in [stage, chaser] + kids(stage) + kids(chaser):
    ob.hide_render = True; ob.keyframe_insert('hide_render', frame=T(17.0)); ob.hide_render = False; ob.keyframe_insert('hide_render', frame=T(17.0) + 1)
for ob in CLOUD + [field]:
    ob.hide_render = False; ob.keyframe_insert('hide_render', frame=T(21.0)); ob.hide_render = True; ob.keyframe_insert('hide_render', frame=T(21.0) + 1)

print("BUILD DONE", flush=True)
if "--preview" in args:
    sc.render.resolution_percentage = int(opt("--pct", 25)); sc.cycles.samples = 4; sc.cycles.use_denoising = False; sc.render.use_motion_blur = False
sc.render.use_overwrite = False
sc.render.filepath = os.path.join(OUTD, 'f')
if '--at' in args:
    for t in [float(x) for x in opt('--at', '').split(',')]:
        sc.frame_set(1 + round(t * FPS)); sc.render.filepath = os.path.join(OUTD, f'still_{t:05.2f}s.png'); bpy.ops.render.render(write_still=True)
else:
    sc.frame_start = opt('--start', sc.frame_start); sc.frame_end = opt('--end', sc.frame_end); sc.frame_step = opt('--step', 1)
    bpy.ops.render.render(animation=True)
