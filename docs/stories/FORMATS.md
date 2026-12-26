# Story formats and sound: proposal (Dec 26)

The owner's brief: "it's really repetitive, and we should put sound… The style of the stories is so repetitive and not engaging at all." This proposal is for the owner to pick from. Nothing is built in the app yet.

Review page (private, the owner's account): https://claude.ai/artifact/2AWdDPtRchJZdq6LndTHnH. It has the 15 s recording with sound and the screenshots.

## Eight slide formats

All are grounded in the post, its problem node, or the goal's live counts. They're mixed so that no two neighbouring slides, or neighbouring stories, open with the same format. A slide with no photo uses a typographic or data format, not plain glass.

1. **Photo:** the checked photo with a slow pan.
2. **Number reveal:** the key figure counts up or down, with a bar for the change.
3. **Guess, then reveal:** a question built from the post's own fact; tap, and the real answer lights up.
4. **Then vs now:** for promise checks: the year and the paper's quote, then what happened, stamped.
5. **Where in the world:** a dot map zooms in to the place named in the post, with pins for the other places the problem node names.
6. **Why it's hard:** the bottleneck in one large line, with the stuck part highlighted.
7. **Where it stands:** the problem on a four-step track, and the goal's solved count as dots.
8. **The evidence:** the paper as a card (journal, title, authors, DOI) and how many groups agree.

## Sound ($0, no new services)

- **Music bed:** the app's own generative Web Audio score (no files, no licence), with one mood per post kind. Picture stories currently hide its Sound button; it would come back.
- **Ticks:** generated: on each slide change, while a number counts, and on a reveal.
- **Narration (optional):** each slide's headline read by Kokoro (open model, the shorts' settled voice `am_michael` at speed 1.12), made ahead of time and stored in R2.
- **Phone autoplay rules:** starts muted; one tap enables sound for the visit; the mute button stays visible.

## Prototype

- **Files:** `prototype/story-lab.html` (open it with `?s=0|1|2`; it needs the data that's injected in place of `__DATA__`) and `prototype/dots.png`.
- **The map:** drawn from the GLOBE land mask in the global-land-mask package. GLOBE is NOAA data, public domain.

## Visual directions

**Rejected (Dec 26): A Aurora, B Poster, C Daylight.** The owner: "it looks like a game … It's not a game, this is reality." Firm line: no neon glow, score or level styling, badges, cartoon icons, saturated gradients everywhere, bouncy animation or game-like sounds.

**Current proposal: two documentary directions.** The prototype takes `?theme=d|e`.
- **D · Documentary:**
  - the real photo full-bleed, with a slow 9 s push
  - serif headlines like a magazine title card
  - one accent per story (malaria red, lithium amber, water teal), used only for the label rule, key words and answers
  - clean fades; title cards on black
  - `direction-d.jpg`
- **E · Data desk:**
  - a deep plain field with very large numerals in the accent colour
  - bars and tracks that draw in
  - the photo in a captioned frame
  - like a newsroom data story or a keynote data slide
  - `direction-e.jpg`

**Sound for both:**
- the generated score, slowed into a film-score bed with a low note under each slide
- soft filtered swells on changes and reveals, with no clicks
- Kokoro narration

**Photos:** the posts' own checked photos, or their goal's, credited on every slide. The malaria photos are public domain; an earlier mockup wrongly said CC BY.

## Round 4 (Dec 26): bright and varied, one story first

D and E were rejected: "really dark", "boring to look at", "still really repetitive", "the voice is so monotone". The new rules:
- Bright first; dark only for contrast.
- No two slides share a layout, and the pace varies.
- The owner's 5 reference videos set the energy.
- Livelier sound; no flat voice.

The prototype is `v4/desal-story.html`, with the contact sheet in `v4/contact.jpg`. The recording and two voice samples are on the review page, not in git.

- **Slides (8 layouts):**
  - full-bleed photo with the hook question
  - type on sand ("Boron.")
  - close-up crop of the plant photo
  - light map with pins (Tunisia; Spain and Israel)
  - split photo plus number (1.21 → 0.234 mg/L)
  - before/after bars (untreated 1.21, CL2 0.336, ash ≈ 0.29, CL1 0.234)
  - type on sky ("Then they grew lettuce with it.")
  - the paper's own sentence as a quote, with the authors' names

  Each slide lasts 2.1 to 4.4 s.
- **Facts:** the paper's abstract (Brahmi et al., Agronomy 2026, CC BY 4.0) and the post's problem node.
- **Sound:** a score that builds (pad, then a plucked pattern, a bass line, soft brushes). Voices: Kokoro `af_heart` or `bm_george`, or no voice.
- **Footage:** no public-domain clip of this subject was found.

## Round 5: three different stories (Dec 2026)

Files: `docs/stories/v5/` (`stories.html?s=desal|malaria|lithium`, contact sheets, `voice.py`, `score.py`). The page needs `dots.png` and the photos next to it. The recordings are in the review artifact, not in git.

| Story | Arc | Slides | Voice | Music |
|---|---|---|---|---|
| Desalination | Mystery, then reveal | 7, 26 s | af_heart, speed 1.05 | Hopeful build (Cmaj7–Am7–Fmaj7–G; plucks, bass, brushes join bar by bar) |
| Malaria | Follow the place (route map) | 6, 33 s | bm_george, en-gb, speed 1.12 | Tense pulse (A minor, low 8th-note pulse, dark pad) |
| Lithium | Then vs now | 5, 18 s | None | Minimal piano (D minor, sparse notes) |

What we learned:
- Captions at 30px (sub text 26px) with `<b>` at weight 800 read well on a phone. Long words in big type (for example "Bandarban.") need a smaller size, around 66px.
- Slide length follows the voice: each slide lasts at least as long as its line plus 0.8 s, and the line starts 0.3 s in.
- Music sits about 8–9 dB under the voice (RMS ratio about 0.35–0.4), ducked a further 45% while the voice speaks. Every export is normalised to -16 LUFS.
- Map labels near the right edge clip. Pins can put their label above (`'U'`) or below (`'D'`).
- Every caption must trace to the post's sources. One line that didn't ("almost no used solid-state cells exist yet") was cut.
