# Pre-render gates for one continuous take (plan format 3; owner, Dec 10: no montage, one take or one camera journey).
# usage: python pregate.py PLAN.json OUT_DIR FOOTAGE_DIR
# It renders the take itself (take.py; OUT/clips/take.mp4, reused by run.py) and measures it as the video will be seen:
#   - every frame after our recipes and the template's grade (grain included), per full 1080x1920 frame as postgate.py does:
#     black, flat, brightness; a bright first frame;
#   - no hard cut anywhere: consecutive frames keep their structure and brightness (a dissolve between legs is gradual by
#     construction and must sit inside a camera move: both cameras moving at its middle);
#   - light continuity over the whole take (mean brightness of each half second against the next, within light_match);
#   - inside each leg's source span: no cut or dissolve of the source itself (agency compilations hide them);
#   - the window is never enlarged and never leaves the plate, checked at every frame; a made plate's own imagery scale too;
#   - text or logos (OCR, every ocr_every seconds, outside the one graphic); at most one graphic (load_plan);
#   - the same clip as another plan of the goal, or one the owner has seen.
# Writes OUT/footage_sheet.png (a frame every 1.5 s, plus each leg's plate) and OUT/pregate.json. Exit 1 on any fail.
import json, os, sys, glob, subprocess, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from common import load_plan, load_template, rect_at, max_scale, in_bounds, resolved_path, HERE, probe
from fetch import local
import recipes

T = load_template(); G = T["gates"]; OW, OH = T["size"]; FPS = T["fps"]; EASE = T["picture"]["ease"]


def font(size, bold=False):
    for f in (["/usr/share/fonts/opentype/inter/Inter-SemiBold.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"] if bold else
              ["/usr/share/fonts/opentype/inter/Inter-Regular.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]):
        if os.path.exists(f): return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def grab(path, kind, t, W, H):
    if kind == "image": return cv2.cvtColor(cv2.imread(path), cv2.COLOR_BGR2RGB)
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, t):.4f}", "-i", path, "-frames:v", "1", "-vf", "scale=in_color_matrix=bt709:in_range=tv:out_range=full,format=rgb24", "-f", "rawvideo", "-"],
                       capture_output=True, check=True).stdout
    if len(b) < W * H * 3: return None
    return np.frombuffer(b[:W * H * 3], np.uint8).reshape(H, W, 3)


def view(img, s, W, H, u):
    x, y, w, h = rect_at(s, W, H, u, EASE); k = OW / w
    M = np.array([[k, 0, -x * k], [0, OH / h, -y * OH / h]], np.float64)
    return cv2.warpAffine(img, M, (OW, OH), flags=cv2.INTER_AREA if k < 0.75 else cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT)


def luma(rgb): return rgb[..., 0] * 0.2126 + rgb[..., 1] * 0.7152 + rgb[..., 2] * 0.0722


def frame_stats(rgb):
    y = luma(cv2.resize(rgb, (270, 480), interpolation=cv2.INTER_AREA).astype(np.float32))
    cells = y.reshape(10, 48, 6, 45).transpose(0, 2, 1, 3).reshape(60, -1)
    return {"mean": float(y.mean()), "black": float((y < G["black_level"]).mean()), "flat": float((cells.std(axis=1) < G["flat_cell_std"]).mean())}


_ocr = None
def text_boxes(rgb):
    """text found in a frame: (text, score, x_min, x_max)"""
    global _ocr
    if _ocr is None:
        from rapidocr_onnxruntime import RapidOCR
        _ocr = RapidOCR()
    res, _ = _ocr(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
    return [(r[1], round(float(r[2]), 2), min(p[0] for p in r[0]), max(p[0] for p in r[0])) for r in (res or []) if float(r[2]) >= G["ocr_score"] and sum(c.isalnum() for c in r[1]) >= 2]


def text_in(rgb):
    return [(t, sc) for t, sc, _, _ in text_boxes(rgb)]


def span_scan(path, t0, dur):
    """mean brightness per frame and the largest frame-to-frame jump over the span (whole frame, small)"""
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t0:.4f}", "-i", path, "-t", f"{dur:.4f}", "-vf", f"fps={FPS},scale=192:108,format=gray", "-f", "rawvideo", "-"],
                       capture_output=True, check=True).stdout
    f = np.frombuffer(b, np.uint8).reshape(-1, 108, 192).astype(np.float32)
    if len(f) < 2: return [], 0.0, 0
    d = np.abs(np.diff(f, axis=0)).mean(axis=(1, 2)); med = float(np.median(d))
    jumps = [(i + 1) / FPS for i, v in enumerate(d) if v > G["cut_diff"] and v > 4 * max(med, 1.0)]
    return f.mean(axis=(1, 2)).tolist(), float(d.max()), jumps


def ident(src):
    return src["kind"] + ":" + str(src.get("id") or src.get("nasa_id") or src.get("url")) + (":" + src["file"] if src.get("file") else "")


def overlaps(a, b): return a[0] < b[1] and b[0] < a[1]


def main():
    plan = load_plan(sys.argv[1]); out, footage = sys.argv[2], sys.argv[3]
    res = json.load(open(resolved_path(out))); lock = json.load(open(os.path.join(footage, "sources.lock.json")))
    take = res["take"]; legs = take["legs"]; N = res["cuts"][-1]; total = N / FPS
    fails, warns = [], []
    # ---------- each leg: its plate, window and source span
    from common import camera, window
    rows = []
    for k, g in enumerate(legs):
        src = plan["sources"][g["source"]]; e = lock[g["source"]]; path, t_in, meta = local(lock, g["source"], g["id"], float(g.get("in", 0.0)))
        W, H = meta["width"], meta["height"]; cam = camera(g["keys"]); speed = float(g.get("speed", 1.0)); used = (g["t1"] - g["t0"]) * speed; back_span = None
        if g.get("time"):                                                      # a speed ramp: the source span the time keys cover
            import take as TK_; st = TK_.src_times(g); used = abs(st[-1] - st[0]); speed = max(1.0, used / max(1e-6, g["t1"] - g["t0"]))
            back_span = (min(st), max(st)) if st[-1] < st[0] else None          # backwards (a rise): the span is [last, first]
            if back_span: t_in = t_in - used
        r = {"id": g["id"], "source": g["source"], "credit": src.get("credit"), "kind": e["kind"], "size": f"{W}x{H}", "t0": g["t0"], "t1": g["t1"],
             "in": float(g.get("in", 0.0)), "out_used": round(float(g.get("in", 0.0)) + used, 3), "job": g.get("job", ""), "fails": [], "warns": []}
        if g.get("time") and back_span: r["in"], r["out_used"] = round(back_span[0], 3), round(back_span[1], 3)
        if not g.get("job"): r["warns"].append("no job sentence (\"This leg shows ... so the viewer understands ...\")")
        scale = 0.0; oob = False
        for i in range(int(round((g["t1"] - g["t0"]) * FPS)) + 1):
            c = cam(g["t0"] + i / FPS); x, y, w, h = window(c, W, H); scale = max(scale, OH / h)
            oob |= x < -0.5 or y < -0.5 or x + w > W + 0.5 or y + h > H + 0.5
        r["scale"] = round(scale, 3)
        if scale > G.get("max_scale", T["picture"]["max_scale"]) + 1e-3: r["fails"].append(f"enlarged {scale:.2f}x (source {W}x{H}; the window must stay at least {OH} source pixels tall)")
        if oob: r["fails"].append("the window leaves the plate")
        if src["kind"] == "made" and os.path.exists(e["file"] + ".scale.txt"):
            sc = [float(x) for x in open(e["file"] + ".scale.txt").read().split()]; worst = max(sc) * scale * H / OH if sc else 0      # the plate's own imagery scale, times the window's zoom into the plate
            r["imagery_scale"] = round(worst, 2)
            if os.path.exists(e["file"] + ".outside.txt"):                    # a hard fail: imagery drawn from outside what was fetched
                oo = [float(x) for x in open(e["file"] + ".outside.txt").read().split()]
                if oo and max(oo) > 0: r["fails"].append(f"{max(oo) * 100:.2f}% of a frame drawn from outside the fetched imagery (frame {int(np.argmax(oo))} of the plate): a tile or extent is missing")
            elif src["kind"] == "made" and src.get("recipe") == "dataplate":
                r["fails"].append("the made plate has no outside-imagery record (built by an older recipe): rebuild it")
            if os.path.exists(e["file"] + ".fallback.txt"):
                fb = [float(x) for x in open(e["file"] + ".fallback.txt").read().split()]
                if fb and max(fb) > 0.02: r["warns"].append(f"up to {max(fb) * 100:.0f}% of a frame from coarser imagery where HLS has no data (open ocean beyond the coast; enlarged there, deep water has little detail)")
            if worst > 1.0 + 1e-3: r["fails"].append(f"the made plate's imagery is enlarged {worst:.2f}x at its closest (no sharp imagery at that scale: say so, don't blur it)")
        if e["kind"] == "image":
            if not src.get("made"): r["fails"].append("a still photo as a plate (stills only for made pictures, with a move)")
        else:
            if speed < 0:                                                       # played backwards: the span ends at `in`
                used = abs(used); r["out_used"] = r["in"]; r["in"] = round(r["in"] - used, 3); t_in = t_in - used; speed = abs(speed)
            if speed < 1.0 and e["fps"] < FPS / speed - 0.5: r["fails"].append(f"speed {speed} needs {FPS / speed:.0f} fps footage; the source is {e['fps']}")
            avail = min(float(g.get("out", 1e9)), e["duration"] or 1e9)
            if r["out_used"] > avail + 1e-3: r["fails"].append(f"needs {used:.2f} s of source from {r['in']:.2f} s; only {avail - r['in']:.2f} s before out/end")
            if src["kind"] != "made":
                _, _, jumps = span_scan(path, t_in, used)
                if jumps: r["fails"].append(f"the source cuts inside the span at +{', +'.join(f'{j:.2f}' for j in jumps)} s")
        if k:                                                                  # the join: a dissolve inside a camera move
            d = g["dissolve"]; tm = g["t0"] + d / 2; ca, cb = camera(legs[k - 1]["keys"]), cam
            def speed_of(cf):
                a_, b_ = cf(tm - 0.2), cf(tm + 0.2); return abs(math.log(b_["h"] / a_["h"])) / 0.4 + math.hypot(b_["cx"] - a_["cx"], b_["cy"] - a_["cy"]) / 0.4
            if d < 0.75: r["fails"].append(f"dissolve {d:.2f} s (at least 0.75 s)")
            moving = [speed_of(ca) >= 0.02 or legs[k - 1].get("plate_moves"), speed_of(cb) >= 0.02 or g.get("plate_moves")]
            if not all(moving): r["fails"].append(f"the dissolve into {g['id']} at {g['t0']:.2f} s is not inside a camera move (both cameras must be moving)")
        rows.append(r)
    # ---------- the take itself, every frame, after the grade
    import take as TK
    # 1) render the take (take.py) to OUT/clips/take.mp4, exactly as the video will use it
    dst = os.path.join(out, "clips", "take.mp4"); os.makedirs(os.path.dirname(dst), exist_ok=True)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OW}x{OH}", "-r", str(FPS), "-i", "-",
                            "-vf", "scale=in_range=full:out_color_matrix=bt709:out_range=tv:flags=bicubic+accurate_rnd+full_chroma_int,format=yuv420p",
                            "-c:v", "libx264", "-crf", str(T["picture"]["shot_crf"]), "-preset", "medium", "-g", str(N), "-x264-params", "scenecut=0",
                            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", dst + ".part.mp4"], stdin=subprocess.PIPE)
    TK.render(out, footage, frames_cb=lambda i, o: enc.stdin.write(np.ascontiguousarray(o).tobytes()))
    enc.stdin.close(); enc.wait(); os.replace(dst + ".part.mp4", dst)
    # 2) measure it through make_video.py's own picture chain (the grade, grain included, and the same conversions), decoded as
    #    postgate.py decodes the finished video: the two gates see the same pixels
    mv = T["make_video"]; chain = T["picture"]["grade"] + (f",scale=out_color_matrix=bt709:out_range=tv:flags={mv.get('sws', 'bicubic')},format=yuv420p" if mv.get("bt709") else "")
    g_ = subprocess.Popen(["ffmpeg", "-v", "error", "-i", dst, "-vf", chain + ",scale=in_color_matrix=bt709:in_range=tv:out_range=full:flags=area,format=rgb24", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    stats, sigs, thumbs, texts = [], [], {}, []
    gr = take.get("graphic"); every = int(round(1.5 * FPS)); ocr_every = int(round(G["ocr_every"] * FPS))
    size = OW * OH * 3; i = 0
    while True:
        b = g_.stdout.read(size)
        if len(b) < size: break
        f = np.frombuffer(b, np.uint8).reshape(OH, OW, 3); y = luma(f.astype(np.float32))
        cells = y.reshape(10, 192, 6, 180).transpose(0, 2, 1, 3).reshape(60, -1)
        stats.append((float((y < G["black_level"]).mean()), float((cells.std(axis=1) < G["flat_cell_std"]).mean()), float(y.mean())))
        sm = cv2.GaussianBlur(cv2.resize(y, (54, 96), interpolation=cv2.INTER_AREA), (0, 0), 1.2); sigs.append(((sm - sm.mean()) / (sm.std() + 1e-6), cv2.resize(y, (108, 192), interpolation=cv2.INTER_AREA)))
        if i % every == 0 or i == N - 1: thumbs[i] = f.copy()
        if i % ocr_every == 0 and not (gr and gr["t0"] - 0.1 <= i / FPS <= gr["t1"] + 0.1):
            for t in text_in(f):
                if t not in texts: texts.append(t)
        i += 1
    g_.wait()
    bl = np.array([x[0] for x in stats]); fl = np.array([x[1] for x in stats]); mn = np.array([x[2] for x in stats])
    accept = {}
    for g in legs: accept.update(g.get("accept") or {})
    def leg_at(i): return next((g["id"] for g in reversed(legs) if g["t0"] <= i / FPS), legs[0]["id"])
    kb = int(bl.argmax()); msg = f"{bl[kb] * 100:.0f}% of a frame black after the grade, at {kb / FPS:.2f} s (leg {leg_at(kb)}; limit {G['black_fail'] * 100:.0f}% less a {G['pre_margin'] * 100:.0f}-point margin)"
    if bl[kb] > G["black_fail"] - G["pre_margin"]: (warns.append(f"OWNER DECISION NEEDED ({accept['black']}): {msg}") if "black" in accept else fails.append(msg))
    elif bl[kb] > G["black_warn"]: warns.append(f"up to {bl[kb] * 100:.1f}% black at {kb / FPS:.2f} s")
    kf = int(fl.argmax())
    if fl[kf] > G["flat_fail"]:
        msg_f = f"{fl[kf] * 100:.0f}% of a frame flat at {kf / FPS:.2f} s"
        (warns.append(f"OWNER DECISION NEEDED ({accept['flat']}): {msg_f}") if "flat" in accept else fails.append(msg_f))
    elif fl[kf] > G["flat_warn"]: warns.append(f"{fl[kf] * 100:.0f}% flat at {kf / FPS:.2f} s")
    km = int(mn.argmin())
    if mn[km] < G["dark_frame_mean"]: fails.append(f"a dark frame at {km / FPS:.2f} s (mean {mn[km]:.0f} of 255)")
    if mn[0] < G["first_frame_mean"]: fails.append(f"first frame too dark to open on (mean {mn[0]:.0f})")
    # no hard cut: consecutive frames keep their structure and brightness
    # inside a time-lapse (a leg's time keys running the source over 3x), shadows sweep between frames by design: there a cut is a
    # change of the whole picture (structure under 0.15) or a jump in brightness, not a shadow moving
    import take as TK2
    lapse = np.zeros(N, bool)
    for g in legs:
        if g.get("time"):
            st = TK2.src_times(g); i0 = int(round(g["t0"] * FPS))
            for k_ in range(1, len(st)):
                if 0 <= i0 + k_ < N and abs(st[k_] - st[k_ - 1]) * FPS > 3.0: lapse[i0 + k_] = True
    cuts = []
    for i in range(1, len(sigs)):
        sm = float((sigs[i][0] * sigs[i - 1][0]).mean()); dd = float(np.abs(sigs[i][1] - sigs[i - 1][1]).mean())
        lim = 0.15 if (i < N and lapse[i]) else G["struct_min"]
        if sm < lim or dd > G["cut_diff"]: cuts.append(f"{i / FPS:.2f} s (structure {sm:.2f}, change {dd:.0f})")
    if cuts: fails.append(f"a hard cut or jump in the picture at {', '.join(cuts[:4])}")
    # light continuity: each half second against the next
    h = int(FPS / 2); means = [float(mn[a:a + h].mean()) for a in range(0, len(mn) - h + 1, h)]
    for a, b in zip(means, means[1:]):
        if max(a, b) / max(min(a, b), 1.0) > G["light_match"]: warns.append(f"light changes x{max(a, b) / max(min(a, b), 1.0):.1f} within half a second"); break
    if texts and not any(g.get("allow_text") for g in legs): fails.append(f"text or logo in the picture: {texts[:4]}")
    # repeats: the goal's other plans, and what the owner has already seen
    gdir = os.path.dirname(os.path.abspath(sys.argv[1])); me = os.path.abspath(sys.argv[1]); others = []
    for f in sorted(glob.glob(os.path.join(gdir, "*.json"))):
        if os.path.abspath(f) == me or f.endswith("seen.json"): continue
        try: p2 = json.load(open(f))
        except Exception: continue
        if p2.get("format") != 3 or p2.get("goal") != plan.get("goal"): continue
        for g2 in p2["take"]["legs"]:
            if p2["sources"][g2["source"]]["kind"] != "made": others.append((p2["id"], ident(p2["sources"][g2["source"]]), (float(g2.get("in", 0)), float(g2.get("out", g2.get("in", 0) + 8)))))
    seen = json.load(open(os.path.join(gdir, "seen.json"))) if os.path.exists(os.path.join(gdir, "seen.json")) else []
    for r, g in zip(rows, legs):
        if plan["sources"][g["source"]]["kind"] == "made": continue
        me_id = ident(plan["sources"][g["source"]]); span = (r["in"], r["out_used"])
        for pid, oid, osp in others:
            if oid == me_id and overlaps(span, osp): r["fails"].append(f"same clip as {pid} ({osp[0]:.1f}-{osp[1]:.1f} s)")
        for sn in seen:
            if sn["source"] == me_id and (sn.get("all") or any(overlaps(span, tuple(x)) for x in sn.get("spans", []))): r["fails"].append(f"the owner has seen this clip ({sn.get('where', 'earlier reel')})")
    for r in rows: fails += [f"leg {r['id']}: {x}" for x in r["fails"]]; warns += [f"leg {r['id']}: {x}" for x in r["warns"]]
    summary = {"black_max": round(float(bl.max()), 4), "flat_max": round(float(fl.max()), 3), "mean_min": round(float(mn.min()), 1), "hard_cuts": len(cuts)}
    sheet(res, rows, thumbs, summary, os.path.join(out, "footage_sheet.png"), fails, warns)
    json.dump({"fails": fails, "warns": warns, "take": summary, "legs": rows, "black": bl.round(4).tolist()}, open(os.path.join(out, "pregate.json"), "w"), indent=1)
    for w in warns: print("[pregate] WARN", w)
    for f in fails: print("[pregate] FAIL", f)
    print(f"[pregate] {'PASS' if not fails else 'FAIL'}: {len(fails)} fails, {len(warns)} warnings; black max {bl.max() * 100:.1f}%, hard cuts {len(cuts)}; sheet {os.path.join(out, 'footage_sheet.png')}")
    sys.exit(1 if fails else 0)


def sheet(res, rows, thumbs, summary, path, fails, warns):
    """a frame every 1.5 s of the graded take, then each leg with its plate, scale and findings"""
    tw, th, pad = 135, 240, 14; ks = sorted(thumbs); per = 8; nrow = (len(ks) + per - 1) // per
    W = pad * 2 + per * (tw + 6); lines = 3 + sum(3 + len(r["fails"][:4]) + len(r["warns"][:3]) for r in rows) + min(len(fails) + len(warns), 30)
    H = 100 + nrow * (th + 30) + 22 * lines + 40
    im = Image.new("RGB", (W, H), (246, 245, 242)); d = ImageDraw.Draw(im); f1, f2, f3 = font(24, True), font(16), font(14)
    d.text((pad, 14), f"{res.get('title', res['id'])}  —  the take", font=f1, fill=(20, 20, 20))
    d.text((pad, 50), f"{res['id']} · {res['total']:.2f} s · one take, {len(rows)} legs · {'PASS' if not fails else str(len(fails)) + ' FAIL'} · black max {summary['black_max'] * 100:.1f}% · hard cuts {summary['hard_cuts']} · graded frames", font=f3, fill=(70, 70, 70))
    y = 80
    for j, k in enumerate(ks):
        x = pad + (j % per) * (tw + 6); yy = y + (j // per) * (th + 30)
        im.paste(Image.fromarray(thumbs[k]).resize((tw, th), Image.LANCZOS), (x, yy)); d.text((x, yy + th + 4), f"{k / FPS:.1f} s", font=f3, fill=(60, 60, 60))
    y += nrow * (th + 30) + 10
    for r in rows:
        d.text((pad, y), f"leg {r['id']} · {r['t0']:.2f}-{r['t1']:.2f} s · {r['source']} {r['in']:.2f}→{r['out_used']:.2f} s · {r['size']} · scale {r['scale']:.2f}x" + (f" · imagery {r['imagery_scale']:.2f}x" if 'imagery_scale' in r else ""), font=f2, fill=(20, 20, 20)); y += 22
        d.text((pad, y), ("Job: " + (r["job"] or "—"))[:150], font=f3, fill=(60, 60, 60)); y += 20
        d.text((pad, y), (r.get("credit") or "")[:150], font=f3, fill=(90, 90, 90)); y += 22
        for t in r["fails"][:4]: d.text((pad, y), ("FAIL " + t)[:160], font=f3, fill=(170, 20, 20)); y += 20
        for t in r["warns"][:3]: d.text((pad, y), ("warn " + t)[:160], font=f3, fill=(150, 100, 0)); y += 20
    for t in [x for x in fails if not x.startswith("leg ")] + [x for x in warns if not x.startswith("leg ")]:
        d.text((pad, y + 6), t[:170], font=f3, fill=(170, 20, 20) if t in fails else (150, 100, 0)); y += 20
    im.save(path, optimize=True)


def wrap(t, n):
    out, cur = [], ""
    for w in t.split():
        if len(cur) + len(w) + 1 > n: out.append(cur); cur = w
        else: cur = (cur + " " + w).strip()
    return out + ([cur] if cur else [])


if __name__ == "__main__":
    main()
