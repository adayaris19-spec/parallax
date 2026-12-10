# Plan format 3: one continuous take

Owner, Dec 10: "i dont want short clips merge toegther like an edit, i want a continuous video". A video is ONE take: either one
unbroken shot (the picture changing inside it: light, data, events) or one continuous camera journey across plates, joined only
by a dissolve hidden inside a camera move. At most one graphic. Subtitles stay. Format 2 (a montage of shots) is refused.

```json
{
 "format": 3,
 "id": "coral-01-bleaching-heat",
 "goal": "restore-coral-reefs",
 "title": "Coral reefs: the heat",
 "show": {"eighty-four percent": "84%"},
 "lines": [
  {"id": "l1", "beat": "hook", "say": "Bleaching heat has hit eighty-four percent of reefs.",
   "claims": [{"text": "...", "source": "https://..."}]}
 ],
 "sources": {
  "journey": {"kind": "made", "recipe": "dataplate", "data": "crw-baa", "plate": "hls", "orbit": true,
              "view": {"lat": 20, "lon": -76, "height_km": 9000}, "to": {"lat": 24.62, "lon": -81.35, "height_km": 62},
              "zoom_from": 0.35, "ease": "in", "seconds": "leg", "credit": "..."},
  "noaa23": {"kind": "url", "url": "https://...mp4", "credit": "NOAA Fisheries", "describes": "..."}
 },
 "graphics": {"count-84": {"kind": "counter", "from": 0, "to": 84, "unit": "%", "source": "..."}},
 "take": {
  "legs": [
   {"id": "orbit", "source": "journey",
    "keys": [{"at": "start", "cx": 0.5, "cy": 0.5, "h": 1.0}, {"at": "end", "h": 1.0}],
    "recipes": [], "job": "This leg shows ... so the viewer ..."},
   {"id": "reef", "source": "noaa23", "in": 118.2, "from": "l5-0.6", "dissolve": 1.0,
    "keys": [{"at": "l5-0.6", "cx": 0.42, "h": 1.0}, {"at": "end", "cx": 0.47, "cy": 0.52, "h": 0.9}],
    "job": "..."}
  ],
  "graphic": {"use": "count-84", "line": "l1"}
 }
}
```

## Fields

- **lines:** as before (claims and sources, `beat`, numbers written as words, `show` for digits in subtitles).
- **take.legs:** in order. Each leg is one plate:
  - `source`: footage (`in`, optional `out`, `speed`) or a made plate (`"kind": "made"`: `dataplate`, `reefheat`).
  - `from`: when the leg starts dissolving in (not on the first leg). `dissolve`: its length, at least 0.75 s. A leg stays on
    until the next one has finished dissolving in.
  - `keys`: the camera, a 9:16 window on the plate: `cx`, `cy` (centre, 0..1 of the plate) and `h` (height, share of the plate
    height), at times `at`. The path is smooth through the keys (no stop at each key; zoom even in log scale).
  - `recipes`: source-stage recipes for the plate (`light`, ...). `accept`, `allow_text` as before, per leg.
  - `job`: one sentence.
- **Times** (`at`, `from`, the graphic's `from`/`to`): seconds, `start`, `end`, a line id (`l3`: its speech starts; `l3.end`: it
  ends), with an offset (`l3+0.4`, `l3.end-0.2`).
- **take.graphic:** at most one: `{"use": key, "line": id}` (the item in `graphics`) or the item itself with `line`. Shown from
  0.2 s before the line to 0.6 s after it unless `from`/`to` say otherwise; `"line": "*"` spans the whole take (a date ticker
  that runs with a data plate).
- **A one-leg take** (one unbroken shot or one made journey): a single leg with keys at `start` and `end`.

## What the gates check (pregate.py renders the take and measures it)

- Every frame after the recipes and the grade: black, flat, brightness, a bright first frame.
- No hard cut anywhere (consecutive frames keep structure and brightness); light continuity per half second.
- Each dissolve inside a camera move (both cameras moving at its middle), at least 0.75 s.
- The window never enlarged and never off the plate, at every frame; a made plate's own imagery never enlarged
  (`<plate>.scale.txt`).
- The source span has no cut of its own; text and logos outside the graphic; repeats across the goal and clips the owner saw.
