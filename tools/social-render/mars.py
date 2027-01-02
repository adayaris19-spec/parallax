# "What if" 3D Reel: "Could humans survive on Mars?" (v3; v1/v2 in git history). A Blender (bpy) scene rendered headless with Cycles on CPU.
# One continuous camera: beside a crew ship leaving Earth -> through cosmic rays -> a dive to Jezero Crater -> NASA's
# Perseverance rover (MOXIE) -> a rise back out to the whole planet. Beats, lines and sources: docs/social/reels/mars-v1.md.
# Assets (public domain): Mars colour = NASA Mars Trek tiles of the USGS/NASA Viking MDIM 2.1 colour mosaic (mars_8k.jpg);
# relief = NASA Mars Trek MGS MOLA DEM (mola_4k.png); around Jezero, sharper nested layers from Mars Trek (mars_region.py ->
# mars_layers.py): Viking at z7, MRO CTX Jezero mosaics (z10, and the controlled 6 m mosaic at z12), MOLA at z5; Earth = NASA SVS 3615 Blue Marble, 8k (earth_8k.jpg);
# rover = NASA-3D-Resources "Mars 2020 Perseverance Rover.blend" (rover.blend); stars = NASA SVS 4851 (starmap_2020_4k.exr).
# v3: real Jezero ground from USGS Astrogeology's Mars 2020 data (mars_hirise.py): HiRISE 25 cm image and 1 m DTM at the rover's
# scale, CTX 20 m DTM for the relief seen from the air; low sun with the blue glow Mars's sky has round the sun (NASA PIA19400);
# bounded volumetric dust (light shafts), drifting dust motes, depth of field on the rover; a colour grade in post (mars_post.py).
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
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.04; sc.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; sc.cycles.denoising_prefilter = 'ACCURATE'   # final: accurate prefilter (cleaner albedo/normal guides)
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
SUN_EL = math.radians(float(opt('--sunel', 8.0)))                       # v3: the sun's height at the landing site in the ground shots (golden hour, long shadows)
SUN_LOW = V(0.62, -0.55, 0.829 * math.tan(SUN_EL)).normalized()
SUN_KEYS = ((12.4, SUN_DIR), (13.6, SUN_LOW), (22.6, SUN_LOW), (23.8, SUN_DIR))
for t_, d_ in SUN_KEYS:
    sun.rotation_euler = (-d_).to_track_quat('-Z', 'Y').to_euler(); sun.keyframe_insert('rotation_euler', frame=1 + round(t_ * FPS))
SUN_E = float(opt('--sune', 13.0))
for t_, e_ in ((12.4, 6.0), (13.6, SUN_E), (22.6, SUN_E), (23.8, 6.0)):   # more sun when it is low, so the ground keeps its exposure
    sun.data.energy = e_; sun.data.keyframe_insert('energy', frame=1 + round(t_ * FPS))
for t_, c_ in ((12.4, (1.0, 1.0, 1.0)), (13.6, (1.0, 0.8, 0.58)), (22.6, (1.0, 0.8, 0.58)), (23.8, (1.0, 1.0, 1.0))):   # warmer low sun (styling)
    sun.data.color = c_; sun.data.keyframe_insert('color', frame=1 + round(t_ * FPS))
ROT = math.radians(float(opt('--rot', -75)))                           # v3: the rover and the ground shots turned about the site, so the low sun
                                                                        # lights them from the side and behind (shadows toward the camera); the sun itself is not moved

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
# v3: Mars's sky turns blue round the sun (fine dust scatters blue light forward; NASA PIA19400, Curiosity's sunset)
snrm = n.new('ShaderNodeVectorMath'); snrm.operation = 'NORMALIZE'; L.new(tc.outputs['Generated'], snrm.inputs[0])
sdot = n.new('ShaderNodeVectorMath'); sdot.operation = 'DOT_PRODUCT'; L.new(snrm.outputs['Vector'], sdot.inputs[0]); SUNV = sdot.inputs[1]
smax = n.new('ShaderNodeMath'); smax.operation = 'MAXIMUM'; smax.inputs[1].default_value = 0.0; L.new(sdot.outputs['Value'], smax.inputs[0])
spw = n.new('ShaderNodeMath'); spw.operation = 'POWER'; spw.inputs[1].default_value = 12.0; L.new(smax.outputs[0], spw.inputs[0])
sfac = n.new('ShaderNodeMath'); sfac.operation = 'MULTIPLY'; sfac.inputs[1].default_value = 0.85; sfac.use_clamp = True; L.new(spw.outputs[0], sfac.inputs[0])
sblu = n.new('ShaderNodeMix'); sblu.data_type = 'RGBA'; sblu.inputs['B'].default_value = (0.32, 0.46, 0.72, 1); L.new(ramp.outputs['Color'], sblu.inputs['A']); L.new(sfac.outputs[0], sblu.inputs['Factor'])
sky = n.new('ShaderNodeBackground'); sky.inputs['Strength'].default_value = 1.0; L.new(sblu.outputs['Result'], sky.inputs['Color'])
sdk = n.new('ShaderNodeMath'); sdk.operation = 'POWER'; sdk.inputs[1].default_value = 6000.0; L.new(smax.outputs[0], sdk.inputs[0])   # a soft sun disk
sdm = n.new('ShaderNodeMath'); sdm.operation = 'MULTIPLY'; sdm.inputs[1].default_value = 30.0; L.new(sdk.outputs[0], sdm.inputs[0])
sdb = n.new('ShaderNodeBackground'); sdb.inputs['Color'].default_value = (1.0, 0.96, 0.9, 1); L.new(sdm.outputs[0], sdb.inputs['Strength'])
for t_, d_ in SUN_KEYS:
    SUNV.default_value = tuple(d_); SUNV.keyframe_insert('default_value', frame=1 + round(t_ * FPS))
sad = n.new('ShaderNodeAddShader'); L.new(sky.outputs['Background'], sad.inputs[0]); L.new(sdb.outputs['Background'], sad.inputs[1])
wmix = n.new('ShaderNodeMixShader'); L.new(space.outputs['Shader'], wmix.inputs[1]); L.new(sad.outputs['Shader'], wmix.inputs[2])
o = n.new('ShaderNodeOutputWorld'); L.new(wmix.outputs['Shader'], o.inputs['Surface'])
SKY = wmix.inputs['Fac']

# ---------- Mars: Viking colour mosaic + MOLA relief, Jezero Crater turned to face +Z ----------
R_M = 200.0
JEZ_LAT, JEZ_LON = math.radians(18.4447), math.radians(77.4508)   # Perseverance's landing site in Jezero (Octavia E. Butler Landing, NASA/JPL); turned to +Z
import json
LBOX = json.load(open(os.path.join(TEX, 'L_boxes.json')))              # lon0, lon1, lat0, lat1 of each nested layer
def layer(nt, uv, image, box):
    """An equirectangular layer covering a lon/lat box, sampled from the globe's uv. Returns (colour, alpha); alpha is 0 outside."""
    n, L = nt.nodes, nt.links; l0, l1, a0, a1 = box
    mp_ = n.new('ShaderNodeMapping'); mp_.vector_type = 'POINT'; L.new(uv, mp_.inputs['Vector'])
    mp_.inputs['Scale'].default_value = (360 / (l1 - l0), 180 / (a1 - a0), 1); mp_.inputs['Location'].default_value = (-(l0 + 180) / (l1 - l0), -(a0 + 90) / (a1 - a0), 0)
    t = n.new('ShaderNodeTexImage'); t.image = image; t.extension = 'CLIP'; t.interpolation = 'Linear'; L.new(mp_.outputs['Vector'], t.inputs['Vector'])
    return t.outputs['Color'], t.outputs['Alpha']
def stack(nt, base, layers):
    for c_, a_ in layers:
        m_ = nt.nodes.new('ShaderNodeMix'); m_.data_type = 'RGBA'; nt.links.new(base, m_.inputs['A']); nt.links.new(c_, m_.inputs['B']); nt.links.new(a_, m_.inputs['Factor']); base = m_.outputs['Result']
    return base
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
L_IMG = {k: img(f'L_{k}.png') for k in ('viking', 'ctx', 'ctx6', 'mola')}; L_IMG['mola'].colorspace_settings.name = 'Non-Color'
for im_ in L_IMG.values(): im_.alpha_mode = 'STRAIGHT'
HAZE = []                                                               # the haze amount (Value node outputs), keyed with the sky
def add_haze(m):
    """Dust haze: camera rays fade toward the sky's horizon colour with distance (1 - exp(-d / 9 units)), only near the ground."""
    nt = m.node_tree; n = nt.nodes; L = nt.links; out = [x for x in n if x.type == 'OUTPUT_MATERIAL'][0]; surf = out.inputs['Surface'].links[0].from_socket
    lp_ = n.new('ShaderNodeLightPath'); ex = n.new('ShaderNodeMath'); ex.operation = 'MULTIPLY'; ex.inputs[1].default_value = -1 / 9.0; L.new(lp_.outputs['Ray Length'], ex.inputs[0])
    e1 = n.new('ShaderNodeMath'); e1.operation = 'EXPONENT'; L.new(ex.outputs[0], e1.inputs[0])
    f1 = n.new('ShaderNodeMath'); f1.operation = 'SUBTRACT'; f1.inputs[0].default_value = 1.0; L.new(e1.outputs[0], f1.inputs[1])
    amt = n.new('ShaderNodeValue'); amt.outputs[0].default_value = 0.0; HAZE.append(amt.outputs[0])
    f2 = n.new('ShaderNodeMath'); f2.operation = 'MULTIPLY'; L.new(f1.outputs[0], f2.inputs[0]); L.new(amt.outputs[0], f2.inputs[1])
    f3 = n.new('ShaderNodeMath'); f3.operation = 'MULTIPLY'; L.new(f2.outputs[0], f3.inputs[0]); L.new(lp_.outputs['Is Camera Ray'], f3.inputs[1])
    he_ = n.new('ShaderNodeEmission'); he_.inputs['Color'].default_value = (0.55, 0.33, 0.18, 1)
    mx_ = n.new('ShaderNodeMixShader'); L.new(f3.outputs[0], mx_.inputs['Fac']); L.new(surf, mx_.inputs[1]); L.new(he_.outputs['Emission'], mx_.inputs[2]); L.new(mx_.outputs['Shader'], out.inputs['Surface'])
def mars_surface(m, coord_obj, detail=False):
    nt = m.node_tree; n = nt.nodes; L = nt.links; bs = n['Principled BSDF']
    tcn = n.new('ShaderNodeTexCoord'); tcn.object = coord_obj
    uv = lonlat_mapping(nt, tcn.outputs['Object'])
    col = n.new('ShaderNodeTexImage'); col.image = MARS_IMG; col.interpolation = 'Cubic'; L.new(uv, col.inputs['Vector'])
    colr = stack(nt, col.outputs['Color'], [layer(nt, uv, L_IMG[k], LBOX[k]) for k in ('viking', 'ctx', 'ctx6')])   # sharper and sharper toward the landing site
    hue0 = n.new('ShaderNodeHueSaturation'); hue0.inputs['Saturation'].default_value = 1.25; hue0.inputs['Value'].default_value = 1.05; L.new(colr, hue0.inputs['Color'])
    hue = n.new('ShaderNodeMix'); hue.data_type = 'RGBA'; hue.inputs['Factor'].default_value = 0.3; hue.inputs['B'].default_value = (0.42, 0.22, 0.12, 1); L.new(hue0.outputs['Color'], hue.inputs['A'])   # a little warmer than the Viking mosaic (animation)
    hgt = n.new('ShaderNodeTexImage'); hgt.image = MOLA_IMG; hgt.interpolation = 'Cubic'; L.new(uv, hgt.inputs['Vector'])
    bump = n.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.12 if not detail else 0.0; bump.inputs['Distance'].default_value = 0.6
    L.new(stack(nt, hgt.outputs['Color'], [layer(nt, uv, L_IMG['mola'], LBOX['mola'])]), bump.inputs['Height'])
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
    wf = n.new('ShaderNodeMath'); wf.operation = 'MULTIPLY'; wf.inputs[1].default_value = 0.35; L.new(edge.outputs['Result'], wf.inputs[0])
    warm = n.new('ShaderNodeMix'); warm.data_type = 'RGBA'; warm.inputs['B'].default_value = (0.42, 0.22, 0.12, 1); L.new(wf.outputs[0], warm.inputs['Factor'])
    L.new(hue.outputs['Result'], warm.inputs['A'])
    # the fine grit only up close: seen from the dive it would read as giant blotches, so it fades out with camera distance
    lpn = n.new('ShaderNodeLightPath'); near = n.new('ShaderNodeMapRange'); near.inputs['From Min'].default_value = 2.5; near.inputs['From Max'].default_value = 0.8; L.new(lpn.outputs['Ray Length'], near.inputs['Value'])
    en = n.new('ShaderNodeMath'); en.operation = 'MULTIPLY'; L.new(edge.outputs['Result'], en.inputs[0]); L.new(near.outputs['Result'], en.inputs[1])
    gm = n.new('ShaderNodeMix'); gm.data_type = 'FLOAT'; gm.inputs['A'].default_value = 1.0; L.new(en.outputs[0], gm.inputs['Factor'])
    L.new(warm.outputs['Result'], mul.inputs['A']); L.new(rr.outputs['Result'], gm.inputs['B']); L.new(gm.outputs['Result'], mul.inputs['B'])
    L.new(mul.outputs['Result'], bs.inputs['Base Color'])
    hb = n.new('ShaderNodeMath'); hb.operation = 'ADD'; L.new(no.outputs['Fac'], hb.inputs[0]); L.new(vo.outputs['Distance'], hb.inputs[1])
    b2 = n.new('ShaderNodeBump'); b2.inputs['Strength'].default_value = 0.6; b2.inputs['Distance'].default_value = 0.004; L.new(hb.outputs[0], b2.inputs['Height'])
    L.new(near.outputs['Result'], b2.inputs['Strength']); b2.inputs['Strength'].default_value = 0.6
    nb = n.new('ShaderNodeMath'); nb.operation = 'MULTIPLY'; nb.inputs[1].default_value = 0.6; L.new(near.outputs['Result'], nb.inputs[0]); L.new(nb.outputs[0], b2.inputs['Strength'])
    L.new(b2.outputs['Normal'], bs.inputs['Normal'])
mm = bpy.data.materials.new('mars'); mm.use_nodes = True; mars_surface(mm, mars); add_haze(mm); mars.data.materials.append(mm)

# a thin dusty limb glow (seen, doesn't light)
bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=R_M * 1.012); atm = bpy.context.active_object; atm.name = 'mars_atm'; bpy.ops.object.shade_smooth()
ma = bpy.data.materials.new('atm'); ma.use_nodes = True; nt = ma.node_tree; n = nt.nodes; L = nt.links; n.clear()
lw = n.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
pw = n.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 6.0; L.new(lw.outputs['Facing'], pw.inputs[0])
geo = n.new('ShaderNodeNewGeometry'); dot = n.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'; dot.inputs[1].default_value = tuple(SUN_DIR); L.new(geo.outputs['Normal'], dot.inputs[0])
day = n.new('ShaderNodeMapRange'); day.inputs['From Min'].default_value = 0.0; day.inputs['From Max'].default_value = 0.5; L.new(dot.outputs['Value'], day.inputs['Value'])
m1 = n.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; L.new(pw.outputs[0], m1.inputs[0]); L.new(day.outputs['Result'], m1.inputs[1])
fr = n.new('ShaderNodeMath'); fr.operation = 'SUBTRACT'; fr.inputs[0].default_value = 1; L.new(geo.outputs['Backfacing'], fr.inputs[1])
m2 = n.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; L.new(m1.outputs[0], m2.inputs[0]); L.new(fr.outputs[0], m2.inputs[1])
m3 = n.new('ShaderNodeMath'); m3.operation = 'MULTIPLY'; L.new(m2.outputs[0], m3.inputs[0]); L.new(lp2 := n.new('ShaderNodeLightPath').outputs['Is Camera Ray'], m3.inputs[1])
em = n.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1.0, 0.62, 0.38, 1); em.inputs['Strength'].default_value = 2.6
tr = n.new('ShaderNodeBsdfTransparent'); mx = n.new('ShaderNodeMixShader'); oo = n.new('ShaderNodeOutputMaterial')
L.new(m3.outputs[0], mx.inputs['Fac']); L.new(tr.outputs['BSDF'], mx.inputs[1]); L.new(em.outputs['Emission'], mx.inputs[2]); L.new(mx.outputs['Shader'], oo.inputs['Surface'])
atm.data.materials.append(ma)

# ---------- the Jezero floor: a patch that follows the sphere, with the mosaic's colour and fine detail ----------
PATCH = 9.0; NP = 640
import bmesh
import numpy as np
me = bpy.data.meshes.new('floor'); bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=NP, y_segments=NP, size=1.0)
random.seed(3)
noise_tex = bpy.data.textures.new('floorn', 'CLOUDS'); noise_tex.noise_scale = 0.25
noise2 = bpy.data.textures.new('floorn2', 'CLOUDS'); noise2.noise_scale = 0.05; noise2.noise_depth = 3
# real relief: the MOLA layer (8-bit, smoothed), read at each vertex's lat/lon; exaggerated x3 so Jezero's rim shows (not to scale)
_mola = np.asarray(L_IMG['mola'].pixels[:], np.float32).reshape(L_IMG['mola'].size[1], L_IMG['mola'].size[0], 4)[..., 0]
_ml0, _ml1, _ma0, _ma1 = LBOX['mola']; _qi = mars.rotation_quaternion.inverted()
def mola_at(x, y):
    d = _qi @ V(x, y, R_M).normalized(); lon = math.degrees(math.atan2(d.y, d.x)); lat = math.degrees(math.asin(d.z))
    fx = (lon - _ml0) / (_ml1 - _ml0) * (_mola.shape[1] - 1); fy = (lat - _ma0) / (_ma1 - _ma0) * (_mola.shape[0] - 1)   # pixels[] rows run bottom to top
    i, j = int(fy), int(fx); u_, v_ = fy - i, fx - j
    return (_mola[i, j] * (1 - u_) * (1 - v_) + _mola[i + 1, j] * u_ * (1 - v_) + _mola[i, j + 1] * (1 - u_) * v_ + _mola[i + 1, j + 1] * u_ * v_)
MOLA_KM = 29.4                                                          # 8-bit MOLA layer: about 29.4 km of elevation range over 0..1 (approximate)
KM_U = R_M / 3389.5                                                     # globe units per km
_h0 = mola_at(0, 0)
# v3: real relief. CTX 20 m DTM (USGS, Mars 2020 landing-site data) inside its box, MOLA outside; HiRISE 1 m DTM at the rover's scale
HI = json.load(open(os.path.join(TEX, 'hirise.json')))
_ctx = np.load(os.path.join(TEX, 'ctxdtm.npy')); _cb = HI['ctxdtm_box']
def _bil(a, fy, fx):
    fy = min(max(fy, 0), a.shape[0] - 1.001); fx = min(max(fx, 0), a.shape[1] - 1.001); i, j = int(fy), int(fx); u_, v_ = fy - i, fx - j
    return a[i, j] * (1 - u_) * (1 - v_) + a[i + 1, j] * u_ * (1 - v_) + a[i, j + 1] * (1 - u_) * v_ + a[i + 1, j + 1] * u_ * v_
def lonlat_at(x, y):
    d = _qi @ V(x, y, R_M).normalized(); return math.degrees(math.atan2(d.y, d.x)), math.degrees(math.asin(d.z))
def ctx_at(x, y):                                                       # (metres, weight): weight feathers to 0 at the box edge
    lon, lat = lonlat_at(x, y); fx = (lon - _cb[0]) / (_cb[1] - _cb[0]); fy = (_cb[3] - lat) / (_cb[3] - _cb[2])   # row 0 = north
    w = min(1.0, max(0.0, min(fx, 1 - fx, fy, 1 - fy) / 0.12))
    return _bil(_ctx, fy * (_ctx.shape[0] - 1), fx * (_ctx.shape[1] - 1)), w
_c0 = ctx_at(0, 0)[0]
# the landing site's east and north in the scene (the globe is turned so the site faces +Z)
_lt, _ln = JEZ_LAT, JEZ_LON
E_S = mars.rotation_quaternion @ V(-math.sin(_ln), math.cos(_ln), 0); N_S = mars.rotation_quaternion @ V(-math.sin(_lt) * math.cos(_ln), -math.sin(_lt) * math.sin(_ln), math.cos(_lt))
_h1 = np.load(os.path.join(TEX, 'h1dtm.npy')).astype(np.float64)
_yy, _xx = np.mgrid[0:_h1.shape[0], 0:_h1.shape[1]]; _A = np.c_[_xx.ravel(), _yy.ravel(), np.ones(_xx.size)]
_h1 = _h1 - (_A @ np.linalg.lstsq(_A, _h1.ravel(), rcond=None)[0]).reshape(_h1.shape)   # the local tilt removed: only the real bumps and hollows
def h1_at(x, y):                                                        # metres, at the rover's scale (RS units per metre)
    e_, n_ = (x * E_S.x + y * E_S.y) / 0.1, (x * N_S.x + y * N_S.y) / 0.1
    return _bil(_h1, _h1.shape[0] / 2 - n_, _h1.shape[1] / 2 + e_)
_hc = h1_at(0, 0)
warp = lambda q: q * (0.15 + 0.85 * q * q)                             # grid spacing: dense near the rover (about 0.002 units), coarse at the edge
tev = lambda t, x, y: t.evaluate((x, y, 0)).w if hasattr(t, 'evaluate') else 0.5
def floor_z(x, y):
    r = math.hypot(x, y)
    z = math.sqrt(max(0, R_M * R_M - r * r)) + 0.004                     # hugs the sphere, a hair above it
    edge = 1 - smooth((r - 3.4) / 1.0)                                  # fades to the sphere at the patch's edge
    h = tev(noise_tex, x, y) - 0.5; h2 = tev(noise2, x, y) - 0.5
    ripple = 0.004 * math.sin(x * 55 + 3 * math.sin(y * 9) + 2 * h2) * (0.6 + h2)   # wind ripples
    flat = smooth((r - 0.18) / 0.5)                                     # level under the rover, so no wheel floats
    cz, cw = ctx_at(x, y)
    relief = ((1 - cw) * (mola_at(x, y) - _h0) * MOLA_KM + cw * (cz - _c0) / 1000.0) * KM_U * 3.0 * smooth((r - 0.4) / 1.4)
    near = 1 - smooth((r - 1.2) / 1.3)                                   # rover-scale bumps only near the rover (from the air they'd read as giant dunes)
    real = (h1_at(x, y) - _hc) * 0.1                                     # the HiRISE DTM's real bumps, at the rover's scale (not exaggerated)
    return z + edge * (flat * near * (real + 0.02 * h + 0.01 * h2 + ripple) + relief)
for vtx in bm.verts:
    x, y = warp(vtx.co.x) * PATCH / 2, warp(vtx.co.y) * PATCH / 2; vtx.co.x, vtx.co.y, vtx.co.z = x, y, floor_z(x, y)
bm.to_mesh(me); bm.free()
floor = bpy.data.objects.new('floor', me); sc.collection.objects.link(floor)
for p in me.polygons: p.use_smooth = True
mf = bpy.data.materials.new('floor'); mf.use_nodes = True; mars_surface(mf, mars, detail=True)
def np_image(name, a, alpha):                                           # a float image from a north-up array (Blender's rows run bottom to top)
    im = bpy.data.images.new(name, a.shape[1], a.shape[0], alpha=True, float_buffer=True); im.colorspace_settings.name = 'Non-Color'
    px = np.dstack([a, a, a, alpha])[::-1].astype(np.float32); im.pixels.foreach_set(px.ravel()); im.pack(); return im
def _feather(shape, frac):
    h_, w_ = shape; yy = np.minimum(np.arange(h_), np.arange(h_)[::-1]) / (h_ * frac); xx = np.minimum(np.arange(w_), np.arange(w_)[::-1]) / (w_ * frac)
    return np.clip(np.minimum.outer(yy, xx), 0, 1)
_h25 = np.load(os.path.join(TEX, 'h25.npy')).astype(np.float32); _h25 = np.clip(_h25 / _h25[_h25 > 2].mean(), 0.35, 2.0) ** 0.8
_hv = np.load(os.path.join(TEX, 'h25.npy')) > 2; _h25 = _h25 / _h25[_hv].mean()                       # final: mean 1 after the curve (no lighter square)
_yy, _xx = np.mgrid[-1:1:_h25.shape[0] * 1j, -1:1:_h25.shape[1] * 1j]; _rr = np.hypot(_yy, _xx)
H25_IMG = np_image('h25', _h25, np.clip((0.95 - _rr) / 0.45, 0, 1) ** 2 * (3 - 2 * np.clip((0.95 - _rr) / 0.45, 0, 1)) * _hv)   # round, soft edge
_cn = np.nan_to_num(_ctx, nan=float(np.nanmean(_ctx))); CTX_LO, CTX_HI = float(_cn.min()), float(_cn.max())
CTX_IMG = np_image('ctxdtm', (_cn - CTX_LO) / (CTX_HI - CTX_LO), _feather(_cn.shape, 0.12))
def floor_extra(m):
    nt = m.node_tree; n = nt.nodes; L = nt.links; bs = n['Principled BSDF']
    base = bs.inputs['Base Color'].links[0].from_socket; nrm_in = bs.inputs['Normal'].links[0].from_node
    # HiRISE 25 cm: its brightness pattern multiplies the colour, at the rover's scale, round the rover only, and only up close
    tcf = n.new('ShaderNodeTexCoord'); tcf.object = floor
    de = n.new('ShaderNodeVectorMath'); de.operation = 'DOT_PRODUCT'; de.inputs[1].default_value = (E_S.x * 0.05, E_S.y * 0.05, 0); L.new(tcf.outputs['Object'], de.inputs[0])
    dn = n.new('ShaderNodeVectorMath'); dn.operation = 'DOT_PRODUCT'; dn.inputs[1].default_value = (N_S.x * 0.05, N_S.y * 0.05, 0); L.new(tcf.outputs['Object'], dn.inputs[0])
    ue = n.new('ShaderNodeMath'); ue.inputs[1].default_value = 0.5; L.new(de.outputs['Value'], ue.inputs[0])
    vn = n.new('ShaderNodeMath'); vn.inputs[1].default_value = 0.5; L.new(dn.outputs['Value'], vn.inputs[0])
    cmb = n.new('ShaderNodeCombineXYZ'); L.new(ue.outputs[0], cmb.inputs[0]); L.new(vn.outputs[0], cmb.inputs[1])
    ht = n.new('ShaderNodeTexImage'); ht.image = H25_IMG; ht.extension = 'CLIP'; ht.interpolation = 'Cubic'; L.new(cmb.outputs[0], ht.inputs['Vector'])
    lpf = n.new('ShaderNodeLightPath'); fr_ = n.new('ShaderNodeMapRange'); fr_.inputs['From Min'].default_value = 6.0; fr_.inputs['From Max'].default_value = 3.0; L.new(lpf.outputs['Ray Length'], fr_.inputs['Value'])
    ln_ = n.new('ShaderNodeVectorMath'); ln_.operation = 'LENGTH'; L.new(tcf.outputs['Object'], ln_.inputs[0])
    sx = n.new('ShaderNodeSeparateXYZ'); L.new(tcf.outputs['Object'], sx.inputs[0])
    rxy = n.new('ShaderNodeVectorMath'); rxy.operation = 'LENGTH'; cxy = n.new('ShaderNodeCombineXYZ'); L.new(sx.outputs['X'], cxy.inputs[0]); L.new(sx.outputs['Y'], cxy.inputs[1]); L.new(cxy.outputs[0], rxy.inputs[0])
    rm_ = n.new('ShaderNodeMapRange'); rm_.inputs['From Min'].default_value = 4.0; rm_.inputs['From Max'].default_value = 2.5; L.new(rxy.outputs['Value'], rm_.inputs['Value'])
    f1 = n.new('ShaderNodeMath'); f1.operation = 'MULTIPLY'; L.new(fr_.outputs['Result'], f1.inputs[0]); L.new(rm_.outputs['Result'], f1.inputs[1])
    f2 = n.new('ShaderNodeMath'); f2.operation = 'MULTIPLY'; L.new(f1.outputs[0], f2.inputs[0]); L.new(ht.outputs['Alpha'], f2.inputs[1])
    f3 = n.new('ShaderNodeMath'); f3.operation = 'MULTIPLY'; f3.inputs[1].default_value = float(opt('--h25', 1.0)); L.new(f2.outputs[0], f3.inputs[0]); f2 = f3
    mu = n.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; L.new(f2.outputs[0], mu.inputs['Factor']); L.new(base, mu.inputs['A']); L.new(ht.outputs['Color'], mu.inputs['B'])
    L.new(mu.outputs['Result'], bs.inputs['Base Color'])
    # CTX 20 m DTM as a bump, so the delta's scarps and channels read from the air (x3, like the geometry)
    uvg = lonlat_mapping(nt, [x for x in n if x.type == 'TEX_COORD' and x.object == mars][0].outputs['Object'])
    cc, ca = layer(nt, uvg, CTX_IMG, _cb)
    [x for x in n if x.type == 'TEX_IMAGE' and x.image == CTX_IMG][0].interpolation = 'Cubic'   # final: smooth, not faceted 20 m cells
    hm_ = n.new('ShaderNodeMix'); hm_.data_type = 'FLOAT'; hm_.inputs['A'].default_value = 0.5; L.new(ca, hm_.inputs['Factor']); L.new(cc, hm_.inputs['B'])
    bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1.0; bp.inputs['Distance'].default_value = (CTX_HI - CTX_LO) / 1000.0 * KM_U * 3.0
    L.new(hm_.outputs['Result'], bp.inputs['Height']); L.new(bp.outputs['Normal'], nrm_in.inputs['Normal'])
    bs_ = n.new('ShaderNodeMapRange'); bs_.inputs['From Min'].default_value = 1.5; bs_.inputs['From Max'].default_value = 4.0; bs_.inputs['To Min'].default_value = 0.15   # final: fades near the rover,
    L.new(rxy.outputs['Value'], bs_.inputs['Value']); L.new(bs_.outputs['Result'], bp.inputs['Strength'])                                                    # where the 1 m DTM's relief takes over
floor_extra(mf); add_haze(mf); floor.data.materials.append(mf)
P_J = V(0, 0, R_M)                                                       # the rover's spot on the floor
# scattered rocks near the rover
def rock(name, r, loc, seed):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=loc); a = bpy.context.active_object; a.name = name
    t = bpy.data.textures.new(name, 'VORONOI'); t.noise_scale = r * 0.8; d = a.modifiers.new('d', 'DISPLACE'); d.texture = t; d.strength = r * 0.35
    a.scale = (1, random.uniform(0.6, 1), random.uniform(0.35, 0.6)); a.rotation_euler = (0, 0, random.uniform(0, 6)); bpy.ops.object.shade_smooth()
    a.data.materials.append(bpy.data.materials['rockmat']); return a
rm = bpy.data.materials.new('rockmat'); rm.use_nodes = True; b = rm.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0.2, 0.11, 0.07, 1); b.inputs['Roughness'].default_value = 0.9; add_haze(rm)
random.seed(7)
for i in range(420):                                                    # v3: more rocks, most of them small and near the rover
    rr_ = 0.15 + 3.35 * random.random() ** 1.6; th = random.uniform(0, 2 * math.pi); x, y = rr_ * math.cos(th), rr_ * math.sin(th)
    xl, yl = x * math.cos(-ROT) - y * math.sin(-ROT), x * math.sin(-ROT) + y * math.cos(-ROT)
    if abs(xl) < 0.25 and abs(yl) < 0.35: continue                    # (the rover's footprint, in v2's layout turned by ROT)
    rock(f'rk{i}', (0.004 + 0.026 * random.random() ** 2.2) * (1 + rr_ * 0.3), (x, y, floor_z(x, y) - 0.002), i)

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
rover.scale = (RS, RS, RS); rover.location = P_J + V(0, 0, 0.003); rover.rotation_euler = (0, 0, math.radians(-35) + ROT)
# MOXIE sits inside the rover's body, front right. A soft glow at its place marks it (the label says it's inside).
MOXIE_LOCAL = V(-0.95, -0.55, 0.98)                       # just outside the body's right side, front (the rover faces -Y; its right is -X)
bpy.ops.mesh.primitive_cube_add(size=1); mx_ = bpy.context.active_object; mx_.name = 'moxie_patch'; mx_.parent = rover
mx_.location = (-0.66, -0.55, 0.98); mx_.scale = (0.02, 0.5, 0.26)
mmx = bpy.data.materials.new('moxie'); mmx.use_nodes = True; nn = mmx.node_tree.nodes; nn.clear()
mxe = nn.new('ShaderNodeEmission'); mxe.inputs['Color'].default_value = (0.05, 0.35, 1.0, 1); oo = nn.new('ShaderNodeOutputMaterial'); mmx.node_tree.links.new(mxe.outputs['Emission'], oo.inputs['Surface']); mx_.data.materials.append(mmx)
for t_, e_ in ((17.9, 0.0), (18.7, 7.0), (21.0, 7.0), (22.8, 0.0)): keyv(mxe.inputs['Strength'], t_, e_)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.42, segments=32, ring_count=16); mh = bpy.context.active_object; mh.name = 'moxie_halo'; mh.parent = rover; mh.location = (-0.72, -0.55, 0.98); mh.scale = (0.45, 1.1, 0.7)
mhm = bpy.data.materials.new('moxie_halo'); mhm.use_nodes = True; nn = mhm.node_tree.nodes; nn.clear(); HLm = mhm.node_tree.links
hg = nn.new('ShaderNodeNewGeometry'); hd = nn.new('ShaderNodeVectorMath'); hd.operation = 'DOT_PRODUCT'; HLm.new(hg.outputs['Normal'], hd.inputs[0]); HLm.new(hg.outputs['Incoming'], hd.inputs[1])
ha = nn.new('ShaderNodeMath'); ha.operation = 'ABSOLUTE'; HLm.new(hd.outputs['Value'], ha.inputs[0]); hpw = nn.new('ShaderNodeMath'); hpw.operation = 'POWER'; hpw.inputs[1].default_value = 3.0; HLm.new(ha.outputs[0], hpw.inputs[0])
hem = nn.new('ShaderNodeEmission'); hem.inputs['Color'].default_value = (0.1, 0.42, 1.0, 1)
hk = nn.new('ShaderNodeMath'); hk.operation = 'MULTIPLY'; HLm.new(hpw.outputs[0], hk.inputs[0]); HLm.new(hk.outputs[0], hem.inputs['Strength'])
HALO_K = hk.inputs[1]
htr = nn.new('ShaderNodeBsdfTransparent'); had = nn.new('ShaderNodeAddShader'); hou = nn.new('ShaderNodeOutputMaterial')      # added on top: fades to nothing, never to black
HLm.new(htr.outputs['BSDF'], had.inputs[0]); HLm.new(hem.outputs['Emission'], had.inputs[1]); HLm.new(had.outputs['Shader'], hou.inputs['Surface']); mh.data.materials.append(mhm)
mh.visible_shadow = False; mh.visible_diffuse = False; mh.visible_glossy = False
for t_, e_ in ((17.9, 0.0), (18.7, 1.4), (19.4, 0.9), (20.1, 1.4), (20.8, 0.9), (21.0, 1.1), (22.8, 0.0)): keyv(HALO_K, t_, e_)   # a slow pulse
mh.hide_render = True; mh.keyframe_insert('hide_render', frame=T(17.9) - 1); mh.hide_render = False; mh.keyframe_insert('hide_render', frame=T(17.9)); mh.hide_render = True; mh.keyframe_insert('hide_render', frame=T(22.8) + 1)
glow = bpy.data.objects.new('moxie', bpy.data.lights.new('moxie', 'POINT')); sc.collection.objects.link(glow)
glow.parent = rover; glow.location = MOXIE_LOCAL; glow.data.color = (0.55, 0.8, 1.0); glow.data.shadow_soft_size = 0.05
def moxie_world():
    bpy.context.view_layer.update(); return rover.matrix_world @ MOXIE_LOCAL
for t_, e_ in ((17.9, 0.0), (18.7, 4.0), (21.0, 4.0), (22.8, 0.0)):
    glow.data.energy = e_; glow.data.keyframe_insert('energy', frame=T(t_))

# ---------- Earth, below and behind the ship's start, seen from its sunlit side (not to scale) ----------
R_E = 70
_D0 = (V(380, -900, 330) - V(-550, -2340, 340)).normalized(); E0 = V(-550, -2340, 340) - _D0 * 260 - V(0, 0, 1) * 150
bpy.ops.mesh.primitive_uv_sphere_add(segments=192, ring_count=96, radius=R_E, location=tuple(E0)); earth = bpy.context.active_object; bpy.ops.object.shade_smooth()
me_ = bpy.data.materials.new('earth'); me_.use_nodes = True; tx = me_.node_tree.nodes.new('ShaderNodeTexImage'); tx.image = img('earth_8k.jpg')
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
# surface detail: solar-cell grids on the wings, crinkled foil, a few equipment boxes on the service module
_p = m_dark.node_tree; _pb = _p.nodes['Principled BSDF']; _cell = _p.nodes.new('ShaderNodeTexBrick'); _cell.inputs['Scale'].default_value = 28; _cell.inputs['Mortar Size'].default_value = 0.03; _cell.offset = 0.0
_cell.inputs['Color1'].default_value = (0.015, 0.03, 0.11, 1); _cell.inputs['Color2'].default_value = (0.02, 0.04, 0.13, 1); _cell.inputs['Mortar'].default_value = (0.35, 0.36, 0.4, 1)
_uvc = _p.nodes.new('ShaderNodeTexCoord'); _p.links.new(_uvc.outputs['Object'], _cell.inputs['Vector']); _p.links.new(_cell.outputs['Color'], _pb.inputs['Base Color'])
_f = m_foil.node_tree; _fn = _f.nodes.new('ShaderNodeTexNoise'); _fn.inputs['Scale'].default_value = 22; _fn.inputs['Detail'].default_value = 6; _fn.inputs['Distortion'].default_value = 2.5
_fb = _f.nodes.new('ShaderNodeBump'); _fb.inputs['Strength'].default_value = 0.35; _f.links.new(_fn.outputs['Fac'], _fb.inputs['Height']); _f.links.new(_fb.outputs['Normal'], _f.nodes['Principled BSDF'].inputs['Normal'])
m_grey = mat('box', (0.32, 0.32, 0.34, 1), 0.6, 0.4)
random.seed(11)
for k in range(10):                                                                                        # equipment boxes round the service module
    an = k / 10 * 2 * math.pi + 0.3; sz = random.uniform(0.08, 0.16)
    spart(cube, m_grey if k % 2 else m_white, (sz, sz * random.uniform(1, 2), sz * 0.7), (math.cos(an) * 0.52, -2.0 + random.uniform(-0.3, 0.3), math.sin(an) * 0.52), (0, an, 0), size=1)
for s_ in (-1, 1):                                                                                         # thruster quads on the capsule
    spart(cyl, m_grey, (0.03, 0.03, 0.08), (s_ * 0.45, 1.7, 0.0), (0, math.radians(90), 0), vertices=12)
    spart(cyl, m_grey, (0.03, 0.03, 0.08), (0.0, 1.7, s_ * 0.45), vertices=12)
# final pass (Jan 2): the hook's ship, less smooth and plastic. Panel seams with rivet rows, crinkled MLI blankets (silver on the
# habitat's end sections, gold on the service module), ribbed radiators, handrails, small greebles, framed solar wings. Still generic.
def _oc(nt): return nt.nodes.new('ShaderNodeTexCoord').outputs['Object']
def crinkle(m, scale, strength):
    nt = m.node_tree; n = nt.nodes; L = nt.links; b_ = n['Principled BSDF']
    vo = n.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = scale; vo.feature = 'SMOOTH_F1' if hasattr(vo, 'feature') else vo.feature
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale * 0.5; nz.inputs['Detail'].default_value = 8; nz.inputs['Distortion'].default_value = 3.0
    L.new(_oc(nt), nz.inputs['Vector']); L.new(nz.outputs['Color'], vo.inputs['Vector'])
    bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength; bp.inputs['Distance'].default_value = 0.02; L.new(vo.outputs['Distance'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b_.inputs['Normal'])
    rr = n.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.12; rr.inputs['To Max'].default_value = 0.4; L.new(nz.outputs['Fac'], rr.inputs['Value']); L.new(rr.outputs['Result'], b_.inputs['Roughness'])
    cv = n.new('ShaderNodeMix'); cv.data_type = 'RGBA'; cv.blend_type = 'MULTIPLY'; cv.inputs['A'].default_value = b_.inputs['Base Color'].default_value
    cr = n.new('ShaderNodeMapRange'); cr.inputs['To Min'].default_value = 0.75; cr.inputs['To Max'].default_value = 1.1; L.new(vo.outputs['Distance'], cr.inputs['Value'])
    cc_ = n.new('ShaderNodeCombineColor'); [L.new(cr.outputs['Result'], cc_.inputs[i]) for i in range(3)]; L.new(cc_.outputs['Color'], cv.inputs['B']); cv.inputs['Factor'].default_value = 1.0
    L.new(cv.outputs['Result'], b_.inputs['Base Color'])
m_mli = mat('mli_silver', (0.82, 0.82, 0.84, 1), 1.0, 0.25); crinkle(m_mli, 14.0, 0.55)
for l_ in list(m_foil.node_tree.links):                                                      # the gold foil: the same stronger crinkle
    if l_.to_socket == m_foil.node_tree.nodes['Principled BSDF'].inputs['Normal']: m_foil.node_tree.links.remove(l_)
crinkle(m_foil, 16.0, 0.5)
# hull: seams on object coordinates, rivet rows along them
_h = m_white.node_tree; _hn = _h.nodes; _hl = _h.links
for l_ in list(_hl):
    if l_.to_socket == _bp.inputs['Height']: _hl.remove(l_)
_hl.new(_oc(_h), _br.inputs['Vector']); _br.inputs['Scale'].default_value = 1.3; _br.inputs['Mortar Size'].default_value = 0.008
_bw = _hn.new('ShaderNodeTexBrick'); _bw.inputs['Scale'].default_value = 1.3; _bw.inputs['Mortar Size'].default_value = 0.03; _hl.new(_oc(_h), _bw.inputs['Vector'])
_rv = _hn.new('ShaderNodeTexVoronoi'); _rv.inputs['Scale'].default_value = 55.0; _rv.inputs['Randomness'].default_value = 0.0; _hl.new(_oc(_h), _rv.inputs['Vector'])
_rd = _hn.new('ShaderNodeMapRange'); _rd.inputs['From Min'].default_value = 0.22; _rd.inputs['From Max'].default_value = 0.12; _hl.new(_rv.outputs['Distance'], _rd.inputs['Value'])
_ns = _hn.new('ShaderNodeMath'); _ns.operation = 'SUBTRACT'; _ns.inputs[0].default_value = 1.0; _hl.new(_bw.outputs['Fac'], _ns.inputs[1])
_rm = _hn.new('ShaderNodeMath'); _rm.operation = 'MULTIPLY'; _hl.new(_rd.outputs['Result'], _rm.inputs[0]); _hl.new(_ns.outputs[0], _rm.inputs[1])
_hh = _hn.new('ShaderNodeMath'); _hh.operation = 'MULTIPLY_ADD'; _hl.new(_rm.outputs[0], _hh.inputs[0]); _hh.inputs[1].default_value = 0.35; _hl.new(_br.outputs['Fac'], _hh.inputs[2])
_hl.new(_hh.outputs[0], _bp.inputs['Height']); _bp.inputs['Strength'].default_value = 1.0; _bp.inputs['Distance'].default_value = 0.02
_sd = _hn.new('ShaderNodeMapRange'); _sd.inputs['To Min'].default_value = 0.72; _sd.inputs['To Max'].default_value = 1.0; _hl.new(_br.outputs['Fac'], _sd.inputs['Value'])   # seams a little darker
_hb = _hn['Principled BSDF']; _src = _hb.inputs['Base Color'].links[0].from_socket if _hb.inputs['Base Color'].links else None
_sm = _hn.new('ShaderNodeMix'); _sm.data_type = 'RGBA'; _sm.blend_type = 'MULTIPLY'; _sm.inputs['Factor'].default_value = 1.0; _sm.inputs['A'].default_value = _hb.inputs['Base Color'].default_value
_cc2 = _hn.new('ShaderNodeCombineColor'); [_hl.new(_sd.outputs['Result'], _cc2.inputs[i]) for i in range(3)]; _hl.new(_cc2.outputs['Color'], _sm.inputs['B'])
if _src: _hl.new(_src, _sm.inputs['A'])
_hl.new(_sm.outputs['Result'], _hb.inputs['Base Color']); M_WHITE_SEAM = _sm
# radiators: coolant ribs
_r = m_rad.node_tree; _wv = _r.nodes.new('ShaderNodeTexWave'); _wv.inputs['Scale'].default_value = 14.0; _r.links.new(_oc(_r), _wv.inputs['Vector'])
_rb = _r.nodes.new('ShaderNodeBump'); _rb.inputs['Strength'].default_value = 0.5; _r.links.new(_wv.outputs['Fac'], _rb.inputs['Height']); _r.links.new(_rb.outputs['Normal'], _r.nodes['Principled BSDF'].inputs['Normal'])
# solar wings: finer cells with a little per-cell tint, glossier; frames and spars round each wing
_cell.inputs['Scale'].default_value = 40; _cell.inputs['Mortar Size'].default_value = 0.025; _pb.inputs['Roughness'].default_value = 0.12
m_frame = mat('frame', (0.5, 0.5, 0.52, 1), 0.8, 0.35)
for s in (-1, 1):
    cx_ = s * 2.0
    for y_ in (-0.35, 0.35): spart(cube, m_frame, (2.44, 0.03, 0.045), (cx_, -2.0 + y_, 0), size=1)
    for x_ in (-1.2, -0.4, 0.4, 1.2): spart(cube, m_frame, (0.03, 0.7, 0.045), (cx_ + x_, -2.0, 0), size=1)
# MLI sleeves on the habitat's end sections (between the rings), the middle left painted
for y_ in (-0.8, 0.8): spart(cyl, m_mli, (0.612, 0.612, 0.38), (0, y_, 0), (math.radians(90), 0, 0), vertices=64)
# an extra radiator below the hull (kept off the view of Mars above)
spart(cube, m_rad, (0.03, 1.1, 0.7), (0.0, -0.3, -1.0), size=1)
spart(cyl, m_white, (0.02, 0.02, 0.2), (0.0, -0.3, -0.68), vertices=8)
# handrails with standoffs along the habitat, and small greebles (boxes, vents, tanks) on the hull
for th in (math.radians(40), math.radians(140), math.radians(220), math.radians(320)):
    cx_, cz_ = math.cos(th), math.sin(th)
    for y0_ in (-0.8, 0.0, 0.8):
        spart(cyl, m_frame, (0.009, 0.009, 0.3), (cx_ * 0.67, y0_, cz_ * 0.67), (math.radians(90), 0, 0), vertices=8)
        for dy_ in (-0.25, 0.25): spart(cyl, m_frame, (0.007, 0.007, 0.035), (cx_ * 0.64, y0_ + dy_, cz_ * 0.64), (0, math.radians(90) - th, 0), vertices=6)
random.seed(23)
for k in range(44):
    th = random.uniform(0, 2 * math.pi); y_ = random.choice([random.uniform(-0.35, 0.35), random.uniform(1.25, 1.55), random.uniform(-1.55, -1.25)])
    sx_, sy_, sz_ = random.uniform(0.03, 0.09), random.uniform(0.03, 0.12), random.uniform(0.015, 0.05)
    o_ = spart(cube, random.choice([m_grey, m_grey, m_white, m_foil, m_frame]), (sx_, sy_, sz_), (math.cos(th) * (0.6 + sz_ / 2), y_, math.sin(th) * (0.6 + sz_ / 2)), (0, math.radians(90) - th, 0), size=1)
for k in range(8):                                                                          # small tanks on the service module
    th = k / 8 * 2 * math.pi + 0.2
    spart(bpy.ops.mesh.primitive_uv_sphere_add, m_white if k % 2 else m_frame, (0.07, 0.07, 0.07), (math.cos(th) * 0.55, -2.35, math.sin(th) * 0.55), segments=16, ring_count=8)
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
    if t < 13.6:                                              # B. the dive: from the ship down onto Jezero, arriving where C starts (log-scale altitude)
        u = seg(t, 10.0, 13.6); start_c, _ = cam_at(9.999); end_c, end_l = cam_at(13.6)
        a0, a1 = start_c.length - R_M, end_c.length - R_M
        alt = math.exp(lerp(math.log(a0), math.log(a1), u))
        w = ((alt - a1) / (a0 - a1)) ** 0.7                    # the ground track closes in on Jezero as the altitude drops
        dirc = lerp(end_c.normalized(), start_c.normalized(), w).normalized()
        c = dirc * (R_M + alt)
        l = lerp(V(0, 0, 0), end_l, smooth(u * 1.6 - 0.35))
        return c, l
    if t < 21.9:                                              # C. low over the floor: push in on the rover, then orbit it
        u = seg(t, 13.6, 17.6); a = math.radians(lerp(-15, -100, seg(t, 13.6, 21.9)))   # from the front round to the right side (MOXIE's side)
        rad = lerp(1.4, 0.55, u); h = lerp(0.25, 0.15, u)
        c = RV + V(math.sin(a + ROT) * rad, -math.cos(a + ROT) * rad, h)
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
for t_, v_ in ((12.2, 0.0), (13.2, 1.0), (23.6, 1.0), (24.7, 0.0)):
    keyv(SKY, t_, v_)
for t_, v_ in ((12.8, 0.0), (13.8, 0.55), (22.6, 0.55), (23.8, 0.0)):
    for h_ in HAZE: keyv(h_, t_, v_)
# less motion blur where the camera moves fastest (the dive and the rise), so the new detail reads
for t_, v_ in ((0, 0.35), (10.0, 0.35), (10.6, 0.12), (11.9, 0.12), (12.2, 0.05), (12.8, 0.05), (13.1, 0.12), (13.4, 0.12), (13.8, 0.35), (21.9, 0.35), (22.3, 0.12), (25.5, 0.12), (26.0, 0.3)):
    sc.render.motion_blur_shutter = v_; sc.keyframe_insert('render.motion_blur_shutter', frame=T(t_))
# v3: dust in the air round the rover: a bounded volume (light shafts past the rover in the low sun) and drifting motes
bpy.ops.mesh.primitive_cube_add(size=1, location=tuple(RV + V(0, 0, 1.2))); dv = bpy.context.active_object; dv.name = 'dust'; dv.scale = (16, 16, 2.6)
mdv = bpy.data.materials.new('dust'); mdv.use_nodes = True; nn = mdv.node_tree.nodes; nn.clear()
pv = nn.new('ShaderNodeVolumePrincipled'); pv.inputs['Color'].default_value = (0.9, 0.62, 0.4, 1); pv.inputs['Anisotropy'].default_value = 0.6
oo = nn.new('ShaderNodeOutputMaterial'); mdv.node_tree.links.new(pv.outputs['Volume'], oo.inputs['Volume']); dv.data.materials.append(mdv)
DUST = float(opt('--dust', 0.02))
for t_, v_ in ((13.4, 0.0), (14.2, DUST), (21.9, DUST), (22.6, 0.0)): keyv(pv.inputs['Density'], t_, v_)   # only while the camera is low, inside the box
dv.hide_render = True; dv.keyframe_insert('hide_render', frame=T(13.4)); dv.hide_render = False; dv.keyframe_insert('hide_render', frame=T(13.4) + 1); dv.hide_render = True; dv.keyframe_insert('hide_render', frame=T(22.6) + 1)
sc.cycles.volume_bounces = 0; sc.cycles.volume_step_rate = 4.0
random.seed(31); bm = bmesh.new()
_path = [cam_at(13.6 + k * 0.1)[0] for k in range(84)]
for ob in [o for o in bpy.data.objects if o.name.startswith('rk')]:     # big rocks right by the lens would compete with the rover: shrink them
    dmin = min((ob.location - q).length for q in _path)
    if dmin < 0.5: ob.scale = tuple(v * (0.35 + 0.65 * dmin / 0.5) for v in ob.scale)
for i in range(350):
    c_ = RV + V(random.uniform(-1.8, 1.8), random.uniform(-1.8, 1.8), random.uniform(0.02, 0.55))
    if min((c_ - q).length for q in _path) < 0.3: continue               # none right in front of the lens (they'd be big blurred blobs)
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=random.uniform(0.0012, 0.0035), matrix=__import__('mathutils').Matrix.Translation(c_))
mme = bpy.data.meshes.new('motes'); bm.to_mesh(mme); bm.free(); motes = bpy.data.objects.new('motes', mme); sc.collection.objects.link(motes)
mmt = bpy.data.materials.new('mote'); mmt.use_nodes = True; nn = mmt.node_tree.nodes; nn.clear(); ML = mmt.node_tree.links
dfb = nn.new('ShaderNodeBsdfDiffuse'); dfb.inputs['Color'].default_value = (0.85, 0.62, 0.45, 1); trb = nn.new('ShaderNodeBsdfTranslucent'); trb.inputs['Color'].default_value = (1.0, 0.75, 0.5, 1)
mxs = nn.new('ShaderNodeMixShader'); mxs.inputs['Fac'].default_value = 0.6; oo = nn.new('ShaderNodeOutputMaterial')
ML.new(dfb.outputs['BSDF'], mxs.inputs[1]); ML.new(trb.outputs['BSDF'], mxs.inputs[2]); ML.new(mxs.outputs['Shader'], oo.inputs['Surface']); motes.data.materials.append(mmt)
motes.visible_shadow = False
for t_, p_ in ((13.0, V(-0.35, -0.12, 0)), (23.2, V(0.35, 0.12, 0.03))):     # a light wind
    motes.location = p_; motes.keyframe_insert('location', frame=T(t_))
for fcv in (motes.animation_data.action.layers[0].strips[0].channelbags[0].fcurves if hasattr(motes.animation_data.action, 'layers') else motes.animation_data.action.fcurves):
    for kp in fcv.keyframe_points: kp.interpolation = 'LINEAR'
motes.hide_render = True; motes.keyframe_insert('hide_render', frame=T(13.0)); motes.hide_render = False; motes.keyframe_insert('hide_render', frame=T(13.0) + 1); motes.hide_render = True; motes.keyframe_insert('hide_render', frame=T(23.2))
# v3: the dusty sky's soft fill in the low-sun ground shots, so shadows aren't black (seen by nothing directly)
fill = bpy.data.objects.new('skyfill', bpy.data.lights.new('skyfill', 'SUN')); sc.collection.objects.link(fill)
fill.data.angle = math.radians(120); fill.data.color = (1.0, 0.78, 0.6); fill.rotation_euler = (0, 0, 0); fill.data.use_shadow = False if hasattr(fill.data, 'use_shadow') else None
for t_, e_ in ((12.4, 0.0), (13.6, float(opt('--fill', 0.7))), (22.6, float(opt('--fill', 0.7))), (23.8, 0.0)):
    fill.data.energy = e_; fill.data.keyframe_insert('energy', frame=T(t_))
earth.hide_render = False; earth.keyframe_insert('hide_render', frame=T(10.6)); earth.hide_render = True; earth.keyframe_insert('hide_render', frame=T(10.6) + 1)   # gone before the ground shots
# v3: depth of field on the rover shots, focused on what the camera looks at
cam.data.dof.use_dof = True; cam.data.dof.focus_object = look
for t_, v_ in ((13.6, 64.0), (14.6, float(opt('--fstop', 4.0))), (21.6, float(opt('--fstop', 4.0))), (22.6, 64.0)):
    cam.data.dof.aperture_fstop = v_; cam.data.dof.keyframe_insert('aperture_fstop', frame=T(t_))
# Jezero's pin: a small dot and a thin ring on the landing site, kept the same size on screen as the camera rises
def emit_mat(name, col):
    m = bpy.data.materials.new(name); m.use_nodes = True; nn = m.node_tree.nodes; nn.clear()
    e_ = nn.new('ShaderNodeEmission'); e_.inputs['Color'].default_value = col; o_ = nn.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(e_.outputs['Emission'], o_.inputs['Surface']); return m, e_
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=24, ring_count=12, location=tuple(P_J)); pin = bpy.context.active_object
mp, pe = emit_mat('pin', (0.55, 0.8, 1.0, 1)); pin.data.materials.append(mp)
bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=0.06, major_segments=64, minor_segments=8, location=tuple(P_J)); ring = bpy.context.active_object
mr_, re_ = emit_mat('pinring', (0.55, 0.8, 1.0, 1)); ring.data.materials.append(mr_)
for t_, e_ in ((24.2, 0.0), (25.0, 6.0), (END, 6.0)):
    keyv(pe.inputs['Strength'], t_, e_); keyv(re_.inputs['Strength'], t_, e_ * 0.8)
for f in range(T(24.0), T(END) + 1):
    d_ = (cam_at((f - 1) / FPS)[0] - P_J).length
    pin.scale = (0.0035 * d_,) * 3; pin.keyframe_insert('scale', frame=f)              # about 0.2 degrees across on screen
    rg = 0.021 * d_ * (1 + 0.15 * math.sin((f - 1) / FPS * 5)); ring.scale = (rg, rg, rg); ring.keyframe_insert('scale', frame=f)
for ob in (pin, ring):
    ob.hide_render = True; ob.keyframe_insert('hide_render', frame=T(24.0) - 1); ob.hide_render = False; ob.keyframe_insert('hide_render', frame=T(24.0))
    ob.visible_shadow = False; ob.visible_diffuse = False; ob.visible_glossy = False

# ---------- final pass (Jan 2): realism and the v3 weak spots ----------
# 1. Dust on the rover: real Perseverance is dusted on its upward faces after years in Jezero (NASA photos). A dusty layer over every
#    rover material, strongest on faces that point up, broken up by noise; a thin coat everywhere.
_rover_obs = [o for o in dst.objects if o is not None and o.type == 'MESH' and o.name in sc.objects]
def dusty(m, amt):
    nt = m.node_tree; n = nt.nodes; L = nt.links
    outs = [x for x in n if x.type == 'OUTPUT_MATERIAL' and x.inputs['Surface'].links]
    if not outs: return
    out = outs[0]; src = out.inputs['Surface'].links[0].from_socket
    dp = n.new('ShaderNodeBsdfPrincipled'); dp.inputs['Base Color'].default_value = (0.5, 0.31, 0.19, 1); dp.inputs['Roughness'].default_value = 0.95
    dp.inputs['Specular IOR Level'].default_value = 0.2
    g = n.new('ShaderNodeNewGeometry'); sz = n.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Normal'], sz.inputs[0])
    up = n.new('ShaderNodeMapRange'); up.inputs['From Min'].default_value = 0.3; up.inputs['From Max'].default_value = 0.95; L.new(sz.outputs['Z'], up.inputs['Value'])
    no = n.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 90.0; no.inputs['Detail'].default_value = 8; no.inputs['Roughness'].default_value = 0.65; L.new(g.outputs['Position'], no.inputs['Vector'])
    nr = n.new('ShaderNodeMapRange'); nr.inputs['From Min'].default_value = 0.35; nr.inputs['From Max'].default_value = 0.7; nr.inputs['To Min'].default_value = 0.25; nr.inputs['To Max'].default_value = 1.0; L.new(no.outputs['Fac'], nr.inputs['Value'])
    f1 = n.new('ShaderNodeMath'); f1.operation = 'MULTIPLY'; L.new(up.outputs['Result'], f1.inputs[0]); L.new(nr.outputs['Result'], f1.inputs[1])
    f2 = n.new('ShaderNodeMath'); f2.operation = 'MULTIPLY_ADD'; f2.use_clamp = True; L.new(f1.outputs[0], f2.inputs[0]); f2.inputs[1].default_value = amt; f2.inputs[2].default_value = 0.07
    mx_ = n.new('ShaderNodeMixShader'); L.new(f2.outputs[0], mx_.inputs['Fac']); L.new(src, mx_.inputs[1]); L.new(dp.outputs['BSDF'], mx_.inputs[2]); L.new(mx_.outputs['Shader'], out.inputs['Surface'])
_done = set()
for o in _rover_obs:
    for sl in o.material_slots:
        if sl.material and sl.material.use_nodes and sl.material.name not in _done:
            _done.add(sl.material.name); dusty(sl.material, float(opt('--rdust', 0.55)))
# 2. A rim light behind the rover (opposite the camera, a little above), lighting the rover only (light linking, no shadow),
#    so its edges separate from the ground in the low sun. It casts shadows (on the rover only), so only edges catch it. Stylised.
rim = bpy.data.objects.new('rim', bpy.data.lights.new('rim', 'AREA')); sc.collection.objects.link(rim)
rim.data.shape = 'DISK'; rim.data.size = 0.2; rim.data.color = (1.0, 0.84, 0.66); rim.visible_camera = False
rx = bpy.data.collections.new('rim_rx')
for o in _rover_obs: rx.objects.link(o)
rim.light_linking.receiver_collection = rx
RIM = float(opt('--rim', 110.0)); _rc = RV + V(0, 0, 0.1)
for f in range(T(13.4), T(22.8) + 1):
    c_ = cam_at((f - 1) / FPS)[0]; dxy = V(_rc.x - c_.x, _rc.y - c_.y, 0).normalized()
    rim.location = _rc + dxy * 0.9 + V(0, 0, 0.14); rim.rotation_euler = (_rc - rim.location).to_track_quat('-Z', 'Y').to_euler()
    rim.keyframe_insert('location', frame=f); rim.keyframe_insert('rotation_euler', frame=f)
for t_, e_ in ((13.4, 0.0), (14.2, RIM), (22.0, RIM), (22.8, 0.0)):
    rim.data.energy = e_; rim.data.keyframe_insert('energy', frame=T(t_))
# 3. The ship (the hook): uneven paint wear and grime on the hull, rougher where worn; a faint Earthshine fill while Earth is near
for m_, sc_, lo_, hi_ in ((m_white, 11.0, 0.22, 0.55), (m_grey, 18.0, 0.3, 0.6), (m_rad, 9.0, 0.35, 0.7)):
    nt = m_.node_tree; n = nt.nodes; L = nt.links; b_ = n['Principled BSDF']
    tc_ = n.new('ShaderNodeTexCoord'); wn = n.new('ShaderNodeTexNoise'); wn.inputs['Scale'].default_value = sc_; wn.inputs['Detail'].default_value = 10; wn.inputs['Roughness'].default_value = 0.6
    L.new(tc_.outputs['Object'], wn.inputs['Vector'])
    rr_ = n.new('ShaderNodeMapRange'); rr_.inputs['From Min'].default_value = 0.35; rr_.inputs['From Max'].default_value = 0.7; rr_.inputs['To Min'].default_value = lo_; rr_.inputs['To Max'].default_value = hi_
    L.new(wn.outputs['Fac'], rr_.inputs['Value']); L.new(rr_.outputs['Result'], b_.inputs['Roughness'])
    gr = n.new('ShaderNodeMapRange'); gr.inputs['From Min'].default_value = 0.4; gr.inputs['From Max'].default_value = 0.75; gr.inputs['To Min'].default_value = 1.0; gr.inputs['To Max'].default_value = 0.8
    L.new(wn.outputs['Fac'], gr.inputs['Value'])
    gm_ = n.new('ShaderNodeMix'); gm_.data_type = 'RGBA'; gm_.blend_type = 'MULTIPLY'; gm_.inputs['Factor'].default_value = 1.0
    gm_.inputs['A'].default_value = b_.inputs['Base Color'].default_value; gm_.inputs['B'].default_value = (0.78, 0.74, 0.68, 1)
    cm_ = n.new('ShaderNodeMix'); cm_.data_type = 'RGBA'; cm_.inputs['A'].default_value = b_.inputs['Base Color'].default_value; L.new(gm_.outputs['Result'], cm_.inputs['B'])
    inv = n.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; L.new(gr.outputs['Result'], inv.inputs[1])
    fx = n.new('ShaderNodeMath'); fx.operation = 'MULTIPLY'; fx.inputs[1].default_value = 5.0; fx.use_clamp = True; L.new(inv.outputs[0], fx.inputs[0]); L.new(fx.outputs[0], cm_.inputs['Factor'])
    if b_.inputs['Base Color'].links:                                                      # keep what already feeds the colour (the hull's seams)
        src_ = b_.inputs['Base Color'].links[0].from_socket; L.new(src_, gm_.inputs['A']); L.new(src_, cm_.inputs['A'])
    L.new(cm_.outputs['Result'], b_.inputs['Base Color'])
es = bpy.data.objects.new('earthshine', bpy.data.lights.new('earthshine', 'SUN')); sc.collection.objects.link(es)
es.data.angle = math.radians(8); es.data.color = (0.55, 0.7, 1.0); es.data.use_shadow = False if hasattr(es.data, 'use_shadow') else None
_ed = (earth.location - ship_at(1.0)).normalized(); es.rotation_euler = (-_ed).to_track_quat('-Z', 'Y').to_euler()
for t_, e_ in ((0.0, float(opt('--eshine', 0.5))), (6.0, 0.2), (10.0, 0.0)):
    es.data.energy = e_; es.data.keyframe_insert('energy', frame=T(t_))
# 3b. A cool rim light on the ship (the hook), from behind it as seen from the camera, lighting the ship only (light linking, with shadows)
srim = bpy.data.objects.new('shiprim', bpy.data.lights.new('shiprim', 'SUN')); sc.collection.objects.link(srim)
srim.data.angle = math.radians(4); srim.data.color = (0.62, 0.8, 1.0)
srx = bpy.data.collections.new('shiprim_rx')
for o in ship.children: srx.objects.link(o)
srim.light_linking.receiver_collection = srx
for f in range(T(0), T(10.6) + 1):
    t_ = (f - 1) / FPS; c_ = cam_at(t_)[0]; s_ = ship_at(t_); tr_ = ((c_ - s_).normalized() - up * 0.4).normalized()   # travels from behind and above the ship toward the camera
    srim.rotation_euler = tr_.to_track_quat('-Z', 'Y').to_euler(); srim.keyframe_insert('rotation_euler', frame=f)
for t_, e_ in ((0.0, float(opt('--srim', 9.0))), (10.0, float(opt('--srim', 9.0))), (10.6, 0.0)):
    srim.data.energy = e_; srim.data.keyframe_insert('energy', frame=T(t_))
# 4. Cleaner ground shots: more samples and a tighter noise threshold while the camera is low (the grain in the dusty sky)
GS = int(opt('--gsamples', 6))
def _samples(scene, *a_):
    low = T(13.4) <= scene.frame_current <= T(22.8)
    scene.cycles.samples = GS if low else SAMPLES; scene.cycles.adaptive_threshold = 0.02 if low else 0.04
bpy.app.handlers.frame_change_pre.append(_samples)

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
