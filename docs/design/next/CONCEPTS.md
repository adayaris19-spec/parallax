# Parallax: three original concepts (Dec 14 2026)

These are mockups only; `main` is unchanged. Each concept is a script plus a stylesheet injected into the real page, over a calm shared foundation (`../reframe/base.css` and `../reframe/a-editorial.css`), with the real-photo hero from `../round2.js`.

Stills are in `mockups/` (`range.png`, `depth.png`, `focus.png`). Each sheet shows live Bold above the concept, on desktop and on phone, for feed, goal (Moon base, top and scrolled) and Watch. The motion videos are not in git; they were sent to the Manager and the owner as files.

## Design thesis

Parallax is the apparent shift of a near object against a far background when you move your viewpoint. Astronomers use that shift to measure the distance to the stars: two viewpoints, one baseline, one angle, a distance. Parallax the product does the same for humanity's goals. It looks at each goal from the evidence, measures how far away it is, and shows the shift when something moves. So the visual language should not decorate progress; it should **measure** it. Its materials are depth (near and far planes), distance (a scale you can read), the baseline (two viewpoints and the line between them) and the shift (what changes when the evidence moves). Every element is either a measurement or something that helps you read one. It is light, precise and real, and the photography is real. Nothing in it is ornament.

## 1 · Range: the distance to each goal, drawn as an instrument (recommended)

**Idea:** The hero of every goal is a precision scale built from that goal's own problems. There is one tick per real problem, grouped by chapter, and the tick shows its state: solved is a tall solid tick, moving a medium one, blocked a red notch below the baseline, and not started a short hairline. A reticle marks "now". Below it, a time scale brackets the estimated arrival year (for example "EST. 2041–2061 AT TODAY'S PACE", taken from the page's own "15–35 yrs"). Point at any tick to read that problem; tap it to open it. In the feed, every goal card carries a miniature of its own instrument.
**Motion:** The instrument calibrates as it scrolls into view: ticks sweep in from left to right and the reticle settles at "now". Pointing at a tick reads out the problem.
**Type and colour:** Inter for words and IBM Plex Mono for readouts. Ink on white, with indigo #3A2FD0 for the reticle and time window and red #C42F3A only for blocked.
**What's new that Apple, NASA, SpaceX or Linear don't do:** Each of the 26 goals gets its own instrument, drawn from its own real problem data. The art *is* the measurement, and every mark is clickable evidence, not a chart widget or an illustration.

## 2 · Depth: parallax as the interface

**Idea:** The goal page is built in measured planes: the real photo far back, a triangulation layer in the middle (two viewpoints on a baseline and sight-lines to the subject), and the claim and its numbers up front. Scroll, pointer and phone tilt shift each plane by its depth, so the sight-lines re-triangulate on the subject as you move: you literally take a parallax measurement. In the feed, the three goal cards sit on three depths. In Watch, the words float above the footage. The baseline motif (two end-points and the line between them) also marks the section dividers.
**What's new:** Others use parallax as decoration on hero images. Here depth carries meaning: photo, measurement and claim sit on separate planes, and moving re-measures them, so the brand's name becomes the interaction.

## 3 · Focus: reading as focusing

**Idea:** Scrolling works like a lens. The card in front of you comes into sharp focus, gets a thin outline and camera-style focus brackets, and its progress lights in indigo. Everything nearer or farther falls softly out of focus. On a goal page, focus pulls from the photo to the words as you start reading. In Watch, each clip arrives with a focus pull.
**What's new:** Feeds treat every item as equal and flat. Here attention gets an optical depth of field, which matches what Parallax is about: what is near and what is far.

## Recommendation

**Range** as Parallax's identity, with **Depth's triangulation as an optional layer on goal heroes**.
- **Why Range:** It is the only concept whose signature exists *because of* Parallax's data. It is credible (every mark is a real problem with a link), it scales to all 26 goals without new art, and it reads in a glance: how far, what's blocking, when.
- **Depth** adds the "wow" when you first open a goal page, and works best as the motion layer on top of Range.
- **Focus** is the subtlest. Its blur effects also cost the most on older phones, so it would need the low-end fallback.

## Known limits

- **Data:** the instrument uses the problem states already on the page. The arrival years are derived from the page's own "N–M yrs" plus the current year, and are labelled "at today's pace", exactly as the page says today.
- **Real photos:** only Moon base and Coral reefs have bright real photos so far. The other 24 goals still need one each, or a hero with no image (Range needs no photo to work).
- **Motion:**
  - All three turn off with reduced motion.
  - Depth's tilt needs permission on iOS.
  - Focus's blur should be off on low-end phones, using the existing `lite` check.
- **Structure:**
  - Range adds a block to the goal hero and replaces the feed cards' bar. That is a small structural addition, marked here as part of the concept.
  - Nothing else changes structurally.
