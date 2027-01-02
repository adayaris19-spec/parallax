# "Life beyond Earth" 3D Reel: "Under this ice, there may be an ocean." A Blender (bpy) scene, Cycles on CPU, headless.
# Four shots: (1) low over Europa's cracked ice with Jupiter up ahead; (2) Enceladus's south-pole plumes, backlit, with
# Saturn behind and a generic probe flying through; (3) a dive into Europa's ice and down to a dark ocean and its seafloor;
# (4) a generic flyby spacecraft passing over Europa. Beats, lines and sources: docs/social/reels/life-v1.md.
# Data (public): Europa = USGS Astrogeology Voyager/Galileo SSI global mosaic 500 m (europa_16k.png, europa_8k.png);
# Enceladus = USGS Astrogeology Cassini ISS global mosaic 110 m (enceladus_8k.png); Jupiter = NASA/JPL/SSI Cassini
# cylindrical map PIA07782 (jupiter.png); stars = NASA SVS 4851 (starmap_2020_4k.exr). Saturn, the ridges at close range,
# the plume, the ice interior, the ocean and both spacecraft are procedural. The spacecraft are generic shapes, not real
# vehicles. Everything is "Animation · not to scale"; relief is exaggerated.
# Usage: python3 tools/social-render/life.py <tex dir> <out frames dir> [--samples S] [--preview] [--at t1,t2,...]
#        [--start N --end M --step K]   (frame numbers, 1-based; a re-run skips frames already on disk)
import bpy, math, sys, os, random
import numpy as np
from mathutils import Vector, Matrix, Quaternion

args = sys.argv[1:]
TEX, OUTD = args[0], args[1]
def opt(k, d):
    return type(d)(args[args.index(k) + 1]) if k in args else d
SAMPLES = opt('--samples', 8)
PREVIEW = '--preview' in args
FPS = 24
END = 29.6
SHOTS = [(0.0, 5.2, 'europa'), (5.2, 14.75, 'enceladus'), (14.75, 23.5, 'dive'), (23.5, END, 'flyby')]
T = lambda t: 1 + round(t * FPS)
V = lambda *a: Vector(a)
smooth = lambda x: (lambda u: u * u * (3 - 2 * u))(min(1.0, max(0.0, x)))
def seg(t, a, b):
    return smooth((t - a) / (b - a))
def lerp(a, b, u):
    return a + (b - a) * u
os.makedirs(OUTD, exist_ok=True)

def base_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 4; sc.cycles.transparent_max_bounces = 16; sc.cycles.volume_bounces = 0
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.03
    sc.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; sc.cycles.denoising_prefilter = 'ACCURATE'
    try: sc.cycles.volume_step_rate = 4.0; sc.cycles.volume_biased = True; sc.cycles.volume_max_steps = 256   # ray-marched volumes: much faster here
    except Exception: pass
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    sc.render.resolution_percentage = 25 if PREVIEW else 100
    sc.render.fps = FPS; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.35
    sc.render.image_settings.file_format = 'PNG'
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
    return sc

def img(n, data=False):
    i = bpy.data.images.load(os.path.join(TEX, n))
    if data: i.colorspace_settings.name = 'Non-Color'
    return i

def world_stars(sc, strength=0.35):
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; n = nt.nodes; L = nt.links; n.clear()
    env = n.new('ShaderNodeTexEnvironment'); env.image = img('starmap_2020_4k.exr')
    bg = n.new('ShaderNodeBackground'); bg.inputs['Strength'].default_value = strength; L.new(env.outputs['Color'], bg.inputs['Color'])
    dim = n.new('ShaderNodeBackground'); dim.inputs['Strength'].default_value = 0.0; L.new(env.outputs['Color'], dim.inputs['Color'])
    lp = n.new('ShaderNodeLightPath'); mx = n.new('ShaderNodeMixShader')
    L.new(lp.outputs['Is Camera Ray'], mx.inputs['Fac']); L.new(dim.outputs['Background'], mx.inputs[1]); L.new(bg.outputs['Background'], mx.inputs[2])
    o = n.new('ShaderNodeOutputWorld'); L.new(mx.outputs['Shader'], o.inputs['Surface'])
    return bg

def add_sun(sc, d, energy, color=(1, 1, 1), angle=0.27, name='sun'):
    s = bpy.data.objects.new(name, bpy.data.lights.new(name, 'SUN')); sc.collection.objects.link(s)
    s.data.energy = energy; s.data.color = color; s.data.angle = math.radians(angle)
    s.rotation_euler = (-d.normalized()).to_track_quat('-Z', 'Y').to_euler()
    return s

def lonlat_uv(nt, vec):
    """Equirectangular UV from a direction (object space): u = 0.5 + lon/2pi, v = 0.5 + lat/pi."""
    n, L = nt.nodes, nt.links
    nrm = n.new('ShaderNodeVectorMath'); nrm.operation = 'NORMALIZE'; L.new(vec, nrm.inputs[0])
    s = n.new('ShaderNodeSeparateXYZ'); L.new(nrm.outputs['Vector'], s.inputs[0])
    at = n.new('ShaderNodeMath'); at.operation = 'ARCTAN2'; L.new(s.outputs['Y'], at.inputs[0]); L.new(s.outputs['X'], at.inputs[1])
    u = n.new('ShaderNodeMath'); u.operation = 'MULTIPLY_ADD'; L.new(at.outputs[0], u.inputs[0]); u.inputs[1].default_value = 1 / (2 * math.pi); u.inputs[2].default_value = 0.5
    asn = n.new('ShaderNodeMath'); asn.operation = 'ARCSINE'; L.new(s.outputs['Z'], asn.inputs[0])
    v = n.new('ShaderNodeMath'); v.operation = 'MULTIPLY_ADD'; L.new(asn.outputs[0], v.inputs[0]); v.inputs[1].default_value = 1 / math.pi; v.inputs[2].default_value = 0.5
    c = n.new('ShaderNodeCombineXYZ'); L.new(u.outputs[0], c.inputs[0]); L.new(v.outputs[0], c.inputs[1]); return c.outputs[0]

def dirv(lat, lon):
    la, lo = math.radians(lat), math.radians(lon)
    return V(math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la))

def camera(sc, vfov=58, clip=(0.01, 3e6)):
    c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(c); sc.camera = c
    c.data.sensor_fit = 'VERTICAL'; c.data.angle = math.radians(vfov); c.data.clip_start, c.data.clip_end = clip
    return c

def key_camera(sc, cam, f0, f1, fn):
    """fn(t) -> (location, look-at point, roll radians[, vfov]). Keys every frame of [f0, f1] (+1 for blur)."""
    cam.rotation_mode = 'QUATERNION'
    for f in range(f0 - 1, f1 + 2):
        r = fn((f - 1) / FPS); loc, tgt, roll = r[:3]
        upv = r[4] if len(r) > 4 else (loc.normalized() if loc.length > 1000 else V(0, 0, 1))   # over a moon: its local up
        d = (tgt - loc).normalized(); xr = d.cross(upv).normalized(); yu = xr.cross(d)
        q = Matrix((xr, yu, -d)).transposed().to_quaternion() @ Quaternion((0, 0, 1), roll)
        cam.location = loc; cam.rotation_quaternion = q
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f)
        if len(r) > 3:
            cam.data.angle = math.radians(r[3]); cam.data.keyframe_insert('lens', frame=f)

# ---------------------------------------------------------------- procedural ice ridges (numpy)
RNG = np.random.default_rng(35)
class Ridges:
    """Europa-style lineae on a local tangent plane (km): double ridges with a central trough, wide dark bands,
    fine hummocky noise. Heights in km, already exaggerated (x3, 'relief exaggerated')."""
    def __init__(self, n=200, span=360.0, seed=35):
        r = np.random.default_rng(seed)
        self.p = r.uniform(-span, span, (n, 2)); a = r.uniform(0, np.pi, n)
        # most lineae follow two families of directions, as on Europa's trailing hemisphere
        fam = r.integers(0, 3, n); a = np.where(fam == 0, 0.35 + r.normal(0, .12, n), np.where(fam == 1, 1.9 + r.normal(0, .15, n), a))
        self.d = np.stack([np.cos(a), np.sin(a)], 1); self.k = r.normal(0, 0.0012, n)          # slight curvature
        self.w = r.uniform(0.6, 2.2, n) * np.where(r.random(n) < 0.15, 3.0, 1.0)               # half-spacing of the twin crests
        self.h = r.uniform(0.35, 0.9, n)                                                         # ~120-300 m real, x3
        self.band = r.random(n) < 0.3                                                            # some are wide dark bands
        self.ph = r.uniform(0, 2 * np.pi, (6,)); self.fa = r.uniform(0, np.pi, 6)
    def height(self, x, y):
        h = np.zeros_like(x); ridge = np.zeros_like(x); dark = np.zeros_like(x)
        for i in range(len(self.w)):
            dx, dy = x - self.p[i, 0], y - self.p[i, 1]
            along = dx * self.d[i, 0] + dy * self.d[i, 1]
            s = -dx * self.d[i, 1] + dy * self.d[i, 0] - self.k[i] * along ** 2
            a = np.abs(s); w = self.w[i]
            if self.band[i]:
                b = np.exp(-(a / (w * 3.0)) ** 4); h -= 0.08 * b; dark += 0.7 * b
            else:
                c = np.exp(-((a - w) / (0.45 * w)) ** 2) * self.h[i]; t = np.exp(-(a / (0.35 * w)) ** 2) * self.h[i] * 0.55
                h += c - t; ridge = np.maximum(ridge, np.exp(-((a - w) / (0.9 * w)) ** 2)); dark += 0.5 * np.exp(-(a / (2.2 * w)) ** 2)
        for j in range(6):                                                                       # hummocks
            ca, sa = math.cos(self.fa[j]), math.sin(self.fa[j]); f = 0.35 * (1.7 ** j)
            h += 0.018 / (1.6 ** j) * np.sin(f * (x * ca + y * sa) + self.ph[j])
        return h, np.clip(ridge, 0, 1), np.clip(dark, 0, 1)

def tangent_frame(site):
    up = site.normalized(); e = V(0, 0, 1).cross(up).normalized(); nn = up.cross(e)
    return up, e, nn                                                                              # up, east, north

def ice_patch(sc, R, site, fwd_az, x0, x1, nx, ny, widen, mat, ridges, rows_geom=True, name='patch', near=0.0):
    """A curved patch of Europa's surface in front of the camera path: local x (km) along azimuth fwd_az from site."""
    up, e, nn = tangent_frame(site)
    fx = e * math.sin(fwd_az) + nn * math.cos(fwd_az); fy = up.cross(fx)
    if rows_geom:
        xs = x0 + (x1 - x0) * (np.geomspace(1, 200, nx) - 1) / 199
    else:
        xs = np.linspace(x0, x1, nx)
    X = np.repeat(xs[:, None], ny, 1)
    half = widen[0] + widen[1] * np.maximum(0, X - near)
    Y = np.linspace(-1, 1, ny)[None, :] * half
    h, rg, dk = ridges.height(X, Y)
    # place on the sphere: tangent point -> normalized * (R + h)
    P = (np.array(site.normalized())[None, None, :] * R + X[..., None] * np.array(fx)[None, None, :] + Y[..., None] * np.array(fy)[None, None, :])
    nrm = np.linalg.norm(P, axis=2, keepdims=True); P = P / nrm * (R + h[..., None])
    verts = P.reshape(-1, 3)
    ii, jj = np.meshgrid(np.arange(nx - 1), np.arange(ny - 1), indexing='ij')
    a = (ii * ny + jj).ravel(); faces = np.stack([a, a + ny, a + ny + 1, a + 1], 1)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(verts)); me.vertices.foreach_set('co', verts.astype(np.float32).ravel())
    me.loops.add(faces.size); me.loops.foreach_set('vertex_index', faces.astype(np.int32).ravel())
    me.polygons.add(len(faces)); me.polygons.foreach_set('loop_start', (np.arange(len(faces)) * 4).astype(np.int32)); me.polygons.foreach_set('loop_total', np.full(len(faces), 4, np.int32))
    me.update(); me.validate()
    for nm, arr in (('ridge', rg), ('dark', dk)):
        at = me.attributes.new(nm, 'FLOAT', 'POINT'); at.data.foreach_set('value', arr.astype(np.float32).ravel())
    me.shade_smooth() if hasattr(me, 'shade_smooth') else None
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); ob.data.materials.append(mat)
    return ob, fx, fy, up

def europa_material(name, mosaic, patch=True, whiten=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; n = nt.nodes; L = nt.links
    bs = n['Principled BSDF']
    tc = n.new('ShaderNodeTexCoord'); uv = lonlat_uv(nt, tc.outputs['Object'])
    t = n.new('ShaderNodeTexImage'); t.image = mosaic; t.interpolation = 'Cubic'; L.new(uv, t.inputs['Vector'])
    # grey mosaic -> Europa's colours: bright water ice, reddish-brown lineae and chaos (Galileo colour views)
    cr = n.new('ShaderNodeValToRGB'); L.new(t.outputs['Color'], cr.inputs['Fac'])
    cr.color_ramp.elements[0].position = 0.05; cr.color_ramp.elements[0].color = (0.50, 0.38, 0.28, 1)
    cr.color_ramp.elements[1].position = 0.6; cr.color_ramp.elements[1].color = (0.93, 0.95, 0.97, 1)
    el = cr.color_ramp.elements.new(0.3); el.color = (0.80, 0.77, 0.72, 1)
    col = cr.outputs['Color']
    if patch:
        ad = n.new('ShaderNodeAttribute'); ad.attribute_name = 'dark'; ar = n.new('ShaderNodeAttribute'); ar.attribute_name = 'ridge'
        nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.35; L.new(tc.outputs['Object'], nz.inputs['Vector'])
        mul = n.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; L.new(ad.outputs['Fac'], mul.inputs[0]); L.new(nz.outputs['Fac'], mul.inputs[1])
        mul2 = n.new('ShaderNodeMath'); mul2.operation = 'MULTIPLY'; mul2.inputs[1].default_value = 0.45; mul2.use_clamp = True; L.new(mul.outputs[0], mul2.inputs[0]); mul = mul2
        mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['B'].default_value = (0.45, 0.26, 0.14, 1)
        L.new(col, mx.inputs['A']); L.new(mul.outputs[0], mx.inputs['Factor']); col = mx.outputs['Result']
        fine = n.new('ShaderNodeTexNoise'); fine.inputs['Scale'].default_value = 9.0; fine.inputs['Detail'].default_value = 8; L.new(tc.outputs['Object'], fine.inputs['Vector'])
        bm = n.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.25; bm.inputs['Distance'].default_value = 0.05
        L.new(fine.outputs['Fac'], bm.inputs['Height']); L.new(bm.outputs['Normal'], bs.inputs['Normal'])
        rr = n.new('ShaderNodeMapRange'); L.new(fine.outputs['Fac'], rr.inputs['Value']); rr.inputs[3].default_value = 0.35; rr.inputs[4].default_value = 0.75
        L.new(rr.outputs[0], bs.inputs['Roughness'])
    else:
        bs.inputs['Roughness'].default_value = 0.7
    if whiten > 0:                                                            # bluer, whiter water ice between the lineae
        wm_ = n.new('ShaderNodeMix'); wm_.data_type = 'RGBA'; wm_.inputs['Factor'].default_value = whiten; wm_.inputs['B'].default_value = (0.86, 0.91, 0.97, 1)
        L.new(col, wm_.inputs['A']); col = wm_.outputs['Result']
    if patch:                                                                 # frost sparkle: tiny smooth facets
        vf = n.new('ShaderNodeTexVoronoi'); vf.inputs['Scale'].default_value = 900.0; L.new(tc.outputs['Object'], vf.inputs['Vector'])
        vr_ = n.new('ShaderNodeMapRange'); L.new(vf.outputs['Distance'], vr_.inputs['Value']); vr_.inputs[1].default_value = 0.0; vr_.inputs[2].default_value = 0.12; vr_.inputs[3].default_value = 0.04; vr_.inputs[4].default_value = 0.6
        L.new(vr_.outputs[0], bs.inputs['Roughness'])
    L.new(col, bs.inputs['Base Color'])
    try: bs.inputs['Specular IOR Level'].default_value = 0.55
    except Exception: pass
    return m

def globe(sc, name, R, mat, seg=256):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=R, location=(0, 0, 0))
    o = bpy.context.active_object; o.name = name; bpy.ops.object.shade_smooth(); o.data.materials.append(mat); return o

def jupiter(sc, loc, R, tilt_axis):
    m = bpy.data.materials.new('jup'); m.use_nodes = True; nt = m.node_tree; n = nt.nodes; L = nt.links; bs = n['Principled BSDF']
    tc = n.new('ShaderNodeTexCoord'); uv = lonlat_uv(nt, tc.outputs['Object'])
    t = n.new('ShaderNodeTexImage'); t.image = img('jupiter.png'); t.interpolation = 'Cubic'; L.new(uv, t.inputs['Vector'])
    L.new(t.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = 1.0
    try: bs.inputs['Specular IOR Level'].default_value = 0.0
    except Exception: pass
    bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=R, location=loc)
    o = bpy.context.active_object; o.name = 'jupiter'; bpy.ops.object.shade_smooth(); o.data.materials.append(m)
    o.scale = (1, 1, 0.935)                                                         # Jupiter's oblateness (polar/equatorial radius)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = V(0, 0, 1).rotation_difference(tilt_axis) @ Quaternion((0, 0, 1), 2.2)
    return o

def render_frames(sc, frames, tag):
    for f in frames:
        p = os.path.join(OUTD, f'f{f:04d}.png')
        if os.path.exists(p) and not AT: continue
        sc.frame_set(f); sc.render.filepath = p if not AT else os.path.join(OUTD, f'still_{(f - 1) / FPS:05.2f}s.png')
        bpy.ops.render.render(write_still=True); print('frame', f, tag, flush=True)

# ---------------------------------------------------------------- shot 1: low over Europa, Jupiter up ahead
R_E = 1560.8
def shot_europa(sc, t0, t1):
    world_stars(sc, 0.25)
    site = dirv(12.0, 200.0)                                  # on the trailing hemisphere, rich in lineae
    up, e, nn = tangent_frame(site)
    az = math.radians(35); fx = e * math.sin(az) + nn * math.cos(az); fy = up.cross(fx)
    mosaic = img('europa_16k.png')
    globe(sc, 'europa', R_E - 0.6, europa_material('eu_g', mosaic, False), 512)
    rid = Ridges()
    ice_patch(sc, R_E, site, az, -8, 520, 900 if not PREVIEW else 300, 900 if not PREVIEW else 300, (10, 0.75), europa_material('eu_p', mosaic, whiten=0.3), rid, near=0)
    # Jupiter up ahead, above the horizon (placed closer than its real 671,000 km, so it looms: not to scale)
    c0 = site * (R_E + 7.0)
    jd = (fx * math.cos(math.radians(6)) + up * math.sin(math.radians(6)) - fy * 0.12).normalized()
    jup = jupiter(sc, c0 + jd * 520000, 71492, (up * 0.9 + fy * 0.3).normalized())
    # low sun from the left and a little ahead: long shadows across the ridges; Jupiter half-lit by the same sun
    sd = (up * math.sin(math.radians(7)) + (fy * 0.82 + fx * 0.35).normalized() * math.cos(math.radians(7))).normalized()
    add_sun(sc, sd, 6.5, (1.0, 0.97, 0.92), 0.05)
    # faint Jupitershine fill from Jupiter's direction (warm)
    add_sun(sc, jd, 0.06, (1.0, 0.85, 0.7), 8.0, 'jshine')
    cam = camera(sc, 56)
    def path(t):
        u = seg(t, t0 - 0.3, t1 + 0.6)
        along = lerp(0, 34, (t - t0) / (t1 - t0))
        alt = lerp(7.5, 4.8, u)
        loc = (site * R_E + fx * along).normalized() * (R_E + alt)
        tgt = loc + fx * 100 + up * (-19.0 + 3.0 * u) - fy * 6
        return loc, tgt, math.radians(-3 + 2 * u)
    key_camera(sc, cam, T(t0), T(t1), path)

# ---------------------------------------------------------------- shot 2: Enceladus's plumes, backlit, Saturn behind
R_N = 252.1
def plume_material():
    """Enceladus's south-pole jets: many fine jets rising from four parallel 'tiger stripe' fractures, fanning outward,
    with fine streaky structure, over a faint broad haze. Object space: x, y in units of 380 km; z = height in units of 100 km."""
    m = bpy.data.materials.new('plume'); m.use_nodes = True; nt = m.node_tree; n = nt.nodes; L = nt.links; n.clear()
    out = n.new('ShaderNodeOutputMaterial'); vs = n.new('ShaderNodeVolumeScatter'); vs.inputs['Color'].default_value = (0.92, 0.95, 1.0, 1)
    try: vs.inputs['Anisotropy'].default_value = 0.9                     # fine ice grains scatter forward: plumes shine when backlit
    except Exception: pass
    tc = n.new('ShaderNodeTexCoord'); sx = n.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sx.inputs[0])
    def math_(op, a, b=None, c=None, clamp=False):
        m_ = n.new('ShaderNodeMath'); m_.operation = op; m_.use_clamp = clamp
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): m_.inputs[i].default_value = v
            else: L.new(v, m_.inputs[i])
        return m_.outputs[0]
    r = random.Random(4); total = None
    for st in range(4):                                                     # four stripes ~130 km long, ~35 km apart
        sy = (st - 1.5) * 0.092
        for k in range(8):
            bx = (k - 3.5) / 3.5 * 0.17 + r.uniform(-0.015, 0.015); by = sy + r.uniform(-0.01, 0.01)
            tx = bx * 0.55 + r.uniform(-0.05, 0.05); ty = by * 0.9 + r.uniform(-0.04, 0.04)      # fan outward with height
            dx_ = math_('SUBTRACT', sx.outputs['X'], math_('MULTIPLY_ADD', sx.outputs['Z'], tx, bx))
            dy_ = math_('SUBTRACT', sx.outputs['Y'], math_('MULTIPLY_ADD', sx.outputs['Z'], ty, by))
            d2 = math_('ADD', math_('MULTIPLY', dx_, dx_), math_('MULTIPLY', dy_, dy_))
            w = math_('MULTIPLY_ADD', sx.outputs['Z'], r.uniform(0.02, 0.035), 0.006)
            g = math_('EXPONENT', math_('MULTIPLY', math_('DIVIDE', d2, math_('MULTIPLY', w, w)), -1.0))
            g = math_('MULTIPLY', g, r.uniform(0.4, 1.0))
            total = g if total is None else math_('ADD', total, g)
    hze = math_('EXPONENT', math_('MULTIPLY', sx.outputs['Z'], -1.0 / 1.8))                   # falls off with height
    # streaky fine structure along the jets
    mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (9.0, 9.0, 0.7); L.new(tc.outputs['Object'], mp.inputs['Vector'])
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.5; nz.inputs['Detail'].default_value = 6; L.new(mp.outputs['Vector'], nz.inputs['Vector'])
    nr = n.new('ShaderNodeMapRange'); L.new(nz.outputs['Fac'], nr.inputs['Value']); nr.inputs[1].default_value = 0.3; nr.inputs[2].default_value = 0.65
    jets = math_('MULTIPLY', math_('MULTIPLY', total, nr.outputs[0]), hze)
    # faint broad haze (the wide plume)
    rr = math_('ADD', math_('MULTIPLY', sx.outputs['X'], sx.outputs['X']), math_('MULTIPLY', sx.outputs['Y'], sx.outputs['Y']))
    ew = math_('MULTIPLY_ADD', sx.outputs['Z'], 0.35, 0.25)
    env = math_('MULTIPLY', math_('EXPONENT', math_('MULTIPLY', math_('DIVIDE', rr, math_('MULTIPLY', ew, ew)), -1.0)), hze)
    dens = math_('MULTIPLY', math_('MULTIPLY_ADD', env, 0.02, jets), 0.0065)
    PLUME_D.append(n.new('ShaderNodeValue')); PLUME_D[-1].outputs[0].default_value = 1.0
    dens = math_('MULTIPLY', dens, PLUME_D[-1].outputs[0])
    L.new(dens, vs.inputs['Density']); L.new(vs.outputs[0], out.inputs['Volume'])
    return m
PLUME_D = []

def saturn(sc, loc, R, pole, sun_d):
    m = bpy.data.materials.new('sat'); m.use_nodes = True; nt = m.node_tree; n = nt.nodes; L = nt.links; bs = n['Principled BSDF']
    tc = n.new('ShaderNodeTexCoord'); sx = n.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sx.inputs[0])
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.0; nz.inputs['Detail'].default_value = 3; L.new(tc.outputs['Object'], nz.inputs['Vector'])
    wz = n.new('ShaderNodeMath'); wz.operation = 'MULTIPLY_ADD'; L.new(nz.outputs['Fac'], wz.inputs[0]); wz.inputs[1].default_value = 0.012 * R; L.new(sx.outputs['Z'], wz.inputs[2])
    dv = n.new('ShaderNodeMath'); dv.operation = 'DIVIDE'; L.new(wz.outputs[0], dv.inputs[0]); dv.inputs[1].default_value = 2 * R
    ad = n.new('ShaderNodeMath'); ad.operation = 'ADD'; ad.inputs[1].default_value = 0.5; L.new(dv.outputs[0], ad.inputs[0])
    cr = n.new('ShaderNodeValToRGB'); L.new(ad.outputs[0], cr.inputs['Fac']); els = cr.color_ramp.elements
    bands = [(0.0, (0.42, 0.44, 0.45)), (0.12, (0.58, 0.52, 0.40)), (0.3, (0.72, 0.62, 0.45)), (0.42, (0.80, 0.70, 0.52)), (0.5, (0.86, 0.78, 0.60)),
             (0.56, (0.78, 0.68, 0.50)), (0.66, (0.74, 0.66, 0.50)), (0.8, (0.62, 0.58, 0.48)), (1.0, (0.45, 0.50, 0.52))]
    els[0].position, els[0].color = bands[0][0], (*bands[0][1], 1); els[1].position, els[1].color = bands[-1][0], (*bands[-1][1], 1)
    for p, c in bands[1:-1]:
        e_ = els.new(p); e_.color = (*c, 1)
    L.new(cr.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = 1.0
    try: bs.inputs['Specular IOR Level'].default_value = 0.0
    except Exception: pass
    bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=R, location=loc)
    o = bpy.context.active_object; o.name = 'saturn'; bpy.ops.object.shade_smooth(); o.data.materials.append(m); o.scale = (1, 1, 0.902)
    q = V(0, 0, 1).rotation_difference(pole); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = q
    # rings (C, B, Cassini Division, A), radii in km (NASA Saturn fact sheet); a thin disk in the equatorial plane
    rm = bpy.data.materials.new('rings'); rm.use_nodes = True; nt = rm.node_tree; n = nt.nodes; L = nt.links; bs2 = n['Principled BSDF']
    tc = n.new('ShaderNodeTexCoord'); ln = n.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L.new(tc.outputs['Object'], ln.inputs[0])
    dvr = n.new('ShaderNodeMath'); dvr.operation = 'DIVIDE'; dvr.inputs[1].default_value = 140000.0; L.new(ln.outputs['Value'], dvr.inputs[0])
    cr = n.new('ShaderNodeValToRGB'); L.new(dvr.outputs[0], cr.inputs['Fac']); cr.color_ramp.interpolation = 'LINEAR'; els = cr.color_ramp.elements
    prof = [(0.0, 0), (74658, 0), (74700, 0.08), (91900, 0.18), (92000, 0.75), (100000, 0.95), (117500, 0.85), (117580, 0.05), (122100, 0.08), (122170, 0.6),
            (133400, 0.55), (133500, 0.0), (133700, 0.5), (136700, 0.45), (136775, 0.0), (140000, 0.0)]
    els[0].position, els[0].color = 0.0, (0, 0, 0, 1); els[1].position, els[1].color = 1.0, (0, 0, 0, 1)
    for rr, a in prof[1:-1]:
        e_ = els.new(rr / 140000); e_.color = (a, a, a, 1)
    tr = n.new('ShaderNodeBsdfTransparent'); mx = n.new('ShaderNodeMixShader'); L.new(cr.outputs['Color'], mx.inputs['Fac'])
    bs2.inputs['Base Color'].default_value = (0.78, 0.70, 0.58, 1); bs2.inputs['Roughness'].default_value = 1.0
    L.new(tr.outputs[0], mx.inputs[1]); L.new(bs2.outputs[0], mx.inputs[2])
    out = [x for x in n if x.type == 'OUTPUT_MATERIAL'][0]; L.new(mx.outputs[0], out.inputs['Surface'])
    bpy.ops.mesh.primitive_circle_add(vertices=512, radius=140000, fill_type='NGON', location=loc)
    rg = bpy.context.active_object; rg.name = 'rings'; rg.data.materials.append(rm); rg.rotation_mode = 'QUATERNION'; rg.rotation_quaternion = q
    return o

def probe(sc, kind='cassini'):
    """A generic robotic probe (not a copy of any real spacecraft): bus, high-gain dish, a boom, a power unit on a strut."""
    parts = []
    mb = bpy.data.materials.new('foil'); mb.use_nodes = True; b = mb.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.75, 0.55, 0.22, 1); b.inputs['Metallic'].default_value = 1.0; b.inputs['Roughness'].default_value = 0.28
    nt = mb.node_tree; nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40; nz.inputs['Detail'].default_value = 8
    bm = nt.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.5; nt.links.new(nz.outputs['Fac'], bm.inputs['Height']); nt.links.new(bm.outputs['Normal'], b.inputs['Normal'])
    mw = bpy.data.materials.new('white'); mw.use_nodes = True; w = mw.node_tree.nodes['Principled BSDF']; w.inputs['Base Color'].default_value = (0.82, 0.82, 0.8, 1); w.inputs['Roughness'].default_value = 0.45
    md = bpy.data.materials.new('dark'); md.use_nodes = True; d = md.node_tree.nodes['Principled BSDF']; d.inputs['Base Color'].default_value = (0.05, 0.05, 0.06, 1); d.inputs['Metallic'].default_value = 0.6; d.inputs['Roughness'].default_value = 0.4
    mc = bpy.data.materials.new('cells'); mc.use_nodes = True; c = mc.node_tree.nodes['Principled BSDF']; c.inputs['Base Color'].default_value = (0.02, 0.03, 0.08, 1); c.inputs['Metallic'].default_value = 0.2; c.inputs['Roughness'].default_value = 0.15
    ntc = mc.node_tree; tcc = ntc.nodes.new('ShaderNodeTexCoord'); br = ntc.nodes.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 9.0; br.offset = 0.0
    br.inputs['Mortar Size'].default_value = 0.012; br.inputs['Color1'].default_value = (0.02, 0.03, 0.09, 1); br.inputs['Color2'].default_value = (0.025, 0.035, 0.1, 1); br.inputs['Mortar'].default_value = (0.5, 0.5, 0.52, 1)
    ntc.links.new(tcc.outputs['Object'], br.inputs['Vector']); ntc.links.new(br.outputs['Color'], c.inputs['Base Color'])
    msil = bpy.data.materials.new('mli'); msil.use_nodes = True; ms = msil.node_tree.nodes['Principled BSDF']; ms.inputs['Base Color'].default_value = (0.8, 0.8, 0.82, 1); ms.inputs['Metallic'].default_value = 1.0; ms.inputs['Roughness'].default_value = 0.22
    nts = msil.node_tree; nzs = nts.nodes.new('ShaderNodeTexNoise'); nzs.inputs['Scale'].default_value = 60; nzs.inputs['Detail'].default_value = 10
    bms = nts.nodes.new('ShaderNodeBump'); bms.inputs['Strength'].default_value = 0.7; nts.links.new(nzs.outputs['Fac'], bms.inputs['Height']); nts.links.new(bms.outputs['Normal'], ms.inputs['Normal'])
    def add(op, mat, **kw):
        op(**kw); o = bpy.context.active_object; o.data.materials.append(mat); parts.append(o); return o
    if kind == 'cassini':
        add(bpy.ops.mesh.primitive_cylinder_add, mb, vertices=12, radius=0.9, depth=3.2, location=(0, 0, 0))
        dsh = add(bpy.ops.mesh.primitive_uv_sphere_add, mw, segments=48, ring_count=24, radius=2.2, location=(0, 0, 2.2))
        dsh.scale = (1, 1, 0.22)
        add(bpy.ops.mesh.primitive_cylinder_add, md, vertices=8, radius=0.05, depth=6.5, location=(3.3, 0, 0.6), rotation=(0, math.pi / 2, 0))
        add(bpy.ops.mesh.primitive_cylinder_add, md, vertices=10, radius=0.22, depth=1.2, location=(-1.6, 0.6, -1.2), rotation=(0.6, 0.8, 0))
        add(bpy.ops.mesh.primitive_cylinder_add, md, vertices=10, radius=0.22, depth=1.2, location=(-1.6, -0.6, -1.2), rotation=(-0.6, 0.8, 0))
        add(bpy.ops.mesh.primitive_cone_add, md, vertices=16, radius1=0.45, radius2=0.15, depth=0.8, location=(0, 0, -2.0))
        add(bpy.ops.mesh.primitive_cube_add, mb, size=1, location=(0.9, 0.9, -0.8), scale=(0.8, 0.6, 0.8))
    else:   # flyby craft: a bus, a big dish, two long solar wings (generic; detail pass: MLI, seams, radiators, thrusters, booms)
        add(bpy.ops.mesh.primitive_cylinder_add, mb, vertices=16, radius=0.8, depth=3.0, location=(0, 0, 0))
        dsh = add(bpy.ops.mesh.primitive_uv_sphere_add, mw, segments=48, ring_count=24, radius=1.5, location=(0, 0, 1.8)); dsh.scale = (1, 1, 0.2)
        for s in (-1, 1):
            add(bpy.ops.mesh.primitive_cylinder_add, md, vertices=6, radius=0.06, depth=1.4, location=(s * 1.4, 0, 0), rotation=(0, math.pi / 2, 0))
            for k in range(5):
                add(bpy.ops.mesh.primitive_cube_add, mc, size=1, location=(s * (2.5 + 2.15 * k), 0, 0), scale=(2.05, 2.2, 0.05))
                add(bpy.ops.mesh.primitive_cube_add, md, size=1, location=(s * (2.5 + 2.15 * k + 1.04), 0, 0), scale=(0.06, 2.24, 0.08))
        add(bpy.ops.mesh.primitive_cylinder_add, md, vertices=8, radius=0.04, depth=5.0, location=(0, 0, -3.5))
        add(bpy.ops.mesh.primitive_cylinder_add, msil, vertices=16, radius=0.84, depth=0.9, location=(0, 0, -0.9))            # silver MLI band
        add(bpy.ops.mesh.primitive_cube_add, mw, size=1, location=(0, 0.95, -0.2), scale=(0.9, 0.05, 1.6))                   # radiator
        for k in range(7):
            add(bpy.ops.mesh.primitive_cube_add, md, size=1, location=(0, 0.98, -0.9 + 0.23 * k), scale=(0.88, 0.02, 0.03))
        for ang in (0.4, 2.0, 3.6, 5.2):                                                                                          # thruster pods
            add(bpy.ops.mesh.primitive_cone_add, md, vertices=10, radius1=0.09, radius2=0.04, depth=0.22, location=(0.82 * math.cos(ang), 0.82 * math.sin(ang), -1.45))
        for k in range(8):                                                                                                        # seam rings
            add(bpy.ops.mesh.primitive_torus_add, md, major_radius=0.805, minor_radius=0.012, location=(0, 0, -1.4 + 0.4 * k))
        add(bpy.ops.mesh.primitive_cylinder_add, md, vertices=6, radius=0.03, depth=4.0, location=(0, -2.6, 0.9), rotation=(math.pi / 2, 0, 0))   # instrument boom
        add(bpy.ops.mesh.primitive_cube_add, mb, size=1, location=(0, -4.6, 0.9), scale=(0.35, 0.35, 0.35))
        add(bpy.ops.mesh.primitive_cylinder_add, mw, vertices=24, radius=0.12, depth=0.6, location=(0, 0, 2.2))                 # feed
    for p in parts:
        bpy.context.view_layer.objects.active = p; bpy.ops.object.shade_smooth() if p.type == 'MESH' else None
    root = bpy.data.objects.new('probe', None); sc.collection.objects.link(root)
    for p in parts: p.parent = root
    return root

def shot_enceladus(sc, t0, t1):
    world_stars(sc, 0.2)
    m = bpy.data.materials.new('enc'); m.use_nodes = True; nt = m.node_tree; n = nt.nodes; L = nt.links; bs = n['Principled BSDF']
    tc = n.new('ShaderNodeTexCoord'); uv = lonlat_uv(nt, tc.outputs['Object'])
    t = n.new('ShaderNodeTexImage'); t.image = img('enceladus_8k.png'); t.interpolation = 'Cubic'; L.new(uv, t.inputs['Vector'])
    g = n.new('ShaderNodeGamma'); g.inputs['Gamma'].default_value = 1.3; L.new(t.outputs['Color'], g.inputs['Color'])
    tint = n.new('ShaderNodeMix'); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'; tint.inputs['Factor'].default_value = 1.0; tint.inputs['B'].default_value = (0.93, 0.96, 1.0, 1)
    L.new(g.outputs['Color'], tint.inputs['A']); L.new(tint.outputs['Result'], bs.inputs['Base Color'])
    bm = n.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.6; bm.inputs['Distance'].default_value = 1.0; L.new(t.outputs['Color'], bm.inputs['Height']); L.new(bm.outputs['Normal'], bs.inputs['Normal'])
    bs.inputs['Roughness'].default_value = 0.5
    globe(sc, 'enceladus', R_N, m, 384)
    pole = V(0, 0, -1)                                                                       # the south pole, where the plumes are
    dom_h = 900.0
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=1.0, depth=1.0, location=(0, 0, 0))
    dom = bpy.context.active_object; dom.name = 'plume'; dom.data.materials.append(plume_material())
    # domain: from just under the surface at the pole down (outward) along -Z. Object z = height / 100 km.
    dom.scale = (380, 380, dom_h); dom.location = (0, 0, -R_N + 20 - dom_h / 2)
    # re-map: material uses object coords in [-1,1]^2 x [-0.5,0.5]; shift so z=0 at the surface and grows outward
    me = dom.data
    for v in me.vertices: v.co.z = (v.co.z + 0.5) * 9.0
    dom.scale = (380, 380, 100); dom.location = (0, 0, -R_N + 15); dom.rotation_euler = (math.pi, 0, 0)   # local +z (height) points out of the south pole
    # sun almost behind Enceladus (high phase), so the plume is backlit and the moon is a thin crescent
    sun_d = V(-0.32, 0.93, 0.12).normalized()
    add_sun(sc, sun_d, 8.0, (1.0, 0.98, 0.95), 0.05)
    # Saturn low in the corner, nearly night-side; rings nearly edge-on (Enceladus orbits in the ring plane)
    sat_dir = V(0.243, 0.749, -0.616).normalized()
    sat_pole = (V(0, 0, 1) - sat_dir * sat_dir.z).normalized()
    saturn(sc, sat_dir * 238000, 58232, (sat_pole + V(0.03, 0, 0)).normalized(), sun_d)
    add_sun(sc, sat_dir, 0.06, (1.0, 0.92, 0.8), 10.0, 'sshine')
    pr = probe(sc, 'cassini'); pr.scale = (0.003, 0.003, 0.003)            # ~20 m (km units)
    cam = camera(sc, 40, (0.002, 3e6))
    # camera in the equatorial plane, north up: Enceladus at the top, the jets fanning down from its south pole
    def cpos(t):
        u = seg(t, t0 - 0.5, t1 + 0.5)
        return V(lerp(90, -50, u), lerp(-1500, -1250, u), lerp(-60, -130, u))
    def path(t):
        u = seg(t, t0, t1)
        return cpos(t), V(0, 0, lerp(-300, -340, u)), math.radians(lerp(-4, 2, u)), lerp(40, 38, u), V(0, 0, 1)
    key_camera(sc, cam, T(t0), T(t1), path)
    # the probe passes the camera (8.0 s) and flies away into the plume (to 12.6 s); hidden outside that
    pr.rotation_mode = 'XYZ'
    for f in range(T(t0) - 1, T(t1) + 2):
        t = (f - 1) / FPS; c = cpos(t); vd = (V(0, 0, -420) - c).normalized()
        side = vd.cross(V(0, 0, 1)).normalized(); upv = side.cross(vd)
        k = max(0.0, t - 8.4); dist = 0.12 * math.exp(math.log(90) * min(k, 5.0) / 4.6)
        pr.location = c + vd * dist - side * 0.012 * (1 + k) - upv * 0.01 * (1 + k)
        pr.rotation_euler = (0.5 + 0.08 * k, -0.7, 1.1 + 0.05 * k)
        pr.keyframe_insert('location', frame=f); pr.keyframe_insert('rotation_euler', frame=f)
        for ch in pr.children:
            ch.hide_render = not (8.35 < t < 13.3); ch.keyframe_insert('hide_render', frame=f)

# ---------------------------------------------------------------- shot 3: into the ice, down to the ocean and its seafloor
def shot_dive(sc, t0, t1):
    bg = world_stars(sc, 0.2)
    site = dirv(-8.0, 230.0); up, e, nn = tangent_frame(site)
    mosaic = img('europa_16k.png')
    globe(sc, 'europa', R_E - 0.6, europa_material('eu_g', mosaic, False), 512)
    rid = Ridges(seed=12)
    az = math.radians(110)
    pat, fx, fy, up = ice_patch(sc, R_E, site, az, -60, 90, 1100 if not PREVIEW else 250, 1100 if not PREVIEW else 250, (60, 0.0), europa_material('eu_p', mosaic, whiten=0.5), rid, rows_geom=False)
    sd = (up * math.sin(math.radians(14)) + (fy * 0.7 + fx * -0.5).normalized() * math.cos(math.radians(14))).normalized()
    sun = add_sun(sc, sd, 5.0, (1.0, 0.97, 0.92), 0.05)
    S = site * R_E                                                                           # the surface point we dive into
    # --- ice interior: stacked fracture sheets (transparent, blue), getting darker with depth. Depth squeezed: not to scale.
    ice = bpy.data.materials.new('ice'); ice.use_nodes = True; nt = ice.node_tree; n = nt.nodes; L = nt.links; n.clear()
    out = n.new('ShaderNodeOutputMaterial'); tc = n.new('ShaderNodeTexCoord')
    nz = n.new('ShaderNodeTexVoronoi'); nz.feature = 'DISTANCE_TO_EDGE'; nz.inputs['Scale'].default_value = 1.4
    wp = n.new('ShaderNodeTexNoise'); wp.inputs['Scale'].default_value = 1.5; wp.inputs['Detail'].default_value = 4; L.new(tc.outputs['Object'], wp.inputs['Vector'])
    wmx = n.new('ShaderNodeMix'); wmx.data_type = 'VECTOR'; wmx.inputs['Factor'].default_value = 0.06; L.new(tc.outputs['Object'], wmx.inputs['A']); L.new(wp.outputs['Color'], wmx.inputs['B']); L.new(wmx.outputs['Result'], nz.inputs['Vector'])
    nz2 = n.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 0.3; nz2.inputs['Detail'].default_value = 6; L.new(tc.outputs['Object'], nz2.inputs['Vector'])
    cr = n.new('ShaderNodeMapRange'); L.new(nz.outputs['Distance'], cr.inputs['Value']); cr.inputs[1].default_value = 0.0; cr.inputs[2].default_value = 0.015; cr.inputs[3].default_value = 1.0; cr.inputs[4].default_value = 0.0
    c2 = n.new('ShaderNodeMapRange'); L.new(nz2.outputs['Fac'], c2.inputs['Value']); c2.inputs[1].default_value = 0.62; c2.inputs[2].default_value = 0.8
    mm = n.new('ShaderNodeMath'); mm.operation = 'MAXIMUM'; L.new(cr.outputs[0], mm.inputs[0]); L.new(c2.outputs[0], mm.inputs[1])
    mm2 = n.new('ShaderNodeMath'); mm2.operation = 'MULTIPLY'; mm2.inputs[1].default_value = 0.35; L.new(mm.outputs[0], mm2.inputs[0])
    em = n.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.35, 0.7, 1.0, 1); ICE_E = em.inputs['Strength']
    tr = n.new('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (0.8, 0.92, 1.0, 1)
    mx = n.new('ShaderNodeMixShader'); L.new(mm2.outputs[0], mx.inputs['Fac']); L.new(tr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs['Surface'])
    DEPTH = 6.0                                                                              # km of ice shown (squeezed; the real shell is thought to be many km)
    r = random.Random(7)
    SHEETS = []
    for k in range(14):
        dz = 0.45 + k * (DEPTH - 0.5) / 13
        bpy.ops.mesh.primitive_plane_add(size=6, location=S - up * dz - fx * 0.3 + fx * r.uniform(-0.5, 0.5))
        pl = bpy.context.active_object; pl.data.materials.append(ice); SHEETS.append(pl)
        pl.rotation_mode = 'QUATERNION'; pl.rotation_quaternion = V(0, 0, 1).rotation_difference(up) @ Quaternion(V(r.uniform(-1, 1), r.uniform(-1, 1), 0).normalized(), r.uniform(-0.03, 0.03))
    # a blue scattering volume for the ice itself, lit from just under the surface; the light fades with depth
    bpy.ops.mesh.primitive_cube_add(size=1, location=S - up * (DEPTH / 2 + 0.1))
    iv = bpy.context.active_object; iv.scale = (8, 8, DEPTH - 0.1); iv.rotation_mode = 'QUATERNION'; iv.rotation_quaternion = V(0, 0, 1).rotation_difference(up)
    ivm = bpy.data.materials.new('icevol'); ivm.use_nodes = True; nt = ivm.node_tree; n = nt.nodes; L = nt.links; n.clear()
    ivo = n.new('ShaderNodeOutputMaterial'); ivs = n.new('ShaderNodeVolumeScatter'); ivs.inputs['Color'].default_value = (0.55, 0.8, 1.0, 1); ivs.inputs['Density'].default_value = 1.0
    iva = n.new('ShaderNodeVolumeAbsorption'); iva.inputs['Color'].default_value = (0.35, 0.7, 0.95, 1); iva.inputs['Density'].default_value = 0.22
    itc = n.new('ShaderNodeTexCoord'); iw = n.new('ShaderNodeTexWave'); iw.bands_direction = 'Z'; iw.inputs['Scale'].default_value = 5.0; iw.inputs['Distortion'].default_value = 3.0; iw.inputs['Detail'].default_value = 4
    L.new(itc.outputs['Object'], iw.inputs['Vector']); iwr = n.new('ShaderNodeMapRange'); L.new(iw.outputs['Fac'], iwr.inputs['Value']); iwr.inputs[3].default_value = 0.25; iwr.inputs[4].default_value = 1.6
    L.new(iwr.outputs[0], ivs.inputs['Density'])                              # layers in the ice (density bands with depth)
    iad = n.new('ShaderNodeAddShader'); L.new(ivs.outputs[0], iad.inputs[0]); L.new(iva.outputs[0], iad.inputs[1]); L.new(iad.outputs[0], ivo.inputs['Volume'])
    iv.data.materials.append(ivm); ICEVOL = iv
    icel = bpy.data.objects.new('icelight', bpy.data.lights.new('icelight', 'AREA')); sc.collection.objects.link(icel)
    icel.data.size = 8.0; icel.data.color = (0.75, 0.9, 1.0); icel.location = S - up * 0.2
    icel.rotation_mode = 'QUATERNION'; icel.rotation_quaternion = V(0, 0, 1).rotation_difference(up)    # area lights shine along -Z: down into the ice
    # bubbles and grains trapped in the ice, streaking past as the camera descends
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.009)
    bub = bpy.context.active_object; bub.name = 'bubble'
    bm_ = bpy.data.materials.new('bubble'); bm_.use_nodes = True; bb = bm_.node_tree.nodes['Principled BSDF']; bb.inputs['Base Color'].default_value = (0.85, 0.95, 1.0, 1)
    bb.inputs['Roughness'].default_value = 0.05; bb.inputs['Emission Color'].default_value = (0.6, 0.85, 1.0, 1); bb.inputs['Emission Strength'].default_value = 0.8; bub.data.materials.append(bm_)
    rb = random.Random(11); BUBS = []
    for k in range(700 if not PREVIEW else 200):
        while True:
            a_, b_ = rb.uniform(-1.2, 0.6), rb.uniform(-0.9, 0.9)
            if math.hypot(a_ + 0.3, b_) > 0.09: break
        o = bpy.data.objects.new('b', bub.data); sc.collection.objects.link(o); BUBS.append(o)
        o.location = S - up * rb.uniform(0.3, DEPTH) + fx * a_ + fy * b_; o.scale = [rb.uniform(0.4, 2.0)] * 3
    bub.hide_render = True
    # the underside of the shell: a rough ice ceiling
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=400, y_subdivisions=400, size=60, location=S - up * (DEPTH + 0.2))
    ceil_ = bpy.context.active_object; ceil_.rotation_mode = 'QUATERNION'; ceil_.rotation_quaternion = V(0, 0, 1).rotation_difference(-up)
    cm = bpy.data.materials.new('ceil'); cm.use_nodes = True; cb = cm.node_tree.nodes['Principled BSDF']; cb.inputs['Base Color'].default_value = (0.55, 0.75, 0.9, 1); cb.inputs['Roughness'].default_value = 0.3
    try: cb.inputs['Transmission Weight'].default_value = 0.3
    except Exception: pass
    ceil_.data.materials.append(cm)
    dm = ceil_.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new('cn', 'CLOUDS'); tx.noise_scale = 1.2; tx.noise_depth = 4; dm.texture = tx; dm.strength = 0.5
    # --- the ocean: a dark volume, drifting particles, a rocky seafloor far below
    OC = S - up * (DEPTH + 0.2); FLOOR = 14.0
    bpy.ops.mesh.primitive_cube_add(size=1, location=OC - up * (FLOOR / 2))
    ob = bpy.context.active_object; ob.scale = (60, 60, FLOOR); ob.rotation_mode = 'QUATERNION'; ob.rotation_quaternion = V(0, 0, 1).rotation_difference(up)
    wm = bpy.data.materials.new('water'); wm.use_nodes = True; nt = wm.node_tree; n = nt.nodes; L = nt.links; n.clear()
    vo = n.new('ShaderNodeOutputMaterial'); va = n.new('ShaderNodeVolumeAbsorption'); va.inputs['Color'].default_value = (0.2, 0.55, 0.7, 1); va.inputs['Density'].default_value = 0.12
    vs = n.new('ShaderNodeVolumeScatter'); vs.inputs['Color'].default_value = (0.3, 0.6, 0.8, 1); vs.inputs['Density'].default_value = 0.012
    try: vs.inputs['Anisotropy'].default_value = 0.6
    except Exception: pass
    ad = n.new('ShaderNodeAddShader'); L.new(va.outputs[0], ad.inputs[0]); L.new(vs.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], vo.inputs['Volume'])
    ob.data.materials.append(wm)
    # seafloor: rocky, with a faint mineral shimmer in its cracks (chemistry at the rock: an idea, not a detection)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=500, y_subdivisions=500, size=50, location=OC - up * (FLOOR - 0.5))
    fl = bpy.context.active_object; fl.rotation_mode = 'QUATERNION'; fl.rotation_quaternion = V(0, 0, 1).rotation_difference(up)
    dm = fl.modifiers.new('d', 'DISPLACE'); tx2 = bpy.data.textures.new('rk', 'VORONOI'); tx2.noise_scale = 1.6; dm.texture = tx2; dm.strength = 1.2
    dm2 = fl.modifiers.new('d2', 'DISPLACE'); tx3 = bpy.data.textures.new('rk2', 'CLOUDS'); tx3.noise_scale = 0.35; tx3.noise_depth = 5; dm2.texture = tx3; dm2.strength = 0.6
    fm = bpy.data.materials.new('rock'); fm.use_nodes = True; nt = fm.node_tree; n = nt.nodes; L = nt.links; fb = n['Principled BSDF']
    fb.inputs['Base Color'].default_value = (0.05, 0.05, 0.055, 1); fb.inputs['Roughness'].default_value = 0.85
    tcf = n.new('ShaderNodeTexCoord'); vr = n.new('ShaderNodeTexVoronoi'); vr.feature = 'DISTANCE_TO_EDGE'; vr.inputs['Scale'].default_value = 0.9; L.new(tcf.outputs['Object'], vr.inputs['Vector'])
    rm_ = n.new('ShaderNodeMapRange'); L.new(vr.outputs['Distance'], rm_.inputs['Value']); rm_.inputs[1].default_value = 0.0; rm_.inputs[2].default_value = 0.025; rm_.inputs[3].default_value = 1.0; rm_.inputs[4].default_value = 0.0
    nzf = n.new('ShaderNodeTexNoise'); nzf.inputs['Scale'].default_value = 0.5; L.new(tcf.outputs['Object'], nzf.inputs['Vector'])
    gm = n.new('ShaderNodeMath'); gm.operation = 'MULTIPLY'; L.new(rm_.outputs[0], gm.inputs[0]); L.new(nzf.outputs['Fac'], gm.inputs[1])
    gs = n.new('ShaderNodeMath'); gs.operation = 'MULTIPLY'; L.new(gm.outputs[0], gs.inputs[0]); FLOOR_GLOW = gs.inputs[1]; FLOOR_GLOW.default_value = 0.0
    sp = n.new('ShaderNodeTexNoise'); sp.inputs['Scale'].default_value = 0.15; L.new(tcf.outputs['Object'], sp.inputs['Vector'])
    spr = n.new('ShaderNodeMapRange'); L.new(sp.outputs['Fac'], spr.inputs['Value']); spr.inputs[1].default_value = 0.58; spr.inputs[2].default_value = 0.68   # the shimmer only in a few places
    gs2 = n.new('ShaderNodeMath'); gs2.operation = 'MULTIPLY'; L.new(gs.outputs[0], gs2.inputs[0]); L.new(spr.outputs[0], gs2.inputs[1])
    L.new(gs2.outputs[0], fb.inputs['Emission Strength']); fb.inputs['Emission Color'].default_value = (1.0, 0.62, 0.3, 1)
    fl.data.materials.append(fm)
    # drifting particles in the water
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.006)
    mote = bpy.context.active_object; mote.name = 'mote'
    mm_ = bpy.data.materials.new('mote'); mm_.use_nodes = True; mb_ = mm_.node_tree.nodes['Principled BSDF']; mb_.inputs['Base Color'].default_value = (0.7, 0.85, 0.95, 1)
    mb_.inputs['Emission Color'].default_value = (0.5, 0.8, 1.0, 1); mb_.inputs['Emission Strength'].default_value = 0.15; mote.data.materials.append(mm_)
    # a cool light filtering down from the ice above (stylised: so the water and floor can be seen)
    fillp = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'POINT')); sc.collection.objects.link(fillp)
    fillp.data.color = (0.45, 0.7, 1.0); fillp.data.shadow_soft_size = 2.0
    cam = camera(sc, 60)
    # path: 14.3 high above the ice, pitching down -> 16.6 reach the surface -> 16.6-19.0 through the ice -> ocean -> seafloor
    def path(t):
        if t < 16.9:
            u = seg(t, 14.5, 16.9); alt = lerp(38, 0.05, (u ** 0.6))
            loc = S + up * alt + fx * lerp(-26, -0.3, u)
            tgt = S + fx * lerp(4, 0.2, u) - up * 0.2
            return loc, tgt, math.radians(lerp(0, 40, u)), lerp(60, 70, u)
        if t < 19.0:
            u = (t - 16.9) / 2.1
            loc = S - up * lerp(0.05, DEPTH + 0.5, smooth(u) * 0.8 + u * 0.2) - fx * 0.3
            return loc, loc - up * lerp(8, 4, u) + fx * 5, math.radians(10), 66
        u = seg(t, 19.0, 23.6)
        loc = S - up * (DEPTH + 0.6 + lerp(0, FLOOR - 5.0, u)) - fx * 0.3 + fy * lerp(0, 2.0, u)
        tgt = loc - up * lerp(4, 10, u) + fx * lerp(5, 5, u)
        return loc, tgt, math.radians(10), lerp(66, 60, u)
    key_camera(sc, cam, T(t0), T(t1), path)
    # lights/visibility over time
    def key(obj, path_, f, v):
        setattr(obj, path_, v); obj.keyframe_insert(path_, frame=f)
    for f in range(T(t0) - 1, T(t1) + 2):
        t = (f - 1) / FPS
        underwater = t > 18.8
        fillp.location = cam.matrix_world.translation if False else (S - up * (DEPTH + 3.0 + lerp(0, FLOOR - 6, seg(t, 19, 23.6))) + fx * 1.5)
        fillp.keyframe_insert('location', frame=f)
        fillp.data.energy = 0 if not underwater else 1200.0 * (1 - 0.92 * seg(t, 21.6, 23.4)); fillp.data.keyframe_insert('energy', frame=f)
        ICE_E.default_value = 0.0 if t < 16.85 else 0.7 * (1 - 0.85 * seg(t, 16.9, 19.0)); ICE_E.keyframe_insert('default_value', frame=f)
        FLOOR_GLOW.default_value = 0.0; FLOOR_GLOW.keyframe_insert('default_value', frame=f)
        sun.data.energy = 5.0 if t < 17.4 else 0.0; sun.data.keyframe_insert('energy', frame=f)
        for pl in SHEETS + [ICEVOL] + (BUBS if f in (T(t0) - 1, T(16.85) - 1, T(16.85), T(19.4), T(19.4) + 1, T(t1) + 1) else []):
            pl.hide_render = t < 16.85 or t > 19.4; pl.keyframe_insert('hide_render', frame=f)
        icel.data.energy = 0 if (t < 16.85 or t > 19.4) else 4500.0 * (1 - 0.85 * seg(t, 17.0, 19.2)); icel.data.keyframe_insert('energy', frame=f)
        bg.inputs['Strength'].default_value = 0.2 if t < 17.2 else 0.0; bg.inputs['Strength'].keyframe_insert('default_value', frame=f)
    # motes: scattered in a column round the camera's underwater path
    rr = random.Random(3)
    for k in range(500 if not PREVIEW else 150):
        d = rr.uniform(DEPTH + 0.5, FLOOR + DEPTH - 0.5)
        o = bpy.data.objects.new('m', mote.data); sc.collection.objects.link(o)
        while True:
            a_, b_ = rr.uniform(-2.5, 3.5), rr.uniform(-2.5, 4.0)
            if math.hypot(a_ + 0.3, b_) > 0.25: break                # keep motes off the camera's own path
        o.location = S - up * d + fx * a_ + fy * b_
        o.scale = [rr.uniform(0.3, 1.1)] * 3
    mote.hide_render = True

# ---------------------------------------------------------------- shot 4: a generic flyby craft passes over Europa, Jupiter behind
def shot_flyby(sc, t0, t1):
    world_stars(sc, 0.3)
    mosaic = img('europa_16k.png')
    globe(sc, 'europa', R_E - 0.6, europa_material('eu_g', mosaic, False), 768)
    site = dirv(5.0, 160.0); up, e, nn = tangent_frame(site)
    # the detailed ice below the flight: the USGS mosaic's lineae plus close-range ridges (as in shot 1)
    ice_patch(sc, R_E, site, math.radians(90), -60, 520, 800 if not PREVIEW else 250, 700 if not PREVIEW else 250, (25, 0.8), europa_material('eu_p', mosaic), Ridges(seed=21), near=0)
    jd = (e * 0.975 + up * 0.2 + nn * 0.09).normalized()                    # Jupiter ahead along the flight, above the horizon
    jupiter(sc, site * R_E + jd * 540000, 71492, (nn * 0.95 + up * 0.2).normalized())
    sd = (nn * 0.85 + up * 0.3 - e * 0.25).normalized()
    add_sun(sc, sd, 5.5, (1.0, 0.97, 0.92), 0.05)
    add_sun(sc, jd, 0.05, (1.0, 0.85, 0.7), 8.0, 'jshine')
    add_sun(sc, (jd * 0.6 + up * 0.5 - nn * 0.3).normalized(), 1.2, (0.75, 0.85, 1.0), 1.0, 'rim')      # a cool rim from ahead-above (styling)
    pr = probe(sc, 'flyby'); pr.scale = (0.0012, 0.0012, 0.0012)   # ~30 m across the wings (km units)
    cam = camera(sc, 50, (0.0005, 3e6))
    ALT = 45.0
    def craft(t):
        u = (t - t0) / (t1 - t0)
        return (site * R_E + e * lerp(-30, 150, u)).normalized() * (R_E + ALT)
    for f in range(T(t0) - 1, T(t1) + 2):
        t = (f - 1) / FPS; p = craft(t); pr.location = p
        d = (craft(t + 0.05) - p).normalized(); upl = p.normalized()
        lat = upl.cross(d).normalized(); zz = d; yy = zz.cross(lat)            # bus along the flight, wings spread sideways
        pr.rotation_mode = 'QUATERNION'; pr.rotation_quaternion = Matrix((lat, yy, zz)).transposed().to_quaternion() @ Quaternion((0, 0, 1), math.radians(20))
        pr.keyframe_insert('location', frame=f); pr.keyframe_insert('rotation_quaternion', frame=f)
    def path(t):
        u = seg(t, t0, t1 + 0.3); p = craft(t)
        d = (craft(t + 0.5) - p).normalized(); upl = p.normalized(); lat = upl.cross(d)
        dist = lerp(0.04, 1.0, u ** 2.2)
        loc = p - d * dist + upl * dist * 0.2 + lat * dist * 0.05
        tgt = loc + d * 100 - upl * 3.5
        return loc, tgt, math.radians(-3), lerp(46, 56, u)
    key_camera(sc, cam, T(t0), T(t1), path)

BUILD = {'europa': shot_europa, 'enceladus': shot_enceladus, 'dive': shot_dive, 'flyby': shot_flyby}
AT = [float(x) for x in opt('--at', '').split(',') if x]
if AT:
    frames = [T(t) for t in AT]
else:
    f0, f1, st = opt('--start', 1), opt('--end', T(END) - 1), opt('--step', 1)
    frames = list(range(f0, f1 + 1, st))
only = opt('--shot', '')
for a, b, name in SHOTS:
    fs = [f for f in frames if T(a) <= f < T(b) or (name == 'flyby' and f == T(b))]
    if only and name != only: continue
    if not fs: continue
    todo = [f for f in fs if AT or not os.path.exists(os.path.join(OUTD, f'f{f:04d}.png'))]
    if not todo: continue
    sc = base_scene(); sc.frame_start, sc.frame_end = T(a), T(b)
    BUILD[name](sc, a, b)
    render_frames(sc, todo, name)
