# Pre-render gates and the footage sheet: every mistake that can be caught before rendering is caught here.
# usage: python pregate.py PLAN.json OUT_DIR FOOTAGE_DIR
#   needs OUT_DIR/plan.resolved.json (voice.py) and FOOTAGE_DIR/sources.lock.json (fetch.py).
# Per shot, on the real source and the real window:
#   - resolution: the window never asks for more than template max_scale output pixels per source pixel (no enlargement), and stays inside the frame;
#   - length: the source span from "in" holds the shot's length (at its speed) before "out" and before the file ends;
#   - no cut inside the span (a frame-to-frame jump), no fade (brightness swinging by more than fade_ratio);
#   - no logos or burned-in text (text detection every ocr_every seconds and at the in and out points; "allow_text" with a reason waives it);
#   - no black or flat frames (pixels under black_level; 6x10 grid cells with no texture), measured on every frame of the span after
#     our recipes and the template's grade, as postgate.py measures the video; the first frame is bright and full;
#   - a still is used only for a made picture (a rendering), and only with a move;
#   - the light matches across each cut (mean brightness within light_match);
#   - no clip repeated in the goal's other plans, or already seen by the owner (plans/<goal>/seen.json).
# Writes OUT_DIR/footage_sheet.png (frames at each shot's in, middle and out points) and OUT_DIR/pregate.json. Exit 1 on any fail.
import json, os, sys, glob, subprocess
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


def graded_scan(s, path, meta, t0, rsrc):
    """every frame of the shot as the video will show it: the source span, our recipes, the 9:16 window and its move, then the
    template's grade (the same ffmpeg filter make_video.py applies, grain included). Black, flat and mean are measured per full
    1080x1920 frame exactly as postgate.py measures the finished video, so the two gates agree."""
    from shots import frames_from
    W, H = meta["width"], meta["height"]; n = int(s.get("frames") or round(s["dur"] * FPS)); speed = float(s.get("speed", 1.0))
    g = subprocess.Popen(["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OW}x{OH}", "-r", str(FPS), "-i", "-",
                          "-vf", T["picture"]["grade"] + ",format=rgb24", "-f", "rawvideo", "-"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    import threading
    out = []
    def reader():
        size = OW * OH * 3
        while True:
            b = g.stdout.read(size)
            if len(b) < size: break
            f = np.frombuffer(b, np.uint8).reshape(OH, OW, 3).astype(np.float32)
            y = f[..., 0] * 0.2126 + f[..., 1] * 0.7152 + f[..., 2] * 0.0722
            cells = y.reshape(10, 192, 6, 180).transpose(0, 2, 1, 3).reshape(60, -1)
            out.append((float((y < G["black_level"]).mean()), float((cells.std(axis=1) < G["flat_cell_std"]).mean()), float(y.mean())))
    th = threading.Thread(target=reader); th.start()
    for i, fr in enumerate(frames_from(path, meta["kind"], t0, n, speed, meta["fps"])):
        for rc in rsrc: fr = rc.source(fr, i)
        u = i / max(1, n - 1); x, y, w, h = rect_at(s, W, H, u, EASE); k = OW / w
        M = np.array([[k, 0, -x * k], [0, OH / h, -y * OH / h]], np.float64)
        v = cv2.warpAffine(fr, M, (OW, OH), flags=cv2.INTER_LANCZOS4 if k > 0.75 else cv2.INTER_AREA, borderMode=cv2.BORDER_REFLECT)
        g.stdin.write(np.ascontiguousarray(v).tobytes())
    g.stdin.close(); th.join(); g.wait()
    return out


def ident(src):
    return src["kind"] + ":" + str(src.get("id") or src.get("nasa_id") or src.get("url")) + (":" + src["file"] if src.get("file") else "")


def overlaps(a, b): return a[0] < b[1] and b[0] < a[1]


def main():
    plan = load_plan(sys.argv[1]); out, footage = sys.argv[2], sys.argv[3]
    res = json.load(open(resolved_path(out))); lock = json.load(open(os.path.join(footage, "sources.lock.json")))
    vrep = json.load(open(os.path.join(out, "voice_report.json")))
    fails, warns, rows = list(vrep["fails"]), list(vrep["warns"]), []
    lines = {l["id"]: l for l in res["lines"]}
    byid = {s["id"]: s for s in plan["shots"]}
    for s in res["shots"]:                                                  # the plan's footage fields win (edited since voice.py ran); timing stays from voice.py
        s.update({k: v for k, v in byid[s["id"]].items() if k not in ("frames", "dur", "start", "clip", "from")})
    json.dump(res, open(resolved_path(out), "w"), indent=1)
    edges = []
    for k, s in enumerate(res["shots"]):
        src = plan["sources"][s["source"]]; e = lock[s["source"]]; W, H = e["width"], e["height"]; kind = e["kind"]
        speed = float(s.get("speed", 1.0)); used = s["dur"] * speed; t_in = float(s["in"]); t_out = t_in + used
        r = {"id": s["id"], "line": s["line"], "say": lines[s["line"]]["say"].replace("|", ""), "job": s.get("job", ""), "source": s["source"], "credit": src.get("credit"),
             "size": f"{W}x{H}", "kind": kind, "in": t_in, "out_used": round(t_out, 3), "dur": s["dur"], "fails": [], "warns": []}
        sc = max_scale(s, W, H, OH); r["scale"] = round(sc, 3)
        if sc > G.get("max_scale", T["picture"]["max_scale"]) + 1e-3: r["fails"].append(f"enlarged {sc:.2f}x (source {W}x{H}; the window must be at least {OH} source pixels tall)")
        if not in_bounds(s, W, H): r["fails"].append("window leaves the frame")
        if not s.get("job"): r["warns"].append("no job sentence (\"This shot shows ... so the viewer understands ...\")")
        if kind == "image":
            if not src.get("made"): r["fails"].append("a still photo held as a shot (rule: always moving; stills only for made pictures, with a move)")
            if not s.get("to"): r["fails"].append("a still with no move")
        else:
            if speed != 1.0 and e["fps"] < FPS / speed - 0.5: r["fails"].append(f"speed {speed} needs {FPS / speed:.0f} fps footage; source is {e['fps']}")
            avail = min(float(s.get("out", 1e9)), (e["duration"] or 1e9))
            if t_out > avail + 1e-3: r["fails"].append(f"needs {used:.2f} s of source from {t_in:.2f} s; only {avail - t_in:.2f} s before out/end ({avail:.2f} s)")
        path, t0, meta = local(lock, s["source"], s["id"], t_in)
        W, H = meta["width"], meta["height"]
        if kind != "image":
            means, dmax, jumps = span_scan(path, t0, used)
            if jumps: r["fails"].append(f"cut inside the span at +{', +'.join(f'{j:.2f}' for j in jumps)} s")
            if means and max(means) / max(min(means), 1.0) > G["fade_ratio"]: r["warns"].append(f"brightness swings {min(means):.0f}-{max(means):.0f} inside the shot (fade?)")
        # frames: in, middle, out, and every ocr_every seconds for text
        us = sorted(set([0.0, 0.5, 1.0] + [min(1.0, i * G["sim_every"] / max(s["dur"], 1e-3)) for i in range(1, int(s["dur"] / G["sim_every"]) + 1)]))
        ocr_at = {0.0, 0.5, 1.0} | {u for u in us if abs((u * s["dur"] / G["ocr_every"]) - round(u * s["dur"] / G["ocr_every"])) < 1e-6}
        thumbs, texts, stats, views = {}, [], [], []
        s["_graphics"] = plan.get("graphics", {})
        rsrc, _ = recipes.prepare(s, path, meta, footage, t0, source_only=True)   # our own changes to the plate are measured too (graphics are not: they are ours by design)
        if s.get("recipes"): r["recipes"] = [x["kind"] + (":" + x["type"] if x.get("type") else "") for x in s["recipes"]]
        for u in us:
            img = grab(path, kind, t0 + u * used - (1.0 / FPS if u == 1.0 and kind != "image" else 0), W, H)
            if img is None: r["fails"].append(f"no frame at +{u * used:.2f} s"); continue
            for rc in rsrc: img = rc.source(img, int(u * s["dur"] * FPS))
            v = view(img, s, W, H, u); st = frame_stats(v); stats.append(st)
            if u in (0.0, 0.5, 1.0): thumbs[u] = v
            views.append((u, v))
            for t in (text_in(v) if u in ocr_at else []):
                if t not in texts: texts.append(t)
        if kind != "image" and len(views) > 1:                             # the picture itself changes (a dissolve, a switch to an overlay): structure similarity of samples half a second apart
            def sig(v):
                g = cv2.GaussianBlur(cv2.cvtColor(cv2.resize(v, (54, 96), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY).astype(np.float32), (0, 0), 1.5); return (g - g.mean()) / (g.std() + 1e-6)
            sims = [(ua, ub, float((sig(va) * sig(vb)).mean())) for (ua, va), (ub, vb) in zip(views, views[1:])]
            r["sim_min"] = round(min(x[2] for x in sims), 2)
            for ua, ub, sm in sims:
                if sm < G["struct_min"]: r["fails"].append(f"the picture changes between +{ua * used:.1f} and +{ub * used:.1f} s (structure match {sm:.2f}): a dissolve, cut or overlay"); break
        if texts and not s.get("allow_text"): r["fails"].append(f"text or logo in frame: {texts[:4]}")
        elif texts: r["warns"].append(f"text allowed ({s['allow_text']}): {texts[:3]}")
        gs = graded_scan(s, path, meta, t0, rsrc)                          # every frame, after the grade (what postgate will see)
        if gs:
            stats = [{"black": b, "flat": f, "mean": m} for b, f, m in gs]
            kb = int(np.argmax([x["black"] for x in stats])); r["black_at"] = round(kb / FPS, 2)
        if stats:
            bl, fl, mn = max(x["black"] for x in stats), max(x["flat"] for x in stats), min(x["mean"] for x in stats)
            r.update({"black": round(bl, 3), "flat": round(fl, 3), "mean_min": round(mn, 1)})
            if bl > G["black_fail"] - G["pre_margin"]: r["fails"].append(f"{bl * 100:.0f}% of the frame black after the grade, at +{r.get('black_at', 0):.2f} s (limit {G['black_fail'] * 100:.0f}%, less a {G['pre_margin'] * 100:.0f}-point margin)")
            elif bl > G["black_warn"]: r["warns"].append(f"{bl * 100:.1f}% black (space sky? limit {G['black_warn'] * 100:.0f}% elsewhere)")
            if fl > G["flat_fail"]: r["fails"].append(f"{fl * 100:.0f}% of the frame flat (limit {G['flat_fail'] * 100:.0f}%)")
            elif fl > G["flat_warn"]: r["warns"].append(f"{fl * 100:.0f}% flat (draft limit {G['flat_warn'] * 100:.0f}%)")
            if mn < G["dark_frame_mean"]: r["fails"].append(f"a dark frame (mean {mn:.0f} of 255)")
            if k == 0 and stats[0]["mean"] < G["first_frame_mean"]: r["fails"].append(f"first frame too dark to open on (mean {stats[0]['mean']:.0f})")
        if 0.0 in thumbs and 1.0 in thumbs: edges.append((luma(thumbs[0.0].astype(np.float32)).mean(), luma(thumbs[1.0].astype(np.float32)).mean()))
        else: edges.append((None, None))
        r["thumbs"] = thumbs; rows.append(r)
    for k in range(len(rows) - 1):
        a, b = edges[k][1], edges[k + 1][0]
        if a and b and max(a, b) / max(min(a, b), 1.0) > G["light_match"]:
            rows[k + 1]["warns"].append(f"light jumps x{max(a, b) / max(min(a, b), 1.0):.1f} across the cut from {rows[k]['id']} (rule: within x{G['light_match']})")
    # repeats: the goal's other plans, and what the owner has already seen
    gdir = os.path.dirname(os.path.abspath(sys.argv[1])); me = os.path.abspath(sys.argv[1])
    others = []
    for f in sorted(glob.glob(os.path.join(gdir, "*.json"))):
        if os.path.abspath(f) == me or f.endswith("seen.json"): continue
        try: p2 = json.load(open(f))
        except Exception: continue
        if p2.get("format") != 2 or p2.get("goal") != plan.get("goal"): continue
        for s2 in p2["shots"]: others.append((p2["id"], ident(p2["sources"][s2["source"]]), (float(s2["in"]), float(s2.get("out", s2["in"] + 4)))))
    seen = json.load(open(os.path.join(gdir, "seen.json"))) if os.path.exists(os.path.join(gdir, "seen.json")) else []
    for r, s in zip(rows, res["shots"]):
        me_id = ident(plan["sources"][s["source"]]); span = (r["in"], r["out_used"])
        for pid, oid, osp in others:
            if oid == me_id and (r["kind"] == "image" or overlaps(span, osp)): r["fails"].append(f"same clip as {pid} ({osp[0]:.1f}-{osp[1]:.1f} s)")
        for sn in seen:
            if sn["source"] == me_id and (sn.get("all") or any(overlaps(span, tuple(x)) for x in sn.get("spans", []))): r["fails"].append(f"the owner has seen this clip ({sn.get('where', 'earlier reel')})")
    for r, s in zip(rows, res["shots"]):                                    # "accept": {"black": "reason"}: a named gate the owner must rule on is shown, not hidden
        for key, why in (s.get("accept") or {}).items():
            keep = [x for x in r["fails"] if key not in x]; moved = [x for x in r["fails"] if key in x]
            r["fails"] = keep; r["warns"] += [f"OWNER DECISION NEEDED ({why}): {x}" for x in moved]
    for r in rows:
        fails += [f"shot {r['id']}: {x}" for x in r["fails"]]; warns += [f"shot {r['id']}: {x}" for x in r["warns"]]
    sheet(res, rows, os.path.join(out, "footage_sheet.png"), fails, warns)
    json.dump({"fails": fails, "warns": warns, "shots": [{k: v for k, v in r.items() if k != "thumbs"} for r in rows]}, open(os.path.join(out, "pregate.json"), "w"), indent=1)
    for w in warns: print("[pregate] WARN", w)
    for f in fails: print("[pregate] FAIL", f)
    print(f"[pregate] {'PASS' if not fails else 'FAIL'}: {len(fails)} fails, {len(warns)} warnings; sheet {os.path.join(out, 'footage_sheet.png')}")
    sys.exit(1 if fails else 0)


def sheet(res, rows, path, fails, warns):
    tw, th = 162, 288; pad = 14; txt_w = 760; rh = th + 2 * pad
    W = pad + 3 * (tw + 6) + pad + txt_w; H = 120 + rh * len(rows) + 40 + 22 * min(len(fails) + len(warns), 30)
    im = Image.new("RGB", (W, H), (246, 245, 242)); d = ImageDraw.Draw(im); f1, f2, f3 = font(26, True), font(17), font(15)
    d.text((pad, 16), f"{res.get('title', res['id'])}  —  footage sheet", font=f1, fill=(20, 20, 20))
    d.text((pad, 54), f"{res['id']} · {res['total']:.2f} s · {len(rows)} shots · {'PASS' if not fails else str(len(fails)) + ' FAIL'} · {len(warns)} warnings · frames are the real 1080x1920 window at the in, middle and out points",
           font=f3, fill=(70, 70, 70))
    y = 100
    for r in rows:
        bad = bool(r["fails"]); d.rectangle([0, y, W, y + rh - 2], fill=(255, 236, 232) if bad else (255, 255, 255))
        for j, u in enumerate((0.0, 0.5, 1.0)):
            if u in r["thumbs"]: im.paste(Image.fromarray(r["thumbs"][u]).resize((tw, th), Image.LANCZOS), (pad + j * (tw + 6), y + pad))
        x0 = pad + 3 * (tw + 6) + pad; yy = y + pad
        d.text((x0, yy), f"{r['id']}  ·  line {r['line']}  ·  {r['dur']:.2f} s  ·  scale {r['scale']:.2f}x  ·  {r['size']} {r['kind']}", font=f2, fill=(20, 20, 20)); yy += 26
        for t in wrap(f"“{r['say'].strip()}”", 78): d.text((x0, yy), t, font=f2, fill=(30, 30, 90)); yy += 22
        for t in wrap("Job: " + (r["job"] or "—"), 90): d.text((x0, yy), t, font=f3, fill=(60, 60, 60)); yy += 19
        d.text((x0, yy), f"{r['source']} · {r['in']:.2f} → {r['out_used']:.2f} s · {r.get('credit') or ''}"[:110], font=f3, fill=(60, 60, 60)); yy += 19
        d.text((x0, yy), f"black {r.get('black', 0) * 100:.1f}% · flat {r.get('flat', 0) * 100:.0f}% · darkest mean {r.get('mean_min', 0):.0f}", font=f3, fill=(60, 60, 60)); yy += 21
        for t in r["fails"][:4]:
            for q in wrap("FAIL " + t, 92): d.text((x0, yy), q, font=f3, fill=(170, 20, 20)); yy += 18
        for t in r["warns"][:3]:
            for q in wrap("warn " + t, 92): d.text((x0, yy), q, font=f3, fill=(150, 100, 0)); yy += 18
        y += rh
    for t in [x for x in fails if not x.startswith("shot ")] + [x for x in warns if not x.startswith("shot ")]:
        d.text((pad, y + 10), t[:170], font=f3, fill=(170, 20, 20) if t in fails else (150, 100, 0)); y += 22
    im.save(path, optimize=True)


def wrap(t, n):
    out, cur = [], ""
    for w in t.split():
        if len(cur) + len(w) + 1 > n: out.append(cur); cur = w
        else: cur = (cur + " " + w).strip()
    return out + ([cur] if cur else [])


if __name__ == "__main__":
    main()
