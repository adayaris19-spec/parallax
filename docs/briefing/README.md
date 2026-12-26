# Goal briefing

Five cards opened from the top of each goal page ("Briefing · 30 s"). Asked for by the owner on Dec 26, replacing the AI intro videos. It's a calm fact sheet, separate from stories (which are news): the same five beats on every goal, big numbers, a progress bar, adaptive glass in light and dark, phone first.

| # | Card | Where it comes from |
|---|---|---|
| 1 | **The goal**: a real photo, the goal and one line | `dream` (curated); photo: the goal's best checked wide post photo |
| 2 | **Why it matters**: one big number | `why` {value, label, source, url} (curated, every number sourced; the source chip opens it) |
| 3 | **Where we are**: problems solved of total, years at today's pace, research momentum | live: the goal page's own data (source chip: Parallax's map and how it works) |
| 4 | **What's in the way**: the biggest bottleneck, with a real photo or a diagram of the goal's problems | live: `goals.bottleneck_key` and its node; photo: a checked photo from a post about that problem, else a diagram |
| 5 | **What's being done about it**: 2–3 named efforts on that exact blocker, each with a source; "No funded effort targets this yet" when there are none; public grant and trial records only where checked as on-topic; Follow and Support (Every.org) | `efforts` (curated, tied to the bottleneck's key), `records`; live: node_evidence, team listings |

- **Curated facts:** `setup/goal-briefing.json`, which the site loads directly. No database change and no deploy are needed. Researched and link-checked Dec 26 for all 26 goals.
- **Photos:** the goal's own post photos, already through the media function's gate.
- **No AI images**, ever. When no photo passes:
  - card 1 uses the goal-tinted glass
  - card 4 shows a diagram of the goal's problems as dots, with the bottleneck ringed

## Final screenshots (Dec 26, all 26 goals live from the repo file)

- **Phone** (goal page, then cards 1–5):
  - `final-moon-base.jpg`, `final-end-malaria.jpg`, `final-mars.jpg` (light)
  - `final-fusion.jpg`, `final-useful-quantum-computing.jpg` (dark)
- **Desktop:** `final-desktop.jpg`, Coral reefs in light and TB in dark, cards 1 and 5.
- **Recording:** `briefing-malaria-swipe.gif`.

## Weak cards

- **No checked photo for card 1** (glass cover instead): cure-hiv, restore-sight, room-temperature-superconductors.
- **Card 4 shows the diagram for 25 of 26 goals.** Only coral reefs has a checked photo from a post about its bottleneck.
- **Only 1 sourced effort:**
  - mars: NASA NIAC CREW HaT, a 2022 concept study
  - room-temperature-superconductors: the University of Houston pressure-quench method, shown on non-hydride materials
- **Efforts that rest on company claims, animal studies or early lab work** (noted by the researchers):
  - brain-computer-interfaces: Axoft and Paradromics have animal-only durability data.
  - cure-hiv: both efforts are published lab assays.
  - end-depression: both efforts come from the same Stanford lab.
  - slow-aging: the TAME trial's start is unconfirmed.
  - solid-state-batteries and restore-sight: company-reported results.
  - cancer-blood-test and cure-type-1-diabetes: animal studies.
  - useful-quantum-computing: IBM Starling is a 2029 plan.
- **"Why" numbers that are second-hand or debatable:**
  - fusion: 81.5% from the Energy Institute, read through a secondary site, because the IEA page was blocked.
  - grid-storage: the pledge figure via Ember.
  - useful-quantum-computing: the RSA-breaking number is an estimate, not a result.
  - mars: a radiation dose, the stakes rather than the benefit.
- **Five source links answer 403 to automated checks** (the researchers loaded them): Broad Institute, IAVI, Form Energy, EIA and The EV Report.
- **Parallax's own copy is out of date in places** (it's in the goal-why and intro text, not the briefing):
  - depression: 280M → 322M
  - organ waitlist: 17 a day → 13
  - HIV: 40M → 41.0M
  - hunger: 700M → 645M
  - TB deaths: 1.25M → 1.13M
  - malaria deaths: ~600K → 634K
  - TB blocker text calls BCG revaccination "promising", but a 2025 Phase 2b trial found no protection

## First mockups (Dec 26; replaced by the files above)

Photos in the mockups are already-checked photos from each goal's posts. Moon base and Fusion had no checked photo of their blocker, so card 4 shows the diagram. Once deployed, the media function picks the briefing's own photos.

Open points:
- Card 5 shows grant titles as the public records word them, e.g. "Purpose: sea ventures will be awarded…". They're accurate, but clunky.
- The IEA link answers 403 to automated checks and should be opened once by hand.
