# Lamp check for the film shot (round 3): a lamp 2 m over a flat grey plane with a post beside it, rendered from straight above with the same
# renderer as the shot. Measures how the lit ground falls off with distance (inverse square, times the cosine of the incidence, is expected)
# and which way the post's shadow points (away from the lamp). usage: python film_lamptest.py OUT.json
import sys, json, math, numpy as np, bpy, os, tempfile
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
me = bpy.data.meshes.new("plane"); me.from_pydata([(-10, -10, 0), (10, -10, 0), (10, 10, 0), (-10, 10, 0)], [], [(0, 1, 2, 3)]); pl = bpy.data.objects.new("plane", me); sc.collection.objects.link(pl)
m = bpy.data.materials.new("grey"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new("ShaderNodeOutputMaterial"); d = nt.nodes.new("ShaderNodeBsdfDiffuse"); d.inputs["Color"].default_value = (0.5, 0.5, 0.5, 1)
nt.links.new(d.outputs[0], o.inputs["Surface"]); me.materials.append(m)
import bmesh
bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(0.1, 0.1, 1.0), verts=bm.verts); bmesh.ops.translate(bm, vec=(1.0, 0.0, 0.5), verts=bm.verts)
pm = bpy.data.meshes.new("post"); bm.to_mesh(pm); pm.materials.append(m); po = bpy.data.objects.new("post", pm); sc.collection.objects.link(po)
po.visible_camera = False                                                       # the camera sees only the ground; the post still casts its shadow
H, P = 2.0, 1000.0
ld = bpy.data.lights.new("lamp", sys.argv[2] if len(sys.argv) > 2 else "POINT"); ld.energy = P; ld.shadow_soft_size = 0.0
if ld.type == "SPOT": ld.spot_size = math.radians(170); ld.spot_blend = 0.0
lo = bpy.data.objects.new("lamp", ld); sc.collection.objects.link(lo); lo.location = (0, 0, H)
cd = bpy.data.cameras.new("cam"); cd.type = "ORTHO"; cd.ortho_scale = 10.0; cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); cam.location = (0, 0, 50); sc.camera = cam
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 256; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 0; sc.render.resolution_x = sc.render.resolution_y = 200
sc.view_settings.view_transform = "Standard"; sc.world = bpy.data.worlds.new("w"); sc.world.use_nodes = True; sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.0
sc.render.image_settings.file_format = "OPEN_EXR"; f = os.path.join(tempfile.mkdtemp(), "lamp.exr"); sc.render.filepath = f; bpy.ops.render.render(write_still=True)
img = bpy.data.images.load(f); a = np.array(img.pixels[:], np.float32).reshape(200, 200, 4)[..., 0]           # rows bottom to top
ys, xs = np.mgrid[0:200, 0:200]; X = (xs + 0.5) / 200 * 10 - 5; Y = (ys + 0.5) / 200 * 10 - 5; r = np.hypot(X, Y); dist = np.hypot(r, H); cosi = H / dist
# expected radiance of a grey (0.5) diffuse plane: 0.5/pi * P/(4 pi) * cos(i) / d^2
exp_ = 0.5 / math.pi * P / (4 * math.pi) * cosi / dist ** 2
free = (np.abs(Y) > 0.4) | (X < 0.8)                                            # away from the post's shadow
sel = free & (r > 0.3) & (r < 4.8); k = np.polyfit(np.log(dist[sel]), np.log(a[sel] / cosi[sel]), 1)[0]
ratio = a[sel] / exp_[sel]
sh = (np.abs(Y) < 0.03) & (X > 1.12) & (X < 2.0); shadow_mean = float(a[sh].mean() / exp_[sh].mean())          # the post (1 m tall, lamp 2 m up) shades x = 1.05 to 2.1 m on its far side
opp = (np.abs(Y) < 0.03) & (X < -1.12) & (X > -2.0); opp_mean = float(a[opp].mean() / exp_[opp].mean())
out = {"light": ld.type, "falloff_exponent": float(k), "expected_exponent": -2.0, "rendered_over_expected": [float(np.percentile(ratio, 5)), float(np.median(ratio)), float(np.percentile(ratio, 95))],
       "behind_post_away_from_lamp_relative": shadow_mean, "same_distance_on_the_lamp_side_relative": opp_mean}
json.dump(out, open(sys.argv[1], "w"), indent=1); print(out)
