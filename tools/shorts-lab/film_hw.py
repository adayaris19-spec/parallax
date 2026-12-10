# Flight-hardware detail for the film shot (round 2): multi-layer insulation blankets, radiators, handrails, cable runs, labels, hazard
# stripes, antennas, tanks, mixed materials. All of it is modelled by us, after flight hardware seen in Apollo photographs (LRV, LM) and
# NASA's published prototypes; it dresses NASA's rover and habitat models. Executed inside film_scene.py (through film_base.py).
from mathutils.bvhtree import BVHTree

def _mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes["Principled BSDF"]; return m, nt, bs
def dust_layer(nt, bs, col_socket, h_dust, amount=1.0, obj_space=True, zg=0.0):
    """regolith settled on a part: graded from the ground up (object z) and on faces turned up, broken by noise"""
    tc = N_(nt, "ShaderNodeTexCoord"); geo = N_(nt, "ShaderNodeNewGeometry"); src = tc.outputs["Object"] if obj_space else geo.outputs["Position"]
    sz = N_(nt, "ShaderNodeSeparateXYZ"); L_(nt, src, sz.inputs[0])
    n1 = N_(nt, "ShaderNodeTexNoise", i_Scale=3.0, i_Detail=8.0, i_Roughness=0.65); L_(nt, src, n1.inputs["Vector"])
    n2 = N_(nt, "ShaderNodeTexNoise", i_Scale=40.0, i_Detail=4.0); L_(nt, src, n2.inputs["Vector"])
    low = math_(nt, "POWER", math_(nt, "SUBTRACT", 1.0, math_(nt, "DIVIDE", math_(nt, "ADD", sz.outputs[2], zg), h_dust), clamp=True), 1.3)          # zg: the part's origin above the ground
    up = math_(nt, "POWER", math_(nt, "MAXIMUM", vmath(nt, "DOT_PRODUCT", geo.outputs["Normal"], (0, 0, 1)), 0.0), 2.0)
    d = math_(nt, "ADD", math_(nt, "MULTIPLY", low, 0.9), math_(nt, "MULTIPLY", up, 0.45))
    d = math_(nt, "MULTIPLY", d, math_(nt, "ADD", math_(nt, "MULTIPLY", n1.outputs[0], 1.3), math_(nt, "MULTIPLY", n2.outputs[0], 0.4)))
    d = math_(nt, "MULTIPLY", math_(nt, "ADD", d, 0.06), amount, clamp=True)
    # round 3: smudges where gloves and boots touch (0.8 to 1.6 m and the lowest 0.4 m), broken up by noise
    zz = math_(nt, "ADD", sz.outputs[2], zg); hz = math_(nt, "MULTIPLY", math_(nt, "GREATER_THAN", zz, 0.8), math_(nt, "LESS_THAN", zz, 1.6)); bz = math_(nt, "LESS_THAN", zz, 0.4)
    n3 = N_(nt, "ShaderNodeTexNoise", i_Scale=7.0, i_Detail=6.0, i_Roughness=0.7); L_(nt, src, n3.inputs["Vector"])
    smudge = math_(nt, "MULTIPLY", math_(nt, "ADD", hz, bz), math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", n3.outputs[0], 0.52, clamp=True), 3.0)); d = math_(nt, "MINIMUM", math_(nt, "ADD", d, math_(nt, "MULTIPLY", smudge, 0.6)), 1.0)
    mx = N_(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MIX"); L_(nt, d, mx.inputs[0]); L_(nt, col_socket, mx.inputs[6]); mx.inputs[7].default_value = (0.20, 0.188, 0.172, 1)
    L_(nt, mx.outputs[2], bs.inputs["Base Color"])
    # dust kills shine: metal and gloss fade where it lies
    for k, v in (("Metallic", bs.inputs["Metallic"].default_value), ("Roughness", bs.inputs["Roughness"].default_value)):
        if bs.inputs[k].is_linked: continue
        r = N_(nt, "ShaderNodeMapRange"); L_(nt, d, r.inputs["Value"]); r.inputs["To Min"].default_value = v; r.inputs["To Max"].default_value = 0.0 if k == "Metallic" else 1.0; L_(nt, r.outputs[0], bs.inputs[k])
    return d
def panel_detail(nt, src, P, N, size=(0.62, 0.45), quilt=False):
    """panels on a hull, projected three ways by the surface normal: thin dark seams, fastener rows beside them, each panel a slightly different tone;
    quilt=True: beta-cloth blanket squares stitched at the edges and puffed between them. Returns (colour, bump height)."""
    sep = N_(nt, "ShaderNodeSeparateXYZ"); L_(nt, N, sep.inputs[0]); ax = [math_(nt, "POWER", math_(nt, "ABSOLUTE", sep.outputs[k]), 4.0) for k in range(3)]
    tot = math_(nt, "ADD", math_(nt, "ADD", ax[0], ax[1]), ax[2]); w = [math_(nt, "DIVIDE", a, tot) for a in ax]
    ps = N_(nt, "ShaderNodeSeparateXYZ"); L_(nt, P, ps.inputs[0]); comps = ps.outputs
    seam_t = None; tone_t = None; bolt_t = None
    for k, (a, b) in enumerate(((1, 2), (0, 2), (0, 1))):                      # the plane seen along x, y, z
        uv = N_(nt, "ShaderNodeCombineXYZ"); L_(nt, comps[a], uv.inputs[0]); L_(nt, comps[b], uv.inputs[1])
        sz_ = (size[0] * (1.0, 1.3, 0.85)[k], size[1] * (1.0, 1.15, 1.4)[k]) if not quilt else size           # panel layouts differ on each face
        br = N_(nt, "ShaderNodeTexBrick", offset=(0.5, 0.33, 0.25)[k] if not quilt else 0.0, squash=1.0, i_Scale=1.0, i_Mortar_Size=0.010 if not quilt else 0.02, i_Mortar_Smooth=0.3, i_Bias=0.0,
                i_Brick_Width=sz_[0], i_Row_Height=sz_[1]); L_(nt, uv.outputs[0], br.inputs["Vector"])
        br.inputs["Color1"].default_value = (1, 1, 1, 1); br.inputs["Color2"].default_value = (0.86, 0.86, 0.86, 1)
        seam = math_(nt, "SUBTRACT", 1.0, br.outputs["Fac"]); tone = N_(nt, "ShaderNodeSeparateColor"); L_(nt, br.outputs["Color"], tone.inputs[0])
        dots = N_(nt, "ShaderNodeTexVoronoi", voronoi_dimensions="2D", feature="F1", i_Scale=1 / 0.07, i_Randomness=0.0); L_(nt, uv.outputs[0], dots.inputs["Vector"])
        near_seam = N_(nt, "ShaderNodeTexBrick", offset=(0.5, 0.33, 0.25)[k] if not quilt else 0.0, squash=1.0, i_Scale=1.0, i_Mortar_Size=0.05, i_Mortar_Smooth=0.0, i_Bias=0.0, i_Brick_Width=sz_[0], i_Row_Height=sz_[1]); L_(nt, uv.outputs[0], near_seam.inputs["Vector"])
        bolt = math_(nt, "MULTIPLY", math_(nt, "LESS_THAN", dots.outputs["Distance"], 0.16), math_(nt, "SUBTRACT", 1.0, near_seam.outputs["Fac"]))
        seam_k, tone_k, bolt_k = math_(nt, "MULTIPLY", seam, w[k]), math_(nt, "MULTIPLY", tone.outputs[0], w[k]), math_(nt, "MULTIPLY", bolt, w[k])
        seam_t = seam_k if seam_t is None else math_(nt, "ADD", seam_t, seam_k); tone_t = tone_k if tone_t is None else math_(nt, "ADD", tone_t, tone_k); bolt_t = bolt_k if bolt_t is None else math_(nt, "ADD", bolt_t, bolt_k)
    tone_t = math_(nt, "ADD", 0.9, math_(nt, "MULTIPLY", tone_t, 0.1))                  # panels differ by up to a tenth in tone
    mul = N_(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY", i_Factor=1.0); L_(nt, src, mul.inputs[6]); cv = N_(nt, "ShaderNodeCombineColor"); [L_(nt, tone_t, cv.inputs[i]) for i in range(3)]; L_(nt, cv.outputs[0], mul.inputs[7])
    dk = N_(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY"); L_(nt, math_(nt, "MINIMUM", math_(nt, "ADD", math_(nt, "MULTIPLY", seam_t, 0.55), math_(nt, "MULTIPLY", bolt_t, 0.4 if not quilt else 0.0)), 1.0), dk.inputs[0])
    L_(nt, mul.outputs[2], dk.inputs[6]); dk.inputs[7].default_value = (0.25, 0.25, 0.25, 1)
    h = math_(nt, "SUBTRACT", math_(nt, "MULTIPLY", bolt_t, 0.4), seam_t)
    if quilt: h = math_(nt, "ADD", h, math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", 1.0, seam_t), 0.6))
    return dk.outputs[2], h
def foil_material(kind, seed=0, h_dust=0.8, zg=1.0):
    """multi-layer insulation: crinkled metallised film (gold = aluminised Kapton seen through its amber side, silver, black Kapton) or white beta cloth"""
    m, nt, bs = _mat(f"mli_{kind}"); tc = N_(nt, "ShaderNodeTexCoord"); P = tc.outputs["Object"]
    v = N_(nt, "ShaderNodeTexVoronoi", feature="F1", i_Scale=9.0 + 3 * seed, i_Randomness=1.0); L_(nt, P, v.inputs["Vector"])
    v2 = N_(nt, "ShaderNodeTexVoronoi", feature="F2", i_Scale=9.0 + 3 * seed, i_Randomness=1.0); L_(nt, P, v2.inputs["Vector"])
    crease = math_(nt, "SUBTRACT", v2.outputs["Distance"], v.outputs["Distance"])
    nz = N_(nt, "ShaderNodeTexNoise", i_Scale=4.0, i_Detail=10.0, i_Roughness=0.7, i_Distortion=1.2); L_(nt, P, nz.inputs["Vector"])
    h = math_(nt, "ADD", math_(nt, "MULTIPLY", v.outputs["Distance"], 0.6), math_(nt, "MULTIPLY", nz.outputs[0], 0.8)); h = math_(nt, "ADD", h, math_(nt, "MULTIPLY", math_(nt, "MINIMUM", crease, 0.15), 2.0))
    bp = N_(nt, "ShaderNodeBump", i_Strength=0.75 if kind != "beta" else 0.35, i_Distance=0.004); L_(nt, h, bp.inputs["Height"]); L_(nt, bp.outputs[0], bs.inputs["Normal"])
    col = {"gold": (0.95, 0.62, 0.22, 1), "silver": (0.86, 0.86, 0.88, 1), "black": (0.035, 0.035, 0.04, 1), "beta": (0.74, 0.73, 0.70, 1)}[kind]
    c = N_(nt, "ShaderNodeRGB"); c.outputs[0].default_value = col
    tint = N_(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY"); L_(nt, math_(nt, "MULTIPLY", nz.outputs[0], 0.5), tint.inputs[0]); L_(nt, c.outputs[0], tint.inputs[6]); tint.inputs[7].default_value = (0.8, 0.78, 0.74, 1)
    # round 3: wear. Torn and scuffed patches where the outer film is gone and the layer under it shows, with a lifted edge; tape repairs (modelled)
    tn = N_(nt, "ShaderNodeTexNoise", i_Scale=1.6 + 0.4 * seed, i_Detail=6.0, i_Roughness=0.7, i_Distortion=0.9); L_(nt, P, tn.inputs["Vector"])
    tear = math_(nt, "GREATER_THAN", tn.outputs[0], 0.665); edge = math_(nt, "MULTIPLY", math_(nt, "GREATER_THAN", tn.outputs[0], 0.645), math_(nt, "SUBTRACT", 1.0, tear))
    under = {"gold": (0.55, 0.55, 0.57, 1), "silver": (0.62, 0.40, 0.14, 1), "black": (0.42, 0.42, 0.43, 1), "beta": (0.42, 0.40, 0.37, 1)}[kind]
    tm = N_(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MIX"); L_(nt, tear, tm.inputs[0]); L_(nt, tint.outputs[2], tm.inputs[6]); tm.inputs[7].default_value = under
    tp = N_(nt, "ShaderNodeTexBrick", offset=0.37, squash=1.0, i_Scale=1.0, i_Mortar_Size=0.0, i_Bias=0.0, i_Brick_Width=0.31, i_Row_Height=0.07); L_(nt, P, tp.inputs["Vector"])
    tw_ = N_(nt, "ShaderNodeTexWhiteNoise", noise_dimensions="3D"); L_(nt, tp.outputs["Color"], tw_.inputs["Vector"])
    tape = math_(nt, "MULTIPLY", math_(nt, "GREATER_THAN", tw_.outputs["Value"], 0.93), math_(nt, "SUBTRACT", 1.0, tear))
    tq = N_(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MIX"); L_(nt, tape, tq.inputs[0]); L_(nt, tm.outputs[2], tq.inputs[6]); tq.inputs[7].default_value = (0.70, 0.69, 0.66, 1) if kind != "beta" else (0.6, 0.45, 0.2, 1)
    tint = tq; h = math_(nt, "ADD", h, math_(nt, "ADD", math_(nt, "MULTIPLY", edge, 3.0), math_(nt, "MULTIPLY", tear, -1.5)))
    L_(nt, h, bp.inputs["Height"])
    if kind in ("gold", "silver"):
        bs.inputs["Metallic"].default_value = 1.0; rr = N_(nt, "ShaderNodeMapRange"); L_(nt, nz.outputs[0], rr.inputs["Value"]); rr.inputs["To Min"].default_value = 0.08; rr.inputs["To Max"].default_value = 0.42; L_(nt, rr.outputs[0], bs.inputs["Roughness"])
        bs.inputs["Metallic"].default_value = 1.0
    elif kind == "black": bs.inputs["Roughness"].default_value = 0.32; bs.inputs["Specular IOR Level"].default_value = 0.6
    else: bs.inputs["Roughness"].default_value = 0.85
    dust_layer(nt, bs, tint.outputs[2], h_dust, 0.8, zg=zg); return m
def paint_material(name, col, rough=0.55, h_dust=1.0, metal=0.0, stripes=False, ribs=None, zg=1.0):
    """painted or anodised metal; stripes: black and yellow hazard bands; ribs: radiator fluid tubes every 'ribs' metres (bump)"""
    m, nt, bs = _mat(name); tc = N_(nt, "ShaderNodeTexCoord"); c = N_(nt, "ShaderNodeRGB"); c.outputs[0].default_value = col; src = c.outputs[0]
    bs.inputs["Roughness"].default_value = rough; bs.inputs["Metallic"].default_value = metal
    if stripes:
        w = N_(nt, "ShaderNodeTexWave", wave_type="BANDS", bands_direction="DIAGONAL", i_Scale=6.0); L_(nt, tc.outputs["Object"], w.inputs["Vector"])
        st = math_(nt, "GREATER_THAN", w.outputs["Factor"] if "Factor" in w.outputs else w.outputs[1], 0.5)
        mx = N_(nt, "ShaderNodeMix", data_type="RGBA"); L_(nt, st, mx.inputs[0]); mx.inputs[6].default_value = (0.03, 0.03, 0.03, 1); mx.inputs[7].default_value = (0.85, 0.62, 0.05, 1); src = mx.outputs[2]
    hb = None
    if ribs:
        w = N_(nt, "ShaderNodeTexWave", wave_type="BANDS", bands_direction="X", i_Scale=1.0 / ribs, i_Distortion=0.0); L_(nt, tc.outputs["Object"], w.inputs["Vector"])
        hb = w.outputs[1]
    sc_ = N_(nt, "ShaderNodeTexNoise", i_Scale=18.0, i_Detail=6.0, i_Distortion=2.0); L_(nt, tc.outputs["Object"], sc_.inputs["Vector"])         # scuffs and fine scratches
    scr = N_(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY"); L_(nt, math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", sc_.outputs[0], 0.55, clamp=True), 1.6), scr.inputs[0]); L_(nt, src, scr.inputs[6]); scr.inputs[7].default_value = (0.55, 0.53, 0.5, 1)
    h = math_(nt, "MULTIPLY", sc_.outputs[0], 0.15)
    if hb is not None: h = math_(nt, "ADD", h, hb)
    bp = N_(nt, "ShaderNodeBump", i_Strength=0.5, i_Distance=0.004); L_(nt, h, bp.inputs["Height"]); L_(nt, bp.outputs[0], bs.inputs["Normal"])
    dust_layer(nt, bs, scr.outputs[2], h_dust, zg=zg); return m
def add_mesh(name, bm, mat, parent=None, smooth=False):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    if smooth: me.shade_smooth()
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o)
    if parent is not None: o.parent = parent; o.matrix_parent_inverse = Matrix.Identity(4)
    return o
def place(o, M, parent=None):
    if parent is not None: o.parent = parent; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = M
    else: o.matrix_world = M
    return o
def frame_on(loc, nrm, up=(0, 0, 1)):
    """a placement on a surface: local z out of the surface, local y as close to 'up' as the surface allows"""
    z = Vector(nrm).normalized(); y = Vector(up) - z * z.dot(Vector(up))
    if y.length < 1e-4: y = Vector((0, 1, 0)) - z * z.dot(Vector((0, 1, 0)))
    y.normalize(); x = y.cross(z); M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = Vector(loc); return M
def blanket_box(name, M, size, kind, seed, parent=None, puff=0.012, zg=None):
    """an equipment box wrapped in a blanket: subdivided, puffed between taped edges and creased (wrinkles on the mesh, crinkle in the material)"""
    r = np.random.default_rng(seed); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    cuts = int(max(4, min(24, max(size) / 0.05))); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    ph = r.uniform(0, 6.3, 6)
    for v in bm.verts:
        x, y, z = v.co; n = Vector((x, y, z)).normalized()
        w = math.sin(9 * x + ph[0]) * math.sin(11 * y + ph[1]) * math.sin(7 * z + ph[2]) + 0.5 * math.sin(23 * x + 17 * y + ph[3]) * math.sin(19 * z + ph[4])
        edge = min(0.5 - abs(x), 0.5 - abs(y), 0.5 - abs(z))
        v.co = Vector((x * size[0], y * size[1], z * size[2])) + n * puff * (0.4 + w) * min(1.0, edge * 8 + 0.15)
    for f_ in bm.faces: f_.smooth = True
    return place(add_mesh(name, bm, foil_material(kind, seed % 3, zg=(M.translation.z + 2.24 if parent is not None else size[2] / 2) if zg is None else zg), None, smooth=True), M, parent)
def tube_mesh(bm, p, q, rad, seg=10):
    d = q - p; L = d.length
    if L < 1e-6: return
    m = Matrix.Translation((p + q) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=rad, radius2=rad, depth=L, matrix=m)
def handrail(name, pts, rad, mat, standoff=None, parent=None):
    """a handrail along points, with standoffs to the hull every 0.35 m (standoff: list of hull points under each rail point)"""
    bm = bmesh.new(); P = [Vector(p) for p in pts]
    for a, b in zip(P[:-1], P[1:]): tube_mesh(bm, a, b, rad)
    for p in P: bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=rad * 1.15, matrix=Matrix.Translation(p))
    if standoff:
        for p, h in zip(P, standoff): tube_mesh(bm, p, Vector(h), rad * 0.8)
    return add_mesh(name, bm, mat, parent, smooth=True)
def harness(name, pts, rad, col, parent=None, clamps=True):
    """a cable bundle: a curve through points, with tie clamps"""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; sp = cu.splines.new("NURBS"); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (p[0], p[1], p[2], 1)
    sp.use_endpoint_u = True; sp.order_u = 3; cu.bevel_depth = rad; cu.bevel_resolution = 2
    m = paint_material(name + "_m", col, 0.5, 1.0); cu.materials.append(m); o = bpy.data.objects.new(name, cu); scene.collection.objects.link(o)
    if parent is not None: o.parent = parent; o.matrix_parent_inverse = Matrix.Identity(4)
    return o
def label(text, M, size, fg=(0.02, 0.02, 0.02, 1), bg=(0.82, 0.8, 0.74, 1), parent=None, plate=True):
    """a stencilled label on a backing plate (M: placement; the text lies in its local x-y plane, facing +z)"""
    cu = bpy.data.curves.new("lbl", "FONT"); cu.body = text; cu.size = size; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.extrude = 0.0006
    to = bpy.data.objects.new("lbl", cu); scene.collection.objects.link(to); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(to.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(to); bpy.data.curves.remove(cu)
    me.transform(Matrix.Translation((0, 0, 0.0015))); me.materials.append(paint_material("lbl_fg", fg, 0.6, 0.6))
    o = bpy.data.objects.new("label", me); scene.collection.objects.link(o)
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); w = co[:, 0].max() - co[:, 0].min() if len(co) else size; h = co[:, 1].max() - co[:, 1].min() if len(co) else size
    objs = [o]
    if plate:
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((w + size * 0.6, h + size * 0.5, 0.002, 1))); objs.append(add_mesh("plate", bm, paint_material("lbl_bg", bg, 0.6, 0.6)))
    for ob in objs: place(ob, M, parent)
    return objs
def radiator(name, M, w, h, parent=None, posts=0.0):
    """a radiator panel: white silicate paint over fluid tubes every 9 cm, an edge frame, optional legs to the ground"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((w, 0.03, h, 1)))
    for sx in (-1, 1): tube_mesh(bm, Vector((sx * w / 2, 0, -h / 2)), Vector((sx * w / 2, 0, h / 2)), 0.022, 8)
    for sz in (-1, 1): tube_mesh(bm, Vector((-w / 2, 0, sz * h / 2)), Vector((w / 2, 0, sz * h / 2)), 0.022, 8)
    if posts > 0:
        for sx in (-0.35, 0.35): tube_mesh(bm, Vector((sx * w, 0, -h / 2)), Vector((sx * w, 0, -h / 2 - posts)), 0.035, 10)
    return place(add_mesh(name, bm, paint_material("radiator", (0.78, 0.78, 0.76, 1), 0.7, h / 2 + posts + 0.3, ribs=0.09)), M, parent)
def tank(name, M, rad, length, kind, parent=None):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=rad, radius2=rad, depth=length, matrix=Matrix.Rotation(math.pi / 2, 4, "Y"))
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs((e.verts[0].co - e.verts[1].co).x) > 0.1], cuts=12)
    for e_ in (-1, 1): bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=10, radius=rad, matrix=Matrix.Translation((e_ * length / 2, 0, 0)) @ Matrix.Diagonal((0.45, 1, 1, 1)))
    return place(add_mesh(name, bm, foil_material(kind, 1), None, smooth=True), M, parent)
def dish(name, M, rad, parent=None):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=8, radius=rad * 1.6, matrix=Matrix.Translation((0, 0, rad * 1.6)))
    for v in list(bm.verts):
        if v.co.z > rad * 0.55: bm.verts.remove(v)
    tube_mesh(bm, Vector((0, 0, 0)), Vector((0, 0, -0.5)), 0.02); tube_mesh(bm, Vector((0, 0, 0)), Vector((0, 0, rad * 0.9)), 0.008)
    return place(add_mesh(name, bm, paint_material("dish", (0.8, 0.79, 0.76, 1), 0.5, 2.0, metal=0.2), None, smooth=True), M, parent)
def hull_hits(ob, origins, direction):
    """points on a model's surface hit by rays from origins along direction (model coordinates), with their normals"""
    bvh = BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get()); out = []
    for o_ in origins:
        loc, nrm, idx, dist = bvh.ray_cast(Vector(o_), Vector(direction).normalized())
        out.append((loc, nrm) if loc is not None else (None, None))
    return out

def dress_rover(sev):
    """the crew rover, model axes: x across, -y forward, z up; the wheels' bottoms at z = -2.24"""
    gold_kinds = ["gold", "black", "silver", "gold"]
    for k, (sx, y0, kind) in enumerate([(1, -0.15, "gold"), (1, 1.65, "black"), (-1, -0.15, "silver"), (-1, 1.65, "gold")]):          # avionics and battery boxes between the wheels
        blanket_box("rbox", Matrix.Translation((sx * 1.02, y0, -1.32)) @ Matrix.Rotation(0.02 * k, 4, "Z"), (0.42, 0.95, 0.36), kind, 10 + k, sev)
    for k, (sx, y0) in enumerate([(1, 0.75), (-1, 0.75)]): blanket_box("rbox2", Matrix.Translation((sx * 1.0, y0, -1.05)), (0.30, 0.55, 0.22), "silver" if k else "black", 20 + k, sev)
    # hazard-striped bumper plates front and back
    for y0 in (-2.42, 3.2):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0, y0, -1.38)) @ Matrix.Diagonal((1.7, 0.05, 0.14, 1))); add_mesh("bumper", bm, paint_material("hazard", (0.8, 0.6, 0.05, 1), 0.5, 1.0, stripes=True), sev)
    # handrails along both sides of the cabin, standing off the hull (hull found by ray casts)
    rail = paint_material("rail", (0.78, 0.55, 0.12, 1), 0.38, 2.5, metal=0.7)
    for sx in (-1, 1):
        for (ya, yb, zr) in ((-1.6, -0.5, 0.35), (-1.3, 1.5, 1.2)):              # ahead of the suitport hatch, and along the roof's edge above it
            ys = np.linspace(ya, yb, max(3, int((yb - ya) / 0.35) + 1)); hits = hull_hits(sev, [(sx * 3.0, y, zr) for y in ys], (-sx, 0, 0)); pts = []; hs = []
            for (loc, nrm), y in zip(hits, ys):
                if loc is None: continue
                pts.append(loc + Vector((sx * 0.07, 0, 0))); hs.append(loc)
            if len(pts) >= 3: handrail("rail", pts, 0.018, rail, hs, sev)
        # labels on the cabin side
        loc, nrm = hull_hits(sev, [(sx * 3.0, 0.45, -0.25)], (-sx, 0, 0))[0]
        if loc is not None:
            M = frame_on(loc + nrm * 0.004, nrm); label("SEV-2", M, 0.16, (0.08, 0.08, 0.09, 1), parent=sev, plate=False)
        loc, nrm = hull_hits(sev, [(sx * 3.0, 1.45, -0.55)], (-sx, 0, 0))[0]
        if loc is not None:
            M = frame_on(loc + nrm * 0.004, nrm); label("CAUTION  HOT  RADIATOR", M, 0.035, (0.02, 0.02, 0.02, 1), (0.85, 0.65, 0.08, 1), sev)
        loc, nrm = hull_hits(sev, [(sx * 3.0, -1.0, -0.62)], (-sx, 0, 0))[0]
        if loc is not None:
            M = frame_on(loc + nrm * 0.004, nrm); label("NO STEP", M, 0.05, parent=sev)
        # cable harnesses along the chassis, down to each wheel pod
        harness("harn", [(sx * 1.28, -2.0, -1.12), (sx * 1.32, -0.8, -1.18), (sx * 1.3, 0.9, -1.15), (sx * 1.3, 2.6, -1.18), (sx * 1.25, 3.0, -1.0)], 0.016, (0.06, 0.06, 0.07, 1), sev)
        for yc in (-0.83, 0.87, 2.57): harness("pod", [(sx * 1.3, yc + 0.15, -1.15), (sx * 1.45, yc + 0.1, -1.3), (sx * 1.55, yc, -1.55)], 0.011, (0.55, 0.32, 0.08, 1), sev)
    # roof: a camera mast with a pan-tilt head, a high-gain dish, two foil-wrapped boxes
    loc, nrm = hull_hits(sev, [(0.55, -1.5, 4.0)], (0, 0, -1))[0]; zr = loc.z if loc is not None else 1.2
    bm = bmesh.new(); tube_mesh(bm, Vector((0.55, -1.7, zr - 0.05)), Vector((0.55, -1.7, 2.05)), 0.03); bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.55, -1.72, 2.12)) @ Matrix.Diagonal((0.26, 0.14, 0.12, 1)))
    for sx in (-0.07, 0.07): bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.03, radius2=0.03, depth=0.04, matrix=Matrix.Translation((0.55 + sx, -1.80, 2.12)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
    add_mesh("cammast", bm, paint_material("cam", (0.12, 0.12, 0.13, 1), 0.4, 3.0, metal=0.3), sev)
    if loc is not None: dish("hga", Matrix.Translation((-0.6, 2.0, loc.z + 0.5)) @ Matrix.Rotation(0.6, 4, "X"), 0.28, sev)
    for (x_, y_, sz, kind, sd) in ((-0.75, 0.9, (0.45, 0.6, 0.2), "silver", 31), (0.8, 1.2, (0.35, 0.5, 0.18), "gold", 32)):
        loc, nrm = hull_hits(sev, [(x_, y_, 4.0)], (0, 0, -1))[0]
        if loc is not None: blanket_box("roofbox", Matrix.Translation((x_, y_, loc.z + sz[2] / 2 - 0.02)), sz, kind, sd, sev)
    loc, nrm = hull_hits(sev, [(0, 2.4, 4.0)], (0, 0, -1))[0]
    if loc is not None: radiator("rrad", Matrix.Translation((0, 2.4, loc.z + 0.32)) @ Matrix.Rotation(-1.15, 4, "X"), 1.2, 0.6, sev)
    loc, nrm = hull_hits(sev, [(-0.6, 2.0, 4.0)], (0, 0, -1))[0]

def dress_habitat(hab, x, y, yaw):
    """the habitat: NASA's HDU with its porch and stairs (part 2), blanket-covered upper shell, and the plant a crew needs round it"""
    # handrails in rings round the main shell, and blanket-wrapped boxes on its wall (placed by casting rays at the model)
    rail = paint_material("hrail", (0.80, 0.58, 0.12, 1), 0.38, 2.5, metal=0.7, zg=0.0)
    for zr in (1.35, 2.55):
        run = []; runs = []
        for ang in np.arange(0, 360, 12.0):
            a_ = math.radians(ang); o_ = Vector((7.0 * math.cos(a_), 7.0 * math.sin(a_), zr)); loc, nrm = hull_hits(hab, [o_], -Vector((o_.x, o_.y, 0)))[0]
            if loc is not None and math.hypot(loc.x, loc.y) < 2.7: run.append((loc + Vector((nrm.x, nrm.y, 0)).normalized() * 0.08, loc))
            elif run: runs.append(run); run = []
        if run: runs.append(run)
        for rn in runs:
            if len(rn) >= 3: handrail("hrail", [p_[0] for p_ in rn], 0.02, rail, [p_[1] for p_ in rn], hab)
    for k, ang in enumerate((200.0, 250.0)):
        a_ = math.radians(ang); o_ = Vector((7.0 * math.cos(a_), 7.0 * math.sin(a_), 1.9)); loc, nrm = hull_hits(hab, [o_], -Vector((o_.x, o_.y, 0)))[0]
        if loc is not None: blanket_box("wallbox", frame_on(loc + nrm * 0.16, nrm), (0.5, 0.42, 0.3), ("gold", "silver")[k], 60 + k, hab, zg=1.9)
    c = Vector((x, y, ground_z(x, y))); R = Matrix.Rotation(math.radians(yaw), 4, "Z"); W = lambda dx, dy, dz=0.0: Matrix.Translation(Vector((x, y, ground_z(x + dx, y + dy))) + (R @ Vector((dx, dy, dz))))
    for k, (dx, dy) in enumerate([(-4.2, 4.6), (2.0, 5.2)]):                    # two radiator wings on legs, edge-on to the low Sun
        radiator("hrad", W(dx, dy, 2.0) @ R @ Matrix.Rotation(math.radians(70 + 25 * k), 4, "Z"), 2.6, 1.6, posts=1.2)
    for k, (dx, dy, kind, s) in enumerate([(-5.0, -2.4, "gold", (1.0, 0.8, 0.7)), (-6.1, -1.4, "black", (0.6, 0.6, 0.5)), (5.6, -2.6, "silver", (0.9, 0.7, 0.8)), (6.4, 1.6, "gold", (0.7, 1.1, 0.6))]):
        M = W(dx, dy, s[2] / 2 - 0.03) @ R @ Matrix.Rotation(0.3 * k, 4, "Z"); blanket_box("hbox", M, s, kind, 40 + k)
        label(["PWR DIST 2", "N2", "ECLSS B", "O2"][k], M @ Matrix.Translation((0, -s[1] / 2 - 0.02, 0.05)) @ Matrix.Rotation(math.pi / 2, 4, "X"), 0.07)
    for k, dy in enumerate((-4.4, -5.6)):                                      # tanks on saddles
        M = W(1.0, dy, 0.55) @ R; tank("htank", M, 0.45, 2.0, "black" if k == 0 else "silver")
        bm = bmesh.new()
        for sx in (-0.6, 0.6): bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((sx, 0, -0.32)) @ Matrix.Diagonal((0.12, 0.8, 0.42, 1)))
        o = add_mesh("saddle", bm, paint_material("saddle", (0.35, 0.34, 0.32, 1), 0.6, 1.0, metal=0.5)); o.matrix_world = M
    # cable runs from the boxes and tanks into the habitat, lying on the ground
    for k, (a, b) in enumerate([((-5.0, -2.4), (-2.6, -1.4)), ((5.6, -2.6), (3.2, -1.8)), ((1.0, -4.4), (0.8, -2.0)), ((6.4, 1.6), (4.0, 1.4))]):
        pa = c + R @ Vector((a[0], a[1], 0)); pb = c + R @ Vector((b[0], b[1], 0)); cable((pa.x, pa.y), (pb.x, pb.y), 70 + k, 0.014, [(0.05, 0.05, 0.05, 1), (0.6, 0.3, 0.05, 1)][k % 2])
