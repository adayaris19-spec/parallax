# "What if" 3D Reel: reusable rockets (v2). A Blender (bpy) scene rendered headless with Cycles on CPU.
# One continuous story: a used, sooted generic booster falls engines-first high over Earth (hook) -> the camera slides close
# down its body to the glowing engines (entry heat) -> the engines relight (volumetric exhaust) -> it punches through a
# volumetric cloud deck -> over the sea at sunset, legs swing out -> touchdown on a generic drone ship in steam and spray ->
# a slow close orbit on the deck -> a crane up to the golden sky, where a glowing upper stage streaks over.
# Beats, lines and sources: docs/social/reels/rockets-v1.md (v2 section). Earth = NASA SVS 3615 Blue Marble 8k (earth_8k.jpg,
# public domain); everything else is procedural. The booster, ship and upper stage are GENERIC shapes: no real vehicle,
# company, logo or livery. "Animation · not to scale".
# Usage: python3 tools/social-render/rockets.py <tex dir> <out frames dir> [--samples S] [--preview] [--start N --end M --step K]
#        [--at t1,t2,...]  (stills at these times in seconds)
# Frames then go through rockets_post.py (bloom + grade) before assembly (rockets.mjs).
import bpy, bmesh, math, sys, os, random
from mathutils import Vector, Matrix, Quaternion

args = sys.argv[1:]
TEX, OUTD = args[0], args[1]
def opt(k, d):
    return type(d)(args[args.index(k) + 1]) if k in args else d
SAMPLES = opt('--samples', 4)
FPS = 24
END = float(os.environ.get('RK_END', 29.4))           # the 3D scene; the goal card follows in assembly
T = lambda t: 1 + round(t * FPS)
V = lambda *a: Vector(a)
smooth = lambda x: (lambda u: u * u * (3 - 2 * u))(min(1.0, max(0.0, x)))
def seg(t, a, b): return smooth((t - a) / (b - a))
def lerp(a, b, u): return a + (b - a) * u

# beat times (seconds), in step with rockets.mjs LINES (measured Kokoro lengths)
RELIGHT = 7.7        # on "relights"
CUT = 10.2           # inside the cloud: the high set -> the sea set
LEG0, LEG1 = 10.8, 11.9
TD = 12.9            # touchdown
US_T0 = 17.6         # the upper stage appears ("But that's only the first stage")

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.max_bounces = 4
sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transmission_bounces = 2; sc.cycles.transparent_max_bounces = 8; sc.cycles.volume_bounces = 0
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.04; sc.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; sc.cycles.denoising_prefilter = 'ACCURATE'
sc.cycles.volume_step_rate = 5.0; sc.cycles.volume_max_steps = 128
sc.render.use_persistent_data = True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, 100
sc.render.fps = FPS; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.25
sc.render.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
sc.frame_start, sc.frame_end = 1, T(END) - 1
img = lambda n: bpy.data.images.load(os.path.join(TEX, n))
def keyv(sock, t, v):
    sock.default_value = v; sock.keyframe_insert('default_value', frame=T(t))
def vis(ob, spans):
    """Show ob only inside the given (t0, t1) spans."""
    ob.hide_render = True; ob.keyframe_insert('hide_render', frame=1)
    for a, b in spans:
        ob.hide_render = False; ob.keyframe_insert('hide_render', frame=max(1, T(a)))
        ob.hide_render = True; ob.keyframe_insert('hide_render', frame=T(b) + 1)
    act = ob.animation_data.action
    fcs = act.layers[0].strips[0].channelbags[0].fcurves if getattr(act, 'layers', None) else act.fcurves
    for fc in fcs:
        if fc.data_path == 'hide_render':
            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
def mat(name, col, metal=0.0, rough=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = col; b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough; return m
def emit_mat(name, col, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True; nn = m.node_tree.nodes; nn.clear()
    e = nn.new('ShaderNodeEmission'); e.inputs['Color'].default_value = col; e.inputs['Strength'].default_value = strength
    o = nn.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(e.outputs['Emission'], o.inputs['Surface']); return m, e
def no_light(ob):
    ob.visible_shadow = False; ob.visible_diffuse = False; ob.visible_glossy = False; ob.visible_transmission = False
class NB:                                                   # tiny node-building helper
    def __init__(s, nt): s.nt, s.n, s.l = nt, nt.nodes, nt.links
    def node(s, kind, **inp):
        x = s.n.new(kind)
        for k, v in inp.items():
            if isinstance(v, bpy.types.NodeSocket): s.l.new(v, x.inputs[k])
            else: x.inputs[k].default_value = v
        return x
    def math(s, op, a, b=None, c=None, clamp=False):
        if isinstance(c, bool): c, clamp = None, c
        x = s.n.new('ShaderNodeMath'); x.operation = op; x.use_clamp = clamp
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, bpy.types.NodeSocket): s.l.new(v, x.inputs[i])
            else: x.inputs[i].default_value = v
        return x.outputs[0]
    def rng(s, v, a, b, c=0.0, d=1.0):
        x = s.n.new('ShaderNodeMapRange'); s.l.new(v, x.inputs['Value'])
        x.inputs['From Min'].default_value, x.inputs['From Max'].default_value, x.inputs['To Min'].default_value, x.inputs['To Max'].default_value = a, b, c, d
        return x.outputs['Result']
    def value(s, v=0.0):
        x = s.n.new('ShaderNodeValue'); x.outputs[0].default_value = v; return x.outputs[0]
    def link(s, a, b): s.l.new(a, b)

# ---------- sun and sky: the physical sky (thin at altitude); a low sun on the limb, then a golden sunset at sea ----------
SUN_AZ = math.radians(-28.0)                                # the sun's compass direction (+Y is "ahead")
SUN_EL_A, SUN_EL_B = math.radians(2.5), math.radians(2.2)
def sun_dir(el): return V(math.cos(el) * math.sin(SUN_AZ), math.cos(el) * math.cos(SUN_AZ), math.sin(el))
SUN_XY = math.atan2(sun_dir(0).y, sun_dir(0).x)             # its angle in the xy plane (about 118 deg)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 3.2; sun.data.angle = math.radians(0.8)
w = bpy.data.worlds.new('w'); sc.world = w; nt = w.node_tree; nt.nodes.clear(); W_ = NB(nt)
sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'MULTIPLE_SCATTERING'; sky.sun_disc = True; sky.sun_rotation = SUN_AZ; sky.sun_intensity = 0.5; sky.ozone_density = 1.0
bg = W_.node('ShaderNodeBackground', Color=sky.outputs['Color'])
W_.link(bg.outputs['Background'], nt.nodes.new('ShaderNodeOutputWorld').inputs['Surface'])
def set_sun(t, el, air, aer, col):
    sky.sun_elevation = el; sky.air_density = air; sky.aerosol_density = aer
    for p_ in ('sun_elevation', 'air_density', 'aerosol_density'): nt.keyframe_insert(f'nodes["{sky.name}"].{p_}', frame=T(t))
    sun.rotation_euler = (-sun_dir(el)).to_track_quat('-Z', 'Y').to_euler(); sun.keyframe_insert('rotation_euler', frame=T(t))
    sun.data.color = col; sun.data.keyframe_insert('color', frame=T(t))
set_sun(0, SUN_EL_A, 1.0, 1.6, (1.0, 0.72, 0.48))
set_sun(CUT - 0.05, SUN_EL_A, 1.0, 1.6, (1.0, 0.72, 0.48))
set_sun(CUT + 0.05, SUN_EL_B, 1.6, 2.6, (1.0, 0.55, 0.28))

# ---------- the generic booster (not a real design): a used, sooted body; lattice grid fins; 7 engines; 4 legs ----------
B_R, B_H, B_Z0 = 1.85, 42.0, 2.2                          # radius, body length, body bottom (the engine bells hang below)
booster = bpy.data.objects.new('booster', None); sc.collection.objects.link(booster)
def part(op, m, scale, loc, rot=(0, 0, 0), parent=None, smooth_=True, **kw):
    op(**kw); ob = bpy.context.active_object; ob.location = loc; ob.rotation_euler = rot; ob.parent = parent or booster
    if op is cube:                                       # boxes: size baked into the mesh (object coords in metres), flat, with a chamfer that catches light
        ob.data.transform(Matrix.Diagonal((*scale, 1.0))); smooth_ = False
        bv = ob.modifiers.new('bevel', 'BEVEL'); bv.width = min(0.05, 0.25 * min(scale)); bv.segments = 2; bv.limit_method = 'ANGLE'
    else: ob.scale = scale
    if m: ob.data.materials.append(m)
    if smooth_: bpy.ops.object.shade_smooth()
    return ob
cyl, cone, cube = bpy.ops.mesh.primitive_cylinder_add, bpy.ops.mesh.primitive_cone_add, bpy.ops.mesh.primitive_cube_add
# body paint: white, with soot from the entry burns streaked up the body (heaviest low down), ring seams and panel lines
mb = bpy.data.materials.new('body'); B = NB(mb.node_tree); pb = B.n['Principled BSDF']
tc = B.node('ShaderNodeTexCoord'); sx = B.node('ShaderNodeSeparateXYZ', Vector=tc.outputs['Object'])
ang = B.math('ARCTAN2', sx.outputs['Y'], sx.outputs['X'])
cylc = B.node('ShaderNodeCombineXYZ', X=B.math('MULTIPLY', ang, 1.85), Y=sx.outputs['Z'], Z=0.0)       # unrolled: x = arc length (m), y = height (m)
streak = B.node('ShaderNodeTexNoise', Scale=1.0, Detail=10.0, Roughness=0.6)
smap = B.node('ShaderNodeMapping', Vector=cylc.outputs[0]); smap.inputs['Scale'].default_value = (1.1, 0.11, 1.0); B.link(smap.outputs['Vector'], streak.inputs['Vector'])
blot = B.node('ShaderNodeTexNoise', Vector=cylc.outputs[0], Scale=0.55, Detail=9.0, Roughness=0.68, Distortion=0.6)
fine = B.node('ShaderNodeTexNoise', Vector=tc.outputs['Object'], Scale=9.0, Detail=12.0)
hgt = B.rng(sx.outputs['Z'], 3.0, 36.0)                   # 0 at the base, 1 near the top
# clean where (height + streak + blot) is high: soot reaches far up in streaks, the base is almost all soot
cl = B.math('ADD', B.math('MULTIPLY', hgt, 1.25), B.math('MULTIPLY_ADD', streak.outputs['Fac'], 0.75, B.math('MULTIPLY', blot.outputs['Fac'], 1.0)))
clean = B.rng(cl, 1.6, 2.0)                              # final: the top half mostly paint, the base almost all soot
soot = B.n.new('ShaderNodeMix'); soot.data_type = 'RGBA'; soot.clamp_factor = True
B.link(B.math('MULTIPLY_ADD', fine.outputs['Fac'], 0.06, B.math('SUBTRACT', clean, 0.03)), soot.inputs['Factor'])
scol = B.node('ShaderNodeValToRGB', Fac=blot.outputs['Fac']); scol.color_ramp.elements[0].color = (0.007, 0.0068, 0.0065, 1); scol.color_ramp.elements[1].color = (0.024, 0.017, 0.012, 1)   # charcoal to dark brown
B.link(scol.outputs['Color'], soot.inputs['A'])
pgr = B.node('ShaderNodeTexNoise', Vector=tc.outputs['Object'], Scale=1.2, Detail=10.0, Roughness=0.65)
pcol = B.node('ShaderNodeValToRGB', Fac=pgr.outputs['Fac']); pcol.color_ramp.elements[0].color = (0.56, 0.54, 0.5, 1); pcol.color_ramp.elements[1].color = (0.76, 0.75, 0.72, 1)
B.link(pcol.outputs['Color'], soot.inputs['B'])
sspec = B.n.new('ShaderNodeMix'); sspec.data_type = 'FLOAT'; B.link(clean, sspec.inputs['Factor']); sspec.inputs['A'].default_value = 0.08; sspec.inputs['B'].default_value = 0.5
B.link(sspec.outputs['Result'], pb.inputs['Specular IOR Level'])
B.link(soot.outputs['Result'], pb.inputs['Base Color'])
rgh = B.n.new('ShaderNodeMix'); rgh.data_type = 'FLOAT'; B.link(clean, rgh.inputs['Factor']); rgh.inputs['A'].default_value = 0.93; rgh.inputs['B'].default_value = 0.4; B.link(rgh.outputs['Result'], pb.inputs['Roughness'])
pb.inputs['Metallic'].default_value = 0.05
# seams: a ring every 3.5 m, 16 vertical panel seams, and a grid of fine rivet lines
ring = B.math('ABSOLUTE', B.math('SINE', B.math('MULTIPLY', sx.outputs['Z'], math.pi / 3.5)))
ringl = B.rng(ring, 0.0, 0.03, 1.0, 0.0)
vs = B.math('ABSOLUTE', B.math('SINE', B.math('MULTIPLY', ang, 8.0)))
vsl = B.rng(vs, 0.0, 0.02, 1.0, 0.0)
seam = B.math('MAXIMUM', ringl, vsl)
bmp = B.node('ShaderNodeBump', Strength=0.35, Distance=0.02, Height=B.math('SUBTRACT', 1.0, seam)); B.link(bmp.outputs['Normal'], pb.inputs['Normal'])
m_dark = mat('darkmetal', (0.025, 0.025, 0.028, 1), 0.7, 0.4)
m_steel = mat('steel', (0.5, 0.49, 0.47, 1), 1.0, 0.32)
m_leg = mat('leg', (0.03, 0.03, 0.035, 1), 0.3, 0.45)
m_grey = mat('grey', (0.18, 0.18, 0.19, 1), 0.6, 0.4)
part(cyl, mb, (B_R, B_R, B_H / 2), (0, 0, B_Z0 + B_H / 2), vertices=128)
part(cyl, m_dark, (B_R * 1.004, B_R * 1.004, 1.5), (0, 0, B_Z0 + B_H - 1.1), vertices=128)         # dark interstage at the top
part(cyl, m_steel, (B_R * 0.97, B_R * 0.97, 0.06), (0, 0, B_Z0 + B_H + 0.4), vertices=96)
part(cyl, m_dark, (B_R * 1.02, B_R * 1.02, 0.7), (0, 0, B_Z0 + 0.7), vertices=128)                  # engine skirt
part(cyl, m_grey, (B_R * 0.99, B_R * 0.99, 0.08), (0, 0, B_Z0 + 0.02), vertices=96)                 # heat-shield plate round the bells
for k in range(2):                                                                                   # two cable raceways down the side
    an = math.radians(100 + 160 * k)
    part(cube, m_grey, (0.16, 0.3, (B_H - 6) / 2), (math.cos(an) * (B_R + 0.1), math.sin(an) * (B_R + 0.1), B_Z0 + 3 + (B_H - 6) / 2), (0, 0, an), size=1)
random.seed(4)
for k in range(10):                                                                                  # small vents and boxes
    an = random.uniform(0, 2 * math.pi); z = random.uniform(4, B_H - 4)
    part(cube, m_grey, (0.12, 0.35, 0.25), (math.cos(an) * (B_R + 0.05), math.sin(an) * (B_R + 0.05), B_Z0 + z), (0, 0, an), size=1)
# engines: 7 bells, each with a hot throat that glows after the burns
BELLS = [(0, 0)] + [(1.12 * math.cos(k * math.pi / 3 + 0.5), 1.12 * math.sin(k * math.pi / 3 + 0.5)) for k in range(6)]
m_bell = bpy.data.materials.new('bell'); Bb = NB(m_bell.node_tree); bbp = Bb.n['Principled BSDF']
bbp.inputs['Base Color'].default_value = (0.09, 0.07, 0.06, 1); bbp.inputs['Metallic'].default_value = 1.0; bbp.inputs['Roughness'].default_value = 0.4
btc = Bb.node('ShaderNodeTexCoord'); bsz = Bb.node('ShaderNodeSeparateXYZ', Vector=btc.outputs['Generated'])
bhot = Bb.math('POWER', bsz.outputs['Z'], 3.0)                                                       # hottest at the throat (top)
BELL_HOT = Bb.value(0.0)
bbp.inputs['Emission Color'].default_value = (1.0, 0.32, 0.08, 1); Bb.link(Bb.math('MULTIPLY', bhot, BELL_HOT), bbp.inputs['Emission Strength'])
for x, y in BELLS:
    part(cone, m_bell, (1, 1, 1), (x, y, 1.3), vertices=40, radius1=0.52, radius2=0.2, depth=1.75, end_fill_type='NOTHING')
    part(cyl, m_steel, (0.24, 0.24, 0.22), (x, y, 2.35), vertices=20)
    bpy.ops.mesh.primitive_circle_add(vertices=40, radius=0.5, fill_type='NGON'); th_ = bpy.context.active_object; th_.parent = booster; th_.location = (x, y, 2.05)
    mth, eth = emit_mat('throat', (1.0, 0.45, 0.15, 1), 0.0); th_.data.materials.append(mth); THROATS = globals().setdefault('THROATS', []); THROATS.append(eth)
# grid fins: real lattice geometry (a frame and a grid of thin blades), four of them near the top
def gridfin_mesh():
    bm = bmesh.new(); Wf, Hf, Df, tb = 1.7, 1.3, 0.28, 0.035
    def box(cx, cz, sx_, sz_):
        r = bmesh.ops.create_cube(bm, size=1.0)
        for v in r['verts']: v.co = V(cx + v.co.x * sx_, v.co.y * Df, cz + v.co.z * sz_)
    for i in range(9):                                                              # diagonal-free square lattice
        x = -Wf / 2 + Wf * i / 8; box(x, 0, tb, Hf)
    for j in range(7):
        z = -Hf / 2 + Hf * j / 6; box(0, z, Wf, tb)
    box(-Wf / 2, 0, 0.09, Hf + 0.09); box(Wf / 2, 0, 0.09, Hf + 0.09); box(0, -Hf / 2, Wf + 0.09, 0.09); box(0, Hf / 2, Wf + 0.09, 0.09)
    me = bpy.data.meshes.new('gridfin'); bm.to_mesh(me); bm.free(); return me
GF = gridfin_mesh(); m_fin = mat('fin', (0.11, 0.1, 0.095, 1), 0.9, 0.42); GF.materials.append(m_fin)
for k in range(4):
    an = k * math.pi / 2 + math.pi / 4
    f = bpy.data.objects.new(f'fin{k}', GF); sc.collection.objects.link(f); f.parent = booster
    f.location = (math.cos(an) * (B_R + 0.95), math.sin(an) * (B_R + 0.95), B_Z0 + B_H - 3.4)
    f.rotation_euler = (Matrix.Rotation(an, 3, 'Z') @ Matrix.Rotation(math.radians(90), 3, 'X')).to_euler()   # the lattice faces the airflow
    part(cube, m_dark, (0.5, 0.35, 0.6), (math.cos(an) * (B_R + 0.1), math.sin(an) * (B_R + 0.1), B_Z0 + B_H - 3.4), (0, 0, an), size=1)
    part(cyl, m_steel, (0.07, 0.07, 0.5), (math.cos(an) * (B_R + 0.45), math.sin(an) * (B_R + 0.45), B_Z0 + B_H - 3.4), (0, math.radians(90), an), vertices=12)
# landing legs: hinged low on the body, folded up along it, swing out and down before touchdown; each has a telescoping strut
LEG_L = 8.6; HINGE_Z = 3.4
legs = []
for k in range(4):
    an = k * math.pi / 2
    piv = bpy.data.objects.new(f'legpiv{k}', None); sc.collection.objects.link(piv); piv.parent = booster
    piv.location = (math.cos(an) * (B_R + 0.28), math.sin(an) * (B_R + 0.28), HINGE_Z)
    part(cube, m_leg, (0.5, 0.9, LEG_L / 2), (0, 0, LEG_L / 2), parent=piv, size=1)
    part(cube, m_steel, (0.56, 0.96, 0.1), (0, 0, LEG_L - 0.3), parent=piv, size=1)
    part(cube, m_grey, (0.2, 0.5, LEG_L * 0.35), (0.3, 0, LEG_L * 0.5), parent=piv, size=1)              # strut fairing
    part(cyl, m_steel, (0.62, 0.62, 0.12), (0, 0, LEG_L + 0.05), (0, 0, 0), parent=piv, vertices=28)       # foot pad
    legs.append((piv, an))
def leg_angle(t): return math.radians(124) * seg(t, LEG0, LEG1)
for f in range(1, T(END) + 2):
    t = (f - 1) / FPS; a = leg_angle(t)
    for piv, an in legs:
        piv.rotation_euler = (Matrix.Rotation(an, 4, 'Z') @ Matrix.Rotation(a, 4, 'Y')).to_euler('XYZ'); piv.keyframe_insert('rotation_euler', frame=f)

# ---------- exhaust: a bright surface core + a VOLUMETRIC plume (emission-only), keyed with the burn ----------
def burn(t):                                         # 0..1 how hard the engines burn
    if t < RELIGHT: return 0.0
    if t < TD: return seg(t, RELIGHT, RELIGHT + 0.3)
    return 1.0 - seg(t, TD, TD + 0.2)
def hi_air(t): return 1.0 - seg(t, CUT - 0.3, CUT + 0.3)   # high, thin air: the plume balloons; low down, a tight column
mcore = bpy.data.materials.new('core'); C_ = NB(mcore.node_tree); C_.n.clear()
cgc = C_.node('ShaderNodeTexCoord'); csp = C_.node('ShaderNodeSeparateXYZ', Vector=cgc.outputs['Generated'])
clw = C_.node('ShaderNodeLayerWeight', Blend=0.3)
cfac = C_.math('MULTIPLY', C_.math('POWER', C_.math('SUBTRACT', 1.0, clw.outputs['Facing']), 1.5), C_.math('POWER', csp.outputs['Z'], 2.0))
diam = C_.rng(C_.math('ABSOLUTE', C_.math('SINE', C_.math('MULTIPLY', csp.outputs['Z'], 38.0))), 0.6, 1.0, 0.8, 1.6)   # shock diamonds
CORE_K = C_.value(0.0)
cem = C_.node('ShaderNodeEmission', Color=(0.85, 0.82, 1.0, 1), Strength=C_.math('MULTIPLY', C_.math('MULTIPLY', cfac, diam), CORE_K))
cad = C_.node('ShaderNodeAddShader'); C_.link(C_.node('ShaderNodeBsdfTransparent').outputs['BSDF'], cad.inputs[0]); C_.link(cem.outputs['Emission'], cad.inputs[1])
C_.link(cad.outputs['Shader'], C_.n.new('ShaderNodeOutputMaterial').inputs['Surface'])
for x, y in BELLS:
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.42, radius2=0.46, depth=5.0, end_fill_type='NOTHING'); c_ = bpy.context.active_object
    c_.parent = booster; c_.location = (x, y, 0.42 - 2.5); c_.data.materials.append(mcore); no_light(c_)
# the volume plume: a cone domain under the engines; density 0, emission = falloff from the axis and along the length, times turbulence
mpl = bpy.data.materials.new('plume'); P_ = NB(mpl.node_tree); P_.n.clear()
ptc = P_.node('ShaderNodeTexCoord'); psp = P_.node('ShaderNodeSeparateXYZ', Vector=ptc.outputs['Generated'])
pr = P_.node('ShaderNodeVectorMath', Vector=P_.node('ShaderNodeCombineXYZ', X=P_.math('SUBTRACT', psp.outputs['X'], 0.5), Y=P_.math('SUBTRACT', psp.outputs['Y'], 0.5), Z=0.0).outputs[0]); pr.operation = 'LENGTH'
zz = psp.outputs['Z']                                                           # 0 at the far tip, 1 at the nozzles
rad_lim = P_.math('MULTIPLY_ADD', zz, -0.32, 0.5)                               # the plume narrows toward the nozzles
radial = P_.math('POWER', P_.math('SUBTRACT', 1.0, P_.math('DIVIDE', pr.outputs['Value'], rad_lim), True), 1.6)
axial = P_.math('POWER', zz, 1.4)
pturb = P_.node('ShaderNodeTexNoise', Scale=3.5, Detail=6.0, Roughness=0.65)
pmap = P_.node('ShaderNodeMapping', Vector=ptc.outputs['Generated']); pmap.inputs['Scale'].default_value = (1.0, 1.0, 4.0); P_.link(pmap.outputs['Vector'], pturb.inputs['Vector'])
PL_FLOW = pmap.inputs['Location']
tur = P_.rng(pturb.outputs['Fac'], 0.35, 0.75, 0.25, 1.4)
pden = P_.math('MULTIPLY', P_.math('MULTIPLY', radial, axial), tur)
PL_K = P_.value(0.0)
pcol = P_.node('ShaderNodeValToRGB', Fac=P_.math('MULTIPLY', zz, pden)); cr_ = pcol.color_ramp.elements
cr_[0].position = 0.0; cr_[0].color = (1.0, 0.25, 0.04, 1); cr_[1].position = 0.6; cr_[1].color = (1.0, 0.75, 0.45, 1)
pvol = P_.node('ShaderNodeVolumePrincipled', Density=0.0, **{'Emission Strength': P_.math('MULTIPLY', pden, PL_K)}); P_.link(pcol.outputs['Color'], pvol.inputs['Emission Color'])
P_.link(pvol.outputs['Volume'], P_.n.new('ShaderNodeOutputMaterial').inputs['Volume'])
PL_LEN = 34.0
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=1.0, depth=1.0); plume = bpy.context.active_object; plume.parent = booster; plume.data.materials.append(mpl); no_light(plume)
blight = bpy.data.objects.new('plume_light', bpy.data.lights.new('plume_light', 'POINT')); sc.collection.objects.link(blight)
blight.parent = booster; blight.location = (0, 0, -4.0); blight.data.color = (1.0, 0.55, 0.25); blight.data.shadow_soft_size = 3.0
for f in range(1, T(END) + 2):
    t = (f - 1) / FPS; b_ = burn(t); h_ = hi_air(t)
    flick = 1.0 + 0.07 * math.sin(t * 61) + 0.05 * math.sin(t * 23.7)
    CORE_K.default_value = 14.0 * b_ * flick; CORE_K.keyframe_insert('default_value', frame=f)
    rr = lerp(4.5, 11.0, h_); ln = lerp(PL_LEN, 60.0, h_)                             # balloons in the thin air
    plume.scale = (rr, rr, ln); plume.location = (0, 0, 0.45 - ln / 2); plume.keyframe_insert('scale', frame=f); plume.keyframe_insert('location', frame=f)
    PL_K.default_value = lerp(9.0, 2.2, h_) * b_ * flick; PL_K.keyframe_insert('default_value', frame=f)
    PL_FLOW.default_value = (0.0, 0.0, t * 6.0); PL_FLOW.keyframe_insert('default_value', frame=f)
    blight.data.energy = 250000.0 * b_ * flick; blight.data.keyframe_insert('energy', frame=f)
    hot = max(b_, 0.55 * (1 - seg(t, TD + 0.2, TD + 6.0)) if t > TD else 0.0, 0.5 * seg(t, 2.5, RELIGHT) * (1 - seg(t, RELIGHT, RELIGHT + 0.5)))   # entry heat, the burn, then cooling
    BELL_HOT.default_value = 6.0 * hot; BELL_HOT.keyframe_insert('default_value', frame=f)
    for e_ in THROATS: e_.inputs['Strength'].default_value = 18.0 * hot * flick; e_.inputs['Strength'].keyframe_insert('default_value', frame=f)
vis(plume, [(RELIGHT - 0.05, TD + 0.3)])
# entry heat before the relight: a volumetric orange glow wrapping the engine end, brightest at the base
meg = bpy.data.materials.new('entryglow'); E_ = NB(meg.node_tree); E_.n.clear()
etc_ = E_.node('ShaderNodeTexCoord'); ecen = E_.node('ShaderNodeVectorMath', Vector=etc_.outputs['Generated']); ecen.operation = 'DISTANCE'; ecen.inputs[1].default_value = (0.5, 0.5, 0.62)
efall = E_.math('POWER', E_.rng(ecen.outputs['Value'], 0.5, 0.05), 2.0)
enz = E_.node('ShaderNodeTexNoise', Vector=etc_.outputs['Generated'], Scale=4.0, Detail=6.0)
EG_FLOW = enz.inputs['W'] if 'W' in enz.inputs else None
enz.noise_dimensions = '4D'; EG_FLOW = enz.inputs['W']
EG_K = E_.value(0.0)
evol = E_.node('ShaderNodeVolumePrincipled', Density=0.0, **{'Emission Color': (1.0, 0.33, 0.08, 1), 'Emission Strength': E_.math('MULTIPLY', E_.math('MULTIPLY', efall, E_.rng(enz.outputs['Fac'], 0.35, 0.7, 0.2, 1.5)), EG_K)})
E_.link(evol.outputs['Volume'], E_.n.new('ShaderNodeOutputMaterial').inputs['Volume'])
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=32, ring_count=16); eg = bpy.context.active_object; eg.parent = booster
eg.location = (0, 0, 1.5); eg.scale = (4.6, 4.6, 7.0); eg.data.materials.append(meg); no_light(eg)
elight = bpy.data.objects.new('entry_light', bpy.data.lights.new('entry_light', 'POINT')); sc.collection.objects.link(elight)
elight.parent = booster; elight.location = (0, 0, 0.0); elight.data.color = (1.0, 0.4, 0.12); elight.data.shadow_soft_size = 2.5
for t_, v_ in ((0, 0.15), (2.5, 0.35), (5.5, 2.2), (RELIGHT, 3.0), (RELIGHT + 0.5, 0.0)):
    keyv(EG_K, t_, v_); elight.data.energy = v_ * 9000; elight.data.keyframe_insert('energy', frame=T(t_))
for f in range(1, T(RELIGHT + 0.6)):
    EG_FLOW.default_value = (f - 1) / FPS * 1.5; EG_FLOW.keyframe_insert('default_value', frame=f)
vis(eg, [(0, RELIGHT + 0.5)])

# ---------- set A: high above Earth (Blue Marble + a procedural cloud shell + a thin glowing limb) ----------
R_E = 6371000.0
ALT0, ALT1 = 60000.0, 9000.0                       # illustrative, not a flight profile (not to scale)
def sphere(r, segs, loc=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=segs // 2, radius=r, location=loc); o_ = bpy.context.active_object; bpy.ops.object.shade_smooth(); return o_
earth = sphere(R_E, 512)
me_ = bpy.data.materials.new('earth'); Ee = NB(me_.node_tree); epb = Ee.n['Principled BSDF']
etc = Ee.node('ShaderNodeTexCoord'); enr = Ee.node('ShaderNodeVectorMath', Vector=etc.outputs['Object']); enr.operation = 'NORMALIZE'
esx = Ee.node('ShaderNodeSeparateXYZ', Vector=enr.outputs['Vector'])
eu = Ee.math('MULTIPLY_ADD', Ee.math('ARCTAN2', esx.outputs['Y'], esx.outputs['X']), 1 / (2 * math.pi), 0.5)
ev = Ee.math('MULTIPLY_ADD', Ee.math('ARCSINE', esx.outputs['Z']), 1 / math.pi, 0.5)
etx = Ee.node('ShaderNodeTexImage', Vector=Ee.node('ShaderNodeCombineXYZ', X=eu, Y=ev).outputs[0]); etx.image = img('earth_8k.jpg'); etx.interpolation = 'Cubic'
Ee.link(Ee.node('ShaderNodeHueSaturation', Color=etx.outputs['Color'], Saturation=1.15).outputs['Color'], epb.inputs['Base Color'])
epb.inputs['Roughness'].default_value = 0.85; epb.inputs['Specular IOR Level'].default_value = 0.0
earth.data.materials.append(me_)
_la, _lo = math.radians(24.0), math.radians(-62.0)   # a subtropical ocean under the booster (a generic view, not a flight path)
_d = V(math.cos(_la) * math.cos(_lo), math.cos(_la) * math.sin(_lo), math.sin(_la))
earth.rotation_mode = 'QUATERNION'; earth.rotation_quaternion = Quaternion((0, 0, 1), math.radians(30)) @ _d.rotation_difference(V(0, 0, 1))
cld = sphere(R_E + 5000, 512)                        # procedural clouds (illustrative weather, not real data)
mcl = bpy.data.materials.new('clouds'); K_ = NB(mcl.node_tree); kpb = K_.n['Principled BSDF']
ktc = K_.node('ShaderNodeTexCoord')
kno = K_.node('ShaderNodeTexNoise', Vector=ktc.outputs['Object'], Scale=1.4e-4, Detail=8.0, Roughness=0.62, Distortion=0.5)
kbig = K_.node('ShaderNodeTexNoise', Vector=ktc.outputs['Object'], Scale=1.1e-5, Detail=4.0)
kal = K_.math('MULTIPLY', K_.rng(kno.outputs['Fac'], 0.47, 0.66), K_.rng(kbig.outputs['Fac'], 0.42, 0.6))
kpb.inputs['Base Color'].default_value = (0.92, 0.92, 0.94, 1); kpb.inputs['Roughness'].default_value = 1.0; kpb.inputs['Specular IOR Level'].default_value = 0.0
K_.link(kal, kpb.inputs['Alpha']); K_.link(K_.node('ShaderNodeBump', Strength=0.5, Height=kno.outputs['Fac']).outputs['Normal'], kpb.inputs['Normal'])
cld.data.materials.append(mcl); cld.visible_shadow = False
atm = sphere(R_E + 55000, 256)                       # the thin glowing limb (seen, doesn't light)
ma = bpy.data.materials.new('atm'); A_ = NB(ma.node_tree); A_.n.clear()
alw = A_.node('ShaderNodeLayerWeight', Blend=0.5)
ageo = A_.node('ShaderNodeNewGeometry'); adot = A_.node('ShaderNodeVectorMath', Vector=ageo.outputs['Normal']); adot.operation = 'DOT_PRODUCT'; adot.inputs[1].default_value = tuple(sun_dir(SUN_EL_A))
aday = A_.rng(adot.outputs['Value'], -0.25, 0.4, 0.15, 1.0)
afac = A_.math('MULTIPLY', A_.math('MULTIPLY', A_.math('POWER', alw.outputs['Facing'], 7.0), aday), A_.node('ShaderNodeLightPath').outputs['Is Camera Ray'])
acol = A_.node('ShaderNodeValToRGB', Fac=aday); acol.color_ramp.elements[0].color = (1.0, 0.45, 0.2, 1); acol.color_ramp.elements[1].color = (0.35, 0.62, 1.0, 1)
aem = A_.node('ShaderNodeEmission', Color=acol.outputs['Color'], Strength=2.2)
amx = A_.node('ShaderNodeMixShader', Fac=afac); A_.link(A_.node('ShaderNodeBsdfTransparent').outputs['BSDF'], amx.inputs[1]); A_.link(aem.outputs['Emission'], amx.inputs[2])
A_.link(amx.outputs['Shader'], A_.n.new('ShaderNodeOutputMaterial').inputs['Surface']); atm.data.materials.append(ma); no_light(atm)
def alt_at(t): return math.exp(lerp(math.log(ALT0), math.log(ALT1), 0.55 * seg(t, 0.0, CUT) + 0.45 * t / CUT))
for f in range(1, T(CUT) + 2):
    t = (f - 1) / FPS; a = alt_at(t)
    for ob in (earth, cld, atm): ob.location = (0, 0, -R_E - a); ob.keyframe_insert('location', frame=f)
    sky.altitude = a; nt.keyframe_insert(f'nodes["{sky.name}"].altitude', frame=f)
sky.altitude = 20.0; nt.keyframe_insert(f'nodes["{sky.name}"].altitude', frame=T(CUT) + 1)     # sea level after the cut
for ob in (earth, cld, atm): vis(ob, [(0, CUT)])
# speed streaks: thin faint lines rushing up past the booster (the fall)
mst, _ = emit_mat('streak', (1.0, 0.8, 0.6, 1), 0.5)
random.seed(5)
for i in range(60):
    t0 = random.uniform(2.0, CUT - 0.3); r_ = random.uniform(6, 30); th = random.uniform(0, 2 * math.pi)
    bpy.ops.mesh.primitive_cylinder_add(vertices=5, radius=0.025, depth=random.uniform(6, 14)); s_ = bpy.context.active_object; s_.data.materials.append(mst); no_light(s_)
    for tt, z in ((t0, -80), (t0 + 0.45, 120)):
        s_.location = (r_ * math.cos(th), r_ * math.sin(th), z); s_.keyframe_insert('location', frame=T(tt))
    vis(s_, [(t0, t0 + 0.45)])

# ---------- the volumetric cloud deck: seen below from 8.6 s, then a punch-through that hides the change of set ----------
bpy.ops.mesh.primitive_cube_add(size=1); deck = bpy.context.active_object; deck.name = 'clouddeck'; deck.scale = (2600, 2600, 260)
mcd = bpy.data.materials.new('clouddeck'); D_ = NB(mcd.node_tree); D_.n.clear()
dtc = D_.node('ShaderNodeTexCoord'); dsz = D_.node('ShaderNodeSeparateXYZ', Vector=dtc.outputs['Generated'])
dno = D_.node('ShaderNodeTexNoise', Scale=0.02, Detail=7.0, Roughness=0.62)
dmp = D_.node('ShaderNodeMapping', Vector=dtc.outputs['Object']); dmp.inputs['Scale'].default_value = (1, 1, 2.2); D_.link(dmp.outputs['Vector'], dno.inputs['Vector'])
dtop = D_.rng(dsz.outputs['Z'], 1.0, 0.55)                                   # billowy top, denser inside
dxy = D_.node('ShaderNodeVectorMath', Vector=D_.node('ShaderNodeCombineXYZ', X=D_.math('SUBTRACT', dsz.outputs['X'], 0.5), Y=D_.math('SUBTRACT', dsz.outputs['Y'], 0.5)).outputs[0]); dxy.operation = 'LENGTH'
dedge = D_.rng(dxy.outputs['Value'], 0.5, 0.3)              # fades out toward the deck's sides, so no box edge shows
dden = D_.math('MULTIPLY', dedge, D_.math('MULTIPLY', D_.rng(D_.math('ADD', dno.outputs['Fac'], D_.math('MULTIPLY', dtop, 0.25)), 0.55, 0.85, 0.0, 0.05), D_.rng(dsz.outputs['Z'], 0.0, 0.15)))
dvol = D_.node('ShaderNodeVolumePrincipled', Color=(1, 1, 1, 1), Density=dden, Anisotropy=0.5)
D_.link(dvol.outputs['Volume'], D_.n.new('ShaderNodeOutputMaterial').inputs['Volume']); deck.data.materials.append(mcd)
for tt, z in ((8.4, -900), (CUT - 0.4, -160), (CUT + 0.7, 600)):            # rises toward the camera and booster, then past them
    deck.location = (0, 0, z); deck.keyframe_insert('location', frame=T(tt))
vis(deck, [(8.4, CUT + 0.7)])

# ---------- set B: a generic drone ship at sea at sunset (the DB: heavier missions land on ships at sea) ----------
seaset = []
# the near sea: Blender's Ocean modifier (a JONSWAP wind-sea spectrum: real displaced waves, choppy crests, a foam layer),
# 1.6 km square round the ship, its waves fading flat toward the edge where it meets the far sea (a flat plane with ripples)
OC_HALF = 800.0
bpy.ops.mesh.primitive_plane_add(size=1); ocean = bpy.context.active_object; ocean.name = 'ocean'; seaset.append(ocean)
ocm = ocean.modifiers.new('ocean', 'OCEAN'); ocm.geometry_mode = 'GENERATE'; ocm.size = 1.0; ocm.spatial_size = 200; ocm.repeat_x = ocm.repeat_y = 8
ocm.resolution = int(os.environ.get('RK_OCRES', 14)); ocm.viewport_resolution = 4; ocm.spectrum = 'JONSWAP'; ocm.wind_velocity = 9.0; ocm.wave_alignment = 0.35
ocm.wave_direction = SUN_XY + math.radians(150); ocm.wave_scale = 1.1; ocm.choppiness = 1.15; ocm.use_normals = True
ocm.use_foam = True; ocm.foam_layer_name = 'foam'; ocm.foam_coverage = 0.25; ocm.random_seed = 7
ng = bpy.data.node_groups.new('ocean_fit', 'GeometryNodeTree')
ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
Q_ = NB(ng); gi = Q_.n.new('NodeGroupInput'); go = Q_.n.new('NodeGroupOutput')
qp = Q_.n.new('GeometryNodeInputPosition'); qs = Q_.node('ShaderNodeSeparateXYZ', Vector=qp.outputs['Position'])
qx = Q_.math('SUBTRACT', qs.outputs['X'], OC_HALF - 100.0); qy = Q_.math('SUBTRACT', qs.outputs['Y'], OC_HALF - 100.0)   # centre the patch on the ship
qr = Q_.math('SQRT', Q_.math('ADD', Q_.math('MULTIPLY', qx, qx), Q_.math('MULTIPLY', qy, qy)))
qf = Q_.rng(qr, 480.0, 760.0, 1.0, 0.0)
qsp = Q_.n.new('GeometryNodeSetPosition'); Q_.link(gi.outputs[0], qsp.inputs['Geometry'])
Q_.link(Q_.node('ShaderNodeCombineXYZ', X=qx, Y=qy, Z=Q_.math('MULTIPLY', qs.outputs['Z'], qf)).outputs[0], qsp.inputs['Position'])
Q_.link(qsp.outputs['Geometry'], go.inputs[0])
ocean.modifiers.new('fit', 'NODES').node_group = ng
ocean.location.z = -3.2                                                                  # the deck stands about 3 m above the water
# the far sea: a flat plane (with a square hole where the ocean patch is) and the old ripple bump
bm_ = bmesh.new(); H_ = OC_HALF - 10.0; F_ = 40000.0
for x0, y0, x1, y1 in ((-F_, -F_, F_, -H_), (-F_, H_, F_, F_), (-F_, -H_, -H_, H_), (H_, -H_, F_, H_)):
    vs_ = [bm_.verts.new((x0, y0, 0)), bm_.verts.new((x1, y0, 0)), bm_.verts.new((x1, y1, 0)), bm_.verts.new((x0, y1, 0))]; bm_.faces.new(vs_)
me_far = bpy.data.meshes.new('farsea'); bm_.to_mesh(me_far); bm_.free()
sea = bpy.data.objects.new('farsea', me_far); sc.collection.objects.link(sea); sea.location.z = -3.22; seaset.append(sea)
def sea_material(name, near):
    m = bpy.data.materials.new(name); S_ = NB(m.node_tree); spb = S_.n['Principled BSDF']
    spb.inputs['Roughness'].default_value = 0.06; spb.inputs['Specular IOR Level'].default_value = 0.5; spb.inputs['IOR'].default_value = 1.333
    stc = S_.node('ShaderNodeTexCoord')
    w1 = S_.node('ShaderNodeTexNoise', Scale=0.06, Detail=6.0, Roughness=0.6); w1.noise_dimensions = '4D'
    wm1 = S_.node('ShaderNodeMapping', Vector=stc.outputs['Object']); wm1.inputs['Scale'].default_value = (1.0, 2.6, 1.0); S_.link(wm1.outputs['Vector'], w1.inputs['Vector'])
    w2 = S_.node('ShaderNodeTexNoise', Vector=stc.outputs['Object'], Scale=0.35 if not near else 1.6, Detail=5.0); w2.noise_dimensions = '4D'
    ws = [w1.inputs['W'], w2.inputs['W']]
    sh = S_.math('MULTIPLY_ADD', w2.outputs['Fac'], 0.5, w1.outputs['Fac']) if not near else w2.outputs['Fac']
    S_.link(S_.node('ShaderNodeBump', Strength=1.0 if not near else 0.25, Distance=1.2 if not near else 0.15, Height=sh).outputs['Normal'], spb.inputs['Normal'])
    water = (0.004, 0.018, 0.026, 1)
    if not near:
        spb.inputs['Base Color'].default_value = water; return m, ws, None
    # foam: the ocean's whitecap layer (broken up), plus a band of churned water round the hull that the landing burn spreads out
    fat = S_.node('ShaderNodeAttribute'); fat.attribute_type = 'GEOMETRY'; fat.attribute_name = 'foam'
    fbr = S_.node('ShaderNodeTexNoise', Vector=stc.outputs['Object'], Scale=0.45, Detail=8.0, Roughness=0.7)
    fcap = S_.math('MULTIPLY', S_.rng(fat.outputs['Fac'], 0.25, 0.9), S_.rng(fbr.outputs['Fac'], 0.42, 0.62))
    sx_ = S_.node('ShaderNodeSeparateXYZ', Vector=stc.outputs['Object']); ca, sa = math.cos(math.radians(35)), math.sin(math.radians(35))
    hu = S_.math('SUBTRACT', S_.math('ABSOLUTE', S_.math('MULTIPLY_ADD', sx_.outputs['X'], ca, S_.math('MULTIPLY', sx_.outputs['Y'], sa))), 25.6)
    hv = S_.math('SUBTRACT', S_.math('ABSOLUTE', S_.math('MULTIPLY_ADD', sx_.outputs['X'], -sa, S_.math('MULTIPLY', sx_.outputs['Y'], ca))), 45.6)
    hd = S_.math('SQRT', S_.math('ADD', S_.math('POWER', S_.math('MAXIMUM', hu, 0.0), 2.0), S_.math('POWER', S_.math('MAXIMUM', hv, 0.0), 2.0)))
    HW = S_.value(5.0); HK = S_.value(0.55)
    fhull = S_.math('MULTIPLY', S_.math('MULTIPLY', S_.math('SUBTRACT', 1.0, S_.math('DIVIDE', hd, HW), True), S_.rng(fbr.outputs['Fac'], 0.35, 0.6)), HK)
    foam = S_.math('MAXIMUM', fcap, fhull, True)
    fmx = S_.n.new('ShaderNodeMix'); fmx.data_type = 'RGBA'; S_.link(foam, fmx.inputs['Factor']); fmx.inputs['A'].default_value = water; fmx.inputs['B'].default_value = (0.75, 0.78, 0.8, 1)
    S_.link(fmx.outputs['Result'], spb.inputs['Base Color'])
    frg = S_.n.new('ShaderNodeMix'); frg.data_type = 'FLOAT'; S_.link(foam, frg.inputs['Factor']); frg.inputs['A'].default_value = 0.05; frg.inputs['B'].default_value = 0.7
    S_.link(frg.outputs['Result'], spb.inputs['Roughness'])
    spb.inputs['Subsurface Weight'].default_value = 0.0
    return m, ws, (HW, HK)
msea, SEA_W, _ = sea_material('farsea', False); sea.data.materials.append(msea)
mocean, OC_W, (HULL_W, HULL_K) = sea_material('ocean', True); ocean.data.materials.append(mocean)
for f in range(T(CUT) - 1, T(END) + 2):
    t = (f - 1) / FPS
    for k_, s_ in enumerate(SEA_W + OC_W): s_.default_value = t * (0.12 + 0.2 * (k_ % 2)); s_.keyframe_insert('default_value', frame=f)
    ocm.time = 40.0 + t; ocean.keyframe_insert('modifiers["ocean"].time', frame=f)
    HULL_W.default_value = 5.0 + 26.0 * seg(t, TD - 1.0, TD + 2.5); HULL_W.keyframe_insert('default_value', frame=f)        # the landing burn spreads churned water out from the hull
    HULL_K.default_value = 0.5 + 0.35 * seg(t, TD - 1.0, TD) * (1 - 0.6 * seg(t, TD + 1.0, TD + 8.0)); HULL_K.keyframe_insert('default_value', frame=f)
# the ship: a flat steel barge (about 90 x 50 m deck), low blast walls, two stern deckhouses. Generic: worn paint, rust, grime,
# plain safety markings (a worn ring, hazard stripes along the edges, tie-down points); no name, logo or company livery
SHIP = bpy.data.objects.new('ship', None); sc.collection.objects.link(SHIP); seaset.append(SHIP)
def worn_steel(name, paint, rust_amt=0.5, streaks=True, scale=1.0, top=None):
    """Painted steel with grime, rust (running down in streaks), scratches and chipped edges. Object coords are metres."""
    m = bpy.data.materials.new(name); R_ = NB(m.node_tree); rp = R_.n['Principled BSDF']
    tc_ = R_.node('ShaderNodeTexCoord'); p_ = tc_.outputs['Object']
    big = R_.node('ShaderNodeTexNoise', Vector=p_, Scale=0.18 * scale, Detail=8.0, Roughness=0.62)
    mid = R_.node('ShaderNodeTexNoise', Vector=p_, Scale=1.3 * scale, Detail=10.0, Roughness=0.66)
    rmap = R_.node('ShaderNodeMapping', Vector=p_); rmap.inputs['Scale'].default_value = (3.0, 3.0, 0.12) if streaks else (1, 1, 1)
    rst = R_.node('ShaderNodeTexNoise', Vector=rmap.outputs['Vector'], Scale=0.9 * scale, Detail=9.0, Roughness=0.7)
    bev = R_.node('ShaderNodeBevel', Radius=0.05); bev.samples = 4
    gn = R_.node('ShaderNodeNewGeometry')
    edg = R_.node('ShaderNodeVectorMath', Vector=bev.outputs['Normal']); edg.operation = 'DOT_PRODUCT'; R_.link(gn.outputs['Normal'], edg.inputs[1])
    edge = R_.math('MULTIPLY', R_.rng(edg.outputs['Value'], 0.995, 0.93), R_.rng(mid.outputs['Fac'], 0.4, 0.6))     # chipped paint on the edges
    rust = R_.math('MULTIPLY', R_.rng(rst.outputs['Fac'], 0.52, 0.7), R_.rng(big.outputs['Fac'], 0.35, 0.6, 0.3, 1.0 * rust_amt * 2))
    if top is not None:                                  # rust runs down from the top edge (scuppers, fittings) and fades out below
        zs = R_.node('ShaderNodeSeparateXYZ', Vector=p_)
        rust = R_.math('MULTIPLY', rust, R_.rng(R_.math('ADD', zs.outputs['Z'], R_.math('MULTIPLY', rst.outputs['Fac'], 2.0)), top - 3.5, top + 0.5, 0.15, 1.0))
    grime = R_.rng(big.outputs['Fac'], 0.3, 0.7, 0.55, 1.0)
    pc = R_.n.new('ShaderNodeMix'); pc.data_type = 'RGBA'; pc.blend_type = 'MULTIPLY'; pc.inputs['Factor'].default_value = 1.0
    pc.inputs['A'].default_value = paint; R_.link(R_.node('ShaderNodeCombineXYZ', X=grime, Y=grime, Z=grime).outputs[0], pc.inputs['B'])
    rc = R_.node('ShaderNodeValToRGB', Fac=mid.outputs['Fac']); rc.color_ramp.elements[0].color = (0.07, 0.03, 0.014, 1); rc.color_ramp.elements[1].color = (0.2, 0.085, 0.035, 1)
    c1 = R_.n.new('ShaderNodeMix'); c1.data_type = 'RGBA'; R_.link(R_.math('MINIMUM', rust, 1.0), c1.inputs['Factor']); R_.link(pc.outputs['Result'], c1.inputs['A']); R_.link(rc.outputs['Color'], c1.inputs['B'])
    c2 = R_.n.new('ShaderNodeMix'); c2.data_type = 'RGBA'; R_.link(edge, c2.inputs['Factor']); R_.link(c1.outputs['Result'], c2.inputs['A']); c2.inputs['B'].default_value = (0.42, 0.41, 0.4, 1)
    R_.link(c2.outputs['Result'], rp.inputs['Base Color'])
    R_.link(R_.math('MINIMUM', R_.math('ADD', R_.math('MULTIPLY', rust, 0.5), R_.rng(mid.outputs['Fac'], 0.3, 0.7, 0.45, 0.7)), 0.95), rp.inputs['Roughness'])
    R_.link(R_.math('MULTIPLY', edge, 0.9), rp.inputs['Metallic'])
    R_.link(R_.node('ShaderNodeBump', Strength=0.35, Distance=0.01, Height=R_.math('ADD', R_.math('MULTIPLY', rust, 0.6), R_.math('MULTIPLY', mid.outputs['Fac'], 0.2))).outputs['Normal'], bev.inputs['Normal'])
    R_.link(bev.outputs['Normal'], rp.inputs['Normal'])
    return m
# the deck: steel plates, dark grey non-slip paint; scorch in the middle; a worn white ring; hazard stripes; tie-down points; oil stains
mdeck = bpy.data.materials.new('deck'); G_ = NB(mdeck.node_tree); gpb_ = G_.n['Principled BSDF']
gtc = G_.node('ShaderNodeTexCoord'); gp = gtc.outputs['Object']; gsx = G_.node('ShaderNodeSeparateXYZ', Vector=gp)      # metres (the mesh is in metres)
grr = G_.math('SQRT', G_.math('ADD', G_.math('MULTIPLY', gsx.outputs['X'], gsx.outputs['X']), G_.math('MULTIPLY', gsx.outputs['Y'], gsx.outputs['Y'])))
gno = G_.node('ShaderNodeTexNoise', Vector=gp, Scale=0.09, Detail=10.0, Roughness=0.65)
gmid = G_.node('ShaderNodeTexNoise', Vector=gp, Scale=0.8, Detail=10.0, Roughness=0.7)
gfine = G_.node('ShaderNodeTexNoise', Vector=gp, Scale=9.0, Detail=6.0)
gplate = G_.node('ShaderNodeTexBrick', Vector=gp, Scale=0.16, **{'Mortar Size': 0.012, 'Mortar Smooth': 0.2}); gplate.offset = 0.5; gplate.squash = 0.5
gang = G_.math('ARCTAN2', gsx.outputs['Y'], gsx.outputs['X'])
gray = G_.node('ShaderNodeTexNoise', Vector=G_.node('ShaderNodeCombineXYZ', X=G_.math('MULTIPLY', gang, 9.0), Y=G_.math('MULTIPLY', grr, 0.08)).outputs[0], Scale=1.0, Detail=6.0)   # radial burn rays
gsc = G_.math('MULTIPLY', G_.rng(G_.math('ADD', grr, G_.math('MULTIPLY', gray.outputs['Fac'], 9.0)), 22.0, 6.0), G_.rng(gno.outputs['Fac'], 0.3, 0.55, 0.7, 1.0), True)
gring = G_.math('MULTIPLY', G_.rng(G_.math('ABSOLUTE', G_.math('SUBTRACT', grr, 17.0)), 0.75, 0.45), G_.rng(gmid.outputs['Fac'], 0.32, 0.55, 0.15, 0.85))
gax = G_.math('ABSOLUTE', gsx.outputs['X'])
gstripe = G_.math('MULTIPLY', G_.math('MULTIPLY', G_.rng(gax, 21.2, 21.3), G_.rng(gax, 22.7, 22.6)), G_.rng(gmid.outputs['Fac'], 0.3, 0.5, 0.2, 0.9))
gdiag = G_.math('GREATER_THAN', G_.math('FRACT', G_.math('MULTIPLY', G_.math('ADD', gsx.outputs['Y'], gax), 0.45)), 0.5)
gtx = G_.math('SUBTRACT', G_.math('FRACT', G_.math('MULTIPLY', gsx.outputs['X'], 0.2)), 0.5); gty = G_.math('SUBTRACT', G_.math('FRACT', G_.math('MULTIPLY', gsx.outputs['Y'], 0.2)), 0.5)
gtie = G_.math('LESS_THAN', G_.math('SQRT', G_.math('ADD', G_.math('MULTIPLY', gtx, gtx), G_.math('MULTIPLY', gty, gty))), 0.035)   # tie-down points every 5 m
goil = G_.math('MULTIPLY', G_.rng(G_.node('ShaderNodeTexNoise', Vector=gp, Scale=0.25, Detail=4.0).outputs['Fac'], 0.62, 0.68), 0.8)
grust = G_.math('MULTIPLY', G_.rng(gplate.outputs['Fac'], 0.6, 1.0), G_.rng(gmid.outputs['Fac'], 0.35, 0.6, 0.2, 1.0))     # rust along the plate seams
gbase = G_.node('ShaderNodeValToRGB', Fac=G_.math('MULTIPLY_ADD', gfine.outputs['Fac'], 0.3, G_.math('MULTIPLY', gno.outputs['Fac'], 0.7)))
gbase.color_ramp.elements[0].color = (0.05, 0.052, 0.055, 1); gbase.color_ramp.elements[1].color = (0.16, 0.16, 0.155, 1)
def gmix(fac, a, b):
    x = G_.n.new('ShaderNodeMix'); x.data_type = 'RGBA'; G_.link(fac, x.inputs['Factor']); G_.link(a, x.inputs['A'])
    if isinstance(b, bpy.types.NodeSocket): G_.link(b, x.inputs['B'])
    else: x.inputs['B'].default_value = b
    return x.outputs['Result']
hz = gmix(gdiag, G_.node('ShaderNodeCombineXYZ', X=0.55, Y=0.38, Z=0.02).outputs[0], (0.02, 0.02, 0.02, 1))
cc = gmix(grust, gbase.outputs['Color'], (0.2, 0.075, 0.025, 1))
cc = gmix(gstripe, cc, hz); cc = gmix(gring, cc, (0.6, 0.58, 0.53, 1)); cc = gmix(gtie, cc, (0.3, 0.29, 0.27, 1))
cc = gmix(goil, cc, (0.012, 0.011, 0.01, 1)); cc = gmix(gsc, cc, (0.01, 0.008, 0.007, 1))
G_.link(cc, gpb_.inputs['Base Color'])
grg = G_.math('MULTIPLY_ADD', goil, -0.45, G_.math('ADD', G_.rng(gmid.outputs['Fac'], 0.3, 0.7, 0.5, 0.8), G_.math('MULTIPLY', grust, 0.15)))
G_.link(grg, gpb_.inputs['Roughness']); gpb_.inputs['Metallic'].default_value = 0.15
G_.link(G_.node('ShaderNodeBump', Strength=0.3, Distance=0.01, Height=G_.math('ADD', G_.math('MULTIPLY', gplate.outputs['Fac'], -1.0), G_.math('MULTIPLY', gfine.outputs['Fac'], 0.3))).outputs['Normal'], gpb_.inputs['Normal'])
m_hull = worn_steel('hull', (0.05, 0.065, 0.08, 1), 0.7, True, 0.6, top=3.0); m_wall = worn_steel('wall', (0.2, 0.2, 0.19, 1), 0.5, True, top=1.2)
m_house = worn_steel('house', (0.55, 0.53, 0.49, 1), 0.45, True, top=2.75); m_rail = worn_steel('rail', (0.5, 0.36, 0.05, 1), 0.4, False, 2.0)
part(cube, mdeck, (50, 90, 0.6), (0, 0, -0.3), parent=SHIP, size=1)
part(cube, m_hull, (50.5, 90.5, 6.0), (0, 0, -3.6), parent=SHIP, size=1)
for s in (-1, 1):
    part(cube, m_wall, (1.2, 80, 2.4), (s * 24.2, -2, 1.2), parent=SHIP, size=1)                         # blast walls along the sides
    part(cube, m_house, (9, 7, 5.5), (s * 16, -41, 2.75), parent=SHIP, size=1)                            # stern deckhouses
    part(cube, m_wall, (10, 8, 0.4), (s * 16, -41, 5.7), parent=SHIP, size=1)
    part(cyl, m_steel, (0.15, 0.15, 4.0), (s * 14, -39, 7.5), parent=SHIP, vertices=10)                   # masts
    for k in range(3):                                                                                     # deckhouse windows (dark glass) and a door
        part(cube, m_dark, (0.1, 1.4, 0.9), (s * 16 - s * 4.55, -43 + k * 2.2, 3.6), parent=SHIP, size=1)
    part(cube, m_dark, (1.1, 0.1, 2.1), (s * 14, -37.45, 1.05), parent=SHIP, size=1)
    for k in range(13):                                                                                    # railing posts and rails on the walls
        part(cyl, m_rail, (0.04, 0.04, 0.5), (s * 24.2, -41 + k * 6.5, 2.65), parent=SHIP, vertices=8)
    part(cyl, m_rail, (0.035, 0.035, 39.0), (s * 24.2, -2, 2.9), (math.radians(90), 0, 0), parent=SHIP, vertices=8)
    for k in range(6):                                                                                     # bollards and a pipe run inside the walls
        part(cyl, m_wall, (0.35, 0.35, 0.45), (s * 22.6, -36 + k * 13, 0.22), parent=SHIP, vertices=20)
    part(cyl, m_hull, (0.22, 0.22, 38.0), (s * 23.1, -2, 0.3), (math.radians(90), 0, 0), parent=SHIP, vertices=16)
for k, (x_, y_) in enumerate(((-6, 30), (7, 33), (-9, -28), (10, -25))):                                  # flush hatch covers
    part(cube, m_wall, (2.4, 2.4, 0.08), (x_, y_, 0.03), parent=SHIP, size=1)
mlt, lte = emit_mat('shiplight', (1.0, 0.55, 0.22, 1), 40.0)
for k in range(12):
    for s in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12, segments=10, ring_count=5, location=(s * 23.6, -40 + k * 7, 2.5)); lo_ = bpy.context.active_object
        lo_.parent = SHIP; lo_.data.materials.append(mlt); no_light(lo_)
SHIP.rotation_euler = (0, 0, math.radians(35))                                                             # its long axis across the sunset
for ob in seaset + list(SHIP.children): vis(ob, [(CUT, END + 1)])
for f in range(T(CUT), T(END) + 2):                                                                        # a slow swell
    t = (f - 1) / FPS; SHIP.location = (0, 0, 0.18 * math.sin(t * 0.9)); SHIP.rotation_euler = (math.radians(0.5 * math.sin(t * 0.7)), math.radians(0.4 * math.sin(t * 0.55 + 1)), math.radians(35))
    SHIP.keyframe_insert('location', frame=f); SHIP.keyframe_insert('rotation_euler', frame=f)

# the booster's path: fixed at the origin high up (the Earth moves); at sea it descends onto the deck and rides the swell
Z_B0 = 380.0
def booster_pos(t):
    if t < CUT: return V(0, 0, 0)
    if t < TD: return V(0, 0, Z_B0 * (1 - (t - CUT) / (TD - CUT)) ** 2.1 + 0.18 * math.sin(t * 0.9) + 0.05)
    return V(0, 0, 0.18 * math.sin(t * 0.9) + 0.05)
def booster_rot(t):
    wob = (1 - seg(t, 8.0, TD - 0.6))
    return (math.radians(5.0 * (1 - seg(t, 0, CUT)) + 1.2 * math.sin(t * 0.8) * wob), math.radians(1.5 * math.sin(t * 0.6) * wob), 0.15 * seg(t, 0, CUT))
for f in range(1, T(END) + 2):
    t = (f - 1) / FPS; booster.location = booster_pos(t); booster.rotation_euler = booster_rot(t)
    booster.keyframe_insert('location', frame=f); booster.keyframe_insert('rotation_euler', frame=f)

# ---------- steam and spray at touchdown: a billowing volume lit by the engines and the sunset ----------
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=1, depth=1); sm_ = bpy.context.active_object; sm_.name = 'steam'
msm = bpy.data.materials.new('steam'); M_ = NB(msm.node_tree); M_.n.clear()
mtc = M_.node('ShaderNodeTexCoord'); mgs = M_.node('ShaderNodeSeparateXYZ', Vector=mtc.outputs['Object'])
mno = M_.node('ShaderNodeTexNoise', Scale=2.2, Detail=7.0, Roughness=0.62); mno.noise_dimensions = '4D'
mmp = M_.node('ShaderNodeMapping', Vector=mtc.outputs['Object']); M_.link(mmp.outputs['Vector'], mno.inputs['Vector']); SM_W = mno.inputs['W']
mlen = M_.node('ShaderNodeVectorMath', Vector=M_.node('ShaderNodeCombineXYZ', X=mgs.outputs['X'], Y=mgs.outputs['Y']).outputs[0]); mlen.operation = 'LENGTH'
mfr = M_.rng(mlen.outputs['Value'], 1.0, 0.25); mfz = M_.rng(mgs.outputs['Z'], 0.5, -0.35)
mden = M_.rng(mno.outputs['Fac'], 0.4, 0.72)
SMOKE_AMT = M_.value(0.0); SMOKE_EM = M_.value(0.0)
mdd = M_.math('MULTIPLY', M_.math('MULTIPLY', M_.math('MULTIPLY', mfr, mfz), mden), SMOKE_AMT)
mvol = M_.node('ShaderNodeVolumePrincipled', Color=(0.92, 0.88, 0.84, 1), Density=mdd, Anisotropy=0.45,
               **{'Emission Color': (1.0, 0.45, 0.15, 1), 'Emission Strength': M_.math('MULTIPLY', M_.math('MULTIPLY', mdd, mfz), SMOKE_EM)})
M_.link(mvol.outputs['Volume'], M_.n.new('ShaderNodeOutputMaterial').inputs['Volume']); sm_.data.materials.append(msm)
SM0 = TD - 1.1
for f in range(T(SM0), T(END) + 2):
    t = (f - 1) / FPS; u = seg(t, SM0, TD + 2.2); v = seg(t, TD, END)
    r = lerp(5, 26, u) + 10 * v; h = lerp(4, 18, u) + 10 * v
    sm_.scale = (r, r, h); sm_.location = (2.0 * v, -3.0 * v, h / 2 - 0.4); sm_.keyframe_insert('scale', frame=f); sm_.keyframe_insert('location', frame=f)
    SM_W.default_value = t * 0.35; SM_W.keyframe_insert('default_value', frame=f)
    mmp.inputs['Location'].default_value = (0.0, 0.0, -0.9 * t); mmp.inputs['Location'].keyframe_insert('default_value', frame=f)
    SMOKE_AMT.default_value = 0.6 * seg(t, SM0, TD - 0.2) * (1 - 0.7 * seg(t, TD + 2.0, END)); SMOKE_AMT.keyframe_insert('default_value', frame=f)
    SMOKE_EM.default_value = 14.0 * burn(t); SMOKE_EM.keyframe_insert('default_value', frame=f)
vis(sm_, [(SM0, END + 1)])

# ---------- the upper stage over the golden sky: a glowing reentry streak (generic; none has landed on a pad and flown again) ----------
mus = bpy.data.materials.new('us'); U_ = NB(mus.node_tree); U_.n.clear()
ugc = U_.node('ShaderNodeTexCoord'); usp = U_.node('ShaderNodeSeparateXYZ', Vector=ugc.outputs['Generated'])
ulw = U_.node('ShaderNodeLayerWeight', Blend=0.4)
US_AMT = U_.value(0.0)
uf = U_.math('MULTIPLY', U_.math('MULTIPLY', U_.math('POWER', U_.math('SUBTRACT', 1.0, ulw.outputs['Facing']), 1.5), U_.math('POWER', usp.outputs['Z'], 2.5)), US_AMT)
ucol = U_.node('ShaderNodeValToRGB', Fac=usp.outputs['Z']); ucol.color_ramp.elements[0].color = (1.0, 0.22, 0.05, 1); ucol.color_ramp.elements[1].color = (1.0, 0.55, 0.22, 1)
uem = U_.node('ShaderNodeEmission', Color=ucol.outputs['Color'], Strength=uf)
uad = U_.node('ShaderNodeAddShader'); U_.link(U_.node('ShaderNodeBsdfTransparent').outputs['BSDF'], uad.inputs[0]); U_.link(uem.outputs['Emission'], uad.inputs[1])
U_.link(uad.outputs['Shader'], U_.n.new('ShaderNodeOutputMaterial').inputs['Surface'])
us = bpy.data.objects.new('upper', None); sc.collection.objects.link(us)
bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=320, radius2=40, depth=7000, end_fill_type='NOTHING'); trail = bpy.context.active_object; trail.parent = us
trail.location = (0, 0, -3500); trail.data.materials.append(mus); no_light(trail)
bpy.ops.mesh.primitive_uv_sphere_add(radius=60, segments=24, ring_count=12); head = bpy.context.active_object; head.parent = us
mhd, hde = emit_mat('ushead', (1.0, 0.6, 0.3, 1), 0.0); head.data.materials.append(mhd); no_light(head)
_s = sun_dir(0)
US_A = V(_s.x, _s.y, 0) * 14000 + V(-_s.y, _s.x, 0) * 9000 + V(0, 0, 5200)       # far overhead, crossing the golden sky toward the sun (illustrative)
US_B = V(_s.x, _s.y, 0) * 15000 + V(-_s.y, _s.x, 0) * -2500 + V(0, 0, 3000)
us.rotation_mode = 'QUATERNION'; us.rotation_quaternion = (US_B - US_A).normalized().to_track_quat('Z', 'Y')
for f in range(T(US_T0), T(END) + 2):
    t = (f - 1) / FPS; u = (t - US_T0) / (END - US_T0)
    us.location = lerp(US_A, US_B, u); us.keyframe_insert('location', frame=f)
    US_AMT.default_value = 16.0 * seg(t, US_T0, US_T0 + 1.2); US_AMT.keyframe_insert('default_value', frame=f)
    hde.inputs['Strength'].default_value = 70.0 * seg(t, US_T0, US_T0 + 1.2); hde.inputs['Strength'].keyframe_insert('default_value', frame=f)
for ob in (trail, head): vis(ob, [(US_T0, END + 1)])

# ---------- the camera: one continuous move, close to the hardware in A2 and C ----------
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.clip_start = 0.1; cam.data.clip_end = 2.0e7
look = bpy.data.objects.new('look', None); sc.collection.objects.link(look)
trk = cam.constraints.new('TRACK_TO'); trk.target = look; trk.track_axis = 'TRACK_NEGATIVE_Z'; trk.up_axis = 'UP_Y'
SA = math.degrees(SUN_XY)                              # about 118: the sun's bearing
def polar(adeg, r, z): a = math.radians(adeg); return V(math.cos(a) * r, math.sin(a) * r, z)
def cam_at(t):
    bp = booster_pos(t)
    if t < 4.0:                                        # A1. the hook: wide, the booster backlit against the limb with the sun low beside it
        u = seg(t, 0, 4.0)
        return polar(SA + 180 + lerp(-14, -4, u), lerp(70, 58, u), lerp(20, 24, u)), V(0, 0, lerp(23, 24, u))
    if t < 7.4:                                        # A2. close: slide down the sooted body to the glowing engines
        u = seg(t, 4.0, 7.4)
        c = polar(SA + lerp(65, 15, u), lerp(14, 16, u), lerp(38, 5, u))      # swings round so the low sun side-lights the soot
        return c, V(0, 0, lerp(33, -1.5, u))
    if t < CUT:                                        # A3. under the engines: the relight blooms toward the camera, the cloud deck below
        u = seg(t, 7.4, CUT)
        c = polar(SA + 15 + 30 * u, lerp(26, 46, u), lerp(8, -6, u))
        return c, V(0, 0, lerp(2, -14, u))
    if t < TD + 0.4:                                   # B. at sea: low over the water toward the sunset, the booster comes down onto the ship
        u = seg(t, CUT, TD)
        c = polar(SA + 180 + lerp(-10, -4, u), lerp(140, 100, u), lerp(30, 14, u))
        return c, V(0, 0, lerp(bp.z * 0.7, bp.z, u) + lerp(0, 16, u))
    if t < 17.6:                                       # C. close on the deck: legs, scorched steel, cooling bells, steam drifting through the sun
        u = seg(t, TD + 0.4, 17.6)
        return polar(SA + 180 + lerp(-4, -150, u), lerp(120, 44, seg(t, TD + 0.4, 15.6)), lerp(14, 8.0, u)), V(0, 0, lerp(16, 12, u))
    c0, l0 = cam_at(17.599)                            # D. the crane up the body to the golden sky and the streak
    u = seg(t, 17.6, END)
    c = polar(SA + 180 + lerp(-150, -165, u), lerp(44, 50, u), lerp(c0.z, 58, u))
    l = lerp(l0, US_A * 0.5 + US_B * 0.5, seg(t, 18.4, 22.0))
    return c, l
for f in range(1, T(END) + 2):
    t = (f - 1) / FPS; c, l = cam_at(t)
    cam.location = c; cam.keyframe_insert('location', frame=f); look.location = l; look.keyframe_insert('location', frame=f)
for t_, v_ in ((0, 26), (4.0, 26), (4.6, 22), (7.4, 22), (8.0, 24), (CUT, 24), (CUT + 0.05, 55), (11.9, 48), (TD, 32), (TD + 0.5, 32), (15.6, 24), (17.6, 24), (22.0, 30), (END, 30)):
    cam.data.lens = v_; cam.data.keyframe_insert('lens', frame=T(t_))
for t_, v_ in ((0, 0.2), (CUT - 0.8, 0.2), (CUT, 0.45), (CUT + 0.5, 0.2), (END, 0.2)):
    sc.render.motion_blur_shutter = v_; sc.keyframe_insert('render.motion_blur_shutter', frame=T(t_))
for t_, v_ in ((0, -0.6), (CUT, -0.6), (CUT + 0.5, -0.9), (END, -0.9)):
    sc.view_settings.exposure = v_; sc.view_settings.keyframe_insert('exposure', frame=T(t_))
# a warm rim light from the sun's side on the deck shots (reads on the booster's edge)
rim = bpy.data.objects.new('rim', bpy.data.lights.new('rim', 'AREA')); sc.collection.objects.link(rim)
rim.data.size = 12; rim.data.color = (1.0, 0.6, 0.3); rim.location = polar(SA, 60, 12); rim.rotation_euler = (V(0, 0, 14) - rim.location).to_track_quat('-Z', 'Y').to_euler()
for t_, e_ in ((CUT, 0.0), (TD, 0.0), (TD + 0.6, 90000.0), (END, 90000.0)):
    rim.data.energy = e_; rim.data.keyframe_insert('energy', frame=T(t_))

# a warm key from the camera's side on the deck shots, so the booster isn't only a silhouette
key = bpy.data.objects.new('key', bpy.data.lights.new('key', 'AREA')); sc.collection.objects.link(key)
key.data.size = 10; key.data.color = (1.0, 0.68, 0.42); key.location = polar(SA + 180 - 110, 45, 18); key.rotation_euler = (V(0, 0, 16) - key.location).to_track_quat('-Z', 'Y').to_euler()
for t_, e_ in ((CUT, 0.0), (TD, 0.0), (TD + 0.8, 140000.0), (END, 140000.0)):
    key.data.energy = e_; key.data.keyframe_insert('energy', frame=T(t_))
if os.environ.get('RK_EXEC'): exec(open(os.environ['RK_EXEC']).read())
if '--preview' in args:
    sc.render.resolution_percentage = 25; sc.cycles.samples = 4; sc.cycles.use_denoising = False; sc.render.use_motion_blur = False
sc.render.use_overwrite = False
sc.render.filepath = os.path.join(OUTD, 'f')
if '--at' in args:
    for t in [float(x) for x in opt('--at', '').split(',')]:
        sc.frame_set(T(t)); sc.render.filepath = os.path.join(OUTD, f'still_{t:05.2f}s.png'); bpy.ops.render.render(write_still=True)
else:
    sc.frame_start = opt('--start', sc.frame_start); sc.frame_end = opt('--end', sc.frame_end); sc.frame_step = opt('--step', 1)
    bpy.ops.render.render(animation=True)
