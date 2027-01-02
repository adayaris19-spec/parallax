# "What if" 3D Reel: "Could we stop an asteroid?" — a Blender (bpy) scene rendered headless with Cycles on CPU.
# One continuous flying camera with motion blur. Textures: NASA Blue Marble Next Generation (SVS 3615) and
# NASA SVS Deep Star Maps 2020 (4851). Didymos and Dimorphos are the DART team's SPC shape models (NASA PDS Small Bodies
# Node, dart_shapemodel v1.0: didymos_g_4657mm v003, dimorphos_g_0972mm v004; pass their folder with --shapes). The near-miss
# asteroid, the boulders, DART and the ejecta are procedural models (animation, not to scale).
# Usage: python3 tools/social-render/whatif.py <tex dir> <out frames dir> [--test] [--start N --end M] [--samples S]
import bpy, math, sys, os, random
from mathutils import Vector

args = sys.argv[1:]
TEX, OUTD = args[0], args[1]
TEST = '--test' in args
def opt(k, d):
    return type(d)(args[args.index(k) + 1]) if k in args else d
SAMPLES = opt('--samples', 24)
FPS = 24

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
sc.cycles.denoiser = 'OPENIMAGEDENOISE'
sc.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; sc.cycles.denoising_prefilter = 'ACCURATE'
sc.cycles.volume_step_rate = 2.0; sc.cycles.volume_max_steps = 256
SHAPES = opt('--shapes', '')
sc.cycles.max_bounces = 4
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, 100
sc.render.fps = FPS
sc.render.use_motion_blur = True
sc.render.motion_blur_shutter = 0.35
sc.render.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Punchy'

def img(name):
    return bpy.data.images.load(os.path.join(TEX, name))

# ---------- world: NASA Deep Star Map ----------
w = bpy.data.worlds.new('stars'); sc.world = w; w.use_nodes = True
nt = w.node_tree; nt.nodes.clear()
env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = img('starmap_2020_4k.exr')
bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs['Strength'].default_value = 0.6
dim = nt.nodes.new('ShaderNodeBackground'); dim.inputs['Strength'].default_value = 0.004   # the stars barely light the scene: night sides stay dark
lp = nt.nodes.new('ShaderNodeLightPath'); wm = nt.nodes.new('ShaderNodeMixShader')
out = nt.nodes.new('ShaderNodeOutputWorld')
nt.links.new(env.outputs['Color'], bg.inputs['Color']); nt.links.new(env.outputs['Color'], dim.inputs['Color'])
nt.links.new(lp.outputs['Is Camera Ray'], wm.inputs['Fac']); nt.links.new(dim.outputs['Background'], wm.inputs[1]); nt.links.new(bg.outputs['Background'], wm.inputs[2])
nt.links.new(wm.outputs['Shader'], out.inputs['Surface'])

# ---------- one hard sun from behind and to the side (a day/night terminator, rim light on the rocks) ----------
SUN_DIR = Vector((-0.9, -0.42, 0.35)).normalized()          # from the scene toward the sun
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 7.5; sun.data.angle = math.radians(0.5)
sun.rotation_euler = (-SUN_DIR).to_track_quat('-Z', 'Y').to_euler()

def lit_factor(nt, lo, hi):
    """Node: 0 on the night side, 1 on the day side, from the world normal against the sun direction."""
    n = nt.nodes; geo = n.new('ShaderNodeNewGeometry'); dot = n.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
    dot.inputs[1].default_value = tuple(SUN_DIR); nt.links.new(geo.outputs['Normal'], dot.inputs[0])
    mr = n.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = lo; mr.inputs['From Max'].default_value = hi
    nt.links.new(dot.outputs['Value'], mr.inputs['Value']); return mr.outputs['Result']

# ---------- Earth: Blue Marble by day, Black Marble city lights by night, a thin scattering rim ----------
R_E = 10.0
bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=R_E, location=(0, 0, 0))
earth = bpy.context.active_object; earth.name = 'earth'
bpy.ops.object.shade_smooth()
m = bpy.data.materials.new('earth'); m.use_nodes = True; nt = m.node_tree; n = nt.nodes; L = nt.links
CLOUDS = os.path.exists(os.path.join(TEX, 'clouds_mask.png'))                        # made by tools/social-render/clouds.py from earth_cl
bs = n['Principled BSDF']; tx = n.new('ShaderNodeTexImage'); tx.image = img('earth_cl.jpg')
L.new(tx.outputs['Color'], bs.inputs['Base Color'])
sep = n.new('ShaderNodeSeparateColor'); L.new(tx.outputs['Color'], sep.inputs['Color'])
mx_ = n.new('ShaderNodeMath'); mx_.operation = 'MAXIMUM'; L.new(sep.outputs['Red'], mx_.inputs[0]); L.new(sep.outputs['Green'], mx_.inputs[1])
wd = n.new('ShaderNodeMath'); wd.operation = 'SUBTRACT'; L.new(sep.outputs['Blue'], wd.inputs[0]); L.new(mx_.outputs['Value'], wd.inputs[1])
wm_ = n.new('ShaderNodeMapRange'); wm_.inputs['From Min'].default_value = 0.01; wm_.inputs['From Max'].default_value = 0.08
wm_.inputs['To Min'].default_value = 0.8; wm_.inputs['To Max'].default_value = 0.3; L.new(wd.outputs['Value'], wm_.inputs['Value'])
L.new(wm_.outputs['Result'], bs.inputs['Roughness'])                    # oceans glint in the low sun, land and clouds stay matte
nl = n.new('ShaderNodeTexImage'); nl.image = img('night8k.jpg')
iso = n.new('ShaderNodeValToRGB'); iso.color_ramp.elements[0].position = 0.42; iso.color_ramp.elements[0].color = (0, 0, 0, 1)
iso.color_ramp.elements[1].position = 0.75; iso.color_ramp.elements[1].color = (1.0, 0.72, 0.38, 1)   # lights only, warm
L.new(nl.outputs['Color'], iso.inputs['Fac'])
night = lit_factor(nt, 0.04, -0.14)                  # 1 on the night side
ms = n.new('ShaderNodeMath'); ms.operation = 'MULTIPLY'; ms.inputs[1].default_value = 2.4; L.new(night, ms.inputs[0])
L.new(iso.outputs['Color'], bs.inputs['Emission Color']); L.new(ms.outputs['Value'], bs.inputs['Emission Strength'])
earth.data.materials.append(m)
earth.rotation_euler = (math.radians(23), 0, math.radians(200))
if CLOUDS:   # a shadow-only cloud deck just above the Blue Marble clouds: they cast soft shadows, which gives Earth depth
    bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=R_E * 1.003, location=(0, 0, 0))
    cl = bpy.context.active_object; cl.name = 'clouds'; bpy.ops.object.shade_smooth(); cl.parent = earth; cl.matrix_parent_inverse = earth.matrix_world.inverted()
    mc_ = bpy.data.materials.new('clouds'); mc_.use_nodes = True; nt = mc_.node_tree; n = nt.nodes; L = nt.links
    b_ = n['Principled BSDF']; b_.inputs['Base Color'].default_value = (0.92, 0.93, 0.95, 1); b_.inputs['Roughness'].default_value = 1.0
    ct_ = n.new('ShaderNodeTexImage'); ct_.image = img('clouds_mask.png'); ct_.image.colorspace_settings.name = 'Non-Color'
    ca = n.new('ShaderNodeMath'); ca.operation = 'MULTIPLY'; ca.inputs[1].default_value = 0.35; L.new(ct_.outputs['Color'], ca.inputs[0])   # thin, soft shadows
    L.new(ca.outputs[0], b_.inputs['Alpha']); cl.data.materials.append(mc_)
    cl.visible_camera = False; cl.visible_glossy = False; cl.visible_diffuse = False; cl.visible_transmission = False   # seen only as shadow

bpy.ops.mesh.primitive_uv_sphere_add(segments=192, ring_count=96, radius=R_E * 1.016, location=(0, 0, 0))
atm = bpy.context.active_object; atm.name = 'atmosphere'; bpy.ops.object.shade_smooth()
ma = bpy.data.materials.new('atm'); ma.use_nodes = True; nt = ma.node_tree; n = nt.nodes; L = nt.links; n.clear()
lw = n.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
pw = n.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 6.0; L.new(lw.outputs['Facing'], pw.inputs[0])
day = lit_factor(nt, 0.18, 0.7)   # the limb fades out at the terminator, so no ring round the night side
mul = n.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; L.new(pw.outputs['Value'], mul.inputs[0]); L.new(day, mul.inputs[1])
alp = n.new('ShaderNodeLightPath'); mc = n.new('ShaderNodeMath'); mc.operation = 'MULTIPLY'; L.new(mul.outputs['Value'], mc.inputs[0]); L.new(alp.outputs['Is Camera Ray'], mc.inputs[1])   # the glow is seen, it doesn't light Earth
bgeo = n.new('ShaderNodeNewGeometry'); fr = n.new('ShaderNodeMath'); fr.operation = 'SUBTRACT'; fr.inputs[0].default_value = 1.0; L.new(bgeo.outputs['Backfacing'], fr.inputs[1])
mf = n.new('ShaderNodeMath'); mf.operation = 'MULTIPLY'; L.new(mc.outputs['Value'], mf.inputs[0]); L.new(fr.outputs['Value'], mf.inputs[1])   # only the near side of the shell glows (the far, sunlit side showed as a ring round the night side)
em = n.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.16, 0.38, 1.0, 1); em.inputs['Strength'].default_value = 2.2
tr = n.new('ShaderNodeBsdfTransparent'); mix = n.new('ShaderNodeMixShader'); o = n.new('ShaderNodeOutputMaterial')
L.new(mf.outputs['Value'], mix.inputs['Fac']); L.new(tr.outputs['BSDF'], mix.inputs[1]); L.new(em.outputs['Emission'], mix.inputs[2]); L.new(mix.outputs['Shader'], o.inputs['Surface'])
atm.data.materials.append(ma)

# ---------- rock: dark regolith (albedo ~0.15), patchy, cratered, with fine grit ----------
def rock_mat(name, radius):
    mt = bpy.data.materials.new(name); mt.use_nodes = True; nn = mt.node_tree.nodes; LL = mt.node_tree.links
    b = nn['Principled BSDF']; tc = nn.new('ShaderNodeTexCoord')
    def tex(kind, scale, **kw):
        t = nn.new(kind); t.inputs['Scale'].default_value = scale / radius; LL.new(tc.outputs['Object'], t.inputs['Vector'])
        for k, v in kw.items(): t.inputs[k].default_value = v
        return t
    big = tex('ShaderNodeTexNoise', 1.6, Detail=6)                  # broad albedo patches
    fine = tex('ShaderNodeTexNoise', 48, Detail=10, Roughness=0.62)    # grit
    vor = tex('ShaderNodeTexVoronoi', 9)                              # small craters
    ramp = nn.new('ShaderNodeValToRGB'); e0, e1 = ramp.color_ramp.elements
    e0.position, e0.color = 0.3, (0.045, 0.042, 0.04, 1); e1.position, e1.color = 0.75, (0.30, 0.28, 0.255, 1)
    mixv = nn.new('ShaderNodeMath'); mixv.operation = 'MULTIPLY_ADD'; mixv.inputs[1].default_value = 0.55
    LL.new(fine.outputs['Fac'], mixv.inputs[0]); LL.new(big.outputs['Fac'], mixv.inputs[2])
    sub = nn.new('ShaderNodeMath'); sub.operation = 'SUBTRACT'; sub.inputs[1].default_value = 0.2; LL.new(mixv.outputs['Value'], sub.inputs[0])
    LL.new(sub.outputs['Value'], ramp.inputs['Fac']); LL.new(ramp.outputs['Color'], b.inputs['Base Color'])
    rr = nn.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.78; rr.inputs['To Max'].default_value = 1.0
    LL.new(fine.outputs['Fac'], rr.inputs['Value']); LL.new(rr.outputs['Result'], b.inputs['Roughness'])
    cr = nn.new('ShaderNodeMapRange'); cr.inputs['From Max'].default_value = 0.5; cr.clamp = True; LL.new(vor.outputs['Distance'], cr.inputs['Value'])
    micro = tex('ShaderNodeTexNoise', 160, Detail=4)
    add = nn.new('ShaderNodeMath'); add.operation = 'MULTIPLY_ADD'; add.inputs[1].default_value = 0.35
    LL.new(micro.outputs['Fac'], add.inputs[0]); LL.new(cr.outputs['Result'], add.inputs[2])
    bump = nn.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.7; bump.inputs['Distance'].default_value = 0.02 * radius
    LL.new(add.outputs['Value'], bump.inputs['Height']); LL.new(bump.outputs['Normal'], b.inputs['Normal'])
    return mt

BOULDERS = None
def boulder_set():
    """Four displaced rocks in a hidden collection, instanced over surfaces (and reused as ejecta)."""
    global BOULDERS
    if BOULDERS: return BOULDERS
    BOULDERS = bpy.data.collections.new('boulders'); mat = rock_mat('boulder', 1.0)
    rp = mat.node_tree.nodes['Color Ramp'].color_ramp.elements; rp[0].color = (0.035, 0.032, 0.03, 1); rp[1].color = (0.24, 0.22, 0.2, 1)
    for k in range(4):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1.0, location=(0, 0, -500 - 4 * k))
        o = bpy.context.active_object; o.name = f'boulder{k}'
        t = bpy.data.textures.new(f'bt{k}', 'VORONOI'); t.noise_scale = 0.9; t.distance_metric = 'DISTANCE'
        d = o.modifiers.new('d', 'DISPLACE'); d.texture = t; d.strength = -0.45; d.texture_coords = 'LOCAL'
        t2 = bpy.data.textures.new(f'bn{k}', 'CLOUDS'); t2.noise_scale = 0.35
        d2 = o.modifiers.new('d2', 'DISPLACE'); d2.texture = t2; d2.strength = 0.18; d2.texture_coords = 'LOCAL'
        o.scale = (1.0, 0.75 + 0.1 * k, 0.6 + 0.05 * k); bpy.ops.object.shade_smooth(); o.data.materials.append(mat)
        bpy.ops.object.transform_apply(scale=True); bpy.ops.object.convert(target='MESH')      # bake the shape: copies share one mesh (instanced)
        for c in list(o.users_collection): c.objects.unlink(o)
        BOULDERS.objects.link(o); o.location = (0, 0, 0)
    return BOULDERS

def boulders(obj, density, rmin, rmax, seed):
    """Geometry nodes: scatter boulders (power-law sizes) over obj's surface."""
    col = boulder_set()
    ng = bpy.data.node_groups.new(f'bould_{obj.name}', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, Lk = ng.nodes, ng.links
    gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput')
    ds = N.new('GeometryNodeDistributePointsOnFaces'); ds.inputs['Density'].default_value = density; ds.inputs['Seed'].default_value = seed
    Lk.new(gi.outputs[0], ds.inputs['Mesh'])
    ci = N.new('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value = col
    ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True
    io = N.new('GeometryNodeInstanceOnPoints'); io.inputs['Pick Instance'].default_value = True
    Lk.new(ds.outputs['Points'], io.inputs['Points']); Lk.new(ci.outputs[0], io.inputs['Instance'])
    def rnd(dt, lo, hi, sd):
        r = N.new('FunctionNodeRandomValue'); r.data_type = dt; r.inputs['Seed'].default_value = sd
        ins = [i for i in r.inputs if i.enabled]; ins[0].default_value = lo; ins[1].default_value = hi
        return [o for o in r.outputs if o.enabled][0]
    Lk.new(rnd('INT', 0, 3, seed + 1), io.inputs['Instance Index'])
    Lk.new(rnd('FLOAT_VECTOR', (0, 0, 0), (6.283, 6.283, 6.283), seed + 2), io.inputs['Rotation'])
    pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 3.0; Lk.new(rnd('FLOAT', 0.0, 1.0, seed + 3), pw.inputs[0])
    ma = N.new('ShaderNodeMath'); ma.operation = 'MULTIPLY_ADD'; ma.inputs[1].default_value = rmax - rmin; ma.inputs[2].default_value = rmin
    Lk.new(pw.outputs['Value'], ma.inputs[0]); Lk.new(ma.outputs['Value'], io.inputs['Scale'])
    jn = N.new('GeometryNodeJoinGeometry'); Lk.new(gi.outputs[0], jn.inputs[0]); Lk.new(io.outputs['Instances'], jn.inputs[0])
    Lk.new(jn.outputs[0], go.inputs[0])
    obj.modifiers.new('boulders', 'NODES').node_group = ng

def shape_model(name, fname, radius, loc):
    """A DART SPC shape model (km, body-fixed), scaled so its longest half-axis is `radius` scene units."""
    from mathutils import Matrix
    bpy.ops.wm.obj_import(filepath=os.path.join(SHAPES, fname), forward_axis='Y', up_axis='Z')
    a = bpy.context.selected_objects[0]; a.name = name
    half = max(a.dimensions) / 2; a.data.transform(Matrix.Scale(radius / half, 4)); a.scale = (1, 1, 1)
    sub_ = a.modifiers.new('sub', 'SUBSURF'); sub_.subdivision_type = 'SIMPLE'; sub_.levels = sub_.render_levels = 1
    for k, (kind, sc_, st_) in enumerate((('VORONOI', 0.1, -0.022), ('VORONOI', 0.035, -0.009), ('CLOUDS', 0.05, 0.012))):   # craters and rubble on the SPC shape
        t = bpy.data.textures.new(f'{name}x{k}', kind); t.noise_scale = sc_ * radius
        if kind == 'VORONOI': t.distance_metric = 'DISTANCE'
        d = a.modifiers.new(f'x{k}', 'DISPLACE'); d.texture = t; d.strength = st_ * radius; d.texture_coords = 'LOCAL'
    a.location = loc; bpy.ops.object.shade_smooth(); a.data.materials.clear(); m_ = rock_mat(name, radius); a.data.materials.append(m_); FILLRX.append(a)
    rp = m_.node_tree.nodes['Color Ramp'].color_ramp.elements; rp[0].color = (0.03, 0.028, 0.026, 1); rp[1].color = (0.2, 0.185, 0.17, 1)   # darker: the real bodies' albedo is low
    m_.node_tree.nodes['Bump'].inputs['Strength'].default_value = 1.0; RAKERX.append(a)
    return a

# ---------- a cratered rubble-pile asteroid (procedural) ----------
FILLRX = []; RAKERX = []
def asteroid(name, radius, loc, seed, sub=7, fine=False):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=radius, location=loc)
    a = bpy.context.active_object; a.name = name
    layers = (('CLOUDS', 0.9, 0.26), ('VORONOI', 0.34, -0.28), ('VORONOI', 0.12, -0.09), ('CLOUDS', 0.06, 0.035))
    if fine: layers += (('VORONOI', 0.05, -0.035), ('VORONOI', 0.022, -0.014))           # small sharp-rimmed craters
    for k, (kind, sc_, st_) in enumerate(layers):
        t = bpy.data.textures.new(f'{name}{k}', kind); t.noise_scale = sc_ * radius
        if kind == 'VORONOI': t.distance_metric = 'DISTANCE'; t.noise_intensity = 1.0
        d = a.modifiers.new(f'd{k}', 'DISPLACE'); d.texture = t; d.strength = st_ * radius; d.texture_coords = 'LOCAL'
    a.scale = (1.0, 0.8, 0.68)
    bpy.ops.object.shade_smooth()
    a.data.materials.append(rock_mat(name, radius)); FILLRX.append(a)
    return a

# ---------- test shot: the camera glides past a tumbling asteroid toward Earth ----------
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 24; cam.data.clip_end = 2000
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 11

if TEST:
    rock = asteroid('rock', 1.2, (6, -30, 4), 1)
    sc.frame_start, sc.frame_end = 1, 3 * FPS
    cam.data.dof.focus_object = rock
    target = bpy.data.objects.new('look', None); sc.collection.objects.link(target)
    def key(o, f, loc):
        o.location = loc; o.keyframe_insert('location', frame=f)
    key(cam, 1, (12, -44, 6)); key(cam, 72, (3.5, -25, 2.6))
    key(target, 1, (6, -30, 4)); key(target, 72, (0, 0, 0))
    tc = cam.constraints.new('TRACK_TO'); tc.target = target; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
    rock.rotation_euler = (0, 0, 0); rock.keyframe_insert('rotation_euler', frame=1)
    rock.rotation_euler = (0.5, 0.9, 0.3); rock.keyframe_insert('rotation_euler', frame=72)
    earth.keyframe_insert('rotation_euler', frame=1); earth.rotation_euler[2] += math.radians(4); earth.keyframe_insert('rotation_euler', frame=72)

else:
    # ---------- the full Reel: one continuous camera, times in seconds (set by the narration, see whatif.mjs) ----------
    T = lambda t: 1 + round(t * FPS)
    END = opt('--dur', 30.6)
    R0 = 19.6          # v7's length: the spin keys of the rocks seen before 9.8 s stay on it, so v7's frames 1-236 can be re-used
    sc.frame_start, sc.frame_end = 1, T(END) - 1
    def key(o, t, loc=None, rot=None):
        if loc is not None: o.location = loc; o.keyframe_insert('location', frame=T(t))
        if rot is not None: o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=T(t))
    def linear(o):
        if o.animation_data and o.animation_data.action:
            act = o.animation_data.action
            curves = act.fcurves if hasattr(act, 'fcurves') else [c for l in act.layers for st in l.strips for cb in st.channelbags for c in cb.fcurves]
            for fc in curves:
                for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    V = lambda *a: Vector(a)
    # A. an asteroid sails past Earth (a near miss)
    rock = asteroid('rock', 1.3, (26, -70, 9), 1, sub=8, fine=True); boulders(rock, 70, 0.01, 0.07, 5)
    key(rock, 0, (26, -70, 9), (0, 0, 0)); key(rock, 10.5, (10, 14, 1), (1.4, 2.2, 0.8)); linear(rock)
    key(earth, 0, rot=(math.radians(23), 0, math.radians(200))); key(earth, 11, rot=(math.radians(23), 0, math.radians(212))); linear(earth)
    # the Didymos system, far from Earth (not to scale)
    D0 = V(-90, -175, -14)
    didy = shape_model('didymos', 'didymos_g_4657mm_spc_obj_0000n00000_v003.obj', 6.0, tuple(D0)) if SHAPES else asteroid('didymos', 6.0, tuple(D0), 2)
    boulders(didy, 26, 0.05, 0.8, 7)
    key(didy, 0, rot=(0, 0, 0)); key(didy, END, rot=(0, 0, 2.2 * END / R0)); linear(didy)
    orb = bpy.data.objects.new('orbit', None); sc.collection.objects.link(orb); orb.location = D0
    R_O, W_O, T_HIT = 17.0, 0.22, 18.2
    T_RING, T_SHRINK = 20.6, (21.4, 23.0)   # 'Its orbit got shorter by 33 minutes' (whatif.mjs)
    key(orb, 0, rot=(0, 0, -W_O * T_HIT)); key(orb, END, rot=(0, 0, W_O * (END - T_HIT))); linear(orb)
    dimo = shape_model('dimorphos', 'dimorphos_g_0972mm_spc_obj_0000n00000_v004.obj', 1.8, (0, 0, 0)) if SHAPES else asteroid('dimorphos', 1.8, (0, 0, 0), 3)
    dimo.parent = orb; dimo.location = (R_O, 0, 0); boulders(dimo, 160, 0.015, 0.26, 9)
    key(orb, T_SHRINK[0], loc=tuple(D0)); orb.scale = (1, 1, 1); orb.keyframe_insert('scale', frame=T(T_SHRINK[0]))
    orb.scale = (0.9, 0.9, 0.9); orb.keyframe_insert('scale', frame=T(T_SHRINK[1]))           # the shorter orbit (exaggerated, labelled)
    if not SHAPES: dimo.scale = (1.0, 0.85, 0.75)
    P_HIT = D0 + V(R_O, 0, 0)                                                              # Dimorphos's position at the hit
    # the orbit ring: a thin glowing torus that shrinks with the orbit
    bpy.ops.mesh.primitive_torus_add(major_radius=R_O, minor_radius=0.07, major_segments=256, minor_segments=8, location=(0, 0, 0))
    ring = bpy.context.active_object; ring.parent = orb
    mr = bpy.data.materials.new('ring'); mr.use_nodes = True; nn = mr.node_tree.nodes; nn.clear()
    e = nn.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (0.42, 0.45, 1.0, 1); e.inputs['Strength'].default_value = 0.0
    o = nn.new('ShaderNodeOutputMaterial'); mr.node_tree.links.new(e.outputs['Emission'], o.inputs['Surface']); ring.data.materials.append(mr)
    st = e.inputs['Strength']; st.default_value = 0; st.keyframe_insert('default_value', frame=T(T_RING)); st.default_value = 2.2; st.keyframe_insert('default_value', frame=T(T_RING + 0.8))
    # a faint ghost of the old orbit stays behind, so the tightening reads
    bpy.ops.mesh.primitive_torus_add(major_radius=R_O, minor_radius=0.05, major_segments=256, minor_segments=8, location=tuple(D0)); gh = bpy.context.active_object
    mgh = bpy.data.materials.new('ghost'); mgh.use_nodes = True; nn = mgh.node_tree.nodes; nn.clear()
    e2 = nn.new('ShaderNodeEmission'); e2.inputs['Color'].default_value = (0.75, 0.78, 0.9, 1); o2 = nn.new('ShaderNodeOutputMaterial'); mgh.node_tree.links.new(e2.outputs['Emission'], o2.inputs['Surface']); gh.data.materials.append(mgh)
    s2 = e2.inputs['Strength']; s2.default_value = 0; s2.keyframe_insert('default_value', frame=T(T_SHRINK[0])); s2.default_value = 0.5; s2.keyframe_insert('default_value', frame=T(T_SHRINK[0] + 0.5))
    # B-C. DART (simplified, honest): a box body, two long roll-out solar arrays (ROSA) on booms, a high-gain dish, the DRACO camera
    body = bpy.data.objects.new('dart', None); sc.collection.objects.link(body)
    def part(op, mat, scale, loc, rot=(0, 0, 0), **kw):
        op(**kw); o = bpy.context.active_object; o.scale = scale; o.location = loc; o.rotation_euler = rot; o.parent = body; o.data.materials.append(mat); FILLRX.append(o); return o
    mg = bpy.data.materials.new('foil'); mg.use_nodes = True; nn = mg.node_tree.nodes; b = nn['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.86, 0.6, 0.22, 1); b.inputs['Metallic'].default_value = 0.75
    wr = nn.new('ShaderNodeTexNoise'); wr.inputs['Scale'].default_value = 18; rr = nn.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.32; rr.inputs['To Max'].default_value = 0.62
    mg.node_tree.links.new(wr.outputs['Fac'], rr.inputs['Value']); mg.node_tree.links.new(rr.outputs['Result'], b.inputs['Roughness'])
    vcr = nn.new('ShaderNodeTexVoronoi'); vcr.inputs['Scale'].default_value = 36; vcr.feature = 'DISTANCE_TO_EDGE'   # crinkled multi-layer insulation
    dcr = nn.new('ShaderNodeMath'); dcr.operation = 'MULTIPLY_ADD'; dcr.inputs[1].default_value = 0.6
    mg.node_tree.links.new(vcr.outputs['Distance'], dcr.inputs[0]); mg.node_tree.links.new(wr.outputs['Fac'], dcr.inputs[2])
    bmp = nn.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = 0.6; bmp.inputs['Distance'].default_value = 0.02
    mg.node_tree.links.new(dcr.outputs['Value'], bmp.inputs['Height']); mg.node_tree.links.new(bmp.outputs['Normal'], b.inputs['Normal'])
    mp = bpy.data.materials.new('panel'); mp.use_nodes = True; nn = mp.node_tree.nodes; b = nn['Principled BSDF']
    b.inputs['Coat Weight'].default_value = 0.6; b.inputs['Coat Roughness'].default_value = 0.08; b.inputs['Coat Tint'].default_value = (0.55, 0.5, 1.0, 1)
    br = nn.new('ShaderNodeTexBrick'); br.inputs['Color1'].default_value = (0.012, 0.016, 0.05, 1); br.inputs['Color2'].default_value = (0.02, 0.025, 0.08, 1)
    br.inputs['Mortar'].default_value = (0.5, 0.5, 0.55, 1); br.inputs['Scale'].default_value = 14; br.inputs['Mortar Size'].default_value = 0.01
    mp.node_tree.links.new(br.outputs['Color'], b.inputs['Base Color']); b.inputs['Metallic'].default_value = 0.7; b.inputs['Roughness'].default_value = 0.16
    mw = bpy.data.materials.new('white'); mw.use_nodes = True; b = mw.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0.55, 0.56, 0.58, 1); b.inputs['Metallic'].default_value = 0.8; b.inputs['Roughness'].default_value = 0.3
    cube, cyl = bpy.ops.mesh.primitive_cube_add, bpy.ops.mesh.primitive_cylinder_add
    part(cube, mg, (0.5, 0.5, 0.55), (0, 0, 0), size=1)
    for sgn in (-1, 1):
        part(cyl, mw, (0.025, 0.025, 0.45), (sgn * 0.47, 0, 0), (0, math.radians(90), 0), vertices=12)      # boom
        part(cube, mp, (2.3, 0.62, 0.05), (sgn * 1.85, 0, 0), size=1)                                        # ROSA array
        part(cyl, mw, (0.04, 0.04, 0.31), (sgn * 3.0, 0, 0), (math.radians(90), 0, 0), vertices=12)          # its end roller
        for yy in (-0.315, 0.315):
            part(cube, mw, (2.3, 0.012, 0.06), (sgn * 1.85, yy, 0), size=1)                                  # the array's edge frame
    part(cyl, mw, (0.3, 0.3, 0.03), (0, -0.05, 0.42), (math.radians(20), 0, 0), vertices=48)                 # high-gain dish
    part(cyl, mw, (0.02, 0.02, 0.1), (0, -0.05, 0.33), vertices=8)
    part(cyl, mw, (0.07, 0.07, 0.12), (0, 0.3, 0.1), (math.radians(90), 0, 0), vertices=24)                  # DRACO, facing forward
    mk = bpy.data.materials.new('mli'); mk.use_nodes = True; b = mk.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0.02, 0.02, 0.022, 1); b.inputs['Roughness'].default_value = 0.45
    part(cube, mk, (0.51, 0.51, 0.18), (0, 0, -0.2), size=1)                                                 # black blanket band
    for xx, zz in ((-0.18, -0.18), (0.18, -0.18), (-0.18, 0.18), (0.18, 0.18)):
        part(bpy.ops.mesh.primitive_cone_add, mw, (0.035, 0.035, 0.05), (xx, -0.27, zz), (math.radians(90), 0, 0), vertices=16, radius1=1, radius2=0.5, depth=1)   # thrusters
    P_START = P_HIT + V(30, -72, 10)
    dirv = (P_HIT - P_START).normalized()
    body.rotation_euler = dirv.to_track_quat('Y', 'Z').to_euler(); body.scale = (1.6, 1.6, 1.6)
    T_DART = T_HIT - 7.5                                                                   # same speed as v7
    key(body, T_DART, P_START); key(body, T_HIT, P_HIT); linear(body)
    for ob in [body] + list(body.children):
        ob.hide_render = False; ob.keyframe_insert('hide_render', frame=T(T_HIT) - 1); ob.hide_render = True; ob.keyframe_insert('hide_render', frame=T(T_HIT))
    dart_at = lambda t: P_START + (P_HIT - P_START) * ((t - T_DART) / (T_HIT - T_DART))
    # the impact: a flash and a cone of ejecta thrown back along DART's path
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=tuple(P_HIT)); fl = bpy.context.active_object
    mf = bpy.data.materials.new('flash'); mf.use_nodes = True; nn = mf.node_tree.nodes; nn.clear()
    e = nn.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (1, 0.85, 0.6, 1); e.inputs['Strength'].default_value = 40
    o = nn.new('ShaderNodeOutputMaterial'); mf.node_tree.links.new(e.outputs['Emission'], o.inputs['Surface']); fl.data.materials.append(mf)
    for t_, s_ in ((T_HIT - 0.05, 0.001), (T_HIT + 0.1, 1.7), (T_HIT + 0.45, 0.001)):
        fl.scale = (s_, s_, s_); fl.keyframe_insert('scale', frame=T(t_))
    pl = bpy.data.objects.new('hitlight', bpy.data.lights.new('hitlight', 'POINT')); sc.collection.objects.link(pl); pl.location = tuple(P_HIT - dirv * 2)
    for t_, e_ in ((T_HIT - 0.05, 0), (T_HIT + 0.1, 60000), (T_HIT + 0.9, 0)):
        pl.data.energy = e_; pl.data.keyframe_insert('energy', frame=T(t_))
    random.seed(4); back = -dirv; P_SURF = P_HIT - dirv * 1.4
    src = list(boulder_set().objects)
    for i in range(320):
        r = 0.02 + 0.2 * random.random() ** 3
        d = bpy.data.objects.new(f'ej{i}', src[i % 4].data); sc.collection.objects.link(d); FILLRX.append(d)
        v = (back + V(random.gauss(0, .38), random.gauss(0, .38), random.gauss(0, .38))).normalized() * (3 + 13 * random.random() ** 1.5)
        d.scale = (r, r, r); d.hide_render = True; d.keyframe_insert('hide_render', frame=T(T_HIT) - 1); d.hide_render = False; d.keyframe_insert('hide_render', frame=T(T_HIT))
        key(d, T_HIT, tuple(P_SURF), (0, 0, 0)); key(d, END, tuple(P_SURF + v * (END - T_HIT) / 3), tuple(random.uniform(-9, 9) for _ in range(3))); linear(d)
    bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=1.0, radius2=0.0, depth=1.0, location=(0, 0, 0))
    pc = bpy.context.active_object; pc.name = 'plume'
    from mathutils import Matrix
    pc.data.transform(Matrix.Translation((0, 0, -0.5)))                                   # apex at the origin, opening along -Z
    pc.location = P_SURF; pc.rotation_euler = back.to_track_quat('-Z', 'Y').to_euler()
    mv = bpy.data.materials.new('dust'); mv.use_nodes = True; nn = mv.node_tree.nodes; LL = mv.node_tree.links; nn.clear()
    tc_ = nn.new('ShaderNodeTexCoord'); sx = nn.new('ShaderNodeSeparateXYZ'); LL.new(tc_.outputs['Object'], sx.inputs[0])
    cxy = nn.new('ShaderNodeCombineXYZ'); LL.new(sx.outputs['X'], cxy.inputs['X']); LL.new(sx.outputs['Y'], cxy.inputs['Y'])
    ln = nn.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; LL.new(cxy.outputs[0], ln.inputs[0])
    def M(op, a, b, clamp=False):
        m_ = nn.new('ShaderNodeMath'); m_.operation = op; m_.use_clamp = clamp
        for k, x in enumerate((a, b)):
            if isinstance(x, (int, float)): m_.inputs[k].default_value = x
            else: LL.new(x, m_.inputs[k])
        return m_.outputs[0]
    depth = M('MAXIMUM', M('MULTIPLY', sx.outputs['Z'], -1.0), 0.001)
    core = M('POWER', M('SUBTRACT', 1.0, M('DIVIDE', ln.outputs['Value'], depth), True), 1.6)     # thick on the axis, soft at the cone's edge
    tail = M('POWER', M('ADD', sx.outputs['Z'], 1.0, True), 0.7)                                  # thins out toward the far end
    nz = nn.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 8; nz.inputs['Roughness'].default_value = 0.6
    LL.new(tc_.outputs['Object'], nz.inputs['Vector'])
    wisp = nn.new('ShaderNodeMapRange'); wisp.inputs['From Min'].default_value = 0.42; wisp.inputs['From Max'].default_value = 0.72; LL.new(nz.outputs['Fac'], wisp.inputs['Value'])
    dens = M('MULTIPLY', M('MULTIPLY', core, tail), wisp.outputs['Result'])
    dk = nn.new('ShaderNodeMath'); dk.operation = 'MULTIPLY'; LL.new(dens, dk.inputs[0])
    pv = nn.new('ShaderNodeVolumePrincipled'); pv.inputs['Color'].default_value = (0.56, 0.51, 0.45, 1); pv.inputs['Anisotropy'].default_value = 0.55
    LL.new(dk.outputs[0], pv.inputs['Density']); o_ = nn.new('ShaderNodeOutputMaterial'); LL.new(pv.outputs[0], o_.inputs['Volume'])
    pc.data.materials.append(mv)
    pc.hide_render = True; pc.keyframe_insert('hide_render', frame=T(T_HIT) - 1); pc.hide_render = False; pc.keyframe_insert('hide_render', frame=T(T_HIT))
    for t_, d_ in ((T_HIT - 0.05, 0.0), (T_HIT + 0.15, 7.0), (T_HIT + 2.0, 2.6), (END, 0.5)):
        dk.inputs[1].default_value = d_; dk.inputs[1].keyframe_insert('default_value', frame=T(t_))
    for t_, w_, l_ in ((T_HIT - 0.05, 0.01, 0.01), (T_HIT + 0.3, 1.3, 2.8), (T_HIT + 1.6, 4.0, 9.0), (END, 12.0, 30.0)):
        pc.scale = (w_, w_, l_); pc.keyframe_insert('scale', frame=T(t_))
    # the camera: one continuous path (Bezier), aimed at a moving look point
    look = bpy.data.objects.new('look', None); sc.collection.objects.link(look)
    tc = cam.constraints.new('TRACK_TO'); tc.target = look; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
    rock_at = lambda t: V(26, -70, 9) + (V(10, 14, 1) - V(26, -70, 9)) * (t / 10.5)
    ck = [  # (time, camera, look, focus subject): closer and faster; already moving at frame 1
        (0.0, rock_at(0) + V(5.5, -8.5, 2.4), rock_at(0) + V(-1, 4, 0), rock_at(0)),
        (3.6, rock_at(3.6) + V(3.2, -5.2, 1.5), rock_at(3.6) + V(-2, 7, -1), rock_at(3.6)),
        (7.6, rock_at(7.6) + V(4.2, -5.0, 2.2), V(0, 0, 0), rock_at(7.6)),
        (9.8, rock_at(9.8) + V(6.5, -4.5, 3.5), V(2, 4, 0), rock_at(9.8)),
        (11.1, D0 + V(48, -100, 20), D0 + V(10, -20, 0), D0),                               # the swoop out to Didymos ('But one day, one won't miss')
        (13.2, dart_at(13.2) + V(8, -16, 5), dart_at(13.2) + (P_HIT - dart_at(13.2)) * 0.3, dart_at(13.2)),   # DART comes in ('So NASA ran a test')
        (15.4, dart_at(15.4) + V(4.5, -12, 6.2), P_HIT, dart_at(15.4)),                     # the chase ('A spacecraft, at six kilometres a second')
        (17.9, dart_at(17.9) + V(4.5, -12, 6.2), P_HIT, dart_at(17.9)),
        (18.8, P_HIT + V(7, -16, 5), P_HIT, P_HIT),                                         # the impact
        (20.2, P_HIT + V(12, -26, 16), D0 + V(8, 0, 0), P_HIT),                             # 'Did it work?': rising over the dust
        (21.6, D0 + V(2, -16, 56), D0, D0),                                                 # top-down on the orbit: the reveal
        (25.4, D0 + V(-4, -20, 52), D0, D0),
        (END, D0 + V(34, -78, 44), D0, D0),                                                 # the payoff: a slow pull back
    ]
    cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 4.0
    for t_, c_, l_, f_ in ck:
        key(cam, t_, tuple(c_)); key(look, t_, tuple(l_))
        cam.data.dof.focus_distance = (c_ - f_).length; cam.data.keyframe_insert('dof.focus_distance', frame=T(t_))
    # small rocks scattered along the asteroid's path, for parallax as the camera flies through
    random.seed(11)
    for i in range(46):
        tt = random.uniform(0, 9.5); pos = rock_at(tt) + V(random.gauss(0, 4), random.gauss(0, 4), random.gauss(0, 3))
        if (pos - rock_at(tt)).length < 2.2: continue
        sm = asteroid(f'pebble{i}', random.uniform(0.08, 0.3), tuple(pos), i, sub=4)
        key(sm, 0, rot=(0, 0, 0)); key(sm, R0, rot=(random.uniform(-2, 2), random.uniform(-2, 2), random.uniform(-2, 2))); linear(sm)

# a soft cool fill on the rocks and DART only (light linking), so their shadow sides read; Earth's night side stays dark
fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN')); sc.collection.objects.link(fill)
fill.data.energy = 0.45; fill.data.color = (0.62, 0.74, 1.0); fill.data.angle = math.radians(30)
fill.rotation_euler = Vector((0.7, 0.55, -0.45)).normalized().to_track_quat('-Z', 'Y').to_euler()   # roughly opposite the key
rx = bpy.data.collections.new('fillrx')
for o in FILLRX: rx.objects.link(o)
fill.light_linking.receiver_collection = rx
sun.data.energy = 9.0                                                                  # a harder key for more contrast
if RAKERX:   # a low, grazing light on Didymos and Dimorphos only, so the rubble throws long shadows
    rk = bpy.data.objects.new('rake', bpy.data.lights.new('rake', 'SUN')); sc.collection.objects.link(rk)
    rk.data.energy = 11.0; rk.data.angle = math.radians(0.5)
    rk.rotation_euler = (-Vector((-0.8, -0.45, 0.3)).normalized()).to_track_quat('-Z', 'Y').to_euler()
    rrx = bpy.data.collections.new('rakerx'); krx = bpy.data.collections.new('keyrx')
    for o in RAKERX: rrx.objects.link(o); krx.objects.link(o)
    rk.light_linking.receiver_collection = rrx
    sun.light_linking.receiver_collection = krx
    for co in krx.collection_objects: co.light_linking.link_state = 'EXCLUDE'

# compositor: bloom, a touch of chromatic dispersion, a cool-shadow / warm-highlight grade, vignette
ct = bpy.data.node_groups.new('grade', 'CompositorNodeTree'); sc.compositing_node_group = ct; sc.render.use_compositing = True; sc.render.compositor_device = 'CPU'
CN, CL = ct.nodes, ct.links; ct.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
rl = CN.new('CompositorNodeRLayers'); go_ = CN.new('NodeGroupOutput')
gl = CN.new('CompositorNodeGlare'); gl.inputs['Type'].default_value = 'Bloom'; gl.inputs['Quality'].default_value = 'High'
gl.inputs['Threshold'].default_value = 1.2; gl.inputs['Strength'].default_value = 0.22; gl.inputs['Size'].default_value = 0.5
ld = CN.new('CompositorNodeLensdist'); ld.inputs['Dispersion'].default_value = 0.012
cb = CN.new('CompositorNodeColorBalance')
for nm, v in (('Gamma', (0.99, 1.0, 1.02, 1)), ('Gain', (1.03, 1.0, 0.96, 1))):
    next(i for i in cb.inputs if i.name == nm and i.type == 'RGBA').default_value = v
em_ = CN.new('CompositorNodeEllipseMask'); em_.inputs['Size'].default_value = (1.05, 0.95)
bl = CN.new('CompositorNodeBlur'); bl.inputs['Size'].default_value = (300, 300); bl.inputs['Type'].default_value = 'Fast Gaussian'
vg = CN.new('ShaderNodeMapRange'); vg.inputs['To Min'].default_value = 0.78
mx2 = CN.new('ShaderNodeMix'); mx2.data_type = 'RGBA'; mx2.blend_type = 'MULTIPLY'; mx2.inputs['Factor'].default_value = 1.0
CL.new(rl.outputs['Image'], gl.inputs['Image']); CL.new(gl.outputs['Image'], ld.inputs['Image']); CL.new(ld.outputs['Image'], cb.inputs['Image'])
CL.new(em_.outputs['Mask'], bl.inputs['Image']); CL.new(bl.outputs['Image'], vg.inputs['Value'])
ia, ib = [i for i in mx2.inputs if i.enabled and i.name in ('A', 'B')]
CL.new(cb.outputs['Image'], ia); CL.new(vg.outputs['Result'], ib)
CL.new([o for o in mx2.outputs if o.enabled][0], go_.inputs[0])

if '--nocomp' in args: sc.render.use_compositing = False
if '--lo' in args: sc.render.resolution_percentage = 35
if '--frames' in args:                                                                 # stills: --frames 40,150,...
    sc.render.filepath = os.path.join(OUTD, 'f')
    for f in [int(x) for x in opt('--frames', '').split(',')]:
        sc.frame_set(f); sc.render.filepath = os.path.join(OUTD, 'f%04d.png' % f); bpy.ops.render.render(write_still=True)
    sys.exit(0)

if '--preview' in args:
    sc.render.resolution_percentage = 25; sc.cycles.samples = 4; sc.cycles.use_denoising = False; sc.render.use_motion_blur = False
sc.frame_start = opt('--start', sc.frame_start); sc.frame_end = opt('--end', sc.frame_end); sc.frame_step = opt('--step', 1)
sc.render.filepath = os.path.join(OUTD, 'f')
sc.render.use_overwrite = False; sc.render.use_placeholder = True   # resumable: frames already on disk are skipped
bpy.ops.render.render(animation=True)
