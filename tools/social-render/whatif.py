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
bs = n['Principled BSDF']; tx = n.new('ShaderNodeTexImage'); tx.image = img('earth_cl.jpg')
L.new(tx.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = 0.6
nl = n.new('ShaderNodeTexImage'); nl.image = img('night8k.jpg')
iso = n.new('ShaderNodeValToRGB'); iso.color_ramp.elements[0].position = 0.42; iso.color_ramp.elements[0].color = (0, 0, 0, 1)
iso.color_ramp.elements[1].position = 0.75; iso.color_ramp.elements[1].color = (1.0, 0.72, 0.38, 1)   # lights only, warm
L.new(nl.outputs['Color'], iso.inputs['Fac'])
night = lit_factor(nt, 0.04, -0.14)                  # 1 on the night side
ms = n.new('ShaderNodeMath'); ms.operation = 'MULTIPLY'; ms.inputs[1].default_value = 2.4; L.new(night, ms.inputs[0])
L.new(iso.outputs['Color'], bs.inputs['Emission Color']); L.new(ms.outputs['Value'], bs.inputs['Emission Strength'])
earth.data.materials.append(m)
earth.rotation_euler = (math.radians(23), 0, math.radians(200))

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

# ---------- a cratered rubble-pile asteroid (procedural) ----------
def asteroid(name, radius, loc, seed, sub=7):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=radius, location=loc)
    a = bpy.context.active_object; a.name = name
    for k, (kind, sc_, st_) in enumerate((('CLOUDS', 0.9, 0.26), ('VORONOI', 0.34, -0.28), ('VORONOI', 0.12, -0.09), ('CLOUDS', 0.06, 0.035))):
        t = bpy.data.textures.new(f'{name}{k}', kind); t.noise_scale = sc_ * radius
        if kind == 'VORONOI': t.distance_metric = 'DISTANCE'; t.noise_intensity = 1.0
        d = a.modifiers.new(f'd{k}', 'DISPLACE'); d.texture = t; d.strength = st_ * radius; d.texture_coords = 'LOCAL'
    a.scale = (1.0, 0.8, 0.68)
    bpy.ops.object.shade_smooth()
    mt = bpy.data.materials.new(name); mt.use_nodes = True; nn = mt.node_tree.nodes; LL = mt.node_tree.links
    b = nn['Principled BSDF']
    noi = nn.new('ShaderNodeTexNoise'); noi.inputs['Scale'].default_value = 4.0 / radius; noi.inputs['Detail'].default_value = 10
    ramp = nn.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (0.06, 0.055, 0.05, 1); ramp.color_ramp.elements[1].color = (0.42, 0.39, 0.35, 1)
    LL.new(noi.outputs['Fac'], ramp.inputs['Fac']); LL.new(ramp.outputs['Color'], b.inputs['Base Color'])
    rr = nn.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.72; rr.inputs['To Max'].default_value = 1.0
    LL.new(noi.outputs['Fac'], rr.inputs['Value']); LL.new(rr.outputs['Result'], b.inputs['Roughness'])
    vor = nn.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 22 / radius
    n2 = nn.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 60 / radius; n2.inputs['Detail'].default_value = 8
    add = nn.new('ShaderNodeMath'); add.operation = 'ADD'; LL.new(vor.outputs['Distance'], add.inputs[0]); LL.new(n2.outputs['Fac'], add.inputs[1])
    bump = nn.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.8
    LL.new(add.outputs['Value'], bump.inputs['Height']); LL.new(bump.outputs['Normal'], b.inputs['Normal'])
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
    rock = asteroid('rock', 1.3, (26, -70, 9), 1)
    key(rock, 0, (26, -70, 9), (0, 0, 0)); key(rock, 10.5, (10, 14, 1), (1.4, 2.2, 0.8)); linear(rock)
    key(earth, 0, rot=(math.radians(23), 0, math.radians(200))); key(earth, 11, rot=(math.radians(23), 0, math.radians(212))); linear(earth)
    # the Didymos system, far from Earth (not to scale)
    D0 = V(-90, -175, -14)
    didy = asteroid('didymos', 6.0, tuple(D0), 2); didy.scale = (1, 1, 0.82)
    key(didy, 0, rot=(0, 0, 0)); key(didy, END, rot=(0, 0, 2.2 * END / R0)); linear(didy)
    orb = bpy.data.objects.new('orbit', None); sc.collection.objects.link(orb); orb.location = D0
    R_O, W_O, T_HIT = 17.0, 0.22, 18.2
    T_RING, T_SHRINK = 20.6, (21.4, 23.0)   # 'Its orbit got shorter by 33 minutes' (whatif.mjs)
    key(orb, 0, rot=(0, 0, -W_O * T_HIT)); key(orb, END, rot=(0, 0, W_O * (END - T_HIT))); linear(orb)
    dimo = asteroid('dimorphos', 1.8, (0, 0, 0), 3); dimo.parent = orb; dimo.location = (R_O, 0, 0)
    key(orb, T_SHRINK[0], loc=tuple(D0)); orb.scale = (1, 1, 1); orb.keyframe_insert('scale', frame=T(T_SHRINK[0]))
    orb.scale = (0.9, 0.9, 0.9); orb.keyframe_insert('scale', frame=T(T_SHRINK[1]))           # the shorter orbit (exaggerated, labelled)
    dimo.scale = (1.0, 0.85, 0.75)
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
        op(**kw); o = bpy.context.active_object; o.scale = scale; o.location = loc; o.rotation_euler = rot; o.parent = body; o.data.materials.append(mat); return o
    mg = bpy.data.materials.new('foil'); mg.use_nodes = True; nn = mg.node_tree.nodes; b = nn['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.86, 0.6, 0.22, 1); b.inputs['Metallic'].default_value = 0.75
    wr = nn.new('ShaderNodeTexNoise'); wr.inputs['Scale'].default_value = 18; rr = nn.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.32; rr.inputs['To Max'].default_value = 0.62
    mg.node_tree.links.new(wr.outputs['Fac'], rr.inputs['Value']); mg.node_tree.links.new(rr.outputs['Result'], b.inputs['Roughness'])
    bmp = nn.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = 0.35; mg.node_tree.links.new(wr.outputs['Fac'], bmp.inputs['Height']); mg.node_tree.links.new(bmp.outputs['Normal'], b.inputs['Normal'])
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
    part(cyl, mw, (0.3, 0.3, 0.03), (0, -0.05, 0.42), (math.radians(20), 0, 0), vertices=48)                 # high-gain dish
    part(cyl, mw, (0.02, 0.02, 0.1), (0, -0.05, 0.33), vertices=8)
    part(cyl, mw, (0.07, 0.07, 0.12), (0, 0.3, 0.1), (math.radians(90), 0, 0), vertices=24)                  # DRACO, facing forward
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

if '--preview' in args:
    sc.render.resolution_percentage = 25; sc.cycles.samples = 4; sc.cycles.use_denoising = False; sc.render.use_motion_blur = False
sc.frame_start = opt('--start', sc.frame_start); sc.frame_end = opt('--end', sc.frame_end); sc.frame_step = opt('--step', 1)
sc.render.filepath = os.path.join(OUTD, 'f')
bpy.ops.render.render(animation=True)
