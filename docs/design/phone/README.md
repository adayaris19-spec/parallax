# Phone layout fixes (Dec 27 2026)

Branch `claude/phone-fixes`, from `main` at px-v90. The cache is set to px-v92, because px-v91 belongs to the stories chat; take the next free number at PR time. Not merged.

## Fixed
- **Crossovers → Globe on phones.** The globe was squeezed into a column on the left, with tiny labels and the pair detail in a narrow column on the right.
  - **Cause:** `.webwrap:has(.gwrap)` (two columns) came after the phone rule and overrode it.
  - **Now:** the globe is full width and cropped to the sphere, so it is drawn about 40% larger.
  - **Labels:** larger (about 12–14 px on screen), shown only for the 6 most-linked goals plus the selected pair, and pointing into the globe so the edges don't cut them off. The rest appear when you tap a line.
  - **Detail:** the pair detail sits under the globe, full width.
- **Plus on phones.** There is now a small "Plus" chip next to search in the top bar, filled when you're on Plus. The bottom bar stays at four tabs.

## Audit at 390 px (Plus tabs, feed, goal page, ideas)
- No horizontal overflow, apart from the story strip, which scrolls sideways on purpose.
- The problem field labels on goal pages are about 10 px mono. They are small but readable, and were left as they are.
- The calendar shows one month column at a time, with the next one peeking in. It works.
- The Plus overview, the stats grid and the watchlist fit.
