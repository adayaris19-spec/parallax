# Our own imagery for the shorts (docs/shorts/HANDBOOK.md sections 3 and 4): small deterministic recipes that change an agency
# plate with physics from real data, made plates built from agency data, and the approved graphics.
# A shot lists its recipes in order: "source" stages work on the full source frame (before the 9:16 window), "output" stages
# on the 1080x1920 frame. A made plate is a source of kind "made" (fetch.py builds it with its recipe).
import json, os
import numpy as np

SOURCE_STAGE = {"light", "psr"}
OUTPUT_STAGE = {"graphics"}


def _graphic(spec, shot):
    """a section plan's graphic ({"name": "graphics", "use": key} with the item in the plan's top-level "graphics") in this
    module's form; items written directly in the shot pass through"""
    if "use" not in spec: return spec
    items = shot.get("_graphics", {})
    if spec["use"] not in items: raise ValueError(f"shot {shot['id']}: graphic \"{spec['use']}\" is not in the plan's top-level \"graphics\" ({', '.join(items) or 'none'})")
    g = dict(items[spec["use"]]); g.update({k: v for k, v in spec.items() if k not in ("name", "kind", "use")})
    k = g.pop("kind"); out = {"kind": "graphics", "y": g.get("y", 0.14)}
    if k == "clipping":
        out.update(type="clipping", venue=g.get("venue", g.get("cite", "")), title=g.get("title", ""), authors=g.get("authors", ""),
                   text=g.get("text", g.get("quote", "")), mark=g.get("mark", g.get("quote", "")))
        if not out["title"]: out.update(title=out["text"], text="", mark=g.get("mark", ""))
    elif k == "counter":
        out.update(type="counter", to=g["to"], **{"from": g.get("from", 0)}, suffix=g.get("unit", g.get("suffix", "")), note=g.get("note", ""))
    elif k == "chart" and g.get("type") == "bars":
        out.update(type="bars", items=g["items"], unit=g.get("unit", ""), note=g.get("note", ""))
    elif k == "chart":
        out.update(type="chart", x=g["x"], v=g["v"], suffix=g.get("unit", ""), max=g.get("max", max(g["v"]) * 1.1), note=g.get("note", ""))
    elif k == "timeline" and g.get("mode") == "ticker":
        out.update(type="date", range=g["items"])
    elif k == "timeline":
        out.update(type="timeline", points=[it if isinstance(it, list) else ["", it] for it in g["items"]])
    else:
        raise ValueError(f"graphic kind {k} not built yet (see docs/shorts/sections/pipeline.md)")
    return out


def prepare(shot, path, meta, footage, t0, source_only=False):
    src, out = [], []
    for spec in shot.get("recipes", []):
        k = spec.get("kind", spec.get("name"))
        if k == "graphics": spec = _graphic(spec, shot)
        if k == "light" and spec.get("mode", "scatter_fill") != "scatter_fill":
            raise ValueError(f"shot {shot['id']}: light mode {spec['mode']} not built yet")
        if k == "light" and spec.get("fill_from", "plate_year_max") not in ("plate_year_max", "plate_own_shadows"):
            raise ValueError(f"shot {shot['id']}: light fill_from {spec['fill_from']} unknown")
        if source_only and k not in SOURCE_STAGE: continue
        if k == "light":
            from .light import Light; src.append(Light(spec, path, meta, footage))
        elif k == "psr":
            from .psr import PSR; src.append(PSR(spec, path, meta, footage))
        elif k == "graphics":
            from .graphics import Graphics
            spec = dict(spec)
            if spec.get("type") == "date" and not spec.get("dates") and not spec.get("range"): spec["dates"] = path + ".dates.txt"
            out.append(Graphics(spec, shot["frames"], plate_t0=t0))
        else:
            raise ValueError(f"shot {shot['id']}: unknown recipe {k}")
    return src, out


def apply_source(rsrc, fr, i, t_src=None):
    """source recipes on one frame. Lights with a source-time window ("src") are each applied to the plate and blended by their
    weights (so one leg can change light mode where its camera stops, without a jump); the rest apply in order."""
    lights = [r for r in rsrc if getattr(r, "window", None)]; rest = [r for r in rsrc if r not in lights]
    if lights:
        ws = [r.weight(t_src) for r in lights]; tot = sum(ws)
        if tot > 1e-6:
            acc = sum(r.source(fr, i).astype(np.float32) * (w / tot) for r, w in zip(lights, ws) if w > 0)
            fr = np.clip(acc + 0.5, 0, 255).astype(np.uint8)
    for r in rest: fr = r.source(fr, i, t_src) if hasattr(r, "strength") else r.source(fr, i)
    return fr


def build_made(src, dst, cache):
    if src["recipe"] in ("reefheat", "dataplate"):
        from .dataplate import build; return build(src, dst, cache)
    raise ValueError(f"unknown made plate {src['recipe']}")


class Meter:
    """per-frame measurements of what a recipe added, for the recipe gates (never black, no flicker, nothing before its cause)"""
    def __init__(self): self.rows = []
    def add(self, shot_id, i, before, after):
        b = before.astype(np.float32).mean(2); a = after.astype(np.float32).mean(2)
        self.rows.append({"shot": shot_id, "i": i, "added": float((a - b).mean()), "black": float((after.max(2) < 8).mean()), "mean": float(a.mean())})
    def save(self, path):
        old = json.load(open(path)) if os.path.exists(path) else []
        ids = {r["shot"] for r in self.rows}; old = [r for r in old if r["shot"] not in ids]
        json.dump(old + self.rows, open(path, "w"))
