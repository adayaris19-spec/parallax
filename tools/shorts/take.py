# Renders a video's one continuous take (plan format 3; owner, Dec 10: "i want a continuous video"): every leg's plate under its
# smooth camera path, our recipes on each plate, legs joined only by a dissolve inside a camera move, and at most one graphic
# timed to its line. 1080x1920 at 24 fps; writes OUT/clips/take.mp4 (make_video.py adds voice, subtitles and score).
# usage: python take.py OUT_DIR FOOTAGE_DIR
#   reads OUT_DIR/plan.resolved.json (voice.py placed the legs and keys on the timeline) and FOOTAGE_DIR/sources.lock.json.
# Nothing is enlarged: pregate.py checks the window at every frame.
import json, os, sys, math
import numpy as np, cv2
from common import load_template, resolved_path, camera, window
from fetch import local
from shots import frames_from
import recipes

T = load_template(); OW, OH = T["size"]; FPS = T["fps"]


def leg_frames(g, lock, footage):
    """the leg's plate, one frame per output frame from t0 to t1, with its source recipes applied"""
    n = int(round((g["t1"] - g["t0"]) * FPS)) + 1
    path, t_in, meta = local(lock, g["source"], g["id"], float(g.get("in", 0.0)))
    g2 = dict(g, frames=n); rsrc, _ = recipes.prepare(g2, path, meta, footage, t_in, source_only=True)
    def gen():
        for i, fr in enumerate(frames_from(path, meta["kind"], t_in, n, float(g.get("speed", 1.0)), meta["fps"])):
            for r in rsrc: fr = r.source(fr, i)
            yield fr
    return gen(), meta, n


def view(fr, W, H, cam):
    x, y, w, h = window(cam, W, H); k = OW / w
    M = np.array([[k, 0, -x * k], [0, OH / h, -y * OH / h]], np.float64)
    return cv2.warpAffine(fr, M, (OW, OH), flags=cv2.INTER_LANCZOS4 if k > 0.75 else cv2.INTER_AREA, borderMode=cv2.BORDER_REFLECT)


def smooth(u): u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)


def render(out, footage, frames_cb=None):
    plan = json.load(open(resolved_path(out))); lock = json.load(open(os.path.join(footage, "sources.lock.json")))
    take = plan["take"]; legs = take["legs"]; N = plan["cuts"][-1]
    cams = [camera(g["keys"]) for g in legs]
    live = {}                                                                   # leg index -> its frames, size, last frame
    gr = take.get("graphic"); G = None
    if gr:
        spec = gr if "use" not in gr else {"name": "graphics", "use": gr["use"]}
        sh = {"id": "graphic", "frames": int(round((gr["t1"] - gr["t0"]) * FPS)), "_graphics": plan.get("graphics", {}), "recipes": [spec if "kind" in spec or "name" in spec else dict(spec, kind="graphics")]}
        lk = legs[0]; path, _, _ = local(lock, lk["source"], lk["id"], float(lk.get("in", 0.0)))
        _, outs = recipes.prepare(sh, path, {}, footage, gr["t0"]); G = outs[0]
    enc = None
    if frames_cb is None:
        dst = os.path.join(out, "clips", "take.mp4"); os.makedirs(os.path.dirname(dst), exist_ok=True)
        import subprocess
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OW}x{OH}", "-r", str(FPS), "-i", "-",
                                "-vf", "scale=in_range=full:out_color_matrix=bt709:out_range=tv:flags=bicubic+accurate_rnd+full_chroma_int,format=yuv420p",
                                "-c:v", "libx264", "-crf", str(T["picture"]["shot_crf"]), "-preset", "medium", "-g", str(N), "-x264-params", "scenecut=0",
                                "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", dst], stdin=subprocess.PIPE)
    for i in range(N):
        t = i / FPS; acc = None
        for k, g in enumerate(legs):
            if t < g["t0"] - 1e-6 or t > g["t1"] + 1e-6:
                L = live.pop(k, None)
                if L: L["gen"].close()
                continue
            if k not in live:
                gen, meta, n = leg_frames(g, lock, footage); live[k] = {"gen": gen, "meta": meta, "last": None}
            L = live[k]; L["last"] = next(L["gen"], L["last"])                # a source that runs out holds its last frame
            v = view(L["last"], L["meta"]["width"], L["meta"]["height"], cams[k](t)).astype(np.float32)
            a = 1.0 if k == 0 or g["dissolve"] <= 0 else smooth((t - g["t0"]) / g["dissolve"])
            acc = v if acc is None else acc * (1 - a) + v * a
        o = np.clip(acc + 0.5, 0, 255).astype(np.uint8)
        if G is not None and gr["t0"] <= t < gr["t1"]: o = G.output(o, int(round((t - gr["t0"]) * FPS)))
        if frames_cb: frames_cb(i, o)
        else: enc.stdin.write(np.ascontiguousarray(o).tobytes())
    if enc: enc.stdin.close(); enc.wait(); print(f"[take] {N} frames, {len(legs)} legs", flush=True)


if __name__ == "__main__":
    render(sys.argv[1], sys.argv[2])
