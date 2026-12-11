# Post-render gate: checks the finished file and writes a one-page contact sheet.
# usage: python postgate.py VIDEO.mp4 OUT_DIR [--goal-dir DIR]
#   OUT_DIR holds plan.resolved.json; the subtitles make_video.py burned in are read from <VIDEO>_work/subs.ass.
#   --goal-dir: a folder with the goal's other videos' postgate.json files (any depth), for the repeat check.
# Checks: length; loudness and true peak; black or flat areas in any frame; frame-to-frame flashes; light jumps at cuts;
# subtitles (on screen long enough, never two at once, readable rate, fit on one line, inside the video); repeated pictures
# across the goal's videos (a 64-bit difference hash of each shot's middle frame).
# Writes OUT_DIR/contact_sheet.png and OUT_DIR/postgate.json. Exit 1 on any fail.
import json, os, re, sys, glob, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw
from common import load_template, resolved_path, probe
from pregate import font, wrap

T = load_template(); G = T["gates"]; FPS = T["fps"]; SW, SH = 270, 480


def loudness(path):
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = [(float(a), float(b)) for a, b in re.findall(r"t:\s*([\d.]+)\s+TARGET:.*?M:\s*(-?[\d.]+|-inf)", e) if b != "-inf"]
    tail = e[e.rfind("Summary:"):]
    I = float(re.search(r"I:\s*(-?[\d.]+) LUFS", tail).group(1)); tp = re.search(r"Peak:\s*(-?[\d.]+|-inf) dBFS", tail)
    lra = re.search(r"LRA:\s*(-?[\d.]+) LU", tail)
    return I, float(tp.group(1)) if tp and tp.group(1) != "-inf" else -99.0, float(lra.group(1)) if lra else 0.0, m


def frames(path):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={SW}:{SH}:in_color_matrix=bt709:in_range=tv:out_range=full:flags=area,format=rgb24", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(SW * SH * 3)
        if len(b) < SW * SH * 3: break
        yield np.frombuffer(b, np.uint8).reshape(SH, SW, 3)
    p.kill(); p.wait()


def dhash(rgb):
    g = cv2.resize(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY), (9, 8), interpolation=cv2.INTER_AREA).astype(int)
    return int("".join("1" if v else "0" for v in (g[:, 1:] > g[:, :-1]).flatten()), 2)


def subs_from(ass):
    out = []
    for ln in open(ass):
        if ln.startswith("Dialogue: 1,"):
            _, a, b, *_rest = ln.split(",", 9)
            text = ln.split(",", 9)[9].strip()
            ts = lambda x: int(x.split(":")[0]) * 3600 + int(x.split(":")[1]) * 60 + float(x.split(":")[2])
            out.append((ts(a), ts(b), re.sub(r"\{[^}]*\}", "", text)))
    return out


def main():
    video, out = sys.argv[1], sys.argv[2]; gdir = sys.argv[sys.argv.index("--goal-dir") + 1] if "--goal-dir" in sys.argv else None
    res = json.load(open(resolved_path(out))); fails, warns = [], []
    pr = probe(video); total = pr["duration"]; lo, hi = T["timing"]["length"]
    if not lo <= total <= hi: fails.append(f"length {total:.2f} s (rule {lo}-{hi} s)")
    if (pr["width"], pr["height"]) != tuple(T["size"]): fails.append(f"size {pr['width']}x{pr['height']}")
    I, tp, lra, mom = loudness(video)
    if not G["lufs"][0] <= I <= G["lufs"][1]: fails.append(f"loudness {I:.1f} LUFS (target {G['lufs'][0]} to {G['lufs'][1]})")
    if tp > G["true_peak"]: fails.append(f"true peak {tp:.1f} dBTP (limit {G['true_peak']})")
    cuts = [c / FPS for c in res["cuts"][:-1]]; cut_frames = set(res["cuts"][:-1])
    mids = {int((a + b) / 2) for a, b in zip([0] + res["cuts"][:-1], res["cuts"])}
    means, blacks, flats, thumbs, firsts, lasts = [], [], [], {}, {}, {}
    struct_jumps = []; prev_sig = None                                     # one take: no hard cut anywhere (owner, Dec 10)
    for i, f in enumerate(frames(video)):
        y = f[..., 0] * 0.2126 + f[..., 1] * 0.7152 + f[..., 2] * 0.0722
        cells = y.reshape(10, 48, 6, 45).transpose(0, 2, 1, 3).reshape(60, -1)
        sm = cv2.GaussianBlur(cv2.resize(y, (54, 96), interpolation=cv2.INTER_AREA), (0, 0), 1.2); sig = ((sm - sm.mean()) / (sm.std() + 1e-6), cv2.resize(y, (108, 192), interpolation=cv2.INTER_AREA))
        if i: struct_jumps.append((i, float((sig[0] * prev_sig[0]).mean()), float(np.abs(sig[1] - prev_sig[1]).mean())))
        prev_sig = sig
        means.append(float(y.mean())); blacks.append(float((y < G["black_level"]).mean())); flats.append(float((cells.std(axis=1) < G["flat_cell_std"]).mean()))
        if i in mids: thumbs[i] = f.copy()
        if i in cut_frames: firsts[i] = float(y.mean())
        if i + 1 in cut_frames: lasts[i + 1] = float(y.mean())
    means = np.array(means); n = len(means)
    owner = np.searchsorted(np.array(res["cuts"]), np.arange(len(blacks)), side="right")       # which shot each frame belongs to
    acc = [{k: v for g in res.get("take", {}).get("legs", []) for k, v in (g.get("accept") or {}).items()}] if "take" in res else [s.get("accept") or {} for s in res["shots"]]
    for key, series in (("black", blacks), ("flat", flats)):                # a shot the owner must rule on: reported, not failed
        lim = G[key + "_fail"]; hits = [i for i, v in enumerate(series) if v > lim and key in acc[min(owner[i], len(acc) - 1)]]
        if hits:
            warns.append(f"OWNER DECISION NEEDED ({acc[min(owner[hits[0]], len(acc) - 1)][key]}): up to {max(series[i] for i in hits) * 100:.0f}% {key} from {hits[0] / FPS:.2f} to {hits[-1] / FPS:.2f} s")
            for i in hits: series[i] = min(series[i], lim)
    bmax = max(blacks); fmax = max(flats)
    if bmax > G["black_fail"]: fails.append(f"{bmax * 100:.0f}% of a frame black at {int(np.argmax(blacks)) / FPS:.2f} s")
    elif bmax > G["black_warn"]: warns.append(f"up to {bmax * 100:.1f}% of a frame black (at {int(np.argmax(blacks)) / FPS:.2f} s)")
    if fmax > G["flat_fail"]: fails.append(f"{fmax * 100:.0f}% of a frame flat at {int(np.argmax(flats)) / FPS:.2f} s")
    elif fmax > G["flat_warn"]: warns.append(f"up to {fmax * 100:.0f}% of a frame flat (at {int(np.argmax(flats)) / FPS:.2f} s)")
    if means.min() < G["dark_frame_mean"]: fails.append(f"a dark frame (mean {means.min():.0f}) at {int(means.argmin()) / FPS:.2f} s")
    if means[0] < G["first_frame_mean"]: fails.append(f"first frame dark (mean {means[0]:.0f})")
    d = np.diff(means); flashes = []
    for i in range(1, n - 1):
        if i in cut_frames or i + 1 in cut_frames: continue
        if abs(d[i - 1]) > G["flash_delta"] or (means[i] - means[i - 1] > 15 and means[i] - means[i + 1] > 15): flashes.append(round(i / FPS, 2))
    if flashes: fails.append(f"frame-to-frame flash at {flashes[:6]} s")
    lapse = set()                                                          # time-lapse frames: shadows sweep by design (as pregate.py)
    if "take" in res:
        import take as TK2
        for g in res["take"]["legs"]:
            if g.get("time"):
                st = TK2.src_times(g); i0 = int(round(g["t0"] * FPS))
                lapse |= {i0 + k for k in range(1, len(st)) if abs(st[k] - st[k - 1]) * FPS > 3.0}
    hard = [f"{i / FPS:.2f} s" for i, sm, dd in struct_jumps if sm < (0.15 if i in lapse else G["struct_min"]) or dd > G["cut_diff"]]
    if hard and "take" in res: fails.append(f"a hard cut or jump in the picture at {', '.join(hard[:4])} (one continuous take)")
    jumps = []
    for c in sorted(cut_frames):
        if c in firsts and c in lasts:
            r = max(firsts[c], lasts[c]) / max(min(firsts[c], lasts[c]), 1.0); jumps.append(round(r, 2))
            if r > G["light_match"]: warns.append(f"light jumps x{r:.1f} at the cut at {c / FPS:.2f} s")
    # subtitles
    ass = os.path.splitext(video)[0] + "_work/subs.ass"; subs = subs_from(ass) if os.path.exists(ass) else []
    if not subs: fails.append("no subtitles found")
    fnt = font(T["make_video"]["subs"]["size"])
    try:
        from PIL import ImageFont
        fnt = ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf", T["make_video"]["subs"]["size"])
    except Exception: pass
    for k, (a, b, t) in enumerate(subs):
        if b - a < G["sub_min"] - 0.02: warns.append(f"subtitle '{t}' on screen {b - a:.2f} s (rule: at least {G['sub_min']} s)")
        if len(t) / max(b - a, 0.1) > G["sub_cps"]: warns.append(f"subtitle '{t}' at {len(t) / (b - a):.0f} characters a second")
        w = fnt.getlength(t)
        if w > G["sub_width"]: (fails if w > 2 * G["sub_width"] else warns).append(f"subtitle '{t}' is {w:.0f} px wide (one line holds {G['sub_width']})")
        if k and a < subs[k - 1][1] - 1e-3: fails.append(f"two subtitles at once at {a:.2f} s")
        if b > total + 1e-3: fails.append(f"subtitle '{t}' runs past the end")
    last_end = max(b for a, b, t in subs) if subs else 0
    # repeats across the goal
    hashes = {round(i / FPS, 2): dhash(f) for i, f in sorted(thumbs.items())}; rep = []
    if gdir:
        for pg in glob.glob(os.path.join(gdir, "**", "postgate.json"), recursive=True):
            if os.path.abspath(os.path.dirname(pg)) == os.path.abspath(out): continue
            o = json.load(open(pg))
            if o.get("goal") != res.get("goal") or o.get("id") == res.get("id"): continue
            for t1, h1 in hashes.items():
                for t2, h2 in o.get("hashes", {}).items():
                    if bin(h1 ^ int(h2)).count("1") <= G["repeat_hamming"]: rep.append(f"{t1:.1f} s looks like {o['id']} at {float(t2):.1f} s")
    if rep: fails.append("repeated picture: " + "; ".join(rep[:4]))
    result = {"id": res["id"], "goal": res.get("goal"), "length": round(total, 2), "lufs": I, "true_peak": tp, "lra": lra, "black_max": round(bmax, 4), "flat_max": round(fmax, 3),
              "mean_min": round(float(means.min()), 1), "flashes": flashes, "cut_light_ratios": jumps, "subs": [[round(a, 2), round(b, 2), t] for a, b, t in subs],
              "hashes": {str(k): str(v) for k, v in hashes.items()}, "fails": fails, "warns": warns}
    json.dump(result, open(os.path.join(out, "postgate.json"), "w"), indent=1)
    contact(res, result, thumbs, means, blacks, flats, mom, cuts, subs, os.path.join(out, "contact_sheet.png"))
    for w in warns: print("[postgate] WARN", w)
    for f in fails: print("[postgate] FAIL", f)
    print(f"[postgate] {'PASS' if not fails else 'FAIL'}: {total:.2f} s, {I:.1f} LUFS, peak {tp:.1f} dBTP, black max {bmax * 100:.1f}%, flat max {fmax * 100:.0f}%, flashes {len(flashes)}")
    sys.exit(1 if fails else 0)


def contact(res, r, thumbs, means, blacks, flats, mom, cuts, subs, path):
    n = len(thumbs); tw, th = 180, 320; pad = 20; W = max(pad * 2 + n * (tw + 8), 1500); gx0, gw = pad + 150, W - 2 * pad - 150
    H = 150 + th + 50 + 3 * 110 + 60 + 22 * min(len(r["fails"]) + len(r["warns"]), 16) + 40
    im = Image.new("RGB", (W, H), (246, 245, 242)); d = ImageDraw.Draw(im); f1, f2, f3 = font(30, True), font(18), font(15)
    ok = not r["fails"]
    d.text((pad, 18), f"{res.get('title', res['id'])}", font=f1, fill=(20, 20, 20))
    d.text((pad, 60), f"{res['id']} · {r['length']:.2f} s · {r['lufs']:.1f} LUFS · true peak {r['true_peak']:.1f} dBTP · black max {r['black_max'] * 100:.1f}% · flat max {r['flat_max'] * 100:.0f}% · flashes {len(r['flashes'])}",
           font=f2, fill=(50, 50, 50))
    d.rectangle([pad, 92, pad + 170, 126], fill=(40, 130, 70) if ok else (190, 40, 30)); d.text((pad + 12, 97), "GATES PASS" if ok else f"{len(r['fails'])} FAIL", font=font(20, True), fill=(255, 255, 255))
    d.text((pad + 190, 100), f"{len(r['warns'])} warnings · cuts at " + ", ".join(f"{c:.1f}" for c in cuts) + " s", font=f3, fill=(70, 70, 70))
    x = pad
    for i, f in sorted(thumbs.items()):
        im.paste(Image.fromarray(f).resize((tw, th), Image.LANCZOS), (x, 145)); d.text((x, 145 + th + 4), f"{i / FPS:.1f} s", font=f3, fill=(60, 60, 60)); x += tw + 8
    y = 145 + th + 40; total = r["length"]
    def graph(label, series, lo, hi, unit, ticks):
        nonlocal y
        d.text((pad, y + 30), label, font=f3, fill=(40, 40, 40)); d.rectangle([gx0, y, gx0 + gw, y + 90], outline=(200, 200, 200), fill=(255, 255, 255))
        for c in cuts: X = gx0 + gw * c / total; d.line([X, y, X, y + 90], fill=(225, 225, 225))
        for tv in ticks: Y = y + 90 - 90 * (tv - lo) / (hi - lo); d.line([gx0, Y, gx0 + gw, Y], fill=(240, 220, 200)); d.text((gx0 + 4, Y - 14), f"{tv:g}{unit}", font=font(12), fill=(120, 120, 120))
        for vals, color in series:
            pts = [(gx0 + gw * t / total, y + 90 - 90 * (min(max(v, lo), hi) - lo) / (hi - lo)) for t, v in vals]
            if len(pts) > 1: d.line(pts, fill=color, width=2)
        y += 110
    graph("brightness (mean)", [([(i / FPS, v) for i, v in enumerate(means)], (30, 30, 30))], 0, 255, "", [G["dark_frame_mean"], 128])
    graph("black (grey) / flat (blue), % of frame", [([(i / FPS, v * 100) for i, v in enumerate(blacks)], (90, 90, 90)), ([(i / FPS, v * 100) for i, v in enumerate(flats)], (60, 110, 200))], 0, 50, "%", [G["black_warn"] * 100, G["flat_warn"] * 100])
    graph("loudness (momentary LUFS)", [([(t, v) for t, v in mom], (160, 60, 40))], -40, -5, "", [-15])
    d.text((pad, y + 6), "subtitles", font=f3, fill=(40, 40, 40))
    for k, (a, b, t) in enumerate(subs):
        X0, X1 = gx0 + gw * a / total, gx0 + gw * b / total; Y = y + (k % 2) * 26
        d.rectangle([X0, Y, X1, Y + 22], fill=(220, 228, 240)); d.text((X0 + 3, Y + 3), t[: max(1, int((X1 - X0) / 7))], font=font(12), fill=(30, 30, 60))
    y += 70
    for t in r["fails"][:8]: d.text((pad, y), ("FAIL " + t)[:180], font=f3, fill=(170, 20, 20)); y += 22
    for t in r["warns"][:8]: d.text((pad, y), ("warn " + t)[:180], font=f3, fill=(150, 100, 0)); y += 22
    im.save(path, optimize=True)


if __name__ == "__main__":
    main()
