# Plus for visitors: mockup v2 (Dec 30, owner's brief of 19:19)

These mockups are for the owner to approve before anything is built. No app code has changed.

- `mock-390.png`, `mock-1024.png`: the page signed out, at phone and iPad landscape widths.
- `before-1024.png`: the visitor page today.
- `prototype.js` / `prototype.css`: the source of the v2 mockup, which was injected into the live page for the screenshots.
- `v1-*`: the first version, a full working sample. The owner asked for less ("they could just be happy with that and not buy it").

## What the page gives away

- **Example set**: real, sourced and labelled "Example". It is fixed, so it doesn't change daily:
  - Stack card: post 372, "Human neurons reveal a protein behind APOE2's protection against Alzheimer's" (@EndAlzheimers, 24 Dec 2026, Nature Communications, peer reviewed), with its photo and credit. It is static: no Got it and no Keep, and the "…" row reads "Deep dive with Plus".
  - Calendar item: promise 17, @GridStorage, made in 2017 and due in 2027, quoted with its source paper.
- **Live counts** (they sell without giving content away):
  - "N new cards today across Parallax": posts of the Stack kinds in the last 24 hours (6 at the time of the screenshot).
  - "189 links between goals" and "42 keystone problems" (crossover_totals).
  - "54 trial readouts and promises ahead" (catalysts_total).
  - "16 widgets": the YP_WIDGETS catalogue.
- **Look only, no readable content**:
  - 3 widgets at mixed sizes (Live M, Number of the day S, CO2 S): labels shown, content blurred.
  - The goal web as a blurred silhouette, with no names or ripples.
  - 2 locked cards peeking behind the example, and 2 blurred calendar rows.
- **CTA**: one CTA, "Get Plus · $15/month". "Or $150 a year" appears as plain text, and only when the server sends year_price.

## For the build

- **Widgets**: render the widget shells from the example set, without data in the DOM. The mockup blurs real public data with CSS, which is only good enough for a screenshot.
- **Example set**: store it as a fixed object (post id 372 and promise id 17, or a copy of their fields), so it never changes with the live feed.

## Built (PR)

`built-390.png` and `built-1024.png` show the page as shipped in `index.html`: `plusVisitor()` and `plusVisitorWire()`, with the fixed example set in `PV_EX`. The approved trim:
- **Stack**: one example card ("Example · from Dec 2026"), with 2 locked cards behind it.
- **Widgets**: 2 readable example widgets (Number of the day, CO2), each with its source. The other 4 are label-only shapes with no data in the page.
- **Crossovers**: the web as a silhouette, with the counts.
- **Calendar**: 2 example promises, then a locked row.

All visitor routes (`#/plus/feed`, `/crossovers`, `/calendar`) show this one page.
