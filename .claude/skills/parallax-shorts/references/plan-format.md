# Video plan, format 2

One JSON file per video, in `tools/shorts/plans/<goal>/`. It extends the plan `tools/shorts-lab/make_video.py` reads: `voice.py` turns it into `plan.resolved.json` (adds each line's `at`, `text`, `split`; each shot's `frames`, `cuts`; the template's look), which `make_video.py` assembles unchanged.

```json
{
  "format": 2,
  "id": "moon-base-02",
  "goal": "moon-base",
  "title": "Back around the Moon",
  "show": {"twenty twenty-six": "2026"},
  "sources": {
    "cessna": {"kind": "nasa_image", "nasa_id": "KSC-20260401-MH-JBP01-0001-...", "credit": "NASA/Jamie Peer",
               "page": "https://images.nasa.gov/details/...", "describes": "NASA's own description, quoted"},
    "tour":   {"kind": "svs", "id": 4619, "file": "moontour_notitle_2160p30.mp4", "credit": "NASA's Scientific Visualization Studio"},
    "reef":   {"kind": "url", "url": "https://...", "credit": "NOAA", "licence": "public domain (US government work)"},
    "render": {"kind": "nasa_image", "nasa_id": "...", "made": true, "credit": "NASA"}
  },
  "lines": [
    {"id": "l1", "beat": "hook", "say": "No one has walked on the Moon | since nineteen seventy-two.",
     "claims": [{"text": "No one has landed on the Moon since 1972", "source": "goal facts (moon-base why.today)"}]},
    {"id": "l5", "beat": "peak", "say": "...", "pause_before": 0.2, "show": {"...": "..."}, "claims": [...]}
  ],
  "shots": [
    {"id": "s1", "line": "l1", "source": "cessna", "in": 41.2, "out": 47.0,
     "crop": {"cx": 0.52, "cy": 0.5, "h": 0.6}, "to": {"cx": 0.55, "h": 0.52}, "ease": "linear",
     "speed": 1.0, "weight": 1.0, "allow_text": null,
     "job": "This shot shows the crewed rocket leaving the pad so the viewer feels the event is real."}
  ]
}
```

## Fields

**Top level**
- `id`: lower-case, dashes; also the output file name. `goal`: the goal's slug (plans of one goal are checked against each other).
- `show`: text replacements for the subtitles only (spoken words → digits), for all lines; a line may add its own.
- `score`: optional overrides of the template's score (`key`, `prog`, `seed`). The look itself (grade, type, voice, mix) is not overridable.

**sources** (keyed by a short name)
- `kind: "svs"` + `id` (+ `file`, the exact file name from `svs.gsfc.nasa.gov/api/<id>`; without it the largest movie).
- `kind: "nasa_image"` + `nasa_id` (+ `file`; without it the `~orig` file).
- `kind: "url"` + `url`: any direct original (NOAA, USGS, NPS, Wikimedia Commons upload URL).
- `credit` exactly as the agency states it; `page`; `describes` (the agency's own words, the source for what the footage shows); `licence` when not a US federal work.
- `made: true` marks a rendering or animation still (stills are refused otherwise).

**lines** (in spoken order)
- `say`: what the voice says. Numbers as words. `|` marks a subtitle break (otherwise phrases are split at ≤ 30 characters automatically).
- `beat`: `hook`, `build`, `peak` or `end` (`peak` is checked to start at 50–70% of the video).
- `claims`: each factual claim and its source (a DOI, URL, or "goal facts"). Required for every line that states a fact.
- `pause_before`: extra silence in seconds before the line (a beat before the peak, say).

**shots** (in order; each belongs to one line; a line's shots share its time in proportion to `weight`)
- `source`, `in` (seconds into the source file), `out` (the last usable second: the next cut in the source, or where the action ends). The shot's length comes from the narration; the gate checks it fits between `in` and `out`.
- `crop`: the 9:16 window at the start: centre `cx`, `cy` (0–1 of the source) and height `h` (0–1 of the source height). The window must be at least 1920 source pixels tall (on a 3840×2160 original, `h` ≥ 0.889).
- `to`: the window at the end (the move); omitted = no move. `ease`: `linear` (default), `inout`, `in`, `out`.
- `speed`: below 1 slows high-frame-rate footage (0.4 needs 60 fps footage). Above 1 is a time-lapse; say so if it matters.
- `allow_text`: a reason, when text in frame is part of the real scene (lettering on hardware). Never for titles, captions or watermarks.
- `job`: "This shot shows … so the viewer understands …".

## Outputs (OUT_DIR)

`voice/` (wavs, `words.json`), `voice_report.json`, `plan.resolved.json`, `pregate.json`, `footage_sheet.png`, `clips/`, `<id>.mp4`, `<id>_work/` (subtitles, audio), `postgate.json`, `contact_sheet.png`, `summary.json`.
