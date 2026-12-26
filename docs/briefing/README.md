# Goal briefing

Five cards opened from the top of each goal page ("Briefing · 30 s"). Asked for by the owner on Dec 26, replacing the AI intro videos. It's a calm fact sheet, separate from stories (which are news): the same five beats on every goal, big numbers, a progress bar, adaptive glass in light and dark, phone first.

| # | Card | Where it comes from |
|---|---|---|
| 1 | **The goal**: a real photo, the goal and one line | `goals.briefing.dream` (curated) and `goals.briefing.photos.dream` (media function) |
| 2 | **Why it matters**: one big number | `goals.briefing.why` {value, label, source, url} (curated, every number sourced; the source chip opens it) |
| 3 | **Where we are**: problems solved of total, years at today's pace, research momentum | live: the goal page's own data (source chip: Parallax's map and how it works) |
| 4 | **What's in the way**: the biggest bottleneck, with a real photo or a diagram of the goal's problems | live: `goals.bottleneck_key` and its node; photo from `goals.briefing.photos.blocker` |
| 5 | **What's being done**: the largest grants and trials and any team on Parallax; Follow and Support (Every.org) | live: node_evidence (USAspending.gov, ClinicalTrials.gov), team listings |

- **Curated facts:** `setup/goal-briefing.json`, loaded by `setup/schema-briefing.sql`.
- **Photos:** `media` function, `POST {"briefing": "<slug>"}`, through the same quality gate as posts.
- **No AI images**, ever. When no photo passes:
  - card 1 uses the goal-tinted glass
  - card 4 shows a diagram of the goal's problems as dots, with the bottleneck ringed

## Mockups (Dec 26): Moon base, Coral reefs, Fusion

- `sheet-moon-base.jpg`, `sheet-restore-coral-reefs.jpg`, `sheet-fusion.jpg` (dark mode): the goal page, then cards 1–5, on an iPhone 13.
- `sheet-desktop.jpg`: the goal page and cards 1 and 3 at 1440 px.
- `briefing-fusion-swipe.gif`: swiping through Fusion.

Photos in the mockups are already-checked photos from each goal's posts. Moon base and Fusion had no checked photo of their blocker, so card 4 shows the diagram. Once deployed, the media function picks the briefing's own photos.

Open points:
- Card 5 shows grant titles as the public records word them, e.g. "Purpose: sea ventures will be awarded…". They're accurate, but clunky.
- The IEA link answers 403 to automated checks and should be opened once by hand.
