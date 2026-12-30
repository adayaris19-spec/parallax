# Plus for visitors: mockup (Dec 30)

Mockups for the Manager and the owner to approve before anything is built. No app code has changed.

- `mock-390.png`, `mock-1024.png`: the page signed out, at phone and iPad landscape widths.
- `mock-390-deepdive.png`: the sample after one Got it (3 → 2 cards), with "…" open on a real card.
- `before-1024.png`: the visitor page today.
- `prototype.js` / `prototype.css`: the mockup's source. It was injected into the live page for the screenshots. It reuses the member Stack (`ypStack`), the widget grid (`ypGrid`) and the goal web, all with public data only.

## What is real and what is not

Everything shown is live public data at the time of the screenshot, with two exceptions:
- The two keystone titles are marked **[TEST FIXTURE]**. Visitors get only the keystone count today.
- The calendar's two visible items are the visitor preview's real catalysts: date, goal and kind. Visitors get no titles.

## Sections

1. Hero: the tagline, the price from the server, the year price only if the server sends it, and one CTA.
2. Your morning stack: the real Stack for 3 sample goals. Swipe, Got it, Keep and "…" all work. The sample never saves.
3. Your home screen: 6 real widgets at mixed sizes (Live M, Number of the day S, Promise record S, What would $X unlock M, New idea S, CO2 S).
4. Crossovers: the real goal web and its real totals, then 2 named keystones and the rest gated.
5. Calendar: the real total, the first 2 items, and the rest blurred and gated.
6. The CTA again.
