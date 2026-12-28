# Goal page polish, subtractive (Dec 28 2026)

#217 was dropped, because every change added something. This pass starts from what's live (px-v121) and only takes things away or snaps them to a system. Same layout, same hero, no new rows.

## Measurements at 390 px (Moon base, light; dark is identical)
| | Before | After |
|---|---|---|
| Page height | 6,262 px | **6,204 px** (−58) |
| First-screen words | 94 | 94 |
| Font sizes used | 19 (10.5–34 px) | **7** (12.5 · 14 · 14.5 · 16 · 22 · 28 · 34) |
| Text colours used | 13 | **9** (white and two whites in the hero, ink, muted, accent, red and gold status, dark button text) |
| Mono uppercase labels | 26 | **0** |

## Changes (none adds height)
- **Labels:** sentence case at 12.5 px semibold in muted grey, instead of 11 px mono capitals. For example "Problems solved", "Why it matters", "What it would take" and the problem-map chapter labels. (Ref: rdl-notes "list row": small calm meta, not shouting labels.)
- **Text sizes:** snapped to 12.5 (meta), 14.5 (UI and secondary), 16 (lede) and 22/28/34 (display).
- **Text colours:**
  - Hero greys reduced to two (white 86% and white 62%).
  - Secondary paragraphs use ink; muted is for meta only.
  - The red "Right now" label is now muted grey; red stays for status chips.
- **One card style:** hairline border, a 20 px radius, no drop shadow; 14 px for inner blocks.
- **Goal photo:** the scrim is lighter on the right, where no text sits, so the photo shows more. The title stays legible on the left.
- **Headlines:** balanced, so they no longer end on one word.
- **Feed fix:** "24problems mapped" now reads "24 problems mapped".
- **Kept from #217:** only the radius cleanup, balanced headlines and the typo fix. The gauge, promise row, scale bars, grain and hover lift are dropped.

**Screenshots:**
- `goal-phone-first-screen.png` (the first screen at 390 px, before/after, light and dark)
- `goal-phone-full.png`
- `goal-ipad.png`
- `goal-desk.png`
