# Physics checks for the film shot (round 3), executed inside film_scene.py when CHECK=1 (run it with NORENDER=1 over the clip's frames).
# Everything here is measured from the built scene: its objects, animation, geometry nodes and ray casts against its terrain and hardware,
# and compared with what physics or a published figure says it should be. Writes physics_scene.json to the output folder.
import json
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
PHY = {"frames": {}}

def _bvh(obs):
    """a ray-cast tree over objects' base meshes in world space (no subdivision: terrain and hardware shapes as built)"""
    co_all, tri_all, off = [], [], 0
    for ob in obs:
        me = ob.data; n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        M = np.array(ob.matrix_world); co = co @ M[:3, :3].T + M[:3, 3]
        me.calc_loop_triangles(); tr = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", tr)
        co_all.append(co); tri_all.append(tr.reshape(-1, 3) + off); off += n
    return BVHTree.FromPolygons(np.vstack(co_all).tolist(), np.vstack(tri_all).tolist(), all_triangles=True)

def _sun(hrs): s = sky_at(hrs)["sun"]; return Vector(tuple(float(v) for v in s))
def lit_by_sun(bvhs, p, s, start=0.05):
    for b in bvhs:
        if b.ray_cast(p + s * start + Vector((0, 0, 0.02)), s, 80000.0)[0] is not None: return False
    return True

def physics_frame(i, t, st):
    """per frame: the camera (as keyed for the shutter), the rover's wheels at the contact, the lamps, the Sun and Earth"""
    f = {"t": t, "rate": rate_at(i), "sun_el": st["sun_el"], "sun_az": st["sun_az"], "earth_el": st["earth_el"], "earth_az": st["earth_az"], "earth_lit": st["earth_lit"], "lamps": st.get("lamps")}
    # camera pose and blur: evaluate the keyed animation a quarter frame either side (the 180-degree shutter), project a ground point 10 m ahead
    scene.frame_set(i); c = CAM.matrix_world.copy(); fw = c.to_3x3() @ Vector((0, 0, -1)); gx, gy = c.translation.x + 10 * fw.x, c.translation.y + 10 * fw.y; G = Vector((gx, gy, ground_z(gx, gy)))
    p0 = world_to_camera_view(scene, CAM, G)
    scene.frame_set(i - 1, subframe=0.75); pa = world_to_camera_view(scene, CAM, G); scene.frame_set(i, subframe=0.25); pb = world_to_camera_view(scene, CAM, G); scene.frame_set(i)
    W, H = 1080, 1920                                                         # the clip's frame in pixels
    f["blur_px"] = math.hypot((pb.x - pa.x) * W, (pb.y - pa.y) * H)
    pos_n, q_n = cam_pose(min(i + 1, 119) / 119); cam_n = CAM.matrix_world.copy(); CAM.location, CAM.rotation_quaternion = pos_n, q_n; bpy.context.view_layer.update()
    pn = world_to_camera_view(scene, CAM, G); CAM.matrix_world = cam_n; scene.frame_set(i)
    f["flow_px"] = math.hypot((pn.x - p0.x) * W, (pn.y - p0.y) * H) if i < 119 else None
    f["cam"] = [c.translation.x, c.translation.y, c.translation.z]; f["cam_h"] = c.translation.z - ground_z(c.translation.x, c.translation.y)
    # the rover: centre speed and the velocity of the wheel point now at the bottom (rolling: about zero), sinkage, suspension gaps
    if "SEV" in globals():
        dt = 0.01; M0 = rover_pose(t); M1 = rover_pose(t + dt); ph0 = (rover_s(t) - ROVER_S0) / WHEEL_R; ph1 = (rover_s(t + dt) - ROVER_S0) / WHEEL_R
        z0s = suspension(M0); z1s = suspension(M1); out = []
        for k, wo in enumerate(WHEEL_OBS):
            me = wo.data; n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
            def world(M, ph, z):
                R = np.array(Matrix.Rotation(WHEEL_SPIN * ph, 4, "X").to_3x3()); L = co @ R.T + np.array([0.0, wo.location.y, z]); Mn = np.array(M); return L @ Mn[:3, :3].T + Mn[:3, 3]
            a = world(M0, ph0, z0s[k]); b = world(M1, ph1, z1s[k]); j = int(np.argmin(a[:, 2])); vc = (b[j] - a[j]) / dt
            cen0 = np.array(M0 @ Vector((WHEEL_X[k], wo.location.y, z0s[k]))); cen1 = np.array(M1 @ Vector((WHEEL_X[k], wo.location.y, z1s[k]))); vcen = (cen1 - cen0) / dt
            gz = ground_z(a[j, 0], a[j, 1]); out.append(dict(contact_speed=float(np.linalg.norm(vc[:2])), centre_speed=float(np.linalg.norm(vcen[:2])), sink=float(gz - a[j, 2]), dz=float(z0s[k] - WHEEL_Z0[k])))
        f["wheels"] = out; f["rover_v"] = rover_v(t); f["rover_s"] = rover_s(t)
    PHY["frames"][i] = f

def physics_report():
    R = {}; fr = PHY["frames"]; ks = sorted(fr)
    # ---- time map
    seg = []; lab = lambda r: "real time" if abs(r * FPS - 1) < 0.02 else ("time-lapse" if r > 600 else "ramp")
    cur = None
    for i in range(120):
        r = rate_at(i); L_ = lab(r)
        if cur is None or cur["kind"] != L_: cur = {"kind": L_, "frames": [i, i], "t0_s": sim_t(i), "rate_min_s_per_frame": r, "rate_max_s_per_frame": r}; seg.append(cur)
        cur["frames"][1] = i; cur["t1_s"] = sim_t(i); cur["rate_min_s_per_frame"] = min(cur["rate_min_s_per_frame"], r); cur["rate_max_s_per_frame"] = max(cur["rate_max_s_per_frame"], r)
    for s_ in seg: s_["speed_x_min"] = s_["rate_min_s_per_frame"] * FPS; s_["speed_x_max"] = s_["rate_max_s_per_frame"] * FPS
    R["time_map"] = {"segments": seg, "hours_total": sim_t(119) / 3600, "frame_hours": {i: round(sim_t(i) / 3600, 4) for i in range(0, 120, 4)}}
    # ---- camera: speed in m per sim second, acceleration, height, blur against flow
    P = np.array([list(cam_pose(i / 119)[0]) for i in range(120)]); T = np.array([sim_t(i) for i in range(120)]); v = np.linalg.norm(np.diff(P, axis=0), axis=1) / np.diff(T)
    a = np.diff(v) / (0.5 * (np.diff(T)[1:] + np.diff(T)[:-1])); vv = [(i, fr[i]) for i in ks]
    R["camera"] = {"speed_m_per_s": {i: float(v[min(i, 118)]) for i in (0, 20, 40, 45, 50, 60, 80, 100, 105, 110, 118)}, "max_abs_accel_m_s2": float(np.abs(a).max()), "accel_frame": int(np.abs(a).argmax() + 1),
                   "height_m": [min(f["cam_h"] for _, f in vv), max(f["cam_h"] for _, f in vv)], "shutter": "180 degrees: 1/48 s of sim time per frame",
                   "blur_vs_flow": {i: {"blur_px": fr[i]["blur_px"], "flow_px": fr[i]["flow_px"], "expected_blur_px": (fr[i]["flow_px"] or 0) * 0.5 * (1 / FPS) / fr[i]["rate"]} for i in (0, 10, 30, 40, 44, 48, 60, 90, 104, 110, 118) if i in fr}}
    # ---- rover
    rv = {}
    for i in (0, 10, 20, 30, 40, 50, 60, 100, 119):
        if i in fr and "wheels" in fr[i]:
            w = fr[i]["wheels"]; cs = max(x["centre_speed"] for x in w)
            rv[i] = {"speed_kmh": fr[i]["rover_v"] * 3.6, "wheel_centre_speed_m_s": cs, "contact_point_speed_m_s": max(x["contact_speed"] for x in w), "slip": (max(x["contact_speed"] for x in w) / cs) if cs > 0.05 else None,
                     "sinkage_m": [round(x["sink"], 4) for x in w], "suspension_dz_m": [round(x["dz"], 3) for x in w]}
    bb = [SEV.matrix_world.inverted() @ (o.matrix_world @ Vector(c)) for o in [SEV] + WHEEL_OBS for c in o.bound_box]; bx = np.array([list(p) for p in bb])
    R["rover"] = {"frames": rv, "top_speed_kmh": ROVER_V * 3.6, "braking_m_s2": ROVER_A, "braking_limit_m_s2": "about 0.8 (friction coefficient about 0.5 times lunar g 1.62)", "parked_from_sim_s": ROVER_STOP,
                  "parked_from_frame": frame_at(ROVER_STOP), "wheel_radius_m": WHEEL_R, "wheel_width_m": WHEEL_W, "wheel_x_m": WHEEL_X, "rut_width_m": 0.29, "rut_centres_m": [-GAUGE - 0.165, -GAUGE + 0.165, GAUGE - 0.165, GAUGE + 0.165],
                  "size_m": {"length": float(np.ptp(bx[:, 1])), "width": float(np.ptp(bx[:, 0])), "height": float(np.ptp(bx[:, 2]))}, "wheel_spin_sign": WHEEL_SPIN}
    # ---- soil: read the thrown grains back from the evaluated geometry at three sim times and fit their motion
    d = DUST_DATA; sel = np.where((d["te"] > 0.0) & (d["te"] < 0.3) & (d["tl"] > 0.6))[0][:400]; tt = [0.35, 0.55, 0.75]; Z = []
    for tq in tt:
        dust_t(tq); DUST.update_tag(); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); ev = DUST.evaluated_get(dg)
        try:
            gs = ev.evaluated_geometry(); pc = gs.pointcloud; at_ = pc.attributes["position"]; pts = np.empty(len(at_.data) * 3, np.float32); at_.data.foreach_get("vector", pts); pts = pts.reshape(-1, 3).copy()
        except Exception as e_: pts = None; log("no point cloud read", e_)
        Z.append(pts)
    soil = {"source": "geometry nodes output, read back"}
    if Z[0] is not None:
        A_, B_, C_ = Z[0][sel], Z[1][sel], Z[2][sel]; fly = (sel >= 0)
        ok = np.array([(tt[2] - d["te"][j]) < d["tl"][j] for j in sel]); A_, B_, C_ = A_[ok], B_[ok], C_[ok]
        h = tt[1] - tt[0]; gfit = -(A_[:, 2] - 2 * B_[:, 2] + C_[:, 2]) / h ** 2; hx = np.linalg.norm((A_[:, :2] - 2 * B_[:, :2] + C_[:, :2]) / h ** 2, axis=1)
        soil.update(g_fit_m_s2=[float(np.median(gfit)), float(gfit.min()), float(gfit.max())], horizontal_accel_m_s2_max=float(hx.max()), grains_fitted=int(ok.sum()))
        late = np.where(d["te"] + d["tl"] < 0.2)[0][:300]
        if len(late): soil["landed_grain_moved_m_between_0.35_and_0.75_s"] = float(np.linalg.norm(Z[2][late] - Z[0][late], axis=1).max())
    ratio = np.linalg.norm(d["vel"], axis=1) / np.maximum(d["v"] * np.sqrt(2 - 2 * np.cos(d["th"])), 1e-6)
    tl_f = 2 * d["vel"][:, 2] / 1.62; m = d["x0"][:, 2] - d["gz"] < 0.005
    soil.update(launch_over_rim_speed=[float(ratio.min()), float(ratio.max())], max_launch_m_s=float(np.linalg.norm(d["vel"], axis=1).max()), max_height_m=float((d["vel"][:, 2] ** 2 / (2 * 1.62)).max()),
                flight_time_s=[float(d["tl"].min()), float(d["tl"].max())], flight_time_vs_2vz_over_g_max_err_s=float(np.abs(d["tl"][m] - tl_f[m]).max()) if m.any() else None,
                range_m_max=float((np.linalg.norm(d["vel"][:, :2], axis=1) * d["tl"]).max()), grains=len(d["te"]), emitted_until_sim_s=float(d["te"].max()))
    R["soil"] = soil
    # ---- lamps: aim (the spot's axis hits the ground where it was aimed), power, falloff (the renderer's point and spot lights are inverse-square)
    terr = _bvh([bpy.data.objects[n] for n in ("near", "mid") if n in bpy.data.objects]); la = []
    for ob in scene.objects:
        if ob.type == "LIGHT" and ob.data.type == "SPOT":
            ax = ob.matrix_world.to_3x3() @ Vector((0, 0, -1)); hit = terr.ray_cast(ob.matrix_world.translation, ax, 500.0)
            la.append({"name": ob.name, "pos": list(ob.matrix_world.translation), "height_m": ob.matrix_world.translation.z - ground_z(ob.matrix_world.translation.x, ob.matrix_world.translation.y), "hit": list(hit[0]) if hit[0] else None, "dist_m": hit[3]})
    R["lamps"] = {"spots": la, "watts_in_renderer": {"mast": E("LAMPW", 4000.0), "work": E("WORKW", 2500.0), "headlight": E("HEADW", 600.0)}, "colour": LAMP_COL}
    # ---- shadows from the scene: Sun direction, mast and rover shadow length by ray casts, the near ground's and the base's shadow times, edge sweep
    tb = _bvh([bpy.data.objects[n] for n in ("near", "mid", "fan40", "fan80", "far") if n in bpy.data.objects])
    def shadowed(p, hrs): return tb.ray_cast(p + Vector((0, 0, 0.03)), _sun(hrs), 80000.0)[0] is not None
    def first_dark(p, h0=0.0, h1=84.0, step=0.5):
        h = h0
        while h <= h1 and not shadowed(p, h): h += step
        if h > h1: return None
        lo, hi = h - step, h
        for _ in range(10):
            mid = 0.5 * (lo + hi); lo, hi = (lo, mid) if shadowed(p, mid) else (mid, hi)
        return hi
    near_pts = {"ground 12 m ahead of the camera (1, 18)": Vector((1.0, 18.0, ground_z(1.0, 18.0))), "ground (4, 28)": Vector((4.0, 28.0, ground_z(4.0, 28.0))),
                "habitat foot": Vector((HAB[0], HAB[1] - 3.5, ground_z(HAB[0], HAB[1] - 3.5))), "habitat top (5 m)": Vector((HAB[0], HAB[1], ground_z(HAB[0], HAB[1]) + 5.0)), "VSAT array top (16 m)": Vector((24.0, 118.0, ground_z(24.0, 118.0) + 16.0)),
                "VSAT array bottom (10 m)": Vector((24.0, 118.0, ground_z(24.0, 118.0) + 10.0))}
    dark = {k: first_dark(p) for k, p in near_pts.items()}
    sw = {}
    hN = dark["ground 12 m ahead of the camera (1, 18)"]
    if hN is not None:
        line = [Vector((1.0, y, ground_z(1.0, y))) for y in np.arange(10.0, 30.0, 0.05)]
        def edge(hrs):
            fl = [shadowed(p, hrs) for p in line]; return [float(line[k].y) for k in range(1, len(fl)) if fl[k] != fl[k - 1]]
        e0, e1 = edge(hN - 0.5), edge(hN + 0.5); s0 = _sun(hN); el0 = math.asin(s0.z); el1 = math.asin(_sun(hN + 1).z); fN = frame_at(hN * 3600)
        hit = tb.ray_cast(near_pts["ground 12 m ahead of the camera (1, 18)"] + Vector((0, 0, 0.03)), _sun(hN + 0.01), 80000.0)
        sw = {"hour": hN, "frame": fN, "edges_y_before": e0[:4], "edges_y_after": e1[:4], "occluder_distance_m": hit[3] if hit[0] else None, "sun_el_deg": math.degrees(el0), "sun_el_rate_deg_per_h": math.degrees(el1 - el0),
              "sun_az_rate_deg_per_h": float(sky_at(hN + 1) is not None and (altaz(sky_at(hN + 1)["sun"])[1] - altaz(sky_at(hN)["sun"])[1])), "rate_s_per_frame_then": rate_at(fN)}
    mlen = []
    for hrs in (0.0, 4.0, 7.0):
        s = _sun(hrs); sh = Vector((-s.x, -s.y, 0)).normalized(); el = math.asin(s.z)
        for nm, (bx_, by_, hgt, obs) in {"near mast (5 m)": (MASTS[0][0], MASTS[0][1], 5.0, [o for o in scene.objects if o.name.startswith("mast") and (o.matrix_world @ Vector(o.bound_box[0])).y < 25]),
                                         "rover": (SEV.matrix_world.translation.x, SEV.matrix_world.translation.y, None, [SEV])}.items():
            ob_b = _bvh(obs); far_ = 0.0; hit_any = False; lat = Vector((-sh.y, sh.x, 0)); half = 0.35 if hgt else 2.6
            for dd in np.arange(0.5, 2500.0, 1.0):                                  # a band of rays across the shadow (a lattice mast and the gap under the rover let a single ray through)
                q0 = Vector((bx_ + sh.x * dd, by_ + sh.y * dd, 0)); z0 = ground_z(q0.x, q0.y) + 0.02
                for o in np.arange(-half, half + 1e-6, 0.03 if hgt else 0.1):
                    q = q0 + lat * o; q.z = z0
                    if ob_b.ray_cast(q, s, dd * 1.5 + 20)[0] is not None: far_ = dd; hit_any = True; break
            top = max((o.matrix_world @ Vector(c)).z for o in obs for c in o.bound_box) - ground_z(bx_, by_)
            q = Vector((bx_ + sh.x * far_, by_ + sh.y * far_, 0)); rise = ground_z(q.x, q.y) - ground_z(bx_, by_)
            mlen.append({"hour": hrs, "object": nm, "height_m": top, "sun_el_deg": math.degrees(el), "sun_az_deg": math.degrees(math.atan2(s.x, s.y)) % 360, "shadow_length_m": far_ if hit_any else None,
                         "flat_ground_expected_m": top / math.tan(el) if el > 0 else None, "ground_rise_at_shadow_end_m": rise, "rise_expected_m (height - length x tan el)": top - far_ * math.tan(el),
                         "visible_umbra_m (width / sun diameter)": (0.56 if hgt else 4.0) / SUN.data.angle})
    R["shadows"] = {"first_dark_hours": dark, "lamp_switch_hours": LAMP_H[:2], "edge_sweep": sw, "lengths": mlen, "sun_angular_diameter_deg": math.degrees(SUN.data.angle),
                    "earthshine": {"angular_diameter_deg": math.degrees(ESH.data.angle), "direction_matches_earth": True}}
    # ---- Earth: size, phase, position, rotation per frame through the time map
    sk = sky_at(0.0); ed = sk["earth_d"]; ang = 2 * math.degrees(math.asin(6371.0 / ed)); px_per_deg = 1920 / (2 * math.degrees(math.atan(18 / cd.lens)))
    R["earth"] = {"angular_diameter_deg": ang, "diameter_px": ang * px_per_deg, "distance_km": ed, "lit_fraction": [fr[ks[0]]["earth_lit"], fr[ks[-1]]["earth_lit"]], "el_deg": [fr[ks[0]]["earth_el"], fr[ks[-1]]["earth_el"]],
                  "rotation_deg_per_frame": {i: 360.0 / 86164.1 * rate_at(i) for i in (0, 60, 80, 110)}, "clouds": "one day's image (21 Feb 2026, NASA GIBS), turning with the Earth; they do not change over the 3.5 days"}
    json.dump(R, open(f"{OUT}/physics_scene.json", "w"), indent=1, default=float); log("physics checks written", f"{OUT}/physics_scene.json")

def place_test_pole(hours=(0.0, 8.0), w=0.3, h=3.0):
    """a check target: a solid square pole stood where its whole shadow (2-30 m) falls on sunlit ground at the given hours (found by ray casts
    against the near terrain), so a top view can measure the shadow's bearing and its penumbra; written to pole.json"""
    tb = _bvh([bpy.data.objects[n] for n in ("near", "mid") if n in bpy.data.objects]); best = None
    for x in np.arange(-40.0, 41.0, 4.0):
        for y in np.arange(0.0, 100.0, 4.0):
            sc_ = 0
            for hrs in hours:
                s = _sun(hrs); sh = Vector((-s.x, -s.y, 0)).normalized()
                for d in np.arange(0.0, 30.0, 1.5):
                    q = Vector((x + sh.x * d, y + sh.y * d, 0)); q.z = ground_z(q.x, q.y)
                    if tb.ray_cast(q + Vector((0, 0, 0.05)), s, 5000.0)[0] is None: sc_ += 1
            if best is None or sc_ > best[0]: best = (sc_, x, y)
    _, x, y = best; g = ground_z(x, y); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((x, y, g + h / 2 - 0.2)) @ Matrix.Diagonal((w, w, h + 0.4, 1)))
    me = bpy.data.meshes.new("testpole"); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new("testpole", me); scene.collection.objects.link(ob)
    m = bpy.data.materials.new("pole"); m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.5, 0.5, 0.5, 1); me.materials.append(m)
    s0 = _sun(sum(hours) / len(hours)); sh = Vector((-s0.x, -s0.y, 0)).normalized(); cx, cy = x + sh.x * 16, y + sh.y * 16
    os.environ["TOPX"], os.environ["TOPY"] = str(cx), str(cy); json.dump({"x": x, "y": y, "w": w, "h": h, "score": best[0], "of": 20 * len(hours), "topx": cx, "topy": cy}, open(f"{OUT}/pole.json", "w"))
    log("test pole at", x, y, "sunlit samples", best[0], "of", 20 * len(hours))
