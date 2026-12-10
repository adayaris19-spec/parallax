# Base layout, ground marks, rocks, hardware, lamps and motion for film_scene.py (executed inside it, shares its names).
# Published designs: NASA Habitat Demonstration Unit, Space Exploration Vehicle, RASSOR (github.com/nasa/NASA-3D-Resources).
# Modelled by us: where things stand, the lamp masts and lamps, cables, wear, rocks, tracks, bootprints, thrown soil, the rover's route and speed,
# and (round 2, film_hw.py) the flight-hardware dressing: blankets, radiators, handrails, harnesses, labels, tanks, antennas.
import cv2
MOD = f"{DATA}/models_plain"
HAB = (16.0, 64.0, 24.0)                                 # x, y (m), yaw (deg); round 2 moved the base right so the camera can pan to the Earth late in the shot
RAS = (21.0, 60.0, -35.0)
MASTS = [(6.0, 19.0), (9.0, 46.0), (26.0, 52.0), (6.0, 82.0)]          # the first stands near the camera's path and lights the ground in front of it
WORKL = [((11.0, 12.5), [(-5.0, 15.5)]), ((-10.5, 31.0), [(3.0, 22.0)])]      # round 3: low work lights on tripods (1.8 m), out of frame, raking across the near ground from both sides
LAMP_COL = (1.0, 0.995, 0.99)                                                  # 5700 K LEDs, about the Sun's colour (5772 K), so soil keeps its colour under them
def smooth_path(ctrl, step=0.05):
    p = np.array(ctrl, np.float64)
    for _ in range(5): q = np.empty((2 * len(p) - 2, 2)); q[0::2] = 0.75 * p[:-1] + 0.25 * p[1:]; q[1::2] = 0.25 * p[:-1] + 0.75 * p[1:]; p = np.vstack([p[:1], q, p[-1:]])
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); t = np.arange(0, s[-1], step); return np.stack([np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])], 1)
def offset(path, d):
    g = np.gradient(path, axis=0); g /= np.linalg.norm(g, axis=1, keepdims=True) + 1e-9; return path + d * np.stack([-g[:, 1], g[:, 0]], 1)
def at(path, s, step=0.05):
    i = min(max(s / step, 0), len(path) - 2); k = int(i); a = i - k; p = path[k] * (1 - a) + path[k + 1] * a; f = path[min(k + 6, len(path) - 1)] - path[max(k - 6, 0)]; return p, f / np.linalg.norm(f)
ROAD = smooth_path([(-60, 22), (-38, 27), (-20, 31), (-4, 35.5), (10, 41), (24, 49), (36, 60), (44, 75)])      # an old route the rovers keep to
SPUR = smooth_path([(10, 41), (12.5, 50), (13.5, 57), (13.0, 61)])                                        # to the habitat's door
ROAD2 = smooth_path([(-30, 17), (-12, 20.5), (2, 23.5), (14, 27), (30, 34)])                                # an older route, under the near lamps
ROAD3 = smooth_path([(-14, 62), (-4, 47), (4, 36), (9, 24), (12, 11)])                                      # round 3: a route crossing the others, to the work area
ROVER_S0, ROVER_V = E("ROVER_S0", 63.0), E("ROVER_V", 1.9)                    # start along the route (m) and speed (m/s); the SEV's published top speed is 10 km/h (2.8 m/s)
ROVER_TB, ROVER_A = E("ROVER_TB", 0.6), E("ROVER_A", 0.5)                      # round 3: it brakes from sim second 0.6 at 0.5 m/s2 (a third of lunar g: within what wheels on regolith can hold) and parks at the base
def rover_v(t): return ROVER_V if t <= ROVER_TB else max(0.0, ROVER_V - ROVER_A * (t - ROVER_TB))
def rover_s(t):
    """distance along the route (m) at sim time t (s); before t = 0 it was already driving at ROVER_V"""
    if t <= ROVER_TB: return ROVER_S0 + ROVER_V * t
    tt = min(t - ROVER_TB, ROVER_V / ROVER_A); return ROVER_S0 + ROVER_V * ROVER_TB + ROVER_V * tt - 0.5 * ROVER_A * tt * tt
ROVER_STOP = ROVER_TB + ROVER_V / ROVER_A
GAUGE = 1.70                                                                   # half the distance between the SEV's wheel rows (from the model)
WALK = [smooth_path(c) for c in ([(13.0, 59.5), (11.0, 55.0), (10.0, 50.0), (9.3, 47.0)], [(14.0, 59.0), (18.0, 58.5), (20.5, 59.0)], [(12.5, 60.0), (8.0, 64.0), (6.5, 72.0), (6.0, 81.0)],
                                   [(20.0, 60.5), (24.0, 56.0), (25.6, 53.0)], [(6.3, 19.8), (4.0, 22.0), (1.0, 24.5), (-1.5, 27.0), (-2.0, 33.0)], [(6.8, 19.5), (9.0, 22.5), (10.5, 26.5), (10.0, 36.0)],
                                   [(13.5, 59.0), (17.0, 63.0), (22.0, 68.0), (26.5, 71.5)], [(12.0, 60.5), (9.5, 61.0), (7.5, 60.0)], [(12.8, 59.5), (13.5, 56.0), (16.5, 55.5), (21.0, 59.5)],
                                   [(6.3, 18.8), (8.5, 15.5), (10.6, 13.0)], [(5.7, 19.5), (0.0, 21.0), (-6.0, 25.0), (-10.0, 30.5)], [(-1.6, 30.0), (2.5, 30.5), (8.0, 29.0), (12.0, 31.0)])]
def keepout(x, y, D):
    """no crater bigger than 1 m where something stands or a route runs (a base would be built on cleared, even ground)"""
    if D < 1.0: return False
    for (px, py) in [HAB[:2], RAS[:2]] + MASTS:
        if math.hypot(x - px, y - py) < 7 + D / 2: return True
    d = min(np.min(np.hypot(P_[::20, 0] - x, P_[::20, 1] - y)) for P_ in (ROAD, ROAD2, ROAD3)); return d < 4.5 + D / 2
LAYOUT["keepout"] = keepout

# ---- marks: tracks, bootprints, soil fillets round rocks; a height (m) and a soil-darkening map at 3 cm, for the regolith's displacement
MB = (-50.0, 50.0, -6.0, 100.0); MR = 0.03
def build_marks(rocks):
    W, H = int((MB[1] - MB[0]) / MR), int((MB[3] - MB[2]) / MR); Z = np.zeros((H, W), np.float32); D = np.zeros((H, W), np.float32)
    P = lambda a: np.round((np.asarray(a) - np.array([MB[0], MB[2]])) / MR * 16).astype(np.int32)
    rut = np.zeros((H, W), np.uint8); cl = np.zeros((H, W), np.uint8)
    for path, k in ((ROAD, 3), (SPUR, 2), (ROAD2, 2), (ROAD3, 1)):
        for rep in range(k):                                                     # several passes, not exactly in the same ruts
            jit = 0.18 * (rep - (k - 1) / 2)
            for side in (-GAUGE - 0.165, -GAUGE + 0.165, GAUGE - 0.165, GAUGE + 0.165):   # round 3: each wheel pod is a pair of wheels 0.64 m over both: twin ruts
                c = offset(path, side + jit); cv2.polylines(rut, [P(c)], False, 255, max(1, int(round(0.29 / MR))), cv2.LINE_AA, 4)
                g = np.gradient(c, axis=0); g /= np.linalg.norm(g, axis=1, keepdims=True) + 1e-9; nr = np.stack([-g[:, 1], g[:, 0]], 1)
                for i in range(0, len(c), 3):                                    # tread bars every 15 cm
                    if MB[0] < c[i, 0] < MB[1] and MB[2] < c[i, 1] < MB[3]:
                        cv2.line(cl, tuple(P(c[i] - 0.13 * nr[i] + 0.03 * g[i])), tuple(P(c[i] + 0.13 * nr[i] - 0.03 * g[i])), 255, max(1, int(round(0.04 / MR))), cv2.LINE_AA, 4)
    r = cv2.GaussianBlur(rut.astype(np.float32) / 255, (0, 0), 1.2); Z -= 0.028 * r; Z += 0.012 * np.clip(cv2.GaussianBlur(r, (0, 0), 5) - r, 0, 1)      # pressed ruts, soil pushed to their sides
    Z -= 0.008 * cv2.GaussianBlur(cl.astype(np.float32) / 255, (0, 0), 0.7) * r; D += 0.10 * r
    bp = np.zeros((H, W), np.uint8); rib = np.zeros((H, W), np.uint8); prng = np.random.default_rng(4)
    for w in WALK:
        n = int(len(w) * 0.05 / 0.55)
        for k in range(n):
            p, f = at(w, k * 0.55 + prng.uniform(-0.05, 0.05)); side = 1 if k % 2 else -1; nr = np.array([-f[1], f[0]]); q = p + side * 0.14 * nr; ang = math.degrees(math.atan2(f[1], f[0])) + side * 6 + prng.normal(0, 7)
            c = P(q); cv2.ellipse(bp, (int(c[0]), int(c[1])), (int(0.16 / MR * 16), int(0.065 / MR * 16)), ang, 0, 360, 255, -1, cv2.LINE_AA, 4)
            for j in range(-3, 4):
                fa = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))]); na = np.array([-fa[1], fa[0]]); m = q + fa * j * 0.042
                cv2.line(rib, tuple(P(m - 0.05 * na)), tuple(P(m + 0.05 * na)), 255, 1, cv2.LINE_AA, 4)
    b = cv2.GaussianBlur(bp.astype(np.float32) / 255, (0, 0), 0.6); Z -= 0.016 * b; Z += 0.004 * cv2.GaussianBlur(rib.astype(np.float32) / 255, (0, 0), 0.5) * b; D += 0.12 * b
    Z += 0.006 * np.clip(cv2.GaussianBlur(b, (0, 0), 3) - b, 0, 1) * 2                # soil kicked out round each print
    for (x, y, s) in rocks:                                                        # a fillet of soil banked against the foot of each rock
        if s < 0.12 or not (MB[0] < x < MB[1] and MB[2] < y < MB[3]): continue
        c = ((x - MB[0]) / MR, (y - MB[2]) / MR); rad = 0.55 * s / MR; i0, i1, j0, j1 = int(max(c[0] - 2 * rad, 0)), int(min(c[0] + 2 * rad + 1, W)), int(max(c[1] - 2 * rad, 0)), int(min(c[1] + 2 * rad + 1, H))
        if i0 >= i1 or j0 >= j1: continue
        yy, xx = np.mgrid[j0:j1, i0:i1]; rho = np.hypot(xx - c[0], yy - c[1]) / rad; Z[j0:j1, i0:i1] += (0.10 * s * np.exp(-((rho - 0.95) / 0.35) ** 2)).astype(np.float32)
    img = bpy.data.images.new("marks", W, H, float_buffer=True, alpha=False); px = np.zeros((H, W, 4), np.float32); px[..., 0] = Z; px[..., 1] = np.clip(D, 0, 0.3); px[..., 3] = 1
    img.pixels.foreach_set(px.reshape(-1)); img.colorspace_settings.name = "Non-Color"; log("marks map", W, H); return img
def add_marks(img):
    """adds the marks to the near regolith: height to its displacement, darker pressed soil to its colour"""
    nt = REG.node_tree; disp = [n for n in nt.nodes if n.type == "DISPLACEMENT"][0]; geo = [n for n in nt.nodes if n.type == "NEW_GEOMETRY"][0]
    mp = N_(nt, "ShaderNodeMapping", vector_type="POINT"); mp.inputs["Location"].default_value = (-MB[0] / (MB[1] - MB[0]), -MB[2] / (MB[3] - MB[2]), 0); mp.inputs["Scale"].default_value = (1 / (MB[1] - MB[0]), 1 / (MB[3] - MB[2]), 1)
    L_(nt, geo.outputs["Position"], mp.inputs["Vector"]); tx = N_(nt, "ShaderNodeTexImage", interpolation="Cubic", extension="CLIP"); tx.image = img; L_(nt, mp.outputs[0], tx.inputs["Vector"])
    sep = N_(nt, "ShaderNodeSeparateColor"); L_(nt, tx.outputs["Color"], sep.inputs[0])
    old = disp.inputs["Height"].links[0].from_socket; L_(nt, math_(nt, "ADD", old, sep.outputs[0]), disp.inputs["Height"])
    mix = [n for n in nt.nodes if n.type == "MIX" and n.blend_type == "MULTIPLY"][0]; src = mix.inputs[6].links[0].from_socket
    dk = N_(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY", i_Factor=1.0); L_(nt, src, dk.inputs[6])
    f = math_(nt, "SUBTRACT", 1.0, sep.outputs[1]); cv = N_(nt, "ShaderNodeCombineColor"); [L_(nt, f, cv.inputs[k]) for k in range(3)]; L_(nt, cv.outputs[0], dk.inputs[7]); L_(nt, dk.outputs[2], mix.inputs[6])

# ---- rocks: a size spread like the lunar highlands, N(>D) = 6e-4 D^-2.5 per square metre (modelled), smaller ones only where the camera can see them
def rock_meshes(n=40):
    out = []; r = np.random.default_rng(77)
    for k in range(n):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=0.5); co = np.array([v.co[:] for v in bm.verts])
        u = co / np.linalg.norm(co, axis=1, keepdims=True); rad = np.full(len(co), 0.5)
        for _ in range(r.integers(5, 11)):                                         # broken faces: cut by random planes
            nrm = r.normal(size=3); nrm /= np.linalg.norm(nrm); d = r.uniform(0.28, 0.45); t = u @ nrm; cut = t > 1e-3; rad[cut] = np.minimum(rad[cut], d / t[cut])
        for f_, a_ in ((3.0, 0.05), (7.0, 0.02), (17.0, 0.008)):                     # weathered, uneven surfaces
            ph = r.uniform(0, 6.28, 3); rad *= 1 + a_ * np.sin(f_ * u[:, 0] + ph[0]) * np.sin(f_ * u[:, 1] + ph[1]) * np.sin(f_ * u[:, 2] + ph[2]) * 2
        co = u * rad[:, None] * np.array([1.0, r.uniform(0.6, 1.0), r.uniform(0.45, 0.85)])
        for v, c in zip(bm.verts, co): v.co = c
        me = bpy.data.meshes.new(f"rock{k}"); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(38)); out.append(me)
    return out
def rock_material():
    m = bpy.data.materials.new("rock"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); out = N_(nt, "ShaderNodeOutputMaterial"); geo = N_(nt, "ShaderNodeNewGeometry")
    oi = N_(nt, "ShaderNodeObjectInfo"); n1 = N_(nt, "ShaderNodeTexNoise", i_Scale=14.0, i_Detail=8.0, i_Roughness=0.62); L_(nt, geo.outputs["Position"], n1.inputs["Vector"])
    n2 = N_(nt, "ShaderNodeTexNoise", i_Scale=70.0, i_Detail=4.0); L_(nt, geo.outputs["Position"], n2.inputs["Vector"])
    alb = math_(nt, "ADD", math_(nt, "MULTIPLY", oi.outputs["Random"], 0.20), 0.13); alb = math_(nt, "MULTIPLY", alb, math_(nt, "ADD", math_(nt, "MULTIPLY", n1.outputs[0], 0.5), 0.75))
    up = math_(nt, "POWER", math_(nt, "MAXIMUM", N_(nt, "ShaderNodeSeparateXYZ").outputs[2] if False else vmath(nt, "DOT_PRODUCT", geo.outputs["Normal"], (0, 0, 1)), 0.0), 3.0)       # dust settles on top faces
    dust = math_(nt, "MINIMUM", math_(nt, "ADD", math_(nt, "MULTIPLY", up, 0.8), math_(nt, "MULTIPLY", n2.outputs[0], 0.25)), 1.0)
    alb = math_(nt, "ADD", math_(nt, "MULTIPLY", alb, math_(nt, "SUBTRACT", 1.0, dust)), math_(nt, "MULTIPLY", dust, 0.19))
    cv = N_(nt, "ShaderNodeCombineColor"); L_(nt, math_(nt, "MULTIPLY", alb, 1.03), cv.inputs[0]); L_(nt, alb, cv.inputs[1]); L_(nt, math_(nt, "MULTIPLY", alb, 0.93), cv.inputs[2])
    d = N_(nt, "ShaderNodeBsdfDiffuse", i_Roughness=1.0); L_(nt, cv.outputs[0], d.inputs["Color"]); bm = N_(nt, "ShaderNodeBump", i_Strength=0.5, i_Distance=0.01); L_(nt, n1.outputs[0], bm.inputs["Height"])
    bm2 = N_(nt, "ShaderNodeBump", i_Strength=0.3, i_Distance=0.002); L_(nt, n2.outputs[0], bm2.inputs["Height"]); L_(nt, bm.outputs[0], bm2.inputs["Normal"]); L_(nt, bm2.outputs[0], d.inputs["Normal"])
    L_(nt, d.outputs[0], out.inputs["Surface"]); return m
def scatter_rocks():
    r = np.random.default_rng(91); K = E("ROCKK", 1.7e-3); pts = []
    for (x0, x1, y0, y1, dmin) in ((-20, 20, -6, 30, 0.025), (-45, 45, 30, 80, 0.07), (-70, 70, 80, 235, 0.14), (-70, -20, -25, 30, 0.07), (20, 70, -25, 30, 0.07)):
        A = (x1 - x0) * (y1 - y0); n = r.poisson(K * dmin ** -2.5 * A); u = r.random(n); D = dmin * u ** (-1 / 2.5); D = D[D < 2.5]
        x = r.uniform(x0, x1, len(D)); y = r.uniform(y0, y1, len(D)); pts.append(np.stack([x, y, D], 1))
    pts = np.vstack(pts)
    clear = np.ones(len(pts), bool)
    for (px, py, rr) in [(HAB[0], HAB[1], 8.0), (RAS[0], RAS[1], 3.0), (24.0, 118.0, 2.0), (33.0, 134.0, 2.0), (27.0, 72.0, 1.5)] + [(m[0], m[1], 1.5) for m in MASTS] + [(w[0][0], w[0][1], 1.0) for w in WORKL]: clear &= np.hypot(pts[:, 0] - px, pts[:, 1] - py) > rr
    for path in (ROAD, SPUR, ROAD2, ROAD3):
        d = np.min(np.hypot(pts[:, 0, None] - path[None, ::10, 0], pts[:, 1, None] - path[None, ::10, 1]), 1); clear &= (d > 3.0) | (pts[:, 2] < 0.06)
    pts = pts[clear]; log("rocks", len(pts), "over 0.3 m:", int((pts[:, 2] > 0.3).sum())); return pts
def place_rocks(pts):
    meshes = rock_meshes(); col = bpy.data.collections.new("rocks"); rm = rock_material()
    for me in meshes:
        me.materials.append(rm); o = bpy.data.objects.new(me.name, me); col.objects.link(o)
    n = len(pts); r = np.random.default_rng(5); z = np.array([ground_z(x, y) for x, y, _ in pts], np.float32)
    me = bpy.data.meshes.new("rockpts"); me.vertices.add(n); co = np.stack([pts[:, 0], pts[:, 1], z - pts[:, 2] * r.uniform(0.12, 0.32, n)], 1).astype(np.float32); me.vertices.foreach_set("co", co.reshape(-1))
    for nm, typ, val in (("rot", "FLOAT_VECTOR", np.stack([r.normal(0, 0.45, n), r.normal(0, 0.45, n), r.uniform(0, 6.28, n)], 1)), ("scl", "FLOAT_VECTOR", np.repeat(pts[:, 2:3], 3, 1) * r.uniform(0.6, 1.4, (n, 3))), ("var", "INT", r.integers(0, len(meshes), n))):
        a = me.attributes.new(nm, typ, "POINT"); a.data.foreach_set("vector" if typ == "FLOAT_VECTOR" else "value", val.astype(np.float32 if typ != "INT" else np.int32).reshape(-1))
    ng = bpy.data.node_groups.new("rockinst", "GeometryNodeTree"); ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    G = ng.nodes.new; gi = G("NodeGroupInput"); go = G("NodeGroupOutput"); ci = G("GeometryNodeCollectionInfo"); ci.inputs["Collection"].default_value = col; ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True
    io = G("GeometryNodeInstanceOnPoints"); io.inputs["Pick Instance"].default_value = True
    def attr(name, typ): a = G("GeometryNodeInputNamedAttribute"); a.data_type = typ; a.inputs["Name"].default_value = name; return a.outputs["Attribute"]
    ng.links.new(gi.outputs[0], io.inputs["Points"]); ng.links.new(ci.outputs[0], io.inputs["Instance"]); ng.links.new(attr("var", "INT"), io.inputs["Instance Index"])
    ng.links.new(attr("rot", "FLOAT_VECTOR"), io.inputs["Rotation"]); ng.links.new(attr("scl", "FLOAT_VECTOR"), io.inputs["Scale"]); ng.links.new(io.outputs[0], go.inputs[0])
    ob = bpy.data.objects.new("rocks", me); scene.collection.objects.link(ob); ob.modifiers.new("inst", "NODES").node_group = ng; return ob

# ---- wear on NASA's models: dust thickest low down and on top faces, scuffs, panel seams, quilted blanket (modelled)
def wear(ob, kind, h_dust=1.2, seams=0.8, base=None, fade=0.0, quilt_above=None, zg=0.0, panels=None, quilt=False):
    for m in ob.data.materials:
        nt = m.node_tree; bs = [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"][0]; tc = N_(nt, "ShaderNodeTexCoord"); geo = N_(nt, "ShaderNodeNewGeometry")
        for l_ in list(bs.inputs["Alpha"].links): nt.links.remove(l_)
        bs.inputs["Alpha"].default_value = 1.0                                    # the models' exported transparency would make solid hulls see-through
        for nm_, v_ in (("Transmission Weight", 0.0), ("Metallic", 0.0), ("Coat Weight", 0.0)): bs.inputs[nm_].default_value = v_      # the habitat comes as a fully metallic, fully transmissive shell
        lk = bs.inputs["Base Color"].links; src = lk[0].from_socket if lk else None
        if base is not None or src is None:
            c = N_(nt, "ShaderNodeRGB"); c.outputs[0].default_value = base if base is not None else tuple(bs.inputs["Base Color"].default_value); src = c.outputs[0]
        if fade > 0:                                                               # paint and decals faded by sunlight and abraded by dust
            hsv = N_(nt, "ShaderNodeHueSaturation", i_Saturation=1.0 - fade, i_Value=1.0 - 0.12 * fade); L_(nt, src, hsv.inputs["Color"]); src = hsv.outputs[0]
        ph = None
        if panels is not None: src, ph = panel_detail(nt, src, tc.outputs["Object"], tc.outputs["Normal"], panels, quilt)          # round 2: seams, fasteners, panel tones
        sepo = N_(nt, "ShaderNodeSeparateXYZ"); L_(nt, tc.outputs["Object"], sepo.inputs[0]); zo = math_(nt, "ADD", sepo.outputs[2], zg)         # zg: the model origin's height above the ground
        nz = N_(nt, "ShaderNodeTexNoise", i_Scale=2.2, i_Detail=6.0, i_Roughness=0.65); L_(nt, tc.outputs["Object"], nz.inputs["Vector"])
        nf = N_(nt, "ShaderNodeTexNoise", i_Scale=24.0, i_Detail=5.0); L_(nt, tc.outputs["Object"], nf.inputs["Vector"])
        low = math_(nt, "SUBTRACT", 1.0, math_(nt, "DIVIDE", zo, h_dust), clamp=True); low = math_(nt, "POWER", low, 1.2)
        up = math_(nt, "POWER", math_(nt, "MAXIMUM", vmath(nt, "DOT_PRODUCT", geo.outputs["Normal"], (0, 0, 1)), 0.0), 2.5)
        dust = math_(nt, "ADD", math_(nt, "MULTIPLY", low, 0.85), math_(nt, "MULTIPLY", up, 0.35)); dust = math_(nt, "MULTIPLY", dust, math_(nt, "ADD", math_(nt, "MULTIPLY", nz.outputs[0], 1.1), 0.25)); dust = math_(nt, "MINIMUM", dust, 0.92)
        dust = math_(nt, "ADD", dust, 0.18)                                       # a thin film everywhere
        col = N_(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MIX"); L_(nt, math_(nt, "MINIMUM", dust, 1.0), col.inputs[0]); L_(nt, src, col.inputs[6]); col.inputs[7].default_value = (0.20, 0.188, 0.172, 1)
        grime = N_(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY"); L_(nt, math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", nf.outputs[0], 0.35, clamp=True), 0.5), grime.inputs[0]); L_(nt, col.outputs[2], grime.inputs[6]); grime.inputs[7].default_value = (0.72, 0.70, 0.67, 1)
        out_col = grime.outputs[2]
        # streaks where dust slid down the walls, and broad uneven soiling (modelled)
        sv = N_(nt, "ShaderNodeMapping", vector_type="POINT"); sv.inputs["Scale"].default_value = (7.0, 7.0, 0.5); L_(nt, tc.outputs["Object"], sv.inputs["Vector"])
        st_ = N_(nt, "ShaderNodeTexNoise", i_Scale=1.0, i_Detail=5.0, i_Roughness=0.6); L_(nt, sv.outputs[0], st_.inputs["Vector"])
        so = N_(nt, "ShaderNodeTexNoise", i_Scale=0.7, i_Detail=3.0); L_(nt, tc.outputs["Object"], so.inputs["Vector"])
        dirt = math_(nt, "ADD", math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", st_.outputs[0], 0.45, clamp=True), 0.9), math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", so.outputs[0], 0.4, clamp=True), 0.7))
        dm = N_(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY"); L_(nt, math_(nt, "MINIMUM", dirt, 0.6), dm.inputs[0]); L_(nt, out_col, dm.inputs[6]); dm.inputs[7].default_value = (0.66, 0.63, 0.58, 1); out_col = dm.outputs[2]
        bump_h = math_(nt, "MULTIPLY", nf.outputs[0], 0.2)
        if ph is not None: bump_h = math_(nt, "ADD", bump_h, math_(nt, "MULTIPLY", ph, 0.5))
        if seams > 0:                                                              # panel seams on a box projection, about 0.8 m panels with bolt rows
            for ax, (a, b) in enumerate(((0, 2), (1, 2))):
                pass
            br = N_(nt, "ShaderNodeTexBrick", offset=0.0, squash=1.0, i_Scale=1.0 / seams, i_Mortar_Size=0.006, i_Mortar_Smooth=0.4, i_Bias=0.0, i_Brick_Width=1.0, i_Row_Height=1.0)
            L_(nt, tc.outputs["Object"], br.inputs["Vector"]); seam = math_(nt, "SUBTRACT", 1.0, br.outputs["Fac"])
            sm = N_(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY"); L_(nt, math_(nt, "MULTIPLY", seam, 0.6), sm.inputs[0]); L_(nt, out_col, sm.inputs[6]); sm.inputs[7].default_value = (0.35, 0.35, 0.35, 1); out_col = sm.outputs[2]
            bump_h = math_(nt, "SUBTRACT", bump_h, math_(nt, "MULTIPLY", seam, 0.6))
        if quilt_above is not None:                                                # the habitat's upper part is a soft shell: quilted blanket, puffed between stitches
            v = N_(nt, "ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE", i_Scale=3.2, i_Randomness=0.1); L_(nt, tc.outputs["Object"], v.inputs["Vector"])
            puff = math_(nt, "POWER", math_(nt, "MINIMUM", math_(nt, "MULTIPLY", v.outputs["Distance"], 7.0), 1.0), 0.45)
            wr = N_(nt, "ShaderNodeTexNoise", i_Scale=11.0, i_Detail=10.0, i_Roughness=0.7, i_Distortion=0.8); L_(nt, tc.outputs["Object"], wr.inputs["Vector"])
            above = math_(nt, "GREATER_THAN", zo, quilt_above); bump_h = math_(nt, "ADD", bump_h, math_(nt, "MULTIPLY", math_(nt, "ADD", math_(nt, "MULTIPLY", puff, 1.2), math_(nt, "MULTIPLY", wr.outputs[0], 0.6)), above))
            streak = N_(nt, "ShaderNodeTexNoise", i_Scale=1.5, i_Detail=4.0); L_(nt, tc.outputs["Object"], streak.inputs["Vector"])
            sk = N_(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY"); L_(nt, math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", streak.outputs[0], 0.4, clamp=True), 0.5), sk.inputs[0]); L_(nt, out_col, sk.inputs[6]); sk.inputs[7].default_value = (0.8, 0.78, 0.74, 1); out_col = sk.outputs[2]
        if kind == "quilt":                                                        # beta-cloth blanket stitched in squares, puffed between the stitches
            v = N_(nt, "ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE", i_Scale=5.5, i_Randomness=0.15); L_(nt, tc.outputs["Object"], v.inputs["Vector"])
            puff = math_(nt, "POWER", math_(nt, "MINIMUM", math_(nt, "MULTIPLY", v.outputs["Distance"], 6.0), 1.0), 0.5); bump_h = math_(nt, "ADD", bump_h, math_(nt, "MULTIPLY", puff, 0.8))
            wr = N_(nt, "ShaderNodeTexNoise", i_Scale=9.0, i_Detail=10.0, i_Roughness=0.7, i_Distortion=0.6); L_(nt, tc.outputs["Object"], wr.inputs["Vector"]); bump_h = math_(nt, "ADD", bump_h, math_(nt, "MULTIPLY", wr.outputs[0], 0.5))
            bs.inputs["Roughness"].default_value = 0.85; bs.inputs["Metallic"].default_value = 0.0
        if kind == "foil":
            wr = N_(nt, "ShaderNodeTexVoronoi", feature="F1", i_Scale=14.0); L_(nt, tc.outputs["Object"], wr.inputs["Vector"]); bump_h = math_(nt, "ADD", bump_h, math_(nt, "MULTIPLY", wr.outputs["Distance"], 1.2))
            bs.inputs["Metallic"].default_value = 0.9; bs.inputs["Roughness"].default_value = 0.28
        L_(nt, out_col, bs.inputs["Base Color"])
        rg = math_(nt, "ADD", math_(nt, "MULTIPLY", dust, 0.5), 0.45); L_(nt, math_(nt, "MINIMUM", rg, 1.0), bs.inputs["Roughness"]) if kind not in ("foil", "quilt") else None
        bp = N_(nt, "ShaderNodeBump", i_Strength=0.35, i_Distance=0.01); L_(nt, bump_h, bp.inputs["Height"])
        nl = bs.inputs["Normal"].links
        if nl: L_(nt, nl[0].from_socket, bp.inputs["Normal"])
        L_(nt, bp.outputs[0], bs.inputs["Normal"])
        if "Specular IOR Level" in bs.inputs: bs.inputs["Specular IOR Level"].default_value = 0.3

def load(name, scale=1.0):
    before = set(scene.objects); bpy.ops.import_scene.gltf(filepath=f"{MOD}/{name}.glb"); new = [o for o in scene.objects if o not in before]
    ob = [o for o in new if o.type == "MESH"][0]; M = Matrix.Scale(scale, 4) @ ob.matrix_world.copy(); ob.parent = None; ob.data.transform(M); ob.matrix_world = Matrix.Identity(4)
    for o in new:
        if o is not ob: bpy.data.objects.remove(o)
    ob.name = name; return ob
def sit(ob, x, y, yaw, dz=0.0):
    """stands a model on the ground: its lowest point at the ground's height"""
    co = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get("co", co); zmin = co.reshape(-1, 3)[:, 2].min()
    ob.matrix_world = Matrix.Translation(Vector((x, y, ground_z(x, y) - zmin + dz))) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
def plane_rot(x, y, f, hl, hw):
    nrm = np.array([-f[1], f[0]]); pts = [(x + a * f[0] + b * nrm[0], y + a * f[1] + b * nrm[1]) for a in (-hl, 0, hl) for b in (-hw, hw)]
    A = np.array([[p[0], p[1], 1] for p in pts]); cz = np.linalg.lstsq(A, np.array([ground_z(*p) for p in pts]), rcond=None)[0]; n = Vector((-cz[0], -cz[1], 1)).normalized()
    zc = cz[0] * x + cz[1] * y + cz[2]; fw = Vector((f[0], f[1], 0)); fw = (fw - fw.dot(n) * n).normalized(); right = fw.cross(n)
    return Matrix.Translation(Vector((x, y, zc))) @ Matrix((-right, -fw, n)).transposed().to_4x4()

LAMPS = []; BEACONS = []
def emissive(name, color):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = N_(nt, "ShaderNodeOutputMaterial"); e = N_(nt, "ShaderNodeEmission"); e.inputs["Color"].default_value = color; e.inputs["Strength"].default_value = 0.0
    L_(nt, e.outputs[0], o.inputs["Surface"]); return m, e
def metal(name, col, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True; bs = m.node_tree.nodes["Principled BSDF"]; bs.inputs["Base Color"].default_value = col; bs.inputs["Roughness"].default_value = rough; bs.inputs["Metallic"].default_value = 0.6; return m
def mast(x, y, h, aim_pts, seed, spot=72.0, tripod=False):
    """a lamp mast (modelled): a 3-leg lattice of tubes, a ballast foot, LED flood heads with real light, a red beacon; tripod=True: a low work light on splayed legs"""
    r = np.random.default_rng(seed); g = ground_z(x, y); objs = []
    mm = metal("mastmetal", (0.55, 0.55, 0.53, 1), 0.45)
    bm = bmesh.new()
    if tripod:
        def tube(p, q, rad):
            d = q - p; L = d.length; m = Matrix.Translation((p + q) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4(); bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=rad, radius2=rad, depth=L, matrix=m)
        top = Vector((x, y, g + h))
        for a in (0.4, 2.5, 4.6):
            fx, fy = x + 0.75 * math.cos(a), y + 0.75 * math.sin(a); tube(Vector((fx, fy, ground_z(fx, fy))), top - Vector((0, 0, 0.35)), 0.018)
        tube(top - Vector((0, 0, 0.6)), top, 0.025)
        me = bpy.data.meshes.new("tripod"); bm.to_mesh(me); bm.free(); me.materials.append(mm); o = bpy.data.objects.new("tripod", me); scene.collection.objects.link(o)
        heads = []
        for k, ap in enumerate(aim_pts):
            hp = Vector((x, y, g + h + 0.12)); tgt = Vector((ap[0], ap[1], ground_z(*ap))); d = (tgt - hp).normalized()
            hm = bpy.data.meshes.new("head"); bm2 = bmesh.new(); bmesh.ops.create_cube(bm2, size=1.0, matrix=Matrix.Translation(hp) @ d.to_track_quat("-Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((0.32, 0.22, 0.08, 1))); bm2.to_mesh(hm); bm2.free()
            hm.materials.append(metal("headmat", (0.12, 0.12, 0.12, 1), 0.5)); ho = bpy.data.objects.new("head", hm); scene.collection.objects.link(ho)
            em, en = emissive("lampface", LAMP_COL + (1,)); fm = bpy.data.meshes.new("face"); bm2 = bmesh.new()
            bmesh.ops.create_grid(bm2, x_segments=1, y_segments=1, size=0.5, matrix=Matrix.Translation(hp + d * 0.042) @ d.to_track_quat("-Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((0.28, 0.18, 1, 1)) @ Matrix.Rotation(math.pi, 4, "X")); bm2.to_mesh(fm); bm2.free()
            fm.materials.append(em); fo = bpy.data.objects.new("lampface", fm); scene.collection.objects.link(fo); fo.visible_shadow = False
            ld = bpy.data.lights.new("work", "SPOT"); ld.spot_size = math.radians(spot); ld.spot_blend = 0.4; ld.shadow_soft_size = 0.1; ld.color = LAMP_COL; ld.energy = 0.0
            lo = bpy.data.objects.new("work", ld); scene.collection.objects.link(lo); lo.location = hp + d * 0.06; lo.rotation_mode = "QUATERNION"; lo.rotation_quaternion = d.to_track_quat("-Z", "Y")
            heads.append((ld, en))
        return heads, (None, None)
    legs = [Vector((x + 0.28 * math.cos(a), y + 0.28 * math.sin(a), g)) for a in (0.3, 2.4, 4.5)]
    tops = [Vector((x + 0.12 * math.cos(a), y + 0.12 * math.sin(a), g + h)) for a in (0.3, 2.4, 4.5)]
    def tube(p, q, rad):
        d = q - p; L = d.length; m = Matrix.Translation((p + q) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=rad, radius2=rad, depth=L, matrix=m)
    for i in range(3):
        tube(legs[i], tops[i], 0.025)
        for k in range(8):
            f0, f1 = k / 8, (k + 1) / 8; p = legs[i].lerp(tops[i], f0); q = legs[(i + 1) % 3].lerp(tops[(i + 1) % 3], f1); tube(p, q, 0.011)
    for i in range(3): tube(legs[i] + Vector((0, 0, 0.03)), legs[(i + 1) % 3] + Vector((0, 0, 0.03)), 0.04)
    me = bpy.data.meshes.new("mast"); bm.to_mesh(me); bm.free(); me.materials.append(mm); o = bpy.data.objects.new("mast", me); scene.collection.objects.link(o); objs.append(o)
    ball = bpy.data.meshes.new("ballast"); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((x, y, g + 0.12)) @ Matrix.Diagonal((0.9, 0.9, 0.3, 1))); bm.to_mesh(ball); bm.free()
    bo = bpy.data.objects.new("ballast", ball); scene.collection.objects.link(bo); bmat = metal("ballastmat", (0.32, 0.31, 0.29, 1), 0.7); ball.materials.append(bmat); objs.append(bo)
    heads = []
    for k, ap in enumerate(aim_pts):
        hp = Vector((x + 0.25 * (k - 0.5), y, g + h + 0.15)); tgt = Vector((ap[0], ap[1], ground_z(*ap))); d = (tgt - hp).normalized()
        hm = bpy.data.meshes.new("head"); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(hp) @ d.to_track_quat("-Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((0.42, 0.28, 0.10, 1))); bm.to_mesh(hm); bm.free()
        hm.materials.append(metal("headmat", (0.12, 0.12, 0.12, 1), 0.5)); ho = bpy.data.objects.new("head", hm); scene.collection.objects.link(ho); objs.append(ho)
        em, en = emissive("lampface", LAMP_COL + (1,)); fm = bpy.data.meshes.new("face"); bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5, matrix=Matrix.Translation(hp + d * 0.052) @ d.to_track_quat("-Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((0.36, 0.22, 1, 1)) @ Matrix.Rotation(math.pi, 4, "X")); bm.to_mesh(fm); bm.free()
        fm.materials.append(em); fo = bpy.data.objects.new("lampface", fm); scene.collection.objects.link(fo); fo.visible_shadow = False
        ld = bpy.data.lights.new("flood", "SPOT"); ld.spot_size = math.radians(spot); ld.spot_blend = 0.35; ld.shadow_soft_size = 0.15; ld.color = LAMP_COL; ld.energy = 0.0
        lo = bpy.data.objects.new("flood", ld); scene.collection.objects.link(lo); lo.location = hp + d * 0.08; lo.rotation_mode = "QUATERNION"; lo.rotation_quaternion = d.to_track_quat("-Z", "Y")
        heads.append((ld, en))
    # a red beacon on top
    bmm, ben = emissive("beacon", (1.0, 0.08, 0.03, 1)); bmesh_ = bpy.data.meshes.new("bcn"); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.05, matrix=Matrix.Translation((x, y, g + h + 0.33))); bm.to_mesh(bmesh_); bm.free()
    bmesh_.materials.append(bmm); bo2 = bpy.data.objects.new("beacon", bmesh_); scene.collection.objects.link(bo2); bl = bpy.data.lights.new("beaconlight", "POINT"); bl.color = (1.0, 0.1, 0.04); bl.shadow_soft_size = 0.05; bl.energy = 0
    blo = bpy.data.objects.new("beaconlight", bl); scene.collection.objects.link(blo); blo.location = (x, y, g + h + 0.33)
    return heads, (bl, ben)
def cable(p0, p1, seed, rad=0.012, col=(0.05, 0.05, 0.05, 1)):
    """a power cable lying on the ground between two points, with slack that wanders"""
    r = np.random.default_rng(seed); n = 60; t = np.linspace(0, 1, n); a = np.array(p0); b = np.array(p1); d = b - a; nr = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-9)
    wig = np.sin(t * math.pi) * r.uniform(-1, 1) * 0.6 + np.sin(t * math.pi * 3 + r.uniform(0, 6)) * 0.25 * np.sin(t * math.pi)
    pts = a[None] + t[:, None] * d[None] + wig[:, None] * nr[None]
    cu = bpy.data.curves.new("cable", "CURVE"); cu.dimensions = "3D"; sp = cu.splines.new("POLY"); sp.points.add(n - 1)
    for i, (x, y) in enumerate(pts): sp.points[i].co = (x, y, ground_z(x, y) + rad * 0.6, 1)
    cu.bevel_depth = rad; cu.bevel_resolution = 2; m = bpy.data.materials.new("cablemat"); m.use_nodes = True; bs = m.node_tree.nodes["Principled BSDF"]; bs.inputs["Base Color"].default_value = col; bs.inputs["Roughness"].default_value = 0.6; cu.materials.append(m)
    o = bpy.data.objects.new("cable", cu); scene.collection.objects.link(o); return o

def build_base():
    global SEV, WHEEL_OBS, ROCKS, HABO, RASO
    pts = scatter_rocks(); add_marks(build_marks(pts)); ROCKS = place_rocks(pts)
    exec(open(f"{HERE}/film_hw.py").read(), globals())
    HABO = load("hdu1", 0.0254); wear(HABO, "paint", 2.4, 0.0, fade=0.75, panels=(0.5, 0.5), quilt=True); sit(HABO, HAB[0], HAB[1], HAB[2], -0.15)
    dress_habitat(HABO, HAB[0], HAB[1], HAB[2])
    exec(open(f"{HERE}/film_site.py").read(), globals()); build_site()
    try:
        RASO = load("rassor"); wear(RASO, "paint", 0.6, 0.0); sit(RASO, RAS[0], RAS[1], RAS[2], -0.03)
    except Exception as e: log("no rassor", e)
    # crew rover: NASA's SEV, its six wheels split off so they can turn (and blur) on their own axles
    SEV = load("sev"); me = SEV.data; SEV.rotation_mode = "QUATERNION"
    if "custom_normal" in me.attributes: me.attributes.remove(me.attributes["custom_normal"])
    me.set_sharp_from_angle(angle=math.radians(40)); me.shade_smooth(); wear(SEV, "paint", 1.3, 0.0, zg=2.24, panels=(0.62, 0.45))
    n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    ed = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", ed); ed = ed.reshape(-1, 2); nc, lab = connected_components(coo_matrix((np.ones(len(ed)), (ed[:, 0], ed[:, 1])), shape=(n, n)), directed=False)
    WHEEL_OBS = []
    bpy.context.view_layer.objects.active = SEV
    for yc in (-0.83, 0.87, 2.57):
        for sx in (-1, 1):
            rad = np.hypot(co[:, 1] - yc, co[:, 2] + 1.86); inside = (rad < 0.405) & (co[:, 0] * sx > 1.36) & (co[:, 0] * sx < 2.05)
            bad = np.bincount(lab[~inside], minlength=nc) > 0; idx = np.where(inside & ~bad[lab])[0]
            if len(idx) == 0: continue
            wm = me.copy(); wb = bmesh.new(); wb.from_mesh(wm); wb.verts.ensure_lookup_table(); keepv = np.zeros(len(wb.verts), bool); keepv[idx] = True
            bmesh.ops.delete(wb, geom=[v for v in wb.verts if not keepv[v.index]], context="VERTS"); bmesh.ops.translate(wb, verts=wb.verts, vec=Vector((0, -yc, 1.86))); wb.to_mesh(wm); wb.free()
            wo = bpy.data.objects.new("wheel", wm); scene.collection.objects.link(wo); wo.parent = SEV; wo.matrix_parent_inverse = Matrix.Identity(4); wo.location = (0, yc, -1.86); wo.rotation_mode = "XYZ"; WHEEL_OBS.append(wo)
            # remove the wheel from the body
            bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[i] for i in idx], context="VERTS"); bm.to_mesh(me); bm.free()
            n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
            ed = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", ed); ed = ed.reshape(-1, 2); nc, lab = connected_components(coo_matrix((np.ones(len(ed)), (ed[:, 0], ed[:, 1])), shape=(n, n)), directed=False)
    global WHEEL_R, WHEEL_W, WHEEL_X, WHEEL_Z0
    wv = [np.array([v.co[:] for v in wo.data.vertices]) for wo in WHEEL_OBS]; WHEEL_X = [float(np.median(a[:, 0])) for a in wv]
    WHEEL_R = float(np.median([np.percentile(np.hypot(a[:, 1], a[:, 2]), 99.5) for a in wv])); WHEEL_W = float(np.median([np.percentile(a[:, 0], 99.5) - np.percentile(a[:, 0], 0.5) for a in wv]))
    WHEEL_Z0 = [wo.location.z for wo in WHEEL_OBS]
    log("rover wheels split off", len(WHEEL_OBS), "radius %.3f m, width %.3f m, x" % (WHEEL_R, WHEEL_W), [round(x, 2) for x in WHEEL_X]); dress_rover(SEV); rover_chassis(SEV); tyres()
    # amber beacon on the rover's roof
    global RB_LIGHT, RB_EM
    bmm, RB_EM = emissive("roverbeacon", (1.0, 0.45, 0.05, 1)); bmh = bpy.data.meshes.new("rbcn"); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.06, matrix=Matrix.Translation((0.9, 1.6, 1.80))); bm.to_mesh(bmh); bm.free(); bmh.materials.append(bmm)
    rbo = bpy.data.objects.new("rbeacon", bmh); scene.collection.objects.link(rbo); rbo.parent = SEV
    RB_LIGHT = bpy.data.lights.new("rbl", "POINT"); RB_LIGHT.color = (1.0, 0.45, 0.06); RB_LIGHT.shadow_soft_size = 0.06; rlo = bpy.data.objects.new("rbl", RB_LIGHT); scene.collection.objects.link(rlo); rlo.parent = SEV; rlo.location = (0.9, 1.6, 1.80)
    # headlights
    global HEADL, HEADL_EM
    HEADL = []; HEADL_EM = []
    for sx in (-0.7, 0.7):
        hl = bpy.data.lights.new("hl", "SPOT"); hl.spot_size = math.radians(55); hl.spot_blend = 0.35; hl.color = (0.95, 0.97, 1.0); hl.shadow_soft_size = 0.04; hlo = bpy.data.objects.new("hl", hl); scene.collection.objects.link(hlo)
        hlo.parent = SEV; hlo.location = (sx, -2.5, -0.9); hlo.rotation_mode = "XYZ"; hlo.rotation_euler = (math.radians(-76), 0, math.radians(-8 * sx)); HEADL.append(hl)
        em, en = emissive("headlamp", (0.95, 0.97, 1.0, 1)); bmh = bpy.data.meshes.new("hlface"); bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.08, matrix=Matrix.Translation((sx, -2.47, -0.9)) @ Matrix.Rotation(math.pi / 2, 4, "X")); bm.to_mesh(bmh); bm.free(); bmh.materials.append(em)
        hfo = bpy.data.objects.new("hlface", bmh); scene.collection.objects.link(hfo); hfo.parent = SEV; hfo.visible_shadow = False; HEADL_EM.append(en)
    # lamp masts and cables
    global MASTL, MAST_W, MAST_EM
    MASTL = []; MAST_W = []; MAST_EM = []
    aims = [[(1.0, 14.0), (9.0, 30.0)], [(7, 53), (13, 56)], [(22, 57), (17, 60)], [(5, 74), (12, 69)]]
    for k, (mx, my) in enumerate(MASTS):
        heads, bcn = mast(mx, my, 5.0 if k == 0 else 6.0, aims[k], 30 + k, 58.0 if k == 0 else 72.0); MASTL.append((heads, bcn, mx, my)); cable((mx, my), (HAB[0] - 2.0 + k, HAB[1] - 3.0), 50 + k)
        MAST_W.append(E("LAMPW", 4000.0)); MAST_EM.append(20000.0)
    for k, ((wx, wy), ap) in enumerate(WORKL):                                  # work lights switch on with the near mast
        heads, bcn = mast(wx, wy, 1.8, ap, 40 + k, 50.0, tripod=True); MASTL.append((heads, bcn, wx, wy)); cable((wx, wy), MASTS[0], 56 + k)
        MAST_W.append(E("WORKW", 2500.0)); MAST_EM.append(20000.0)
    cable((RAS[0], RAS[1]), (HAB[0] + 2.5, HAB[1] - 2.0), 61, 0.015, (0.55, 0.25, 0.05, 1))
    build_dust()

# ---- soil thrown by the wheels: each grain leaves the rim at the rim's speed and flies a parabola under lunar gravity (no air); positions come from scene time so they blur
def build_dust():
    """a fan of fine soil from each wheel with a few clods: grains leave the rim behind the contact point at the rim's speed, spread sideways in a fan,
    and fly lunar ballistic arcs (1.62 m/s2, no air). Fine grains (0.3 to 1 mm) are below a pixel, so together they read as a thin curtain"""
    global DUST
    nf, nc_ = int(E("DUST", 1000000)), int(E("CLODS", 2500)); n = nf + nc_; r = np.random.default_rng(8)          # each fine grain here stands for many real ones (sub-0.1 mm): the fan's density is modelled
    tg = np.linspace(-2.6, ROVER_STOP, 4000); w = np.array([rover_v(x) for x in tg]); cdf = np.cumsum(w); cdf /= cdf[-1]
    te = np.interp(r.random(n), cdf, tg); pod = r.integers(0, 6, n)                 # soil thrown in proportion to the ground covered: none once the rover has stopped
    th = np.radians(np.where(np.arange(n) < nf, 8 + 70 * r.random(n) ** 1.3, 15 + 50 * r.random(n))); k = r.uniform(0.55, 1.0, n); lat = r.uniform(-0.15, 0.15, n)
    phi = np.radians(r.uniform(-28, 28, n))                                    # the fan's spread to the sides
    rad = np.where(np.arange(n) < nf, r.uniform(0.0008, 0.0022, n), r.uniform(0.003, 0.009, n)).astype(np.float32); g, Rw = 1.62, WHEEL_R
    v = np.array([rover_v(x) for x in te]); s = np.array([rover_s(x) for x in te]); pc_, f_ = zip(*[at(ROAD, si) for si in s]); pc_ = np.array(pc_); f_ = np.array(f_); nr = np.stack([-f_[:, 1], f_[:, 0]], 1)
    axle = np.array([-1.70, 0.0, 1.70])[pod // 2] * -1; side = np.where(pod % 2 == 0, -1.0, 1.0) * GAUGE + lat
    x0 = pc_ + f_ * (axle - Rw * np.sin(th))[:, None] + nr * side[:, None]; gz = np.array([ground_z(x, y) for x, y in x0]); z0 = gz + Rw * (1 - np.cos(th))
    vx = v * k * (1 - np.cos(th)); vz = v * k * np.sin(th); vlat = np.hypot(vx, vz) * np.tan(phi) * 0.6          # a rim point at angle th behind the contact moves at v(1 - cos th, sin th): no faster
    V = f_ * vx[:, None] + nr * vlat[:, None]; vel = np.stack([V[:, 0], V[:, 1], vz], 1)
    rim = v * np.sqrt(2 - 2 * np.cos(th)); vel *= np.minimum(1.0, k * rim / np.maximum(np.linalg.norm(vel, axis=1), 1e-9))[:, None]          # the sideways spread takes from, never adds to, the rim's speed
    vz = vel[:, 2]
    tl = (vz + np.sqrt(vz * vz + 2 * g * (z0 - gz))) / g                          # flight time to the ground it left from; then it lies where it landed
    me = bpy.data.meshes.new("dust"); me.vertices.add(n); me.vertices.foreach_set("co", np.stack([x0[:, 0], x0[:, 1], z0], 1).astype(np.float32).reshape(-1))
    global DUST_DATA; DUST_DATA = dict(x0=np.stack([x0[:, 0], x0[:, 1], z0], 1), vel=vel, te=te, tl=tl, th=th, k=k, v=v, gz=gz, nf=nf)
    for nm, typ, val in (("vel", "FLOAT_VECTOR", vel), ("te", "FLOAT", te), ("rad", "FLOAT", rad), ("gz", "FLOAT", gz), ("tl", "FLOAT", tl)):
        a = me.attributes.new(nm, typ, "POINT"); a.data.foreach_set("vector" if typ == "FLOAT_VECTOR" else "value", val.astype(np.float32).reshape(-1))
    m = bpy.data.materials.new("dust"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = N_(nt, "ShaderNodeOutputMaterial"); d = N_(nt, "ShaderNodeBsdfDiffuse", i_Roughness=1.0); d.inputs["Color"].default_value = (0.24, 0.225, 0.205, 1); L_(nt, d.outputs[0], o.inputs["Surface"])
    ng = bpy.data.node_groups.new("dust", "GeometryNodeTree"); ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    ts_ = ng.interface.new_socket(name="Sim time", in_out="INPUT", socket_type="NodeSocketFloat")
    G = ng.nodes.new; Lk = ng.links.new; gi = G("NodeGroupInput"); go = G("NodeGroupOutput")
    def attr(name, typ): a = G("GeometryNodeInputNamedAttribute"); a.data_type = typ; a.inputs["Name"].default_value = name; return a.outputs["Attribute"]
    def fm(op, a, b): n_ = G("ShaderNodeMath"); n_.operation = op; [Lk(x, n_.inputs[i]) if not isinstance(x, (int, float)) else n_.inputs.__getitem__(i).__setattr__("default_value", x) for i, x in enumerate((a, b))]; return n_.outputs[0]
    tau0 = fm("SUBTRACT", gi.outputs["Sim time"], attr("te", "FLOAT")); tau = fm("MINIMUM", tau0, attr("tl", "FLOAT"))     # the sim clock, not the frame number
    vs = G("ShaderNodeVectorMath"); vs.operation = "SCALE"; Lk(attr("vel", "FLOAT_VECTOR"), vs.inputs[0]); Lk(tau, vs.inputs["Scale"])
    gz_ = G("ShaderNodeCombineXYZ"); Lk(fm("MULTIPLY", fm("MULTIPLY", tau, tau), -0.5 * g), gz_.inputs[2])
    ad = G("ShaderNodeVectorMath"); ad.operation = "ADD"; Lk(vs.outputs[0], ad.inputs[0]); Lk(gz_.outputs[0], ad.inputs[1])
    sp = G("GeometryNodeSetPosition"); Lk(gi.outputs[0], sp.inputs["Geometry"]); Lk(ad.outputs[0], sp.inputs["Offset"])
    pos = G("GeometryNodeInputPosition"); sz = G("ShaderNodeSeparateXYZ"); Lk(pos.outputs[0], sz.inputs[0])
    m2p = G("GeometryNodeMeshToPoints"); Lk(sp.outputs[0], m2p.inputs["Mesh"])
    alive = fm("GREATER_THAN", tau0, 0.0)                                        # thrown, then in flight or lying where it fell
    Lk(fm("MULTIPLY", attr("rad", "FLOAT"), fm("MAXIMUM", alive, 0.0)), m2p.inputs["Radius"])
    smat = G("GeometryNodeSetMaterial"); smat.inputs["Material"].default_value = m; Lk(m2p.outputs[0], smat.inputs["Geometry"]); Lk(smat.outputs[0], go.inputs[0])
    DUST = bpy.data.objects.new("dust", me); scene.collection.objects.link(DUST); DUST.modifiers.new("gn", "NODES").node_group = ng; log("dust grains", n)
    global DUST_SOCK; DUST_SOCK = ts_.identifier
def dust_t(t):
    """sets the sim time the thrown soil is drawn at (the geometry-nodes modifier's input)"""
    getattr(DUST.modifiers["gn"].properties.inputs, DUST_SOCK).value = t

LAMP_H = [E("LAMP_H0", 7.0), E("LAMP_H", 62.0), E("LAMP_H", 62.0) + 0.05, E("LAMP_H", 62.0) + 0.1]          # sim hours, from lamp-off check renders: the shadow takes the near ground from about 6 to 14 h, the base from about 60 to 76 h
def flash(t, period, on, phase):
    """share of the 1/48 s exposure (centred on sim time t) during which a beacon flashing for `on` s every `period` s is lit"""
    a = t - 1 / 96 - phase; x = a % period; e = 1 / 48
    return (max(0.0, min(on - x, e)) + max(0.0, min(e - (period - x), on))) / e
SINK = 0.02                                                                    # wheel sinkage (m)
WHEEL_SPIN = E("WSPIN", 1.0)                                                   # sign of the wheels' turn about the body x axis for forward travel (rounds 1-2 had it reversed; checked by the contact point's speed)
def rover_pose(t):
    p, f = at(ROAD, rover_s(t)); return plane_rot(p[0], p[1], f, 1.7, 1.7) @ Matrix.Translation(Vector((0, -0.87, 2.24 - SINK)))
def suspension(M):
    """each wheel pod follows the ground under it (travel limited to 0.15 m): the body sits on the plane fitted under it, each wheel drops or rises to touch"""
    out = []; up = M.to_3x3() @ Vector((0, 0, 1))
    for wo, z0 in zip(WHEEL_OBS, WHEEL_Z0):
        c = M @ Vector((WHEEL_X[WHEEL_OBS.index(wo)], wo.location.y, z0)); want = ground_z(c.x, c.y) + WHEEL_R - SINK; dz = max(-0.15, min(0.15, (want - c.z) / max(up.z, 0.5))); out.append(z0 + dz)
    return out
def animate(i, t, u, st):
    hrs = t / 3600
    on = [1.0 if hrs >= h else 0.0 for h in LAMP_H] + [1.0 if hrs >= LAMP_H[0] else 0.0] * (len(MASTL) - len(LAMP_H)) if E("LAMPS", -1) < 0 else [E("LAMPS", 1)] * len(MASTL)
    for k, (heads, (bl, ben), mx, my) in enumerate(MASTL):
        for (ld, en) in heads: ld.energy = MAST_W[k] * on[k]; en.inputs["Strength"].default_value = MAST_EM[k] * on[k]
        fl = flash(t, 1.5, 0.12, 0.37 * k) if bl is not None else 0.0
        if bl is not None: bl.energy = 6.0 * fl; ben.inputs["Strength"].default_value = 3000.0 * fl
    rf = flash(t, 0.8, 0.09, 0.0); RB_LIGHT.energy = 8.0 * rf; RB_EM.inputs["Strength"].default_value = 4000.0 * rf
    for hl in HEADL: hl.energy = E("HEADW", 600.0)
    for en in HEADL_EM: en.inputs["Strength"].default_value = 3000.0
    st.update(rover_s=round(rover_s(t), 4), rover_v=round(rover_v(t), 4), lamps=on); aim_vsats(st["sun_az"])
    for j, tj in (((i - 1, t - 1 / FPS), (i + 1, t + 1 / FPS), (i, t)) if BLUR else ((i, t),)):
        M = rover_pose(tj); SEV.matrix_world = M; phi = (rover_s(tj) - ROVER_S0) / WHEEL_R          # rolling: the rim's speed equals the ground speed
        for wo, z in zip(WHEEL_OBS, suspension(M)): wo.rotation_euler = (WHEEL_SPIN * phi, 0, 0); wo.location.z = z
        dust_t(tj)
        if BLUR:
            SEV.keyframe_insert("location", frame=j); SEV.rotation_mode = "QUATERNION"; SEV.keyframe_insert("rotation_quaternion", frame=j)
            for wo in WHEEL_OBS: wo.keyframe_insert("rotation_euler", frame=j); wo.keyframe_insert("location", frame=j)
            DUST.keyframe_insert(getattr(DUST.modifiers["gn"].properties.inputs, DUST_SOCK).path_from_id("value"), frame=j)
    if BLUR:
        for ob in [SEV, DUST] + WHEEL_OBS: linear_keys(ob)
