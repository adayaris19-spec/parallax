---
name: parallax-shorts
description: Make Parallax's narrated short videos (the Watch tab) from real agency footage, right the first time. Use for any work on a goal's short videos - research a goal's footage, write its scripts, write video plans, run the gates, render on GitHub's free runners, and hand the owner a contact sheet. Encodes the owner's rules (docs/shorts/RULES.md, SUMMARY.md section 5) and the Dec 8 scale plan.
---

# Parallax shorts

Narrated vertical videos, 20–25 s, one per story, six per goal. Real agency footage (NASA, NOAA, USGS, ESA, NIH...) is the default. The look is fixed in `tools/shorts/template.json`; a video only fills it. Nothing goes live without the owner's go-ahead.

Read before starting: `docs/shorts/HANDBOOK.md` (overrides older docs where they differ), the board `docs/shorts/sections/README.md` and your section's file, `CLAUDE.md` (standing rules), and `docs/shorts/SCALE_PLAN.md` (the method). A finished video goes to the owner straight away and is saved only after the owner says it's good (handbook section 8). Detail lives one level down:

- `references/rules.md`: the owner's rules, condensed, with where each came from.
- `references/plan-format.md`: the plan JSON, field by field, with an example.
- `references/gates.md`: every gate, its limit, and what to do when it fails.

## The work, in order (one goal at a time)

1. **Research once per goal.** Pull the goal's facts and posts with their sources (Supabase `goals`, `posts`; `setup/goal-why.json`). Find the goal's footage once: exact original files at ≥ 2160 px tall (or vertical ≥ 1080 wide), public domain or clearly licensed, with the agency's own description and credit. Save the list as `tools/shorts/plans/<goal>/sources.json`. Look at candidates with `scan.py` (a frame every few seconds, and where the cuts are), never by downloading whole files by hand.
2. **Write the goal's 6 scripts together**, so no two share a story, an angle or a clip. Each claim traces to a fact or a cited source; qualifiers stay. Shape: hook → build → peak → end (see `references/rules.md`).
3. **Write the plans** (`tools/shorts/plans/<goal>/<nn>-<slug>.json`, format 3, `references/plan-format.md`): **one continuous take** (owner, Dec 10: no montage). Lines with their claims and sources; the take's legs, each a plate (agency footage or our own made plate) with a smooth camera path, joined only by a dissolve inside a camera move; at most one graphic, on its line; a one-sentence job per leg. No clip appears in two plans; nothing the owner has already seen (`plans/<goal>/seen.json`).
4. **Pre-render gates, locally, before any render:**
   `python tools/shorts/run.py PLAN OUT --footage FOOTAGE --pre-only` (voice and timing, footage and made plates, then pregate.py, which renders the take and measures every frame)
   (or `run.py PLAN OUT --footage FOOTAGE --pre-only` once windows are set). It speaks the lines, checks every word comes back from a speech recogniser, lays out the timing, fetches the originals, and runs the footage gates. Read `OUT/pregate.json`; look once at `OUT/footage_sheet.png` only to confirm each picture shows what its line says. Fix the plan until it passes. A FAIL never goes to render.
5. **Render on GitHub's free machines:** list the plans in `tools/shorts/queue.json` and push. `.github/workflows/shorts-render.yml` renders one video per job, up to 20 at once, runs the post-render gate, and checks repeats across each goal. Results are run artifacts (`video-<id>`): the mp4, `contact_sheet.png`, `footage_sheet.png`, and the gate JSON. Do not keep a session waiting on a render; come back when it is done.
6. **Post-render gate:** read `postgate.json` (the workflow's summary table shows all videos). One review of the contact sheet for faults visible on a phone. Then the owner gets one sheet per goal with its videos.

## Hard limits on effort (the owner's priority)

- At most **one re-render per video**. If a video would need a second, stop and report why.
- **Fix the template or a gate, not the video.** If a fault could recur, the fix goes in `template.json`, a gate script, or this skill, so the next video doesn't need it.
- **Scripts measure; you don't inspect pixels.** Look at a footage sheet once, at a contact sheet once.
- **Research and scripts per goal, not per video.**
- Small AI costs only from the existing budget, and report them. No new paid services.

## Lessons from the pilot (Dec 9)

- NASA's polar and space visualisations are mostly pure black; under the no-black rule, pick sunlit spans (the framing tool finds them) or another source. A story whose subject is the shadow (polar ice) has no usable footage yet.
- NASA's Moon Base updates are full of partner logos (Intuitive Machines, Astrolab, Lunar Outpost, Firefly); the OCR gate finds them. Concept shots also often carry a small "Animation" bug in a corner; centred windows avoid it.
- Agency compilations hide dissolves and inset pictures inside spans. The structure gate catches dissolves; a slowly fading inset can still slip through, so the one look at the footage sheet checks for it.
- Phone clips are stored on their side with a rotation tag; `probe` turns them (the Artemis II Earth-set clip is vertical).
- `scan.py` thumbnails of a rotated file were squashed before this fix; rescan if in doubt.

## Writing rules that the gates cannot check

- Every claim from the goal's facts, a post's sources, or the footage owner's own description. Keep qualifiers ("fake Moon soil", "in mice", "planned", "in a lab").
- A picture of something not yet real needs its line to say so while it is on screen ("would", "plans to", "concept").
- Footage of a different experiment never sits under a line about a specific study unless the line is also true of that footage (for example "labs are melting fake Moon soil" over NASA's own melt test).
- Hook: one concrete fact (a number anyone can picture, a date, a named thing), at most 10 words, bold but true, makes sense to a stranger.
- No sentence over 12 words. Say the reason. "It" and "there" have their noun in the sentence before.
- The end is forward-looking and fits the goal; the catch may come before it, never after. No ask of any kind (donate, follow, share).
- Numbers in `say` are written as words (the recogniser must hear them as written); use `show` to display digits in the subtitles.
- Credits: each source's credit as the agency states it; the plan lists them (placement in the app is still an open decision).

## Footage rules that the gates enforce

- Real resolution: the 9:16 window is at least 1920 source pixels tall at every point of its move (never enlarged). 1080p landscape footage cannot be used.
- One take: no hard cut anywhere; legs join only by a dissolve of at least 0.75 s inside a camera move; no cut or overlay change inside a source's span; no logos or burned-in text; no black or flat frame (every frame, after the grade); a bright full first frame; at most one graphic.
- Stills only for made pictures (renderings), always with a move.
- Light matches across a cut (mean brightness within ×2), a warning.
- A limit the owner has not settled (so far only real black space sky, in real crew footage) may be passed to the owner with `"accept": {"black": "reason"}` on that one leg: it shows as OWNER DECISION NEEDED on both sheets and must be named in the hand-over. Never use it to get round a settled rule.
- Lengths: 20–25 s, one take; the hook spoken by 1.0 s and finished by 3.0 s; the peak starts at 50–70%; the last word ends 0.5–1.5 s before the end.

## Tools (all in `tools/shorts/`)

| Script | Does |
|---|---|
| `run.py PLAN OUT [--footage DIR] [--goal-dir DIR] [--pre-only]` | the whole chain for one video |
| `voice.py PLAN OUT` | Kokoro voice, speech check, word timings, layout → `plan.resolved.json` |
| `fetch.py PLAN FOOTAGE` | exact originals (SVS API, NASA library `~orig`, direct URLs); spans of very large files |
| `autoframe.py PLAN FOOTAGE [OUT] [--all]` | picks each `"crop": {"auto": true}` window by measurement: least black and flat, no text, most detail |
| `pregate.py PLAN OUT FOOTAGE` | renders the take and runs every pre-render gate on it; `footage_sheet.png` (a graded frame every 1.5 s, and each leg) |
| `take.py OUT FOOTAGE` | the one take: every leg's plate under its camera path, recipes, hidden dissolves, the graphic; 1080×1920 at 24 fps (pregate.py runs it) |
| `../shorts-lab/make_video.py` | assembly: cuts, narration, subtitles, score, loudness (unchanged look) |
| `postgate.py VIDEO OUT [--goal-dir DIR]` | final checks and `contact_sheet.png` |
| `scan.py URL OUT.png [--every S]` | a candidate's frames and cut times, read over the network |

Local setup: `pip install -r tools/shorts/requirements.txt`, plus `ffmpeg` and the Inter fonts (`fonts-inter`). The voice and speech models download on first use (`~/.cache/kokoro`, `~/.cache/huggingface`).

## Handing over

Send the owner, per goal: the contact sheets and the videos (`SendUserFile`), and say plainly what is still wrong, including warnings you chose to accept. Update `docs/shorts/PROGRESS.md` with what was made and measured. Nothing is published, and no video goes to R2 or the app, until the owner says so.
