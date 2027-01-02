# Space solar power "what if" Reel: a Blender (bpy) scene rendered headless with Cycles on CPU.
# A huge (illustrative, generic) solar array unfolds in full sunlight above Earth's night side, beams power down to a
# receiver, then dissolves to a ghost; the real 2023 state follows: a small generic prototype in orbit and a faint
# signal picked up on a rooftop in Pasadena. Beats, lines and sources: docs/social/reels/solar-v1.md.
# Textures (NASA, public domain, not committed): earth_8k.jpg (SVS 3615 Blue Marble), bm2016.jpg (Black Marble 2016,
# NASA Earth Observatory image 144898, BlackMarble_2016_3km.jpg, 13500x6750), starmap_2020_4k.exr (SVS 4851).
# Usage: python3 solar.py <tex dir> <out dir> [--at 0.8,6.5,14.5] [--samples S] [--preview] [--start N --end M]
import bpy, math, sys, os, random
from mathutils import Vector, Matrix, Quaternion

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
TEX, OUTD = args[0], args[1]
def opt(k, d):
    return type(d)(args[args.index(k) + 1]) if k in args else d
SAMPLES = opt('--samples', 12)
FPS = 24
END = opt('--dur', 29.8)          # 3D part; the goal card is added in assembly
V = lambda *a: Vector(a)
T = lambda t: 1 + round(t * FPS)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = SAMPLES; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.02
sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
try: sc.cycles.denoising_prefilter = 'ACCURATE'
except Exception: pass
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 12
sc.render.use_persistent_data = True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, 100
sc.render.fps = FPS
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.12
sc.render.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'

def img(name): return bpy.data.images.load(os.path.join(TEX, name))
def mat(name): m = bpy.data.materials.new(name); m.use_nodes = True; return m, m.node_tree.nodes, m.node_tree.links
def maths(n, L):   # M('ADD', a, b): a math node; a and b are sockets or numbers
    def M(op, a, b=None, clamp=False):
        m_ = n.new('ShaderNodeMath'); m_.operation = op; m_.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): m_.inputs[i].default_value = v
            else: L.new(v, m_.inputs[i])
        return m_.outputs[0]
    def MIX(fac, a, b):   # colour mix: a where fac = 0, b where fac = 1
        x = n.new('ShaderNodeMix'); x.data_type = 'RGBA'; L.new(fac, x.inputs['Factor'])
        for sock, v in ((x.inputs[6], a), (x.inputs[7], b)):
            if isinstance(v, tuple): sock.default_value = v
            else: L.new(v, sock)
        return x.outputs[2]
    return M, MIX

# ---------- world: NASA Deep Star Map (seen, barely lights the scene) ----------
w = bpy.data.worlds.new('stars'); sc.world = w; w.use_nodes = True
nt = w.node_tree; nt.nodes.clear()
env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = img('starmap_2020_4k.exr')
bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs['Strength'].default_value = 0.55
dim = nt.nodes.new('ShaderNodeBackground'); dim.inputs['Strength'].default_value = 0.004
lp = nt.nodes.new('ShaderNodeLightPath'); wm = nt.nodes.new('ShaderNodeMixShader'); out = nt.nodes.new('ShaderNodeOutputWorld')
nt.links.new(env.outputs['Color'], bg.inputs['Color']); nt.links.new(env.outputs['Color'], dim.inputs['Color'])
nt.links.new(lp.outputs['Is Camera Ray'], wm.inputs['Fac']); nt.links.new(dim.outputs['Background'], wm.inputs[1]); nt.links.new(bg.outputs['Background'], wm.inputs[2])
nt.links.new(wm.outputs['Shader'], out.inputs['Surface'])

# ---------- the Sun: a hard key light and a visible disc ----------
S = V(-0.85, 0.35, 0.4).normalized()                       # from the scene toward the sun
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 7.0; sun.data.angle = math.radians(0.5)
sun.rotation_euler = (-S).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.mesh.primitive_uv_sphere_add(radius=9, location=tuple(S * 900)); sd = bpy.context.active_object; sd.name = 'sundisc'
m, n, L = mat('sundisc'); n.clear(); e = n.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (1, 0.93, 0.82, 1); e.inputs['Strength'].default_value = 60
o = n.new('ShaderNodeOutputMaterial'); L.new(e.outputs['Emission'], o.inputs['Surface']); sd.data.materials.append(m)
sd.visible_diffuse = sd.visible_glossy = sd.visible_shadow = False
# a soft corona around the disc (a big camera-only glow shell)
bpy.ops.mesh.primitive_uv_sphere_add(radius=60, location=tuple(S * 900)); cor = bpy.context.active_object; cor.name = 'corona'
m, n, L = mat('corona'); n.clear(); lw = n.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
fi = n.new('ShaderNodeMath'); fi.operation = 'SUBTRACT'; fi.inputs[0].default_value = 1.0; L.new(lw.outputs['Facing'], fi.inputs[1])   # 1 at the centre
pw = n.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 8.0; L.new(fi.outputs['Value'], pw.inputs[0])
p2 = n.new('ShaderNodeMath'); p2.operation = 'MULTIPLY'; p2.inputs[1].default_value = 6.0; L.new(pw.outputs['Value'], p2.inputs[0])
e = n.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (1, 0.85, 0.65, 1); L.new(p2.outputs['Value'], e.inputs['Strength'])
tr = n.new('ShaderNodeBsdfTransparent'); ad = n.new('ShaderNodeAddShader'); o = n.new('ShaderNodeOutputMaterial')
L.new(tr.outputs['BSDF'], ad.inputs[0]); L.new(e.outputs['Emission'], ad.inputs[1]); L.new(ad.outputs['Shader'], o.inputs['Surface']); cor.data.materials.append(m)
cor.visible_diffuse = cor.visible_glossy = cor.visible_shadow = False

def lit_factor(nt, lo, hi):
    n = nt.nodes; geo = n.new('ShaderNodeNewGeometry'); dot = n.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
    dot.inputs[1].default_value = tuple(S); nt.links.new(geo.outputs['Normal'], dot.inputs[0])
    mr = n.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = lo; mr.inputs['From Max'].default_value = hi
    nt.links.new(dot.outputs['Value'], mr.inputs['Value']); return mr.outputs['Result']

fill = bpy.data.objects.new('earthshine', bpy.data.lights.new('earthshine', 'SUN')); sc.collection.objects.link(fill)
fill.data.energy = 0.35; fill.data.color = (0.55, 0.7, 1.0); fill.data.angle = math.radians(30)
# ---------- Earth: Blue Marble by day, Black Marble city lights by night, a thin limb glow ----------
R_E = 10.0
bpy.ops.mesh.primitive_uv_sphere_add(segments=384, ring_count=192, radius=R_E, location=(0, 0, 0))
earth = bpy.context.active_object; earth.name = 'earth'; bpy.ops.object.shade_smooth()
m, n, L = mat('earth'); bs = n['Principled BSDF']; tx = n.new('ShaderNodeTexImage'); tx.image = img('earth_8k.jpg')
L.new(tx.outputs['Color'], bs.inputs['Base Color'])
M, MIX = maths(n, L); scol = n.new('ShaderNodeSeparateColor'); L.new(tx.outputs['Color'], scol.inputs['Color'])
ocean = M('MULTIPLY', M('MULTIPLY', M('SUBTRACT', M('SUBTRACT', scol.outputs['Blue'], scol.outputs['Red']), 0.04), 14, clamp=True), M('SUBTRACT', 1, M('MULTIPLY', scol.outputs['Green'], 4), clamp=True))   # dark blue only: not ice or cloud
L.new(M('SUBTRACT', 0.66, M('MULTIPLY', ocean, 0.44)), bs.inputs['Roughness'])
L.new(M('ADD', 0.35, M('MULTIPLY', ocean, 0.4)), bs.inputs['Specular IOR Level'])
nl = n.new('ShaderNodeTexImage'); nl.image = img('bm2016.jpg'); nl.interpolation = 'Cubic'
gam = n.new('ShaderNodeGamma'); gam.inputs['Gamma'].default_value = 1.35; L.new(nl.outputs['Color'], gam.inputs['Color'])   # deepen the moonlit ground, keep the lights
night = lit_factor(m.node_tree, 0.02, -0.14)
ms = n.new('ShaderNodeMath'); ms.operation = 'MULTIPLY'; ms.inputs[1].default_value = 2.2; L.new(night, ms.inputs[0])
L.new(gam.outputs['Color'], bs.inputs['Emission Color']); L.new(ms.outputs['Value'], bs.inputs['Emission Strength'])
earth.data.materials.append(m)

bpy.ops.mesh.primitive_uv_sphere_add(segments=192, ring_count=96, radius=R_E * 1.026, location=(0, 0, 0))
atm = bpy.context.active_object; atm.name = 'atmosphere'; bpy.ops.object.shade_smooth()
m, n, L = mat('atm'); n.clear()
lw = n.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
pw = n.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 4.0; L.new(lw.outputs['Facing'], pw.inputs[0])
day = lit_factor(m.node_tree, -0.16, 0.25)
mul = n.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; L.new(pw.outputs['Value'], mul.inputs[0]); L.new(day, mul.inputs[1])
bgeo = n.new('ShaderNodeNewGeometry'); fr = n.new('ShaderNodeMath'); fr.operation = 'SUBTRACT'; fr.inputs[0].default_value = 1.0; L.new(bgeo.outputs['Backfacing'], fr.inputs[1])
mf = n.new('ShaderNodeMath'); mf.operation = 'MULTIPLY'; L.new(mul.outputs['Value'], mf.inputs[0]); L.new(fr.outputs['Value'], mf.inputs[1])
em = n.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 3.1
sr = n.new('ShaderNodeValToRGB'); cr = sr.color_ramp
cr.elements[0].position = 0.0; cr.elements[0].color = (1.0, 0.40, 0.10, 1); cr.elements[1].position = 0.75; cr.elements[1].color = (0.16, 0.42, 1.0, 1)
cr.elements.new(0.38).color = (1.0, 0.66, 0.30, 1)
L.new(day, sr.inputs['Fac']); L.new(sr.outputs['Color'], em.inputs['Color'])
tr = n.new('ShaderNodeBsdfTransparent'); ad = n.new('ShaderNodeAddShader'); mix = n.new('ShaderNodeMixShader'); o = n.new('ShaderNodeOutputMaterial')
L.new(mf.outputs['Value'], mix.inputs['Fac']); L.new(tr.outputs['BSDF'], mix.inputs[1]); L.new(em.outputs['Emission'], mix.inputs[2]); L.new(mix.outputs['Shader'], o.inputs['Surface'])
atm.data.materials.append(m)
atm.visible_diffuse = atm.visible_glossy = atm.visible_shadow = False

# lat/lon -> a point on the (unrotated) sphere, from the mesh's own UVs (equirect: u = (lon+180)/360, v = (lat+90)/180)
me = earth.data; uvl = me.uv_layers.active.data
def local_dir(lat, lon):
    tu, tv = (lon + 180) / 360, (lat + 90) / 180
    best, bi = 9, 0
    for li, d in enumerate(uvl):
        du = abs(d.uv[0] - tu); du = min(du, 1 - du); dd = du * du + (d.uv[1] - tv) ** 2
        if dd < best: best, bi = dd, li
    vtx = me.vertices[me.loops[bi].vertex_index].co.normalized()
    # refine inside the cell: rotate the found vertex by the residual (small) lon/lat offset
    u0, v0 = uvl[bi].uv
    lon0, lat0 = u0 * 360 - 180, v0 * 180 - 90
    az0 = math.atan2(vtx.y, vtx.x); el0 = math.asin(max(-1, min(1, vtx.z)))
    az = az0 + math.radians(lon - lon0); el = el0 + math.radians(lat - lat0)
    return V(math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))

# ---------- where things are (not to scale) ----------
RX_LAT, RX_LON = 38.0, -104.0          # the dream receiver: a generic desert site, not a real facility
PAS_LAT, PAS_LON = 34.14, -118.13       # Pasadena (Caltech's campus): the real 2023 rooftop receiver
want = V(0.35, -0.75, 0.0).normalized()  # azimuth the receiver should face (near dusk on the night side)
ld = local_dir(RX_LAT, RX_LON)
ROT0 = math.atan2(want.y, want.x) - math.atan2(ld.y, ld.x)
SPIN = math.radians(5)                  # Earth turns a little over the Reel (eastward: the ground slides into night)
def earth_rot(t): return ROT0 - SPIN * 0.5 + SPIN * (t / END)
for t_ in (0, END):
    earth.rotation_euler = (0, 0, earth_rot(t_)); earth.keyframe_insert('rotation_euler', frame=T(t_))
    atm.rotation_euler = earth.rotation_euler
def linear(o):
    if o.animation_data and o.animation_data.action:
        act = o.animation_data.action
        curves = act.fcurves if hasattr(act, 'fcurves') else [c for l in act.layers for st in l.strips for cb in st.channelbags for c in cb.fcurves]
        for fc in curves:
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
linear(earth)
def surf(lat, lon, t, h=0.0):
    d = local_dir(lat, lon); d = Matrix.Rotation(earth_rot(t), 3, 'Z') @ d
    return d * (R_E + h)

def key(o, t, loc=None, rot=None):
    if loc is not None: o.location = loc; o.keyframe_insert('location', frame=T(t))
    if rot is not None: o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=T(t))

RXd = surf(RX_LAT, RX_LON, 0).normalized()
HUB = RXd * 16.0 + V(0, 0, 1.2)        # the array hangs well above the receiver (altitude not to scale)
fill.rotation_euler = (-((-HUB.normalized()) * 0.6 + S * 0.4).normalized() * -1).to_track_quat("-Z", "Y").to_euler()   # from the lit crescent side
nrm = S                                  # the array faces the Sun
ex = nrm.cross(V(0, 0, 1)).normalized(); ey = nrm.cross(ex).normalized()
def W(x, y, z=0.0): return HUB + ex * x + ey * y + nrm * z

# ---------- materials for the hardware ----------
cell, n, L = mat('cell'); b = n['Principled BSDF']; M, MIX = maths(n, L)
# each tile: 6 x 6 monocrystalline cells with clipped corners, three busbars and fine fingers, on a white backsheet,
# in a thin aluminium frame, under a cover glass with smudges, fine scratches and micrometeoroid pits (generic)
tc = n.new('ShaderNodeTexCoord'); sp = n.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sp.inputs['Vector'])
X_, Y_ = sp.outputs['X'], sp.outputs['Y']
cu = M('FRACT', M('MULTIPLY', M('ADD', X_, 0.5), 6)); cv = M('FRACT', M('MULTIPLY', M('ADD', Y_, 0.5), 6))
du = M('ABSOLUTE', M('SUBTRACT', cu, 0.5)); dv_ = M('ABSOLUTE', M('SUBTRACT', cv, 0.5))
gapm = M('GREATER_THAN', M('MAXIMUM', du, dv_), 0.484)
corner = M('GREATER_THAN', M('ADD', du, dv_), 0.9)
backm = M('MAXIMUM', gapm, corner)
bus = M('LESS_THAN', M('ABSOLUTE', M('SUBTRACT', M('FRACT', M('MULTIPLY', cu, 3)), 0.5)), 0.03)
fing = M('LESS_THAN', M('ABSOLUTE', M('SUBTRACT', M('FRACT', M('MULTIPLY', cv, 30)), 0.5)), 0.07)
edge = M('GREATER_THAN', M('MAXIMUM', M('ABSOLUTE', X_), M('ABSOLUTE', Y_)), 0.487)
oi = n.new('ShaderNodeObjectInfo')
tint = M('ADD', 0.82, M('MULTIPLY', oi.outputs['Random'], 0.36))          # each tile a slightly different shade
cb = n.new('ShaderNodeCombineColor'); L.new(M('MULTIPLY', tint, 0.03), cb.inputs[0]); L.new(M('MULTIPLY', tint, 0.055), cb.inputs[1]); L.new(M('MULTIPLY', tint, 0.17), cb.inputs[2])
col = MIX(M('MULTIPLY', fing, 0.35), cb.outputs[0], (0.05, 0.06, 0.09, 1))
col = MIX(bus, col, (0.62, 0.62, 0.64, 1))
col = MIX(M('MINIMUM', backm, M('SUBTRACT', 1, bus)), col, (0.36, 0.38, 0.42, 1))
col = MIX(edge, col, (0.58, 0.59, 0.62, 1))
L.new(col, b.inputs['Base Color'])
metal = M('MAXIMUM', M('MAXIMUM', M('MULTIPLY', bus, 0.9), edge), M('MULTIPLY', M('SUBTRACT', 1, backm), 0.6)); L.new(metal, b.inputs['Metallic'])
L.new(M('ADD', 0.17, M('MULTIPLY', backm, 0.4)), b.inputs['Roughness'])
# the cover glass: smudges, scratches, pits
sm = n.new('ShaderNodeTexNoise'); sm.inputs['Scale'].default_value = 2.5; sm.inputs['Detail'].default_value = 3
L.new(tc.outputs['Object'], sm.inputs['Vector'])
mps = n.new('ShaderNodeMapping'); mps.inputs['Scale'].default_value = (1.5, 90, 1); mps.inputs['Rotation'].default_value = (0, 0, 0.5)
L.new(tc.outputs['Object'], mps.inputs['Vector'])
sn = n.new('ShaderNodeTexNoise'); sn.inputs['Scale'].default_value = 3; sn.inputs['Detail'].default_value = 2; L.new(mps.outputs['Vector'], sn.inputs['Vector'])
scr = M('GREATER_THAN', sn.outputs['Fac'], 0.71)
vo = n.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 22; L.new(tc.outputs['Object'], vo.inputs['Vector'])
pit = M('LESS_THAN', vo.outputs['Distance'], 0.035)
crough = M('ADD', M('ADD', 0.012, M('MULTIPLY', M('SUBTRACT', sm.outputs['Fac'], 0.35, clamp=True), 0.22)), M('ADD', M('MULTIPLY', scr, 0.14), M('MULTIPLY', pit, 0.5)))
b.inputs['Coat IOR'].default_value = 1.5; L.new(crough, b.inputs['Coat Roughness']); b.inputs['Coat Tint'].default_value = (0.7, 0.75, 1.0, 1)
L.new(M('MULTIPLY', M('SUBTRACT', 1, edge), 0.7), b.inputs['Coat Weight'])
op_ = n.new('ShaderNodeTexNoise'); op_.inputs['Scale'].default_value = 1.2; L.new(tc.outputs['Object'], op_.inputs['Vector'])
cbmp = n.new('ShaderNodeBump'); cbmp.inputs['Strength'].default_value = 0.025; L.new(op_.outputs['Fac'], cbmp.inputs['Height'])
L.new(cbmp.outputs['Normal'], b.inputs['Coat Normal'])       # the glass is not perfectly flat: Earth's reflection wobbles
bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.2; bp.inputs['Distance'].default_value = 0.002
L.new(M('MAXIMUM', bus, backm), bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
# dissolve: the whole dream array fades to a faint ghost (one shared value, keyed)
fade = n.new('ShaderNodeValue'); fade.outputs[0].default_value = 1.0
trn = n.new('ShaderNodeBsdfTransparent'); gl = n.new('ShaderNodeEmission'); gl.inputs['Color'].default_value = (0.45, 0.62, 1.0, 1); gl.inputs['Strength'].default_value = 0.0
ghost = n.new('ShaderNodeAddShader'); L.new(trn.outputs['BSDF'], ghost.inputs[0]); L.new(gl.outputs['Emission'], ghost.inputs[1])
mx = n.new('ShaderNodeMixShader'); L.new(fade.outputs[0], mx.inputs['Fac']); L.new(ghost.outputs['Shader'], mx.inputs[1]); L.new(b.outputs['BSDF'], mx.inputs[2])
L.new(mx.outputs['Shader'], n['Material Output'].inputs['Surface'])
FADE = fade.outputs[0]

frame_m, n, L = mat('frame'); b = n['Principled BSDF']; b.inputs['Metallic'].default_value = 0.9
M, MIX = maths(n, L); fw = n.new('ShaderNodeTexNoise'); fw.inputs['Scale'].default_value = 14; fw.inputs['Detail'].default_value = 6
L.new(M('ADD', 0.16, M('MULTIPLY', fw.outputs['Fac'], 0.32)), b.inputs['Roughness'])
L.new(MIX(fw.outputs['Fac'], (0.66, 0.67, 0.70, 1), (0.50, 0.50, 0.52, 1)), b.inputs['Base Color'])
b.inputs['Anisotropic'].default_value = 0.6
fv = n.new('ShaderNodeValue'); trn = n.new('ShaderNodeBsdfTransparent'); gl = n.new('ShaderNodeEmission'); gl.inputs['Color'].default_value = (0.45, 0.62, 1.0, 1); gl.inputs['Strength'].default_value = 0.12
ghost = n.new('ShaderNodeAddShader'); L.new(trn.outputs['BSDF'], ghost.inputs[0]); L.new(gl.outputs['Emission'], ghost.inputs[1])
mx = n.new('ShaderNodeMixShader'); L.new(fv.outputs[0], mx.inputs['Fac']); L.new(ghost.outputs['Shader'], mx.inputs[1]); L.new(b.outputs['BSDF'], mx.inputs[2])
L.new(mx.outputs['Shader'], n['Material Output'].inputs['Surface']); fv.outputs[0].default_value = 1.0
FADE2 = fv.outputs[0]

foil, n, L = mat('foil'); b = n['Principled BSDF']; b.inputs['Base Color'].default_value = (0.86, 0.62, 0.24, 1); b.inputs['Metallic'].default_value = 0.85
wr = n.new('ShaderNodeTexNoise'); wr.inputs['Scale'].default_value = 70; wr.inputs['Detail'].default_value = 8; rr = n.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.1; rr.inputs['To Max'].default_value = 0.42
L.new(wr.outputs['Fac'], rr.inputs['Value']); L.new(rr.outputs['Result'], b.inputs['Roughness'])
cr_ = n.new('ShaderNodeTexVoronoi'); cr_.inputs['Scale'].default_value = 18; ad_ = n.new('ShaderNodeMath'); ad_.operation = 'ADD'
L.new(cr_.outputs['Distance'], ad_.inputs[0]); L.new(wr.outputs['Fac'], ad_.inputs[1])
bmp = n.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = 0.8; L.new(ad_.outputs['Value'], bmp.inputs['Height']); L.new(bmp.outputs['Normal'], b.inputs['Normal'])

def glow_mat(name, col, strength):
    m, n, L = mat(name); n.clear(); e = n.new('ShaderNodeEmission'); e.inputs['Color'].default_value = col; e.inputs['Strength'].default_value = strength
    tr = n.new('ShaderNodeBsdfTransparent'); ad = n.new('ShaderNodeAddShader'); o = n.new('ShaderNodeOutputMaterial')
    L.new(tr.outputs['BSDF'], ad.inputs[0]); L.new(e.outputs['Emission'], ad.inputs[1]); L.new(ad.outputs['Shader'], o.inputs['Surface'])
    return m, e.inputs['Strength']

# ---------- the dream array (generic, illustrative): a square field of tiles that unfolds like a fan ----------
arr = bpy.data.objects.new('array', None); sc.collection.objects.link(arr)
arr.location = HUB; arr.rotation_euler = Matrix((ex, ey, nrm)).transposed().to_euler()
NT, TS, GAP = 16, 0.34, 0.025          # 16 x 16 tiles of 0.34 units (the real thing would be kilometres wide)
QG, CURV = 0.09, 0.018                  # an extra gap between the four modules; a slight dish curve
bpy.ops.mesh.primitive_cube_add(size=1); tile_me = bpy.context.active_object.data; bpy.data.objects.remove(bpy.context.active_object)
tile_me.materials.append(cell)
bpy.ops.mesh.primitive_cube_add(size=1); back_me = bpy.context.active_object.data; bpy.data.objects.remove(bpy.context.active_object)
back_me.materials.append(frame_m)
U0, U1, U2 = 0.0, 2.6, 5.6             # unfold: columns spread 0 -> 2.6 s, rows -> 5.6 s (the hook starts mid-unfold)
def ease(a): a = max(0, min(1, a)); return a * a * (3 - 2 * a)
KT = [0.0, 0.5, 1.0, 1.5, 2.0, 2.6, 3.2, 3.8, 4.4, 5.0, 5.6]
def FX(t_, col_d): return 0.25 + 0.75 * ease((t_ + 0.6 - col_d * 0.5) / U1)
def FY(t_, row_d): return 0.3 + 0.7 * ease((t_ + 0.2 - row_d * 1.6) / (U2 - 1.6))
def place(x, y, fx, fy):   # final tile centre on the curved, gapped grid, scaled by the unfold
    X = (x + math.copysign(QG, x)) * fx; Y = (y + math.copysign(QG, y)) * fy
    return X, Y, -CURV * (X * X + Y * Y)
random.seed(3)
for i in range(NT):
    for j in range(NT):
        x = (i - (NT - 1) / 2) * (TS + GAP); y = (j - (NT - 1) / 2) * (TS + GAP)
        jx, jy = random.gauss(0, 0.012), random.gauss(0, 0.012)      # each tile sits a hair off true: glints sparkle
        col_d = abs(i - (NT - 1) / 2) / (NT / 2); row_d = abs(j - (NT - 1) / 2) / (NT / 2)
        for me_, thick, dz, s_ in ((tile_me, 0.012, 0.0, TS), (back_me, 0.02, -0.018, TS + GAP * 0.6)):
            ob = bpy.data.objects.new('t', me_); sc.collection.objects.link(ob); ob.parent = arr
            ob.scale = (s_, s_, thick)
            for t_ in KT:
                fx, fy = FX(t_, col_d), FY(t_, row_d)
                X, Y, Z = place(x, y, fx, fy)
                fold = (1 - fy) * math.radians(62) * (1 if j % 2 else -1)   # accordion pleats flatten as the rows open
                ob.location = (X, Y, Z + dz + (1 - fy) * 0.05 * (j % 2))
                ob.rotation_euler = (fold + math.atan(2 * CURV * Y) + jx, -math.atan(2 * CURV * X) + jy, 0)
                ob.keyframe_insert('location', frame=T(t_)); ob.keyframe_insert('rotation_euler', frame=T(t_))
# the structure under the tiles: a lattice of beams along every row and column line, telescoping with the unfold,
# four diagonal booms from the hub to the corners with tension cables, and edge trusses round each module
cyl = bpy.ops.mesh.primitive_cylinder_add
span = NT * (TS + GAP) / 2 + QG
def beam_between(a, b, r, m_, parent):
    mid = (a + b) / 2; dv = b - a
    cyl(vertices=6, radius=r, depth=1); o = bpy.context.active_object; o.parent = parent; o.data.materials.append(m_)
    o.location = mid; o.rotation_euler = dv.to_track_quat('Z', 'Y').to_euler(); o.scale = (1, 1, max(dv.length, 1e-4)); return o
def key_beam(o, a, b, t_):
    mid = (a + b) / 2; dv = b - a
    o.location = mid; o.rotation_euler = dv.to_track_quat('Z', 'Y').to_euler(); o.scale = (1, 1, max(dv.length, 1e-4))
    for k_ in ('location', 'rotation_euler', 'scale'): o.keyframe_insert(k_, frame=T(t_))
for k in range(NT + 1):
    c = (k - NT / 2) * (TS + GAP); d = abs(c) / (span)
    for axis in (0, 1):
        o = beam_between(V(0, 0, 0), V(0, 0, 1), 0.006, frame_m, arr)
        for t_ in KT:
            if axis == 0:   # a beam along y at column line x = c
                fx = FX(t_, d); fy = FY(t_, 1.0)
                a_ = V(*place(c or 1e-3, -span + QG, fx, fy)); b_ = V(*place(c or 1e-3, span - QG, fx, fy))
            else:
                fy = FY(t_, d); fx = FX(t_, 1.0)
                a_ = V(*place(-span + QG, c or 1e-3, fx, fy)); b_ = V(*place(span - QG, c or 1e-3, fx, fy))
            a_.z -= 0.045; b_.z -= 0.045; key_beam(o, a_, b_, t_)
for sx in (-1, 1):
    for sy in (-1, 1):
        boom = beam_between(V(0, 0, 0), V(0, 0, 1), 0.02, frame_m, arr); cab = beam_between(V(0, 0, 0), V(0, 0, 1), 0.003, frame_m, arr)
        for t_ in KT:
            tip = V(*place(sx * (span - QG), sy * (span - QG), FX(t_, 1.0), FY(t_, 1.0))); tip.z -= 0.07
            key_beam(boom, V(0, 0, -0.12), tip, t_)
            key_beam(cab, V(0, 0, -1.1), tip, t_)        # cable from the mast's foot to the boom tip
bpy.ops.mesh.primitive_cube_add(size=1); hub = bpy.context.active_object; hub.parent = arr; hub.scale = (0.5, 0.5, 0.22); hub.location = (0, 0, -0.1); hub.data.materials.append(foil)
cyl(vertices=24, radius=0.06, depth=1.6); mast = bpy.context.active_object; mast.parent = arr; mast.location = (0, 0, -0.9); mast.data.materials.append(frame_m)
for k in range(6):
    cyl(vertices=12, radius=0.05, depth=0.12); r_ = bpy.context.active_object; r_.parent = arr; r_.location = (0, 0, -0.35 - k * 0.22); r_.data.materials.append(foil)

# the transmitter: a flat antenna disc under the array, turned toward the receiver
tx_at = HUB - nrm * 1.9
to_rx = (surf(RX_LAT, RX_LON, 13.8) - tx_at).normalized()
txo = bpy.data.objects.new('tx', None); sc.collection.objects.link(txo); txo.location = tx_at
txo.rotation_euler = (-to_rx).to_track_quat('Z', 'Y').to_euler()
cyl(vertices=96, radius=1.0, depth=0.05); d_ = bpy.context.active_object; d_.parent = txo; d_.data.materials.append(frame_m)
elem, n, L = mat('elem'); b = n['Principled BSDF']; b.inputs['Base Color'].default_value = (0.75, 0.55, 0.25, 1); b.inputs['Metallic'].default_value = 1.0; b.inputs['Roughness'].default_value = 0.25
ee = n.new('ShaderNodeEmission'); ee.inputs['Color'].default_value = (1.0, 0.62, 0.3, 1); es = ee.inputs['Strength']; es.default_value = 0
ad = n.new('ShaderNodeAddShader'); L.new(b.outputs['BSDF'], ad.inputs[0]); L.new(ee.outputs['Emission'], ad.inputs[1]); L.new(ad.outputs['Shader'], n['Material Output'].inputs['Surface'])
ELEM = es
bpy.ops.mesh.primitive_cube_add(size=1); el_me = bpy.context.active_object.data; bpy.data.objects.remove(bpy.context.active_object); el_me.materials.append(elem)
for a in range(-9, 10):
    for c in range(-9, 10):
        px, py = a * 0.1 + (0.05 if c % 2 else 0), c * 0.087
        if px * px + py * py > 0.9 ** 2: continue
        ob = bpy.data.objects.new('e', el_me); sc.collection.objects.link(ob); ob.parent = txo; ob.location = (px, py, -0.035); ob.scale = (0.07, 0.07, 0.015)
# struts from the mast to the disc
for k in range(3):
    ang = k * 2 * math.pi / 3
    a_ = HUB - nrm * 1.65; b_ = tx_at + (ex * math.cos(ang) + ey * math.sin(ang)) * 0.8
    mid = (a_ + b_) / 2; dv = b_ - a_
    cyl(vertices=6, radius=0.012, depth=dv.length, location=tuple(mid)); ob = bpy.context.active_object
    ob.rotation_euler = dv.to_track_quat('Z', 'Y').to_euler(); ob.data.materials.append(frame_m)

# ---------- the beam (a picture of the idea: microwaves can't be seen) and the receiver ----------
B_ON, B_OFF = 12.8, 15.2
RXp = surf(RX_LAT, RX_LON, 13.8, 0.01)
bl = (RXp - tx_at).length
bm, n, L = mat('beam'); n.clear()
# a faint shimmering column: a slight heat-haze bend of what's behind it, plus a very faint glow that drifts downward
tco = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); L.new(tco.outputs['Object'], mp.inputs['Vector'])
mp.inputs['Scale'].default_value = (3.0, 3.0, 0.6)
nz = n.new('ShaderNodeTexNoise'); nz.noise_dimensions = '4D'; nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 4
L.new(mp.outputs['Vector'], nz.inputs['Vector'])
bump = n.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.6; L.new(nz.outputs['Fac'], bump.inputs['Height'])
rf = n.new('ShaderNodeBsdfRefraction'); rf.inputs['IOR'].default_value = 1.05; rf.inputs['Roughness'].default_value = 0.0; L.new(bump.outputs['Normal'], rf.inputs['Normal'])
lw = n.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
wv = n.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'; wv.inputs['Scale'].default_value = 1.6; wv.inputs['Distortion'].default_value = 6.0
L.new(mp.outputs['Vector'], wv.inputs['Vector'])
m1 = n.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; L.new(wv.outputs['Fac'], m1.inputs[0]); L.new(lw.outputs['Fresnel'], m1.inputs[1])
bstr = n.new('ShaderNodeValue'); bstr.outputs[0].default_value = 0
m2 = n.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; L.new(m1.outputs['Value'], m2.inputs[0]); L.new(bstr.outputs[0], m2.inputs[1])
e = n.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (1.0, 0.78, 0.5, 1); L.new(m2.outputs['Value'], e.inputs['Strength'])
hz = n.new('ShaderNodeValue'); hz.outputs[0].default_value = 0          # 0: fully transparent (beam off), 1: the haze
sep = n.new('ShaderNodeSeparateXYZ'); L.new(tco.outputs['Object'], sep.inputs['Vector'])
ab = n.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; L.new(sep.outputs['Z'], ab.inputs[0])
ends = n.new('ShaderNodeMapRange'); ends.inputs['From Min'].default_value = 0.5; ends.inputs['From Max'].default_value = 0.3; L.new(ab.outputs['Value'], ends.inputs['Value'])   # fade out at both ends
hzf = n.new('ShaderNodeMath'); hzf.operation = 'MULTIPLY'; L.new(hz.outputs[0], hzf.inputs[0]); L.new(ends.outputs['Result'], hzf.inputs[1])
hzh = n.new('ShaderNodeMath'); hzh.operation = 'MULTIPLY'; hzh.inputs[1].default_value = 0.85; L.new(hzf.outputs['Value'], hzh.inputs[0])
tr = n.new('ShaderNodeBsdfTransparent'); mxh = n.new('ShaderNodeMixShader'); L.new(hzh.outputs['Value'], mxh.inputs['Fac']); L.new(tr.outputs['BSDF'], mxh.inputs[1]); L.new(rf.outputs['BSDF'], mxh.inputs[2])
ad = n.new('ShaderNodeAddShader'); o = n.new('ShaderNodeOutputMaterial')
L.new(mxh.outputs['Shader'], ad.inputs[0]); L.new(e.outputs['Emission'], ad.inputs[1]); L.new(ad.outputs['Shader'], o.inputs['Surface'])
BEAM = bstr.outputs[0]; HAZE = hz.outputs[0]
cyl(vertices=64, radius=1, depth=1, end_fill_type='NOTHING'); beam = bpy.context.active_object; beam.name = 'beam'; beam.data.materials.append(bm)
bpy.ops.object.shade_smooth()
for v in beam.data.vertices:   # a column: about the transmitter's width at the top, the receiver's at the bottom
    v.co.x *= (0.8 if v.co.z > 0 else 0.13); v.co.y *= (0.8 if v.co.z > 0 else 0.13)
beam.location = (tx_at + RXp) / 2; beam.scale = (1, 1, bl)
beam.rotation_euler = (tx_at - RXp).to_track_quat('Z', 'Y').to_euler()
beam.visible_diffuse = beam.visible_glossy = beam.visible_shadow = False
mp.inputs['Location'].default_value = (0, 0, 0); mp.inputs['Location'].keyframe_insert('default_value', frame=1)
mp.inputs['Location'].default_value = (0, 0, END * 0.5); mp.inputs['Location'].keyframe_insert('default_value', frame=T(END))
nz.inputs['W'].default_value = 0; nz.inputs['W'].keyframe_insert('default_value', frame=1); nz.inputs['W'].default_value = END * 1.5; nz.inputs['W'].keyframe_insert('default_value', frame=T(END))
for t_, v_ in ((0, 0), (B_ON, 0), (B_ON + 0.6, 0.16), (B_OFF - 0.4, 0.16), (B_OFF + 0.2, 0)):
    BEAM.default_value = v_; BEAM.keyframe_insert('default_value', frame=T(t_))
for t_, v_ in ((0, 0), (B_ON, 0), (B_ON + 0.6, 1), (B_OFF - 0.4, 1), (B_OFF + 0.2, 0)):
    HAZE.default_value = v_; HAZE.keyframe_insert('default_value', frame=T(t_))
for t_, v_ in ((0, 0), (B_ON - 0.4, 0), (B_ON + 0.2, 3), (B_OFF - 0.4, 3), (B_OFF + 0.2, 0)):
    ELEM.default_value = v_; ELEM.keyframe_insert('default_value', frame=T(t_))
# the receiver: a round field of tilted antenna panels on the ground (a rectenna; generic, not to scale), riding with Earth
rxo = bpy.data.objects.new('rx', None); sc.collection.objects.link(rxo); rxo.parent = earth
lrx = local_dir(RX_LAT, RX_LON); rxo.location = tuple(lrx * (R_E + 0.003)); rxo.rotation_euler = lrx.to_track_quat('Z', 'Y').to_euler()
rm, n, L = mat('rect'); b = n['Principled BSDF']; b.inputs['Base Color'].default_value = (0.05, 0.055, 0.06, 1); b.inputs['Metallic'].default_value = 0.9; b.inputs['Roughness'].default_value = 0.22
rv = n.new('ShaderNodeValue'); rv.outputs[0].default_value = 0.0
b.inputs['Emission Color'].default_value = (1.0, 0.62, 0.3, 1); L.new(rv.outputs[0], b.inputs['Emission Strength'])
bpy.ops.mesh.primitive_cube_add(size=1); pan_me = bpy.context.active_object.data; bpy.data.objects.remove(bpy.context.active_object); pan_me.materials.append(rm)
RR, SP = 0.16, 0.0105
for a_ in range(-16, 17):
    for c_ in range(-16, 17):
        px, py = a_ * SP, c_ * SP * 1.25
        if px * px + py * py > RR * RR: continue
        ob = bpy.data.objects.new('p', pan_me); sc.collection.objects.link(ob); ob.parent = rxo
        ob.location = (px, py, 0.0012); ob.scale = (0.0088, 0.0082, 0.0006); ob.rotation_euler = (math.radians(28), 0, 0)
lm, lstr = glow_mat('rxlamps', (1.0, 0.8, 0.55, 1), 2.0)
for k in range(56):   # service lights round the edge (always on: it's night)
    ang = 2 * math.pi * k / 56
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=4, radius=0.0012); d_ = bpy.context.active_object; d_.parent = rxo
    d_.location = (math.cos(ang) * (RR + 0.006), math.sin(ang) * (RR + 0.006), 0.001); d_.data.materials.append(lm)
for t_, v_ in ((0, 0), (B_ON + 0.4, 0), (B_ON + 1.0, 1.2), (B_OFF - 0.3, 1.2), (B_OFF + 0.4, 0)):
    rv.outputs[0].default_value = v_; rv.outputs[0].keyframe_insert('default_value', frame=T(t_))
# a soft warm glow at the base of the column while the beam is on (illustrative)
gm_, n, L = mat('rxglow'); n.clear()
tco = n.new('ShaderNodeTexCoord'); vl = n.new('ShaderNodeVectorMath'); vl.operation = 'LENGTH'; L.new(tco.outputs['Object'], vl.inputs[0])
fall = n.new('ShaderNodeMapRange'); fall.inputs['From Min'].default_value = 0.24; fall.inputs['From Max'].default_value = 0.0; L.new(vl.outputs['Value'], fall.inputs['Value'])
p2 = n.new('ShaderNodeMath'); p2.operation = 'POWER'; p2.inputs[1].default_value = 2.0; L.new(fall.outputs['Result'], p2.inputs[0])
gv = n.new('ShaderNodeValue'); gv.outputs[0].default_value = 0
mg = n.new('ShaderNodeMath'); mg.operation = 'MULTIPLY'; L.new(p2.outputs['Value'], mg.inputs[0]); L.new(gv.outputs[0], mg.inputs[1])
e = n.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (1.0, 0.66, 0.34, 1); L.new(mg.outputs['Value'], e.inputs['Strength'])
tr = n.new('ShaderNodeBsdfTransparent'); ad = n.new('ShaderNodeAddShader'); o = n.new('ShaderNodeOutputMaterial')
L.new(tr.outputs['BSDF'], ad.inputs[0]); L.new(e.outputs['Emission'], ad.inputs[1]); L.new(ad.outputs['Shader'], o.inputs['Surface'])
bpy.ops.mesh.primitive_circle_add(vertices=64, radius=0.24, fill_type='NGON'); gd = bpy.context.active_object; gd.parent = rxo; gd.location = (0, 0, 0.004); gd.data.materials.append(gm_)
gd.visible_diffuse = gd.visible_glossy = gd.visible_shadow = False
for t_, v_ in ((0, 0), (B_ON + 0.3, 0), (B_ON + 1.0, 0.9), (B_OFF - 0.3, 0.9), (B_OFF + 0.4, 0)):
    gv.outputs[0].default_value = v_; gv.outputs[0].keyframe_insert('default_value', frame=T(t_))
rl = bpy.data.objects.new('rxlight', bpy.data.lights.new('rxlight', 'POINT')); sc.collection.objects.link(rl); rl.parent = rxo; rl.location = (0, 0, 0.12)
rl.data.color = (1, 0.7, 0.4); rl.data.shadow_soft_size = 0.2
for t_, v_ in ((0, 0), (B_ON + 0.4, 0), (B_ON + 1.0, 0.15), (B_OFF - 0.3, 0.15), (B_OFF + 0.4, 0)):
    rl.data.energy = v_; rl.data.keyframe_insert('energy', frame=T(t_))

# the dream dissolves (16.8-18.2 s), then is hidden
for ob in list(arr.children_recursive):
    ob.hide_render = False; ob.keyframe_insert('hide_render', frame=T(16.1)); ob.hide_render = True; ob.keyframe_insert('hide_render', frame=T(16.1) + 1)
# the dream dissolves to a ghost (16.8-18.0 s)
for t_, v_ in ((0, 1), (14.9, 1), (16.0, 0)):
    FADE.default_value = v_; FADE.keyframe_insert('default_value', frame=T(t_))
    FADE2.default_value = v_; FADE2.keyframe_insert('default_value', frame=T(t_))
for ob in [hub, mast, txo] + list(txo.children) + [c for c in arr.children if c.data and c.data.materials and c.data.materials[0] == foil]:
    ob.hide_render = False; ob.keyframe_insert('hide_render', frame=T(16.1)); ob.hide_render = True; ob.keyframe_insert('hide_render', frame=T(16.1) + 1)
for ob in bpy.data.objects:
    if ob.name.startswith('Cylinder') and ob.parent is None and ob.data.materials and ob.data.materials[0] == frame_m:   # struts
        ob.hide_render = False; ob.keyframe_insert('hide_render', frame=T(16.1)); ob.hide_render = True; ob.keyframe_insert('hide_render', frame=T(16.1) + 1)
for ob in txo.children:
    pass

# ---------- 2023, real: a small generic prototype in low orbit, and a faint signal at a rooftop in Pasadena ----------
PASd = surf(PAS_LAT, PAS_LON, 21.8).normalized()
P_AT = PASd * 11.6 + V(0, 0, 0.3)                 # low orbit (not to scale)
proto = bpy.data.objects.new('proto', None); sc.collection.objects.link(proto)
proto.location = P_AT; proto.scale = (0.16, 0.16, 0.16)
proto.rotation_euler = Matrix((ex, ey, nrm)).transposed().to_euler()
def pp(op, m_, scale, loc, rot=(0, 0, 0), **kw):
    op(**kw); o = bpy.context.active_object; o.parent = proto; o.scale = scale; o.location = loc; o.rotation_euler = rot; o.data.materials.append(m_); return o
cube = bpy.ops.mesh.primitive_cube_add
pp(cube, foil, (0.9, 0.9, 0.7), (0, 0, 0), size=1)                              # the body, in crinkled foil
for sx in (-1, 1):                                                                # a frame of struts round the body
    for sy in (-1, 1):
        pp(cyl, frame_m, (0.025, 0.025, 0.74), (sx * 0.46, sy * 0.46, 0), vertices=8)
        pp(cyl, frame_m, (0.025, 0.025, 0.94), (sx * 0.46, 0, sy * 0.36), (math.radians(90), 0, 0), vertices=8)
        pp(cyl, frame_m, (0.025, 0.025, 0.94), (0, sx * 0.46, sy * 0.36), (0, math.radians(90), 0), vertices=8)
p_cell, n, L = mat('pcell'); b = n['Principled BSDF']
b.inputs['Coat Weight'].default_value = 0.7; b.inputs['Coat Roughness'].default_value = 0.05
tc2 = n.new('ShaderNodeTexCoord'); br2 = n.new('ShaderNodeTexBrick'); L.new(tc2.outputs['UV'], br2.inputs['Vector'])
br2.inputs['Color1'].default_value = (0.03, 0.03, 0.09, 1); br2.inputs['Color2'].default_value = (0.05, 0.04, 0.12, 1)
br2.inputs['Mortar'].default_value = (0.55, 0.5, 0.42, 1); br2.inputs['Scale'].default_value = 3; br2.inputs['Mortar Size'].default_value = 0.03; br2.offset = 0.0
br2.inputs['Color1'].default_value = (0.03, 0.05, 0.16, 1); br2.inputs['Color2'].default_value = (0.035, 0.06, 0.19, 1); br2.inputs['Mortar'].default_value = (0.6, 0.6, 0.62, 1)
L.new(br2.outputs['Color'], b.inputs['Base Color']); b.inputs['Metallic'].default_value = 0.6; b.inputs['Roughness'].default_value = 0.15
for sgn in (-1, 1):                                                              # two small wings of thin-film tiles on booms
    pp(cyl, frame_m, (0.02, 0.02, 0.5), (sgn * 0.7, 0, 0.36), (0, math.radians(90), 0), vertices=8)
    pp(cube, frame_m, (1.62, 0.92, 0.015), (sgn * 1.75, 0, 0.36), size=1)
    for ti in range(6):
        for tj in range(3):
            pp(cube, p_cell, (0.24, 0.26, 0.02), (sgn * (1.05 + ti * 0.27), (tj - 1) * 0.29, 0.372), size=1)
pp(cube, frame_m, (0.78, 0.78, 0.04), (0, 0, -0.37), size=1)
pe = pp(cube, elem, (0.62, 0.62, 0.01), (0, 0, -0.395), size=1)                 # a small antenna panel underneath,
for ai in range(5):                                                               # with a grid of little patches (generic)
    for aj in range(5):
        pp(cube, frame_m, (0.08, 0.08, 0.012), ((ai - 2) * 0.12, (aj - 2) * 0.12, -0.405), size=1)
pp(cyl, frame_m, (0.02, 0.02, 0.35), (0.3, 0.3, 0.52), vertices=8)
pp(cyl, frame_m, (0.09, 0.09, 0.02), (0.3, 0.3, 0.7), (math.radians(25), 0, 0), vertices=24)
for k in range(4):
    pp(cube, foil, (0.16, 0.12, 0.1), (-0.25 + k * 0.17, -0.5, -0.1 + (k % 2) * 0.15), size=1)   # small equipment boxes
# its faint signal: a very thin, flickering thread to the rooftop
PASp = surf(PAS_LAT, PAS_LON, 21.8, 0.005)
fm, fstr = glow_mat('thread', (1.0, 0.7, 0.4, 1), 0)
cyl(vertices=12, radius=0.0022, depth=1, end_fill_type='NOTHING'); th = bpy.context.active_object; th.data.materials.append(fm)
th.location = (P_AT + PASp) / 2; th.scale = (1, 1, (P_AT - PASp).length); th.rotation_euler = (P_AT - PASp).to_track_quat('Z', 'Y').to_euler()
th.visible_diffuse = th.visible_glossy = th.visible_shadow = False
random.seed(8)
kt = [(0, 0), (20.7, 0)]
t_ = 20.9
while t_ < END:
    kt.append((t_, random.choice((0.15, 0.3, 0.5, 0.06)))); t_ += random.uniform(0.12, 0.3)
for t_, v_ in kt:
    fstr.default_value = v_; fstr.keyframe_insert('default_value', frame=T(t_))
# the rooftop pin: a small dot and a thin pulsing ring, riding with Earth
pin = bpy.data.objects.new('pin', None); sc.collection.objects.link(pin); pin.parent = earth
lp_ = local_dir(PAS_LAT, PAS_LON); pin.location = tuple(lp_ * (R_E + 0.006)); pin.rotation_euler = lp_.to_track_quat('Z', 'Y').to_euler()
pm, pstr = glow_mat('pin', (1.0, 0.75, 0.45, 1), 0)
bpy.ops.mesh.primitive_circle_add(vertices=32, radius=0.018, fill_type='NGON'); dot = bpy.context.active_object; dot.parent = pin; dot.location = (0, 0, 0); dot.data.materials.append(pm)
bpy.ops.mesh.primitive_torus_add(major_radius=0.07, minor_radius=0.004, major_segments=64, minor_segments=6); ring = bpy.context.active_object; ring.parent = pin; ring.location = (0, 0, 0); ring.data.materials.append(pm)
for t_, v_ in ((0, 0), (21.7, 0), (22.2, 8), (END, 8)):
    pstr.default_value = v_; pstr.keyframe_insert('default_value', frame=T(t_))
t_ = 22.2
while t_ < END:
    ring.scale = (0.5, 0.5, 0.5); ring.keyframe_insert('scale', frame=T(t_)); ring.scale = (1.6, 1.6, 1.6); ring.keyframe_insert('scale', frame=T(t_ + 1.2)); t_ += 1.2
pe_m = pe  # the prototype's small antenna glows weakly while it transmits
for ob in [proto] + list(proto.children):
    ob.hide_render = True; ob.keyframe_insert('hide_render', frame=T(14.7)); ob.hide_render = False; ob.keyframe_insert('hide_render', frame=T(14.7) + 1)

# ---------- the camera: one continuous path, aimed at a moving look point ----------
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 24; cam.data.clip_start = 0.005; cam.data.clip_end = 3000
look = bpy.data.objects.new('look', None); sc.collection.objects.link(look)
tcn = cam.constraints.new('TRACK_TO'); tcn.target = look; tcn.track_axis = 'TRACK_NEGATIVE_Z'; tcn.up_axis = 'UP_Y'
up = HUB.normalized(); side = up.cross(ex).normalized()
# the pass: on the sunlit side, moving sideways past the array, Earth's limb behind it
dP = (-S * 0.8 - up * 0.6).normalized(); lat_ = dP.cross(up).normalized()
a1 = S.cross(up).normalized(); a2 = a1.cross(S).normalized()
def sv(dist, p_, q_):   # a camera on the array's shadow side, looking halfway between the array and the Sun
    c = HUB - S * dist + a1 * p_ + a2 * q_; return c, c + ((HUB - c).normalized() + S).normalized() * 5
SV1, SV2 = sv(6.0, -2.2, 2.0), sv(5.6, -4.4, 0.6)
ck = [  # (time, camera, look, lens): built around the measured line times in solar.mjs
    (0.0,  HUB + nrm * 1.45 + up * 2.45 + ex * 2.5, HUB - up * 2.15 + ex * 0.15, 20),   # hook: over the opening array, glints; Earth's limb
    (2.4,  HUB + nrm * 1.7 + up * 2.7 + ex * 1.9, HUB - up * 2.4 - ex * 0.2, 20),   #   and sunrise band beyond it
    (4.4,  W(3.0, -3.4, -1.4) - up * 1.5, RXd * R_E * 0.98 + up * 1.5, 24),   # down past the array to the night below
    (6.5,  RXd * 12.6 + side * 1.4 - nrm * 1.2, RXd * R_E + nrm * 2.2, 22),   # the night side and the terminator
    (8.9,  SV1[0], SV1[1], 22),        # looking back up from the shadow side: the Sun comes out past the array's edge
    (11.3, SV2[0], SV2[1], 22),        #   the transmitter hangs below it
    (13.7, RXp + up * 1.5 + side * 0.7 + nrm * 0.4, RXp + up * 0.2, 24),   # ride the beam down; the field from altitude
    (15.2, RXp + up * 0.9 + side * 0.4, RXp, 28),
    (16.3, P_AT + up * 0.5 + side * 0.95 + nrm * 0.18, P_AT, 34),   # breath: the dream is gone; what's real
    (19.9, P_AT + up * 0.28 + side * 0.5 + nrm * 0.14, P_AT, 34),
    (22.9, P_AT + up * 1.1 + side * 1.6 + nrm * 0.6, P_AT * 0.72 + PASp * 0.28, 30),   # the faint thread down to the rooftop
    (END,  P_AT + up * 5.5 + side * 5.5 + nrm * 2.5, (P_AT * 0.5 + PASp * 0.5) + up * 1.2, 26),   # pull away: still faint
]
for t_, c_, l_, lens in ck:
    key(cam, t_, tuple(c_)); key(look, t_, tuple(l_))
    cam.data.lens = lens; cam.data.keyframe_insert('lens', frame=T(t_))

if '--suntest' in args:   # candidate cameras on the shadow side, the Sun peeking past the array's edge (look-dev helper)
    sc.frame_set(T(9.0)); cam.constraints.clear(); cam.animation_data_clear(); cam.data.animation_data_clear(); cam.data.lens = 22
    sc.render.resolution_percentage = 20; sc.cycles.samples = 4; sc.cycles.use_denoising = False; sc.render.use_motion_blur = False
    os.makedirs(OUTD, exist_ok=True); a1 = S.cross(up).normalized(); a2 = a1.cross(S).normalized()
    for dist in (3.5, 6.0):
        for p_ in (2.2, 3.0, 3.8):
            for q_ in (-2.0, 0.0, 2.0):
                for sg in (-1, 1):
                    c = HUB - S * dist + a1 * p_ * sg + a2 * q_
                    if c.length < R_E * 1.05: continue
                    d_ = ((HUB - c).normalized() + S).normalized()
                    cam.location = c; cam.rotation_euler = d_.to_track_quat('-Z', 'Y').to_euler()
                    sc.render.filepath = os.path.join(OUTD, f's_{dist}_{p_*sg}_{q_}.png'); bpy.ops.render.render(write_still=True)
    sys.exit(0)
if '--hooktest' in args:   # try candidate hook cameras (a look-dev helper)
    sc.frame_set(T(2.0)); cam.constraints.clear(); cam.animation_data_clear(); cam.data.animation_data_clear(); cam.data.lens = 20
    sc.render.resolution_percentage = 20; sc.cycles.samples = 4; sc.cycles.use_denoising = False; sc.render.use_motion_blur = False
    os.makedirs(OUTD, exist_ok=True); k = 0
    for dn in (-3.0, -1.5, 0.0, 1.5, 3.0):          # along the normal (toward the Sun +)
        for du in (-2.5, 0.0, 2.5):                  # along up
            for dl in (-2.5, 2.5):                   # sideways
                c = HUB + nrm * dn + up * du + ex * dl
                if c.length < R_E * 1.05: continue
                tgt = HUB - up * 2.2                 # past the array toward Earth
                cam.location = c; cam.rotation_euler = (tgt - c).to_track_quat('-Z', 'Y').to_euler()
                sc.render.filepath = os.path.join(OUTD, f'h{k:02d}_{dn}_{du}_{dl}.png'); bpy.ops.render.render(write_still=True); k += 1
    sys.exit(0)
if '--res' in args:
    sc.render.resolution_percentage = opt('--res', 50)
if '--preview' in args:
    sc.render.resolution_percentage = 25; sc.cycles.samples = 4; sc.cycles.use_denoising = False; sc.render.use_motion_blur = False
sc.frame_start, sc.frame_end = 1, T(END) - 1
os.makedirs(OUTD, exist_ok=True)
from bpy_extras.object_utils import world_to_camera_view
import json
def sun_meta(path):   # where the Sun is on screen (0-1, y up), for the lens flare in grade.py
    p = world_to_camera_view(sc, cam, S * 900)
    json.dump({'x': p.x, 'y': p.y, 'front': p.z > 0}, open(path[:-4] + '.json', 'w'))
if '--at' in args:
    for t_ in [float(x) for x in opt('--at', '').split(',')]:
        sc.frame_set(T(t_)); sc.render.filepath = os.path.join(OUTD, f'still_{t_:05.2f}s.png'); bpy.ops.render.render(write_still=True); sun_meta(sc.render.filepath)
else:
    sc.frame_start = opt('--start', sc.frame_start); sc.frame_end = opt('--end', sc.frame_end); sc.frame_step = opt('--step', 1)
    todo = [f for f in range(sc.frame_start, sc.frame_end + 1, sc.frame_step) if not os.path.exists(os.path.join(OUTD, f'f{f:04d}.png'))]
    for f in todo:
        sc.frame_set(f); sc.render.filepath = os.path.join(OUTD, f'f{f:04d}.png'); bpy.ops.render.render(write_still=True); sun_meta(sc.render.filepath)
