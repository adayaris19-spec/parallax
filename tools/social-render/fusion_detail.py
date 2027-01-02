# The fusion Reel's final look pass, run by fusion.py (exec'd there, so it shares fusion.py's names), after the three
# sets are built and before the camera. The story, the camera and the timing don't change: only the look does.
# Everything is still procedural (no downloads). Animation, not to scale.

def MI(node, name):
    """A Mix node's input or output socket of the node's data type (its A, B and Result names repeat per type)."""
    t = {'RGBA': 'RGBA', 'FLOAT': 'VALUE', 'VECTOR': 'VECTOR'}[node.data_type]
    for s_ in list(node.inputs) + list(node.outputs):
        if s_.name == name and (name == 'Factor' and s_.type == ('VECTOR' if t == 'VECTOR' else 'VALUE') or name != 'Factor' and s_.type == t):
            return s_

def worn(m, grime=0.35, scratch=0.5, rough_lo=None, rough_hi=None, scale=1.0):
    """Adds wear to a Principled material: darker grime in patches, fine stretched scratches in the roughness,
    and a small bump from both. Cheap (textures only, no AO or bevel shader)."""
    nt = m.node_tree; n = nt.nodes; L = nt.links; b = n['Principled BSDF']
    base = b.inputs['Base Color']; r0 = b.inputs['Roughness'].default_value
    lo = r0 * 0.7 if rough_lo is None else rough_lo; hi = min(1.0, r0 * 1.5) if rough_hi is None else rough_hi
    tc = n.new('ShaderNodeTexCoord')
    gn = n.new('ShaderNodeTexNoise'); gn.inputs['Scale'].default_value = 0.6 * scale; gn.inputs['Detail'].default_value = 8; gn.inputs['Roughness'].default_value = 0.65
    L.new(tc.outputs['Object'], gn.inputs['Vector'])
    gr = n.new('ShaderNodeMapRange'); gr.inputs['From Min'].default_value = 0.45; gr.inputs['From Max'].default_value = 0.75
    L.new(gn.outputs['Fac'], gr.inputs['Value'])
    mix = n.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    L.new(gr.outputs['Result'], MI(mix, 'Factor'))
    if base.is_linked:
        L.new(base.links[0].from_socket, MI(mix, 'A'))
    else:
        MI(mix, 'A').default_value = base.default_value
    g = 1.0 - grime; MI(mix, 'B').default_value = (g, g * 0.97, g * 0.92, 1)
    L.new(MI(mix, 'Result'), base)
    # scratches: noise stretched along one axis, thresholded into thin lines
    mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (40 * scale, 1.2 * scale, 1.2 * scale)
    mp.inputs['Rotation'].default_value = (0.3, 0.5, 0.9); L.new(tc.outputs['Object'], mp.inputs['Vector'])
    sn = n.new('ShaderNodeTexNoise'); sn.inputs['Scale'].default_value = 3.0; sn.inputs['Detail'].default_value = 2; L.new(mp.outputs['Vector'], sn.inputs['Vector'])
    sr = n.new('ShaderNodeMapRange'); sr.inputs['From Min'].default_value = 0.62; sr.inputs['From Max'].default_value = 0.68
    L.new(sn.outputs['Fac'], sr.inputs['Value'])
    # roughness: grime is rougher, scratches are shinier
    rr = n.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = lo; rr.inputs['To Max'].default_value = hi
    L.new(gr.outputs['Result'], rr.inputs['Value'])
    if b.inputs['Roughness'].is_linked:
        rr2 = b.inputs['Roughness'].links[0].from_socket
        av = n.new('ShaderNodeMath'); av.operation = 'MULTIPLY_ADD'; av.inputs[1].default_value = 0.5
        L.new(rr2, av.inputs[0]); hf = n.new('ShaderNodeMath'); hf.operation = 'MULTIPLY'; hf.inputs[1].default_value = 0.5
        L.new(rr.outputs['Result'], hf.inputs[0]); L.new(hf.outputs['Value'], av.inputs[2]); rough = av.outputs['Value']
    else:
        rough = rr.outputs['Result']
    sc_ = n.new('ShaderNodeMix'); sc_.data_type = 'FLOAT'; L.new(sr.outputs['Result'], MI(sc_, 'Factor'))
    L.new(rough, MI(sc_, 'A')); MI(sc_, 'B').default_value = max(0.05, lo * 0.4)
    MI(sc_, 'Factor').default_value = 0
    fm = n.new('ShaderNodeMath'); fm.operation = 'MULTIPLY'; fm.inputs[1].default_value = scratch
    L.new(sr.outputs['Result'], fm.inputs[0]); L.new(fm.outputs['Value'], MI(sc_, 'Factor'))
    L.new(MI(sc_, 'Result'), b.inputs['Roughness'])
    # a faint bump from the grime, added to any bump already there
    bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.08; bp.inputs['Distance'].default_value = 0.02
    L.new(gn.outputs['Fac'], bp.inputs['Height'])
    if b.inputs['Normal'].is_linked:
        L.new(b.inputs['Normal'].links[0].from_socket, bp.inputs['Normal'])
    L.new(bp.outputs['Normal'], b.inputs['Normal'])

def bevel(ob, w, seg=2, ang=30):
    md = ob.modifiers.new('bv', 'BEVEL'); md.width = w; md.segments = seg; md.limit_method = 'ANGLE'; md.angle_limit = math.radians(ang)
    md.harden_normals = False
    return md

def inst(name, me, loc, rot, m=None):
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); ob.location = loc; ob.rotation_euler = rot
    return ob

def build_mesh(fn):
    """Runs fn() (which adds primitives with bpy.ops), joins them into one mesh, unlinks the object and returns the mesh."""
    before = set(bpy.data.objects.keys()); fn()
    new = [bpy.data.objects[k] for k in bpy.data.objects.keys() if k not in before]
    bpy.ops.object.select_all(action='DESELECT')
    for o_ in new: o_.select_set(True)
    bpy.context.view_layer.objects.active = new[0]
    if len(new) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active; me = ob.data
    bpy.data.objects.remove(ob); return me

# ======================= the laser target chamber =======================
# reference: NIF's target chamber (LLNL photos): a 10 m aluminium sphere with many bolted ports, diagnostics pointing at
# the centre on long snouts, a target positioner boom, cabling. Shapes are simplified; counts are not NIF's.
chm.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0.92
worn(chm, grime=0.12, scratch=0.7, rough_lo=0.24, rough_hi=0.38, scale=0.35)   # light grime: more read as blotchy grain
collar.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.2, 0.2, 0.21, 1)   # darker, so the holes stay dark inside
worn(collar, grime=0.25, scratch=0.6, scale=1.5)

boltm = mat('bolt', (0.55, 0.55, 0.57, 1), 1.0, 0.3); worn(boltm, grime=0.3, scale=4)
flangem = mat('flange', (0.36, 0.37, 0.39, 1), 1.0, 0.3); worn(flangem, grime=0.35, scratch=0.8, scale=1.2)

def flange_parts(r):
    # a raised boss ring round the port, 16 hex bolts on it (local +Z points out of the chamber)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=r * 1.55, depth=0.06, location=(0, 0, 0))
    for k in range(16):
        a_ = 2 * math.pi * k / 16
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.085 * (0.8 + r * 0.25), depth=0.14, location=(r * 1.33 * math.cos(a_), r * 1.33 * math.sin(a_), -0.08))
FLANGE = {}
for r in sorted({r for _, r in PORTS}):
    FLANGE[r] = build_mesh(lambda r=r: flange_parts(r)); FLANGE[r].materials.append(flangem)
for i, (p, r) in enumerate(PORTS):
    ob = inst(f'flg{i}', FLANGE[r], LC + p * (RC - 0.64), p.to_track_quat('Z', 'Y').to_euler())
    ob.data.materials[0] = flangem

# diagnostics: long snouts from some ports, pointing at the target
diagm = mat('diag', (0.78, 0.78, 0.76, 1), 0.0, 0.42); worn(diagm, grime=0.4, scratch=0.2, scale=2)   # painted housings
snoutm = mat('snout', (0.6, 0.6, 0.62, 1), 1.0, 0.22); worn(snoutm, grime=0.2, scratch=0.6, scale=3)
lensm = mat('lens', (0.02, 0.025, 0.04, 1), 0.0, 0.05)
random.seed(11)
cands = [(p, r) for p, r in PORTS if r >= 1.1 and p.y > 0.2]   # the back half only: nothing close to the camera's path
random.shuffle(cands)
for i, (p, r) in enumerate(cands[:22]):
    q = p.to_track_quat('Z', 'Y').to_euler(); ln = random.uniform(2.5, 7.0); rs = random.choice((0.32, 0.42, 0.55))
    base = LC + p * (RC - 1.5)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=r * 0.9, depth=1.4, location=tuple(base - p * 0.5))    # housing in the port
    c = bpy.context.active_object; c.rotation_euler = q; link(c, diagm); bevel(c, 0.06)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=rs, depth=ln, location=tuple(base - p * (1.2 + ln / 2)))   # the snout
    c = bpy.context.active_object; c.rotation_euler = q; link(c, snoutm); bevel(c, 0.03)
    for k in range(2):   # clamp rings along the snout
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=rs * 1.35, depth=0.18, location=tuple(base - p * (1.5 + ln * (0.3 + 0.4 * k))))
        c = bpy.context.active_object; c.rotation_euler = q; link(c, flangem); bevel(c, 0.03)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=rs * 0.7, depth=0.06, location=tuple(base - p * (1.2 + ln + 0.02)))   # dark lens/aperture
    c = bpy.context.active_object; c.rotation_euler = q; link(c, lensm)

# (a target-positioner boom was tried and dropped: from the camera's path it read as a dark blob)

# cabling: bundles along the wall between ports, black and a few coloured sleeves
cablem = [mat('cable', (0.02, 0.02, 0.022, 1), 0.0, 0.55), mat('cableo', (0.55, 0.16, 0.03, 1), 0.0, 0.5), mat('cabley', (0.6, 0.45, 0.05, 1), 0.0, 0.5)]
random.seed(5)
def slerp(a, b, t):
    om = math.acos(max(-1, min(1, a.dot(b))))
    if om < 1e-4: return a.copy()
    return (a * math.sin((1 - t) * om) + b * math.sin(t * om)) / math.sin(om)
wallp = [p for p, r in PORTS if p.y > -0.15]
for i in range(16):
    a0 = random.choice(wallp); b0 = min((q for q in wallp if 0.25 < (q - a0).length < 0.7), key=lambda q: random.random(), default=None)
    if b0 is None: continue
    for strand in range(random.choice((2, 3, 4))):
        cu = bpy.data.curves.new(f'cab{i}_{strand}', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.07; cu.bevel_resolution = 2
        sp = cu.splines.new('POLY'); N = 28; sp.points.add(N - 1)
        side = a0.cross(b0).normalized()
        for j in range(N):
            t = j / (N - 1); d = slerp(a0, b0, t)
            sag = 0.35 * math.sin(math.pi * t)
            pt = LC + d * (RC - 0.75 - sag) + side * (0.17 * strand)
            sp.points[j].co = (*pt, 1)
        ob = bpy.data.objects.new(f'cab{i}_{strand}', cu); sc.collection.objects.link(ob)
        link(ob, cablem[0] if strand or random.random() < 0.5 else random.choice(cablem[1:]))

# the wall's panels: bolted seams (a second, finer row pattern is too costly; the brick seams already carry it)

# a warm rim light from behind the target, low, so metal edges catch highlights against the cool fill
cr_ = bpy.data.objects.new('crim', bpy.data.lights.new('crim', 'SPOT')); sc.collection.objects.link(cr_)
cr_.location = tuple(LC + V(14, 20, -12)); cr_.data.shadow_soft_size = 0.0; cr_.data.energy = 9000; cr_.data.color = (1.0, 0.72, 0.45)
cr_.data.spot_size = math.radians(110); cr_.data.spot_blend = 1.0
cr_.rotation_euler = (LC - cr_.location).to_track_quat('-Z', 'Y').to_euler()
# the cool fill becomes a spot too: an area light inside the chamber showed in frame (a pale disc, or its dark back)
cf_ = bpy.data.objects['cfill']; cf_.data.type = 'SPOT'; cf_.data.shadow_soft_size = 0.0; cf_.data.spot_size = math.radians(120); cf_.data.spot_blend = 1.0

# ======================= the tokamak =======================
# reference: ITER's tokamak cut-away (iter.org): stainless coil cases with bolted outer structures, gravity supports,
# port plugs. Simplified; not to scale and not a count.
coilm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.3, 0.31, 0.34, 1)   # lighter stainless (v1: 0.2)
for m_ in (coilm, steel, plug):
    worn(m_, grime=0.38, scratch=0.6, scale=0.8)
worn(tiles, grime=0.3, scratch=0.3, scale=1.5)
for ob in list(bpy.data.objects):
    if ob.name.startswith('tf'): bevel(ob, 0.05, 2, 30)
    elif ob.type == 'MESH' and ob.data.materials and ob.data.materials[0] == plug: bevel(ob, 0.08, 2, 30)

# bolts along both side faces of each field coil
bolt_me = build_mesh(lambda: bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.07, depth=0.12, location=(0, 0, 0)))
bolt_me.materials.append(boltm)
nb = 0
for k_ in range(18):
    ph = 2 * math.pi * k_ / 18
    if not (CUT0 - 0.05 < ph < CUT1 + 0.05 or CUT0 < ph - 2 * math.pi < CUT1): continue
    nth = 44
    pts = [dshape(6.9, 4.6, 1.75, 0.45, 2 * math.pi * j / nth) for j in range(nth)]
    for j in range(nth):
        R, Z = pts[j]
        for side in (1, -1):
            for u in (-0.26, 0.26):
                Rn, Zn = pts[(j + 1) % nth]; Rp_, Zp = pts[j - 1]
                tr, tz = Rn - Rp_, Zn - Zp; ln = math.hypot(tr, tz); nr, nz = tz / ln, -tr / ln
                r_ = R + nr * u; z_ = Z + nz * u; y_ = side * (0.55 / 2 + 0.05)
                loc = V(r_ * math.cos(ph) - y_ * math.sin(ph), r_ * math.sin(ph) + y_ * math.cos(ph), z_)
                axis = V(-math.sin(ph), math.cos(ph), 0) * side
                inst(f'tb{nb}', bolt_me, loc, axis.to_track_quat('Z', 'Y').to_euler()); nb += 1

# outer intercoil structures: blocks between neighbouring coils at the outer leg, above and below the midplane
for k_ in range(18):
    ph = 2 * math.pi * (k_ + 0.5) / 18
    if not (CUT0 < ph < CUT1 or CUT0 < ph - 2 * math.pi < CUT1): continue
    for zz in (-3.4, 3.4):
        R_ = 6.9 + 4.6 * math.cos(math.asin(max(-1, min(1, zz / (1.75 * 4.6))))) - 0.1
        bpy.ops.mesh.primitive_cube_add(size=1, location=(R_ * math.cos(ph), R_ * math.sin(ph), zz))
        c = bpy.context.active_object; c.scale = (0.5, 2 * R_ * math.sin(math.pi / 18) - 0.6, 1.1); c.rotation_euler = (0, 0, ph); link(c, coilm); bevel(c, 0.05)

# (gravity supports and a base ring were tried and dropped: from the camera they read as a stray ring and brackets)

# stronger rim and a soft warm bounce from below, for contrast and edge highlights
for nm, loc, en, col, size in (('rim2', (6, 26, 20), 7000, (0.7, 0.8, 1.0), 10), ('bounce', (0, -6, -22), 2500, (1.0, 0.75, 0.6), 30)):
    lt = bpy.data.objects.new(nm, bpy.data.lights.new(nm, 'AREA')); sc.collection.objects.link(lt); lt.location = loc
    lt.data.energy = en; lt.data.color = col; lt.data.size = size; lt.rotation_euler = (V(0, 0, 0) - V(*loc)).to_track_quat('-Z', 'Y').to_euler()

# ======================= the star =======================
# reference: SDO/HMI white-light images (NASA): granulation, darker limb, sunspots with a dark umbra and a penumbra
n = ms.node_tree.nodes; L = ms.node_tree.links
cr_node = [x for x in n if x.type == 'VALTORGB'][0]; em_node = [x for x in n if x.type == 'EMISSION'][0]; co_node = [x for x in n if x.type == 'TEX_COORD'][0]
ad_node = [x for x in n if x.type == 'MATH' and x.operation == 'MULTIPLY_ADD'][0]
# finer granulation on top of the cells
fg = n.new('ShaderNodeTexVoronoi'); fg.feature = 'DISTANCE_TO_EDGE'; fg.inputs['Scale'].default_value = 1.3; L.new(co_node.outputs['Object'], fg.inputs['Vector'])
fgm = n.new('ShaderNodeMath'); fgm.operation = 'MULTIPLY_ADD'; fgm.inputs[1].default_value = 0.6
L.new(fg.outputs['Distance'], fgm.inputs[0]); L.new(ad_node.outputs['Value'], fgm.inputs[2])
L.new(fgm.outputs['Value'], cr_node.inputs['Fac'])
# sunspots: a few cells of a large Voronoi, warped; umbra and penumbra
ws = n.new('ShaderNodeTexNoise'); ws.inputs['Scale'].default_value = 0.02; ws.inputs['Detail'].default_value = 4; L.new(co_node.outputs['Object'], ws.inputs['Vector'])
wsv = n.new('ShaderNodeVectorMath'); wsv.operation = 'MULTIPLY_ADD'; wsv.inputs[1].default_value = (22, 22, 22); L.new(ws.outputs['Color'], wsv.inputs[0]); L.new(co_node.outputs['Object'], wsv.inputs[2])
sv = n.new('ShaderNodeTexVoronoi'); sv.inputs['Scale'].default_value = 0.006; sv.inputs['Randomness'].default_value = 0.9; L.new(wsv.outputs['Vector'], sv.inputs['Vector'])
sel = n.new('ShaderNodeSeparateColor'); L.new(sv.outputs['Color'], sel.inputs['Color'])
pick = n.new('ShaderNodeMath'); pick.operation = 'GREATER_THAN'; pick.inputs[1].default_value = 0.72; L.new(sel.outputs['Red'], pick.inputs[0])
um = n.new('ShaderNodeMapRange'); um.inputs['From Min'].default_value = 0.05; um.inputs['From Max'].default_value = 0.09; um.inputs['To Min'].default_value = 0.08; um.inputs['To Max'].default_value = 1.0
L.new(sv.outputs['Distance'], um.inputs['Value'])
pn = n.new('ShaderNodeMapRange'); pn.inputs['From Min'].default_value = 0.1; pn.inputs['From Max'].default_value = 0.17; pn.inputs['To Min'].default_value = 0.5; pn.inputs['To Max'].default_value = 1.0
L.new(sv.outputs['Distance'], pn.inputs['Value'])
up = n.new('ShaderNodeMath'); up.operation = 'MULTIPLY'; L.new(um.outputs['Result'], up.inputs[0]); L.new(pn.outputs['Result'], up.inputs[1])
sel2 = n.new('ShaderNodeMix'); sel2.data_type = 'FLOAT'; L.new(pick.outputs['Value'], MI(sel2, 'Factor')); MI(sel2, 'A').default_value = 1.0; L.new(up.outputs['Value'], MI(sel2, 'B'))
dk = n.new('ShaderNodeMix'); dk.data_type = 'RGBA'; dk.blend_type = 'MULTIPLY'; MI(dk, 'Factor').default_value = 1.0
L.new(cr_node.outputs['Color'], MI(dk, 'A'))
cc = n.new('ShaderNodeCombineColor'); L.new(MI(sel2, 'Result'), cc.inputs['Red']); L.new(MI(sel2, 'Result'), cc.inputs['Green']); L.new(MI(sel2, 'Result'), cc.inputs['Blue'])
L.new(cc.outputs['Color'], MI(dk, 'B')); L.new(MI(dk, 'Result'), em_node.inputs['Color'])
# stronger limb darkening
ldp_ = [x for x in n if x.type == 'MATH' and x.operation == 'POWER'][0]; ldp_.inputs[1].default_value = 1.4
