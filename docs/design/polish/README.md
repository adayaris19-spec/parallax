
## PR 2: Ideas (and Challenges)
**Found:**
- **Ideas → All goals → Most promising:** a 2-column grid of identical cards. Nothing has been judged yet, so the newest goal (@CleanOrbits) filled the page.
- **Repeated text on every card:** each card repeated the avatar, @handle and problem line (the same problem 3 times in a row), plus "Be the first to judge it".
- **Challenges:** runs of 3–4 cards from one goal (@CleanOrbits ×4, @HumanoidRobots ×3).

**Fixed:**
- **One featured idea at the top:** the most-judged idea, or the first to judge when none is judged yet. It shows the goal, the problem, its pitch, the first-test cost and "Judge it →".
- **Grouped by problem:** each problem appears once (avatar, @handle, the problem in plain words), with its ideas as compact rows underneath. Each row has the title, the cost and, once judged, "N/M worth testing". On wide screens the groups sit in two columns on hairlines.
- **Mixed goals:** "All goals" takes at most 2 problems per goal per round, so a new goal can't take over. A single goal's page and "Newest" keep their own order.
- **No repeated nudge:** "Be the first to judge it" now appears once, as a quiet line above the list ("Nothing here has been judged yet…"), instead of on every card.
- **Challenges:** never more than two cards in a row from the same goal. The rest of the order (most takers first) is unchanged.
- **No green.** Same cards, fonts and colours otherwise.

Screenshots: `ideas-phone.png`, `ideas-ipad.png`, `ideas-desk.png`, `chal-phone.png`, `chal-ipad.png`, `chal-desk.png`.

### PR 2, made visual (owner: "still boring, too much text, no visuals")
All visuals come from real assets and data, with nothing decorative posing as data. Each change notes its reference (see `docs/design/rdl-notes.md`).
- **Ideas, featured cards** (ref: Swish, glass data over a real photo; Geotab, one big light numeral): up to three cards from different goals.
  - Each card has the goal's own photo behind a scrim, the idea title, and the problem line.
  - A glass footer holds the first-test cost as a big light numeral, a cost scale bar, and "Judge it →" (or the worth-testing ring once judged).
  - On phones the cards are a swipe row.
- **Ideas, problem groups:** the goal's photo as a 44 px thumbnail, plus a 3 px line in the goal's colour so the eye can scan by goal. The hue is shifted away from green, per the Ideas rule. The @handle is mono meta and the problem is the bold line.
- **Ideas, costs as visuals:** each idea has a small log-scale bar ($500 to $10M) next to its range, so cheap and expensive ideas read at a glance.
- **Ideas, judging:** once judged, a small accent ring with "N/M worth testing". Titles are clamped to 2 lines.
- **Challenges, featured cards:** three featured challenges with the goal photo (a swipe row on phones).
  - Each card shows the goal's photo as a thumbnail, and the time needed as a four-step meter taken from the challenge's own size (a day / a few days / weeks / a month).
  - Takers show as a light numeral. Challenges have no difficulty field, so there is no difficulty chip: that would be invented data.
