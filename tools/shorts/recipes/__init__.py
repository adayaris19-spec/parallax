# Our own imagery for the shorts (docs/shorts/HANDBOOK.md sections 3 and 4): small deterministic recipes that change an agency
# plate with physics from real data, made plates built from agency data, and the approved graphics.
# A shot lists its recipes in order: "source" stages work on the full source frame (before the 9:16 window), "output" stages
# on the 1080x1920 frame. A made plate is a source of kind "made" (fetch.py builds it with its recipe).
import json, os
import numpy as np

SOURCE_STAGE = {"light"}
OUTPUT_STAGE = {"graphics"}


def prepare(shot, path, meta, footage, t0, source_only=False):
    src, out = [], []
    for spec in shot.get("recipes", []):
        k = spec["kind"]
        if source_only and k not in SOURCE_STAGE: continue
        if k == "light":
            from .light import Light; src.append(Light(spec, path, meta, footage))
        elif k == "graphics":
            from .graphics import Graphics
            spec = dict(spec)
            if spec.get("type") == "date" and not spec.get("dates"): spec["dates"] = path + ".dates.txt"
            out.append(Graphics(spec, shot["frames"], plate_t0=t0))
        else:
            raise ValueError(f"shot {shot['id']}: unknown recipe {k}")
    return src, out


def build_made(src, dst, cache):
    if src["recipe"] == "reefheat":
        from .reefheat import build; return build(src, dst, cache)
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
