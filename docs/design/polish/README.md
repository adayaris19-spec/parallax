# Polish pass (Dec 28 2026): same look, sharper

The brief: keep today's layout, colours, fonts and structure, and only refine. Someone who uses the site daily should think "it looks sharper", not "it changed". The work goes page by page, with one PR per one or two pages.

## PR 1: home/feed and the goal page
**Found** (automated audit plus a visual check at 390, 1000 and 1280 px, light and dark):
- **Corner radius:** six different values on cards of the same level (14, 16, 18, 20, 22 and 24 px). For example, "Right now" was 24, the readout 18, the problem map 22, and the idea of the day 18.
- **One-word last lines:** headlines ending on a single word ("…later.", "…liability", "…spin", "…1,088").
- **Squeezed label:** the "WHY IT'S STUCK" label sat directly under the paragraph above it, with no space.
- **Card inside a card:** the Support section's two options were bordered cards inside the bordered Support card.
- **Clean already:** no double borders, a consistent 34 px button height, no new contrast problems in dark mode, and story circles fixed in #216.

**Fixed:**
- **Radii:** 20 px for every card (Right now, Support, readout, problem map, idea of the day, posts, since strip, movers, promise timeline, posts strip, Plus cards). 14 px for every block inside a card (cost box, ways, rows, links, verdict box, countdown, backing split). Feed row cards stay at 16 px.
- **Text wrapping:** headlines are balanced (`text-wrap: balance`), so they don't end on one word, and paragraphs use `text-wrap: pretty`.
- **Label spacing:** "Why it's stuck" now has air above it.
- **Support options:** the two options are soft tinted panels without a border, so there's no box inside a box.

**Feed-row treatment on the goal page** (the owner's Dec 28 clarification: use the Ron Design Lab learnings inside today's look):
- **Dot kickers:** section labels such as Why it matters, What it would take, Support this goal, Two ways to help and Latest get a 6 px dot. It's accent blue, or red on "Right now".
- **Light numerals:** the readout figures (0 of 26, 15–35 yrs), the cost figures and the giving total use the light display weight (Geist 300, which is now loaded).
- **Hairlines:** the "What it would take" rows are on thin dividing lines instead of three boxed cards.

Screenshots (before and after, light and dark): `feed-phone.png`, `feed-ipad.png`, `feed-desk.png`, `goal-phone.png`, `goal-ipad.png`, `goal-desk.png`.

Next: Plus, then Ideas and Challenges, then Your Parallax.
