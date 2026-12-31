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

## v3 mockup (Dec 31): "show about 20% more"

- `v3-mock-390.png`, `v3-mock-1024.png`: the mockup. Its source is `v3-prototype.js` / `v3-prototype.css`, which override `plusVisitor` on the live page for the screenshots.
- `v3-stack-candidates.png`: the three Stack cards on offer (A post 472, B post 463, C post 462).
- **Stack**: the example card, with the deep dive's "What happened" open beside it and the rest locked.
- **Widgets**: the real widgets on a data snapshot. Live at Large (Mars photos), What would $X unlock (the slider works), CO2 (scrub the record), Number of the day. Then 3 locked shapes.
- **Crossovers**: the web of the top keystone's 6 goals, readable, with the real link counts between them. Then the example keystone ("Cut launch costs enough to send cargo every window", 6 goals) and an example ripple (post 369, @MoonBase into @Mars). Both are recomputed from the public crossovers and nodes tables with the terminal's rules, which also give 42 keystones and 189 links.
- **Calendar**: 3 items. The promise (id 17) is real. The trial readout and the launch are **[TEST FIXTURE]** until Plus sends real rows (not readable with the anon key).

## v4 mockup (Dec 31): personalisation as the spine

- `v4-mock-390.png`, `v4-mock-1024.png`; source in `v4-prototype.js` / `v4-prototype.css`.
- **Hero**: "Your Parallax: built around the goals you pick." with a goal picker. 3 goals are on: @Mars, @MoonBase and @CancerBloodTest. Tapping a goal only toggles its highlight; nothing is saved.
- **"Yours" lines**: each section has one, and each states a feature that exists today.
- **Examples**: all on the picked goals.
  - Stack card: post 472, @CancerBloodTest.
  - Widgets: Live on @Mars; Number of the day on @MoonBase.
  - Crossovers: @Mars and @MoonBase share 19 problems.
  - Calendar, all real, in date order:
    - Checked: the Ares I promise check (post 462), as the "checked when they arrive" example.
    - Trial readout NCT06319196 on @CancerBloodTest, readout expected Feb 2027.
    - The Artemis III launch (@MoonBase, no earlier than June 2027).
    - Promise 5 (@Mars, due 2028, pending).
- **"Just yours"**: Since your last visit, Your streak ("Days in a row you checked in, and your best run."), and Make your call.
- **End heading**: "Your Parallax, every morning."

## v5 mockup (Dec 31): the real member components

- `v5-mock-390.png`, `v5-mock-1024.png`. Source: `v5-prototype.js`, `v5-prototype.css` and `v5-data.js`. `v5-data.js` builds the example Crossovers data from the public tables.
- **Stack**: post 463 (Artemis III on the pad, NASA photo). The hero picks are @MoonBase, @Mars and @EndAlzheimers.
- **Widgets**: the real widgets, plus "+ 9 more", which names the rest of the YP_WIDGETS catalogue.
- **Crossovers**: the real member room (`mapRoom`): the Your goals / All goals toggle, the globe web with #286 labels, the shared-problem panel, one keystone and one ripple. It is fed a fixed example dataset built from the public tables with the terminal's rules. Counts are real: 13 keystones on these goals, 42 in all, 39 ripples.
- **Calendar**: the real member Timeline (`timeline`), with its toggle and the Timeline / List view, on 3 example items. The member-only actions are hidden.
- **Labels**: just "Example".
- **Name (owner, Dec 31)**: "Your Parallax" everywhere on the visitor page and in the visitors' nav. The CTA reads "Get Your Parallax · $15/month", and the locks read "…, in Your Parallax". "Plus" stays only in billing and legal.
