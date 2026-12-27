# Text | Visual on the Plus overview (Dec 28 2026)

Branch `claude/text-visual`, from `main` at px-v96. The cache is px-v97. Not merged.

## The owner's decisions, as built
- **Visual only** (no switch). The big number stays on top:
  - Problems solved: a dot grid, one dot per problem, the solved ones filled.
  - Last 30 days: a split bar of setbacks and advances.
  - Promises kept: a share bar.
- **Text only:** Catalysts ahead and Crossovers (the Crossovers tab is already the visual).
- **Per-card Text | Visual toggle**, a small segmented control in the card header. Each card's choice is remembered on the device (`localStorage` `px.tv`), and Text is the default.
  - Weekly brief: advances and setbacks per goal, last 30 days.
  - Calendar: due this month, then by year. Many promises are dated only by year, so years are the honest unit.
  - Goal index: one status bar per goal (solved, moving, blocked, barely started).
- **Phones:**
  - Lists show 8 rows plus "Show all N".
  - Labels are 11 px or more.
  - The toggle buttons have 44 px touch areas.
  - The four stat cards read in a 2×2 grid at 360 px.

## Back end: no change needed
Subscribers' terminal response already includes `goals[]` with `advances30` and `setbacks30` for each goal. `kpis.advances30` and `kpis.setbacks30` are sums of those same rows (`setup/functions/terminal/index.ts`, around lines 206 and 249). The bars and the totals therefore always match, and there is nothing to deploy.

Visitors get `goals: []`, and the toggles only exist on the subscriber overview. Visitors see the three visual stat cards, which are built from the public `kpis` they already get. The teaser rules are unchanged.

## Screenshots
The screenshots use subscriber data assembled for the test, because a visitor can't load the full data:
- Per-goal rows: built from public posts and problems.
- Calendar: the visitor preview's readouts, plus pending promises by due year.
