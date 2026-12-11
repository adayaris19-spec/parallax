# Parallax look: "Bold" option (Phase 3 mockup, Dec 11 2026)

This is a mockup only; `index.html` is not changed. The owner compares it with Daylight Glass, which is already applied on `claude/design-look`. The CSS is in `docs/design/bold.css`, loaded on top of the page.

The comparisons are in `docs/design/phase3/`: today, Daylight Glass and Bold side by side, for the feed, goal and Watch screens on phone and desktop.

## What makes it next-generation

1. **Light you can see.** Saturated blue, violet, pink and cyan light sits behind layered glass. The glass has specular edges, and the light shifts colour as you scroll. The page stays light; it is never dark.
2. **Instrument numerals and glowing progress.** Every key number uses the free dot-matrix font Doto, in the same spirit as Nothing's hardware displays. Progress bars glow as they fill and carry a lit bead at the front edge. That bead is the Parallax signature.
3. **Photo-first goal heroes.** The goal photo fills the hero, clear and full-strength. The text sits on a floating glass panel, in the manner of Apple's Liquid Glass. Primary buttons are lit capsules.

## Known limits

- The pink end of the number gradient is about 3:1 on white. That passes WCAG AA only for large text, which is all it is used on. Small numbers would stay solid ink.
- On phones, "15–35 yrs" wraps under the number. That gets fixed if this option is picked.
- Doto adds one free Google Font, about 20 KB.
- The scroll-linked light runs only in browsers that support scroll timelines; others show it still.
- There is more blur than in Daylight Glass, so old phones may scroll a little less smoothly.

## Applied (Dec 11 2026, owner's pick, with the owner's fixes)

Applied to `index.html` on `claude/design-look` (cache px-v78). Screenshots are in `docs/design/final/`.

- **Goal heroes:** the photo or video sits in an inset, rounded window beside the text (above it on phones), slightly brightened. It no longer fills half the hero. All 26 goals were checked at 360, 900 and 1280 px. Dark areas are now 30% of the hero at most, all inside the media window, and they come from the footage itself (stock video shot on dark backgrounds).
- **Numbers:** they never wrap, and they shrink on narrow phones. "15–40 yrs" fits at 360 px.
- **Blur:** cards have no live blur. Bars, the hero panel and Watch buttons use 12–18px blur. With "reduce transparency" turned on, or on low-end phones (2 or fewer CPU cores, or 3 GB of memory or less, checked by a one-line script), all blur and the moving light switch off and surfaces become solid frosted white.
- **Contrast:** the numeral and button gradient is `#2450E8 → #7B3FE4 → #C2187A`, and every stop is 5:1 or better on the page. A scan of six pages found no text below WCAG AA.
