# v6: three "reveal" Reels (11 s each): one real image, one slow move

Written Jan 1, 2027. The owner called the v5 fast-cut Reels "horrendous", so that format is stopped. The owner's reference Reel (12.1 s, one continuous reveal, no text, 8.9M views) and the National Geographic study (`research.md` §8–9) both point the same way: one astonishing real image, held and slowly revealed, with no words on screen and the claim in the caption. Nothing has been posted.

**Render:** `node tools/social-render/reveal.mjs <out dir> earthset|deepfield|mars [--line]`. About 1 min each.

**Exports:**
- `social-<reel>-v6-slot.mp4`: silent, so the owner adds a sound in Instagram.
- `social-<reel>-v6-preview.mp4`: an original ambient pad made by `audio.py`, nothing licensed.
- `--line` adds one optional line of text (below). The default has none.

**Frame sheets:** `reels/earthset-v6-frames.jpg`, `reels/deepfield-v6-frames.jpg`, `reels/mars-v6-frames.jpg`. No MP4s are in the repo.

## The finish (all three)

- **Image:** full-resolution originals only. The camera window is never smaller than 1920 source pixels tall, so nothing is enlarged; the script refuses to render if it would be.
- **Camera:** rendered frame by frame with a sub-pixel crop, with no integer rounding and so no jitter. It follows a "smootherstep" curve, with zero speed and zero acceleration at each end.
- **Picture:** 24 fps, one continuous move, no cuts, and a light film grade (gentle contrast, a soft vignette, fine grain).
- **On screen:**
  - no words by default;
  - a small corner logo;
  - a thin vertical credit on the left edge, as National Geographic does;
  - "@parallaxprogress" fading in beside the logo in the last 1.4 s, over the shot rather than on an end card.

## (1) Earthset: pull back from Earth to the Moon's far side

| | |
|---|---|
| Image | NASA **art002e021278**, "A Breathtaking Earthset from Orion", 5568×3712, from images.nasa.gov |
| Move | It opens on a big Earth and pulls back (0–8.6 s) to the grey far-side horizon Earth is setting behind, then drifts slowly to 11 s |
| Edge credit | Photo: NASA / Artemis II crew, 6 Apr 2026 |
| Optional line | This is a real photo. |
| Caption | "Earthset. On 6 April 2026, during Artemis II's lunar flyby, the crew photographed Earth setting as they passed behind the Moon's far side. It echoes Apollo 8's Earthrise from 1968. Photo: NASA (art002e021278)." |
| Sources | NASA's caption for art002e021278 ("…the Artemis II crew captured a shot of Earthset as they passed behind the Moon's far side"); `posts` #28 for Artemis II |

## (2) Webb's First Deep Field: a slow push into the galaxies

| | |
|---|---|
| Image | ESA/Webb **weic2209a** (NASA, ESA, CSA, STScI), "Webb's First Deep Field (NIRCam Image)", 4537×4630 |
| Move | One continuous push over 11 s, from the whole 9:16 field into the lensed arcs around the cluster core. The window ends at 1990 px, just above 1:1 |
| Edge credit | Image: NASA, ESA, CSA, STScI · James Webb Space Telescope |
| Optional line | This patch of sky is about the size of a grain of sand held at arm's length. |
| Caption | "Webb's First Deep Field. Thousands of galaxies, in a patch of sky about the size of a grain of sand held at arm's length. It shows the galaxy cluster SMACS 0723 as it appeared 4.6 billion years ago. Image: NASA, ESA, CSA, STScI. Sources: NASA (Jul 2022); ESA/Webb weic2209a." |
| Sources | NASA's release "NASA's Webb Delivers Deepest Infrared Image of Universe Yet": "a patch of sky approximately the size of a grain of sand held at arm's length", "thousands of galaxies", "as it appeared 4.6 billion years ago". ESA/Webb weic2209a: "Thousands of galaxies flood this near-infrared image of galaxy cluster SMACS 0723." Release date 12 Jul 2022 |

## (3) Mars: a slow pan across Perseverance's Van Zyl Overlook panorama

| | |
|---|---|
| Image | NASA **PIA24663**, "Mastcam-Z's 360-degree View of Van Zyl Overlook", 23265×5165 |
| Move | One eased pan along the horizon and the crater rim over 11 s, with a very slight pull-back. The window is 2000–2160 px tall, so it's downscaled throughout |
| Edge credit | Photo: NASA/JPL-Caltech/ASU/MSSS · Perseverance rover |
| Optional line | Real photos of Mars, stitched by NASA. |
| Caption | "Real photos of Mars: NASA's Perseverance rover stitched 992 images into this 2.4-billion-pixel panorama of 'Van Zyl Overlook', where it parked for 13 days while the Ingenuity helicopter made its first flights. The images were taken 15–26 April 2021. NASA smoothed and extended the sky. Photo: NASA/JPL-Caltech/ASU/MSSS (PIA24663)." |
| Sources | NASA's description of PIA24663 (images.nasa.gov), including that the sky "has also been digitally smoothed and expanded". QA fixes of Jan 1 applied |

**Note for QA:** the Deep Field and Mars facts come from NASA and ESA's own pages, which are not rows in our database. The Earthset's Artemis II fact is `posts` #28. Earlier QA passes accepted NASA image captions.

## How each Reel follows the National Geographic rules (`research.md` §9)

| Rule | Earthset | Deep Field | Mars |
|---|---|---|---|
| 1. Strong footage runs with no words | ✓ no text | ✓ | ✓ |
| 2. No captions on pure footage | ✓ claim in the post caption | ✓ | ✓ |
| 3. Credit the photographer on screen | ✓ vertical edge credit (NASA / Artemis II crew) | ✓ (NASA, ESA, CSA, STScI) | ✓ (NASA/JPL-Caltech/ASU/MSSS) |
| 4. Explainers open on the question | n/a, not an explainer (`--line` if wanted) | n/a (`--line`: the grain-of-sand line) | n/a |
| 5. A recurring series card | not used. If the owner likes the format, "Real photo" could become the series name | same | same |
| 6. Subtitles when someone speaks | n/a, no voice | n/a | n/a |
| 7. Explainers short and cut fast | n/a. Their top pure-footage clips hold their shots; ours is one move | n/a | n/a |
| 8. End on a brand mark, not a bare fade | ✓ logo and @parallaxprogress over the last 1.4 s | ✓ | ✓ |
| 9. Paid views aren't organic reach | applied to the research, not the video | | |
| 10. Tie it to a person or news moment | ✓ Artemis II | evergreen; best posted near Webb's anniversary (12 Jul) | evergreen |

## Self-review against the owner's reference (12.1 s, one continuous reveal, no text, 8.9M views)

- **Matches:**
  - one continuous move with no cuts;
  - no text, with the claim in the caption;
  - about the same length (11 s vs 12.1 s);
  - one jaw-drop image;
  - sound left open (silent slot).
- **Better:** every image is real and sourced. The reference's caption is wrong (Mars has a thin atmosphere), and its sky is probably a composite.
- **Weaker:**
  - The reference's camera travels through the scene, from the rover deck up into the sky. Ours are pull-backs, pushes and pans across one still, so there's less sense of space.
  - The Mars pan is the least dramatic of the three: the panorama is a daytime ground view with little sky.
  - The Earthset and the Deep Field are the stronger two.
  - We can't make a real "night sky on Mars" like the reference, because no NASA image of it exists as far as I found.
- **Not yet:** QA hasn't checked these.
