# "What if" 3D Reel: "Could we live on the Moon?" (moon-base v1) — a Blender (bpy) scene rendered headless with Cycles on CPU.
# Step 1 only: key-frame stills that prove the scenes (the beat sheet is docs/social/reels/moonbase-v1.md).
# Textures (public domain, NASA): CGI Moon Kit (SVS 4720: LROC colour, LOLA ldem_16), Blue Marble (SVS 3615),
# Deep Star Maps 2020 (SVS 4851), and real LOLA 5 m/pixel topography of the Shackleton crater rim (PGDA product 78, Site04).
# The printer, the blocks and the camera moves are animation.
# Usage: stills:   python3 tools/social-render/moonbase.py <tex dir> <out dir> --shot space|crater|rim [--samples S] [--scale P]
#        the Reel: python3 tools/social-render/moonbase.py <tex dir> <frames dir> --seg A|B|C|D [--samples S] [--step N] [--only F]
#        Frames are numbered on the Reel's own timeline (f0001 = t 0), so the segments overlap for the dissolves (moonbase.mjs).
import bpy, math, sys, os
import numpy as np
from mathutils import Vector, noise

args = sys.argv[1:]
TEX, OUTD = args[0], args[1]
def opt(k, d):
    return type(d)(args[args.index(k) + 1]) if k in args else d
SEG = opt('--seg', '')                     # A|B|C|D: the animated segments of the Reel (see docs/social/reels/moonbase-v1.md)
SHOT = opt('--shot', 'none' if SEG else 'space')
SAMPLES = opt('--samples', 12)
SCALE = opt('--scale', 100)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.max_bounces = 4
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, SCALE
sc.render.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
img = lambda name, data=False: (lambda i: (setattr(i.colorspace_settings, 'name', 'Non-Color') if data else None, i)[1])(bpy.data.images.load(os.path.join(TEX, name)))

# ---------- world: NASA Deep Star Map (seen by the camera, barely lights the scene) ----------
w = bpy.data.worlds.new('stars'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = img('starmap_2020_4k.exr')
bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs['Strength'].default_value = 0.5
dim = nt.nodes.new('ShaderNodeBackground'); dim.inputs['Strength'].default_value = 0.002
lp = nt.nodes.new('ShaderNodeLightPath'); wm = nt.nodes.new('ShaderNodeMixShader'); out = nt.nodes.new('ShaderNodeOutputWorld')
for a, b in ((env.outputs['Color'], bg.inputs['Color']), (env.outputs['Color'], dim.inputs['Color']), (lp.outputs['Is Camera Ray'], wm.inputs['Fac']),
             (dim.outputs['Background'], wm.inputs[1]), (bg.outputs['Background'], wm.inputs[2]), (wm.outputs['Shader'], out.inputs['Surface'])):
    nt.links.new(a, b)

def add_sun(direction, energy):
    s = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(s)
    s.data.energy = energy; s.data.angle = math.radians(0.53)
    s.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler(); return s

def mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; return m, m.node_tree.nodes, m.node_tree.links

def earth_globe(radius, loc, rot):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=192, ring_count=96, radius=radius, location=loc)
    e = bpy.context.active_object; bpy.ops.object.shade_smooth()
    m, n, L = mat('earth'); bs = n['Principled BSDF']; tx = n.new('ShaderNodeTexImage'); tx.image = img('earth_big.jpg')
    L.new(tx.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = 0.55
    e.data.materials.append(m); e.rotation_euler = rot
    # a thin blue limb glow (seen by the camera only)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64, radius=radius * 1.018, location=loc)
    a = bpy.context.active_object; bpy.ops.object.shade_smooth()
    m, n, L = mat('atm'); n.clear()
    lw = n.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
    pw = n.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 5.0; L.new(lw.outputs['Facing'], pw.inputs[0])
    cam_ray = n.new('ShaderNodeLightPath'); mc = n.new('ShaderNodeMath'); mc.operation = 'MULTIPLY'
    L.new(pw.outputs['Value'], mc.inputs[0]); L.new(cam_ray.outputs['Is Camera Ray'], mc.inputs[1])
    em = n.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.2, 0.42, 1.0, 1); em.inputs['Strength'].default_value = 1.6
    tr = n.new('ShaderNodeBsdfTransparent'); mix = n.new('ShaderNodeMixShader'); o = n.new('ShaderNodeOutputMaterial')
    L.new(mc.outputs['Value'], mix.inputs['Fac']); L.new(tr.outputs['BSDF'], mix.inputs[1]); L.new(em.outputs['Emission'], mix.inputs[2]); L.new(mix.outputs['Shader'], o.inputs['Surface'])
    a.data.materials.append(m); return e

def moon_globe(radius, loc, rot):
    """CGI Moon Kit: LROC colour, with LOLA elevation (ldem_16, km) as a bump."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=radius, location=loc)
    mo = bpy.context.active_object; bpy.ops.object.shade_smooth()
    m, n, L = mat('moon'); bs = n['Principled BSDF']; bs.inputs['Roughness'].default_value = 0.95
    tx = n.new('ShaderNodeTexImage'); tx.image = img('moon_color.tif'); L.new(tx.outputs['Color'], bs.inputs['Base Color'])
    hd = n.new('ShaderNodeTexImage'); hd.image = img('ldem_16.tif', data=True)
    bump = n.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.35; bump.inputs['Distance'].default_value = 0.004
    L.new(hd.outputs['Color'], bump.inputs['Height']); L.new(bump.outputs['Normal'], bs.inputs['Normal'])
    mo.data.materials.append(m); mo.rotation_euler = rot; return mo

# ---------- the Shackleton rim: real LOLA topography (5 m/px, 16 x 16 km), 1 unit = 100 m ----------
U = 100.0
def shackleton(step=4):
    from PIL import Image
    d = np.array(Image.open(os.path.join(TEX, 'shackleton_5mpp.tif')), dtype=np.float32)[::step, ::step]     # rows: y from +1000 m down
    ny, nx = d.shape; px = 5.0 * step
    x0, y0 = -9000.0, 1000.0                                                                                  # polar stereographic, metres (GeoTIFF tie point)
    # far terrain beyond the patch: gentle procedural hills + the Moon's curvature, blended into the patch edges
    # Beyond the 16 km patch the rest of Shackleton is modelled from its real size (about 21 km across, floor ~4 km below the rim),
    # so its far rim casts the shadow that keeps the floor dark; gentle procedural hills + the Moon's curvature beyond that.
    CX, CY = 7700.0, -6400.0                                                                                  # crater centre (approx.)
    def far(X, Y):
        r = np.hypot(X - CX, Y - CY)
        bowl = np.interp(r, [0, 3300, 10300, 10800, 16000, 40000], [-2850, -2850, 1450, 1500, 700, 300])
        fr = np.vectorize(lambda x, y: noise.fractal(Vector((x / 7000.0, y / 7000.0, 0.37)), 1.0, 2.0, 6), otypes=[np.float32])
        h = fr(X, Y) * 420.0
        return bowl + h * np.clip((r - 9000) / 3000, 0.25, 1) - ((X + 1000) ** 2 + (Y + 7000) ** 2) / (2 * 1737400.0)
    xs = x0 + px * (np.arange(nx) + 0.5); ys = y0 - px * (np.arange(ny) + 0.5)
    X, Y = np.meshgrid(xs, ys)
    e = np.minimum.reduce([np.arange(nx)[None, :].repeat(ny, 0), (nx - 1 - np.arange(nx))[None, :].repeat(ny, 0),
                           np.arange(ny)[:, None].repeat(nx, 1), (ny - 1 - np.arange(ny))[:, None].repeat(nx, 1)]) / (0.08 * nx)
    wgt = np.clip(e, 0, 1); wgt = wgt * wgt * (3 - 2 * wgt)
    base = far(X, Y)
    Z = d * wgt + base * (1 - wgt)
    me = bpy.data.meshes.new('rim'); verts = np.stack([X / U, Y / U, Z / U], -1).reshape(-1, 3)
    ii = np.arange(ny * nx).reshape(ny, nx); q = np.stack([ii[:-1, :-1], ii[1:, :-1], ii[1:, 1:], ii[:-1, 1:]], -1).reshape(-1, 4)
    me.vertices.add(len(verts)); me.vertices.foreach_set('co', verts.astype(np.float32).ravel())
    me.loops.add(q.size); me.loops.foreach_set('vertex_index', q.astype(np.int32).ravel())
    me.polygons.add(len(q)); me.polygons.foreach_set('loop_start', (np.arange(len(q)) * 4).astype(np.int32)); me.polygons.foreach_set('loop_total', np.full(len(q), 4, np.int32))
    me.update(); me.validate()
    me.polygons.foreach_set('use_smooth', np.ones(len(q), bool))
    ob = bpy.data.objects.new('rim', me); sc.collection.objects.link(ob)
    # an outer ring of far terrain to the horizon (hidden under the patch)
    N = 700; R = 60000.0; g = np.linspace(-R, R, N); GX, GY = np.meshgrid(g + -1000, g + -7000)
    inside = (GX > x0 + 800) & (GX < x0 + nx * px - 800) & (GY < y0 - 800) & (GY > y0 - ny * px + 800)
    GZ = far(GX, GY) - inside * 900.0
    me2 = bpy.data.meshes.new('far'); v2 = np.stack([GX / U, GY / U, GZ / U], -1).reshape(-1, 3)
    i2 = np.arange(N * N).reshape(N, N); q2 = np.stack([i2[:-1, :-1], i2[:-1, 1:], i2[1:, 1:], i2[1:, :-1]], -1).reshape(-1, 4)
    me2.vertices.add(len(v2)); me2.vertices.foreach_set('co', v2.astype(np.float32).ravel())
    me2.loops.add(q2.size); me2.loops.foreach_set('vertex_index', q2.astype(np.int32).ravel())
    me2.polygons.add(len(q2)); me2.polygons.foreach_set('loop_start', (np.arange(len(q2)) * 4).astype(np.int32)); me2.polygons.foreach_set('loop_total', np.full(len(q2), 4, np.int32))
    me2.update(); me2.validate(); me2.polygons.foreach_set('use_smooth', np.ones(len(q2), bool))
    ob2 = bpy.data.objects.new('far', me2); sc.collection.objects.link(ob2)
    # regolith: grey, rough, with procedural small craters and grain as bump (LOLA has no detail under 5 m)
    m, n, L = mat('regolith'); bs = n['Principled BSDF']; bs.inputs['Roughness'].default_value = 1.0
    tc = n.new('ShaderNodeTexCoord')
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.6; nz.inputs['Detail'].default_value = 8; L.new(tc.outputs['Object'], nz.inputs['Vector'])
    ramp = n.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (0.075, 0.072, 0.068, 1); ramp.color_ramp.elements[1].color = (0.2, 0.195, 0.185, 1)
    L.new(nz.outputs['Fac'], ramp.inputs['Fac']); L.new(ramp.outputs['Color'], bs.inputs['Base Color'])
    vor = n.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 3.0; L.new(tc.outputs['Object'], vor.inputs['Vector'])
    vr = n.new('ShaderNodeMapRange'); vr.inputs['From Min'].default_value = 0.0; vr.inputs['From Max'].default_value = 0.35; L.new(vor.outputs['Distance'], vr.inputs['Value'])
    g2 = n.new('ShaderNodeTexNoise'); g2.inputs['Scale'].default_value = 90; g2.inputs['Detail'].default_value = 6; L.new(tc.outputs['Object'], g2.inputs['Vector'])
    add = n.new('ShaderNodeMath'); add.operation = 'MULTIPLY_ADD'; add.inputs[1].default_value = 0.25
    L.new(g2.outputs['Fac'], add.inputs[0]); L.new(vr.outputs['Result'], add.inputs[2])
    g3 = n.new('ShaderNodeTexNoise'); g3.inputs['Scale'].default_value = 700; g3.inputs['Detail'].default_value = 4; L.new(tc.outputs['Object'], g3.inputs['Vector'])
    add2 = n.new('ShaderNodeMath'); add2.operation = 'MULTIPLY_ADD'; add2.inputs[1].default_value = 0.08; L.new(g3.outputs['Fac'], add2.inputs[0]); L.new(add.outputs['Value'], add2.inputs[2])
    bump = n.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.5; bump.inputs['Distance'].default_value = 0.002
    L.new(add2.outputs['Value'], bump.inputs['Height']); L.new(bump.outputs['Normal'], bs.inputs['Normal'])
    ob.data.materials.append(m); ob2.data.materials.append(m)
    return lambda x, y: float(d[int(np.clip((y0 - y) / px, 0, ny - 1)), int(np.clip((x - x0) / px, 0, nx - 1))]) / U   # ground height (units) at metres x, y

def camera(loc, look, lens, fstop=None, focus=None):
    c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(c); sc.camera = c
    c.data.lens = lens; c.data.clip_start = 0.001; c.data.clip_end = 5000; c.location = loc
    c.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if fstop: c.data.dof.use_dof = True; c.data.dof.aperture_fstop = fstop; c.data.dof.focus_distance = focus
    return c

def azel(az, el):   # a direction from the azimuth (degrees from +Y toward +X) and elevation
    a, e = math.radians(az), math.radians(el)
    return Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))

def earthshine(energy=0.02):   # a faint shadowless fill (scattered light and earthshine): shadowed ground reads as very dark, not as a black screen
    l = add_sun(azel(0, 35), energy); l.data.color = (0.6, 0.75, 1.0); l.data.angle = math.radians(2); l.data.use_shadow = False; return l

if SHOT == 'space':
    # Beat 1 (t ~ 1.5 s): just above Earth, the Moon hangs ahead. Distances and sizes compressed (not to scale).
    SUN = Vector((0.8, -0.35, 0.45)).normalized(); add_sun(SUN, 6.0)
    earth_globe(10.0, (0, 0, 0), (math.radians(-60), 0, math.radians(170)))
    moon_globe(2.73, (-4, 38, 18.2), (0, 0, math.radians(95)))
    camera((0, 0, 11.2), (0, 30, 11.2 - 30 * math.tan(math.radians(6))), 24)
elif SHOT == 'crater':
    # Beat 3 (t ~ 10.5 s): high over the inside of Shackleton (real LOLA heights), looking back at its rim. The sun is 1.5 degrees up
    # behind the rim: the crest glows, the crater's inner wall and floor stay in shadow.
    add_sun(azel(70, 1.5), 60.0); earthshine(0.8)   # a grazing sun: strong, as a camera exposing for the lit ground would see it
    h = shackleton(2)
    camera((17500 / U, -11500 / U, 4200 / U), (1500 / U, -5200 / U, -1800 / U), 24)
elif SHOT == 'rim':
    # Beat 4 (t ~ 16 s): on the sunlit crest of Shackleton's rim, a lander-sized laser printer lays blocks (animation of a lab result);
    # Earth sits low on the horizon at its true apparent size.
    add_sun(azel(165, 1.5), 15.0); earthshine(0.06)   # the sun's azimuth is picked where the LOLA horizon from this point is below 1.5 degrees
    h = shackleton(1)
    px, py = -2560.0, -5502.0                                       # a crest point of the rim (LOLA)
    gz = h(px, py)
    EARTH_AZ, EARTH_EL = 4.0, 2.2
    earth_globe(63.71, tuple(Vector((px / U, py / U, gz)) + azel(EARTH_AZ, EARTH_EL) * 3844.0), (math.radians(-10), 0, math.radians(150)))   # true size and distance
    blk, _, _ = mat('block'); b = blk.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0.07, 0.066, 0.062, 1); b.inputs['Roughness'].default_value = 0.9
    white, _, _ = mat('white'); b = white.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0.35, 0.35, 0.34, 1); b.inputs['Roughness'].default_value = 0.5; b.inputs['Metallic'].default_value = 0.0
    foil, _, _ = mat('foil'); b = foil.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0.42, 0.3, 0.12, 1); b.inputs['Metallic'].default_value = 0.2; b.inputs['Roughness'].default_value = 0.45
    bn = blk.node_tree.nodes; bz = bn.new('ShaderNodeTexNoise'); bz.inputs['Scale'].default_value = 4000; bz.inputs['Detail'].default_value = 6
    bb = bn.new('ShaderNodeBump'); bb.inputs['Strength'].default_value = 0.6; bb.inputs['Distance'].default_value = 0.0002
    blk.node_tree.links.new(bz.outputs['Fac'], bb.inputs['Height']); blk.node_tree.links.new(bb.outputs['Normal'], bn['Principled BSDF'].inputs['Normal'])
    WALL_R, BL, BW, BH = 0.07, 0.0062, 0.003, 0.0026                # a 7 m arc of 0.6 m blocks (animation)
    wall_c = Vector((px / U, py / U, gz))
    base_z = max(h(px + math.sin(math.radians(-60 + k * 4)) * WALL_R * U, py + math.cos(math.radians(-60 + k * 4)) * WALL_R * U) for k in range(31))
    for row in range(4):
        for k in range(30):
            if row == 3 and k > 19: continue                           # the top course is still being printed
            a = math.radians(-60 + k * 4.1 + (row % 2) * 2.05)
            p = wall_c + Vector((math.sin(a) * WALL_R, math.cos(a) * WALL_R, 0))
            bpy.ops.mesh.primitive_cube_add(size=1, location=(p.x, p.y, base_z + BH * (row + 0.5) - 0.001))
            c = bpy.context.active_object; c.scale = (BL * 0.97, BW, BH * 0.96); c.rotation_euler = (0, 0, -a)
            bev = c.modifiers.new('b', 'BEVEL'); bev.width = 0.0003; bev.segments = 2; c.data.materials.append(blk)
    a = math.radians(-60 + 20 * 4.1 + 2.05); tip = wall_c + Vector((math.sin(a) * WALL_R, math.cos(a) * WALL_R, 0))
    top = base_z + BH * 4 - 0.001
    head = Vector((tip.x, tip.y, top + 0.016))
    bpy.ops.mesh.primitive_cube_add(size=1, location=tuple(head + Vector((0, 0, 0.004)))); o = bpy.context.active_object; o.scale = (0.012, 0.012, 0.008); o.data.materials.append(foil)
    for sx in (-1, 1):
        for sy in (-1, 1):
            bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.0004, depth=0.03, location=(head.x + sx * 0.008, head.y + sy * 0.008, (head.z + base_z - 0.001) / 2))
            bpy.context.active_object.data.materials.append(white)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.0012, depth=0.004, location=(head.x, head.y, head.z - 0.001)); bpy.context.active_object.data.materials.append(white)
    glow, n, L = mat('beam'); n.clear(); em = n.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1.0, 0.55, 0.2, 1); em.inputs['Strength'].default_value = 80
    o = n.new('ShaderNodeOutputMaterial'); L.new(em.outputs['Emission'], o.inputs['Surface'])
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.00012, depth=head.z - 0.003 - top, location=(tip.x, tip.y, (head.z - 0.003 + top) / 2)); bpy.context.active_object.data.materials.append(glow)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0006, location=(tip.x, tip.y, top)); bpy.context.active_object.data.materials.append(glow)
    pl = bpy.data.objects.new('hot', bpy.data.lights.new('hot', 'POINT')); pl.data.energy = 0.004; pl.data.color = (1, 0.6, 0.3); pl.data.shadow_soft_size = 0.0005
    pl.location = (tip.x, tip.y, top + 0.0015); sc.collection.objects.link(pl)
    look = azel(EARTH_AZ, 0.6)
    camp = wall_c - look * 0.30 + Vector((0.03, 0, 0)); camp.z = h(camp.x * U, camp.y * U) + 0.02
    camera(tuple(camp), tuple(camp + look * 10), 70, fstop=800,   # 1 unit = 100 m, so f/800 here is about f/8 at real scale
           focus=(Vector((tip.x, tip.y, top)) - camp).length)


# =====================================================================================================================
# The Reel: four segments on one timeline (seconds). The narration timing lives in moonbase.mjs (LINES[i].at); keep in step.
# A 0.0-9.0 space: Earth -> the Moon -> across the terminator into night -> over the south pole
# B 8.6-14.5 Shackleton: from high over the pole down into the dark crater        (dissolve A->B at 8.6-9.0)
# C 14.1-21.0 the lab (Earth): the water rig in a vacuum chamber, then a laser printing blocks of fake Moon soil
# D 20.6-29.8 the rim: Orion passes overhead, then a slow push in on Earth on the horizon
# =====================================================================================================================
FPS = 24
SEGS = {'A': (0.0, 9.0), 'B': (8.6, 14.5), 'C': (14.1, 21.0), 'D': (20.6, 29.8)}
F = lambda t: 1 + round(t * FPS)

def smooth(u): u = min(1.0, max(0.0, u)); return u * u * u * (u * (u * 6 - 15) + 10)
def track(keys, t):
    """Catmull-Rom through (time, Vector) keys, with eased time inside each span."""
    ts = [k[0] for k in keys]
    if t <= ts[0]: return keys[0][1].copy()
    if t >= ts[-1]: return keys[-1][1].copy()
    i = max(j for j in range(len(ts) - 1) if ts[j] <= t)
    u = (t - ts[i]) / (ts[i + 1] - ts[i])
    p0 = keys[max(0, i - 1)][1]; p1 = keys[i][1]; p2 = keys[i + 1][1]; p3 = keys[min(len(keys) - 1, i + 2)][1]
    u2, u3 = u * u, u * u * u
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u2 + (-p0 + 3 * p1 - 3 * p2 + p3) * u3)

def animate_camera(cam, t0, t1, pos, look, lens=None, roll=None):
    """Bakes a camera path (functions of t) into keyframes on every frame: exact, and motion blur follows it."""
    for f in range(F(t0), F(t1) + 1):
        t = (f - 1) / FPS; p = pos(t); q = look(t)
        cam.location = p; cam.keyframe_insert('location', frame=f)
        r = (q - p).to_track_quat('-Z', 'Y').to_euler('XYZ')
        if roll: r.rotate_axis('Z', math.radians(roll(t)))
        cam.rotation_euler = r; cam.keyframe_insert('rotation_euler', frame=f)
        if lens: cam.data.lens = lens(t); cam.data.keyframe_insert('lens', frame=f)

def lerp(a, b, u): return a + (b - a) * u

if SEG:
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.3
    sc.render.use_persistent_data = True            # the heavy terrain is built once and kept between frames
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.03
    T0, T1 = SEGS[SEG]
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.clip_start = 0.002; cam.data.clip_end = 20000; cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 36

if SEG == 'A':
    SUN = Vector((0.9, -0.43, 0.06)).normalized(); add_sun(SUN, 6.0)
    earth_globe(10.0, (0, 0, 0), (math.radians(-60), 0, math.radians(170)))
    M = Vector((-4, 38, 18.2)); RM = 2.73
    moon_globe(RM, tuple(M), (0, 0, math.radians(95)))
    def on(d, r): return M + Vector(d).normalized() * r
    # day side -> terminator -> night side -> over the south pole (the pole sits on the terminator, as it really does)
    K = [(0.0, Vector((0, 0, 11.2))), (2.2, Vector((-0.6, 10, 13.6))), (4.4, on((0.75, -0.62, 0.22), 6.2)),
         (6.2, on((0.3, -0.92, -0.05), 3.35)), (7.6, on((-0.28, -0.86, -0.42), 3.2)), (9.0, on((-0.04, -0.3, -0.95), 3.6))]
    def look(t):
        a = M + Vector((0, 0, 0)) if t < 4.4 else None
        if t < 4.4:
            return lerp(Vector((0, 30, 11.2 - 30 * math.tan(math.radians(6)))), M, smooth(t / 3.0))
        ahead = track(K, min(9.0, t + 0.7)); d = (ahead - M).normalized()
        grd = M + d * RM                                                     # the ground ahead
        pole = M + Vector((0, 0, -RM))
        return lerp(grd, pole, smooth((t - 7.2) / 1.8))
    animate_camera(cam, T0, T1, lambda t: track(K, t), look, lens=lambda t: lerp(24, 30, smooth((t - 3) / 4)))

elif SEG == 'B':
    add_sun(azel(70, 1.5), 60.0); earthshine(0.8)
    h = shackleton(2)
    C0 = Vector((7700 / U, -6400 / U, 0))                                    # Shackleton's centre
    K = [(8.6, Vector((7000 / U, -16000 / U, 34000 / U))), (10.6, Vector((19000 / U, -14000 / U, 9000 / U))),
         (12.4, Vector((16000 / U, -9500 / U, 3200 / U))), (14.5, Vector((9800 / U, -6800 / U, 200 / U)))]
    L = [(8.6, C0 + Vector((0, 8, -28))), (10.6, Vector((1500 / U, -5600 / U, -1800 / U))),
         (12.4, Vector((1500 / U, -5200 / U, -1800 / U))), (14.5, Vector((5200 / U, -6300 / U, -2850 / U)))]
    animate_camera(cam, T0, T1, lambda t: track(K, t), lambda t: track(L, t), lens=lambda t: 24)

elif SEG == 'C':
    # The lab (1 unit = 1 m). What's shown stands for the two lab results in posts #8 (LUWEX: water extracted from icy
    # simulant in a vacuum chamber) and #369 (a laser printing blocks of simulant). Simplified; not the real rigs.
    sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.0
    sc.world.node_tree.nodes['Background.001'].inputs['Strength'].default_value = 0.0
    def pbr(name, col, rough, metal=0.0, bump=0.0, scale=40.0):
        m, n, L = mat(name); b = n['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1)
        b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
        if bump:
            tz = n.new('ShaderNodeTexNoise'); tz.inputs['Scale'].default_value = scale; tz.inputs['Detail'].default_value = 8
            bb = n.new('ShaderNodeBump'); bb.inputs['Strength'].default_value = bump; bb.inputs['Distance'].default_value = 0.002
            L.new(tz.outputs['Fac'], bb.inputs['Height']); L.new(bb.outputs['Normal'], b.inputs['Normal'])
        return m
    steel = pbr('steel', (0.62, 0.63, 0.65), 0.28, 1.0, 0.05, 300)
    brushed = pbr('brushed', (0.5, 0.5, 0.52), 0.42, 1.0, 0.1, 900)
    bench = pbr('bench', (0.035, 0.037, 0.04), 0.6)
    regol = pbr('regolith-sim', (0.11, 0.105, 0.1), 0.95, 0.0, 0.9, 2200)
    block = pbr('printed', (0.085, 0.08, 0.076), 0.8, 0.0, 0.7, 1400)
    frost = pbr('frost', (0.75, 0.8, 0.86), 0.5, 0.0, 0.6, 3000)
    glass, gn, gl = mat('glass'); gn.remove(gn['Principled BSDF']); gg = gn.new('ShaderNodeBsdfGlass'); gg.inputs['Roughness'].default_value = 0.02
    gl.new(gg.outputs['BSDF'], gn['Material Output'].inputs['Surface'])
    def box(loc, size, m, bevel=0.002, rot=(0, 0, 0)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.active_object; o.scale = size; o.rotation_euler = rot
        if bevel: bv = o.modifiers.new('b', 'BEVEL'); bv.width = bevel; bv.segments = 3; bv.limit_method = 'NONE'
        o.data.materials.append(m); return o
    def cyl(loc, r, d, m, rot=(0, 0, 0), v=64, bevel=0.0):
        bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=d, location=loc, rotation=rot); o = bpy.context.active_object
        if bevel: bv = o.modifiers.new('b', 'BEVEL'); bv.width = bevel; bv.segments = 3
        bpy.ops.object.shade_smooth(); o.data.materials.append(m); return o
    box((0, 0, -0.03), (3.0, 1.2, 0.06), bench, 0.004)
    # the vacuum chamber (left): a steel drum on its side, a round glass port, frost on a tray of icy simulant inside
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=0.24, depth=0.5, end_fill_type='NOTHING', location=(-0.55, 0.05, 0.24), rotation=(math.radians(90), 0, 0))
    dr = bpy.context.active_object; sol = dr.modifiers.new('s', 'SOLIDIFY'); sol.thickness = 0.012; bpy.ops.object.shade_smooth(); dr.data.materials.append(steel)
    cyl((-0.55, 0.3, 0.24), 0.245, 0.01, steel, (math.radians(90), 0, 0))                # the back cap
    bpy.ops.mesh.primitive_torus_add(major_radius=0.2, minor_radius=0.05, major_segments=96, minor_segments=16, location=(-0.55, -0.205, 0.24), rotation=(math.radians(90), 0, 0))
    fl = bpy.context.active_object; fl.scale = (1, 1, 0.35); bpy.ops.object.shade_smooth(); fl.data.materials.append(brushed)   # the front flange
    for k in range(16):
        a = k * math.tau / 16; cyl((-0.55 + 0.255 * math.cos(a), -0.225, 0.24 + 0.255 * math.sin(a)), 0.008, 0.02, steel, (math.radians(90), 0, 0), 16)
    cyl((-0.55, -0.222, 0.24), 0.13, 0.012, glass, (math.radians(90), 0, 0))
    box((-0.55, -0.02, 0.14), (0.26, 0.2, 0.03), brushed, 0.003)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=80, y_subdivisions=60, size=1, location=(-0.55, -0.02, 0.158)); tr = bpy.context.active_object
    tr.scale = (0.24, 0.18, 1); dm = tr.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new('tray', 'CLOUDS'); tx.noise_scale = 0.03; dm.texture = tx; dm.strength = 0.012
    tr.data.materials.append(regol); tr.data.materials.append(frost)
    bpy.ops.object.shade_smooth()
    import random; random.seed(4)
    for k in range(140):                                                     # frost grains on the simulant
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=random.uniform(0.002, 0.005), location=(-0.55 + random.uniform(-0.11, 0.11), -0.02 + random.uniform(-0.08, 0.08), 0.166))
        bpy.context.active_object.data.materials.append(frost)
    cold = bpy.data.objects.new('cold', bpy.data.lights.new('cold', 'POINT')); cold.data.energy = 6.0; cold.data.color = (0.55, 0.75, 1.0); cold.data.shadow_soft_size = 0.05
    cold.location = (-0.55, 0.0, 0.33); sc.collection.objects.link(cold)
    cyl((-0.55, 0.32, 0.24), 0.03, 0.18, brushed, (math.radians(90), 0, 0), 32)          # the vacuum line out the back
    cyl((-0.55, 0.5, 0.24), 0.05, 0.05, steel, (math.radians(90), 0, 0), 32)
    # the printer (right): a gantry with a laser head, a build plate, and a stack of printed blocks, one being printed
    X0 = 0.55
    box((X0, 0.0, 0.01), (0.5, 0.4, 0.02), brushed, 0.002)
    for sx in (-1, 1):
        box((X0 + sx * 0.27, 0.15, 0.22), (0.03, 0.03, 0.44), steel, 0.003)
    box((X0, 0.15, 0.44), (0.58, 0.035, 0.035), steel, 0.003)
    BL, BW, BH = 0.06, 0.03, 0.02
    HEAD = Vector((X0 - 0.17 + 3 * (BL + 0.004) - 0.01, 0.0, 0.27))   # over the 4th block of the top course, the one being printed
    box(tuple(HEAD + Vector((0, 0, 0.05))), (0.07, 0.09, 0.11), brushed, 0.006)
    box((HEAD.x, 0.08, 0.36), (0.02, 0.14, 0.02), steel, 0.002)
    cyl(tuple(HEAD + Vector((0, 0, -0.015))), 0.016, 0.03, steel, v=32)
    for row in range(3):
        for k in range(6):
            if row == 2 and k > 2: continue
            box((X0 - 0.17 + k * (BL + 0.004) + (row % 2) * 0.03, 0.0, 0.02 + BH * (row + 0.5)), (BL, BW, BH * 0.96), block, 0.0015)
    top = 0.02 + BH * 2                                                      # the top course, being printed
    pool = Vector((HEAD.x, 0.0, top + 0.0005))
    glow, n, L2 = mat('melt'); n.clear(); em = n.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1.0, 0.42, 0.12, 1); em.inputs['Strength'].default_value = 40
    o = n.new('ShaderNodeOutputMaterial'); L2.new(em.outputs['Emission'], o.inputs['Surface'])
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.004, location=tuple(pool)); mp = bpy.context.active_object; mp.scale = (1, 1, 0.35); mp.data.materials.append(glow)
    beam, n, L2 = mat('beam'); n.clear(); em = n.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1.0, 0.5, 0.2, 1); em.inputs['Strength'].default_value = 25
    o = n.new('ShaderNodeOutputMaterial'); L2.new(em.outputs['Emission'], o.inputs['Surface'])
    cyl(((HEAD.x + pool.x) / 2, 0.0, (HEAD.z - 0.03 + pool.z) / 2), 0.0008, HEAD.z - 0.03 - pool.z, beam, v=12)
    # the trail being printed: a short glowing-to-dark strip behind the melt pool
    for k in range(10):
        m2, n2, L3 = mat(f'trail{k}'); n2.clear(); e2 = n2.new('ShaderNodeEmission'); e2.inputs['Color'].default_value = (1.0, 0.35, 0.1, 1); e2.inputs['Strength'].default_value = 20 * (1 - k / 10) ** 2
        o2 = n2.new('ShaderNodeOutputMaterial'); L3.new(e2.outputs['Emission'], o2.inputs['Surface'])
        box((pool.x - 0.004 - k * 0.004, 0.0, top + 0.001), (0.004, BW * 0.9, 0.002), m2, 0)
    hot = bpy.data.objects.new('hot', bpy.data.lights.new('hot', 'POINT')); hot.data.energy = 1.2; hot.data.color = (1, 0.5, 0.2); hot.data.shadow_soft_size = 0.002
    hot.location = tuple(pool + Vector((0, -0.004, 0.006))); sc.collection.objects.link(hot)
    # the lab light: a soft key from above-left, a cold rim from behind, darkness beyond
    key = bpy.data.objects.new('key', bpy.data.lights.new('key', 'AREA')); key.data.energy = 35; key.data.size = 0.6; key.data.color = (1.0, 0.95, 0.9)
    key.location = (-0.6, -1.0, 1.6); key.rotation_euler = (Vector((0, 0, 0.1)) - Vector(key.location)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(key)
    rim = bpy.data.objects.new('rimlight', bpy.data.lights.new('rimlight', 'AREA')); rim.data.energy = 25; rim.data.size = 1.0; rim.data.color = (0.6, 0.72, 1.0)
    rim.location = (0.3, 1.6, 0.9); rim.rotation_euler = (Vector((0, 0, 0.1)) - Vector(rim.location)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(rim)
    box((0, 0.9, 0.8), (3.5, 0.02, 1.8), bench, 0)                          # the dark back wall
    cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 2.8
    K = [(14.1, Vector((-1.2, -1.15, 0.58))), (17.2, Vector((-0.6, -0.7, 0.36))), (18.2, Vector((0.2, -0.72, 0.22))), (21.0, Vector((0.52, -0.4, 0.12)))]
    Lk = [(14.1, Vector((-0.55, -0.1, 0.2))), (17.2, Vector((-0.55, -0.03, 0.17))), (18.2, Vector((0.5, 0.0, 0.08))), (21.0, pool)]
    animate_camera(cam, T0, T1, lambda t: track(K, t), lambda t: track(Lk, t), lens=lambda t: 40)
    for f in range(F(T0), F(T1) + 1):
        t = (f - 1) / FPS; cam.data.dof.focus_distance = (track(Lk, t) - track(K, t)).length; cam.data.dof.keyframe_insert('focus_distance', frame=f)

elif SEG == 'D':
    add_sun(azel(165, 1.5), 15.0); earthshine(0.3)
    h = shackleton(2)
    px, py = -2560.0, -5502.0; gz = h(px, py)
    EARTH_AZ, EARTH_EL = 4.0, 2.2
    EP = Vector((px / U, py / U, gz)) + azel(EARTH_AZ, EARTH_EL) * 3844.0
    earth_globe(63.71, tuple(EP), (math.radians(-10), 0, math.radians(150)))
    # Orion (simplified): the crew module cone, the service module and four solar array wings in an X
    orion = bpy.data.objects.new('orion', None); sc.collection.objects.link(orion)
    wh, _, _ = mat('o-white'); wh.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.8, 0.8, 0.78, 1)
    sv, _, _ = mat('o-sm'); sv.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.75, 0.75, 0.75, 1); sv.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0.6
    pn, _, _ = mat('o-panel'); b = pn.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0.02, 0.025, 0.07, 1); b.inputs['Metallic'].default_value = 0.6; b.inputs['Roughness'].default_value = 0.2
    def part(o, m):
        o.parent = orion; o.data.materials.append(m); return o
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=2.5, radius2=0.8, depth=3.3, location=(0, 0, 2.6)); part(bpy.context.active_object, wh)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=2.05, depth=4.0, location=(0, 0, -1.0)); part(bpy.context.active_object, sv)
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.5, radius2=1.0, depth=1.2, location=(0, 0, -3.6)); part(bpy.context.active_object, sv)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(math.cos(a) * 5.4, math.sin(a) * 5.4, -1.0)); o = bpy.context.active_object
        o.scale = (7.0, 2.0, 0.06); o.rotation_euler = (0, 0, a); part(o, pn)
    orion.scale = (0.012, 0.012, 0.012)                                     # 1 unit = 100 m: about 19 m across the wings
    base = Vector((px / U, py / U, gz + 0.018))
    # Orion crosses high in the sky (simplified: Artemis II's real flyby was far higher, over the far side)
    O0 = base + azel(-40, 55) * 2.0; O1 = base + azel(40, 48) * 2.0
    for f in range(F(T0), F(T1) + 1):
        t = (f - 1) / FPS; u = (t - 20.6) / 5.0
        orion.location = lerp(O0, O1, u); orion.keyframe_insert('location', frame=f)
        orion.rotation_euler = (math.radians(70), math.radians(20 + 10 * u), math.radians(-30)); orion.keyframe_insert('rotation_euler', frame=f)
    TZ = 26.2                                                                # from here: a pure zoom (frame re-use, see --plate)
    def pos(t):
        t = min(t, TZ)
        return base + Vector((0.004, -0.01, 0)) * smooth((t - 20.6) / 9.2) + Vector((0, 0, 0.004 * math.sin(t * 0.7)))
    def below(v, deg):   # a point the same way as v from the camera, but deg lower: the subject sits in the upper third, clear of the captions
        d = (v - base).normalized(); az = math.degrees(math.atan2(d.x, d.y)); el = math.degrees(math.asin(d.z))
        return base + azel(az, el - deg) * 100
    def look(t):
        sky = below(lerp(O0, O1, (t - 20.6) / 5.0), 13.0)
        hor = base + azel(EARTH_AZ, EARTH_EL - 4.8) * 100
        u = smooth((t - 24.2) / 2.0)
        return lerp(sky, hor, u) if u < 1 else hor
    def lens(t):
        return lerp(24, 60, smooth((t - 24.2) / 2.0)) if t < TZ else lerp(60, 85, smooth((t - TZ) / (29.8 - TZ)))
    animate_camera(cam, T0, T1, pos, look, lens=lens)

if SEG:
    os.makedirs(OUTD, exist_ok=True)
    STEP = opt('--step', 1); ONLY = opt('--only', 0)
    frames = [ONLY] if ONLY else list(range(F(T0), F(T1) + 1, STEP))
    import time
    if SEG == 'D' and not ONLY:
        # Frame re-use: after TZ the camera only zooms (60 -> 85 mm, no move), so one plate at lens 60 and 85/60 of the
        # resolution is rendered once and each frame is a centre crop of it, scaled down (never enlarged).
        fz = F(TZ); frames = [f for f in frames if f < fz]
        plate = os.path.join(OUTD, 'plate.png')
        if not os.path.exists(plate):
            sc.frame_set(fz); sc.render.use_motion_blur = False; k = 85 / 60
            sc.render.resolution_x, sc.render.resolution_y = round(1080 * k), round(1920 * k)
            sc.render.filepath = plate; bpy.ops.render.render(write_still=True)
            sc.render.resolution_x, sc.render.resolution_y = 1080, 1920; sc.render.use_motion_blur = True
        from PIL import Image
        P = Image.open(plate).convert('RGB'); PW, PH = P.size
        for f in range(fz, F(T1) + 1):
            fp = os.path.join(OUTD, f'f{f:04d}.png')
            if os.path.exists(fp): continue
            cw = PW * 60 / lens((f - 1) / FPS); ch = cw * PH / PW                 # lens 60 sees the whole plate; lens 85 a 1080-wide crop
            box_ = ((PW - cw) / 2, (PH - ch) / 2, (PW + cw) / 2, (PH + ch) / 2)
            P.resize((1080, 1920), Image.LANCZOS, box=box_).save(fp)
        print('plate frames', fz, F(T1), flush=True)
    for f in frames:
        fp = os.path.join(OUTD, f'f{f:04d}.png')
        if os.path.exists(fp) and not ONLY: continue
        t_ = time.time(); sc.frame_set(f); sc.render.filepath = fp; bpy.ops.render.render(write_still=True)
        print(f'frame {f} {time.time() - t_:.1f}s', flush=True)
    sys.exit(0)

sc.frame_set(1)
os.makedirs(OUTD, exist_ok=True)
sc.render.filepath = os.path.join(OUTD, f'moonbase-{SHOT}.png')
bpy.ops.render.render(write_still=True)
print('wrote', sc.render.filepath)
