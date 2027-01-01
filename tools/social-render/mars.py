# "What if" 3D Reel: "Could humans survive on Mars?" (v1). A Blender (bpy) scene rendered headless with Cycles on CPU.
# One continuous camera: beside a crew ship leaving Earth -> through cosmic rays -> a dive to Jezero Crater -> NASA's
# Perseverance rover (MOXIE) -> a rise back out to the whole planet. Beats, lines and sources: docs/social/reels/mars-v1.md.
# Assets (public domain): Mars colour = NASA Mars Trek tiles of the USGS/NASA Viking MDIM 2.1 colour mosaic (mars_8k.jpg);
# relief = NASA Mars Trek MGS MOLA DEM (mola_4k.png); Earth = NASA-3D-Resources "Earth (A)" (earth.jpg);
# rover = NASA-3D-Resources "Mars 2020 Perseverance Rover.blend" (rover.blend); stars = NASA SVS 4851 (starmap_2020_4k.exr).
# The crew ship is a generic shape, not any real or planned vehicle. Everything is "Animation · not to scale".
# Usage: python3 tools/social-render/mars.py <tex dir> <out frames dir> [--samples S] [--preview] [--start N --end M --step K]
#        [--at t1,t2,...]  (render stills at these times in seconds)
import bpy, math, sys, os, random
from mathutils import Vector, Quaternion

args = sys.argv[1:]
TEX, OUTD = args[0], args[1]
def opt(k, d):
    return type(d)(args[args.index(k) + 1]) if k in args else d
SAMPLES = opt('--samples', 4)        # 4 + OIDN (fast prefilter) looked the same as 8 on the rover shots, at under half the time
FPS = 24
END = 27.2                                        # the 3D scene; the 2D goal card follows in assembly. Beat times follow the measured narration (mars.mjs)
T = lambda t: 1 + round(t * FPS)
V = lambda *a: Vector(a)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.max_bounces = 4
sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transmission_bounces = 2; sc.cycles.transparent_max_bounces = 4; sc.cycles.volume_bounces = 0
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.04; sc.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; sc.cycles.denoising_prefilter = 'FAST'
sc.render.use_persistent_data = True                      # keep the scene's BVH between frames (render time)
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, 100
sc.render.fps = FPS; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.35
sc.render.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
sc.frame_start, sc.frame_end = 1, T(END) - 1
img = lambda n: bpy.data.images.load(os.path.join(TEX, n))
smooth = lambda x: (lambda u: u * u * (3 - 2 * u))(min(1.0, max(0.0, x)))
def seg(t, a, b):                                  # 0..1 eased progress of t through [a, b]
    return smooth((t - a) / (b - a))
def keyv(sock, t, v):
    sock.default_value = v; sock.keyframe_insert('default_value', frame=T(t))

# ---------- sun ----------
SUN_DIR = V(0.62, -0.55, 0.56).normalized()        # from the scene toward the sun
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 6.0; sun.data.angle = math.radians(0.6)
sun.rotation_euler = (-SUN_DIR).to_track_quat('-Z', 'Y').to_euler()

# ---------- world: NASA star map in space, a butterscotch Mars sky near the ground (mixed by time) ----------
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; n = nt.nodes; L = nt.links; n.clear()
env = n.new('ShaderNodeTexEnvironment'); env.image = img('starmap_2020_4k.exr')
bg = n.new('ShaderNodeBackground'); bg.inputs['Strength'].default_value = 0.6; L.new(env.outputs['Color'], bg.inputs['Color'])
dim = n.new('ShaderNodeBackground'); dim.inputs['Strength'].default_value = 0.004; L.new(env.outputs['Color'], dim.inputs['Color'])
lp = n.new('ShaderNodeLightPath'); space = n.new('ShaderNodeMixShader')
L.new(lp.outputs['Is Camera Ray'], space.inputs['Fac']); L.new(dim.outputs['Background'], space.inputs[1]); L.new(bg.outputs['Background'], space.inputs[2])
tc = n.new('ShaderNodeTexCoord'); sxyz = n.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sxyz.inputs[0])
ramp = n.new('ShaderNodeValToRGB'); L.new(sxyz.outputs['Z'], ramp.inputs['Fac'])
ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (0.55, 0.33, 0.18, 1)   # horizon: dusty butterscotch
ramp.color_ramp.elements[1].position = 0.6; ramp.color_ramp.elements[1].color = (0.24, 0.16, 0.12, 1)   # overhead: darker
sky = n.new('ShaderNodeBackground'); sky.inputs['Strength'].default_value = 1.0; L.new(ramp.outputs['Color'], sky.inputs['Color'])
wmix = n.new('ShaderNodeMixShader'); L.new(space.outputs['Shader'], wmix.inputs[1]); L.new(sky.outputs['Background'], wmix.inputs[2])
o = n.new('ShaderNodeOutputWorld'); L.new(wmix.outputs['Shader'], o.inputs['Surface'])
SKY = wmix.inputs['Fac']

# ---------- Mars: Viking colour mosaic + MOLA relief, Jezero Crater turned to face +Z ----------
R_M = 200.0
JEZ_LAT, JEZ_LON = math.radians(18.38), math.radians(77.58)
def lonlat_mapping(nt, coord_out):
    """Equirectangular UV from a direction: u = 0.5 + lon/2pi (lon = atan2(y, x)), v = 0.5 + lat/pi."""
    n, L = nt.nodes, nt.links
    nrm = n.new('ShaderNodeVectorMath'); nrm.operation = 'NORMALIZE'; L.new(coord_out, nrm.inputs[0])
    s = n.new('ShaderNodeSeparateXYZ'); L.new(nrm.outputs['Vector'], s.inputs[0])
    at = n.new('ShaderNodeMath'); at.operation = 'ARCTAN2'; L.new(s.outputs['Y'], at.inputs[0]); L.new(s.outputs['X'], at.inputs[1])
    u = n.new('ShaderNodeMath'); u.operation = 'MULTIPLY_ADD'; L.new(at.outputs[0], u.inputs[0]); u.inputs[1].default_value = 1 / (2 * math.pi); u.inputs[2].default_value = 0.5
    asn = n.new('ShaderNodeMath'); asn.operation = 'ARCSINE'; L.new(s.outputs['Z'], asn.inputs[0])
    v = n.new('ShaderNodeMath'); v.operation = 'MULTIPLY_ADD'; L.new(asn.outputs[0], v.inputs[0]); v.inputs[1].default_value = 1 / math.pi; v.inputs[2].default_value = 0.5
    c = n.new('ShaderNodeCombineXYZ'); L.new(u.outputs[0], c.inputs[0]); L.new(v.outputs[0], c.inputs[1]); return c.outputs[0]

bpy.ops.mesh.primitive_uv_sphere_add(segments=384, ring_count=192, radius=R_M, location=(0, 0, 0))
mars = bpy.context.active_object; mars.name = 'mars'; bpy.ops.object.shade_smooth()
d_j = V(math.cos(JEZ_LAT) * math.cos(JEZ_LON), math.cos(JEZ_LAT) * math.sin(JEZ_LON), math.sin(JEZ_LAT))
mars.rotation_mode = 'QUATERNION'; mars.rotation_quaternion = d_j.rotation_difference(V(0, 0, 1))
MARS_IMG, MOLA_IMG = img('mars_8k.jpg'), img('mola_4k.png'); MOLA_IMG.colorspace_settings.name = 'Non-Color'
def mars_surface(m, coord_obj, detail=False):
    nt = m.node_tree; n = nt.nodes; L = nt.links; bs = n['Principled BSDF']
    tcn = n.new('ShaderNodeTexCoord'); tcn.object = coord_obj
    uv = lonlat_mapping(nt, tcn.outputs['Object'])
    col = n.new('ShaderNodeTexImage'); col.image = MARS_IMG; col.interpolation = 'Cubic'; L.new(uv, col.inputs['Vector'])
    hue0 = n.new('ShaderNodeHueSaturation'); hue0.inputs['Saturation'].default_value = 1.25; hue0.inputs['Value'].default_value = 1.05; L.new(col.outputs['Color'], hue0.inputs['Color'])
    hue = n.new('ShaderNodeMix'); hue.data_type = 'RGBA'; hue.inputs['Factor'].default_value = 0.3; hue.inputs['B'].default_value = (0.42, 0.22, 0.12, 1); L.new(hue0.outputs['Color'], hue.inputs['A'])   # a little warmer than the Viking mosaic (animation)
    hgt = n.new('ShaderNodeTexImage'); hgt.image = MOLA_IMG; hgt.interpolation = 'Cubic'; L.new(uv, hgt.inputs['Vector'])
    bump = n.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.12 if not detail else 0.0; bump.inputs['Distance'].default_value = 0.6
    L.new(hgt.outputs['Color'], bump.inputs['Height'])
    bs.inputs['Roughness'].default_value = 0.95; bs.inputs['Specular IOR Level'].default_value = 0.2
    if not detail:
        L.new(hue.outputs['Result'], bs.inputs['Base Color']); L.new(bump.outputs['Normal'], bs.inputs['Normal']); return
    # close up: the mosaic's colour times fine procedural grit, pebbles and ripples
    gp = n.new('ShaderNodeTexCoord')
    no = n.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 40; no.inputs['Detail'].default_value = 12; L.new(gp.outputs['Object'], no.inputs['Vector'])
    vo = n.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 90; L.new(gp.outputs['Object'], vo.inputs['Vector'])
    rr = n.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.72; rr.inputs['To Max'].default_value = 1.18; L.new(no.outputs['Fac'], rr.inputs['Value'])
    mul = n.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
    # the dark Viking tone here, warmed toward the tan of rover photos near the rover, fading to the globe's colour at the edge
    gen = n.new('ShaderNodeTexCoord'); cen = n.new('ShaderNodeVectorMath'); cen.operation = 'DISTANCE'; cen.inputs[1].default_value = (0.5, 0.5, 0.5); L.new(gen.outputs['Generated'], cen.inputs[0])
    edge = n.new('ShaderNodeMapRange'); edge.inputs['From Min'].default_value = 0.5; edge.inputs['From Max'].default_value = 0.15; L.new(cen.outputs['Value'], edge.inputs['Value'])
    wf = n.new('ShaderNodeMath'); wf.operation = 'MULTIPLY'; wf.inputs[1].default_value = 0.65; L.new(edge.outputs['Result'], wf.inputs[0])
    warm = n.new('ShaderNodeMix'); warm.data_type = 'RGBA'; warm.inputs['B'].default_value = (0.42, 0.22, 0.12, 1); L.new(wf.outputs[0], warm.inputs['Factor'])
    L.new(hue.outputs['Result'], warm.inputs['A'])
    gm = n.new('ShaderNodeMix'); gm.data_type = 'FLOAT'; gm.inputs['A'].default_value = 1.0; L.new(edge.outputs['Result'], gm.inputs['Factor'])
    L.new(warm.outputs['Result'], mul.inputs['A']); L.new(rr.outputs['Result'], gm.inputs['B']); L.new(gm.outputs['Result'], mul.inputs['B'])
    L.new(mul.outputs['Result'], bs.inputs['Base Color'])
    hb = n.new('ShaderNodeMath'); hb.operation = 'ADD'; L.new(no.outputs['Fac'], hb.inputs[0]); L.new(vo.outputs['Distance'], hb.inputs[1])
    b2 = n.new('ShaderNodeBump'); b2.inputs['Strength'].default_value = 0.6; b2.inputs['Distance'].default_value = 0.004; L.new(hb.outputs[0], b2.inputs['Height'])
    L.new(b2.outputs['Normal'], bs.inputs['Normal'])
mm = bpy.data.materials.new('mars'); mm.use_nodes = True; mars_surface(mm, mars); mars.data.materials.append(mm)

# a thin dusty limb glow (seen, doesn't light)
bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=R_M * 1.012); atm = bpy.context.active_object; atm.name = 'mars_atm'; bpy.ops.object.shade_smooth()
ma = bpy.data.materials.new('atm'); ma.use_nodes = True; nt = ma.node_tree; n = nt.nodes; L = nt.links; n.clear()
lw = n.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
pw = n.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 5.0; L.new(lw.outputs['Facing'], pw.inputs[0])
geo = n.new('ShaderNodeNewGeometry'); dot = n.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'; dot.inputs[1].default_value = tuple(SUN_DIR); L.new(geo.outputs['Normal'], dot.inputs[0])
day = n.new('ShaderNodeMapRange'); day.inputs['From Min'].default_value = 0.0; day.inputs['From Max'].default_value = 0.5; L.new(dot.outputs['Value'], day.inputs['Value'])
m1 = n.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; L.new(pw.outputs[0], m1.inputs[0]); L.new(day.outputs['Result'], m1.inputs[1])
fr = n.new('ShaderNodeMath'); fr.operation = 'SUBTRACT'; fr.inputs[0].default_value = 1; L.new(geo.outputs['Backfacing'], fr.inputs[1])
m2 = n.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; L.new(m1.outputs[0], m2.inputs[0]); L.new(fr.outputs[0], m2.inputs[1])
m3 = n.new('ShaderNodeMath'); m3.operation = 'MULTIPLY'; L.new(m2.outputs[0], m3.inputs[0]); L.new(lp2 := n.new('ShaderNodeLightPath').outputs['Is Camera Ray'], m3.inputs[1])
em = n.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1.0, 0.62, 0.38, 1); em.inputs['Strength'].default_value = 1.6
tr = n.new('ShaderNodeBsdfTransparent'); mx = n.new('ShaderNodeMixShader'); oo = n.new('ShaderNodeOutputMaterial')
L.new(m3.outputs[0], mx.inputs['Fac']); L.new(tr.outputs['BSDF'], mx.inputs[1]); L.new(em.outputs['Emission'], mx.inputs[2]); L.new(mx.outputs['Shader'], oo.inputs['Surface'])
atm.data.materials.append(ma)

# ---------- the Jezero floor: a patch that follows the sphere, with the mosaic's colour and fine detail ----------
PATCH = 9.0; NP = 360
import bmesh
me = bpy.data.meshes.new('floor'); bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=NP, y_segments=NP, size=PATCH / 2)
random.seed(3)
smooth = smooth
noise_tex = bpy.data.textures.new('floorn', 'CLOUDS'); noise_tex.noise_scale = 0.25
for vtx in bm.verts:
    x, y = vtx.co.x, vtx.co.y; r2 = x * x + y * y
    z = math.sqrt(max(0, R_M * R_M - r2)) + 0.004                       # hugs the sphere, a hair above it
    fall = max(0.0, 1 - math.sqrt(r2) / (PATCH / 2)) ** 0.5
    h = noise_tex.evaluate((x, y, 0)).w if hasattr(noise_tex, 'evaluate') else 0.5
    ripple = 0.004 * math.sin(x * 60 + 3 * math.sin(y * 9))           # wind ripples
    flat = smooth((math.sqrt(r2) - 0.18) / 0.5)                      # level under the rover, so no wheel floats
    vtx.co.z = z + fall * flat * (0.05 * (h - 0.5) + ripple)
bm.to_mesh(me); bm.free()
floor = bpy.data.objects.new('floor', me); sc.collection.objects.link(floor)
for p in me.polygons: p.use_smooth = True
mf = bpy.data.materials.new('floor'); mf.use_nodes = True; mars_surface(mf, mars, detail=True); floor.data.materials.append(mf)
P_J = V(0, 0, R_M)                                                       # the rover's spot on the floor
# scattered rocks near the rover
def rock(name, r, loc, seed):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=loc); a = bpy.context.active_object; a.name = name
    t = bpy.data.textures.new(name, 'VORONOI'); t.noise_scale = r * 0.8; d = a.modifiers.new('d', 'DISPLACE'); d.texture = t; d.strength = r * 0.35
    a.scale = (1, random.uniform(0.6, 1), random.uniform(0.35, 0.6)); a.rotation_euler = (0, 0, random.uniform(0, 6)); bpy.ops.object.shade_smooth()
    a.data.materials.append(bpy.data.materials['rockmat']); return a
rm = bpy.data.materials.new('rockmat'); rm.use_nodes = True; b = rm.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0.2, 0.11, 0.07, 1); b.inputs['Roughness'].default_value = 0.9
random.seed(7)
for i in range(160):
    rr_ = random.uniform(0.15, 3.5); th = random.uniform(0, 2 * math.pi); x, y = rr_ * math.cos(th), rr_ * math.sin(th)
    if abs(x) < 0.25 and abs(y) < 0.35: continue
    rock(f'rk{i}', random.uniform(0.004, 0.03) * (1 + rr_ * 0.3), (x, y, math.sqrt(R_M ** 2 - x * x - y * y) + 0.002), i)

# ---------- NASA's Perseverance rover (NASA-3D-Resources), real size 2.7 m wide; here 0.1 units per metre ----------
RS = 0.1
with bpy.data.libraries.load(os.path.join(TEX, 'rover.blend'), link=False) as (src, dst):
    dst.objects = list(src.objects)
rover = bpy.data.objects.new('rover', None); sc.collection.objects.link(rover)
for ob in dst.objects:
    if ob is None or ob.type in ('LIGHT', 'CAMERA'): continue
    if ob.active_material and ob.active_material.name.startswith('ground'): continue
    sc.collection.objects.link(ob)
    if ob.parent is None: ob.parent = rover
rover.scale = (RS, RS, RS); rover.location = P_J + V(0, 0, 0.003); rover.rotation_euler = (0, 0, math.radians(-35))
# MOXIE sits inside the rover's body, front right. A soft glow at its place marks it (the label says it's inside).
MOXIE_LOCAL = V(-0.95, -0.55, 0.98)                       # just outside the body's right side, front (the rover faces -Y; its right is -X)
bpy.ops.mesh.primitive_cube_add(size=1); mx_ = bpy.context.active_object; mx_.name = 'moxie_patch'; mx_.parent = rover
mx_.location = (-0.66, -0.55, 0.98); mx_.scale = (0.02, 0.5, 0.26)
mmx = bpy.data.materials.new('moxie'); mmx.use_nodes = True; nn = mmx.node_tree.nodes; nn.clear()
mxe = nn.new('ShaderNodeEmission'); mxe.inputs['Color'].default_value = (0.05, 0.35, 1.0, 1); oo = nn.new('ShaderNodeOutputMaterial'); mmx.node_tree.links.new(mxe.outputs['Emission'], oo.inputs['Surface']); mx_.data.materials.append(mmx)
for t_, e_ in ((17.9, 0.0), (18.7, 4.0), (21.0, 4.0), (22.8, 0.0)): keyv(mxe.inputs['Strength'], t_, e_)
glow = bpy.data.objects.new('moxie', bpy.data.lights.new('moxie', 'POINT')); sc.collection.objects.link(glow)
glow.parent = rover; glow.location = MOXIE_LOCAL; glow.data.color = (0.55, 0.8, 1.0); glow.data.shadow_soft_size = 0.05
def moxie_world():
    bpy.context.view_layer.update(); return rover.matrix_world @ MOXIE_LOCAL
for t_, e_ in ((17.9, 0.0), (18.7, 1.5), (21.0, 1.5), (22.8, 0.0)):
    glow.data.energy = e_; glow.data.keyframe_insert('energy', frame=T(t_))

# ---------- Earth, below and behind the ship's start, seen from its sunlit side (not to scale) ----------
R_E = 70
_D0 = (V(380, -900, 330) - V(-550, -2340, 340)).normalized(); E0 = V(-550, -2340, 340) - _D0 * 260 - V(0, 0, 1) * 150
bpy.ops.mesh.primitive_uv_sphere_add(segments=192, ring_count=96, radius=R_E, location=tuple(E0)); earth = bpy.context.active_object; bpy.ops.object.shade_smooth()
me_ = bpy.data.materials.new('earth'); me_.use_nodes = True; tx = me_.node_tree.nodes.new('ShaderNodeTexImage'); tx.image = img('earth.jpg')
me_.node_tree.links.new(tx.outputs['Color'], me_.node_tree.nodes['Principled BSDF'].inputs['Base Color']); earth.data.materials.append(me_)
earth.rotation_euler = (math.radians(20), 0, math.radians(110))

# ---------- a generic crew ship (not a real design): habitat cylinder, capsule cone, two solar wings ----------
ship = bpy.data.objects.new('ship', None); sc.collection.objects.link(ship)
def mat(name, col, metal, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = col; b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough; return m
m_white, m_foil, m_dark = mat('hull', (0.78, 0.78, 0.76, 1), 0.2, 0.35), mat('sfoil', (0.85, 0.62, 0.25, 1), 0.8, 0.35), mat('spanel', (0.02, 0.03, 0.09, 1), 0.7, 0.15)
_h = m_white.node_tree; _br = _h.nodes.new('ShaderNodeTexBrick'); _br.inputs['Scale'].default_value = 6; _br.inputs['Mortar Size'].default_value = 0.004
_bp = _h.nodes.new('ShaderNodeBump'); _bp.inputs['Strength'].default_value = 0.25; _h.links.new(_br.outputs['Fac'], _bp.inputs['Height']); _h.links.new(_bp.outputs['Normal'], _h.nodes['Principled BSDF'].inputs['Normal'])
def spart(op, m, scale, loc, rot=(0, 0, 0), **kw):
    op(**kw); o = bpy.context.active_object; o.scale = scale; o.location = loc; o.rotation_euler = rot; o.parent = ship; o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o
cyl, cone, cube = bpy.ops.mesh.primitive_cylinder_add, bpy.ops.mesh.primitive_cone_add, bpy.ops.mesh.primitive_cube_add
spart(cyl, m_white, (0.6, 0.6, 1.6), (0, 0, 0), (math.radians(90), 0, 0), vertices=64)        # habitat, along +Y
spart(cone, m_white, (0.6, 0.6, 0.5), (0, 2.05, 0), (math.radians(-90), 0, 0), vertices=64, radius1=1, radius2=0.35, depth=1)   # capsule
spart(cyl, m_foil, (0.5, 0.5, 0.45), (0, -2.0, 0), (math.radians(90), 0, 0), vertices=48)     # service module
spart(cone, m_dark, (0.35, 0.35, 0.3), (0, -2.7, 0), (math.radians(90), 0, 0), vertices=32, radius1=1, radius2=0.5, depth=1)    # engine bell
for s in (-1, 1):
    spart(cube, m_dark, (2.4, 0.7, 0.03), (s * 2.0, -2.0, 0), size=1)
    spart(cyl, m_white, (0.03, 0.03, 0.4), (s * 0.7, -2.0, 0), (0, math.radians(90), 0), vertices=8)
m_rad = mat('radiator', (0.9, 0.9, 0.92, 1), 0.0, 0.5)
spart(bpy.ops.mesh.primitive_torus_add, m_white, (1, 1, 1), (0, 2.5, 0), (math.radians(90), 0, 0), major_radius=0.32, minor_radius=0.06)   # docking ring
for k in range(4):                                                                                         # habitat rings
    spart(bpy.ops.mesh.primitive_torus_add, m_foil, (1, 1, 1), (0, -1.2 + k * 0.8, 0), (math.radians(90), 0, 0), major_radius=0.605, minor_radius=0.025)
for s_ in (-1, 1):                                                                                         # radiator fins, edge-on to the sun
    spart(cube, m_rad, (0.7, 1.2, 0.03), (s_ * 1.0, 0.6, 0), size=1)                                   # flat, beside the hull (kept off Mars in stakes 2)
    for y_ in (-1.0, 1.0):                                                                                 # RCS pods
        spart(cube, m_foil, (0.12, 0.12, 0.12), (s_ * 0.62, y_ * 1.35, 0), size=1)
spart(cyl, m_white, (0.02, 0.02, 0.5), (0.0, -1.6, 0.8), vertices=8)                                       # antenna mast
spart(bpy.ops.mesh.primitive_uv_sphere_add, m_white, (0.42, 0.42, 0.12), (0.0, -1.6, 1.08), (math.radians(25), 0, 0), segments=32, ring_count=12)   # dish
SH_S = 1.0
# the ship's path: from near Earth toward Mars; the camera rides with it (the trip is compressed, not to scale)
S0, S1 = V(-550, -2340, 340), V(380, -900, 330)
def ship_at(t):
    return S0 + (S1 - S0) * (t / 10.0)
DIR = (S1 - S0).normalized()
ship.rotation_mode = 'QUATERNION'; ship.rotation_quaternion = DIR.to_track_quat('Y', 'Z')
for f in range(T(0), T(10.6)):
    t = (f - 1) / FPS; ship.location = ship_at(t); ship.keyframe_insert('location', frame=f)
for ob in [ship] + list(ship.children):
    ob.hide_render = False; ob.keyframe_insert('hide_render', frame=T(10.6)); ob.hide_render = True; ob.keyframe_insert('hide_render', frame=T(10.6) + 1)

# ---------- cosmic rays: fast thin streaks crossing the ship, 5.2-9.4 s ----------
mray = bpy.data.materials.new('ray'); mray.use_nodes = True; nn = mray.node_tree.nodes; nn.clear()
e = nn.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (0.3, 0.55, 1.0, 1); e.inputs['Strength'].default_value = 3.5
oo = nn.new('ShaderNodeOutputMaterial'); mray.node_tree.links.new(e.outputs['Emission'], oo.inputs['Surface'])
mhalo = bpy.data.materials.new('halo'); mhalo.use_nodes = True; nn = mhalo.node_tree.nodes; nn.clear()
hlw = nn.new('ShaderNodeLayerWeight'); hlw.inputs['Blend'].default_value = 0.2; hp = nn.new('ShaderNodeMath'); hp.operation = 'POWER'; hp.inputs[1].default_value = 2.5
hm = nn.new('ShaderNodeMath'); hm.operation = 'SUBTRACT'; hm.inputs[0].default_value = 1.0
he = nn.new('ShaderNodeEmission'); he.inputs['Color'].default_value = (0.2, 0.45, 1.0, 1); he.inputs['Strength'].default_value = 1.2
ht = nn.new('ShaderNodeBsdfTransparent'); hx = nn.new('ShaderNodeMixShader'); ho = nn.new('ShaderNodeOutputMaterial'); HL = mhalo.node_tree.links
HL.new(hlw.outputs['Facing'], hm.inputs[1]); HL.new(hm.outputs[0], hp.inputs[0]); HL.new(hp.outputs[0], hx.inputs['Fac']); HL.new(ht.outputs['BSDF'], hx.inputs[1]); HL.new(he.outputs['Emission'], hx.inputs[2]); HL.new(hx.outputs['Shader'], ho.inputs['Surface'])
random.seed(21)
for i in range(150):
    t0 = random.uniform(5.2, 10.0); d = V(random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1)).normalized()
    off = V(random.gauss(0, 0.9), random.gauss(0, 1.6), random.gauss(0, 0.9))            # passes through or near the hull
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.012, depth=2.6); r = bpy.context.active_object; r.data.materials.append(mray)
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.07, depth=2.8); hh = bpy.context.active_object; hh.data.materials.append(mhalo); hh.parent = r
    hh.visible_shadow = False; hh.visible_diffuse = False; hh.visible_glossy = False
    r.rotation_mode = 'QUATERNION'; r.rotation_quaternion = d.to_track_quat('Z', 'Y')
    for k, tt in enumerate((t0 - 0.2, t0 + 0.2)):
        r.location = ship_at(tt) + off + d * (-14 + 28 * k); r.keyframe_insert('location', frame=T(tt))
    for fcv in (r.animation_data.action.layers[0].strips[0].channelbags[0].fcurves if hasattr(r.animation_data.action, 'layers') else r.animation_data.action.fcurves):
        for kp in fcv.keyframe_points: kp.interpolation = 'LINEAR'
    r.hide_render = True; r.keyframe_insert('hide_render', frame=max(1, T(t0 - 0.2) - 1)); r.hide_render = False; r.keyframe_insert('hide_render', frame=T(t0 - 0.2))
    r.hide_render = True; r.keyframe_insert('hide_render', frame=T(t0 + 0.2) + 1)
    for fr_, v_ in ((max(1, T(t0 - 0.2) - 1), True), (T(t0 - 0.2), False), (T(t0 + 0.2) + 1, True)): hh.hide_render = v_; hh.keyframe_insert('hide_render', frame=fr_)

# ---------- the camera: one continuous path, computed per frame ----------
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 24; cam.data.clip_start = 0.002; cam.data.clip_end = 8000
look = bpy.data.objects.new('look', None); sc.collection.objects.link(look)
trk = cam.constraints.new('TRACK_TO'); trk.target = look; trk.track_axis = 'TRACK_NEGATIVE_Z'; trk.up_axis = 'UP_Y'
side = DIR.cross(V(0, 0, 1)).normalized(); up = side.cross(DIR).normalized()
MW = moxie_world(); RV = rover.location.copy()
def lerp(a, b, u): return a + (b - a) * u
def cam_at(t):
    if t < 10.0:                                              # A. riding with the ship (hook, trip, rays)
        s = ship_at(t); a = math.radians(12 + 118 * seg(t, 0.3, 5.0) + 25 * seg(t, 5.0, 9.6))      # ahead of the ship (Earth behind it) -> swings round the sunlit side to behind it (Mars ahead)
        rad = lerp(6.5, 5.0, seg(t, 4.5, 7.0))
        c = s + (DIR * math.cos(a) + side * math.sin(a)) * rad + up * lerp(1.6, 2.6, seg(t, 3.0, 7.0))   # rises above the hull so Mars shows past it
        l = lerp(s + (E0 - s).normalized() * 5.0, s + (V(0, 0, 0) - s).normalized() * 4.0, seg(t, 0.8, 5.5))   # Earth behind the ship first, then Mars ahead
        return c, l
    if t < 13.6:                                              # B. the dive: from the ship down to Jezero's floor (log-scale altitude)
        u = seg(t, 10.0, 13.6); start_c, _ = cam_at(9.999)
        alt = math.exp(lerp(math.log((start_c - V(0, 0, 0)).length - R_M), math.log(0.35), u))
        dirc = lerp(start_c.normalized(), V(0.25, -0.35, 1).normalized(), u ** 0.6).normalized()
        c = dirc * (R_M + alt)
        l = lerp(V(0, 0, 0), RV + V(0, 0.2, 0.05), smooth(u * 1.6 - 0.35))
        return c, l
    if t < 21.9:                                              # C. low over the floor: push in on the rover, then orbit it
        u = seg(t, 13.6, 17.6); a = math.radians(lerp(-15, -100, seg(t, 13.6, 21.9)))   # from the front round to the right side (MOXIE's side)
        rad = lerp(1.4, 0.55, u); h = lerp(0.25, 0.15, u)
        c = RV + V(math.sin(a) * rad, -math.cos(a) * rad, h)
        l = lerp(RV + V(0, 0, 0.08), lerp(RV + V(0, 0, 0.08), MW, 0.45), seg(t, 16.0, 18.2))
        return c, l
    u = seg(t, 21.9, END)                                     # D. the rise: pull straight back from the rover (log-scale distance) until the whole planet shows
    c0, l0 = cam_at(21.899)
    d0 = (c0 - RV).length
    d = math.exp(lerp(math.log(d0), math.log(640.0), u ** 1.15))
    dirv = lerp((c0 - RV).normalized(), V(0.1, -0.38, 1).normalized(), smooth(seg(math.log(d), math.log(d0), math.log(60.0)))).normalized()
    c = RV + dirv * d
    w = smooth(seg(math.log(d), math.log(8.0), math.log(400.0)))   # keep the rover centred until it is a speck, then turn to the planet
    l = lerp(l0, V(0, 0, R_M * 0.2), w)
    return c, l
for f in range(T(0), T(END) + 1):
    t = (f - 1) / FPS; c, l = cam_at(t)
    cam.location = c; cam.keyframe_insert('location', frame=f); look.location = l; look.keyframe_insert('location', frame=f)
# the sky fades in on the way down and out on the way up
for t_, v_ in ((12.2, 0.0), (13.2, 1.0), (23.6, 1.0), (24.7, 0.0)): keyv(SKY, t_, v_)
# Jezero's pin: a soft dot that lights up as the camera rises (where the oxygen was made)
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=tuple(P_J)); pin = bpy.context.active_object
mp = bpy.data.materials.new('pin'); mp.use_nodes = True; nn = mp.node_tree.nodes; nn.clear()
pe = nn.new('ShaderNodeEmission'); pe.inputs['Color'].default_value = (0.55, 0.8, 1.0, 1); oo = nn.new('ShaderNodeOutputMaterial'); mp.node_tree.links.new(pe.outputs['Emission'], oo.inputs['Surface']); pin.data.materials.append(mp)
for t_, s_, e_ in ((24.2, 0.001, 0), (25.1, 2.2, 12), (END, 2.6, 12)):
    pin.scale = (s_,) * 3; pin.keyframe_insert('scale', frame=T(t_)); keyv(pe.inputs['Strength'], t_, e_)

if '--preview' in args:
    sc.render.resolution_percentage = 25; sc.cycles.samples = 4; sc.cycles.use_denoising = False; sc.render.use_motion_blur = False
sc.render.use_overwrite = False                                 # a re-run resumes: frames already on disk are skipped
sc.render.filepath = os.path.join(OUTD, 'f')
if '--at' in args:                                                # stills at given times
    for t in [float(x) for x in opt('--at', '').split(',')]:
        sc.frame_set(T(t)); sc.render.filepath = os.path.join(OUTD, f'still_{t:05.2f}s.png'); bpy.ops.render.render(write_still=True)
else:
    sc.frame_start = opt('--start', sc.frame_start); sc.frame_end = opt('--end', sc.frame_end); sc.frame_step = opt('--step', 1)
    bpy.ops.render.render(animation=True)
