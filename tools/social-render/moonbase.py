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
from mathutils import Vector, Matrix, Euler, noise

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

# ---------- the final look (compositor): bloom on bright highlights, a touch of lens dispersion, a gentle cinematic grade ----------
def grade(bloom=0.5, disp=0.012, warm=True):
    sc.render.compositor_device = 'CPU'                                     # headless: no GPU context
    ng = bpy.data.node_groups.new('grade', 'CompositorNodeTree'); sc.compositing_node_group = ng
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    N, Lk = ng.nodes, ng.links
    rl = N.new('CompositorNodeRLayers')
    gl = N.new('CompositorNodeGlare'); gl.inputs['Type'].default_value = 'Bloom'; gl.inputs['Quality'].default_value = 'High'
    gl.inputs['Threshold'].default_value = 0.9; gl.inputs['Strength'].default_value = bloom; gl.inputs['Size'].default_value = 0.6
    ld = N.new('CompositorNodeLensdist'); ld.inputs['Dispersion'].default_value = disp; ld.inputs['Distortion'].default_value = 0.0
    cb = N.new('CompositorNodeColorBalance')
    cb.inputs[6].default_value = (0.99, 1.0, 1.015, 1) if warm else (1, 1, 1, 1)      # gamma: slightly cool mids (lift untouched: space stays black)
    cb.inputs[8].default_value = (1.03, 1.0, 0.965, 1) if warm else (1, 1, 1, 1)      # gain: warm highlights
    out = N.new('NodeGroupOutput')
    Lk.new(rl.outputs['Image'], gl.inputs['Image']); Lk.new(gl.outputs['Image'], ld.inputs['Image'])
    Lk.new(ld.outputs['Image'], cb.inputs['Image']); Lk.new(cb.outputs['Image'], out.inputs[0])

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

def moon_globe(radius, loc, rot, hi=False):
    """CGI Moon Kit: LROC colour, LOLA elevation (ldem_16, km). hi: the 16k colour map, and the elevation as true-scale
    displacement on a dense sphere (so the limb and the terminator show real relief), plus the same as fine bump."""
    if hi:   # a dense lat-long sphere built in numpy (primitive_uv_sphere_add takes minutes at this size)
        nu, nv = 1440, 720
        lon = (np.arange(nu + 1) / nu) * 2 * np.pi - np.pi; lat = (np.arange(nv + 1) / nv) * np.pi - np.pi / 2
        LO, LA = np.meshgrid(lon, lat)                                      # rows: south -> north; columns: lon -180 -> 180
        XYZ = np.stack([np.cos(LA) * np.cos(LO), np.cos(LA) * np.sin(LO), np.sin(LA)], -1) * radius
        UVg = np.stack([LO / (2 * np.pi) + 0.5, LA / np.pi + 0.5], -1)
        me = bpy.data.meshes.new('moon'); ii = np.arange((nv + 1) * (nu + 1)).reshape(nv + 1, nu + 1)
        q = np.stack([ii[:-1, :-1], ii[:-1, 1:], ii[1:, 1:], ii[1:, :-1]], -1).reshape(-1, 4)
        me.vertices.add(XYZ.size // 3); me.vertices.foreach_set('co', XYZ.astype(np.float32).ravel())
        me.loops.add(q.size); me.loops.foreach_set('vertex_index', q.astype(np.int32).ravel())
        me.polygons.add(len(q)); me.polygons.foreach_set('loop_start', (np.arange(len(q)) * 4).astype(np.int32)); me.polygons.foreach_set('loop_total', np.full(len(q), 4, np.int32))
        me.update(); me.validate(); me.polygons.foreach_set('use_smooth', np.ones(len(q), bool))
        uvl = me.uv_layers.new(name='UVMap'); uvl.data.foreach_set('uv', UVg.reshape(-1, 2)[q.ravel()].astype(np.float32).ravel())
        mo = bpy.data.objects.new('moon', me); sc.collection.objects.link(mo); mo.location = loc
    else:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=radius, location=loc)
        mo = bpy.context.active_object; bpy.ops.object.shade_smooth()
    if hi:   # displace each vertex along its normal by the LOLA height at its UV (numpy: a Displace modifier here takes minutes)
        from PIL import Image
        Hm = np.array(Image.open(os.path.join(TEX, 'ldem_16.tif')), dtype=np.float32)[::-1]     # km; rows from the south up, as UV v
        me = mo.data; nv = len(me.vertices); nl = len(me.loops)
        co = np.empty(nv * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        uv = np.empty(nl * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
        vi = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', vi)
        vuv = np.zeros((nv, 2), np.float32); vuv[vi] = uv
        hh, ww = Hm.shape
        hk = Hm[np.clip((vuv[:, 1] * hh).astype(int), 0, hh - 1), np.clip((vuv[:, 0] * ww).astype(int), 0, ww - 1)]
        co *= (1 + hk / 1737.4)[:, None]                                    # true scale, not exaggerated
        me.vertices.foreach_set('co', co.ravel()); me.update()
    m, n, L = mat('moon'); bs = n['Principled BSDF']; bs.inputs['Roughness'].default_value = 0.95
    tx = n.new('ShaderNodeTexImage'); tx.image = img('moon_color16k.tif' if hi else 'moon_color.tif'); L.new(tx.outputs['Color'], bs.inputs['Base Color'])
    hd = n.new('ShaderNodeTexImage'); hd.image = img('ldem_16.tif', data=True)
    bump = n.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.35; bump.inputs['Distance'].default_value = 0.004
    L.new(hd.outputs['Color'], bump.inputs['Height']); L.new(bump.outputs['Normal'], bs.inputs['Normal'])
    mo.data.materials.append(m); mo.rotation_euler = rot; return mo

# ---------- the Shackleton rim: real LOLA topography (5 m/px, 16 x 16 km), 1 unit = 100 m ----------
U = 100.0
def grid_mesh(name, X, Y, Z):
    ny, nx = X.shape
    me = bpy.data.meshes.new(name); v = np.stack([X / U, Y / U, Z / U], -1).reshape(-1, 3)
    ii = np.arange(ny * nx).reshape(ny, nx)
    q = np.stack([ii[:-1, :-1], ii[1:, :-1], ii[1:, 1:], ii[:-1, 1:]], -1).reshape(-1, 4)
    if Y[1, 0] > Y[0, 0]: q = q[:, ::-1]                                     # keep the normals pointing up
    me.vertices.add(len(v)); me.vertices.foreach_set('co', v.astype(np.float32).ravel())
    me.loops.add(q.size); me.loops.foreach_set('vertex_index', q.astype(np.int32).ravel())
    me.polygons.add(len(q)); me.polygons.foreach_set('loop_start', (np.arange(len(q)) * 4).astype(np.int32)); me.polygons.foreach_set('loop_total', np.full(len(q), 4, np.int32))
    me.update(); me.validate(); me.polygons.foreach_set('use_smooth', np.ones(len(q), bool))
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); return ob

def shackleton(step=4):
    """All real NASA LOLA heights: the 5 m Site04 patch of the west rim (PGDA product 78) inside the 20 m south polar map
    LDEM_875S_20M (PDS LOLA GDR, 87.5 S to the pole), which covers the whole crater and the land around it.
    Both are polar stereographic metres; they agree to within a few metres where they overlap."""
    from PIL import Image
    d = np.array(Image.open(os.path.join(TEX, 'shackleton_5mpp.tif')), dtype=np.float32)[::step, ::step]     # rows: y from +1000 m down
    ny, nx = d.shape; px = 5.0 * step
    x0, y0 = -9000.0, 1000.0                                                                                  # GeoTIFF tie point
    G = np.fromfile(os.path.join(TEX, 'ldem_875s_20m.img'), dtype='<i2').reshape(7584, 7584).astype(np.float32) * 0.5
    def far(X, Y):                                                           # bilinear in the 20 m map, minus the Moon's curvature
        sx = X / 20.0 + 3791.5 - 0.5; ly = 3791.5 - Y / 20.0 - 0.5
        i0 = np.clip(np.floor(ly).astype(int), 0, 7582); j0 = np.clip(np.floor(sx).astype(int), 0, 7582)
        fy = np.clip(ly - i0, 0, 1); fx = np.clip(sx - j0, 0, 1)
        z = (G[i0, j0] * (1 - fx) * (1 - fy) + G[i0, j0 + 1] * fx * (1 - fy) + G[i0 + 1, j0] * (1 - fx) * fy + G[i0 + 1, j0 + 1] * fx * fy)
        return z - ((X + 1000) ** 2 + (Y + 7000) ** 2) / (2 * 1737400.0)
    curv = lambda X, Y: ((X + 1000) ** 2 + (Y + 7000) ** 2) / (2 * 1737400.0)
    xs = x0 + px * (np.arange(nx) + 0.5); ys = y0 - px * (np.arange(ny) + 0.5)
    X, Y = np.meshgrid(xs, ys)
    e = np.minimum.reduce([np.arange(nx)[None, :].repeat(ny, 0), (nx - 1 - np.arange(nx))[None, :].repeat(ny, 0),
                           np.arange(ny)[:, None].repeat(nx, 1), (ny - 1 - np.arange(ny))[:, None].repeat(nx, 1)]) / (0.05 * nx)
    wgt = np.clip(e, 0, 1); wgt = wgt * wgt * (3 - 2 * wgt)
    Z = (d - curv(X, Y)) * wgt + far(X, Y) * (1 - wgt)
    ob = grid_mesh('rim', X, Y, Z)
    PX0, PX1, PY0, PY1 = x0, x0 + nx * px, y0 - ny * px, y0
    def sink(GX, GY, bx0, bx1, by0, by1):   # lower a coarser mesh under a finer one: a little in the overlap, a lot well inside it
        inb = (GX > bx0 + 60) & (GX < bx1 - 60) & (GY > by0 + 60) & (GY < by1 - 60)   # inset, so no groove shows just outside the finer mesh
        deep = (GX > bx0 + 800) & (GX < bx1 - 800) & (GY > by0 + 800) & (GY < by1 - 800)
        return inb * 4.0 + deep * 900.0
    # the whole crater at the map's own 20 m
    CX, CY = 7700.0, -6400.0
    M0 = 17000.0; gm = np.arange(-M0, M0, 20.0) + 10.0; MX, MY = np.meshgrid(gm + CX, gm[::-1] + CY)
    ob_m = grid_mesh('crater', MX, MY, far(MX, MY) - sink(MX, MY, PX0, PX1, PY0, PY1))
    # the land around it to the horizon, 100 m
    R = 70000.0; g = np.arange(-R, R, 100.0) + 50.0; GX, GY = np.meshgrid(g + CX, g[::-1] + CY)
    ob2 = grid_mesh('far', GX, GY, far(GX, GY) - sink(GX, GY, CX - M0, CX + M0, CY - M0, CY + M0))
    def ground(x, y):                                                        # the true surface height (metres) at x, y
        if PX0 < x < PX1 and PY0 < y < PY1:
            return float(Z[int(np.clip((y0 - y) / px, 0, ny - 1)), int(np.clip((x - x0) / px, 0, nx - 1))])
        return float(far(np.array([x]), np.array([y]))[0])
    shackleton.ground = ground
    # regolith: grey, rough, with procedural small craters and grain as bump (LOLA has no detail under 5 m)
    m, n, L = mat('regolith'); bs = n['Principled BSDF']; bs.inputs['Roughness'].default_value = 1.0
    tc = n.new('ShaderNodeTexCoord')
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.6; nz.inputs['Detail'].default_value = 8; L.new(tc.outputs['Object'], nz.inputs['Vector'])
    ramp = n.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (0.075, 0.072, 0.068, 1); ramp.color_ramp.elements[1].color = (0.2, 0.195, 0.185, 1)
    L.new(nz.outputs['Fac'], ramp.inputs['Fac'])
    # steeper slopes show fresher, brighter regolith (as in LRO images of crater walls); flats are darker and more weathered
    gn_ = n.new('ShaderNodeNewGeometry'); sz = n.new('ShaderNodeSeparateXYZ'); L.new(gn_.outputs['Normal'], sz.inputs['Vector'])
    sl_ = n.new('ShaderNodeMapRange'); sl_.inputs['From Min'].default_value = 0.98; sl_.inputs['From Max'].default_value = 0.8; L.new(sz.outputs['Z'], sl_.inputs['Value'])
    fresh = n.new('ShaderNodeMix'); fresh.data_type = 'RGBA'; fresh.inputs['B'].default_value = (0.26, 0.25, 0.24, 1)
    fm = n.new('ShaderNodeMath'); fm.operation = 'MULTIPLY'; fm.inputs[1].default_value = 0.55; L.new(sl_.outputs['Result'], fm.inputs[0]); L.new(fm.outputs['Value'], fresh.inputs['Factor'])
    L.new(ramp.outputs['Color'], fresh.inputs['A']); L.new(fresh.outputs['Result'], bs.inputs['Base Color'])
    vor = n.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 3.0; L.new(tc.outputs['Object'], vor.inputs['Vector'])
    vr = n.new('ShaderNodeMapRange'); vr.inputs['From Min'].default_value = 0.0; vr.inputs['From Max'].default_value = 0.35; L.new(vor.outputs['Distance'], vr.inputs['Value'])
    g2 = n.new('ShaderNodeTexNoise'); g2.inputs['Scale'].default_value = 90; g2.inputs['Detail'].default_value = 6; L.new(tc.outputs['Object'], g2.inputs['Vector'])
    add = n.new('ShaderNodeMath'); add.operation = 'MULTIPLY_ADD'; add.inputs[1].default_value = 0.25
    L.new(g2.outputs['Fac'], add.inputs[0]); L.new(vr.outputs['Result'], add.inputs[2])
    g3 = n.new('ShaderNodeTexNoise'); g3.inputs['Scale'].default_value = 700; g3.inputs['Detail'].default_value = 4; L.new(tc.outputs['Object'], g3.inputs['Vector'])
    add2 = n.new('ShaderNodeMath'); add2.operation = 'MULTIPLY_ADD'; add2.inputs[1].default_value = 0.08; L.new(g3.outputs['Fac'], add2.inputs[0]); L.new(add.outputs['Value'], add2.inputs[2])
    bump = n.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.5; bump.inputs['Distance'].default_value = 0.002
    L.new(add2.outputs['Value'], bump.inputs['Height']); L.new(bump.outputs['Normal'], bs.inputs['Normal'])
    for o in (ob, ob_m, ob2): o.data.materials.append(m)
    return lambda x, y: ground(x, y) / U                                     # ground height (units) at metres x, y

def rocks(cx, cy, r_min, r_max, count, s_min, s_max, seed=3):
    """Boulders (procedural, not mapped: LOLA can't see objects this small). Six displaced base shapes, instanced, with
    power-law sizes and denser near the centre; each sits partly buried on the LOLA surface."""
    import random; rng = random.Random(seed)
    m, n, L = mat('rock'); b = n['Principled BSDF']; b.inputs['Roughness'].default_value = 0.95
    tc = n.new('ShaderNodeTexCoord'); nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 6; nz.inputs['Detail'].default_value = 10
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    ramp = n.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (0.035, 0.034, 0.033, 1); ramp.color_ramp.elements[1].color = (0.11, 0.105, 0.1, 1)
    L.new(nz.outputs['Fac'], ramp.inputs['Fac']); L.new(ramp.outputs['Color'], b.inputs['Base Color'])
    bb = n.new('ShaderNodeBump'); bb.inputs['Strength'].default_value = 0.7; L.new(nz.outputs['Fac'], bb.inputs['Height']); L.new(bb.outputs['Normal'], b.inputs['Normal'])
    bases = []
    for k in range(6):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0, location=(0, 0, -500))
        o = bpy.context.active_object
        for j, (kind, nsz, st) in enumerate((('VORONOI', 0.7, -0.5), ('VORONOI', 0.3, -0.18), ('CLOUDS', 0.12, 0.05))):
            t = bpy.data.textures.new(f'rk{k}{j}', kind); t.noise_scale = nsz
            if kind == 'VORONOI': t.distance_metric = 'DISTANCE'
            dm = o.modifiers.new(f'd{j}', 'DISPLACE'); dm.texture = t; dm.strength = st; dm.texture_coords = 'GLOBAL' if j else 'LOCAL'
            o.location = (k * 7.3, k * 3.1, -500)
        o.scale = (1.0, rng.uniform(0.55, 0.85), rng.uniform(0.35, 0.6))
        for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
        bpy.ops.object.shade_flat(); o.data.materials.append(m); o.hide_render = True; bases.append(o.data)   # faceted: angular, broken rock
    placed = 0
    while placed < count:
        rr = r_min + (r_max - r_min) * rng.random() ** 2; a = rng.uniform(0, math.tau)
        x, y = cx + rr * math.sin(a), cy + rr * math.cos(a)
        size = s_min * (s_max / s_min) ** (rng.random() ** 3)                 # mostly small, a few big
        o = bpy.data.objects.new('boulder', bases[placed % 6]); sc.collection.objects.link(o)
        o.scale = (size / U,) * 3; o.rotation_euler = (rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), rng.uniform(0, math.tau))
        o.location = (x / U, y / U, (shackleton.ground(x, y) - 0.3 * size) / U)
        placed += 1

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
    l = add_sun(azel(0, 35), energy); l.data.color = (0.6, 0.75, 1.0); l.data.angle = math.radians(25); return l   # soft shadows, so rocks in the dark still show their shape

if SHOT == 'space':
    # Beat 1 (t ~ 1.5 s): just above Earth, the Moon hangs ahead. Distances and sizes compressed (not to scale).
    SUN = Vector((0.8, -0.35, 0.45)).normalized(); add_sun(SUN, 6.0)
    earth_globe(10.0, (0, 0, 0), (math.radians(-60), 0, math.radians(170)))
    moon_globe(2.73, (-4, 38, 18.2), (0, 0, math.radians(95)))
    camera((0, 0, 11.2), (0, 30, 11.2 - 30 * math.tan(math.radians(6))), 24)
elif SHOT == 'crater':
    # Beat 3 (t ~ 10.5 s): high over the inside of Shackleton (real LOLA heights), looking back at its rim. The sun is 1.5 degrees up
    # behind the rim: the crest glows, the crater's inner wall and floor stay in shadow.
    add_sun(azel(70, 1.5), 60.0); earthshine(3.6)   # a grazing sun: strong, as a camera exposing for the lit ground would see it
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
    grade(bloom=0.8 if SEG == 'C' else 0.45)
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.3
    sc.render.use_persistent_data = True            # the heavy terrain is built once and kept between frames
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.03
    T0, T1 = SEGS[SEG]
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.clip_start = 0.002; cam.data.clip_end = 20000; cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 36

if SEG == 'A':
    # The sun lights Earth's day side under the camera at the start. The Moon is turned so that its south pole still sits on
    # the terminator (as it really does), and the whole flyby path is turned with it.
    SUN = Vector((0.55, -0.45, 0.70)).normalized(); add_sun(SUN, 6.0)
    earth_globe(10.0, (0, 0, 0), (math.radians(-35), 0, math.radians(215)))
    M = Vector((-4, 38, 18.2)); RM = 2.73
    SUN0 = Vector((0.9, -0.43, 0.06)).normalized()                          # the v1 frame the path was designed in
    def frame(p_, s_):
        e1 = p_.normalized(); e2 = (s_ - e1 * s_.dot(e1)).normalized(); return Matrix((e1, e2, e1.cross(e2))).transposed()
    S_new = (Vector((0, 0, -1)) - SUN * Vector((0, 0, -1)).dot(SUN)).normalized()
    Q = frame(S_new, SUN) @ frame(Vector((0, 0, -1)), SUN0).transposed()
    mo = moon_globe(RM, tuple(M), (0, 0, math.radians(95)), hi=True)
    mo.rotation_euler = (Q.to_4x4() @ Euler((0, 0, math.radians(95))).to_matrix().to_4x4()).to_euler()
    def on(d, r): return M + (Q @ Vector(d)).normalized() * r
    K = [(0.0, Vector((0, 0, 11.2))), (2.2, Vector((-0.6, 10, 13.6))), (4.4, on((0.75, -0.62, 0.22), 6.2)),
         (6.2, on((0.3, -0.92, -0.05), 3.35)), (7.6, on((-0.28, -0.86, -0.42), 3.2)), (9.0, on((-0.04, -0.3, -0.95), 3.6))]
    POLE = M + S_new * RM
    def look(t):
        if t < 4.4:
            return lerp(Vector((0, 30, 11.2 - 30 * math.tan(math.radians(6)))), M, smooth(t / 3.0))
        ahead = track(K, min(9.0, t + 0.7)); d = (ahead - M).normalized()
        return lerp(M + d * RM, POLE, smooth((t - 7.2) / 1.8))
    animate_camera(cam, T0, T1, lambda t: track(K, t), look, lens=lambda t: lerp(24, 30, smooth((t - 3) / 4)))

elif SEG == 'B':
    add_sun(azel(70, 1.5), 60.0); earthshine(3.6)
    h = shackleton(2)
    rocks(7600, -6500, 0, 2200, 3000, 1.0, 12.0, seed=5)                    # the floor where segment B ends
    C0 = Vector((7700 / U, -6400 / U, 0))                                    # Shackleton's centre
    K = [(8.6, Vector((7000 / U, -16000 / U, 34000 / U))), (10.6, Vector((19000 / U, -14000 / U, 9000 / U))),
         (12.4, Vector((16000 / U, -9500 / U, 3200 / U))), (14.5, Vector((9000 / U, -6700 / U, (shackleton.ground(9000, -6700) + 170) / U)))]
    L = [(8.6, C0 + Vector((0, 8, -28))), (10.6, Vector((1500 / U, -5600 / U, -1800 / U))),
         (12.4, Vector((1500 / U, -5200 / U, -1800 / U))), (14.5, Vector((6600 / U, -6400 / U, shackleton.ground(6600, -6400) / U)))]
    animate_camera(cam, T0, T1, lambda t: track(K, t), lambda t: track(L, t), lens=lambda t: 24)

elif SEG == 'C':
    # The lab (1 unit = 1 m). What's shown stands for the two lab results in posts #8 (LUWEX: water extracted from icy
    # simulant in a vacuum chamber) and #369 (a laser printing blocks of simulant). Simplified; not the real rigs.
    sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.0
    sc.world.node_tree.nodes['Background.001'].inputs['Strength'].default_value = 0.0
    def pbr(name, col, rough, metal=0.0, bump=0.0, scale=40.0):
        m, n, L = mat(name); b = n['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1)
        b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
        tc = n.new('ShaderNodeTexCoord')
        gr = n.new('ShaderNodeTexNoise'); gr.inputs['Scale'].default_value = 7; gr.inputs['Detail'].default_value = 12; L.new(tc.outputs['Object'], gr.inputs['Vector'])
        rr = n.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = rough * 0.7; rr.inputs['To Max'].default_value = min(1, rough * 1.5 + 0.1)
        L.new(gr.outputs['Fac'], rr.inputs['Value']); L.new(rr.outputs['Result'], b.inputs['Roughness'])      # wear: uneven shine
        dk = n.new('ShaderNodeMix'); dk.data_type = 'RGBA'; dk.blend_type = 'MULTIPLY'; dk.inputs['Factor'].default_value = 0.18
        dk.inputs['A'].default_value = (*col, 1); L.new(gr.outputs['Fac'], dk.inputs['B']); L.new(dk.outputs['Result'], b.inputs['Base Color'])   # grime
        h_ = None
        if bump:
            tz = n.new('ShaderNodeTexNoise'); tz.inputs['Scale'].default_value = scale; tz.inputs['Detail'].default_value = 8; L.new(tc.outputs['Object'], tz.inputs['Vector']); h_ = tz.outputs['Fac']
        if metal > 0.5:                                                     # fine scratches on metal
            wv = n.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 60; wv.inputs['Distortion'].default_value = 12; wv.inputs['Detail'].default_value = 6
            L.new(tc.outputs['Object'], wv.inputs['Vector'])
            if h_ is not None:
                ad = n.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = 0.15; L.new(wv.outputs['Fac'], ad.inputs[0]); L.new(h_, ad.inputs[2]); h_ = ad.outputs['Value']
            else: h_ = wv.outputs['Fac']
        if h_ is not None:
            bb = n.new('ShaderNodeBump'); bb.inputs['Strength'].default_value = max(bump, 0.08); bb.inputs['Distance'].default_value = 0.002
            L.new(h_, bb.inputs['Height']); L.new(bb.outputs['Normal'], b.inputs['Normal'])
        return m
    steel = pbr('steel', (0.62, 0.63, 0.65), 0.28, 1.0, 0.05, 300)
    brushed = pbr('brushed', (0.5, 0.5, 0.52), 0.42, 1.0, 0.1, 900)
    bench = pbr('bench', (0.035, 0.037, 0.04), 0.6)
    regol = pbr('regolith-sim', (0.11, 0.105, 0.1), 0.95, 0.0, 0.9, 2200)
    block = pbr('printed', (0.085, 0.08, 0.076), 0.8, 0.0, 0.7, 1400)
    bn_ = block.node_tree.nodes; bl_ = block.node_tree.links
    lay = bn_.new('ShaderNodeTexWave'); lay.wave_type = 'BANDS'; lay.bands_direction = 'Z'; lay.inputs['Scale'].default_value = 90; lay.inputs['Distortion'].default_value = 1.5
    tcb = bn_.new('ShaderNodeTexCoord'); bl_.new(tcb.outputs['Object'], lay.inputs['Vector'])
    vo = bn_.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 400; bl_.new(tcb.outputs['Object'], vo.inputs['Vector'])
    mx = bn_.new('ShaderNodeMath'); mx.operation = 'MULTIPLY_ADD'; mx.inputs[1].default_value = 0.6; bl_.new(lay.outputs['Fac'], mx.inputs[0]); bl_.new(vo.outputs['Distance'], mx.inputs[2])
    bb2 = bn_.new('ShaderNodeBump'); bb2.inputs['Strength'].default_value = 0.8; bb2.inputs['Distance'].default_value = 0.0006
    bl_.new(mx.outputs['Value'], bb2.inputs['Height']); bl_.new(bb2.outputs['Normal'], bn_['Principled BSDF'].inputs['Normal'])   # printed layers, sintered grain
    frost = pbr('frost', (0.75, 0.8, 0.86), 0.5, 0.0, 0.6, 3000)
    glass, gn, gl = mat('glass'); gn.remove(gn['Principled BSDF']); gg = gn.new('ShaderNodeBsdfGlass'); gg.inputs['Roughness'].default_value = 0.02
    tcg = gn.new('ShaderNodeTexCoord'); smg = gn.new('ShaderNodeTexVoronoi'); smg.feature = 'SMOOTH_F1'; smg.inputs['Scale'].default_value = 45; smg.inputs['Smoothness'].default_value = 1.0
    gl.new(tcg.outputs['Object'], smg.inputs['Vector']); swl = gn.new('ShaderNodeTexWave'); swl.wave_type = 'RINGS'; swl.inputs['Scale'].default_value = 900; gl.new(tcg.outputs['Object'], swl.inputs['Vector'])
    fpm = gn.new('ShaderNodeMapRange'); fpm.inputs['From Min'].default_value = 0.25; fpm.inputs['From Max'].default_value = 0.1; gl.new(smg.outputs['Distance'], fpm.inputs['Value'])
    fpx = gn.new('ShaderNodeMath'); fpx.operation = 'MULTIPLY'; gl.new(fpm.outputs['Result'], fpx.inputs[0]); gl.new(swl.outputs['Fac'], fpx.inputs[1])
    fpr = gn.new('ShaderNodeMapRange'); fpr.inputs['To Min'].default_value = 0.01; fpr.inputs['To Max'].default_value = 0.22; gl.new(fpx.outputs['Value'], fpr.inputs['Value'])
    gl.new(fpr.outputs['Result'], gg.inputs['Roughness'])                  # fingerprints and smudges: ridged blobs of rougher glass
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
    dr = bpy.context.active_object; sol = dr.modifiers.new('s', 'SOLIDIFY'); sol.thickness = 0.012; bpy.ops.object.shade_smooth()
    ss_, sn3, sl3 = mat('stainless'); sb = sn3['Principled BSDF']; sb.inputs['Metallic'].default_value = 1.0; sb.inputs['Base Color'].default_value = (0.58, 0.58, 0.6, 1)
    sb.inputs['Anisotropic'].default_value = 0.75; sb.inputs['Anisotropic Rotation'].default_value = 0.25   # brushed around the drum
    tcs = sn3.new('ShaderNodeTexCoord'); mps = sn3.new('ShaderNodeMapping'); mps.inputs['Scale'].default_value = (3, 600, 3); sl3.new(tcs.outputs['Object'], mps.inputs['Vector'])
    nzs = sn3.new('ShaderNodeTexNoise'); nzs.inputs['Scale'].default_value = 1; nzs.inputs['Detail'].default_value = 8; sl3.new(mps.outputs['Vector'], nzs.inputs['Vector'])
    gs_ = sn3.new('ShaderNodeTexNoise'); gs_.inputs['Scale'].default_value = 9; gs_.inputs['Detail'].default_value = 10; sl3.new(tcs.outputs['Object'], gs_.inputs['Vector'])
    ads = sn3.new('ShaderNodeMath'); ads.operation = 'MULTIPLY_ADD'; ads.inputs[1].default_value = 0.12; sl3.new(nzs.outputs['Fac'], ads.inputs[0]); sl3.new(gs_.outputs['Fac'], ads.inputs[2])
    rms = sn3.new('ShaderNodeMapRange'); rms.inputs['To Min'].default_value = 0.12; rms.inputs['To Max'].default_value = 0.4; sl3.new(ads.outputs['Value'], rms.inputs['Value']); sl3.new(rms.outputs['Result'], sb.inputs['Roughness'])
    dr.data.materials.append(ss_)
    for yy in (-0.15, 0.08, 0.27):                                          # weld seams
        bpy.ops.mesh.primitive_torus_add(major_radius=0.246, minor_radius=0.004, major_segments=96, minor_segments=8, location=(-0.55, yy, 0.24), rotation=(math.radians(90), 0, 0))
        bpy.context.active_object.data.materials.append(ss_); bpy.ops.object.shade_smooth()
    for ang, yy in ((0.0, 0.0), (math.radians(150), 0.15), (math.radians(210), -0.05)):    # KF side ports with clamps
        ux, uz = math.cos(ang), math.sin(ang); pp = Vector((-0.55 + ux * 0.27, yy, 0.24 + uz * 0.27))
        cyl(tuple(pp), 0.025, 0.06, ss_, (0, math.radians(90), 0) if abs(ux) > 0.5 else (0, 0, 0), v=32)
        cyl(tuple(pp + Vector((ux * 0.035, 0, uz * 0.035))), 0.036, 0.012, steel, (0, math.radians(90), 0) if abs(ux) > 0.5 else (0, 0, 0), v=32, bevel=0.002)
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
    ano, an_, al_ = mat('anodised'); ab = an_['Principled BSDF']; ab.inputs['Metallic'].default_value = 1.0
    tca = an_.new('ShaderNodeTexCoord'); mpa = an_.new('ShaderNodeMapping'); mpa.inputs['Scale'].default_value = (400, 400, 6); al_.new(tca.outputs['Object'], mpa.inputs['Vector'])
    bru = an_.new('ShaderNodeTexNoise'); bru.inputs['Scale'].default_value = 1.0; bru.inputs['Detail'].default_value = 6; al_.new(mpa.outputs['Vector'], bru.inputs['Vector'])
    bro = an_.new('ShaderNodeMapRange'); bro.inputs['To Min'].default_value = 0.22; bro.inputs['To Max'].default_value = 0.34; al_.new(bru.outputs['Fac'], bro.inputs['Value']); al_.new(bro.outputs['Result'], ab.inputs['Roughness'])
    ab.inputs['Anisotropic'].default_value = 0.6                            # brushed along its height
    geo = an_.new('ShaderNodeNewGeometry'); pe = an_.new('ShaderNodeMapRange'); pe.inputs['From Min'].default_value = 0.52; pe.inputs['From Max'].default_value = 0.6
    al_.new(geo.outputs['Pointiness'], pe.inputs['Value'])
    cm = an_.new('ShaderNodeMix'); cm.data_type = 'RGBA'; cm.inputs['A'].default_value = (0.045, 0.047, 0.052, 1); cm.inputs['B'].default_value = (0.62, 0.62, 0.64, 1)
    al_.new(pe.outputs['Result'], cm.inputs['Factor']); al_.new(cm.outputs['Result'], ab.inputs['Base Color'])   # dark anodising, bare metal on the worn edges
    box(tuple(HEAD + Vector((0, 0, 0.05))), (0.07, 0.09, 0.11), ano, 0.006)
    for k in range(5):                                                      # cooling fins
        box((HEAD.x - 0.036, HEAD.y - 0.03 + k * 0.015, HEAD.z + 0.05), (0.006, 0.006, 0.09), ano, 0.001)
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
    rim = bpy.data.objects.new('rimlight', bpy.data.lights.new('rimlight', 'AREA')); rim.data.energy = 25; rim.data.size = 1.0; rim.data.color = (0.75, 0.82, 1.0)
    rim.location = (0.3, 1.6, 0.9); rim.rotation_euler = (Vector((0, 0, 0.1)) - Vector(rim.location)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(rim)
    box((0, 0.9, 0.8), (3.5, 0.02, 1.8), bench, 0)                          # the dark back wall
    # an optical breadboard top: dark anodised plate with a grid of tapped holes
    bbm, bbn, bbl = mat('breadboard'); pb = bbn['Principled BSDF']; pb.inputs['Base Color'].default_value = (0.02, 0.021, 0.024, 1); pb.inputs['Roughness'].default_value = 0.35; pb.inputs['Metallic'].default_value = 0.8
    vh = bbn.new('ShaderNodeTexVoronoi'); vh.feature = 'F1'; vh.inputs['Scale'].default_value = 40; vh.inputs['Randomness'].default_value = 0.0
    tch = bbn.new('ShaderNodeTexCoord'); bbl.new(tch.outputs['Object'], vh.inputs['Vector'])
    hs = bbn.new('ShaderNodeMapRange'); hs.inputs['From Min'].default_value = 0.08; hs.inputs['From Max'].default_value = 0.1; bbl.new(vh.outputs['Distance'], hs.inputs['Value'])
    bh = bbn.new('ShaderNodeBump'); bh.inputs['Strength'].default_value = 1.0; bh.inputs['Distance'].default_value = 0.002
    bbl.new(hs.outputs['Result'], bh.inputs['Height']); bbl.new(bh.outputs['Normal'], pb.inputs['Normal'])
    box((0, -0.05, 0.002), (2.6, 0.95, 0.004), bbm, 0.001)
    rub, _, _ = mat('cable'); rb = rub.node_tree.nodes['Principled BSDF']; rb.inputs['Base Color'].default_value = (0.015, 0.015, 0.017, 1); rb.inputs['Roughness'].default_value = 0.55
    org, _, _ = mat('cable-o'); ob_ = org.node_tree.nodes['Principled BSDF']; ob_.inputs['Base Color'].default_value = (0.5, 0.18, 0.03, 1); ob_.inputs['Roughness'].default_value = 0.5
    def cable(pts, r, m):
        cu = bpy.data.curves.new('cable', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 4
        sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
        for bp, pt in zip(sp.bezier_points, pts): bp.co = pt; bp.handle_left_type = bp.handle_right_type = 'AUTO'
        o = bpy.data.objects.new('cable', cu); sc.collection.objects.link(o); o.data.materials.append(m); return o
    cable([(-0.55, 0.52, 0.24), (-0.5, 0.7, 0.1), (-0.2, 0.8, 0.01), (0.3, 0.85, 0.02)], 0.018, rub)       # the vacuum hose to the pump
    cable([(HEAD.x, 0.15, 0.36), (HEAD.x - 0.05, 0.4, 0.5), (0.2, 0.7, 0.3), (-0.1, 0.85, 0.05)], 0.006, org)   # the laser's fibre
    cable([(X0 + 0.27, 0.16, 0.05), (X0 + 0.4, 0.5, 0.01), (0.9, 0.8, 0.01)], 0.004, rub)
    cable([(-0.78, 0.0, 0.08), (-0.95, 0.2, 0.01), (-1.1, 0.6, 0.01)], 0.004, rub)
    # a vacuum gauge on the chamber's top port
    cyl((-0.55, 0.05, 0.52), 0.012, 0.06, steel, v=24)
    cyl((-0.55, 0.05, 0.575), 0.035, 0.03, brushed, (math.radians(70), 0, 0), v=48, bevel=0.002)
    gface, gn_, gl_ = mat('gauge'); gb = gn_['Principled BSDF']; gb.inputs['Base Color'].default_value = (0.85, 0.85, 0.82, 1); gb.inputs['Roughness'].default_value = 0.3
    cyl((-0.55, 0.036, 0.58), 0.029, 0.004, gface, (math.radians(70), 0, 0), v=48)
    cyl((-0.55, 0.033, 0.58), 0.0015, 0.024, pbr('needle', (0.6, 0.05, 0.03), 0.4), (0, math.radians(90) + 0.6, 0), v=8)
    cyl((-0.55, 0.031, 0.581), 0.03, 0.002, glass, (math.radians(70), 0, 0), v=48)
    # frost creeping in from the rim of the port (inside the glass)
    fr_, fn_, fl_ = mat('port-frost'); fn_.remove(fn_['Principled BSDF'])
    tcf = fn_.new('ShaderNodeTexCoord'); gradf = fn_.new('ShaderNodeTexGradient'); gradf.gradient_type = 'SPHERICAL'
    mp_ = fn_.new('ShaderNodeMapping'); mp_.inputs['Scale'].default_value = (7.7, 7.7, 7.7); fl_.new(tcf.outputs['Object'], mp_.inputs['Vector']); fl_.new(mp_.outputs['Vector'], gradf.inputs['Vector'])
    nzf = fn_.new('ShaderNodeTexNoise'); nzf.inputs['Scale'].default_value = 60; nzf.inputs['Detail'].default_value = 10; fl_.new(tcf.outputs['Object'], nzf.inputs['Vector'])
    mixf = fn_.new('ShaderNodeMath'); mixf.operation = 'SUBTRACT'; fl_.new(nzf.outputs['Fac'], mixf.inputs[0]); fl_.new(gradf.outputs['Fac'], mixf.inputs[1])
    rmf = fn_.new('ShaderNodeMapRange'); rmf.inputs['From Min'].default_value = 0.05; rmf.inputs['From Max'].default_value = 0.35; fl_.new(mixf.outputs['Value'], rmf.inputs['Value'])
    df = fn_.new('ShaderNodeBsdfDiffuse'); df.inputs['Color'].default_value = (0.85, 0.9, 0.95, 1); trf = fn_.new('ShaderNodeBsdfTransparent'); mxf = fn_.new('ShaderNodeMixShader')
    fl_.new(rmf.outputs['Result'], mxf.inputs['Fac']); fl_.new(trf.outputs['BSDF'], mxf.inputs[1]); fl_.new(df.outputs['BSDF'], mxf.inputs[2]); fl_.new(mxf.outputs['Shader'], fn_['Material Output'].inputs['Surface'])
    cyl((-0.55, -0.214, 0.24), 0.13, 0.002, fr_, (math.radians(90), 0, 0), v=64)
    # a faint haze around the beam (an emissive volume: cheap, no scattering)
    hz, hn, hl = mat('haze'); hn.remove(hn['Principled BSDF']); ev = hn.new('ShaderNodeEmission'); ev.inputs['Color'].default_value = (1.0, 0.5, 0.2, 1); ev.inputs['Strength'].default_value = 0.0
    vb = hn.new('ShaderNodeVolumePrincipled'); vb.inputs['Density'].default_value = 0.0; vb.inputs['Emission Strength'].default_value = 6.0; vb.inputs['Emission Color'].default_value = (1.0, 0.5, 0.2, 1)
    hl.new(vb.outputs['Volume'], hn['Material Output'].inputs['Volume'])
    cyl(((HEAD.x + pool.x) / 2, 0.0, (HEAD.z - 0.03 + pool.z) / 2), 0.004, HEAD.z - 0.03 - pool.z, hz, v=16)
    # practical lights far behind, out of focus (status LEDs, a monitor): the room beyond
    for k, (x_, z_, col) in enumerate(((-1.2, 0.9, (0.2, 1.0, 0.4)), (-0.4, 1.1, (1.0, 0.5, 0.1)), (0.9, 0.7, (0.3, 0.6, 1.0)), (1.4, 1.0, (1.0, 1.0, 1.0)))):
        lm, ln_, ll_ = mat(f'led{k}'); ln_.clear(); e3 = ln_.new('ShaderNodeEmission'); e3.inputs['Color'].default_value = (*col, 1); e3.inputs['Strength'].default_value = 30
        o3 = ln_.new('ShaderNodeOutputMaterial'); ll_.new(e3.outputs['Emission'], o3.inputs['Surface'])
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.006, location=(x_, 0.88, z_)); bpy.context.active_object.data.materials.append(lm)
    # --- clutter, so it reads as a working lab (no text or logos anywhere) ---
    import random; rng = random.Random(21)
    tool = pbr('tool-steel', (0.32, 0.32, 0.34), 0.35, 1.0, 0.05, 500)
    for k in range(4):                                                      # hex keys lying on the breadboard
        x_, y_ = 0.32 + k * 0.035, -0.2 + rng.uniform(-0.02, 0.02); a_ = rng.uniform(-0.5, 0.5); ln = 0.05 + k * 0.012
        cyl((x_ + math.cos(a_) * ln / 2, y_ + math.sin(a_) * ln / 2, 0.007), 0.0022 + k * 0.0004, ln, tool, (0, math.radians(90), a_), v=6)
        cyl((x_, y_, 0.007 + 0.009), 0.0022 + k * 0.0004, 0.018, tool, v=6)
    for k in range(14):                                                     # screws and washers near the printer
        x_, y_ = X0 + rng.uniform(-0.25, 0.1), rng.uniform(-0.3, -0.18)
        if k % 2: bpy.ops.mesh.primitive_torus_add(major_radius=0.004, minor_radius=0.0012, location=(x_, y_, 0.0052)); bpy.context.active_object.data.materials.append(steel)
        else: cyl((x_, y_, 0.006), 0.0016, 0.012, steel, (math.radians(90), 0, rng.uniform(0, 6)), v=12)
    bag, bn2, bl2 = mat('bag'); bn2.remove(bn2['Principled BSDF']); bg2 = bn2.new('ShaderNodeBsdfPrincipled'); bg2.inputs['Transmission Weight'].default_value = 0.85
    bg2.inputs['Roughness'].default_value = 0.25; bg2.inputs['Base Color'].default_value = (0.9, 0.9, 0.9, 1); bl2.new(bg2.outputs['BSDF'], bn2['Material Output'].inputs['Surface'])
    for k, (x_, y_) in enumerate(((-1.05, -0.2), (0.95, 0.32))):           # bags of grey simulant powder (one behind the printer)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x_, y_, 0.02)); o = bpy.context.active_object; o.scale = (0.12, 0.18, 0.035); o.rotation_euler = (0, 0, 0.3 * k - 0.2)
        sub = o.modifiers.new('s', 'SUBSURF'); sub.levels = 2; dm = o.modifiers.new('d', 'DISPLACE'); t2 = bpy.data.textures.new(f'bag{k}', 'CLOUDS'); t2.noise_scale = 0.04; dm.texture = t2; dm.strength = 0.008
        o.data.materials.append(bag); bpy.ops.object.shade_smooth()
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x_, y_, 0.016)); o2 = bpy.context.active_object; o2.scale = (0.105, 0.16, 0.022); o2.rotation_euler = o.rotation_euler
        sub2 = o2.modifiers.new('s', 'SUBSURF'); sub2.levels = 2; o2.data.materials.append(regol); bpy.ops.object.shade_smooth()
    # a laptop at the back, its screen a soft dark-blue glow (no text)
    box((0.85, 0.6, 0.012), (0.34, 0.23, 0.014), pbr('laptop', (0.08, 0.08, 0.085), 0.4, 0.8), 0.004)
    scr, sn_, sl_ = mat('screen'); sn_.clear(); se = sn_.new('ShaderNodeEmission'); gsc = sn_.new('ShaderNodeTexGradient'); rsc = sn_.new('ShaderNodeValToRGB')
    rsc.color_ramp.elements[0].color = (0.02, 0.05, 0.12, 1); rsc.color_ramp.elements[1].color = (0.1, 0.22, 0.4, 1); sl_.new(gsc.outputs['Fac'], rsc.inputs['Fac']); sl_.new(rsc.outputs['Color'], se.inputs['Color'])
    se.inputs['Strength'].default_value = 1.3; so_ = sn_.new('ShaderNodeOutputMaterial'); sl_.new(se.outputs['Emission'], so_.inputs['Surface'])
    box((0.85, 0.72, 0.13), (0.34, 0.012, 0.22), pbr('lid', (0.08, 0.08, 0.085), 0.4, 0.8), 0.004, rot=(math.radians(-12), 0, 0))
    box((0.85, 0.712, 0.13), (0.31, 0.002, 0.19), scr, 0, rot=(math.radians(-12), 0, 0))
    # a lab stand by the chamber, and a roll of tape
    cyl((-0.95, 0.3, 0.3), 0.007, 0.6, steel, v=16); box((-0.95, 0.3, 0.003), (0.14, 0.2, 0.01), bench, 0.002)
    cyl((-0.85, 0.3, 0.46), 0.005, 0.2, steel, (0, math.radians(90), 0), v=16)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.03, minor_radius=0.012, location=(0.95, -0.25, 0.012)); tp = bpy.context.active_object; tp.scale = (1, 1, 0.9)
    tp.data.materials.append(pbr('tape', (0.55, 0.42, 0.12), 0.5))
    # practical lights: a warm desk lamp at the left and cold strip lights overhead (reflections on the steel), plus a light room haze
    lamp = bpy.data.objects.new('lamp', bpy.data.lights.new('lamp', 'SPOT')); lamp.data.energy = 30; lamp.data.color = (1.0, 0.82, 0.6); lamp.data.spot_size = math.radians(60); lamp.data.shadow_soft_size = 0.05
    lamp.location = (-1.3, -0.3, 0.9); lamp.rotation_euler = (Vector((-0.6, 0, 0.1)) - Vector(lamp.location)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(lamp)
    lamp2 = bpy.data.objects.new('lamp2', bpy.data.lights.new('lamp2', 'SPOT')); lamp2.data.energy = 14; lamp2.data.color = (1.0, 0.78, 0.55); lamp2.data.spot_size = math.radians(75)
    lamp2.data.spot_blend = 0.6; lamp2.data.shadow_soft_size = 0.06; lamp2.location = (1.15, -0.35, 0.75)
    lamp2.rotation_euler = (Vector((0.7, 0.2, 0.03)) - Vector(lamp2.location)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(lamp2)   # a warm work lamp on the printer side
    for sx in (-1, 1): cyl((1.15 + sx * 0.0, -0.35, 0.4 + sx * 0.0), 0.006, 0.7 if sx > 0 else 0.0001, steel, v=12)
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.06, radius2=0.025, depth=0.08, location=(1.15, -0.35, 0.78)); sh_ = bpy.context.active_object
    sh_.rotation_euler = lamp2.rotation_euler; sh_.data.materials.append(pbr('lampshade', (0.5, 0.08, 0.05), 0.5, 0.6))
    tube, tn_, tl_ = mat('tube'); tn_.clear(); te = tn_.new('ShaderNodeEmission'); te.inputs['Color'].default_value = (1.0, 0.97, 0.92, 1); te.inputs['Strength'].default_value = 4
    to_ = tn_.new('ShaderNodeOutputMaterial'); tl_.new(te.outputs['Emission'], to_.inputs['Surface'])
    for x_ in (-0.9, 0.9): cyl((x_, 0.2, 1.8), 0.015, 1.2, tube, (0, math.radians(90), 0), v=12)
    hzm, hzn, hzl = mat('room-haze'); hzn.remove(hzn['Principled BSDF']); pv = hzn.new('ShaderNodeVolumePrincipled'); pv.inputs['Density'].default_value = float(os.environ.get('HAZE', '0.02'))
    pv.inputs['Anisotropy'].default_value = 0.4; hzl.new(pv.outputs['Volume'], hzn['Material Output'].inputs['Volume'])
    box((0, 0.0, 0.7), (3.4, 1.9, 1.5), hzm, 0)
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
    rocks(px, py + 40, 10, 260, 3000, 0.08, 1.1, seed=8)                      # the rim around the camera
    EARTH_AZ, EARTH_EL = 4.0, 2.2
    EP = Vector((px / U, py / U, gz)) + azel(EARTH_AZ, EARTH_EL) * 3844.0
    earth_globe(63.71, tuple(EP), (math.radians(-10), 0, math.radians(150)))
    # Orion (simplified, in metres): the crew module (about 5 m across) with its heat shield, the adapter, the European
    # service module (about 4 m across) with its main engine, and four solar array wings of three panels each (about 19 m tip to tip)
    orion = bpy.data.objects.new('orion', None); sc.collection.objects.link(orion)
    def pbr2(name, col, rough, metal=0.0):
        m, n, _ = mat(name); b = n['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; return m
    wh = pbr2('o-white', (0.82, 0.82, 0.8), 0.45); sil = pbr2('o-silver', (0.6, 0.6, 0.62), 0.6, 0.9); shield = pbr2('o-shield', (0.12, 0.1, 0.09), 0.8)
    gold = pbr2('o-gold', (0.85, 0.6, 0.25), 0.35, 0.9); dark = pbr2('o-dark', (0.05, 0.05, 0.055), 0.5, 0.6)
    pn, pnn, pnl = mat('o-panel'); b = pnn['Principled BSDF']; b.inputs['Metallic'].default_value = 0.5; b.inputs['Roughness'].default_value = 0.18
    br = pnn.new('ShaderNodeTexBrick'); br.inputs['Color1'].default_value = (0.015, 0.02, 0.06, 1); br.inputs['Color2'].default_value = (0.02, 0.028, 0.08, 1)
    br.inputs['Mortar'].default_value = (0.45, 0.45, 0.5, 1); br.inputs['Scale'].default_value = 9; br.inputs['Mortar Size'].default_value = 0.012
    pnl.new(br.outputs['Color'], b.inputs['Base Color'])
    def part(o, m, smooth_=True):
        o.parent = orion; o.data.materials.append(m)
        if smooth_: bpy.ops.object.shade_smooth()
        return o
    # the crew module's back shell: a grid of thermal tiles (light, each a slightly different shade) with dark gaps, mapped round the cone
    tl, tn, tlk = mat('o-tiles'); tb = tn['Principled BSDF']; tb.inputs['Roughness'].default_value = 0.55
    tco = tn.new('ShaderNodeTexCoord'); sep = tn.new('ShaderNodeSeparateXYZ'); tlk.new(tco.outputs['Object'], sep.inputs['Vector'])
    at = tn.new('ShaderNodeMath'); at.operation = 'ARCTAN2'; tlk.new(sep.outputs['Y'], at.inputs[0]); tlk.new(sep.outputs['X'], at.inputs[1])
    cmb = tn.new('ShaderNodeCombineXYZ'); mu = tn.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 1.6; tlk.new(at.outputs['Value'], mu.inputs[0])
    tlk.new(mu.outputs['Value'], cmb.inputs['X']); tlk.new(sep.outputs['Z'], cmb.inputs['Y'])
    brk = tn.new('ShaderNodeTexBrick'); brk.inputs['Scale'].default_value = 2.6; brk.inputs['Mortar Size'].default_value = 0.03; brk.offset = 0.0
    brk.inputs['Color1'].default_value = (0.62, 0.62, 0.6, 1); brk.inputs['Color2'].default_value = (0.5, 0.5, 0.49, 1); brk.inputs['Mortar'].default_value = (0.04, 0.04, 0.04, 1)
    tlk.new(cmb.outputs['Vector'], brk.inputs['Vector']); tlk.new(brk.outputs['Color'], tb.inputs['Base Color'])
    tbmp = tn.new('ShaderNodeBump'); tbmp.inputs['Strength'].default_value = 0.5; tlk.new(brk.outputs['Fac'], tbmp.inputs['Height']); tlk.new(tbmp.outputs['Normal'], tb.inputs['Normal'])
    bpy.ops.mesh.primitive_cone_add(vertices=96, radius1=2.5, radius2=0.75, depth=3.3, location=(0, 0, 2.55)); part(bpy.context.active_object, tl)
    glassw = pbr2('o-window', (0.01, 0.012, 0.02), 0.05, 0.0)
    slope = math.atan2(2.5 - 0.75, 3.3)                                     # the cone's side angle
    for k in range(4):                                                      # four crew windows, near the top of the cone
        a_ = math.radians(-50 + k * 33); rr = 1.35
        bpy.ops.mesh.primitive_cube_add(size=1, location=(math.cos(a_) * rr, math.sin(a_) * rr, 3.2)); w_ = bpy.context.active_object
        w_.scale = (0.05, 0.42, 0.34); w_.rotation_euler = (0, slope, a_); part(w_, glassw, False)
    for k in range(6):                                                      # RCS thruster ports in pairs round the lower cone
        a_ = k * math.tau / 6 + 0.3
        for d_ in (-0.12, 0.12):
            rr = 2.05; bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.07, depth=0.12, location=(math.cos(a_ + d_ / rr) * rr, math.sin(a_ + d_ / rr) * rr, 1.6))
            o_ = bpy.context.active_object; o_.rotation_euler = (0, math.radians(90) - slope, a_ + d_ / rr); part(o_, dark)
    for zz in (1.3, 2.3, 3.6):                                              # panel seams round the cone
        rr = 2.5 - (zz - 0.9) / 3.3 * 1.75
        bpy.ops.mesh.primitive_torus_add(major_radius=rr + 0.01, minor_radius=0.015, major_segments=96, minor_segments=6, location=(0, 0, zz)); part(bpy.context.active_object, dark)
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=2.52, depth=0.25, location=(0, 0, 0.78)); part(bpy.context.active_object, shield)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.55, depth=0.5, location=(0, 0, 4.45)); part(bpy.context.active_object, dark)      # docking hatch
    bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=2.05, radius2=2.5, depth=0.5, location=(0, 0, 0.4)); part(bpy.context.active_object, sil)   # adapter
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=2.05, depth=4.0, location=(0, 0, -1.85)); part(bpy.context.active_object, sil)
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=2.07, depth=1.2, location=(0, 0, -2.9)); part(bpy.context.active_object, gold)      # insulation band
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.9, radius2=0.35, depth=1.6, location=(0, 0, -4.6)); part(bpy.context.active_object, dark)   # main engine bell
    for k in range(8):
        a_ = k * math.tau / 8; bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.12, radius2=0.05, depth=0.35, location=(math.cos(a_) * 1.7, math.sin(a_) * 1.7, -4.0))
        part(bpy.context.active_object, dark)                                                                                                     # auxiliary thrusters
    for k in range(4):
        a_ = math.radians(45 + 90 * k); ux, uy = math.cos(a_), math.sin(a_)
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.08, depth=1.2, location=(ux * 2.6, uy * 2.6, -1.6), rotation=(0, math.radians(90), a_)); part(bpy.context.active_object, sil)
        for j in range(3):                                                  # three panels per wing, with gaps
            c = 3.4 + j * 2.45
            bpy.ops.mesh.primitive_cube_add(size=1, location=(ux * c, uy * c, -1.6)); o = bpy.context.active_object
            o.scale = (2.3, 2.0, 0.05); o.rotation_euler = (math.radians(12), 0, a_); part(o, pn, False)
    orion.scale = (1 / U, 1 / U, 1 / U)                                     # real size: 1 unit = 100 m
    base = Vector((px / U, py / U, gz + 0.018))
    # Orion crosses high in the sky (simplified: Artemis II's real flyby was far higher, over the far side)
    O0 = base + azel(-22, 52) * 0.42; O1 = base + azel(22, 48) * 0.42          # passes about 40 m away, so it fills a third of the frame (not its real path)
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
