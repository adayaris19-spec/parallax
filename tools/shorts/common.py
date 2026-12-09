# Shared helpers for the short-video pipeline (see .claude/skills/parallax-shorts/SKILL.md).
# A plan is a JSON file (format 2, references/plan-format.md); template.json holds the locked look and the gate limits.
import json, os, re, subprocess, math, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))


def load_template():
    return json.load(open(os.path.join(HERE, "template.json")))


def load_plan(path):
    p = json.load(open(path))
    assert p.get("format") == 2, f"{path}: not a format-2 plan"
    assert re.fullmatch(r"[a-z0-9-]{3,60}", p["id"]), "plan id: lower-case letters, digits and dashes"
    ids = [s["id"] for s in p["shots"]]
    assert len(ids) == len(set(ids)), "shot ids repeat"
    lids = {l["id"] for l in p["lines"]}
    for s in p["shots"]:
        assert s["line"] in lids, f"shot {s['id']}: unknown line {s['line']}"
        assert s["source"] in p["sources"], f"shot {s['id']}: unknown source {s['source']}"
    return p


def run(*a, capture=False):
    r = subprocess.run([str(x) for x in a], check=True, capture_output=capture, text=capture)
    return r.stdout if capture else None


def probe(path):
    """width, height, fps, duration, kind ('video' or 'image') of a local file or URL"""
    out = run("ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate,nb_frames,codec_name:stream_side_data=rotation:format=duration,format_name",
              "-of", "json", path, capture=True)
    d = json.loads(out); s = d["streams"][0]; f = d.get("format", {})
    num, den = (s.get("r_frame_rate") or "0/1").split("/")
    fps = float(num) / float(den) if float(den) else 0.0
    image = s.get("codec_name") in ("mjpeg", "png", "tiff", "webp", "bmp") and (f.get("format_name", "").startswith("image2") or f.get("format_name") in ("png_pipe", "jpeg_pipe", "tiff_pipe", "webp_pipe"))
    rot = next((abs(int(float(x.get("rotation", 0)))) for x in s.get("side_data_list", []) if "rotation" in x), 0)
    w, h = (int(s["height"]), int(s["width"])) if rot in (90, 270) else (int(s["width"]), int(s["height"]))      # a phone clip filmed upright is stored on its side; ffmpeg turns it when decoding
    return {"width": w, "height": h, "fps": round(fps, 3), "duration": float(f.get("duration") or 0), "kind": "image" if image else "video"}


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60]


def url_key(url):
    return hashlib.sha1(url.encode()).hexdigest()[:12]


# ---------- crop and move: a 9:16 window on the source, given by its centre (cx, cy, 0..1 of the source) and its height h (0..1 of the source height)
def window(spec, W, H):
    h = spec.get("h", 1.0) * H; w = h * 9 / 16
    cx, cy = spec.get("cx", 0.5) * W, spec.get("cy", 0.5) * H
    return cx - w / 2, cy - h / 2, w, h


def ease(u, kind):
    if kind == "inout": return u * u * (3 - 2 * u)
    if kind == "out": return 1 - (1 - u) ** 2
    if kind == "in": return u * u
    return u


def rect_at(shot, W, H, u, default_ease="linear"):
    a = window(shot.get("crop", {}), W, H)
    if not shot.get("to"): return a
    b = window(shot["to"], W, H); e = ease(u, shot.get("ease", default_ease))
    return tuple(x + (y - x) * e for x, y in zip(a, b))


def max_scale(shot, W, H, out_h=1920):
    """the largest enlargement the move asks for (output pixels per source pixel); over 1.0 is an enlargement"""
    return max(out_h / rect_at(shot, W, H, u)[3] for u in (0.0, 0.5, 1.0))


def in_bounds(shot, W, H):
    for u in (0.0, 0.25, 0.5, 0.75, 1.0):
        x, y, w, h = rect_at(shot, W, H, u)
        if x < -0.5 or y < -0.5 or x + w > W + 0.5 or y + h > H + 0.5: return False
    return True


def resolved_path(out_dir):
    return os.path.join(out_dir, "plan.resolved.json")
