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

## Three visual directions (Dec 26, second pass)

The owner: "way better… not there yet". The look was too gloomy: "the look attracts people, then the content keeps them." The prototype now takes `?theme=a|b|c`.

- **A · Aurora:** dark glass lit by slowly moving colour, with a palette per kind:
  - setback: coral, orange, gold
  - promise: violet, cyan, pink
  - advance: teal, blue, lime

  It has glowing numerals and heavier type. Closest to today's 5A glass look. `direction-a.jpg`.
- **B · Poster:** flat bright colour fields that change per slide, very large black type, hard highlights, and slides that land with a bounce. Photos stay full-bleed with white type. The boldest. `direction-b.jpg`.
- **C · Daylight:** light glass with colour light from the corners, white cards with crisp shadows, and numbers in the accent colour. Matches the app's light mode. `direction-c.jpg`.

All three show photos more vivid (saturation and contrast raised by CSS; nothing added to the image). The 15 s recordings with sound, one per direction, are on the review page above, not in git.
