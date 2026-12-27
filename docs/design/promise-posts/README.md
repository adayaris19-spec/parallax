# Promises timeline and posts strip (Dec 28 2026)

Branch `claude/promise-posts-visual`, from `main` at px-v97. The cache is px-v98. Not merged. Front end only, $0, no AI.

## 1. Promises timeline (goal → Promises)
- **What it shows:** one row per promise, a line from the year it was made to the year it's due, coloured by verdict (kept, partly, broken, not due yet), with a dashed "Now" line and a year axis. Tapping a row scrolls to that promise's card and highlights it briefly.
- **Where it goes:** under the four-number board, above the cards.
- **Visual only, no toggle.** It adds to the cards rather than replacing anything. The pattern (when promises were made, how far ahead they reached, which came true) reads at a glance and is hard to see from text. The cards stay, because the promise wording, the verdict and the sources must stay word for word.
- **Data:** `made_year`, `due_year` and `status` from the promises already on the page.
- **Rules:** it shows only when there are 2 or more promises, and has an aria-label for screen readers.

## 2. Posts strip (goal → Posts)
- **What it shows:** the last 12 weeks (Monday to Sunday, UTC+1), with advances (including solved) as bars going up and setbacks going down, plus the 12-week totals.
- **Interaction:**
  - Tapping a week shows only that week's posts and resets the kind filter to All. "Show all weeks" undoes it.
  - Empty weeks are disabled.
  - The tap targets are 44 px tall.
- **Visual only, no toggle.** It sits above "The one to read" and replaces nothing; the posts list is the text. Momentum over weeks can't be read from a list of 50 posts.
- **Data:** the goal's posts already on the page (`kind`, `created_at`). Promise checks and bottleneck posts aren't counted in the bars, but they still show in the list.

## Checks
- Moon base, light and dark, at 390 px and on desktop.
- 0 JS errors.
