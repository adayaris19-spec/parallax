# Five options on the original look (Dec 25 2026)

Owner: "I honestly liked the OG style of Parallax before any changes. I just want to tweak small things and include some elements like glass look and etc to make it look more futuristic and adaptable."

The base is the original page from before the redesign started (`index.html` at commit 6bb528b, Dec 10). Each option is a small stylesheet on top of that original, and options 2 to 5 build on the one before. Nothing is applied to the app.

The comparisons are in `mockups/og-phone.png` and `mockups/og-desk.png`. The columns are original · 1 · 2 · 3 · 4 · 5 light · 5 dark, and the rows are feed, goal (Moon base) and Ideas.

| # | Option | What changes from the original |
|---|---|---|
| 1 | Glass bars | Only the chrome: a frosted-glass top bar and search field, and on phones a floating glass tab bar with a soft pill under the active tab |
| 2 | Glass cards | 1, plus clearer glass cards with a light-catching top edge and softer depth, capsule buttons that press in slightly, and cards that lift on hover |
| 3 | Smoked glass | 2, plus the original dark goal panels become translucent smoked glass, so the photo shows through and they read as glass, not black |
| 4 | Precision | 2, plus quiet technical detail: monospace labels, larger tabular numbers, a faint measurement grid and a crisp focus ring |
| 5 | Adaptive glass | 3, tuned to follow the phone's light or dark setting the way iOS does, with glass that works in both |

Layout, content and behaviour stay exactly as in the original. The original already follows the phone's dark setting; option 5 makes the glass work well in dark mode too. If the owner wants the app always light, options 1–4 can be fixed to light.

## Round 2: variations of option 5 across every tab (Dec 25 2026)

The owner picked option 5, Adaptive glass, and asked for more options built from it, shown on the other tabs too. All five follow the phone's light or dark setting.

| # | Variation | What changes from 5 |
|---|---|---|
| 5A | Adaptive glass | Option 5 as it was (the owner's pick) |
| 5B | Tinted glass | A faint cool-blue tint in the glass, a deeper blur, and an indigo light under the active tab |
| 5C | Glass with depth | Soft coloured light far behind the page, so the glass has something to catch and the layers read as depth |
| 5D | Adaptive precision | 5 plus option 4's technical touches: monospace labels, bigger numbers, a faint grid, a crisp focus ring |
| 5E | Crisp glass | Lighter and sharper: less blur, hairline borders, flatter depth, a cleaner and more minimal feel |

The sheets are in `mockups5/`:
- `overview.png`: all five variations on feed, goal and Ideas, in light and in dark.
- `<a–e>-phone.png`: one variation on every tab (Feed, Goal, Watch, Ideas, Challenges, Plus and Settings), in light and in dark.
- `<a–e>-desktop.png`: one variation on Feed, Goal, Ideas and Plus, in light and in dark.
