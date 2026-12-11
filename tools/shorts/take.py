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


def src_times(g):
    """the source time shown at each of the leg's frames. Plain: `in` plus elapsed time times `speed`. With "time" keys
    ([{"t", "src"}], placed by voice.py): a smooth, never-reversing curve through them, a speed ramp inside one leg (time-lapse)."""
    n = int(round((g["t1"] - g["t0"]) * FPS)) + 1; ts = [g["t0"] + i / FPS for i in range(n)]
    if not g.get("time"):
        return [float(g.get("in", 0.0)) + (t - g["t0"]) * float(g.get("speed", 1.0)) for t in ts]
    from scipy.interpolate import PchipInterpolator
    ks = sorted(g["time"], key=lambda k: k["t"]); f = PchipInterpolator([k["t"] for k in ks], [k["src"] for k in ks], extrapolate=True)
    return [float(f(min(max(t, ks[0]["t"]), ks[-1]["t"]))) for t in ts]


def ramp_frames(path, times, W, H):
    """frames of a video at increasing source times: decoded once at the source rate. When the ramp skips source frames (a
    time-lapse), each output frame is the average of the frames it covers, like a long exposure, so fast-moving light does not
    strobe from frame to frame"""
    import subprocess
    from common import probe
    fps = probe(path)["fps"] or 30.0; t0 = max(0.0, times[0] - 1.0 / fps)
    p = subprocess.Popen(["ffmpeg", "-v", "quiet", "-ss", f"{t0:.4f}", "-i", path, "-t", f"{times[-1] - t0 + 2.0 / fps:.4f}", "-an",
                          "-vf", "scale=in_color_matrix=bt709:in_range=tv:out_range=full,format=rgb24", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    size = W * H * 3; k = -1; cur = None
    try:
        for t in times:
            want = int(round((t - t0) * fps)); acc = None; m = 0
            while k < want:                                                     # every source frame since the last output frame
                b = p.stdout.read(size)
                if len(b) < size: break
                f = np.frombuffer(b, np.uint8).reshape(H, W, 3); k += 1
                if want - k < 12: acc = f.astype(np.float32) if acc is None else acc + f; m += 1   # at most 12 frames: a time-lapse's exposure
            if acc is not None: cur = np.clip(acc / m + 0.5, 0, 255).astype(np.uint8)
            yield cur
    finally:
        p.kill(); p.stdout.close(); p.wait()


def reversed_proxy(path, a, b, footage):
    """the source span [a, b] seconds played backwards, as a file (built once: reversed in 2-second chunks, which keeps memory
    low, then joined in reverse order); cached next to the footage"""
    import subprocess, hashlib
    key = hashlib.sha1(f"{path}|{a:.3f}|{b:.3f}".encode()).hexdigest()[:12]; dst = os.path.join(footage, f"rev_{key}.mp4")
    if os.path.exists(dst): return dst
    work = dst + "_parts"; os.makedirs(work, exist_ok=True); parts = []; t = a; k = 0
    while t < b - 1e-6:
        d = min(2.0, b - t); f = os.path.join(work, f"{k:04d}.mp4")      # the reverse filter holds the chunk in memory
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.4f}", "-t", f"{d:.4f}", "-i", path, "-an", "-vf", "reverse",   # -t on the input: reverse waits for the input's end
                        "-c:v", "libx264", "-crf", "10", "-preset", "fast", "-pix_fmt", "yuv420p", f], check=True)
        parts.append(f); t += d; k += 1
    open(os.path.join(work, "list.txt"), "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in reversed(parts)))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(work, "list.txt"), "-c", "copy", dst + ".part.mp4"], check=True)
    os.replace(dst + ".part.mp4", dst)
    return dst


def leg_frames(g, lock, footage):
    """the leg's plate, one frame per output frame from t0 to t1, with its source recipes applied"""
    times = src_times(g); n = len(times)
    if g.get("time") and times[-1] < times[0]:
        # time keys running backwards through the source (e.g. hold on the pole, then rise): a reversed copy, read with a ramp
        path0, t_in0, meta0 = local(lock, g["source"], g["id"], min(times))
        off = t_in0 - min(times); hi = max(times) + off + 2.0 / FPS; lo = min(times) + off
        rp = reversed_proxy(path0, lo, hi, footage); from common import probe
        meta = dict(meta0, **probe(rp)); g2 = dict(g, frames=n)
        rsrc, _ = recipes.prepare(g2, path0, meta0, footage, 0.0, source_only=True)   # maps from the original film (same pixels)
        src = ramp_frames(rp, [hi - (t + off) for t in times], meta["width"], meta["height"])
        def gen_t():
            try:
                for i, fr in enumerate(src): yield recipes.apply_source(rsrc, fr, i, times[i] if i < n else None)
            finally:
                src.close()
        return gen_t(), meta, n
    if float(g.get("speed", 1.0)) < 0 and not g.get("time"):
        # played backwards (e.g. NASA's descent as a rise): read forward from a reversed copy of the span
        path0, t_in0, meta0 = local(lock, g["source"], g["id"], min(times))
        a = t_in0; b = t_in0 + (max(times) - min(times)) + 2.0 / FPS
        rp = reversed_proxy(path0, a, b, footage); from common import probe
        meta = dict(meta0, **probe(rp)); g2 = dict(g, frames=n)
        rsrc, _ = recipes.prepare(g2, path0, meta0, footage, 0.0, source_only=True)   # maps from the original film (same pixels)
        src = frames_from(rp, "video", 0.0, n, abs(float(g["speed"])), meta["fps"])
        def gen_r():
            try:
                for i, fr in enumerate(src): yield recipes.apply_source(rsrc, fr, i, times[i] if i < n else None)
            finally:
                src.close()
        return gen_r(), meta, n
    path, t_in, meta = local(lock, g["source"], g["id"], float(g.get("in", times[0])))
    off = t_in - float(g.get("in", times[0]))                                 # a fetched span starts later than the original
    g2 = dict(g, frames=n); rsrc, _ = recipes.prepare(g2, path, meta, footage, t_in, source_only=True)
    if g.get("time") and meta["kind"] != "image":
        src = ramp_frames(path, [t + off for t in times], meta["width"], meta["height"])
    else:
        src = frames_from(path, meta["kind"], t_in, n, float(g.get("speed", 1.0)), meta["fps"])
    def gen():
        try:
            for i, fr in enumerate(src): yield recipes.apply_source(rsrc, fr, i, times[i] if i < n else None)
        finally:
            src.close()
    return gen(), meta, n


def view(fr, W, H, cam):
    x, y, w, h = window(cam, W, H); k = OW / w
    M = np.array([[k, 0, -x * k], [0, OH / h, -y * OH / h]], np.float64)
    return cv2.warpAffine(fr, M, (OW, OH), flags=cv2.INTER_LANCZOS4 if k > 0.75 else cv2.INTER_AREA, borderMode=cv2.BORDER_CONSTANT, borderValue=0)   # never mirrored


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
