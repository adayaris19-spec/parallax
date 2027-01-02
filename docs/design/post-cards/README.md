# Post cards: more engaging (mocks, Jan 2 2027)

The owner's ask: keep the feed's layout, but make the post cards engaging. These are mocks only; the owner picks before anything is built.

The cards use six real live posts:
- #495 @EndMalaria, the owner's example
- #321 @EndMalaria, on the same problem as #495
- #493 @StopPandemics
- #489 @CleanWater
- #472 @CancerBloodTest
- #462 @ReusableRockets

All shown at 390.

![sheet](sheet.jpg)

| | File |
|---|---|
| Today (live cards) | [today-390.jpg](today-390.jpg) |
| A · Plain and moving | [a-plain-390.jpg](a-plain-390.jpg) |
| B · Strong visual | [b-visual-390.jpg](b-visual-390.jpg) |
| C · Grouped + share image | [c-grouped-share-390.jpg](c-grouped-share-390.jpg) |

## What each part is

1. **Plain "why it matters" headline.** Written by hand for the mock, from each post's own headline and body. Nothing is added. Examples:
   - #495: "A US study now gives healthy volunteers vivax malaria under controlled conditions"
   - #472: "The FDA approves what it calls the first blood test for several cancers at once". The FDA's "first" stays attributed.

   The source is one tap away, on a line under the headline: type, venue and paper title, then ›.
2. **Progress line.** "Moves: <problem plain title>", a strip of the goal's problems coloured by status, and "X of N solved". All values come from live data (nodes). For example, @EndMalaria has 0 of 24 solved, 22 moving and 2 blocked.
3. **Strong visual when the photo is weak.** The proposed rule: no photo, or a photo with tier "context" or score 6 or less. Examples:
   - #495 and #493: the photo is replaced by the problem it moves, with the goal's problem strip.
   - #489: a key number, used only when the post itself states one ("76.7% of 707 growers").
   - Promise posts can use a three-date timeline (promised, outcome, deadline). In this set #462's photo is strong, so it keeps the photo.
   - Left out: goal Reel frames. The malaria Reel's stock stills show a virus, not the parasite, so they would mislead as a card picture.
4. **Reactions and share.** "🔥 Big deal" and "🤔 Not sure", with no counts shown; a count would only appear once real reactions exist. "Image" shares a 1080 × 1350 card with the headline, the problem it moves, the goal's count and the source.
5. **Grouping.** Posts on the same problem become one card, such as #495 and #321 on the vivax vaccine problem: "1 step forward · 1 setback", each post one line with its source, then the progress line.

## Notes

- Kind colours: step forward blue, setback red, promise amber. Green is used only in the problem strip, for solved problems.
- 44px taps, nothing under 12px, no ticker.
- To build:
  - Variant A needs no new data.
  - B needs the weak-photo rule.
  - Reactions need a small table (one reaction per person or device).
  - Grouping needs a rule, e.g. 2 or more posts on one problem within 21 days.
  - The hand-written headlines would be the existing plain_headline, with a stricter "why it matters" prompt and the same accuracy check.
