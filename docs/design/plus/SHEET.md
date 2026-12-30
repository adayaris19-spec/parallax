# The "…" sheet: a deep dive (Design, Dec 29)

**Update (Dec 30):** Plus's #299 renders the sheet with its own classes (`.yp-dd` sections, `.yp-ddp` study rows, `.yp-ddst blocked|in_progress|solved|open`, `.yp-ddc` cost card, `.yp-ddo` the full-post link). Design styles those in the same look as below. Either markup works.

The owner asked for this via the Manager.

- **Size:** the sheet rises from the card's button bar and fits its content. It is never taller than the card; past that it scrolls inside. A short sheet leaves no empty white.
- **Rules:** text is 12px or larger, and every link or button is 44px or larger.
- **Content:** Plus fills the content. Design owns the look, in the "…" sheet CSS block in `index.html`.

## Markup

Every section is optional. Leave out a section with no data rather than showing an empty one, and keep this order:

```html
<div class="yp-more" hidden>
  <div class="ys-h"><span class="ys-k"><b>Setback</b> · @Mars · 28 Dec</span>
    <button type="button" class="ys-x" data-ypmore aria-label="Close">×</button></div>

  <section class="ys"><h4>What happened</h4>
    <p class="ys-lead">The post's full body (no repeat of the headline).</p></section>

  <section class="ys"><h4>The study</h4>
    <a class="ys-paper" href="DOI" target="_blank" rel="noopener"><b>Paper title</b>
      <small>Venue · published 12 Dec 2026 · Review</small>
      <span class="ys-tags"><span>Peer reviewed</span><span class="pp">Preprint</span></span></a></section>

  <section class="ys"><h4>Why it matters</h4>
    <div class="ys-prob"><b>Problem title</b><span class="ys-st blocked">Blocked</span></div>
    <!-- status classes: blocked | progress | solved | (none = open) -->
    <dl class="ys-facts"><dt>In the way</dt><dd>The blocker, in one line.</dd>
      <dt>Next step</dt><dd>What it is · <b>$10–50M</b></dd>
      <dt>To solve it</dt><dd><b>$1–3B</b></dd></dl></section>

  <section class="ys"><h4>Who's working on it</h4>
    <ul class="ys-who"><li><span><b>Org name</b><small>City · what they do on it</small></span>
      <a class="ys-btn" href="…" target="_blank" rel="noopener">Donate ↗</a></li></ul></section>

  <section class="ys"><h4>This problem before</h4>
    <ol class="ys-hist"><li><time>Mar 2025</time><span>Earlier post headline</span></li></ol></section>

  <section class="ys"><h4>What's next</h4>
    <ul class="ys-next"><li><time>Feb 2027</time><span>Dated item (calendar wording)</span></li></ul></section>

  <section class="ys"><h4>Sources</h4>
    <ol class="ys-src"><li><a href="…" target="_blank" rel="noopener">Source title</a><small>Venue, 2025</small></li></ol></section>

  <p class="ys-foot">How Parallax checks this: one line.</p>
</div>
```

## Notes

- **Header row:** it stays pinned while the sheet scrolls, and its × closes the sheet. Your existing `[data-ypmore]` wiring already toggles it.
- **The study:** if there is no paper, leave the section out. Use the preprint tag only when the source is a preprint.
- **Costs and statuses:** only show figures that have a stored source. "To solve it" is left out when it's not costed.
- **One glow:** the first item in "What's next" carries the sheet's single glow (its dot).
- **Each fact once:** the front of the card already shows the headline and one line. The sheet shouldn't repeat them, so "What happened" is the rest of the body.
