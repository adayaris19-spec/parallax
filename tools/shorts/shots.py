# Cuts each shot out of its original: the exact source span, the 9:16 window and its move, at 1080x1920 and 24 fps.
# usage: python shots.py OUT_DIR FOOTAGE_DIR [shot_id ...]
#   reads OUT_DIR/plan.resolved.json (from voice.py) and FOOTAGE_DIR/sources.lock.json (from fetch.py); writes OUT_DIR/clips/<shot>.mp4.
# The window moves with sub-pixel accuracy (one affine warp per frame, Lanczos), so slow moves do not step. Nothing is enlarged:
# pregate.py refuses a plan whose window would need more than 1.0 output pixel per source pixel.
import json, os, subprocess, sys
import numpy as np, cv2
from common import load_template, rect_at, resolved_path
from fetch import local
import recipes

T = load_template(); OW, OH = T["size"]; FPS = T["fps"]


def frames_from(path, kind, t0, n, speed, src_fps):
    """yields n RGB frames: the source from t0 at the output rate (speed < 1 slows the source down: only for footage filmed at a high rate)"""
    if kind == "image":
        img = cv2.cvtColor(cv2.imread(path, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
        for _ in range(n): yield img
        return
    need = n * speed / FPS + 0.5
    vf = f"setpts=PTS/{speed}," if speed != 1 else ""
    p = subprocess.Popen(["ffmpeg", "-v", "quiet", "-ss", f"{t0:.4f}", "-i", path, "-t", f"{need:.4f}", "-an", "-vf", vf + f"fps={FPS},scale=in_color_matrix=bt709:in_range=tv:out_range=full,format=rgb24",
                          "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    W = H = None; got = 0; last = None
    from common import probe
    pr = probe(path); W, H = pr["width"], pr["height"]; size = W * H * 3
    try:
        while got < n:
            b = p.stdout.read(size)
            if len(b) < size: break
            last = np.frombuffer(b, np.uint8).reshape(H, W, 3); got += 1; yield last
    finally:                                                                   # also when the caller stops early (a leg that ends)
        p.kill(); p.stdout.close(); p.wait()
    if got < n:
        print(f"[shots] warning: source ran out after {got} of {n} frames; the last frame is held", flush=True)
        for _ in range(n - got): yield last


def render_shot(s, lock, footage, out_dir):
    path, t0, meta = local(lock, s["source"], s["id"], float(s["in"]))
    W, H = meta["width"], meta["height"]; n = s["frames"]; speed = float(s.get("speed", 1.0))
    dst = os.path.join(out_dir, "clips", f"{s['id']}.mp4"); os.makedirs(os.path.dirname(dst), exist_ok=True)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OW}x{OH}", "-r", str(FPS), "-i", "-",
                            "-vf", "scale=in_range=full:out_color_matrix=bt709:out_range=tv:flags=bicubic+accurate_rnd+full_chroma_int,format=yuv420p",
                            "-c:v", "libx264", "-crf", str(T["picture"]["shot_crf"]), "-preset", "medium", "-g", str(n), "-x264-params", "scenecut=0",
                            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", dst], stdin=subprocess.PIPE)
    pre = 1.0
    if meta["kind"] == "image":                                         # a large still is first brought near the size the move needs (area filter: no aliasing)
        smax = max(OH / rect_at(s, W, H, u, T["picture"]["ease"])[3] for u in (0, 0.5, 1))
        pre = min(1.0, smax / 0.9)
    rsrc, rout = recipes.prepare(s, path, meta, footage, t0); meter = recipes.Meter()
    for i, fr in enumerate(frames_from(path, meta["kind"], t0, n, speed, meta["fps"])):
        raw = fr
        for r in rsrc: fr = r.source(fr, i)
        if rsrc and i % 6 == 0: meter.add(s["id"], i, raw, fr)
        if pre < 1.0 and (i == 0 or rsrc): small = cv2.resize(fr, (int(W * pre), int(H * pre)), interpolation=cv2.INTER_AREA)
        img = small if pre < 1.0 else fr
        u = i / max(1, n - 1); x, y, w, h = rect_at(s, W, H, u, T["picture"]["ease"]); x, y, w, h = x * pre, y * pre, w * pre, h * pre
        k = OW / w; M = np.array([[k, 0, -x * k], [0, OH / h, -y * OH / h]], np.float64)
        o = cv2.warpAffine(img, M, (OW, OH), flags=cv2.INTER_LANCZOS4 if k > 0.75 else cv2.INTER_AREA, borderMode=cv2.BORDER_REFLECT)
        for r in rout: o = r.output(o, i)
        enc.stdin.write(np.ascontiguousarray(o).tobytes())
    enc.stdin.close(); enc.wait()
    if rsrc: meter.save(os.path.join(out_dir, "recipes.json"))
    print(f"[shots] {s['id']}: {n} frames from {os.path.basename(path)} at {t0:.2f} s", flush=True)


def main():
    out, footage = sys.argv[1], sys.argv[2]; only = set(sys.argv[3:])
    plan = json.load(open(resolved_path(out))); lock = json.load(open(os.path.join(footage, "sources.lock.json")))
    for s in plan["shots"]:
        s["_graphics"] = plan.get("graphics", {})
        if not only or s["id"] in only: render_shot(s, lock, footage, out)


if __name__ == "__main__":
    main()
