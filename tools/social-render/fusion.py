# "What if" 3D Reel: "Could we build a star on Earth?" (fusion, v1) — Blender (bpy), headless, Cycles on CPU.
# Step 1 only: the scene's three sets and the camera for three key-frame stills. The full camera path comes after the go.
# Everything is procedural (no textures, no downloads): a star's surface, a cut-away tokamak (not ITER's real
# dimensions: 18 D-shaped field coils, a central solenoid, a tiled vessel with port plugs, a D-shaped plasma with helical
# field lines) and a laser target chamber (beams converging from above and below on a small gold cylinder). Animation, not to scale.
# Usage: python3 tools/social-render/fusion.py <out dir> --shot star|tokamak|inside|laser [--samples S] [--pct P]
import bpy, math, sys, os, random, bmesh
from mathutils import Vector

args = sys.argv[1:]
OUTD = args[0]
def opt(k, d):
    return type(d)(args[args.index(k) + 1]) if k in args else d
SHOT = opt('--shot', 'tokamak'); SAMPLES = opt('--samples', 16); PCT = opt('--pct', 100)
V = lambda *a: Vector(a)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.max_bounces = 4
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, PCT
sc.render.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
A = (0.545, 0.584, 1.0, 1)          # the Parallax accent (#8B95FF), for the field lines

# ---------- world: black space with a faint procedural star field ----------
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; n = nt.nodes; L = nt.links; n.clear()
tc = n.new('ShaderNodeTexCoord'); vo = n.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 420
L.new(tc.outputs['Generated'], vo.inputs['Vector'])
rp = n.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = 0.0; rp.color_ramp.elements[0].color = (1, 1, 1, 1)
rp.color_ramp.elements[1].position = 0.035; rp.color_ramp.elements[1].color = (0, 0, 0, 1)
L.new(vo.outputs['Distance'], rp.inputs['Fac'])
bg = n.new('ShaderNodeBackground'); bg.inputs['Strength'].default_value = 0.5; L.new(rp.outputs['Color'], bg.inputs['Color'])
lp = n.new('ShaderNodeLightPath'); dk = n.new('ShaderNodeBackground'); dk.inputs['Color'].default_value = (0, 0, 0, 1)
mx = n.new('ShaderNodeMixShader'); L.new(lp.outputs['Is Camera Ray'], mx.inputs['Fac']); L.new(dk.outputs['Background'], mx.inputs[1]); L.new(bg.outputs['Background'], mx.inputs[2])
o = n.new('ShaderNodeOutputWorld'); L.new(mx.outputs['Shader'], o.inputs['Surface'])

def mat(name, color=(0.5, 0.5, 0.5, 1), metal=0.0, rough=0.5, emit=None, strength=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = color; b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    if emit: b.inputs['Emission Color'].default_value = emit; b.inputs['Emission Strength'].default_value = strength
    return m

def glow(name, color, strength, edge_pow=None):
    """Emission that is seen but mostly transparent: bright at grazing angles (a plasma's glowing edge)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; n = nt.nodes; L = nt.links; n.clear()
    e = n.new('ShaderNodeEmission'); e.inputs['Color'].default_value = color; e.inputs['Strength'].default_value = strength
    out = n.new('ShaderNodeOutputMaterial')
    if edge_pow is None:
        L.new(e.outputs['Emission'], out.inputs['Surface']); return m
    lw = n.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
    iv = n.new('ShaderNodeMath'); iv.operation = 'SUBTRACT'; iv.inputs[0].default_value = 1.0; L.new(lw.outputs['Facing'], iv.inputs[1])
    pw = n.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = edge_pow; L.new(iv.outputs['Value'], pw.inputs[0])
    fl = n.new('ShaderNodeMath'); fl.operation = 'MULTIPLY_ADD'; fl.inputs[1].default_value = 0.92; fl.inputs[2].default_value = 0.08; L.new(pw.outputs['Value'], fl.inputs[0])
    tr = n.new('ShaderNodeBsdfTransparent'); mx = n.new('ShaderNodeMixShader')
    L.new(fl.outputs['Value'], mx.inputs['Fac']); L.new(tr.outputs['BSDF'], mx.inputs[1]); L.new(e.outputs['Emission'], mx.inputs[2]); L.new(mx.outputs['Shader'], out.inputs['Surface'])
    return m

def link(obj, m):
    obj.data.materials.append(m); return obj

def mesh_obj(name, verts, faces, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return ob

# ---------- the tokamak (at the origin; units are arbitrary, proportions only roughly tokamak-like) ----------
def dshape(R0, a, k, d, th):
    """A D-shaped cross-section point (R, Z) at poloidal angle th (Miller's form)."""
    return R0 + a * math.cos(th + d * math.sin(th)), k * a * math.sin(th)

def torus_surface(name, R0, a, k, d, phi0, phi1, nphi=160, nth=96):
    verts, faces = [], []
    closed = abs(phi1 - phi0 - 2 * math.pi) < 1e-6
    NP = nphi if closed else nphi + 1
    for i in range(NP):
        ph = phi0 + (phi1 - phi0) * i / nphi
        for j in range(nth):
            R, Z = dshape(R0, a, k, d, 2 * math.pi * j / nth)
            verts.append((R * math.cos(ph), R * math.sin(ph), Z))
    for i in range(nphi):
        i2 = (i + 1) % NP
        for j in range(nth):
            j2 = (j + 1) % nth
            faces.append((i * nth + j, i2 * nth + j, i2 * nth + j2, i * nth + j2))
    return mesh_obj(name, verts, faces)

R0, AP, KP, DP = 6.2, 2.0, 1.7, 0.33            # plasma
CUT0, CUT1 = math.radians(-60), math.radians(225)   # the cut-away: the vessel and coils are left out of a wedge facing the camera

# the plasma: a glowing edge shell plus a brighter, thinner core, both D-shaped
plasma = link(torus_surface('plasma', R0, AP, KP, DP, 0, 2 * math.pi), glow('plasma', (1.0, 0.36, 0.78, 1), 2.2, edge_pow=3.0))
core = link(torus_surface('core', R0 + 0.15, AP * 0.55, KP, DP * 0.5, 0, 2 * math.pi, 120, 64), glow('core', (1.0, 0.62, 0.9, 1), 0.9, edge_pow=2.0))
# 12 pink point lights round the ring: the plasma lights the vessel
for k_ in range(12):
    ph = 2 * math.pi * k_ / 12
    lt = bpy.data.objects.new(f'pl{k_}', bpy.data.lights.new(f'pl{k_}', 'POINT')); sc.collection.objects.link(lt)
    lt.location = (R0 * math.cos(ph), R0 * math.sin(ph), 0); lt.data.energy = 900; lt.data.color = (1.0, 0.45, 0.8); lt.data.shadow_soft_size = 1.6

# the vacuum vessel: a tiled inner wall (tungsten-grey), cut away
tiles = bpy.data.materials.new('tiles'); tiles.use_nodes = True; nn = tiles.node_tree.nodes; b = nn['Principled BSDF']
br = nn.new('ShaderNodeTexBrick'); br.inputs['Color1'].default_value = (0.30, 0.30, 0.32, 1); br.inputs['Color2'].default_value = (0.22, 0.22, 0.24, 1)
br.inputs['Mortar'].default_value = (0.03, 0.03, 0.035, 1); br.inputs['Scale'].default_value = 60; br.inputs['Mortar Size'].default_value = 0.012; br.offset = 0.0
tco = nn.new('ShaderNodeTexCoord'); tiles.node_tree.links.new(tco.outputs['Generated'], br.inputs['Vector'])
tiles.node_tree.links.new(br.outputs['Color'], b.inputs['Base Color']); b.inputs['Metallic'].default_value = 0.85; b.inputs['Roughness'].default_value = 0.38
bm_ = nn.new('ShaderNodeBump'); bm_.inputs['Strength'].default_value = 0.5; tiles.node_tree.links.new(br.outputs['Fac'], bm_.inputs['Height']); tiles.node_tree.links.new(bm_.outputs['Normal'], b.inputs['Normal'])
vessel = link(torus_surface('vessel', R0 + 0.1, AP * 1.32, KP * 1.02, DP, CUT0, CUT1, 180, 96), tiles)
sol = vessel.modifiers.new('s', 'SOLIDIFY'); sol.thickness = 0.35; sol.offset = 1
steel = mat('steel', (0.42, 0.43, 0.46, 1), 0.9, 0.32)
outer = link(torus_surface('outerwall', R0 + 0.1, AP * 1.55, KP * 1.0, DP, CUT0, CUT1, 180, 96), steel)
s2 = outer.modifiers.new('s', 'SOLIDIFY'); s2.thickness = 0.25; s2.offset = 1

# port plugs: boxes set into the vessel's outer side at equal angles (ITER has many; this is a nod, not a count)
plug = mat('plug', (0.62, 0.6, 0.55, 1), 0.9, 0.28)
for k_ in range(18):
    ph = 2 * math.pi * (k_ + 0.5) / 18
    if not (CUT0 < ph < CUT1 or CUT0 < ph - 2 * math.pi < CUT1): continue
    Rp = R0 + 0.1 + AP * 1.55 + 0.9
    bpy.ops.mesh.primitive_cube_add(size=1, location=(Rp * math.cos(ph), Rp * math.sin(ph), 0))
    c = bpy.context.active_object; c.scale = (2.0, 1.1, 1.4); c.rotation_euler = (0, 0, ph); link(c, plug)

# 18 D-shaped toroidal field coils (a rectangular winding pack swept along a D), cut away like the vessel
coilm = mat('coil', (0.20, 0.21, 0.24, 1), 0.85, 0.36)
def coil(name, ph, R0c=6.9, a=4.6, k=1.75, d=0.45, w=0.8, t=0.55, nth=120):
    verts, faces = [], []
    pts = [dshape(R0c, a, k, d, 2 * math.pi * j / nth) for j in range(nth)]
    for j in range(nth):
        R, Z = pts[j]; Rn, Zn = pts[(j + 1) % nth]; Rp_, Zp = pts[j - 1]
        tr, tz = Rn - Rp_, Zn - Zp; ln = math.hypot(tr, tz); nr, nz = tz / ln, -tr / ln   # outward normal in the poloidal plane
        for (u, v) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            r_ = R + nr * u * w / 2; z_ = Z + nz * u * w / 2; y_ = v * t / 2
            verts.append((r_ * math.cos(ph) - y_ * math.sin(ph), r_ * math.sin(ph) + y_ * math.cos(ph), z_))
    for j in range(nth):
        j2 = (j + 1) % nth
        for q in range(4):
            q2 = (q + 1) % 4
            faces.append((j * 4 + q, j2 * 4 + q, j2 * 4 + q2, j * 4 + q2))
    return link(mesh_obj(name, verts, faces, smooth=False), coilm)
for k_ in range(18):
    ph = 2 * math.pi * k_ / 18
    if CUT0 - 0.05 < ph < CUT1 + 0.05 or CUT0 < ph - 2 * math.pi < CUT1: coil(f'tf{k_}', ph)

# the central solenoid and a base ring
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=1.55, depth=16, location=(0, 0, 0)); link(bpy.context.active_object, coilm)
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=1.62, depth=0.25, location=(0, 0, 0)); link(bpy.context.active_object, steel)

# helical magnetic field lines on the plasma surface (safety factor about 3: three turns the long way per turn the short way)
flm = glow('field', A, 3.0)
def field_line(name, th0, q=3.1, turns=1.0, a=AP * 1.06, n=1400):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.028; cu.bevel_resolution = 2
    sp = cu.splines.new('POLY'); sp.points.add(n - 1)
    for i in range(n):
        ph = 2 * math.pi * q * turns * i / (n - 1); th = th0 + ph / q
        R, Z = dshape(R0, a, KP, DP, th)
        sp.points[i].co = (R * math.cos(ph), R * math.sin(ph), Z, 1)
    ob = bpy.data.objects.new(name, cu); sc.collection.objects.link(ob); return link(ob, flm)
for k_ in range(5):
    field_line(f'fl{k_}', 2 * math.pi * k_ / 5)

# ---------- the star (far from the tokamak): granulated surface, limb darkening, a soft corona ----------
SC = V(0, 0, -6000); RS = 900.0
bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=RS, location=tuple(SC)); star = bpy.context.active_object; bpy.ops.object.shade_smooth()
ms = bpy.data.materials.new('star'); ms.use_nodes = True; nt = ms.node_tree; n = nt.nodes; L = nt.links; n.clear()
co = n.new('ShaderNodeTexCoord')
wn = n.new('ShaderNodeTexNoise'); wn.inputs['Scale'].default_value = 0.25; wn.inputs['Detail'].default_value = 3; L.new(co.outputs['Object'], wn.inputs['Vector'])
wv = n.new('ShaderNodeVectorMath'); wv.operation = 'MULTIPLY_ADD'; wv.inputs[1].default_value = (3.5, 3.5, 3.5); L.new(wn.outputs['Color'], wv.inputs[0]); L.new(co.outputs['Object'], wv.inputs[2])   # warped, so the cells aren't polygons
g1 = n.new('ShaderNodeTexVoronoi'); g1.feature = 'DISTANCE_TO_EDGE'; g1.inputs['Scale'].default_value = 0.32; L.new(wv.outputs['Vector'], g1.inputs['Vector'])
g2 = n.new('ShaderNodeTexNoise'); g2.inputs['Scale'].default_value = 0.03; g2.inputs['Detail'].default_value = 6; L.new(co.outputs['Object'], g2.inputs['Vector'])
ad = n.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = 2.2; L.new(g1.outputs['Distance'], ad.inputs[0]); L.new(g2.outputs['Fac'], ad.inputs[2])
cr = n.new('ShaderNodeValToRGB'); e_ = cr.color_ramp.elements
e_[0].position = 0.45; e_[0].color = (0.22, 0.02, 0.0, 1); e_[1].position = 1.25; e_[1].color = (1.0, 0.42, 0.04, 1)   # dark lanes, bright cells
L.new(ad.outputs['Value'], cr.inputs['Fac'])
lw = n.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
ld = n.new('ShaderNodeMath'); ld.operation = 'SUBTRACT'; ld.inputs[0].default_value = 1.0; L.new(lw.outputs['Facing'], ld.inputs[1])
ldp = n.new('ShaderNodeMath'); ldp.operation = 'POWER'; ldp.inputs[1].default_value = 0.6; L.new(ld.outputs['Value'], ldp.inputs[0])
st = n.new('ShaderNodeMath'); st.operation = 'MULTIPLY'; st.inputs[1].default_value = 1.15; L.new(ldp.outputs['Value'], st.inputs[0])
em = n.new('ShaderNodeEmission'); L.new(cr.outputs['Color'], em.inputs['Color']); L.new(st.outputs['Value'], em.inputs['Strength'])
o = n.new('ShaderNodeOutputMaterial'); L.new(em.outputs['Emission'], o.inputs['Surface']); star.data.materials.append(ms)
bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64, radius=RS * 1.05, location=tuple(SC)); cor = bpy.context.active_object; bpy.ops.object.shade_smooth()
link(cor, glow('corona', (1.0, 0.55, 0.2, 1), 3.0, edge_pow=5.0)); cor.hide_render = True   # a flat band in v1 stills; the limb glow comes from a bloom pass instead

# ---------- the laser target chamber (far from both): a cut-away sphere, beams in from above and below, a gold cylinder ----------
LC = V(4000, 0, 0); RC = 30.0
bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=RC, location=tuple(LC)); ch = bpy.context.active_object; bpy.ops.object.shade_smooth()
bm = bmesh.new(); bm.from_mesh(ch.data)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().y < -RC * 0.35], context='FACES'); bm.to_mesh(ch.data); bm.free()
chm = mat('chamber', (0.22, 0.23, 0.25, 1), 0.8, 0.5)
# v1.1: steel panels of slightly different tones with dark recessed seams (a brick pattern on the sphere's UVs), and
# roughness that varies across the wall, so the wall reads as metal and not flat grey
_n = chm.node_tree.nodes; _L = chm.node_tree.links; _b = _n['Principled BSDF']
_uv = _n.new('ShaderNodeTexCoord'); _mp = _n.new('ShaderNodeMapping'); _mp.inputs['Scale'].default_value = (2.0, 1.0, 1.0)
_L.new(_uv.outputs['UV'], _mp.inputs['Vector'])
_br = _n.new('ShaderNodeTexBrick'); _br.inputs['Scale'].default_value = 7.0; _br.inputs['Mortar Size'].default_value = 0.008; _br.inputs['Brick Width'].default_value = 0.5; _br.inputs['Row Height'].default_value = 0.5
_br.inputs['Color1'].default_value = (0.055, 0.062, 0.078, 1); _br.inputs['Color2'].default_value = (0.095, 0.105, 0.125, 1)   # final: darker and cooler, like NIF's interior
_br.inputs['Mortar'].default_value = (0.03, 0.03, 0.035, 1); _br.offset = 0.0; _br.squash = 1.0   # an aligned grid of square panels, not a brick stagger
_L.new(_mp.outputs['Vector'], _br.inputs['Vector']); _L.new(_br.outputs['Color'], _b.inputs['Base Color'])
_nz = _n.new('ShaderNodeTexNoise'); _nz.inputs['Scale'].default_value = 1.2; _nz.inputs['Detail'].default_value = 6
_L.new(_uv.outputs['Object'], _nz.inputs['Vector'])
_mr = _n.new('ShaderNodeMapRange'); _mr.inputs['To Min'].default_value = 0.33; _mr.inputs['To Max'].default_value = 0.41   # a narrow range: wider read as blotchy grain on the wall
_L.new(_nz.outputs['Fac'], _mr.inputs['Value']); _L.new(_mr.outputs['Result'], _b.inputs['Roughness'])
_bp = _n.new('ShaderNodeBump'); _bp.inputs['Strength'].default_value = 0.6; _bp.inputs['Distance'].default_value = 0.08; _bp.invert = True
_L.new(_br.outputs['Fac'], _bp.inputs['Height']); _L.new(_bp.outputs['Normal'], _b.inputs['Normal'])
link(ch, chm)
s3 = ch.modifiers.new('s', 'SOLIDIFY'); s3.thickness = 0.6
# v1.1: each port is a dark hole in a raised steel collar with a bright lip, so it reads as an opening with depth.
# (v1's dark-glass cylinders stood proud of the wall, and their caps caught the centre light as pale balls.)
hole = mat('hole', (0.004, 0.004, 0.005, 1), 0.0, 1.0); hole.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0.0
collar = mat('collar', (0.42, 0.43, 0.45, 1), 1.0, 0.32)
# (the wall's solidify goes inward, so its inner surface is at RC - 0.6; the hole floors sit just inside it)
random.seed(3); PORTS = []
for k_ in range(150):   # portholes on the chamber's inner wall
    u, v = random.uniform(0, 2 * math.pi), random.uniform(-1, 1)
    p = V(math.sqrt(1 - v * v) * math.cos(u), math.sqrt(1 - v * v) * math.sin(u), v)
    if p.y < -0.3: continue
    r = random.choice((0.8, 1.1, 1.1, 1.5)); q = p.to_track_quat('Z', 'Y').to_euler(); PORTS.append((p.copy(), r))
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=r, depth=0.02, location=tuple(LC + p * (RC - 0.74)))   # the hole's dark floor (in front of the flange boss)
    c = bpy.context.active_object; c.rotation_euler = q; link(c, hole)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=r * 1.04, depth=0.9, end_fill_type='NOTHING', location=tuple(LC + p * (RC - 0.66 - 0.45)))
    c = bpy.context.active_object; c.rotation_euler = q; link(c, collar); bpy.ops.object.shade_smooth()   # the collar's inner wall
    bpy.ops.mesh.primitive_torus_add(major_radius=r * 1.14, minor_radius=0.18, major_segments=40, minor_segments=10, location=tuple(LC + p * (RC - 0.66 - 0.9)))
    c = bpy.context.active_object; c.rotation_euler = q; link(c, collar); bpy.ops.object.shade_smooth()   # the lip
gold = mat('gold', (1.0, 0.72, 0.3, 1), 1.0, 0.18)
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.55, depth=1.0, location=tuple(LC)); hohl = link(bpy.context.active_object, gold); hohl.visible_shadow = False   # its shadow on the back wall read as a big dark slab
beam = glow('beam', (0.45, 0.55, 1.0, 1), 5.0)
for ring, (cone, count) in enumerate(((math.radians(24), 8), (math.radians(44), 12))):   # a few beams in two cones from each end (NIF: 192 beams; not every beam drawn)
    for side in (1, -1):
        for k_ in range(count):
            u = 2 * math.pi * (k_ + 0.5 * ring) / count
            dvec = V(math.sin(cone) * math.cos(u), math.sin(cone) * math.sin(u), side * math.cos(cone))
            ln = RC - 1.5
            bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.05, depth=ln, location=(0, 0, 0))
            c = bpy.context.active_object
            for vv in c.data.vertices: vv.co.z -= ln / 2          # spans z = -ln..0: the origin is the wall end
            c.location = LC + dvec * (ln + 0.55); c.rotation_euler = dvec.to_track_quat('Z', 'Y').to_euler(); link(c, beam)
            c['delay'] = random.uniform(0, 0.25)
bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, location=tuple(LC)); fl = bpy.context.active_object
link(fl, glow('flash', (1.0, 0.85, 0.6, 1), 14.0, edge_pow=0.8)); fl.scale = (0.75, 0.75, 0.75)
hl = bpy.data.objects.new('hit', bpy.data.lights.new('hit', 'POINT')); sc.collection.objects.link(hl); hl.location = tuple(LC + V(0, -1.5, 0)); hl.data.energy = 2500; hl.data.color = (1, 0.9, 0.75)
# v1.1: a cool fill from high on one side, so the wall has a gradient and warm/cool contrast (the centre light alone,
# the same distance from every point of a sphere, lit the wall evenly: flat grey)
cf = bpy.data.objects.new('cfill', bpy.data.lights.new('cfill', 'AREA')); sc.collection.objects.link(cf)
cf.location = tuple(LC + V(-17, 6, 19)); cf.data.size = 5; cf.data.energy = 7000; cf.data.color = (0.55, 0.7, 1.0)
cf.rotation_euler = (LC - cf.location).to_track_quat('-Z', 'Y').to_euler()

# a cool key light over the tokamak and a warm rim from behind, so the hardware reads against the black
for nm, loc, en, col, size in (('key', (-14, -16, 22), 9000, (0.75, 0.82, 1.0), 14), ('rim', (10, 20, 8), 5000, (1.0, 0.8, 0.65), 10)):
    lt = bpy.data.objects.new(nm, bpy.data.lights.new(nm, 'AREA')); sc.collection.objects.link(lt); lt.location = loc
    lt.data.energy = en; lt.data.color = col; lt.data.size = size; lt.rotation_euler = (V(0, 0, 0) - V(*loc)).to_track_quat('-Z', 'Y').to_euler()

# ---------- final pass: wear, bolts, flanges, diagnostics, cabling, more lights (fusion_detail.py) ----------
if '--v1' not in args:
    exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fusion_detail.py')).read())

# ---------- camera: one key frame per still ----------
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.clip_start = 0.05; cam.data.clip_end = 20000
look = bpy.data.objects.new('look', None); sc.collection.objects.link(look)
t_ = cam.constraints.new('TRACK_TO'); t_.target = look; t_.track_axis = 'TRACK_NEGATIVE_Z'; t_.up_axis = 'UP_Y'
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 5.6
if SHOT == 'star':          # beat 1: skimming low over the star's surface, the limb ahead
    top = SC + V(0, 0, RS)
    cam.location = top + V(0, -150, 95); look.location = top + V(0, 520, -40); cam.data.lens = 20
    cam.data.dof.focus_distance = 200
elif SHOT == 'tokamak':     # beat 3: the pull-back reveal, a cut-away tokamak, the field lines lit
    cam.location = V(-4.0, -25.5, 12.0); look.location = V(0.4, 0, -1.4); cam.data.lens = 24
    cam.data.dof.focus_distance = (cam.location - V(4.5, -4, 0)).length; cam.data.dof.aperture_fstop = 8
elif SHOT == 'inside':      # beat 4 (extra): inside the vessel, flying along a field line
    ph = math.radians(-20); R, Z = dshape(R0, AP * 1.18, KP, DP, math.radians(70))
    cam.location = V(R * math.cos(ph), R * math.sin(ph), Z); look.location = V(R0 * math.cos(ph + 0.6), R0 * math.sin(ph + 0.6), 0.4); cam.data.lens = 16
    cam.data.dof.focus_distance = 5
elif SHOT == 'laser':       # beat 5: the turning point, the flash at the target, beams converging
    cam.location = LC + V(5.5, -17, 3.2); look.location = LC + V(0, 0, 0.6); cam.data.lens = 26
    cam.data.dof.focus_distance = (cam.location - LC).length; cam.data.dof.aperture_fstop = 4
elif SHOT == 'anim':        # the whole Reel: one camera, times in seconds measured from the narration (see fusion.mjs)
    exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fusion_anim.py')).read())
# ---------- render cost (v1 stills: 29 / 52 / 122 s a frame; target about 20 s) ----------
# 1. Emitters (plasma shells, field lines, beams, flash) light nothing by ray and cast no shadows: they are seen, and
#    the point lights do the lighting. That removes most transparent-shadow rays.
for ob in bpy.data.objects:
    ms_ = [m.name for m in getattr(ob.data, 'materials', []) if m] if ob.type in ('MESH', 'CURVE') else []
    if any(m in ('plasma', 'core', 'field', 'beam', 'flash', 'corona') for m in ms_):
        ob.visible_shadow = False; ob.visible_diffuse = False
for m in bpy.data.materials:   # ...and aren't sampled as mesh lights (40 beams and the plasma shells made light sampling slow)
    if m.name in ('plasma', 'core', 'field', 'beam', 'flash', 'corona'): m.cycles.emission_sampling = 'NONE'
# 2. Only the set in shot is rendered (the three sets are far apart; BVH and lights shrink).
SETS = {'star': lambda o: (o.location - SC).length < RS * 2, 'laser': lambda o: (o.location - LC).length < RC * 2}
def in_set(o):
    for k, f in SETS.items():
        if f(o): return k
    return 'tokamak'
want = {'star': 'star', 'tokamak': 'tokamak', 'inside': 'tokamak', 'laser': 'laser', 'anim': None}[SHOT]
for ob in bpy.data.objects:
    if ob.type in ('MESH', 'CURVE', 'LIGHT') and want and in_set(ob) != want: ob.hide_render = True
if SHOT == 'anim': keyed_sets(in_set)   # each set is shown only while it's on screen (fusion_anim.py)
# 3. Fewer bounces (space and metal: 3 is enough), capped transparency, adaptive sampling, the light tree,
#    and persistent data so an animation keeps its BVH between frames.
cy = sc.cycles
cy.max_bounces = 3; cy.diffuse_bounces = 2; cy.glossy_bounces = 2; cy.transmission_bounces = 2; cy.volume_bounces = 0
cy.transparent_max_bounces = 6; cy.caustics_reflective = False; cy.caustics_refractive = False
cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.03; cy.use_light_tree = True
sc.render.use_persistent_data = True
if want == 'laser':   # inside a closed chamber every pixel bounces (no black sky), so this set gets fewer bounces
    cy.max_bounces = 2; cy.diffuse_bounces = 1; cy.glossy_bounces = 1
if SHOT == 'anim':
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.35
    if '--preview' in args:
        sc.render.resolution_percentage = 25; sc.cycles.samples = 4; sc.cycles.use_denoising = False; sc.render.use_motion_blur = False
    sc.frame_start = opt('--start', sc.frame_start); sc.frame_end = opt('--end', sc.frame_end); sc.frame_step = opt('--step', 1)
    if '--resume' in args: sc.render.use_overwrite = False; sc.render.use_placeholder = True   # skip frames already rendered (chunked runs)
    sc.render.filepath = os.path.join(OUTD, 'f'); bpy.ops.render.render(animation=True); raise SystemExit
if '--bench' in args:   # render N identical frames as an animation, to time the steady per-frame cost with persistent data
    sc.frame_start, sc.frame_end = 1, opt('--bench', 3); sc.render.filepath = os.path.join(OUTD, f'bench-{SHOT}-'); bpy.ops.render.render(animation=True); raise SystemExit
sc.render.filepath = os.path.join(OUTD, f'fusion-{SHOT}.png')
bpy.ops.render.render(write_still=True)
