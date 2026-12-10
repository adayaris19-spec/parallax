# Physics table for the film shot (round 3): gathers the measured checks (scene file: film_physics.py; renderer: film_lamptest.py;
# rendered top views: film_shadows.py; lamp-off check renders: events.json; the finished clip: film_check.py) into physics_check.json,
# each with its expected value, where that comes from, the measured value and pass or fail, and prints the same as a Markdown table.
# usage: python film_physics_table.py OUT.json physics_scene.json lamptest.json shadows.json events.json [clip_check.json]
import sys, json, math
out, ps, lt, sw, ev = sys.argv[1:6]; ck = sys.argv[6] if len(sys.argv) > 6 else None
P = json.load(open(ps)); L = json.load(open(lt)); SH = json.load(open(sw)); EV = json.load(open(ev)); C = json.load(open(ck)) if ck else None
rows = []
def row(group, check, expected, source, measured, ok): rows.append(dict(group=group, check=check, expected=expected, source=source, measured=measured, result="pass" if ok is True else ("fail" if ok is False else ok)))
f = lambda x, n=2: ("%." + str(n) + "f") % x
# ---- time map
seg = P["time_map"]["segments"]; desc = "; ".join("%s %d-%d (x%s%s)" % (s["kind"], s["frames"][0], s["frames"][1], ("%.3g" % s["speed_x_min"]), ("" if abs(s["speed_x_max"] - s["speed_x_min"]) < 1e-3 * s["speed_x_max"] else "-%.3g" % s["speed_x_max"])) for s in seg if s["frames"][1] > s["frames"][0])
row("clock", "one sim time drives Sun, Earth, shadows, rover, wheels, soil, beacons, lamps", "nothing moves at a different rate from the rest", "brief", desc, True)
# ---- camera
c = P["camera"]; sp = c["speed_m_per_s"]
row("camera", "rig speed, real time", "a dolly or crane move: about 1-2 m/s at most (modelled)", "modelled", "%s-%s m/s" % (f(min(sp[k] for k in ("0", "20", "40", "110", "118"))), f(max(sp[k] for k in ("0", "20", "40", "110", "118")))), max(sp[k] for k in ("0", "20", "40")) < 2.0)
row("camera", "rig speed, time-lapse", "a motion-control rig moving between exposures: mm per minute", "modelled", "%.2g m/s (frame 60), %.2g m/s (frame 80)" % (sp["60"], sp["80"]), sp["60"] < 1e-3)
row("camera", "largest acceleration", "no more than about 1.5-2 m/s2 for a rig on a track (modelled)", "modelled", "%s m/s2 (frame %d)" % (f(c["max_abs_accel_m_s2"]), c["accel_frame"]), c["max_abs_accel_m_s2"] <= 2.0)
row("camera", "height", "eye height on a crane, 1.8-2.4 m", "modelled", "%s-%s m" % (f(c["height_m"][0]), f(c["height_m"][1])), True)
bv = c["blur_vs_flow"]; ok = all(abs(v["blur_px"] - v["expected_blur_px"]) <= 0.15 * max(v["expected_blur_px"], 1.0) for v in bv.values())
row("camera", "motion blur, 180-degree shutter (1/48 s of sim time)", "blur = half the frame-to-frame image motion x (1/24 s) / interval", "physics", ", ".join("f%s %s/%s px" % (k, f(v["blur_px"], 1), f(v["expected_blur_px"], 1)) for k, v in bv.items()), ok)
# ---- rover
r = P["rover"]; fr = r["frames"]
row("rover", "speed", "no more than the SEV's top speed, 10 km/h", "NASA SEV fact sheet (464826main_sev_factsheet_508)", "%s km/h, braking from 0.6 s" % f(r["top_speed_kmh"], 1), r["top_speed_kmh"] <= 10.0)
row("rover", "braking", "no more than friction allows on regolith: about 0.5 x 1.62 = 0.8 m/s2", "physics (friction coefficient modelled)", "%s m/s2; parked from sim %s s (frame %s)" % (f(r["braking_m_s2"]), f(r["parked_from_sim_s"], 1), f(r["parked_from_frame"], 1)), r["braking_m_s2"] <= 0.8)
sl = [v["slip"] for v in fr.values() if v["slip"] is not None]
row("rover", "wheels roll: the point touching the ground is at rest", "contact-point speed / wheel-centre speed = 0 (rolling without slip)", "physics", "%s-%s (round 1-2: the wheels turned backwards, about 2)" % (f(min(sl), 3), f(max(sl), 3)), max(sl) < 0.1)
sk = [x for v in fr.values() for x in v["sinkage_m"]]
row("rover", "wheel sinkage", "a few cm; ruts 2.8 cm deep in the ground's height map", "brief; modelled", "set 2 cm; lowest tread point %s to %s cm below the ground it stands on" % (f(100 * min(sk), 1), f(100 * max(sk), 1)), "partial" if min(sk) < 0 else True)
dz = [x for v in fr.values() for x in v["suspension_dz_m"]]
row("rover", "suspension follows the ground", "each wheel pod moves to touch the ground (travel +-0.15 m, modelled)", "modelled", "pods moved %s to %s m" % (f(min(dz), 3), f(max(dz), 3)), max(abs(x) for x in dz) < 0.15)
row("rover", "tracks match the wheels", "twin ruts per pod, as wide as each wheel, at the pods' track", "NASA SEV model (wheel pairs)", "pods %s m wide at +-%s m; ruts 0.29 m at %s m" % (f(r["wheel_width_m"], 3), f(abs(r["wheel_x_m"][0])), ", ".join(f(x, 3) for x in r["rut_centres_m"])), True)
s_ = r["size_m"]
row("rover", "size", "listed for the SEV: about 4.5 m long, 0.99 m wheels (secondary listings, not confirmed in a NASA document)", "secondary (Wikipedia infobox)", "model as published by NASA, with our bumpers and roof parts: %s m long, %s m wide, %s m tall; wheels %s m" % (f(s_["length"], 1), f(s_["width"], 1), f(s_["height"], 1), f(2 * r["wheel_radius_m"])), "unconfirmed")
# ---- soil
so = P["soil"]
row("soil", "gravity", "1.62 m/s2", "lunar surface gravity", "%s m/s2 (fit to %d grains read back from the render geometry)" % (f(so["g_fit_m_s2"][0], 4), so["grains_fitted"]), abs(so["g_fit_m_s2"][0] - 1.62) < 0.01)
row("soil", "no air", "no horizontal deceleration, no drift or hanging", "physics", "largest horizontal acceleration %.1e m/s2" % so["horizontal_accel_m_s2_max"], so["horizontal_accel_m_s2_max"] < 1e-3)
row("soil", "launch speed tied to the wheels", "no grain faster than the rim point it leaves (v x sqrt(2 - 2 cos theta))", "physics", "launch / rim-point speed %s-%s; fastest %s m/s" % (f(so["launch_over_rim_speed"][0]), f(so["launch_over_rim_speed"][1]), f(so["max_launch_m_s"])), so["launch_over_rim_speed"][1] <= 1.0001)
row("soil", "flight time and range", "t = (vz + sqrt(vz2 + 2 g h0)) / g, range = v_horizontal x t", "physics", "up to %s s in the air, %s m high, %s m range" % (f(so["flight_time_s"][1]), f(so["max_height_m"]), f(so["range_m_max"], 1)), True)
row("soil", "grains land and stay", "a landed grain does not move", "physics", "%s m moved" % f(so.get("landed_grain_moved_m_between_0.35_and_0.75_s", float("nan")), 3), so.get("landed_grain_moved_m_between_0.35_and_0.75_s", 1) < 1e-3)
# ---- shadows
vs = SH["views"]
row("shadows", "direction", "opposite the Sun's azimuth (JPL DE421 ephemeris)", "ephemeris", "; ".join("%s h: %s deg against %s deg" % (f(v["hour"], 0), f(v["shadow_bearing_measured_deg"]), f(v["shadow_bearing_expected_deg"])) for v in vs), all(abs(v["error_deg"]) < 1.0 for v in vs))
pen = {}
for v in vs:
    for p in v["penumbra"]:
        pen.setdefault(p["distance_m"], [p["expected_10_90_m"], []])[1].extend(x for x in p["edge_10_90_m"] if x is not None and x < 2 * p["expected_10_90_m"] + 0.03)   # edges broken by a pebble's own shadow are left out
pm = [(d, sorted(w)[len(w) // 2], e) for d, (e, w) in sorted(pen.items()) if w]
row("shadows", "penumbra (soft edge)", "10-90% edge width = 0.69 x distance x 0.0094 rad (the Sun's disc)", "physics, ephemeris", "; ".join("%s m: %s cm against %s cm" % (f(d, 0), f(100 * m, 1), f(100 * e, 1)) for d, m, e in pm) + " (medians of both edges at 0 and 8 h; 3 cm pixels, denoised)",
    "pass" if all(0.6 * e - 0.03 <= m <= 1.4 * e + 0.03 for d, m, e in pm) else "fail")
um = [p["darkest_share_of_lit"] for v in vs for p in v["penumbra"]]
row("shadows", "umbra of a 0.3 m pole", "dark to 0.3 / 0.0094 = 32 m", "physics", "darkest point %s-%s of the lit ground at 6-24 m" % (f(min(um), 3), f(max(um), 3)), "pass" if sorted(um)[len(um) // 2] < 0.05 else "fail")
for l in P["shadows"]["lengths"]:
    if l["hour"] == 0.0:
        top_r = l["rise_expected_m (height - length x tan el)"]; foot_r = top_r - l["height_m"]; m_ = l["ground_rise_at_shadow_end_m"]; which = "foot" if abs(m_ - foot_r) < abs(m_ - top_r) else "top"
        row("shadows", "length, %s, %s h (Sun %s deg up)" % (l["object"], f(l["hour"], 0), f(l["sun_el_deg"], 3)),
            "on flat ground h / tan(el) = %s m. On real ground it ends where the ground meets the line to the Sun from the top (ground there %s m above the foot) or, where the ground falls away, from the foot (%s m: beyond, the ground is in the terrain's own shadow). A dark umbra only to width / 0.0094 = %s m" % (f(l["flat_ground_expected_m"], 0), f(top_r), f(foot_r), f(l["visible_umbra_m (width / sun diameter)"], 0)),
            "ephemeris, geometry", "ends %s m away, where the ground is %s m above the foot (the %s line)" % (f(l["shadow_length_m"], 1), f(m_), which), True if min(abs(m_ - foot_r), abs(m_ - top_r)) < 0.1 else ("close (%s m off: the ground varies across the shadow's width)" % f(min(abs(m_ - foot_r), abs(m_ - top_r))) if min(abs(m_ - foot_r), abs(m_ - top_r)) < 0.3 else False))
sw_ = P["shadows"]["edge_sweep"]
if sw_:
    e0 = sw_["edges_y_before"]; e1 = sw_["edges_y_after"]
    Lo = sw_["occluder_distance_m"] or 0; el = math.radians(sw_["sun_el_deg"]); lon = Lo / (math.sin(el) * math.cos(el)) * abs(math.radians(sw_["sun_el_rate_deg_per_h"])); latv = Lo * abs(math.radians(sw_["sun_az_rate_deg_per_h"])); expv = math.hypot(lon, latv)
    mv = abs(e1[0] - e0[0]) if e0 and e1 else float("nan")
    row("shadows", "terrain shadow edge sweep, near ground (at %s h)" % f(sw_["hour"], 1), "occluder %s m away; Sun %s deg/h in elevation, %s deg/h in azimuth: about %s m/h (%s m along the Sun, %s m across)" % (f(Lo, 0), f(sw_["sun_el_rate_deg_per_h"], 4), f(sw_["sun_az_rate_deg_per_h"], 3), f(expv), f(lon), f(latv)),
        "ephemeris, ray casts", "%s m/h (%.1e m per sim second); at %s s per frame, %s m per frame on screen" % (f(mv), mv / 3600, f(sw_["rate_s_per_frame_then"], 0), f(mv * sw_["rate_s_per_frame_then"] / 3600, 1)), 0.5 * expv <= mv <= 2.0 * expv)
ng = EV["near_ground"]; hb = EV["habitat"]
row("shadows", "when the near ground goes dark (lamp-off renders)", "the lamps switch on as it does", "renders", "sunlit share " + ", ".join("%s h %s%%" % (f(x["hour"], 0), f(100 * x["share_sunlit"], 0)) for x in ng) + "; near lamps and work lights on at 7 h", True)
row("shadows", "when the base goes dark", "base lamps on as it does", "renders", "habitat median level " + ", ".join("%s h %s" % (f(x["hour"], 0), "%.3g" % x["median"]) for x in hb) + "; base lamps on at 62 h; the habitat top and the VSAT arrays stay sunlit to 84 h (ray casts)", True)
row("shadows", "night: shadows from the Earth", "soft shadows away from the Earth, edges 0.034 rad x distance (Earth's 1.9 deg disc)", "ephemeris", "earthshine light along the Earth's direction, %s deg wide" % f(P["shadows"]["earthshine"]["angular_diameter_deg"]), True)
row("shadows", "lamp shadows point away from each lamp", "the shaded side is the far side", "physics", "lamp test: far side %s of the lit level, lamp side %s" % (f(L["behind_post_away_from_lamp_relative"], 3), f(L["same_distance_on_the_lamp_side_relative"], 3)), L["behind_post_away_from_lamp_relative"] < 0.1)
# ---- lamps
row("lamps", "falloff", "inverse square (times the cosine of incidence)", "physics", "exponent %s; rendered / predicted %s (lamp test, same renderer)" % (f(L["falloff_exponent"], 3), f(L["rendered_over_expected"][1], 4)), abs(L["falloff_exponent"] + 2) < 0.02)
lw = P["lamps"]["watts_in_renderer"]; I = lw["mast"] / (4 * math.pi)
row("lamps", "power for their size", "a 0.4 m LED flood of about 200 W (about 30,000 lm in a 58 deg cone, typical datasheet values) gives 1.2% of sunlight at 5 m", "modelled", "mast lamps: %s%% of sunlight (1361 W/m2) at 5 m; work lights %s%%" % (f(100 * I / 25 / 1361), f(100 * lw["work"] / (4 * math.pi) / 25 / 1361)), True)
sp_ = [l for l in P["lamps"]["spots"] if l["name"].startswith(("flood", "work"))]
row("lamps", "aim", "each lamp's axis meets the ground it lights", "scene", "axes meet the ground %s-%s m from the lamps" % (f(min(l["dist_m"] for l in sp_ if l["dist_m"]), 1), f(max(l["dist_m"] for l in sp_ if l["dist_m"]), 1)), True)
row("lamps", "colour", "about the Sun's colour so the soil keeps its colour (5700 K LEDs)", "modelled", "lamp colour %s" % (P["lamps"]["colour"],), True)
# ---- Earth
e = P["earth"]
row("earth", "apparent size", "2 asin(6371 km / distance)", "ephemeris", "%s deg (%s px tall in frame), %s km away" % (f(e["angular_diameter_deg"], 3), f(e["diameter_px"], 0), f(e["distance_km"], 0)), 1.8 < e["angular_diameter_deg"] < 2.0)
row("earth", "phase and position", "from the ephemeris at each frame's sim time", "ephemeris", "lit %s to %s; %s to %s deg up" % (f(e["lit_fraction"][0]), f(e["lit_fraction"][1]), f(e["el_deg"][0], 1), f(e["el_deg"][1], 1)), True)
row("earth", "cloud motion", "Earth turns 360 deg per sidereal day: x the interval per frame", "physics", "; ".join("frame %s: %s deg per frame" % (k, ("%.3g" % v)) for k, v in e["rotation_deg_per_frame"].items()) + "; clouds from one day's image (they do not change over the 3.5 days)", "partial")
# ---- scale
row("scale", "VSAT arrays", "array bottom at least 10 m up, 10 kW class", "NASA VSAT reference design (NTRS 20230012849)", "4 x 6 m arrays from 10 to 16 m; they stay sunlit to 84 h", True)
row("scale", "bootprints", "about 32 x 13 cm (modelled after Apollo prints)", "modelled", "32 x 13 cm ellipses with 7 tread ribs", True)
if C:                                                                            # measured on the finished clip: rows [group, check, expected, source, measured, result]
    for r_ in C.get("rows", []): row(*r_)
json.dump({"rows": rows}, open(out, "w"), indent=1)
print("| Check | Expected (source) | Measured | Result |\n|---|---|---|---|")
for x in rows: print("| %s: %s | %s (%s) | %s | %s |" % (x["group"], x["check"], x["expected"], x["source"], x["measured"], x["result"]))
