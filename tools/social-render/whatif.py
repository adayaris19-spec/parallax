# "What if" 3D Reel: "Could we stop an asteroid?" — a Blender (bpy) scene rendered headless with Cycles on CPU.
# One continuous flying camera with motion blur. Textures: NASA Blue Marble Next Generation (SVS 3615) and
# NASA SVS Deep Star Maps 2020 (4851). The asteroid, DART and the debris are simple procedural models (animation).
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
out = nt.nodes.new('ShaderNodeOutputWorld')
nt.links.new(env.outputs['Color'], bg.inputs['Color']); nt.links.new(bg.outputs['Background'], out.inputs['Surface'])

# ---------- sun ----------
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 6.0; sun.data.angle = math.radians(0.6)
sun.location = (-60, -50, 25)
_sa = bpy.data.objects.new('sunaim', None); sc.collection.objects.link(_sa)
_sc = sun.constraints.new('TRACK_TO'); _sc.target = _sa; _sc.track_axis = 'TRACK_NEGATIVE_Z'; _sc.up_axis = 'UP_Y'

# ---------- Earth: Blue Marble, with a thin atmosphere shell ----------
R_E = 10.0
bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=R_E, location=(0, 0, 0))
earth = bpy.context.active_object; earth.name = 'earth'
bpy.ops.object.shade_smooth()
m = bpy.data.materials.new('earth'); m.use_nodes = True; n = m.node_tree.nodes; L = m.node_tree.links
bs = n['Principled BSDF']; tx = n.new('ShaderNodeTexImage'); tx.image = img('earth_cl.jpg')
L.new(tx.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = 0.7
earth.data.materials.append(m)
earth.rotation_euler = (math.radians(23), 0, math.radians(200))

bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64, radius=R_E * 1.025, location=(0, 0, 0))
atm = bpy.context.active_object; atm.name = 'atmosphere'; bpy.ops.object.shade_smooth()
ma = bpy.data.materials.new('atm'); ma.use_nodes = True; n = ma.node_tree.nodes; L = ma.node_tree.links; n.clear()
lw = n.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.08
em = n.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.25, 0.5, 1.0, 1); em.inputs['Strength'].default_value = 1.6
tr = n.new('ShaderNodeBsdfTransparent'); mix = n.new('ShaderNodeMixShader'); o = n.new('ShaderNodeOutputMaterial')
L.new(lw.outputs['Facing'], mix.inputs['Fac']); L.new(tr.outputs['BSDF'], mix.inputs[1]); L.new(em.outputs['Emission'], mix.inputs[2]); L.new(mix.outputs['Shader'], o.inputs['Surface'])
ma.blend_method = 'BLEND' if hasattr(ma, 'blend_method') else None
atm.data.materials.append(ma)

# ---------- a rubble-pile asteroid (procedural) ----------
def asteroid(name, radius, loc, seed):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=7, radius=radius, location=loc)
    a = bpy.context.active_object; a.name = name
    t = bpy.data.textures.new(name + 'n', 'VORONOI'); t.noise_scale = 0.35 * radius
    d = a.modifiers.new('d', 'DISPLACE'); d.texture = t; d.strength = 0.35 * radius
    t2 = bpy.data.textures.new(name + 'c', 'CLOUDS'); t2.noise_scale = 0.2 * radius
    d2 = a.modifiers.new('d2', 'DISPLACE'); d2.texture = t2; d2.strength = 0.12 * radius
    a.scale = (1.0, 0.82, 0.7)
    bpy.ops.object.shade_smooth()
    mt = bpy.data.materials.new(name); mt.use_nodes = True; nn = mt.node_tree.nodes; LL = mt.node_tree.links
    b = nn['Principled BSDF']; b.inputs['Roughness'].default_value = 0.95
    noi = nn.new('ShaderNodeTexNoise'); noi.inputs['Scale'].default_value = 6; ramp = nn.new('ShaderNodeValToRGB')
    vor = nn.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 14 / radius; bump = nn.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.6
    LL.new(vor.outputs['Distance'], bump.inputs['Height']); LL.new(bump.outputs['Normal'], b.inputs['Normal'])
    ramp.color_ramp.elements[0].color = (0.05, 0.045, 0.04, 1); ramp.color_ramp.elements[1].color = (0.28, 0.26, 0.24, 1)
    LL.new(noi.outputs['Fac'], ramp.inputs['Fac']); LL.new(ramp.outputs['Color'], b.inputs['Base Color'])
    a.data.materials.append(mt)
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
    END = opt('--dur', 19.6)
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
    rock = asteroid('rock', 1.3, (26, -70, 9), 1)
    key(rock, 0, (26, -70, 9), (0, 0, 0)); key(rock, 10.5, (10, 14, 1), (1.4, 2.2, 0.8)); linear(rock)
    key(earth, 0, rot=(math.radians(23), 0, math.radians(200))); key(earth, 11, rot=(math.radians(23), 0, math.radians(212))); linear(earth)
    # the Didymos system, far from Earth (not to scale)
    D0 = V(-90, -175, -14)
    didy = asteroid('didymos', 6.0, tuple(D0), 2); didy.scale = (1, 1, 0.82)
    key(didy, 0, rot=(0, 0, 0)); key(didy, END, rot=(0, 0, 2.2)); linear(didy)
    orb = bpy.data.objects.new('orbit', None); sc.collection.objects.link(orb); orb.location = D0
    R_O, W_O, T_HIT = 17.0, 0.22, 16.5
    key(orb, 0, rot=(0, 0, -W_O * T_HIT)); key(orb, END, rot=(0, 0, W_O * (END - T_HIT))); linear(orb)
    dimo = asteroid('dimorphos', 1.8, (0, 0, 0), 3); dimo.parent = orb; dimo.location = (R_O, 0, 0)
    key(orb, 17.6, loc=tuple(D0)); orb.scale = (1, 1, 1); orb.keyframe_insert('scale', frame=T(17.6))
    orb.scale = (0.94, 0.94, 0.94); orb.keyframe_insert('scale', frame=T(19.2))           # the shorter orbit (exaggerated, labelled)
    dimo.scale = (1.0, 0.85, 0.75)
    P_HIT = D0 + V(R_O, 0, 0)                                                              # Dimorphos's position at the hit
    # the orbit ring: a thin glowing torus that shrinks with the orbit
    bpy.ops.mesh.primitive_torus_add(major_radius=R_O, minor_radius=0.07, major_segments=256, minor_segments=8, location=(0, 0, 0))
    ring = bpy.context.active_object; ring.parent = orb
    mr = bpy.data.materials.new('ring'); mr.use_nodes = True; nn = mr.node_tree.nodes; nn.clear()
    e = nn.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (0.42, 0.45, 1.0, 1); e.inputs['Strength'].default_value = 0.0
    o = nn.new('ShaderNodeOutputMaterial'); mr.node_tree.links.new(e.outputs['Emission'], o.inputs['Surface']); ring.data.materials.append(mr)
    st = e.inputs['Strength']; st.default_value = 0; st.keyframe_insert('default_value', frame=T(17.0)); st.default_value = 2.2; st.keyframe_insert('default_value', frame=T(17.8))
    # B-C. DART: a box with two long solar arrays, flying in a straight line to Dimorphos
    body = bpy.data.objects.new('dart', None); sc.collection.objects.link(body)
    bpy.ops.mesh.primitive_cube_add(size=0.5); bx = bpy.context.active_object; bx.parent = body
    mg = bpy.data.materials.new('foil'); mg.use_nodes = True; b = mg.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.85, 0.62, 0.25, 1); b.inputs['Metallic'].default_value = 1; b.inputs['Roughness'].default_value = 0.35; bx.data.materials.append(mg)
    mp = bpy.data.materials.new('panel'); mp.use_nodes = True; b = mp.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.16, 0.22, 0.5, 1); b.inputs['Metallic'].default_value = 0.85; b.inputs['Roughness'].default_value = 0.18
    for sgn in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(size=1); pn = bpy.context.active_object; pn.scale = (1.6, 0.34, 0.015); pn.location = (sgn * 1.05, 0, 0); pn.parent = body; pn.data.materials.append(mp)
    P_START = P_HIT + V(30, -72, 10)
    dirv = (P_HIT - P_START).normalized()
    body.rotation_euler = dirv.to_track_quat('Y', 'Z').to_euler(); body.scale = (2.2, 2.2, 2.2)
    key(body, 9.0, P_START); key(body, T_HIT, P_HIT); linear(body)
    bx.hide_render = False
    for ob in [body] + list(body.children):
        ob.hide_render = False; ob.keyframe_insert('hide_render', frame=T(T_HIT) - 1); ob.hide_render = True; ob.keyframe_insert('hide_render', frame=T(T_HIT))
    dart_at = lambda t: P_START + (P_HIT - P_START) * ((t - 9.0) / (T_HIT - 9.0))
    # the impact: a flash and a cone of ejecta thrown back along DART's path
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=tuple(P_HIT)); fl = bpy.context.active_object
    mf = bpy.data.materials.new('flash'); mf.use_nodes = True; nn = mf.node_tree.nodes; nn.clear()
    e = nn.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (1, 0.85, 0.6, 1); e.inputs['Strength'].default_value = 40
    o = nn.new('ShaderNodeOutputMaterial'); mf.node_tree.links.new(e.outputs['Emission'], o.inputs['Surface']); fl.data.materials.append(mf)
    for t_, s_ in ((T_HIT - 0.05, 0.001), (T_HIT + 0.12, 3.2), (T_HIT + 0.7, 0.001)):
        fl.scale = (s_, s_, s_); fl.keyframe_insert('scale', frame=T(t_))
    pl = bpy.data.objects.new('hitlight', bpy.data.lights.new('hitlight', 'POINT')); sc.collection.objects.link(pl); pl.location = tuple(P_HIT - dirv * 2)
    for t_, e_ in ((T_HIT - 0.05, 0), (T_HIT + 0.1, 60000), (T_HIT + 0.9, 0)):
        pl.data.energy = e_; pl.data.keyframe_insert('energy', frame=T(t_))
    random.seed(4); back = -dirv
    for i in range(70):
        r = random.uniform(0.06, 0.26)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=r, location=tuple(P_HIT)); d = bpy.context.active_object
        d.data.materials.append(bpy.data.materials['dimorphos'])
        v = (back + V(random.gauss(0, .45), random.gauss(0, .45), random.gauss(0, .45))).normalized() * random.uniform(5, 18)
        d.scale = (0.001,) * 3; d.keyframe_insert('scale', frame=T(T_HIT) - 1); d.scale = (1, 1, 1); d.keyframe_insert('scale', frame=T(T_HIT))
        key(d, T_HIT, tuple(P_HIT)); key(d, END, tuple(P_HIT + v * (END - T_HIT) / 3)); linear(d)
    # the camera: one continuous path (Bezier), aimed at a moving look point
    look = bpy.data.objects.new('look', None); sc.collection.objects.link(look)
    tc = cam.constraints.new('TRACK_TO'); tc.target = look; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
    rock_at = lambda t: V(26, -70, 9) + (V(10, 14, 1) - V(26, -70, 9)) * (t / 10.5)
    ck = [  # (time, camera, look)
        (0.0, rock_at(0) + V(9, -14, 4), rock_at(0)),
        (4.0, rock_at(4) + V(6, -9, 3), rock_at(4) + V(-2, 6, -1)),
        (8.2, rock_at(8.2) + V(7, -8, 4), V(0, 0, 0)),
        (9.8, rock_at(9.8) + V(9, -6, 5), V(2, 4, 0)),
        (11.1, D0 + V(52, -104, 22), D0 + V(10, -20, 0)),
        (12.2, dart_at(12.2) + V(8, -16, 5), dart_at(12.2) + (P_HIT - dart_at(12.2)) * 0.3),
        (14.6, dart_at(14.6) + V(3.2, -10, 2.6), P_HIT),
        (16.2, dart_at(16.2) + V(3.2, -10, 2.6), P_HIT),
        (17.0, P_HIT + V(7, -16, 5), P_HIT),
        (END, D0 + V(22, -40, 30), D0),
    ]
    for t_, c_, l_ in ck: key(cam, t_, tuple(c_)); key(look, t_, tuple(l_))
    cam.data.dof.use_dof = False

if '--preview' in args:
    sc.render.resolution_percentage = 25; sc.cycles.samples = 4; sc.cycles.use_denoising = False; sc.render.use_motion_blur = False
sc.frame_start = opt('--start', sc.frame_start); sc.frame_end = opt('--end', sc.frame_end); sc.frame_step = opt('--step', 1)
sc.render.filepath = os.path.join(OUTD, 'f')
bpy.ops.render.render(animation=True)
