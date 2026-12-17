# Three technical styles on the live layout (Dec 17 2026)

Owner, Dec 14: "this is scientific, futuristic, and like somewhat serious and technological and i feel like none of the designs are communicating this." They disliked style 3 (Sky) of the previous five.

These three keep the live layout and content. Each one says "serious science and technology" through how real technical tools look: monospace readouts, grids, rulers, registration marks, and restrained colour with one signal accent. Every style is a stylesheet loaded over the live page together with `../reframe/base.css`, which removes the live colour glow and glass. Nothing is applied to the app.

The comparisons are in `mockups/tech-phone.png` and `mockups/tech-desk.png`. The columns are live now · 1 · 2 · 3, and the rows are feed, goal (Moon base) and Ideas.

| # | Style | Feel | Type | Colour |
|---|---|---|---|---|
| 1 | Mission Control | A flight-operations console in daylight: a fine 32px grid, registration marks on every panel, segmented progress bars, numbered stat panels (K01–K04), uppercase monospace labels | IBM Plex Sans and IBM Plex Mono | White and graphite #0F1419, signal orange #C2410C (5.2:1) |
| 2 | Spectral Lab | A clean-room instrument panel: a blueprint grid, frosted panels with a fine cyan-to-blue edge, glowing thin progress lines, a live status light | Geist and Geist Mono | Cool white #EEF3F8, electric blue #1D4ED8 (6.0:1), cyan signal light |
| 3 | Observatory | A research instrument: pure white, measurement rulers along every panel, a thin light-spectrum rule under the header, square corners | Space Grotesk and Space Mono | White, deep navy #0A1030, indigo #2B2FD9 (8.4:1) |

All three are light, use free fonts, keep green out of Ideas, and pass WCAG AA contrast.
