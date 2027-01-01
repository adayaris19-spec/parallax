# "What if" 3D Reel: "Could we live on the Moon?" (moon-base v1) — a Blender (bpy) scene rendered headless with Cycles on CPU.
# Step 1 only: key-frame stills that prove the scenes (the beat sheet is docs/social/reels/moonbase-v1.md).
# Textures (public domain, NASA): CGI Moon Kit (SVS 4720: LROC colour, LOLA ldem_16), Blue Marble (SVS 3615),
# Deep Star Maps 2020 (SVS 4851), and real LOLA 5 m/pixel topography of the Shackleton crater rim (PGDA product 78, Site04).
# The printer, the blocks and the camera moves are animation.
# Usage: python3 tools/social-render/moonbase.py <tex dir> <out dir> --shot space|crater|rim [--samples S] [--scale P]
import bpy, math, sys, os
import numpy as np
from mathutils import Vector, noise

args = sys.argv[1:]
TEX, OUTD = args[0], args[1]
def opt(k, d):
    return type(d)(args[args.index(k) + 1]) if k in args else d
SHOT = opt('--shot', 'space')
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

sc.frame_set(1)
os.makedirs(OUTD, exist_ok=True)
sc.render.filepath = os.path.join(OUTD, f'moonbase-{SHOT}.png')
bpy.ops.render.render(write_still=True)
print('wrote', sc.render.filepath)
