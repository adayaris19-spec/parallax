# The fusion Reel's animation, run by fusion.py --shot anim (exec'd there, so it shares fusion.py's names).
# Times are seconds, set from the measured Kokoro narration (fusion.mjs LINES). The swaps between the three sets happen
# under a white wash (5.35 s, 24.0 s) or a black dip (15.65 s) that fusion.mjs draws over the frames.
FPS = 24
T = lambda t: 1 + round(t * FPS)
END = 31.4
SW1, SW2, SW3 = 5.35, 15.65, 24.0          # star → tokamak, tokamak → laser chamber, laser chamber → tokamak
FIRE0, FLASH = 16.6, 17.8                  # the beams fire, the flash
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 1, T(END) - 1

def keyval(socket_owner, prop, pts):
    for t, v in pts:
        setattr(socket_owner, prop, v); socket_owner.keyframe_insert(prop, frame=T(t))

def keyed_sets(in_set):
    """Show each set only while it is on screen (fewer objects per frame; persistent data keeps the BVHs)."""
    on = {'star': [(0, SW1)], 'tokamak': [(SW1, SW2), (SW3, END + 1)], 'laser': [(SW2, SW3)]}
    for ob in bpy.data.objects:
        if ob.type not in ('MESH', 'CURVE', 'LIGHT'): continue
        if ob.type == 'MESH' and any(m and m.name == 'corona' for m in ob.data.materials): continue   # stays hidden (a flat band)
        spans = on[in_set(ob)]
        f0 = sc.frame_start; ob.hide_render = True; ob.keyframe_insert('hide_render', frame=f0 - 1)
        for a, b in spans:
            ob.hide_render = False; ob.keyframe_insert('hide_render', frame=max(f0, T(a)))
            ob.hide_render = True; ob.keyframe_insert('hide_render', frame=T(b))
        if ob.name.startswith('Cylinder') and 'delay' in ob:   # beams: on only while they fire (they cost about 13 s a frame)
            ob.hide_render = True; ob.keyframe_insert('hide_render', frame=T(SW2))
            ob.hide_render = False; ob.keyframe_insert('hide_render', frame=T(FIRE0 - 0.05))
            ob.hide_render = True; ob.keyframe_insert('hide_render', frame=T(FLASH + 0.3))

def ring_pt(ph, a_frac, th, z_off=0.0):
    R, Z = dshape(R0, AP * a_frac, KP, DP, th)
    return V(R * math.cos(ph), R * math.sin(ph), Z + z_off)

top = SC + V(0, 0, RS)
D = math.radians
# (time, camera, look, lens): Bezier through the keys; a jump only at a swap (under the wash)
ck = [
    # 1–2: the star. Skim, climb away until it's a disc, then fly into its light
    (0.0, top + V(0, -150, 95), top + V(0, 520, -40), 20),
    (1.9, top + V(0, 40, 88), top + V(0, 700, -40), 20),
    (3.0, SC + V(0, -700, 1450), SC, 22),
    (4.3, SC + V(0, -2700, 800), SC, 24),
    (SW1 - 0.05, SC + V(0, -1150, 160), SC, 24),
    # 3: inside the plasma ring, flying backward out of it through the cut-away, to the wide reveal (still 2)
    (SW1, ring_pt(D(270), 0.3, 0), ring_pt(D(300), 0.3, 0), 16),
    (6.6, V(-1.0, -11.0, 2.5), V(0, -3, 0), 18),
    (9.0, V(-4.0, -25.5, 12.0), V(0.4, 0, -1.4), 24),
    # 4: swing round to the vessel's open end and fly into it, along the ring above the plasma
    (10.8, V(-16.0, -17.0, 7.0), ring_pt(D(225), 1.0, 0), 22),
    (12.0, ring_pt(D(236), 1.24, D(75)), ring_pt(D(200), 0.9, D(10)), 16),
] + [(12.0 + (SW2 - 0.05 - 12.0) * i / 6, ring_pt(D(236 - 86 * i / 6), 1.24, D(75)), ring_pt(D(200 - 86 * i / 6), 0.9, D(10)), 16) for i in range(1, 7)] + [
    # 5: the laser chamber. In through its open side, the beams fire, the flash (still 3), a slow push through the glow
    (SW2, LC + V(14, -62, 9), LC + V(0, 0, 0.6), 26),
    (FLASH, LC + V(5.5, -17, 3.2), LC + V(0, 0, 0.6), 26),
    (19.0, LC + V(4.0, -12.5, 2.4), LC + V(0, 0, 0.4), 26),
    (21.5, LC + V(-5.5, -9.5, 3.6), LC, 24),          # an arc round the glowing target: the chamber wall slides past
    (SW3 - 0.05, LC + V(-7.0, -3.2, 1.2), LC, 24),
    # 6: the tokamak from above, steady, then a long rise away until the ring is small: the star again
    (SW3, V(-3.0, -18.5, 8.0), V(0.4, 0, -1.0), 24),
    (27.5, V(-6.5, -40.0, 20.0), V(0.2, 0, -0.5), 24),
    (END, V(-14.0, -95.0, 46.0), V(0, 0, 0), 24),
]
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 8
for t, c, l, lens in ck:
    cam.location = c; cam.keyframe_insert('location', frame=T(t))
    look.location = l; look.keyframe_insert('location', frame=T(t))
    cam.data.lens = lens; cam.data.keyframe_insert('lens', frame=T(t))
    cam.data.dof.focus_distance = max(2.0, (c - l).length * 0.8); cam.data.keyframe_insert('dof.focus_distance', frame=T(t))

def constant_at_swaps(ob):
    """Make the jump at each swap instant (no Bezier overshoot across the cut)."""
    ad = ob.animation_data
    if not (ad and ad.action): return
    act = ad.action
    curves = act.fcurves if hasattr(act, 'fcurves') else [c for l in act.layers for st in l.strips for cb in st.channelbags for c in cb.fcurves]
    cuts = {T(SW1 - 0.05), T(SW2 - 0.05), T(SW3 - 0.05)}
    for fc in curves:
        for kp in fc.keyframe_points:
            if round(kp.co[0]) in cuts: kp.interpolation = 'CONSTANT'
            else: kp.interpolation = 'BEZIER'; kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
for ob in (cam, look, cam.data): constant_at_swaps(ob)

# the plasma: steady, then it dims (a pause, not a crash) from 13.6 to the black dip; steady again in beat 6
def em_socket(name):
    for nd in bpy.data.materials[name].node_tree.nodes:
        if nd.type == 'EMISSION': return nd.inputs['Strength']
for name, base in (('plasma', 2.2), ('core', 0.9)):
    st = em_socket(name)
    keyval(st, 'default_value', [(SW1, base), (13.6, base), (15.5, base * 0.25), (SW3, base), (END, base)])
for k_ in range(12):
    keyval(bpy.data.objects[f'pl{k_}'].data, 'energy', [(SW1, 900), (13.6, 900), (15.5, 220), (SW3, 900), (END, 900)])

# the field lines light up one by one on "magnets" (about 6.0–8.4 s), and stay
for k_ in range(5):
    cu = bpy.data.objects[f'fl{k_}'].data
    keyval(cu, 'bevel_factor_end', [(SW1, 0.0), (6.0 + 0.45 * k_, 0.0), (7.4 + 0.45 * k_, 1.0)])

# the beams fire (grow from the wall to the target), the flash, a glow that fades slowly
for ob in bpy.data.objects:
    if ob.name.startswith('Cylinder') and 'delay' in ob:
        d = ob['delay']
        keyval(ob, 'scale', [(FIRE0 + d, (1, 1, 0.001)), (FIRE0 + d + 0.6, (1, 1, 1.0))])
flash = [o for o in bpy.data.objects if o.data and getattr(o.data, 'materials', None) and any(m and m.name == 'flash' for m in o.data.materials)][0]
keyval(flash, 'scale', [(SW2, (0.08,) * 3), (FLASH - 0.05, (0.08,) * 3), (FLASH + 0.12, (2.6,) * 3), (FLASH + 0.9, (1.3,) * 3), (FLASH + 2.0, (1.0,) * 3), (SW3, (0.95,) * 3)])
hit = bpy.data.objects['hit'].data
keyval(hit, 'energy', [(SW2, 9000), (FLASH - 0.05, 9000), (FLASH + 0.08, 260000)])   # final: a hotter hit (v1: 90000)   # a dim blue light before the flash: the chamber reads in the dark
keyval(hit, 'color', [(SW2, (0.45, 0.6, 1.0)), (FLASH - 0.05, (0.45, 0.6, 1.0)), (FLASH + 0.05, (0.85, 0.9, 1.0)), (FLASH + 0.6, (1.0, 0.82, 0.6))])

# the chamber glows faintly on its own (no light to sample, so it's cheap), and the flash's glow fades to a small ember
ch_em = bpy.data.materials['chamber'].node_tree.nodes['Principled BSDF']
ch_em.inputs['Emission Color'].default_value = (0.35, 0.42, 0.6, 1)
keyval(ch_em.inputs['Emission Strength'], 'default_value', [(SW2, 0.04), (FLASH - 0.05, 0.04), (FLASH + 0.1, 0.0), (SW3, 0.0)])   # v1.1: no self-glow after the flash (it flattened the wall)
keyval(bpy.data.objects['cfill'].data, 'energy', [(SW2, 900), (FLASH - 0.05, 900), (FLASH + 0.6, 7000), (SW3, 7000)])   # the cool fill (fusion.py)
fst = em_socket('flash')
keyval(fst, 'default_value', [(SW2, 4.0), (FLASH - 0.05, 4.0), (FLASH + 0.08, 45.0), (FLASH + 0.5, 12.0), (FLASH + 1.5, 3.5), (SW3, 2.6)])   # final: hotter (v1 peak 14)
keyval(hit, 'energy', [(FLASH + 1.2, 8000), (SW3, 8000)])   # v1.1: lower, so the cool fill shapes the wall   # the glow keeps lighting the chamber after the flash (about 12 s a frame more; accepted)

# thinner field lines while the camera flies beside them inside the vessel
for k_ in range(5):
    keyval(bpy.data.objects[f'fl{k_}'].data, 'bevel_depth', [(10.8, 0.028), (12.0, 0.011), (SW2, 0.011), (SW3, 0.028)])

# final: the beams brighten into the flash so they stay readable through it (the narration is about lasers going in)
bst = em_socket('beam')
keyval(bst, 'default_value', [(FIRE0, 5.0), (FLASH - 0.2, 5.0), (FLASH, 22.0), (FLASH + 0.3, 22.0)])

# the glow cools from white-hot at the flash to orange
fcol = [nd for nd in bpy.data.materials['flash'].node_tree.nodes if nd.type == 'EMISSION'][0].inputs['Color']
keyval(fcol, 'default_value', [(FLASH, (0.82, 0.9, 1.0, 1)), (FLASH + 0.4, (1.0, 0.92, 0.8, 1)), (FLASH + 1.6, (1.0, 0.42, 0.08, 1)), (SW3, (1.0, 0.36, 0.06, 1))])   # blue-white, then white, cooling to orange
