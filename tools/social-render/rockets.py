# "What if" 3D Reel: reusable rockets (v1). A Blender (bpy) scene rendered headless with Cycles on CPU.
# One continuous story: a generic booster falls engines-first high above Earth -> relights its engines -> punches through
# the clouds -> legs swing out -> touchdown in smoke on a generic pad -> the camera rises to the dusk sky, where a glowing
# upper stage streaks overhead (it has never landed and flown again). Beats, lines and sources: docs/social/reels/rockets-v1.md.
# Assets: Earth = NASA SVS 3615 Blue Marble, 8k (earth_8k.jpg, public domain). Everything else is procedural.
# The booster, pad and upper stage are GENERIC shapes, not any real vehicle, company livery or landing site. "Animation · not to scale".
# Usage: python3 tools/social-render/rockets.py <tex dir> <out frames dir> [--samples S] [--preview] [--start N --end M --step K]
#        [--at t1,t2,...]  (stills at these times in seconds)
import bpy, math, sys, os, random
from mathutils import Vector

args = sys.argv[1:]
TEX, OUTD = args[0], args[1]
def opt(k, d):
    return type(d)(args[args.index(k) + 1]) if k in args else d
SAMPLES = opt('--samples', 4)
FPS = 24
END = float(os.environ.get('RK_END', 28.8))           # the 3D scene; the goal card follows in assembly
T = lambda t: 1 + round(t * FPS)
V = lambda *a: Vector(a)
smooth = lambda x: (lambda u: u * u * (3 - 2 * u))(min(1.0, max(0.0, x)))
def seg(t, a, b): return smooth((t - a) / (b - a))
def lerp(a, b, u): return a + (b - a) * u

# beat times (seconds); kept in step with rockets.mjs LINES
CUT = 9.9            # inside the cloud: high-altitude set -> low set
TD = 13.0            # touchdown
RELIGHT = 7.6        # engines relight high up (on "relights")

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.max_bounces = 4
sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transmission_bounces = 2; sc.cycles.transparent_max_bounces = 8; sc.cycles.volume_bounces = 0
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.04; sc.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; sc.cycles.denoising_prefilter = 'FAST'
sc.cycles.volume_step_rate = 4.0; sc.cycles.volume_max_steps = 96
sc.render.use_persistent_data = True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, 100
sc.render.fps = FPS; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.3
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
def const_interp(ob):
    ad = ob.animation_data
    if not ad or not ad.action: return
    act = ad.action
    fcs = act.layers[0].strips[0].channelbags[0].fcurves if hasattr(act, 'layers') and act.layers else act.fcurves
    for fc in fcs:
        for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
def mat(name, col, metal=0.0, rough=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = col; b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough; return m

# ---------- sun and sky: a low golden sun; the physical sky thins out with altitude ----------
SUN_EL, SUN_AZ = math.radians(4.0), math.radians(-28.0)
SUN_EL_B = math.radians(0.7)                               # lower in the landing set: dusk
SUN_DIR = V(math.cos(SUN_EL) * math.sin(SUN_AZ), math.cos(SUN_EL) * math.cos(SUN_AZ), math.sin(SUN_EL))   # toward the sun (+Y is "ahead")
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 3.0; sun.data.angle = math.radians(0.8); sun.data.color = (1.0, 0.86, 0.7)
sun.rotation_euler = (-SUN_DIR).to_track_quat('-Z', 'Y').to_euler()
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; n = nt.nodes; L = nt.links; n.clear()
sky = n.new('ShaderNodeTexSky'); sky.sky_type = 'MULTIPLE_SCATTERING'; sky.sun_disc = True
sky.sun_elevation = SUN_EL; sky.sun_rotation = SUN_AZ; sky.air_density = 1.0; sky.aerosol_density = 1.6; sky.ozone_density = 1.0
sky.sun_intensity = 0.5
bg = n.new('ShaderNodeBackground'); L.new(sky.outputs['Color'], bg.inputs['Color'])
o = n.new('ShaderNodeOutputWorld'); L.new(bg.outputs['Background'], o.inputs['Surface'])
SKY_STR = bg.inputs['Strength']

# ---------- the generic booster (not a real design): body with soot, grid fins, a 7-engine base, four legs ----------
B_R, B_H = 1.85, 42.0
booster = bpy.data.objects.new('booster', None); sc.collection.objects.link(booster)
def part(op, m, scale, loc, rot=(0, 0, 0), parent=None, **kw):
    op(**kw); ob = bpy.context.active_object; ob.scale = scale; ob.location = loc; ob.rotation_euler = rot; ob.parent = parent or booster
    ob.data.materials.append(m); bpy.ops.object.shade_smooth(); return ob
cyl, cone, cube = bpy.ops.mesh.primitive_cylinder_add, bpy.ops.mesh.primitive_cone_add, bpy.ops.mesh.primitive_cube_add
# body paint: off-white, sooted toward the base, with vertical streaks (entry burns darken boosters; stylised)
mb = bpy.data.materials.new('body'); mb.use_nodes = True; bn = mb.node_tree.nodes; bl = mb.node_tree.links; pb = bn['Principled BSDF']
tc = bn.new('ShaderNodeTexCoord'); sx = bn.new('ShaderNodeSeparateXYZ'); bl.new(tc.outputs['Object'], sx.inputs[0])
zr = bn.new('ShaderNodeMapRange'); zr.inputs['From Min'].default_value = 2.0; zr.inputs['From Max'].default_value = 34.0; bl.new(sx.outputs['Z'], zr.inputs['Value'])
streak = bn.new('ShaderNodeTexNoise'); streak.inputs['Scale'].default_value = 1.0; streak.inputs['Detail'].default_value = 8
smap = bn.new('ShaderNodeMapping'); smap.inputs['Scale'].default_value = (3.0, 3.0, 0.08); bl.new(tc.outputs['Object'], smap.inputs['Vector']); bl.new(smap.outputs['Vector'], streak.inputs['Vector'])
fine = bn.new('ShaderNodeTexNoise'); fine.inputs['Scale'].default_value = 6.0; fine.inputs['Detail'].default_value = 10; bl.new(tc.outputs['Object'], fine.inputs['Vector'])
sadd = bn.new('ShaderNodeMath'); sadd.operation = 'MULTIPLY_ADD'; bl.new(streak.outputs['Fac'], sadd.inputs[0]); sadd.inputs[1].default_value = 1.1; bl.new(zr.outputs['Result'], sadd.inputs[2])
sm = bn.new('ShaderNodeMapRange'); sm.inputs['From Min'].default_value = 0.85; sm.inputs['From Max'].default_value = 1.35; bl.new(sadd.outputs[0], sm.inputs['Value'])
sm2 = bn.new('ShaderNodeMath'); sm2.operation = 'MULTIPLY_ADD'; bl.new(fine.outputs['Fac'], sm2.inputs[0]); sm2.inputs[1].default_value = 0.25; bl.new(sm.outputs['Result'], sm2.inputs[2])
soot = bn.new('ShaderNodeMix'); soot.data_type = 'RGBA'; soot.clamp_factor = True
soot.inputs['A'].default_value = (0.06, 0.055, 0.05, 1); soot.inputs['B'].default_value = (0.78, 0.78, 0.76, 1); bl.new(sm2.outputs[0], soot.inputs['Factor'])
bl.new(soot.outputs['Result'], pb.inputs['Base Color']); pb.inputs['Roughness'].default_value = 0.55; pb.inputs['Metallic'].default_value = 0.1
pnl = bn.new('ShaderNodeTexBrick'); pnl.inputs['Scale'].default_value = 0.35; pnl.inputs['Mortar Size'].default_value = 0.006; pnl.inputs['Bias'].default_value = 0
bl.new(tc.outputs['Object'], pnl.inputs['Vector']); bmp = bn.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = 0.15; bl.new(pnl.outputs['Fac'], bmp.inputs['Height']); bl.new(bmp.outputs['Normal'], pb.inputs['Normal'])
m_dark = mat('darkmetal', (0.03, 0.03, 0.035, 1), 0.8, 0.35)
m_steel = mat('steel', (0.45, 0.44, 0.42, 1), 1.0, 0.3)
m_bell = mat('bell', (0.08, 0.06, 0.05, 1), 1.0, 0.45)
m_leg = mat('leg', (0.05, 0.05, 0.055, 1), 0.4, 0.5)
part(cyl, mb, (B_R, B_R, B_H / 2), (0, 0, 2.2 + B_H / 2), vertices=96)
part(cyl, m_dark, (B_R * 1.005, B_R * 1.005, 1.6), (0, 0, 2.2 + B_H - 1.2), vertices=96)          # dark interstage band at the top
part(cyl, m_dark, (B_R * 1.01, B_R * 1.01, 0.9), (0, 0, 2.2 + 0.9), vertices=96)                    # engine skirt
part(cyl, m_steel, (B_R * 0.98, B_R * 0.98, 0.05), (0, 0, 2.2 + B_H + 0.05), vertices=96)          # top ring
BELLS = [(0, 0)] + [(1.15 * math.cos(k * math.pi / 3), 1.15 * math.sin(k * math.pi / 3)) for k in range(6)]
for x, y in BELLS:
    part(cone, m_bell, (1, 1, 1), (x, y, 1.35), vertices=32, radius1=0.5, radius2=0.2, depth=1.7)
    part(cyl, m_steel, (0.22, 0.22, 0.2), (x, y, 2.3), vertices=16)
# grid fins: four lattice paddles near the top (a brick pattern cut out with alpha)
mg = bpy.data.materials.new('gridfin'); mg.use_nodes = True; gn = mg.node_tree.nodes; gl = mg.node_tree.links; gpb = gn['Principled BSDF']
gpb.inputs['Base Color'].default_value = (0.12, 0.11, 0.1, 1); gpb.inputs['Metallic'].default_value = 0.9; gpb.inputs['Roughness'].default_value = 0.4
gbr = gn.new('ShaderNodeTexChecker'); gbr.inputs['Scale'].default_value = 9.0
gt = gn.new('ShaderNodeTexCoord'); gl.new(gt.outputs['Generated'], gbr.inputs['Vector'])
gw = gn.new('ShaderNodeTexWave'); gw.wave_type = 'BANDS'; gw.bands_direction = 'X'; gw.inputs['Scale'].default_value = 9.0; gl.new(gt.outputs['Generated'], gw.inputs['Vector'])
gw2 = gn.new('ShaderNodeTexWave'); gw2.wave_type = 'BANDS'; gw2.bands_direction = 'Y'; gw2.inputs['Scale'].default_value = 9.0; gl.new(gt.outputs['Generated'], gw2.inputs['Vector'])
gmx = gn.new('ShaderNodeMath'); gmx.operation = 'MAXIMUM'; gl.new(gw.outputs['Fac'], gmx.inputs[0]); gl.new(gw2.outputs['Fac'], gmx.inputs[1])
gth = gn.new('ShaderNodeMath'); gth.operation = 'GREATER_THAN'; gth.inputs[1].default_value = 0.8; gl.new(gmx.outputs[0], gth.inputs[0])
gl.new(gth.outputs[0], gpb.inputs['Alpha'])
for k in range(4):
    an = k * math.pi / 2 + math.pi / 4
    f = part(cube, mg, (1.5, 0.08, 1.2), (math.cos(an) * (B_R + 0.8), math.sin(an) * (B_R + 0.8), 2.2 + B_H - 3.2), (0, 0, an), size=1)
    part(cube, m_dark, (0.3, 0.3, 0.5), (math.cos(an) * (B_R + 0.05), math.sin(an) * (B_R + 0.05), 2.2 + B_H - 3.2), (0, 0, an), size=1)
# landing legs: hinged at the skirt, folded up along the body, swing out and down before touchdown
LEG_L = 8.2; HINGE_Z = 4.2
LEG_DEPLOY0, LEG_DEPLOY1 = 10.7, 11.9
legs = []
for k in range(4):
    an = k * math.pi / 2
    piv = bpy.data.objects.new(f'legpiv{k}', None); sc.collection.objects.link(piv); piv.parent = booster
    piv.location = (math.cos(an) * (B_R + 0.25), math.sin(an) * (B_R + 0.25), HINGE_Z); piv.rotation_mode = 'XYZ'
    leg = part(cube, m_leg, (0.42, 0.75, LEG_L / 2), (0, 0, LEG_L / 2), parent=piv, size=1)
    part(cube, m_steel, (0.5, 0.82, 0.08), (0, 0, LEG_L - 0.2), parent=piv, size=1)
    foot = part(cyl, m_steel, (0.9, 0.9, 0.12), (0, 0, LEG_L), (math.radians(90), 0, 0), parent=piv, vertices=24)
    # the pivot's local Z points up along the body when folded; rotate about the tangent so it swings outward and down
    piv.rotation_euler = (0, 0, an)
    legs.append((piv, an))
def leg_angle(t):                      # 0 folded (pointing up), 122 deg deployed (foot out and below the engines)
    return math.radians(122) * seg(t, LEG_DEPLOY0, LEG_DEPLOY1)
from mathutils import Matrix, Euler
for f in range(1, T(END) + 2):
    t = (f - 1) / FPS; a = leg_angle(t)
    for piv, an in legs:
        # rotate about the local tangent axis: first around Y (outward tilt), then turn to the leg's azimuth
        m_ = Matrix.Rotation(an, 4, 'Z') @ Matrix.Rotation(a, 4, 'Y')
        piv.rotation_euler = m_.to_euler('XYZ'); piv.keyframe_insert('rotation_euler', frame=f)

# ---------- engine plume: an additive glow cone (hot core, orange sheath) + a light that paints the booster ----------
def plume_mat(name, col, k):
    m = bpy.data.materials.new(name); m.use_nodes = True; nn = m.node_tree.nodes; ll = m.node_tree.links; nn.clear()
    gco = nn.new('ShaderNodeTexCoord'); sp = nn.new('ShaderNodeSeparateXYZ'); ll.new(gco.outputs['Generated'], sp.inputs[0])
    lw = nn.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
    fa = nn.new('ShaderNodeMath'); fa.operation = 'SUBTRACT'; fa.inputs[0].default_value = 1.0; ll.new(lw.outputs['Facing'], fa.inputs[1])
    fp = nn.new('ShaderNodeMath'); fp.operation = 'POWER'; fp.inputs[1].default_value = 1.6; ll.new(fa.outputs[0], fp.inputs[0])
    # along the cone: bright at the nozzle (z=1 in generated coords), fading to nothing at the tip
    al = nn.new('ShaderNodeMath'); al.operation = 'POWER'; al.inputs[1].default_value = 1.8; ll.new(sp.outputs['Z'], al.inputs[0])
    nz = nn.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 5.0; nz.inputs['Detail'].default_value = 4; ll.new(gco.outputs['Generated'], nz.inputs['Vector'])
    nr = nn.new('ShaderNodeMapRange'); nr.inputs['To Min'].default_value = 0.55; nr.inputs['To Max'].default_value = 1.35; ll.new(nz.outputs['Fac'], nr.inputs['Value'])
    m1 = nn.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; ll.new(fp.outputs[0], m1.inputs[0]); ll.new(al.outputs[0], m1.inputs[1])
    m2 = nn.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; ll.new(m1.outputs[0], m2.inputs[0]); ll.new(nr.outputs['Result'], m2.inputs[1])
    kk = nn.new('ShaderNodeValue'); kk.outputs[0].default_value = 0.0
    m3 = nn.new('ShaderNodeMath'); m3.operation = 'MULTIPLY'; ll.new(m2.outputs[0], m3.inputs[0]); ll.new(kk.outputs[0], m3.inputs[1])
    em = nn.new('ShaderNodeEmission'); em.inputs['Color'].default_value = col; ll.new(m3.outputs[0], em.inputs['Strength'])
    tr = nn.new('ShaderNodeBsdfTransparent'); ad = nn.new('ShaderNodeAddShader'); oo = nn.new('ShaderNodeOutputMaterial')
    ll.new(tr.outputs['BSDF'], ad.inputs[0]); ll.new(em.outputs['Emission'], ad.inputs[1]); ll.new(ad.outputs['Shader'], oo.inputs['Surface'])
    return m, kk.outputs[0]
plumes = []
def plume(name, col, r0, r1, length, z0, k):
    m, kk = plume_mat(name, col, k)
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=r1, radius2=r0, depth=length, end_fill_type='NOTHING')
    ob = bpy.context.active_object; ob.parent = booster; ob.location = (0, 0, z0 - length / 2); ob.data.materials.append(m); bpy.ops.object.shade_smooth()
    ob.visible_shadow = False; ob.visible_diffuse = False; ob.visible_glossy = False; ob.visible_transmission = False
    plumes.append((ob, kk, k)); return ob, kk
core, core_k = plume('plume_core', (0.75, 0.85, 1.0, 1), 1.1, 0.9, 7.0, 0.55, 1)
sheath, sheath_k = plume('plume_sheath', (1.0, 0.45, 0.12, 1), 1.5, 5.5, 26.0, 0.55, 1)
# high up the exhaust balloons out in the thin air (entry burn); low down it is a tighter column
flare, flare_k = plume('plume_flare', (1.0, 0.55, 0.2, 1), 1.8, 22.0, 60.0, 0.55, 1)
blight = bpy.data.objects.new('plume_light', bpy.data.lights.new('plume_light', 'POINT')); sc.collection.objects.link(blight)
blight.parent = booster; blight.location = (0, 0, -3.0); blight.data.color = (1.0, 0.6, 0.3); blight.data.shadow_soft_size = 2.5
def burn(t):                          # 0..1 how hard the engines burn
    if t < RELIGHT: return 0.0
    if t < CUT: return seg(t, RELIGHT, RELIGHT + 0.25)
    if t < TD: return 1.0
    return 1.0 - seg(t, TD, TD + 0.18)
for f in range(1, T(END) + 2):
    t = (f - 1) / FPS; b_ = burn(t); hi = 1.0 - seg(t, CUT - 0.2, CUT + 0.2)
    flick = 1.0 + 0.08 * math.sin(t * 61) + 0.05 * math.sin(t * 23)
    core_k.default_value = 9.0 * b_ * flick
    core_k.keyframe_insert('default_value', frame=f)
    sheath_k.default_value = 4.5 * b_ * flick * (1.0 - 0.4 * hi); sheath_k.keyframe_insert('default_value', frame=f)
    flare_k.default_value = 1.6 * b_ * flick * hi; flare_k.keyframe_insert('default_value', frame=f)
    blight.data.energy = 300000.0 * b_ * flick; blight.data.keyframe_insert('energy', frame=f)
# reentry glow before the relight: a faint orange sheath around the engines as the booster falls into thicker air
mglo, glo_k = plume_mat('entry_glow', (1.0, 0.35, 0.1, 1), 1)
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=48, ring_count=24); eg = bpy.context.active_object; eg.parent = booster
eg.location = (0, 0, 0.5); eg.scale = (3.2, 3.2, 4.0); eg.data.materials.append(mglo); eg.visible_shadow = False; eg.visible_diffuse = False
for t_, v_ in ((0, 0.0), (2.0, 0.0), (4.5, 1.2), (RELIGHT, 1.6), (RELIGHT + 0.4, 0.0)): glo_k.default_value = v_; glo_k.keyframe_insert('default_value', frame=T(t_))

# ---------- set A: high above Earth (Blue Marble), the booster falling engines-first ----------
R_E = 6371000.0
ALT0, ALT1 = 62000.0, 14000.0          # illustrative camera-set altitudes, not a flight profile (not to scale)
bpy.ops.mesh.primitive_uv_sphere_add(segments=512, ring_count=256, radius=R_E, location=(0, 0, -R_E - ALT0)); earth = bpy.context.active_object; bpy.ops.object.shade_smooth()
me_ = bpy.data.materials.new('earth'); me_.use_nodes = True; en = me_.node_tree.nodes; el = me_.node_tree.links
etx = en.new('ShaderNodeTexImage'); etx.image = img('earth_8k.jpg'); etx.interpolation = 'Cubic'
# equirectangular lookup from object coordinates: u = 0.5 + lon / 2pi (lon = atan2(y, x)), v = 0.5 + lat / pi
etc = en.new('ShaderNodeTexCoord'); enr = en.new('ShaderNodeVectorMath'); enr.operation = 'NORMALIZE'; el.new(etc.outputs['Object'], enr.inputs[0])
esx = en.new('ShaderNodeSeparateXYZ'); el.new(enr.outputs['Vector'], esx.inputs[0])
eat = en.new('ShaderNodeMath'); eat.operation = 'ARCTAN2'; el.new(esx.outputs['Y'], eat.inputs[0]); el.new(esx.outputs['X'], eat.inputs[1])
eu = en.new('ShaderNodeMath'); eu.operation = 'MULTIPLY_ADD'; el.new(eat.outputs[0], eu.inputs[0]); eu.inputs[1].default_value = 1 / (2 * math.pi); eu.inputs[2].default_value = 0.5
eas = en.new('ShaderNodeMath'); eas.operation = 'ARCSINE'; el.new(esx.outputs['Z'], eas.inputs[0])
ev = en.new('ShaderNodeMath'); ev.operation = 'MULTIPLY_ADD'; el.new(eas.outputs[0], ev.inputs[0]); ev.inputs[1].default_value = 1 / math.pi; ev.inputs[2].default_value = 0.5
ecb = en.new('ShaderNodeCombineXYZ'); el.new(eu.outputs[0], ecb.inputs[0]); el.new(ev.outputs[0], ecb.inputs[1]); el.new(ecb.outputs[0], etx.inputs['Vector'])
ehs = en.new('ShaderNodeHueSaturation'); ehs.inputs['Saturation'].default_value = 1.1; el.new(etx.outputs['Color'], ehs.inputs['Color'])
el.new(ehs.outputs['Color'], en['Principled BSDF'].inputs['Base Color']); en['Principled BSDF'].inputs['Roughness'].default_value = 0.85; en['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0.0
earth.data.materials.append(me_)
# a subtropical ocean with scattered cloud under the booster (a generic view, not a flight path): 24N, 62W turned to +Z
from mathutils import Quaternion
_la, _lo = math.radians(24.0), math.radians(-62.0)
_d = V(math.cos(_la) * math.cos(_lo), math.cos(_la) * math.sin(_lo), math.sin(_la))
earth.rotation_mode = 'QUATERNION'; earth.rotation_quaternion = Quaternion((0, 0, 1), math.radians(30)) @ _d.rotation_difference(V(0, 0, 1))
# a thin blue limb glow (seen, doesn't light)
bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=R_E + 60000, location=earth.location); atm = bpy.context.active_object; bpy.ops.object.shade_smooth()
ma = bpy.data.materials.new('atm'); ma.use_nodes = True; an_ = ma.node_tree.nodes; al_ = ma.node_tree.links; an_.clear()
lw = an_.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
pw = an_.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 5.0; al_.new(lw.outputs['Facing'], pw.inputs[0])
lpa = an_.new('ShaderNodeLightPath'); m3_ = an_.new('ShaderNodeMath'); m3_.operation = 'MULTIPLY'; al_.new(pw.outputs[0], m3_.inputs[0]); al_.new(lpa.outputs['Is Camera Ray'], m3_.inputs[1])
eme = an_.new('ShaderNodeEmission'); eme.inputs['Color'].default_value = (0.35, 0.6, 1.0, 1); eme.inputs['Strength'].default_value = 1.2
tre = an_.new('ShaderNodeBsdfTransparent'); mxe = an_.new('ShaderNodeMixShader'); ooe = an_.new('ShaderNodeOutputMaterial')
al_.new(m3_.outputs[0], mxe.inputs['Fac']); al_.new(tre.outputs['BSDF'], mxe.inputs[1]); al_.new(eme.outputs['Emission'], mxe.inputs[2]); al_.new(mxe.outputs['Shader'], ooe.inputs['Surface'])
atm.data.materials.append(ma); atm.visible_shadow = False; atm.visible_diffuse = False
# a thin procedural cloud shell over the ocean (illustrative weather, not real data), 4 km up
bpy.ops.mesh.primitive_uv_sphere_add(segments=512, ring_count=256, radius=R_E + 4000, location=earth.location); cld = bpy.context.active_object; bpy.ops.object.shade_smooth()
mcl = bpy.data.materials.new('clouds'); mcl.use_nodes = True; kn = mcl.node_tree.nodes; kl = mcl.node_tree.links; kpb = kn['Principled BSDF']
ktc = kn.new('ShaderNodeTexCoord'); kno = kn.new('ShaderNodeTexNoise'); kno.inputs['Scale'].default_value = 1.6e-4; kno.inputs['Detail'].default_value = 12; kno.inputs['Roughness'].default_value = 0.62; kno.inputs['Distortion'].default_value = 0.4
kl.new(ktc.outputs['Object'], kno.inputs['Vector'])
kbig = kn.new('ShaderNodeTexNoise'); kbig.inputs['Scale'].default_value = 1.2e-5; kbig.inputs['Detail'].default_value = 3; kl.new(ktc.outputs['Object'], kbig.inputs['Vector'])
kbr = kn.new('ShaderNodeMapRange'); kbr.inputs['From Min'].default_value = 0.45; kbr.inputs['From Max'].default_value = 0.62; kl.new(kbig.outputs['Fac'], kbr.inputs['Value'])
kr = kn.new('ShaderNodeMapRange'); kr.inputs['From Min'].default_value = 0.46; kr.inputs['From Max'].default_value = 0.64; kl.new(kno.outputs['Fac'], kr.inputs['Value'])
kpb.inputs['Base Color'].default_value = (0.9, 0.9, 0.92, 1); kpb.inputs['Roughness'].default_value = 1.0; kpb.inputs['Specular IOR Level'].default_value = 0.0
kmul = kn.new('ShaderNodeMath'); kmul.operation = 'MULTIPLY'; kl.new(kr.outputs['Result'], kmul.inputs[0]); kl.new(kbr.outputs['Result'], kmul.inputs[1]); kl.new(kmul.outputs[0], kpb.inputs['Alpha']); cld.data.materials.append(mcl); cld.visible_shadow = False
def alt_at(t): return math.exp(lerp(math.log(ALT0), math.log(ALT1), seg(t, 0.0, CUT) * 0.6 + (t / CUT) * 0.4))
for f in range(1, T(CUT) + 2):
    t = (f - 1) / FPS; a = alt_at(t)
    for ob in (earth, atm, cld): ob.location = (0, 0, -R_E - a); ob.keyframe_insert('location', frame=f)
    sky.altitude = a; w.node_tree.keyframe_insert(f'nodes["{sky.name}"].altitude', frame=f)
sky.altitude = 30.0; w.node_tree.keyframe_insert(f'nodes["{sky.name}"].altitude', frame=T(CUT) + 1)   # ground level in the landing set
vis(earth, [(0, CUT)]); vis(atm, [(0, CUT)]); vis(cld, [(0, CUT)])
# speed streaks: thin faint lines rushing up past the booster (the fall)
mst = bpy.data.materials.new('streak'); mst.use_nodes = True; sn = mst.node_tree.nodes; sn.clear(); sl = mst.node_tree.links
se = sn.new('ShaderNodeEmission'); se.inputs['Color'].default_value = (1.0, 0.8, 0.6, 1); se.inputs['Strength'].default_value = 0.6
st_ = sn.new('ShaderNodeBsdfTransparent'); sa = sn.new('ShaderNodeAddShader'); so = sn.new('ShaderNodeOutputMaterial')
sl.new(st_.outputs['BSDF'], sa.inputs[0]); sl.new(se.outputs['Emission'], sa.inputs[1]); sl.new(sa.outputs['Shader'], so.inputs['Surface'])
random.seed(5)
for i in range(70):
    t0 = random.uniform(2.5, CUT - 0.3); r_ = random.uniform(4, 30); th = random.uniform(0, 2 * math.pi)
    bpy.ops.mesh.primitive_cylinder_add(vertices=5, radius=0.03, depth=random.uniform(6, 14)); s_ = bpy.context.active_object; s_.data.materials.append(mst)
    s_.visible_shadow = False; s_.visible_diffuse = False
    for tt, z in ((t0, -80), (t0 + 0.45, 120)):
        s_.location = (r_ * math.cos(th), r_ * math.sin(th), z); s_.keyframe_insert('location', frame=T(tt))
    vis(s_, [(t0, t0 + 0.45)])

# ---------- the cloud deck: a short punch-through that hides the change of set ----------
bpy.ops.mesh.primitive_cube_add(size=1); cl = bpy.context.active_object; cl.name = 'cloud'; cl.scale = (3000, 3000, 220)
mc = bpy.data.materials.new('cloud'); mc.use_nodes = True; cn = mc.node_tree.nodes; cl_ = mc.node_tree.links; cn.clear()
ctc = cn.new('ShaderNodeTexCoord'); cno = cn.new('ShaderNodeTexNoise'); cno.inputs['Scale'].default_value = 0.012; cno.inputs['Detail'].default_value = 6; cno.inputs['Roughness'].default_value = 0.6
cmap = cn.new('ShaderNodeMapping'); cmap.inputs['Scale'].default_value = (1, 1, 2.5); cl_.new(ctc.outputs['Object'], cmap.inputs['Vector']); cl_.new(cmap.outputs['Vector'], cno.inputs['Vector'])
cr = cn.new('ShaderNodeMapRange'); cr.inputs['From Min'].default_value = 0.45; cr.inputs['From Max'].default_value = 0.7; cr.inputs['To Max'].default_value = 0.09; cl_.new(cno.outputs['Fac'], cr.inputs['Value'])
cv = cn.new('ShaderNodeVolumePrincipled'); cv.inputs['Color'].default_value = (1, 1, 1, 1); cl_.new(cr.outputs['Result'], cv.inputs['Density'])
co_ = cn.new('ShaderNodeOutputMaterial'); cl_.new(cv.outputs['Volume'], co_.inputs['Volume']); cl.data.materials.append(mc)
for tt, z in ((CUT - 0.7, -500), (CUT + 0.7, 700)):
    cl.location = (0, 0, z); cl.keyframe_insert('location', frame=T(tt))
vis(cl, [(CUT - 0.7, CUT + 0.7)])

# ---------- set B: low over a generic coastal landing pad at golden hour ----------
ground = []
bpy.ops.mesh.primitive_plane_add(size=1); gr = bpy.context.active_object; gr.scale = (30000, 30000, 1); ground.append(gr)
mgr = bpy.data.materials.new('land'); mgr.use_nodes = True; gn_ = mgr.node_tree.nodes; gl_ = mgr.node_tree.links; gpb_ = gn_['Principled BSDF']
gtc = gn_.new('ShaderNodeTexCoord')
big = gn_.new('ShaderNodeTexNoise'); big.inputs['Scale'].default_value = 0.0012; big.inputs['Detail'].default_value = 6; gl_.new(gtc.outputs['Object'], big.inputs['Vector'])
mid = gn_.new('ShaderNodeTexNoise'); mid.inputs['Scale'].default_value = 0.05; mid.inputs['Detail'].default_value = 8; gl_.new(gtc.outputs['Object'], mid.inputs['Vector'])
sep_ = gn_.new('ShaderNodeSeparateXYZ'); gl_.new(gtc.outputs['Object'], sep_.inputs[0])
# sea beyond a shoreline ahead (+Y), scrub and sand on the near side
shore = gn_.new('ShaderNodeMath'); shore.operation = 'MULTIPLY_ADD'; gl_.new(big.outputs['Fac'], shore.inputs[0]); shore.inputs[1].default_value = 900.0; gl_.new(sep_.outputs['Y'], shore.inputs[2])
sea = gn_.new('ShaderNodeMapRange'); sea.inputs['From Min'].default_value = 1300; sea.inputs['From Max'].default_value = 1340; gl_.new(shore.outputs[0], sea.inputs['Value'])
scrub = gn_.new('ShaderNodeValToRGB'); gl_.new(mid.outputs['Fac'], scrub.inputs['Fac'])
scrub.color_ramp.elements[0].position = 0.35; scrub.color_ramp.elements[0].color = (0.09, 0.085, 0.05, 1)
scrub.color_ramp.elements[1].position = 0.65; scrub.color_ramp.elements[1].color = (0.33, 0.28, 0.2, 1)
seac = gn_.new('ShaderNodeMix'); seac.data_type = 'RGBA'; gl_.new(sea.outputs['Result'], seac.inputs['Factor']); gl_.new(scrub.outputs['Color'], seac.inputs['A']); seac.inputs['B'].default_value = (0.01, 0.025, 0.04, 1)
gl_.new(seac.outputs['Result'], gpb_.inputs['Base Color'])
rgh = gn_.new('ShaderNodeMix'); rgh.data_type = 'FLOAT'; gl_.new(sea.outputs['Result'], rgh.inputs['Factor']); rgh.inputs['A'].default_value = 0.95; rgh.inputs['B'].default_value = 0.08; gl_.new(rgh.outputs['Result'], gpb_.inputs['Roughness'])
spc = gn_.new('ShaderNodeMix'); spc.data_type = 'FLOAT'; gl_.new(sea.outputs['Result'], spc.inputs['Factor']); spc.inputs['A'].default_value = 0.05; spc.inputs['B'].default_value = 0.5; gl_.new(spc.outputs['Result'], gpb_.inputs['Specular IOR Level'])
wv = gn_.new('ShaderNodeTexNoise'); wv.inputs['Scale'].default_value = 0.4; wv.inputs['Detail'].default_value = 4
wmp = gn_.new('ShaderNodeMapping'); wmp.inputs['Scale'].default_value = (1, 4, 1); gl_.new(gtc.outputs['Object'], wmp.inputs['Vector']); gl_.new(wmp.outputs['Vector'], wv.inputs['Vector'])
wb = gn_.new('ShaderNodeBump'); wb.inputs['Strength'].default_value = 0.25; gl_.new(wv.outputs['Fac'], wb.inputs['Height']); gl_.new(wb.outputs['Normal'], gpb_.inputs['Normal'])
gr.data.materials.append(mgr)
# the pad: a generic concrete circle with a painted ring (not any real landing zone's markings)
bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=45, depth=0.4, location=(0, 0, 0.0)); pad = bpy.context.active_object; ground.append(pad)
mpd = bpy.data.materials.new('pad'); mpd.use_nodes = True; pn = mpd.node_tree.nodes; plk = mpd.node_tree.links; ppb = pn['Principled BSDF']
ptc = pn.new('ShaderNodeTexCoord'); pdist = pn.new('ShaderNodeVectorMath'); pdist.operation = 'LENGTH'
psep = pn.new('ShaderNodeSeparateXYZ'); plk.new(ptc.outputs['Object'], psep.inputs[0]); pcomb = pn.new('ShaderNodeCombineXYZ'); plk.new(psep.outputs['X'], pcomb.inputs[0]); plk.new(psep.outputs['Y'], pcomb.inputs[1])
plk.new(pcomb.outputs[0], pdist.inputs[0])
ring1 = pn.new('ShaderNodeMapRange'); ring1.interpolation_type = 'LINEAR'
# paint where 26 < r < 28.5 (a ring) or r < 1.2 (a centre dot)
def band(lo, hi):
    a = pn.new('ShaderNodeMath'); a.operation = 'GREATER_THAN'; a.inputs[1].default_value = lo; plk.new(pdist.outputs['Value'], a.inputs[0])
    b = pn.new('ShaderNodeMath'); b.operation = 'LESS_THAN'; b.inputs[1].default_value = hi; plk.new(pdist.outputs['Value'], b.inputs[0])
    c = pn.new('ShaderNodeMath'); c.operation = 'MULTIPLY'; plk.new(a.outputs[0], c.inputs[0]); plk.new(b.outputs[0], c.inputs[1]); return c.outputs[0]
pm = pn.new('ShaderNodeMath'); pm.operation = 'MAXIMUM'; plk.new(band(26, 28.5), pm.inputs[0]); plk.new(band(-1, 1.5), pm.inputs[1])
pcn = pn.new('ShaderNodeTexNoise'); pcn.inputs['Scale'].default_value = 0.6; pcn.inputs['Detail'].default_value = 10; plk.new(ptc.outputs['Object'], pcn.inputs['Vector'])
pconc = pn.new('ShaderNodeValToRGB'); plk.new(pcn.outputs['Fac'], pconc.inputs['Fac']); pconc.color_ramp.elements[0].color = (0.2, 0.19, 0.18, 1); pconc.color_ramp.elements[1].color = (0.42, 0.4, 0.37, 1)
# scorch toward the centre
psc = pn.new('ShaderNodeMapRange'); psc.inputs['From Min'].default_value = 3; psc.inputs['From Max'].default_value = 16; plk.new(pdist.outputs['Value'], psc.inputs['Value'])
pscm = pn.new('ShaderNodeMix'); pscm.data_type = 'RGBA'; plk.new(psc.outputs['Result'], pscm.inputs['Factor']); pscm.inputs['A'].default_value = (0.04, 0.035, 0.03, 1); plk.new(pconc.outputs['Color'], pscm.inputs['B'])
ppaint = pn.new('ShaderNodeMix'); ppaint.data_type = 'RGBA'; plk.new(pm.outputs[0], ppaint.inputs['Factor']); plk.new(pscm.outputs['Result'], ppaint.inputs['A']); ppaint.inputs['B'].default_value = (0.75, 0.72, 0.66, 1)
plk.new(ppaint.outputs['Result'], ppb.inputs['Base Color']); ppb.inputs['Roughness'].default_value = 0.85
pad.data.materials.append(mpd)
# small amber edge lights round the pad (dusk)
mlt = bpy.data.materials.new('padlight'); mlt.use_nodes = True; ln_ = mlt.node_tree.nodes; ln_.clear(); lte = ln_.new('ShaderNodeEmission'); lte.inputs['Color'].default_value = (1.0, 0.55, 0.2, 1); lte.inputs['Strength'].default_value = 60
lto = ln_.new('ShaderNodeOutputMaterial'); mlt.node_tree.links.new(lte.outputs['Emission'], lto.inputs['Surface'])
for k in range(24):
    an = k / 24 * 2 * math.pi; bpy.ops.mesh.primitive_uv_sphere_add(radius=0.16, segments=12, ring_count=6, location=(46.5 * math.cos(an), 46.5 * math.sin(an), 0.4))
    lo_ = bpy.context.active_object; lo_.data.materials.append(mlt); lo_.visible_shadow = False; ground.append(lo_)
# a few generic low buildings and lights far off, for scale
random.seed(9)
mbld = mat('bld', (0.25, 0.24, 0.23, 1), 0.0, 0.8)
for i in range(14):
    x = random.uniform(-900, 900); y = random.uniform(-1400, 600)
    if math.hypot(x, y) < 250: continue
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, 0)); bb = bpy.context.active_object; ground.append(bb)
    sxv, syv, szv = random.uniform(10, 40), random.uniform(10, 40), random.uniform(5, 18); bb.scale = (sxv, syv, szv); bb.location.z = szv / 2; bb.data.materials.append(mbld)
for ob in ground: vis(ob, [(CUT, END + 1)])

# the booster's path: fixed at the origin high up (the Earth moves); in set B it descends onto the pad and stops
Z_B0 = 420.0
def booster_z(t):
    if t < CUT: return 0.0
    if t >= TD: return 0.0
    u = (t - CUT) / (TD - CUT)
    return Z_B0 * (1 - u) ** 2.2           # decelerating onto the pad
def booster_tilt(t):
    return math.radians(4.0 * (1 - seg(t, CUT, TD - 0.8)) + 1.5 * math.sin(t * 0.9) * (1 - seg(t, 8, TD)))
for f in range(1, T(END) + 2):
    t = (f - 1) / FPS; booster.location = (0, 0, booster_z(t) + (0 if t < CUT else 0.2)); booster.rotation_euler = (booster_tilt(t), booster_tilt(t) * 0.5, 0.2 * seg(t, 0, CUT))
    booster.keyframe_insert('location', frame=f); booster.keyframe_insert('rotation_euler', frame=f)

# ---------- smoke and dust at touchdown: a volume that swells from the pad and drifts ----------
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=1, depth=1); sm_ = bpy.context.active_object; sm_.name = 'smoke'
msm = bpy.data.materials.new('smoke'); msm.use_nodes = True; mn = msm.node_tree.nodes; mk = msm.node_tree.links; mn.clear()
mtc = mn.new('ShaderNodeTexCoord')
mno = mn.new('ShaderNodeTexNoise'); mno.inputs['Scale'].default_value = 2.5; mno.inputs['Detail'].default_value = 5; mno.inputs['Roughness'].default_value = 0.6
mmap = mn.new('ShaderNodeMapping'); mk.new(mtc.outputs['Object'], mmap.inputs['Vector']); mk.new(mmap.outputs['Vector'], mno.inputs['Vector'])
SMOKE_DRIFT = mmap.inputs['Location']
# falloff: dense near the axis and the ground, thin at the domain's edge
mgen = mn.new('ShaderNodeSeparateXYZ'); mk.new(mtc.outputs['Object'], mgen.inputs[0])
mrad = mn.new('ShaderNodeCombineXYZ'); mk.new(mgen.outputs['X'], mrad.inputs[0]); mk.new(mgen.outputs['Y'], mrad.inputs[1])
mlen = mn.new('ShaderNodeVectorMath'); mlen.operation = 'LENGTH'; mk.new(mrad.outputs[0], mlen.inputs[0])
mfr = mn.new('ShaderNodeMapRange'); mfr.inputs['From Min'].default_value = 1.0; mfr.inputs['From Max'].default_value = 0.2; mk.new(mlen.outputs['Value'], mfr.inputs['Value'])
mfz = mn.new('ShaderNodeMapRange'); mfz.inputs['From Min'].default_value = 0.5; mfz.inputs['From Max'].default_value = -0.3; mk.new(mgen.outputs['Z'], mfz.inputs['Value'])
mden = mn.new('ShaderNodeMapRange'); mden.inputs['From Min'].default_value = 0.42; mden.inputs['From Max'].default_value = 0.75; mk.new(mno.outputs['Fac'], mden.inputs['Value'])
mm1 = mn.new('ShaderNodeMath'); mm1.operation = 'MULTIPLY'; mk.new(mfr.outputs['Result'], mm1.inputs[0]); mk.new(mfz.outputs['Result'], mm1.inputs[1])
mm2 = mn.new('ShaderNodeMath'); mm2.operation = 'MULTIPLY'; mk.new(mm1.outputs[0], mm2.inputs[0]); mk.new(mden.outputs['Result'], mm2.inputs[1])
mamt = mn.new('ShaderNodeValue'); mamt.outputs[0].default_value = 0.0; SMOKE_AMT = mamt.outputs[0]
mm3 = mn.new('ShaderNodeMath'); mm3.operation = 'MULTIPLY'; mk.new(mm2.outputs[0], mm3.inputs[0]); mk.new(mamt.outputs[0], mm3.inputs[1])
mvol = mn.new('ShaderNodeVolumePrincipled'); mvol.inputs['Color'].default_value = (0.85, 0.74, 0.62, 1); mvol.inputs['Anisotropy'].default_value = 0.3
mk.new(mm3.outputs[0], mvol.inputs['Density'])
# the engine glow lights the smoke from inside while the engines burn
mvem = mn.new('ShaderNodeValue'); mvem.outputs[0].default_value = 0.0; SMOKE_EM = mvem.outputs[0]
mem2 = mn.new('ShaderNodeMath'); mem2.operation = 'MULTIPLY'; mk.new(mm3.outputs[0], mem2.inputs[0]); mk.new(mvem.outputs[0], mem2.inputs[1])
mk.new(mem2.outputs[0], mvol.inputs['Emission Strength']); mvol.inputs['Emission Color'].default_value = (1.0, 0.5, 0.2, 1)
mout = mn.new('ShaderNodeOutputMaterial'); mk.new(mvol.outputs['Volume'], mout.inputs['Volume']); sm_.data.materials.append(msm)
SM0 = TD - 1.0
def smoke_at(t):
    u = seg(t, SM0, TD + 2.5); v = seg(t, TD, END)
    r = lerp(6, 42, u) + 14 * v; h = lerp(4, 20, u) + 10 * v
    return r, h
for f in range(T(SM0), T(END) + 2):
    t = (f - 1) / FPS; r, h = smoke_at(t)
    sm_.scale = (r, r, h); sm_.location = (0, 0, h / 2 - 0.5); sm_.keyframe_insert('scale', frame=f); sm_.keyframe_insert('location', frame=f)
    SMOKE_DRIFT.default_value = (0.25 * t, 0.05 * t, -0.08 * t); SMOKE_DRIFT.keyframe_insert('default_value', frame=f)
    SMOKE_AMT.default_value = 0.55 * seg(t, SM0, TD) * (1 - 0.75 * seg(t, TD + 1.5, END)); SMOKE_AMT.keyframe_insert('default_value', frame=f)
    SMOKE_EM.default_value = 6.0 * burn(t); SMOKE_EM.keyframe_insert('default_value', frame=f)
vis(sm_, [(SM0, END + 1)])

# ---------- the upper stage, high in the dusk sky: a glowing reentry streak (generic; it has never landed and flown again) ----------
US_T0 = 20.2
mus = bpy.data.materials.new('us'); mus.use_nodes = True; un = mus.node_tree.nodes; uk = mus.node_tree.links; un.clear()
ulw = un.new('ShaderNodeLayerWeight'); ulw.inputs['Blend'].default_value = 0.4
ugc = un.new('ShaderNodeTexCoord'); usp = un.new('ShaderNodeSeparateXYZ'); uk.new(ugc.outputs['Generated'], usp.inputs[0])
ufa = un.new('ShaderNodeMath'); ufa.operation = 'SUBTRACT'; ufa.inputs[0].default_value = 1; uk.new(ulw.outputs['Facing'], ufa.inputs[1])
ual = un.new('ShaderNodeMath'); ual.operation = 'POWER'; ual.inputs[1].default_value = 3.0; uk.new(usp.outputs['Z'], ual.inputs[0])
um = un.new('ShaderNodeMath'); um.operation = 'MULTIPLY'; uk.new(ufa.outputs[0], um.inputs[0]); uk.new(ual.outputs[0], um.inputs[1])
uamt = un.new('ShaderNodeValue'); uamt.outputs[0].default_value = 0; US_AMT = uamt.outputs[0]
um2 = un.new('ShaderNodeMath'); um2.operation = 'MULTIPLY'; uk.new(um.outputs[0], um2.inputs[0]); uk.new(uamt.outputs[0], um2.inputs[1])
uem = un.new('ShaderNodeEmission'); uem.inputs['Color'].default_value = (1.0, 0.42, 0.22, 1); uk.new(um2.outputs[0], uem.inputs['Strength'])
utr = un.new('ShaderNodeBsdfTransparent'); uad = un.new('ShaderNodeAddShader'); uou = un.new('ShaderNodeOutputMaterial')
uk.new(utr.outputs['BSDF'], uad.inputs[0]); uk.new(uem.outputs['Emission'], uad.inputs[1]); uk.new(uad.outputs['Shader'], uou.inputs['Surface'])
us = bpy.data.objects.new('upper', None); sc.collection.objects.link(us)
bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=260, radius2=30, depth=6000, end_fill_type='NOTHING'); trail = bpy.context.active_object; trail.parent = us
trail.location = (0, 0, -3000); trail.data.materials.append(mus); trail.visible_shadow = False; trail.visible_diffuse = False
bpy.ops.mesh.primitive_uv_sphere_add(radius=55, segments=24, ring_count=12); head = bpy.context.active_object; head.parent = us
mhd, hd_e = None, None
mhd = bpy.data.materials.new('ushead'); mhd.use_nodes = True; hn = mhd.node_tree.nodes; hn.clear(); he = hn.new('ShaderNodeEmission'); he.inputs['Color'].default_value = (1.0, 0.62, 0.4, 1)
ho = hn.new('ShaderNodeOutputMaterial'); mhd.node_tree.links.new(he.outputs['Emission'], ho.inputs['Surface']); head.data.materials.append(mhd); head.visible_shadow = False; head.visible_diffuse = False
US_A, US_B = V(-10500, 6500, 6000), V(-3200, 9800, 4200)      # far overhead, crossing the sky (illustrative)
us.rotation_mode = 'QUATERNION'; us.rotation_quaternion = (US_B - US_A).normalized().to_track_quat('Z', 'Y')
for f in range(T(US_T0), T(END) + 2):
    t = (f - 1) / FPS; u = (t - US_T0) / (END - US_T0)
    us.location = lerp(US_A, US_B, u); us.keyframe_insert('location', frame=f)
    US_AMT.default_value = 6.0 * seg(t, US_T0, US_T0 + 1.2); US_AMT.keyframe_insert('default_value', frame=f)
    he.inputs['Strength'].default_value = 22.0 * seg(t, US_T0, US_T0 + 1.2); he.inputs['Strength'].keyframe_insert('default_value', frame=f)
for ob in (trail, head): vis(ob, [(US_T0, END + 1)])

# ---------- the camera: one continuous move ----------
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 26; cam.data.clip_start = 0.1; cam.data.clip_end = 2.0e7
look = bpy.data.objects.new('look', None); sc.collection.objects.link(look)
trk = cam.constraints.new('TRACK_TO'); trk.target = look; trk.track_axis = 'TRACK_NEGATIVE_Z'; trk.up_axis = 'UP_Y'
def cam_at(t):
    bz = booster_z(t)
    if t < CUT:                                      # A. beside the falling booster, high over Earth: backlit by the low sun, orbiting to side light
        a = math.radians(lerp(288, 222, seg(t, 0.0, CUT)))
        rad = lerp(62, 50, seg(t, 0, 6.0)) + 10 * seg(t, RELIGHT, CUT)
        h = lerp(26, 12, seg(t, 0.0, 6.0)) - 14 * seg(t, RELIGHT, CUT)
        c = V(math.cos(a) * rad, math.sin(a) * rad, h)
        l = lerp(V(0, 0, 24), V(0, 0, 2), seg(t, RELIGHT - 0.5, CUT))
        return c, l
    if t < TD + 0.5:                                 # B. under the cloud: low and wide, the booster descends onto the pad against the dusk
        u = seg(t, CUT, TD)
        a = math.radians(lerp(292, 308, u))
        rad = lerp(190, 95, u); h = lerp(14, 3.5, seg(t, CUT, TD - 0.4))
        c = V(math.cos(a) * rad, math.sin(a) * rad, h)
        l = V(0, 0, lerp(bz * 0.55, bz, u) + lerp(4, 16, u))
        return c, l
    if t < 18.8:                                     # C. touchdown; a slow low orbit toward the sun, the smoke lit from behind
        a = math.radians(lerp(308, 335, seg(t, TD + 0.5, 18.8)))
        rad = lerp(84, 74, seg(t, TD + 0.5, 18.8)); h = lerp(4, 3, seg(t, TD, 17))
        return V(math.cos(a) * rad, math.sin(a) * rad, h), V(0, 0, lerp(16, 22, seg(t, TD, 18.8)))
    # D. the crane up past the booster's top, tilting to the sky, where the upper stage streaks over
    c0, l0 = cam_at(18.799)
    u = seg(t, 18.8, END)
    a = math.radians(lerp(335, 345, u)); rad = lerp(74, 60, u)
    c = V(math.cos(a) * rad, math.sin(a) * rad, lerp(c0.z, 52, u))
    l = lerp(l0, V(-5600, 6600, 3300), seg(t, 20.0, 24.0))
    return c, l
for f in range(1, T(END) + 2):
    t = (f - 1) / FPS; c, l = cam_at(t)
    cam.location = c; cam.keyframe_insert('location', frame=f); look.location = l; look.keyframe_insert('location', frame=f)
# camera moves in A are fast against the booster; keep blur modest so the hardware reads
for t_, v_ in ((0, 0.25), (CUT - 0.8, 0.25), (CUT, 0.5), (CUT + 0.6, 0.25), (TD + 0.6, 0.25), (END, 0.25)):
    sc.render.motion_blur_shutter = v_; sc.keyframe_insert('render.motion_blur_shutter', frame=T(t_))
# exposure: a touch brighter in the low, darker set (the sun is near the horizon)
for t_, v_ in ((0, -0.8), (CUT, -0.8), (CUT + 0.6, -1.0), (END, -1.0)):
    sc.view_settings.exposure = v_; sc.view_settings.keyframe_insert('exposure', frame=T(t_))
# the sun sinks between the sets (dusk at the pad)
for t_, e_ in ((CUT - 0.1, SUN_EL), (CUT + 0.1, SUN_EL_B)):
    sky.sun_elevation = e_; w.node_tree.keyframe_insert(f'nodes["{sky.name}"].sun_elevation', frame=T(t_))
    hiA = e_ == SUN_EL; sky.air_density = 1.0 if hiA else 2.0; sky.aerosol_density = 1.6 if hiA else 3.0
    for p_ in ('air_density', 'aerosol_density'): w.node_tree.keyframe_insert(f'nodes["{sky.name}"].{p_}', frame=T(t_))
    d_ = V(math.cos(e_) * math.sin(SUN_AZ), math.cos(e_) * math.cos(SUN_AZ), math.sin(e_))
    sun.rotation_euler = (-d_).to_track_quat('-Z', 'Y').to_euler(); sun.keyframe_insert('rotation_euler', frame=T(t_))
    sun.data.color = (1.0, 0.7, 0.45) if e_ == SUN_EL else (1.0, 0.5, 0.25); sun.data.keyframe_insert('color', frame=T(t_))
# lens: a little longer at the end, so the streak reads
for t_, v_ in ((0, 26), (CUT, 26), (CUT + 0.1, 30), (TD, 26), (20.0, 26), (24.0, 34), (END, 34)):
    cam.data.lens = v_; cam.data.keyframe_insert('lens', frame=T(t_))
# bloom is added in assembly (rockets.mjs), not here: the pip bpy compositor needs a GPU context
for t_, v_ in ((0, 1.0), (CUT, 1.0), (CUT + 0.5, 1.0), (END, 1.0)):
    keyv(SKY_STR, t_, v_)

if '--preview' in args:
    sc.render.resolution_percentage = 25; sc.cycles.samples = 4; sc.cycles.use_denoising = False; sc.render.use_motion_blur = False
sc.render.use_overwrite = False
sc.render.filepath = os.path.join(OUTD, 'f')
if os.environ.get('RK_EXEC'): exec(open(os.environ['RK_EXEC']).read())
if '--dry' in args:
    for t in (0.8, 7.5, 12.0):
        sc.frame_set(T(t)); print('DRY', t, {o.name: o.hide_render for o in (earth, atm, gr, pad, cl, sm_)})
    sys.exit(0)
if '--at' in args:
    for t in [float(x) for x in opt('--at', '').split(',')]:
        sc.frame_set(T(t)); sc.render.filepath = os.path.join(OUTD, f'still_{t:05.2f}s.png'); bpy.ops.render.render(write_still=True)
else:
    sc.frame_start = opt('--start', sc.frame_start); sc.frame_end = opt('--end', sc.frame_end); sc.frame_step = opt('--step', 1)
    bpy.ops.render.render(animation=True)
