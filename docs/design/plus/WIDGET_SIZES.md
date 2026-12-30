# Widget sizes (Design, Dec 29)

The owner asked for iOS-style sizes. Plus renders the content for each size, and Design owns the look (CSS in `index.html`, the "Widget sizes, the look" block; Plus's grid and picker are in #292).

## Sizes and grid

| Size | `data-ws` | Phone (2 columns, 168px rows) | iPad (4 columns, 184px rows) |
|---|---|---|---|
| Small | `s` | 1 column × 1 row | 1 × 1 |
| Medium | `m` | 2 × 1 (full width) | 2 × 1 |
| Large | `l` | 2 × 2 (full width, two rows) | 2 columns × 2 rows |

- **The grid is Design's CSS only** (Manager, Dec 30). Rows are fixed (168px on a phone, 184px on iPad) and never stretch, in Edit mode too. A Large widget is 2 rows plus the gap.
- **Gaps:** dense packing fills the hole a Large widget leaves.
- **The attribute:** `data-ws` stays (Manager); Plus writes it. The CSS also reads `data-size` until Plus renames it.
- **Fitting:** each size's content must fit its cell. As a safety net, `ypWFit` leaves out whole parts, least needed first, and never cuts text mid-line: a second meta line, repeated rows from the end, source chips, the meta line, the bar. Inside a Large widget's tiles it drops the meta, the kind and then the photo.
- **Large Goal posts and Live:** CSS turns the swipe row into a 2×2 grid of the first 4 tiles, so the widget is full.
- **Small:** CSS hides the parts Small doesn't show (rows, sliders, charts, buttons and the bar). With a hero figure, the title is hidden too.
- **Hero figure:** 44px at Small, 40px at Medium (today), 52px at Large.

## Rules for every size

- Each fact appears once.
- Text is 12px or larger, and taps are 44px or larger.
- No text is cut off.
- One glow per widget, on its lit element.

## What each type shows

"Not offered" means the size picker disables that size for that type.

| Widget | Small | Medium (default) | Large |
|---|---|---|---|
| Next due | the date (hero) + @goal | date + title + @goal · Calendar (today) | the next 3 dates as rows (date · title · @goal) |
| Promise record | kept count (hero), "kept of N judged" | hero + bar + breakdown (today) | + the 3 latest judged, each with its verdict chip and date |
| Money moving | the amount (hero) | amount + recipient + source (today) | the latest 3 awards as rows |
| New idea | the title (no hero: the title is the figure) | title + @goal · age (today) | the 3 newest ideas as rows |
| Challenge | the title | title + @goal · size (today) | the 3 newest challenges |
| Number of the day | the figure (hero) | figure + the fact | + @goal and the source |
| CO2 today | ppm (hero) | ppm + the record line | + the month slider and the NOAA source (today's full widget) |
| Quakes near you | the count (hero) | the rings + the count | + the slider, the largest 2 listed, and the USGS source (the widget's fixed height fits two rows) |
| Since your last visit | the count (hero) | count + breakdown (today) | + the new items as rows |
| Your streak | days (hero) | days + "Only you see this" | not offered |
| What would $X unlock | the amount (hero), no slider | amount + slider + the covered step at the top of the list | today's full widget (2 rows + next in line) |
| Live | the first reading's number + its unit | the swipe row (today) | 2 × 2 tiles, without swiping |
| Goal posts | not offered | the swipe row (today) | a 2 × 2 grid of the 4 newest, with photos |
| News | not offered | 2 rows | 4 rows, with photos |
| Make your call | not offered | question + Yes / No (today) | + the quote, the crowd split (from 5 calls) and how it resolves |
| Back the problem | not offered | the front card + Who's on it (today) | the front and the top 3 organisations side by side, with no flip |

## Size picker (Edit mode)

The markup is Plus's (#292): `.yp-wsz` radios with `data-ypsz="s|m|l"`, next to the colour swatches.

- **In Edit mode:** every widget keeps its size. Tapping a widget selects it (it takes focus), and its colour and size controls open inside it, on a glass scrim over its own content, so they never cover the next widget. Medium and Large show the controls in one row at the bottom, with the Auto caption at the top. Small stacks the four swatches 2 by 2 above the sizes, with no caption (no room at 44px taps). While a popover is open, the first tap elsewhere in the grid only closes it. The popover hides while you hold or drag a widget.
- **The × button:** an iOS-style 30px badge on the corner, with a 44px tap area.

- Design draws each button as an outlined box instead of a letter: 12×12 for Small, 22×12 for Medium, 22×22 for Large. The selected one is filled. The button labels stay for screen readers.
- For a size the type doesn't offer, add `disabled`.

## Auto colour swatch

The owner said Auto looked identical to Light. Auto is now:
- split down the middle, white and dark;
- with a clear ring;
- with an "A" that reads on both halves.

Dark also has a ring now, so it shows on the dark bar.

When a widget is on Auto, Edit mode also says what Auto resolved to there: "Auto: light here, it follows the layout" (or dark). CSS works it out from the same alternation, so it can't disagree with what's shown.
