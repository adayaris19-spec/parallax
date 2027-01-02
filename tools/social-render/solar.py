# Space solar power "what if" Reel: a Blender (bpy) scene rendered headless with Cycles on CPU.
# A huge (illustrative, generic) solar array unfolds in full sunlight above Earth's night side, beams power down to a
# receiver, then dissolves to a ghost; the real 2023 state follows: a small generic prototype in orbit and a faint
# signal picked up on a rooftop in Pasadena. Beats, lines and sources: docs/social/reels/solar-v1.md.
# Textures (NASA, public domain, not committed): earth_8k.jpg (SVS 3615 Blue Marble), night8k.jpg (Black Marble 2012,
# images.nasa.gov GSFC_20171208_Archive_e001589, resized to 8192x4096), starmap_2020_4k.exr (SVS 4851).
# Usage: python3 solar.py <tex dir> <out dir> [--at 0.8,6.5,14.5] [--samples S] [--preview] [--start N --end M]
import bpy, math, sys, os, random
from mathutils import Vector, Matrix, Quaternion

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
TEX, OUTD = args[0], args[1]
def opt(k, d):
    return type(d)(args[args.index(k) + 1]) if k in args else d
SAMPLES = opt('--samples', 4)
FPS = 24
END = opt('--dur', 29.5)          # 3D part; the goal card is added in assembly
V = lambda *a: Vector(a)
T = lambda t: 1 + round(t * FPS)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = SAMPLES; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.04
sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
try: sc.cycles.denoising_prefilter = 'FAST'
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
pw = n.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 5.0; L.new(lw.outputs['Facing'], pw.inputs[0])
inv = n.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; L.new(pw.outputs['Value'], inv.inputs[1])
p2 = n.new('ShaderNodeMath'); p2.operation = 'POWER'; p2.inputs[1].default_value = 3.0; L.new(inv.outputs['Value'], p2.inputs[0])
e = n.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (1, 0.85, 0.65, 1); L.new(p2.outputs['Value'], e.inputs['Strength'])
tr = n.new('ShaderNodeBsdfTransparent'); ad = n.new('ShaderNodeAddShader'); o = n.new('ShaderNodeOutputMaterial')
L.new(tr.outputs['BSDF'], ad.inputs[0]); L.new(e.outputs['Emission'], ad.inputs[1]); L.new(ad.outputs['Shader'], o.inputs['Surface']); cor.data.materials.append(m)
cor.visible_diffuse = cor.visible_glossy = cor.visible_shadow = False

def lit_factor(nt, lo, hi):
    n = nt.nodes; geo = n.new('ShaderNodeNewGeometry'); dot = n.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
    dot.inputs[1].default_value = tuple(S); nt.links.new(geo.outputs['Normal'], dot.inputs[0])
    mr = n.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = lo; mr.inputs['From Max'].default_value = hi
    nt.links.new(dot.outputs['Value'], mr.inputs['Value']); return mr.outputs['Result']

# ---------- Earth: Blue Marble by day, Black Marble city lights by night, a thin limb glow ----------
R_E = 10.0
bpy.ops.mesh.primitive_uv_sphere_add(segments=384, ring_count=192, radius=R_E, location=(0, 0, 0))
earth = bpy.context.active_object; earth.name = 'earth'; bpy.ops.object.shade_smooth()
m, n, L = mat('earth'); bs = n['Principled BSDF']; tx = n.new('ShaderNodeTexImage'); tx.image = img('earth_8k.jpg')
L.new(tx.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = 0.62
nl = n.new('ShaderNodeTexImage'); nl.image = img('night8k.jpg')
iso = n.new('ShaderNodeValToRGB'); iso.color_ramp.elements[0].position = 0.10; iso.color_ramp.elements[0].color = (0, 0, 0, 1)
iso.color_ramp.elements[1].position = 0.95; iso.color_ramp.elements[1].color = (1.0, 0.70, 0.36, 1)
L.new(nl.outputs['Color'], iso.inputs['Fac'])
night = lit_factor(m.node_tree, 0.03, -0.12)
ms = n.new('ShaderNodeMath'); ms.operation = 'MULTIPLY'; ms.inputs[1].default_value = 3.0; L.new(night, ms.inputs[0])
L.new(iso.outputs['Color'], bs.inputs['Emission Color']); L.new(ms.outputs['Value'], bs.inputs['Emission Strength'])
earth.data.materials.append(m)

bpy.ops.mesh.primitive_uv_sphere_add(segments=192, ring_count=96, radius=R_E * 1.018, location=(0, 0, 0))
atm = bpy.context.active_object; atm.name = 'atmosphere'; bpy.ops.object.shade_smooth()
m, n, L = mat('atm'); n.clear()
lw = n.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
pw = n.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 6.0; L.new(lw.outputs['Facing'], pw.inputs[0])
day = lit_factor(m.node_tree, 0.05, 0.6)
mul = n.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; L.new(pw.outputs['Value'], mul.inputs[0]); L.new(day, mul.inputs[1])
bgeo = n.new('ShaderNodeNewGeometry'); fr = n.new('ShaderNodeMath'); fr.operation = 'SUBTRACT'; fr.inputs[0].default_value = 1.0; L.new(bgeo.outputs['Backfacing'], fr.inputs[1])
mf = n.new('ShaderNodeMath'); mf.operation = 'MULTIPLY'; L.new(mul.outputs['Value'], mf.inputs[0]); L.new(fr.outputs['Value'], mf.inputs[1])
em = n.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.16, 0.40, 1.0, 1); em.inputs['Strength'].default_value = 2.4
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
nrm = S                                  # the array faces the Sun
ex = nrm.cross(V(0, 0, 1)).normalized(); ey = nrm.cross(ex).normalized()
def W(x, y, z=0.0): return HUB + ex * x + ey * y + nrm * z

# ---------- materials for the hardware ----------
cell, n, L = mat('cell'); b = n['Principled BSDF']
b.inputs['Coat Weight'].default_value = 0.7; b.inputs['Coat Roughness'].default_value = 0.05; b.inputs['Coat Tint'].default_value = (0.6, 0.6, 1.0, 1)
tc = n.new('ShaderNodeTexCoord'); br = n.new('ShaderNodeTexBrick'); L.new(tc.outputs['UV'], br.inputs['Vector'])
br.inputs['Color1'].default_value = (0.02, 0.03, 0.10, 1); br.inputs['Color2'].default_value = (0.03, 0.045, 0.14, 1)
br.inputs['Mortar'].default_value = (0.42, 0.43, 0.48, 1); br.inputs['Scale'].default_value = 7; br.inputs['Mortar Size'].default_value = 0.012
br.offset = 0.0; br.squash = 1.0; br.inputs['Brick Width'].default_value = 0.5; br.inputs['Row Height'].default_value = 0.25
L.new(br.outputs['Color'], b.inputs['Base Color']); b.inputs['Metallic'].default_value = 0.6; b.inputs['Roughness'].default_value = 0.14
ns = n.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 40; bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.05
L.new(br.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
# dissolve: the whole dream array fades to a faint ghost (one shared value, keyed)
fade = n.new('ShaderNodeValue'); fade.outputs[0].default_value = 1.0
trn = n.new('ShaderNodeBsdfTransparent'); gl = n.new('ShaderNodeEmission'); gl.inputs['Color'].default_value = (0.45, 0.62, 1.0, 1); gl.inputs['Strength'].default_value = 0.0
ghost = n.new('ShaderNodeAddShader'); L.new(trn.outputs['BSDF'], ghost.inputs[0]); L.new(gl.outputs['Emission'], ghost.inputs[1])
mx = n.new('ShaderNodeMixShader'); L.new(fade.outputs[0], mx.inputs['Fac']); L.new(ghost.outputs['Shader'], mx.inputs[1]); L.new(b.outputs['BSDF'], mx.inputs[2])
L.new(mx.outputs['Shader'], n['Material Output'].inputs['Surface'])
FADE = fade.outputs[0]

frame_m, n, L = mat('frame'); b = n['Principled BSDF']; b.inputs['Base Color'].default_value = (0.62, 0.63, 0.66, 1); b.inputs['Metallic'].default_value = 0.9; b.inputs['Roughness'].default_value = 0.28
fv = n.new('ShaderNodeValue'); trn = n.new('ShaderNodeBsdfTransparent'); gl = n.new('ShaderNodeEmission'); gl.inputs['Color'].default_value = (0.45, 0.62, 1.0, 1); gl.inputs['Strength'].default_value = 0.12
ghost = n.new('ShaderNodeAddShader'); L.new(trn.outputs['BSDF'], ghost.inputs[0]); L.new(gl.outputs['Emission'], ghost.inputs[1])
mx = n.new('ShaderNodeMixShader'); L.new(fv.outputs[0], mx.inputs['Fac']); L.new(ghost.outputs['Shader'], mx.inputs[1]); L.new(b.outputs['BSDF'], mx.inputs[2])
L.new(mx.outputs['Shader'], n['Material Output'].inputs['Surface']); fv.outputs[0].default_value = 1.0
FADE2 = fv.outputs[0]

foil, n, L = mat('foil'); b = n['Principled BSDF']; b.inputs['Base Color'].default_value = (0.86, 0.62, 0.24, 1); b.inputs['Metallic'].default_value = 0.85
wr = n.new('ShaderNodeTexNoise'); wr.inputs['Scale'].default_value = 70; wr.inputs['Detail'].default_value = 8; rr = n.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.22; rr.inputs['To Max'].default_value = 0.55
L.new(wr.outputs['Fac'], rr.inputs['Value']); L.new(rr.outputs['Result'], b.inputs['Roughness'])
bmp = n.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = 1.0; L.new(wr.outputs['Fac'], bmp.inputs['Height']); L.new(bmp.outputs['Normal'], b.inputs['Normal'])

def glow_mat(name, col, strength):
    m, n, L = mat(name); n.clear(); e = n.new('ShaderNodeEmission'); e.inputs['Color'].default_value = col; e.inputs['Strength'].default_value = strength
    tr = n.new('ShaderNodeBsdfTransparent'); ad = n.new('ShaderNodeAddShader'); o = n.new('ShaderNodeOutputMaterial')
    L.new(tr.outputs['BSDF'], ad.inputs[0]); L.new(e.outputs['Emission'], ad.inputs[1]); L.new(ad.outputs['Shader'], o.inputs['Surface'])
    return m, e.inputs['Strength']

# ---------- the dream array (generic, illustrative): a square field of tiles that unfolds like a fan ----------
arr = bpy.data.objects.new('array', None); sc.collection.objects.link(arr)
arr.location = HUB; arr.rotation_euler = Matrix((ex, ey, nrm)).transposed().to_euler()
NT, TS, GAP = 16, 0.34, 0.025          # 16 x 16 tiles of 0.34 units (the real thing would be kilometres wide)
bpy.ops.mesh.primitive_cube_add(size=1); tile_me = bpy.context.active_object.data; bpy.data.objects.remove(bpy.context.active_object)
tile_me.materials.append(cell)
bpy.ops.mesh.primitive_cube_add(size=1); back_me = bpy.context.active_object.data; bpy.data.objects.remove(bpy.context.active_object)
back_me.materials.append(frame_m)
U0, U1, U2 = 0.0, 2.6, 5.6             # unfold: columns spread 0 -> 2.6 s, rows 1.4 -> 5.6 s (the hook starts mid-unfold)
def ease(a): a = max(0, min(1, a)); return a * a * (3 - 2 * a)
random.seed(3)
for i in range(NT):
    for j in range(NT):
        x = (i - (NT - 1) / 2) * (TS + GAP); y = (j - (NT - 1) / 2) * (TS + GAP)
        if abs(x) < 0.4 and abs(y) < 0.4: continue             # the hub
        for me_, thick, dz, s_ in ((tile_me, 0.012, 0.0, TS), (back_me, 0.008, -0.011, TS + GAP * 0.8)):
            ob = bpy.data.objects.new('t', me_); sc.collection.objects.link(ob); ob.parent = arr
            ob.scale = (s_, s_, thick)
            col_d = abs(i - (NT - 1) / 2) / (NT / 2); row_d = abs(j - (NT - 1) / 2) / (NT / 2)
            for t_ in [0.0, 0.7, 1.4, 2.1, 2.8, 3.5, 4.2, 4.9, 5.6]:
                fx = 0.25 + 0.75 * ease((t_ + 0.6 - col_d * 0.5) / U1)
                fy = 0.3 + 0.7 * ease((t_ + 0.2 - row_d * 1.6) / (U2 - 1.6))
                fold = (1 - fy) * math.radians(62) * (1 if j % 2 else -1)   # accordion pleats flatten as the rows open
                ob.location = (x * fx, y * fy, dz + (1 - fy) * 0.05 * (j % 2)); ob.rotation_euler = (fold, 0, 0)
                ob.keyframe_insert('location', frame=T(t_)); ob.keyframe_insert('rotation_euler', frame=T(t_))
# the backbone: two trusses that telescope out with the array, and the hub
cyl = bpy.ops.mesh.primitive_cylinder_add
span = NT * (TS + GAP) / 2
for ax, (t0, t1) in ((0, (U0, U1)), (1, (1.4, U2 - 0.6))):
    for off in (-0.035, 0.035):
        cyl(vertices=8, radius=0.018, depth=1); ob = bpy.context.active_object; ob.parent = arr; ob.data.materials.append(frame_m)
        ob.rotation_euler = (0, math.radians(90), 0) if ax == 0 else (math.radians(90), 0, 0)
        ob.location = (0, off, -0.03) if ax == 0 else (off, 0, -0.03)
        for t_, f_ in ((t0 - 0.2, 0.2), (t1, 1.0)):
            ob.scale = (1, 1, 2 * span * f_); ob.keyframe_insert('scale', frame=T(max(0, t_)))
bpy.ops.mesh.primitive_cube_add(size=1); hub = bpy.context.active_object; hub.parent = arr; hub.scale = (0.5, 0.5, 0.22); hub.location = (0, 0, -0.1); hub.data.materials.append(foil)
cyl(vertices=24, radius=0.06, depth=1.6); mast = bpy.context.active_object; mast.parent = arr; mast.location = (0, 0, -0.9); mast.data.materials.append(frame_m)
for k in range(6):
    cyl(vertices=12, radius=0.05, depth=0.12); r_ = bpy.context.active_object; r_.parent = arr; r_.location = (0, 0, -0.35 - k * 0.22); r_.data.materials.append(foil)

# the transmitter: a flat antenna disc under the array, turned toward the receiver
tx_at = HUB - nrm * 1.9
to_rx = (surf(RX_LAT, RX_LON, 13.5) - tx_at).normalized()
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
B_ON, B_OFF = 12.5, 14.9
RXp = surf(RX_LAT, RX_LON, 13.5, 0.01)
bl = (RXp - tx_at).length
bm, n, L = mat('beam'); n.clear()
lw = n.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
pw = n.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 0.6; L.new(lw.outputs['Facing'], pw.inputs[0])
inv = n.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; L.new(pw.outputs['Value'], inv.inputs[1])
tco = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); L.new(tco.outputs['Object'], mp.inputs['Vector'])
wv = n.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'; wv.inputs['Scale'].default_value = 1.2; wv.inputs['Distortion'].default_value = 2.0
L.new(mp.outputs['Vector'], wv.inputs['Vector'])
rng = n.new('ShaderNodeMapRange'); rng.inputs['To Min'].default_value = 0.55; rng.inputs['To Max'].default_value = 1.0; L.new(wv.outputs['Fac'], rng.inputs['Value'])
m1 = n.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; L.new(inv.outputs['Value'], m1.inputs[0]); L.new(rng.outputs['Result'], m1.inputs[1])
bstr = n.new('ShaderNodeValue'); bstr.outputs[0].default_value = 0
m2 = n.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; L.new(m1.outputs['Value'], m2.inputs[0]); L.new(bstr.outputs[0], m2.inputs[1])
e = n.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (1.0, 0.66, 0.32, 1); L.new(m2.outputs['Value'], e.inputs['Strength'])
tr = n.new('ShaderNodeBsdfTransparent'); ad = n.new('ShaderNodeAddShader'); o = n.new('ShaderNodeOutputMaterial')
L.new(tr.outputs['BSDF'], ad.inputs[0]); L.new(e.outputs['Emission'], ad.inputs[1]); L.new(ad.outputs['Shader'], o.inputs['Surface'])
BEAM = bstr.outputs[0]
cyl(vertices=48, radius=1, depth=1, end_fill_type='NOTHING'); beam = bpy.context.active_object; beam.name = 'beam'; beam.data.materials.append(bm)
# a cone: wide at the transmitter, narrow at the receiver
for v in beam.data.vertices:
    v.co.x *= (0.55 if v.co.z > 0 else 0.16); v.co.y *= (0.55 if v.co.z > 0 else 0.16)
beam.location = (tx_at + RXp) / 2; beam.scale = (1, 1, bl)
beam.rotation_euler = (tx_at - RXp).to_track_quat('Z', 'Y').to_euler()
beam.visible_diffuse = beam.visible_glossy = beam.visible_shadow = False
# energy travelling down: slide the wave bands along the beam
mp.inputs['Location'].default_value = (0, 0, 0); mp.inputs['Location'].keyframe_insert('default_value', frame=1)
mp.inputs['Location'].default_value = (0, 0, END * 0.9); mp.inputs['Location'].keyframe_insert('default_value', frame=T(END))
for t_, v_ in ((0, 0), (B_ON, 0), (B_ON + 0.5, 0.12), (B_OFF - 0.4, 0.12), (B_OFF + 0.2, 0)):
    BEAM.default_value = v_; BEAM.keyframe_insert('default_value', frame=T(t_))
for t_, v_ in ((0, 0), (B_ON - 0.4, 0), (B_ON + 0.2, 6), (B_OFF - 0.4, 6), (B_OFF + 0.2, 0)):
    ELEM.default_value = v_; ELEM.keyframe_insert('default_value', frame=T(t_))
# the receiver: a glowing grid field on the ground (a rectenna, generic, not to scale), riding with Earth
rxo = bpy.data.objects.new('rx', None); sc.collection.objects.link(rxo); rxo.parent = earth
lrx = local_dir(RX_LAT, RX_LON); rxo.location = tuple(lrx * (R_E + 0.004)); rxo.rotation_euler = lrx.to_track_quat('Z', 'Y').to_euler()
rm, n, L = mat('rect'); n.clear()
tco = n.new('ShaderNodeTexCoord'); brk = n.new('ShaderNodeTexBrick'); brk.inputs['Scale'].default_value = 24; brk.inputs['Mortar Size'].default_value = 0.08
brk.offset = 0.0; brk.inputs['Brick Width'].default_value = 0.5; brk.inputs['Row Height'].default_value = 0.5
brk.inputs['Color1'].default_value = (0, 0, 0, 1); brk.inputs['Color2'].default_value = (0, 0, 0, 1); brk.inputs['Mortar'].default_value = (1, 1, 1, 1)
L.new(tco.outputs['UV'], brk.inputs['Vector'])
rv = n.new('ShaderNodeValue'); rv.outputs[0].default_value = 0.0
gm = n.new('ShaderNodeMath'); gm.operation = 'MULTIPLY'; L.new(brk.outputs['Fac'], gm.inputs[0]); L.new(rv.outputs[0], gm.inputs[1])
e = n.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (1.0, 0.7, 0.35, 1); L.new(gm.outputs['Value'], e.inputs['Strength'])
tr = n.new('ShaderNodeBsdfTransparent'); ad = n.new('ShaderNodeAddShader'); o = n.new('ShaderNodeOutputMaterial')
L.new(tr.outputs['BSDF'], ad.inputs[0]); L.new(e.outputs['Emission'], ad.inputs[1]); L.new(ad.outputs['Shader'], o.inputs['Surface'])
bpy.ops.mesh.primitive_circle_add(vertices=64, radius=0.16, fill_type='NGON'); rc = bpy.context.active_object; rc.parent = rxo; rc.location = (0, 0, 0); rc.data.materials.append(rm)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.smart_project(); bpy.ops.object.mode_set(mode='OBJECT')
for t_, v_ in ((0, 0), (B_ON + 0.5, 0), (B_ON + 1.2, 9), (B_OFF - 0.3, 9), (B_OFF + 0.4, 0)):
    rv.outputs[0].default_value = v_; rv.outputs[0].keyframe_insert('default_value', frame=T(t_))
rl = bpy.data.objects.new('rxlight', bpy.data.lights.new('rxlight', 'POINT')); sc.collection.objects.link(rl); rl.parent = rxo; rl.location = (0, 0, 0.15)
rl.data.color = (1, 0.7, 0.4); rl.data.shadow_soft_size = 0.2
for t_, v_ in ((0, 0), (B_ON + 0.5, 0), (B_ON + 1.2, 25), (B_OFF - 0.3, 25), (B_OFF + 0.4, 0)):
    rl.data.energy = v_; rl.data.keyframe_insert('energy', frame=T(t_))

# the dream dissolves (16.8-18.2 s), then is hidden
for ob in list(arr.children_recursive):
    ob.hide_render = False; ob.keyframe_insert('hide_render', frame=T(15.8)); ob.hide_render = True; ob.keyframe_insert('hide_render', frame=T(15.8) + 1)
# the dream dissolves to a ghost (16.8-18.0 s)
for t_, v_ in ((0, 1), (14.6, 1), (15.7, 0)):
    FADE.default_value = v_; FADE.keyframe_insert('default_value', frame=T(t_))
    FADE2.default_value = v_; FADE2.keyframe_insert('default_value', frame=T(t_))
for ob in [hub, mast, txo] + list(txo.children) + [c for c in arr.children if c.data and c.data.materials and c.data.materials[0] == foil]:
    ob.hide_render = False; ob.keyframe_insert('hide_render', frame=T(15.8)); ob.hide_render = True; ob.keyframe_insert('hide_render', frame=T(15.8) + 1)
for ob in bpy.data.objects:
    if ob.name.startswith('Cylinder') and ob.parent is None and ob.data.materials and ob.data.materials[0] == frame_m:   # struts
        ob.hide_render = False; ob.keyframe_insert('hide_render', frame=T(15.8)); ob.hide_render = True; ob.keyframe_insert('hide_render', frame=T(15.8) + 1)
for ob in txo.children:
    pass

# ---------- 2023, real: a small generic prototype in low orbit, and a faint signal at a rooftop in Pasadena ----------
PASd = surf(PAS_LAT, PAS_LON, 21.5).normalized()
P_AT = PASd * 11.6 + V(0, 0, 0.3)                 # low orbit (not to scale)
proto = bpy.data.objects.new('proto', None); sc.collection.objects.link(proto)
proto.location = P_AT; proto.scale = (0.16, 0.16, 0.16)
proto.rotation_euler = Matrix((ex, ey, nrm)).transposed().to_euler()
def pp(op, m_, scale, loc, rot=(0, 0, 0), **kw):
    op(**kw); o = bpy.context.active_object; o.parent = proto; o.scale = scale; o.location = loc; o.rotation_euler = rot; o.data.materials.append(m_); return o
cube = bpy.ops.mesh.primitive_cube_add
pp(cube, foil, (0.9, 0.9, 0.7), (0, 0, 0), size=1)
p_cell, n, L = mat('pcell'); b = n['Principled BSDF']
b.inputs['Coat Weight'].default_value = 0.7; b.inputs['Coat Roughness'].default_value = 0.05
tc2 = n.new('ShaderNodeTexCoord'); br2 = n.new('ShaderNodeTexBrick'); L.new(tc2.outputs['UV'], br2.inputs['Vector'])
br2.inputs['Color1'].default_value = (0.010, 0.014, 0.045, 1); br2.inputs['Color2'].default_value = (0.016, 0.022, 0.07, 1)
br2.inputs['Mortar'].default_value = (0.42, 0.43, 0.48, 1); br2.inputs['Scale'].default_value = 6; br2.inputs['Mortar Size'].default_value = 0.015; br2.offset = 0.0
L.new(br2.outputs['Color'], b.inputs['Base Color']); b.inputs['Metallic'].default_value = 0.6; b.inputs['Roughness'].default_value = 0.14
for sgn in (-1, 1):
    pp(cube, p_cell, (1.5, 0.85, 0.03), (sgn * 1.35, 0, 0.36), size=1)
pp(cube, frame_m, (0.75, 0.75, 0.04), (0, 0, -0.37), size=1)
pe = pp(cube, elem, (0.6, 0.6, 0.02), (0, 0, -0.4), size=1)
pp(cyl, frame_m, (0.02, 0.02, 0.35), (0.3, 0.3, 0.52), vertices=8)
# its faint signal: a very thin, flickering thread to the rooftop
PASp = surf(PAS_LAT, PAS_LON, 21.5, 0.005)
fm, fstr = glow_mat('thread', (1.0, 0.7, 0.4, 1), 0)
cyl(vertices=12, radius=0.0022, depth=1, end_fill_type='NOTHING'); th = bpy.context.active_object; th.data.materials.append(fm)
th.location = (P_AT + PASp) / 2; th.scale = (1, 1, (P_AT - PASp).length); th.rotation_euler = (P_AT - PASp).to_track_quat('Z', 'Y').to_euler()
th.visible_diffuse = th.visible_glossy = th.visible_shadow = False
random.seed(8)
kt = [(0, 0), (20.4, 0)]
t_ = 20.6
while t_ < END:
    kt.append((t_, random.choice((0.25, 0.5, 0.8, 0.1)))); t_ += random.uniform(0.12, 0.3)
for t_, v_ in kt:
    fstr.default_value = v_; fstr.keyframe_insert('default_value', frame=T(t_))
# the rooftop pin: a small dot and a thin pulsing ring, riding with Earth
pin = bpy.data.objects.new('pin', None); sc.collection.objects.link(pin); pin.parent = earth
lp_ = local_dir(PAS_LAT, PAS_LON); pin.location = tuple(lp_ * (R_E + 0.006)); pin.rotation_euler = lp_.to_track_quat('Z', 'Y').to_euler()
pm, pstr = glow_mat('pin', (1.0, 0.75, 0.45, 1), 0)
bpy.ops.mesh.primitive_circle_add(vertices=32, radius=0.018, fill_type='NGON'); dot = bpy.context.active_object; dot.parent = pin; dot.location = (0, 0, 0); dot.data.materials.append(pm)
bpy.ops.mesh.primitive_torus_add(major_radius=0.07, minor_radius=0.004, major_segments=64, minor_segments=6); ring = bpy.context.active_object; ring.parent = pin; ring.location = (0, 0, 0); ring.data.materials.append(pm)
for t_, v_ in ((0, 0), (21.4, 0), (21.9, 8), (END, 8)):
    pstr.default_value = v_; pstr.keyframe_insert('default_value', frame=T(t_))
t_ = 21.9
while t_ < END:
    ring.scale = (0.5, 0.5, 0.5); ring.keyframe_insert('scale', frame=T(t_)); ring.scale = (1.6, 1.6, 1.6); ring.keyframe_insert('scale', frame=T(t_ + 1.2)); t_ += 1.2
pe_m = pe  # the prototype's small antenna glows weakly while it transmits
for ob in [proto] + list(proto.children):
    ob.hide_render = True; ob.keyframe_insert('hide_render', frame=T(14.4)); ob.hide_render = False; ob.keyframe_insert('hide_render', frame=T(14.4) + 1)

# ---------- the camera: one continuous path, aimed at a moving look point ----------
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 24; cam.data.clip_start = 0.005; cam.data.clip_end = 3000
look = bpy.data.objects.new('look', None); sc.collection.objects.link(look)
tcn = cam.constraints.new('TRACK_TO'); tcn.target = look; tcn.track_axis = 'TRACK_NEGATIVE_Z'; tcn.up_axis = 'UP_Y'
up = HUB.normalized(); side = up.cross(ex).normalized()
ck = [  # (time, camera, look, lens): built around the measured line times in solar.mjs
    (0.0,  W(0.9, -1.3, 2.3), W(-0.3, 0.3, 0.0), 20),          # hook: over the cells as the rows open, glints sliding across
    (2.4,  W(2.4, -2.8, 2.6), W(0.2, 0.0, 0.0) - up * 0.9, 20),
    (4.4,  W(3.0, -3.4, -1.4) - up * 1.5, RXd * R_E * 0.98 + up * 1.5, 24),   # down past the array to the night below
    (6.5,  RXd * 12.6 + side * 1.4 - nrm * 1.2, RXd * R_E + nrm * 2.2, 22),   # the night side and the terminator
    (8.8,  RXd * 13.6 + side * 2.4, HUB + nrm * 0.5, 22),           # look back up: the array in full sunlight
    (11.0, HUB + side * 6.5 - up * 2.5 + nrm * 2.0, (HUB + RXd * R_E) / 2 + up * 1.5, 24),   # wide: array, beam path, Earth
    (13.4, RXp + up * 2.2 + side * 1.8 + nrm * 0.8, RXp + up * 0.6, 24),   # ride the beam down to the receiver
    (14.9, RXp + up * 1.6 + side * 1.2, RXp, 30),
    (16.0, P_AT + up * 0.5 + side * 0.9 + nrm * 0.4, P_AT, 34),   # breath: the dream is gone; what's real
    (19.6, P_AT + up * 0.25 + side * 0.45 + nrm * 0.35, P_AT, 34),
    (22.6, P_AT + up * 1.1 + side * 1.6 + nrm * 0.6, (P_AT + PASp) / 2, 30),   # the faint thread down to the rooftop
    (END,  P_AT + up * 5.5 + side * 5.5 + nrm * 2.5, (P_AT * 0.5 + PASp * 0.5) + up * 1.2, 26),   # pull away: still faint
]
for t_, c_, l_, lens in ck:
    key(cam, t_, tuple(c_)); key(look, t_, tuple(l_))
    cam.data.lens = lens; cam.data.keyframe_insert('lens', frame=T(t_))

if '--preview' in args:
    sc.render.resolution_percentage = 25; sc.cycles.samples = 4; sc.cycles.use_denoising = False; sc.render.use_motion_blur = False
sc.frame_start, sc.frame_end = 1, T(END) - 1
os.makedirs(OUTD, exist_ok=True)
if '--at' in args:
    for t_ in [float(x) for x in opt('--at', '').split(',')]:
        sc.frame_set(T(t_)); sc.render.filepath = os.path.join(OUTD, f'still_{t_:05.2f}s.png'); bpy.ops.render.render(write_still=True)
else:
    sc.frame_start = opt('--start', sc.frame_start); sc.frame_end = opt('--end', sc.frame_end); sc.frame_step = opt('--step', 1)
    todo = [f for f in range(sc.frame_start, sc.frame_end + 1, sc.frame_step) if not os.path.exists(os.path.join(OUTD, f'f{f:04d}.png'))]
    for f in todo:
        sc.frame_set(f); sc.render.filepath = os.path.join(OUTD, f'f{f:04d}.png'); bpy.ops.render.render(write_still=True)
