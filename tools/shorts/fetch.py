# Downloads the exact originals a plan names, at full resolution, and records what each one really is.
# usage: python fetch.py PLAN.json FOOTAGE_DIR [--max-full-mb 1500]
#   sources: {"kind": "svs", "id": 4619, "file": "moontour_notitle_2160p30.mp4"}   NASA Scientific Visualization Studio (its API lists every file)
#            {"kind": "nasa_image", "nasa_id": "...", "file": optional exact name}   NASA image and video library; takes the ~orig file
#            {"kind": "url", "url": "https://..."}                                    NOAA, USGS, NPS, Wikimedia Commons originals
# A file larger than --max-full-mb is not downloaded whole: only the span of each shot that uses it ("in" to "out", plus a margin),
# decoded from the original and stored near-losslessly (x264 crf 12, same size and frame rate). The lock file says which.
# Writes FOOTAGE_DIR/sources.lock.json: per source the URL, local file, width, height, fps, duration and, for a span, where it starts.
import json, os, sys, urllib.request
from common import load_plan, probe, run, url_key

UA = {"User-Agent": "parallax-shorts-fetch/1.0 (public-domain footage fetcher)"}


def get_json(url):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))


def resolve(src):
    k = src["kind"]
    if k == "svs":
        d = get_json(f"https://svs.gsfc.nasa.gov/api/{int(src['id'])}")
        items = [it["instance"] for g in d.get("media_groups", []) for it in g.get("items", []) if it.get("instance")]
        if src.get("file"):
            items = [i for i in items if i.get("filename") == src["file"]]
            assert items, f"SVS {src['id']}: no file named {src['file']}"
        else:
            items = sorted([i for i in items if i.get("media_type") == "Movie"], key=lambda i: (i.get("height") or 0) * (i.get("width") or 0), reverse=True)
            assert items, f"SVS {src['id']}: no movie files"
        return items[0]["url"].replace("http://", "https://")
    if k == "nasa_image":
        d = get_json(f"https://images-api.nasa.gov/asset/{urllib.request.quote(src['nasa_id'])}")
        hrefs = [i["href"].replace("http://", "https://") for i in d["collection"]["items"]]
        if src.get("file"):
            hrefs = [h for h in hrefs if h.rsplit("/", 1)[-1] == src["file"] or urllib.request.unquote(h.rsplit("/", 1)[-1]) == src["file"]]
        else:
            hrefs = [h for h in hrefs if "~orig." in h and not h.endswith((".srt", ".vtt", ".json", ".txt"))]
        assert hrefs, f"NASA image library {src['nasa_id']}: no original file"
        return hrefs[0].replace(" ", "%20")
    if k == "url":
        return src["url"]
    raise ValueError(f"unknown source kind {k}")


def size_mb(url):
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, method="HEAD", headers=UA), timeout=60)
        return int(r.headers.get("Content-Length") or 0) / 1e6
    except Exception:
        return 0.0


def main():
    plan = load_plan(sys.argv[1]); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    max_full = float(sys.argv[sys.argv.index("--max-full-mb") + 1]) if "--max-full-mb" in sys.argv else 1500.0
    lockp = os.path.join(out, "sources.lock.json"); lock = json.load(open(lockp)) if os.path.exists(lockp) else {}
    used = {}
    res = json.load(open(sys.argv[sys.argv.index("--resolved") + 1])) if "--resolved" in sys.argv else None   # voice.py's timeline: a made plate can last exactly its leg
    rlegs = {g["id"]: g for g in (res or {}).get("take", {}).get("legs", [])}
    for s in plan["take"]["legs"]: used.setdefault(s["source"], []).append(dict(s, **{k: v for k, v in rlegs.get(s["id"], {}).items() if k in ("t0", "t1")}))
    for sid, shots in used.items():
        src = plan["sources"][sid]
        if src["kind"] == "made":                                         # our own plate, built here from agency data (tools/shorts/recipes)
            import recipes
            if src.get("seconds") == "leg":                               # as long as the leg that shows it (plus a frame)
                g = shots[0]; assert "t1" in g, f"{sid}: \"seconds\": \"leg\" needs --resolved (run voice.py first)"
                src = dict(src, seconds=round(g["t1"] - g["t0"] + 2 / 24, 3))
            code = "".join(open(os.path.join(os.path.dirname(recipes.__file__), x)).read() for x in sorted(os.listdir(os.path.dirname(recipes.__file__))) if x.endswith(".py"))
            key = url_key(json.dumps(src, sort_keys=True) + code); f = os.path.join(out, f"{sid}__{key}.mp4")   # rebuilt when the plan or the recipe code changes
            if not os.path.exists(f): print(f"[fetch] {sid}: building made plate ({src['recipe']})", flush=True); recipes.build_made(src, f, out)
            lock[sid] = {"url": None, "made": src["recipe"], "credit": src.get("credit"), "file": f, **probe(f)}
            print(f"[fetch] {sid}: made {lock[sid]['width']}x{lock[sid]['height']} {lock[sid]['duration']:.1f} s", flush=True); continue
        url = resolve(src); mb = size_mb(url)
        ext = os.path.splitext(url.split("?")[0])[1].lower() or ".mp4"
        entry = {"url": url, "credit": src.get("credit"), "page": src.get("page"), "size_mb": round(mb, 1)}
        if mb and mb > max_full and ext in (".mp4", ".mov", ".m4v", ".mxf", ".webm"):
            entry["spans"] = []
            for s in shots:
                i0 = float(s.get("in", 0)); i1 = float(s.get("out", i0 + (s["t1"] - s["t0"] if "t1" in s else 30) * float(s.get("speed", 1))))
                a = max(0.0, min(i0, i1) - 0.5); b = max(i0, i1) + 0.5              # a negative speed plays backwards from `in`
                f = os.path.join(out, f"{sid}__{a:.2f}-{b:.2f}.mp4")
                if not os.path.exists(f):
                    print(f"[fetch] {sid}: span {a:.2f}-{b:.2f} s of {mb:.0f} MB original", flush=True)
                    run("ffmpeg", "-v", "error", "-y", "-user_agent", UA["User-Agent"], "-ss", f"{a:.3f}", "-i", url, "-t", f"{b - a:.3f}", "-map", "0:v:0", "-an",
                        "-c:v", "libx264", "-crf", "12", "-preset", "fast", "-pix_fmt", "yuv420p", f + ".part.mp4")
                    os.replace(f + ".part.mp4", f)
                entry["spans"].append({"shot": s["id"], "start": a, "file": f, **probe(f)})
            entry.update({k: v for k, v in probe(url).items()})
        else:
            f = os.path.join(out, f"{sid}{ext}")
            if not os.path.exists(f):
                print(f"[fetch] {sid}: {mb:.0f} MB original from {url}", flush=True)
                run("curl", "-sSfL", "--retry", "4", "--retry-delay", "5", "-A", UA["User-Agent"], "-o", f + ".part", url)
                os.replace(f + ".part", f)
            entry.update({"file": f, **probe(f)})
        lock[sid] = entry
        print(f"[fetch] {sid}: {entry['width']}x{entry['height']} {entry['kind']} {entry['fps']} fps {entry['duration']:.1f} s", flush=True)
    now = json.load(open(lockp)) if os.path.exists(lockp) else {}           # another plan may have written meanwhile: merge, then replace atomically
    now.update({k: lock[k] for k in used}); json.dump(now, open(lockp + ".tmp", "w"), indent=1); os.replace(lockp + ".tmp", lockp)


def local(lock, sid, shot_id, t):
    """the local file holding source time t for this shot, and the time within that file"""
    e = lock[sid]
    if "spans" in e:
        sp = next(x for x in e["spans"] if x["shot"] == shot_id)
        return sp["file"], t - sp["start"], sp
    return e["file"], t, e


if __name__ == "__main__":
    main()
