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

### Stronger pass (owner: "I want to see differences, but nothing major like the layout")
The layout and every element stay in place. What changed, with the Ron Design Lab reference for each:
- **Goal hero** (Vexto telemetry's dark panels):
  - a deeper vignette over the photo and a uniform photo grade
  - a larger, tighter title (up to 68 px)
  - the readout as a glass panel (blur, inner highlight, deep shadow)
- **Readout numerals** (Ledgerix KPI figures): light, 44 px on phones and up to 64 px elsewhere.
- **Segmented gauge** (Vexto's status scale): the "Problems solved" bar is now one tick per problem, coloured by status.
- **Promise record:** a row of marks under the readout, one per promise by due year, coloured by verdict, with "2 partly · 4 broken · 2 not due yet". It links to the Promises tab.
- **"What it would take" scale bars** (Ledgerix's charts): each range sits on a shared log scale ($1M, $1B, $1T), so the rows compare at a glance. The figures are light numerals.
- **Section titles:** a larger display scale (28–42 px, −0.04em).
- **Surfaces** (Dribbble product shots): a soft inner highlight and crisp hairline on cards, plus a very faint grain over the page.
- **Accent at key moments** (Ledgerix's single accent on the action):
  - the active tab in accent
  - primary buttons such as Follow in accent
  - the feed's "N new" count in accent
- **Motion:** buttons lift 1 px on hover and press in on tap; cards lift 2 px on hover. All of it is off with reduced motion, and the existing count-up stays.
- **Bug found and fixed:** "24problems mapped" now has its space ("24 problems mapped").

Next: Plus, then Your Parallax.
