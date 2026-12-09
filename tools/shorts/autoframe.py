# Picks each shot's 9:16 window by measurement, so nobody has to look at pixels to frame a shot.
# usage: python autoframe.py PLAN.json FOOTAGE_DIR [OUT_DIR] [--all]
#   Shots whose "crop" is {"auto": true} (or every shot with --all) get the window, across the whole source span, with the
#   least black and flat area, no detected text or logo, and the most detail; then a gentle push-in ("to"). The plan file is rewritten.
#   With OUT_DIR (after voice.py), only the span the shot really uses is measured; otherwise "in" to "out".
# Needs fetch.py to have run. The pre-render gate still checks the result.
import json, os, sys
import numpy as np, cv2
from common import load_plan, load_template, resolved_path
from fetch import local
from pregate import grab, text_boxes

T = load_template(); G = T["gates"]; OH = T["size"][1]


def best_window(frames, W, H, h, texts):
    """frames: full source frames (RGB); returns (cx, score, stats) for the best window of height h (fraction of H)"""
    small = [cv2.resize(f, (W // 8, H // 8), interpolation=cv2.INTER_AREA).astype(np.float32) for f in frames]
    ys = [s[..., 0] * 0.2126 + s[..., 1] * 0.7152 + s[..., 2] * 0.0722 for s in small]
    w = h * H * 9 / 16; best = None
    for cx in np.linspace(w / 2 / W + 0.002, 1 - w / 2 / W - 0.002, 33):
        x0, x1 = int((cx * W - w / 2) / 8), int((cx * W + w / 2) / 8)
        hy = int(h * H / 8); y0 = (ys[0].shape[0] - hy) // 2
        bl = fl = det = 0.0
        for y in ys:
            win = y[y0:y0 + hy, x0:x1]
            bl = max(bl, float((win < G["black_level"]).mean()))
            ch, cw = max(1, win.shape[0] // 10), max(1, win.shape[1] // 6)
            cells = [win[i * ch:(i + 1) * ch, j * cw:(j + 1) * cw].std() for i in range(10) for j in range(6)]
            fl = max(fl, float(np.mean(np.array(cells) < G["flat_cell_std"])))
            det += float(np.abs(np.diff(win, axis=1)).mean()) / len(ys)
        tx = sum(1 for (bx0, bx1) in texts if bx1 > cx * W - w / 2 and bx0 < cx * W + w / 2)
        score = 4 * bl + 2 * fl + 3 * tx - 0.01 * det
        if best is None or score < best[1]: best = (float(cx), score, {"black": round(bl, 3), "flat": round(fl, 3), "text": tx})
    return best


def main():
    plan_p = sys.argv[1]; footage = sys.argv[2]; out = sys.argv[3] if len(sys.argv) > 3 and not sys.argv[3].startswith("--") else None
    plan = load_plan(plan_p); lock = json.load(open(os.path.join(footage, "sources.lock.json")))
    dur = {s["id"]: s["dur"] for s in json.load(open(resolved_path(out)))["shots"]} if out and os.path.exists(resolved_path(out)) else {}
    for s in plan["shots"]:
        if not ("--all" in sys.argv or s.get("crop", {}).get("auto")): continue
        e = lock[s["source"]]; W, H = e["width"], e["height"]
        if e["kind"] == "image" or W / H < 9 / 16 + 0.01: continue
        t_in = float(s["in"]); t_end = t_in + dur[s["id"]] * float(s.get("speed", 1)) if s["id"] in dur else float(s.get("out", t_in + 3))
        path, t0, meta = local(lock, s["source"], s["id"], t_in); W, H = meta["width"], meta["height"]
        frames = [f for f in (grab(path, e["kind"], t0 + u * (t_end - t_in - 0.05), W, H) for u in (0, 0.33, 0.66, 1.0)) if f is not None]
        texts = [(x0, x1) for f in (frames[0], frames[-1]) for _, _, x0, x1 in text_boxes(f)]      # where text sits in the source
        h = max(OH / H, min(1.0, s.get("crop", {}).get("h", 1.0)))
        cx, score, st = best_window(frames, W, H, h, texts)
        h2 = max(OH / H, h * 0.92); w2 = h2 * H * 9 / 16 / W
        cx2 = min(max(cx + 0.02, w2 / 2 + 0.002), 1 - w2 / 2 - 0.002)
        s["crop"] = {"cx": round(cx, 3), "cy": 0.5, "h": round(h, 3)}; s["to"] = {"cx": round(cx2, 3), "cy": 0.5, "h": round(h2, 3)}
        s["framed"] = st
        print(f"[autoframe] {s['id']}: cx {cx:.2f} black {st['black'] * 100:.0f}% flat {st['flat'] * 100:.0f}% text boxes {st['text']}", flush=True)
    json.dump(plan, open(plan_p, "w"), indent=1)


if __name__ == "__main__":
    main()
