# Round 3 site detail for the film shot, executed inside film_scene.py (through film_base.py), sharing its names. All modelled by us.
# - Vertical solar arrays on masts, after NASA's Vertical Solar Array Technology (VSAT) project for the lunar south pole (NASA Game Changing
#   Development; reference design: 10 kW class, the array's bottom at least 10 m above the surface, NTRS 20230012849): high up they stay in the
#   grazing sunlight after the ground goes dark; they turn to face the Sun.
# - A comms mast with its dish aimed at the Earth, crates and a tool rack, a regolith sandbag berm round the habitat, the rover's exposed chassis
#   and suspension arms, torn and patched blanket film, crossing tracks and more footpaths (marks in film_base.py).

def lattice(bm, base, h, w, rad, bays):
    """a three-legged lattice mast (tubes and diagonals)"""
    legs = [base + Vector((w * math.cos(a), w * math.sin(a), 0)) for a in (0.5, 2.6, 4.7)]
    for i in range(3):
        tube_mesh(bm, legs[i], legs[i] + Vector((0, 0, h)), rad, 8)
        for k in range(bays):
            z0, z1 = h * k / bays, h * (k + 1) / bays; a = legs[i] + Vector((0, 0, z0)); b = legs[(i + 1) % 3] + Vector((0, 0, z1)); tube_mesh(bm, a, b, rad * 0.45, 6)
            tube_mesh(bm, legs[i] + Vector((0, 0, z1)), legs[(i + 1) % 3] + Vector((0, 0, z1)), rad * 0.45, 6)
    return legs

def cell_material():
    """solar array: dark blue cells in strings, silver interconnects, a white blanket edge; dust on the cells is thin (vertical)"""
    m, nt, bs = _mat("cells"); tc = N_(nt, "ShaderNodeTexCoord")
    br = N_(nt, "ShaderNodeTexBrick", offset=0.0, squash=1.0, i_Scale=1.0, i_Mortar_Size=0.004, i_Mortar_Smooth=0.1, i_Bias=0.0, i_Brick_Width=0.08, i_Row_Height=0.04)
    L_(nt, tc.outputs["Object"], br.inputs["Vector"]); br.inputs["Color1"].default_value = (0.035, 0.05, 0.11, 1); br.inputs["Color2"].default_value = (0.03, 0.045, 0.10, 1); br.inputs["Mortar"].default_value = (0.55, 0.55, 0.56, 1)
    bs.inputs["Roughness"].default_value = 0.18; bs.inputs["Specular IOR Level"].default_value = 0.7; bs.inputs["Coat Weight"].default_value = 0.0
    dust_layer(nt, bs, br.outputs["Color"], 0.6, 0.35, zg=0.0); return m

def vsat(x, y, h=12.0, aw=2.4, ah=8.5, seed=0):
    """a vertical solar array: a lattice mast on a three-legged base, a tall blanket array turning about the mast to face the Sun"""
    g = ground_z(x, y); base = Vector((x, y, g)); bm = bmesh.new(); legs = lattice(bm, base + Vector((0, 0, 0.9)), h - 0.9, 0.22, 0.04, int(h / 0.8))
    for a in (0.5, 2.6, 4.7): tube_mesh(bm, base + Vector((0.25 * math.cos(a), 0.25 * math.sin(a), 0.9)), Vector((x + 1.6 * math.cos(a), y + 1.6 * math.sin(a), ground_z(x + 1.6 * math.cos(a), y + 1.6 * math.sin(a)) + 0.05)), 0.06, 10)
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(base + Vector((0, 0, 0.75))) @ Matrix.Diagonal((1.1, 1.1, 0.5, 1)))
    add_mesh("vsat_mast", bm, paint_material("vsat_metal", (0.62, 0.62, 0.6, 1), 0.45, 1.6, metal=0.6, zg=0.0))
    piv = bpy.data.objects.new("vsat_pivot", None); scene.collection.objects.link(piv); piv.location = base + Vector((0, 0, 0))
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5, matrix=Matrix.Translation((0, -0.45, h - 0.6 - ah / 2)) @ Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Diagonal((aw, ah, 1, 1)))
    o = add_mesh("vsat_cells", bm, cell_material(), piv)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0, -0.42, h - 0.6 - ah / 2)) @ Matrix.Diagonal((aw + 0.08, 0.04, ah + 0.08, 1)))
    for sz in (-1, 1): tube_mesh(bm, Vector((-aw / 2 - 0.05, -0.42, h - 0.6 - ah / 2 + sz * (ah / 2 + 0.05))), Vector((aw / 2 + 0.05, -0.42, h - 0.6 - ah / 2 + sz * (ah / 2 + 0.05))), 0.04, 8)
    for sx in (-1, 1): tube_mesh(bm, Vector((sx * (aw / 2 + 0.05), -0.42, h - 0.6 - ah)), Vector((sx * (aw / 2 + 0.05), -0.42, h - 0.6)), 0.035, 8)
    tube_mesh(bm, Vector((0, 0, h - 0.6)), Vector((0, -0.42, h - 0.6)), 0.05); tube_mesh(bm, Vector((0, 0, h - 0.6 - ah)), Vector((0, -0.42, h - 0.6 - ah)), 0.05)
    add_mesh("vsat_frame", bm, foil_material("beta", seed, 0.5, zg=6.0), piv)
    VSATS.append(piv); return piv

def aim_vsats(sun_az_deg):
    """each array turns about its mast so its cells face the Sun's azimuth (they track; the Sun is near the horizon at the pole)"""
    az = math.radians(sun_az_deg)
    for p in VSATS: p.rotation_euler = (0, 0, math.pi - az)

def comms_mast(x, y, earth_dir, h=8.0):
    """a comms mast with a 1.2 m dish on a pan-tilt head aimed at the Earth, and an omni whip"""
    g = ground_z(x, y); base = Vector((x, y, g)); bm = bmesh.new(); lattice(bm, base, h, 0.18, 0.03, 10)
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(base + Vector((0, 0, 0.15))) @ Matrix.Diagonal((0.9, 0.9, 0.3, 1)))
    tube_mesh(bm, base + Vector((0, 0, h)), base + Vector((0, 0, h + 1.6)), 0.006, 6)
    add_mesh("comms_mast", bm, paint_material("comms_metal", (0.7, 0.7, 0.68, 1), 0.45, 1.2, metal=0.5, zg=0.0))
    d = Vector(earth_dir).normalized(); M = Matrix.Translation(base + Vector((0.45, 0, h - 0.4))) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    dish("comms_dish", M, 0.6)

def crate(name, M, size, col, text, seed):
    """a flight crate: ribbed panels, corner protectors, two straps, a stencilled label"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((size[0], size[1], size[2], 1)))
    for sx in (-1, 1):
        for sy in (-1, 1): bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((sx * size[0] / 2, sy * size[1] / 2, 0)) @ Matrix.Diagonal((0.06, 0.06, size[2] + 0.02, 1)))
    o = place(add_mesh(name, bm, paint_material(name + "_p", col, 0.6, 1.0, metal=0.3, ribs=0.12, zg=size[2] / 2)), M)
    bm = bmesh.new()
    for fx in (-0.25, 0.25): bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((fx * size[0], 0, 0)) @ Matrix.Diagonal((0.05, size[1] + 0.012, size[2] + 0.012, 1)))
    place(add_mesh(name + "_strap", bm, paint_material("strap", (0.12, 0.12, 0.13, 1), 0.8, 1.0, zg=size[2] / 2)), M)
    label(text, M @ Matrix.Translation((0, -size[1] / 2 - 0.004, 0.02)) @ Matrix.Rotation(math.pi / 2, 4, "X"), 0.06)
    return o

def tool_rack(M):
    """a tool rack: a frame of tubes with long-handled tools hanging from it (scoop, tongs, rake, hammer, after the Apollo tool carrier)"""
    bm = bmesh.new()
    for sx in (-0.6, 0.6): tube_mesh(bm, Vector((sx, 0, 0)), Vector((sx, 0, 1.2)), 0.02)
    tube_mesh(bm, Vector((-0.6, 0, 1.2)), Vector((0.6, 0, 1.2)), 0.02); tube_mesh(bm, Vector((-0.6, 0, 0.4)), Vector((0.6, 0, 0.4)), 0.015)
    for k, sx in enumerate((-0.45, -0.2, 0.05, 0.3, 0.5)):
        tube_mesh(bm, Vector((sx, 0.05, 1.18)), Vector((sx + 0.03, 0.05, 0.15)), 0.012); bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((sx + 0.03, 0.05, 0.15)) @ Matrix.Diagonal((0.12 if k % 2 else 0.05, 0.03, 0.1, 1)))
    for sx in (-0.6, 0.6): tube_mesh(bm, Vector((sx, 0, 0)), Vector((sx, 0.35, 0)), 0.02); tube_mesh(bm, Vector((sx, 0, 0)), Vector((sx, -0.35, 0)), 0.02)
    place(add_mesh("toolrack", bm, paint_material("rack", (0.72, 0.72, 0.7, 1), 0.4, 1.4, metal=0.6, zg=0.0)), M)

def sandbag_berm(cx, cy, r0, rows, gap_az, gap_w, seed):
    """a regolith berm of filled bags round the habitat's foot, staggered rows, a gap at the door (bags of woven beta cloth filled with soil)"""
    r = np.random.default_rng(seed); bm = bmesh.new()
    for row in range(rows):
        rr = r0 - 0.12 * row; n = int(2 * math.pi * rr / 0.55)
        for k in range(n):
            a = 2 * math.pi * (k + 0.5 * (row % 2)) / n; da = (math.degrees(a) - gap_az + 180) % 360 - 180
            if abs(da) < gap_w or r.random() < 0.04: continue
            x, y = cx + rr * math.cos(a), cy + rr * math.sin(a); z = ground_z(x, y) + 0.08 + 0.15 * row
            M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(a + math.pi / 2 + r.normal(0, 0.06), 4, "Z") @ Matrix.Rotation(r.normal(0, 0.05), 4, "X") @ Matrix.Diagonal((0.56 * r.uniform(0.9, 1.05), 0.34, 0.17 * r.uniform(0.85, 1.1), 1))
            bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.5, matrix=M)
    for v in bm.verts: v.co.z += 0.0
    o = add_mesh("berm", bm, paint_material("bags", (0.32, 0.30, 0.27, 1), 0.95, 0.9, zg=0.2), None, smooth=True)          # woven bags, soil-coloured from filling and settling dust
    return o

def rover_chassis(sev):
    """the rover's exposed structure: a tube frame between the wheel pods under the cabin and an A-frame suspension arm to each wheel"""
    mat = paint_material("chassis", (0.30, 0.30, 0.29, 1), 0.5, 2.0, metal=0.6, zg=2.24); bm = bmesh.new()
    for sx in (-1, 1):
        tube_mesh(bm, Vector((sx * 1.05, -0.9, -1.55)), Vector((sx * 1.05, 2.6, -1.55)), 0.05)
        for yc in (-0.83, 0.87, 2.57):
            hub = Vector((sx * 1.34, yc, -1.86)); tube_mesh(bm, Vector((sx * 1.05, yc - 0.35, -1.55)), hub, 0.035); tube_mesh(bm, Vector((sx * 1.05, yc + 0.35, -1.55)), hub, 0.035)
            tube_mesh(bm, Vector((sx * 1.0, yc, -1.2)), hub + Vector((0, 0, 0.12)), 0.045)            # the spring-damper strut
    for yc in (-0.6, 1.0, 2.4): tube_mesh(bm, Vector((-1.05, yc, -1.55)), Vector((1.05, yc, -1.55)), 0.04)
    add_mesh("chassis", bm, mat, sev)

def tyres():
    """the wheels: dark tyres with a chevron tread, grey with regolith pressed into them (the model's wheels came white, like the hull)"""
    m = paint_material("tyre", (0.07, 0.07, 0.072, 1), 0.85, 0.95, zg=WHEEL_R)
    for wo in WHEEL_OBS: wo.data.materials.clear(); wo.data.materials.append(m)

def build_site():
    global VSATS; VSATS = []
    for k, (x, y) in enumerate(((24.0, 118.0), (33.0, 134.0))): vsat(x, y, 16.6, 4.0, 6.0, k)          # NASA's VSAT reference: 10 kW class, array bottom at least 10 m up; 4 x 6 m from 10 to 16 m
    for k, (a, b) in enumerate((((24.0, 118.0), (HAB[0] + 3.0, HAB[1] + 4.0)), ((33.0, 134.0), (24.0, 118.0)))): cable(a, b, 90 + k, 0.016)
    sky = sky_at(0.0); comms_mast(27.0, 72.0, sky["earth"]); cable((27.0, 72.0), (HAB[0] + 3.5, HAB[1] + 1.0), 95)
    for k, (dx, dy, yaw, size, col, text) in enumerate([(-7.5, -3.5, 8, (1.0, 0.62, 0.5), (0.78, 0.77, 0.73, 1), "SPARES 4"), (-8.2, -2.6, -6, (0.8, 0.55, 0.45), (0.55, 0.57, 0.6, 1), "EVA TOOLS"),
                                                       (-7.6, -3.5, 14, (0.7, 0.5, 0.35), (0.78, 0.77, 0.73, 1), "SAMPLES 12"), (7.8, -4.2, -20, (1.2, 0.7, 0.55), (0.62, 0.6, 0.55, 1), "ISRU KIT")]):
        R = Matrix.Rotation(math.radians(HAB[2]), 4, "Z"); off = R @ Vector((dx, dy, 0)); x, y = HAB[0] + off.x, HAB[1] + off.y
        z = ground_z(x, y) + size[2] / 2 + (0.5 if k == 2 else 0.0)                   # the third crate sits on the first
        crate(f"crate{k}", Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(HAB[2] + yaw), 4, "Z"), size, col, text, k)
    R = Matrix.Rotation(math.radians(HAB[2]), 4, "Z"); off = R @ Vector((-5.6, -4.6, 0)); tool_rack(Matrix.Translation((HAB[0] + off.x, HAB[1] + off.y, ground_z(HAB[0] + off.x, HAB[1] + off.y))) @ Matrix.Rotation(math.radians(HAB[2] + 10), 4, "Z"))
    sandbag_berm(HAB[0], HAB[1], E("BERMR", 3.4), 4, -135.0, 24.0, 7)                 # the gap faces the door, where the spur and footpaths arrive
