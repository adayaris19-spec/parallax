# Widget sizes (Design, Dec 29)

The owner asked for iOS-style sizes. Plus renders the content for each size, and Design owns the look (CSS in `index.html`, the "Widget sizes" block).

## Sizes and grid

| Size | `data-ws` | Phone (2 columns) | iPad (3 columns) |
|---|---|---|---|
| Small | `s` | 1 column × 1 row | 1 × 1 |
| Medium | `m` | 2 × 1 (full width) | 2 × 1 |
| Large | `l` | 2 × 2 (full width, two rows) | 2 × 2 |

- **Rows** are at least 150px (`grid-auto-rows:minmax(150px,auto)`).
- **Gaps:** `grid-auto-flow:row dense` fills the hole a Large widget leaves.
- **Replacing `.wide`:** `data-ws` replaces the `.wide` class. Today's `.wide` widgets map to Medium.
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
| Quakes near you | the count (hero) | the rings + the count | + the slider, the largest 3 listed, and the USGS source |
| Since your last visit | the count (hero) | count + breakdown (today) | + the new items as rows |
| Your streak | days (hero) | days + "Only you see this" | not offered |
| What would $X unlock | the amount (hero), no slider | amount + slider + the covered step at the top of the list | today's full widget (2 rows + next in line) |
| Live | the first reading's number + its unit | the swipe row (today) | 2 × 2 tiles, without swiping |
| Goal posts | not offered | the swipe row (today) | a 2 × 2 grid of the 4 newest, with photos |
| News | not offered | 2 rows | 4 rows, with photos |
| Make your call | not offered | question + Yes / No (today) | + the quote, the crowd split (from 5 calls) and how it resolves |
| Back the problem | not offered | the front card + Who's on it (today) | the front and the top 3 organisations side by side, with no flip |

## Size picker (Edit mode)

Put it next to the colour swatches, in one row under the content:

```html
<div class="yp-wctl">
  <div class="yp-wsw" role="radiogroup" aria-label="Widget colour">…</div>
  <div class="yp-wsz" role="radiogroup" aria-label="Widget size">
    <button type="button" role="radio" aria-checked="false" data-ypsz="s" aria-label="Small"></button>
    <button type="button" role="radio" aria-checked="true"  data-ypsz="m" aria-label="Medium"></button>
    <button type="button" role="radio" aria-checked="false" data-ypsz="l" aria-label="Large"></button>
  </div>
</div>
```

- The buttons are 44px. Each icon is an outlined box: 12×12 for Small, 22×12 for Medium, 22×22 for Large. The selected one is filled.
- For a size the type doesn't offer, add `disabled`.
- A size change re-renders the widget. If the grid moves, run it through `ypFlip`.

## Auto colour swatch

The owner said Auto looked identical to Light. Auto is now:
- split down the middle, white and dark;
- with a clear ring;
- with an "A" that reads on both halves.

Dark also has a ring now, so it shows on the dark bar.
