# Scaling the short videos: plan (Dec 8, 2026)

The Moon base reel took a week: about 56 renders and 32 review rounds. At that rate, 6 videos for each of about 30 goals is not possible. This plan is how we get from one video a week to several goals a day: each video right the first time, at the same quality, on far less usage.

## Owner's decisions (Dec 8)

1. **Bar:** scripted hard checks, one review for faults visible on a phone, then the owner's approval. Not "until nobody can find anything".
2. **Method:** real agency footage (NASA, ESA, NOAA, USGS, NIH and the like) is the default. Re-lighting or compositing is used only where no footage of a moment exists.
3. **Workers:** parallel Claude sessions are allowed. They share one weekly usage limit, so each video must need little Claude time.
4. **First time right:** "we cannot afford to make mistakes on those videos, because then that's just gonna take like double the usage." Minimize usage without lowering quality.

## Why the Moon base reel cost so much (do not repeat)

- **One-off method:** custom re-lighting of one NASA shot. About 2,000 lines of code and hundreds of settings, none of which carries over to another goal.
- **Pixel-level bar:** each round found smaller faults (single dots, 2-level colour shifts), and fixes caused new faults.
- **Slow renders:** 4 h a render on one 4-core machine, one at a time (a second render ran out of memory).
- **Usage:**
  - Two reviewers took 350–420 thousand tokens each, every round.
  - The week ended on the weekly limit.

## How each video gets made right the first time

1. **The look is locked once.** A pilot is approved by the owner and becomes a fixed template: structure, type, grade, voice, score, mix. Every later video fills the template; no video invents its own look.
2. **Mistakes are caught before rendering, while they are cheap.** For each video, before anything renders:
   - the script, with every claim tied to a source;
   - the shot list;
   - a footage sheet: frames from each chosen clip at its in-point and out-point.

   Scripted gates check the footage sheet: real resolution (no enlargement over 1.0x), no logos or burned-in text, no black frames, and clip length that fits the line. One short look confirms that each picture shows what its line says.
3. **Rendering spends no Claude usage.** Renders run on GitHub's free machines (`.github/workflows/`), many at once, with no session kept waiting.
4. **The finished file is checked by a script, not by a person.** One gate script checks:
   - black or flat areas;
   - loudness;
   - caption fit and timing;
   - length;
   - frame-to-frame flashes;
   - repeated clips across the goal's videos.

   It writes a one-page contact sheet.
5. **Then one review of that sheet,** with a fixed checklist, only for faults visible on a phone. One pass, a light model.
6. **The owner approves a goal at a time:** one sheet with its 6 videos.

## Usage rules

- **Small focused sessions.**
  - One worker session takes one batch of goals with a written brief, and starts fresh: a long session re-reads its whole history at every step.
  - Handoffs are files in the repo, not conversation.
- **Research once per goal.**
  - The goal's sources and footage list (`goal_clips`) are found once and reused by all 6 of its videos.
  - The 6 scripts are written together, so the videos don't repeat clips or angles.
- **Scripts do the work.** Measurement, checks and assembly are deterministic scripts; Claude writes the script and picks the footage, and does not inspect pixels.
- **Model per job:**
  - the strongest model for the template, the pilot and anything new;
  - lighter models for routine steps that the gates check afterwards.
- **No review loops.** If a video fails a gate, the fix goes into the template or the gate, so the next video doesn't need it.
- **A cap per video:** at most one re-render. A video that would need more is stopped and reported, not iterated.

## Build order

1. **Finish the Moon base reel.** Render 57 moves back toward the realistic look of render 32 and keeps the physics fixes. Then one check and lock. (In progress, branch `claude/shorts-system`.)
2. **Template and gates** (branch `claude/shorts-pipeline`). Built Dec 9; see `PROGRESS.md`, "Production pipeline and pilot":
   - **Video plan format.** Extend `tools/shorts-lab/make_video.py`'s plan JSON: lines, shots, sources, credits.
   - **Footage fetcher.** It reads the plan and downloads the exact originals: NASA SVS by its API, NASA images `~orig`, NOAA, USGS.
   - **Pre-render gates** and the footage sheet.
   - **Render workflow** on GitHub's free machines: one video per job, many jobs at once.
   - **Post-render gate script** and the contact sheet.
   - **The skill** `.claude/skills/parallax-shorts/`, with the rules from `RULES.md` and `SUMMARY.md` section 5.
3. **Pilot:**
   - the Moon base's other 5 videos (its sources are known);
   - one video for a goal that isn't about space, coral reefs (NOAA and USGS publish public-domain footage), to prove the method there.

   The owner approves the look; it is then locked.

   Status Dec 9: 5 of 6 rendered and passing the gates, sent to the owner; Moon base 3 (polar ice) blocked by the no-black rule. Waiting for the owner's verdict on the look.
4. **Fan out:**
   - Worker sessions take batches of goals.
   - The coordinator checks gates and sends one sheet per goal.
   - Nothing goes live without the owner's go-ahead.

## Open points

- **Goals with little free footage** (malaria, HIV, some medicine) need their source lists early. A goal may need graphics-led videos (maps, charts, timelines) where footage runs out.
- **Credit line placement** for agency footage (from `DECISION.md`).
- **Throughput** is unknown until the pilot is measured.
