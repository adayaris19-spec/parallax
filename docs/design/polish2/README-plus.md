# Plus polish, subtractive (Dec 28 2026)

Measured at 390 px, Plus overview as a visitor (light; dark is identical):

| | Before | After |
|---|---|---|
| Page height | 2,799 px | **2,586 px** (−213) |
| First-screen words | 95 | 95 |
| Font sizes | 13 | **7** |
| Text colours | 7 | **6** |
| Mono uppercase labels | 10 | **0** |

## Changes
- **Removed:** the blurred placeholder lines in the locked cards, which read as "still loading". (Ref: rdl-notes "empty state": one quiet line, no fake content.)
- **Labels:** sentence case at 12.5 px semibold in muted grey ("Problems solved", "The weekly brief"…) instead of 10.5 px mono capitals.
- **Text sizes:** snapped to 12.5 / 14.5 / 16 plus the display steps. The page title moves to the existing 34 px display step (QA asked for a bigger title; the removed placeholders more than pay for it).
- **Colours:** body copy in ink instead of a third grey.
- **Ideas:** the goal chips fade at the right edge on phones, so it's clear they scroll. No height change.
- **Bottom bar:** I couldn't reproduce it covering content. At the end of every page, content clears the bar by 56 px. Mid-scroll, content passing under the translucent bar is by design. If QA has a specific screen, I'll fix that one.

**Screenshots:**
- `plus-phone-first-screen.png`
- `plus-phone-full.png`
- `plus-ipad.png`
- `plus-desk.png`
- `ideas-chips-phone.png`

## Proposed light trims (not built): QA's points 3 and 5
- **Plus:** the "What's inside Plus" box repeats the page subtitle. Dropping its lede would save about 150 px and 28 words on the first screen.
- **Home:** shorten the 40-word intro to one sentence, and let the "Free to read" note go. One focal point: the headline, with the three tilted cards made smaller or turned into one.
