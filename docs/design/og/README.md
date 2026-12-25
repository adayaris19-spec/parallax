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
