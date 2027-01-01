# v5: three fast test Reels (≤12 s) for the first small test audience

> **Stopped (Jan 1, 2027):** the owner called the fast Reels "horrendous", so the fast-cut format is dropped. The reveal test, (d) below, continues as v6 in `reveal-v6.md`, rendered by `reveal.mjs`. Section (d) describes the earlier v5 render; `fast.mjs` still holds its config, but v6 replaces it.

Written Jan 1, 2027. The owner's verdict on v4 was "not that bad, but still boring". They asked for videos built to win the first small test audience that Instagram shows a new Reel to. The research behind these is in `research.md` §7. Nothing has been posted.

Rendered by `tools/social-render/fast.mjs` (`node tools/social-render/fast.mjs <out dir> loop|fake3|pov|reveal`, about 50 s each). Frame sheets: `reels/loop-v5-frames.jpg`, `reels/fake3-v5-frames.jpg`, `reels/pov-v5-frames.jpg`, `reels/reveal-v5-frames.jpg`. No MP4s are in the repo.

## What's different from v4

- A new visual every 0.5–1.5 s, on hard cuts on a 120 BPM grid (one cut per one, two or three beats). Each cut lands with a small punch-in.
- The big claim is on screen in frame 1. The words pop in; there are no fades.
- There's no narration and no score.
- Each Reel has two exports:
  - **`-slot`** has only short cut sounds (a swish and a low thump per cut), so the owner can add a trending sound from Instagram's library when posting. Turn "original audio" down or off there if the cut sounds clash.
  - **`-preview`** is the same video with an original placeholder beat (synthesised here, nothing licensed), so the pacing can be judged. It is not for posting.
- Parallax appears only as a small corner logo and in the last second.
- Text sits in the upper-middle band, clear of the bottom 35% that Instagram's UI covers. Each shot's credit is on screen in a small line under the logo.

## (a) Loop: "Four people flew around the Moon" (9.5 s)

The last line, "But in April 2026,", reads straight into the first, "Four people flew around the Moon.". The last shot zooms into the same photo and framing the first shot starts on, so the restart is seamless.

| Time | On screen | Shot |
|---|---|---|
| 0.0–1.5 | Four people flew around the **Moon**. | Artemis II crew photo of the Moon's surface (art002e012228) |
| 1.5–3.0 | Artemis II. | NASA 4K launch video, 1 Apr 2026 (two cuts) |
| 3.0–5.0 | This is what they saw. | Crescent Earth over the Moon's far side (art002e015231), crew photo, then a closer crop of it. The Earthset is kept for the reveal Reel only (QA) |
| 5.0–6.5 | They didn't land. | Orientale basin (art002e010232), crew photo |
| 6.5–8.0 | The next landing is planned for **2028**. | The Moon's limb (art002e012632), crew photo |
| 8.0–9.5 | But in April 2026, · @parallaxprogress (last second) | Zoom into the first frame |

**Sources:**
- `posts` #28: "Artemis II flew four astronauts around the Moon on 1-10 April 2026, without landing; NASA now plans the first Artemis landing on Artemis IV in 2028."
- The photo credits and dates come from NASA's image library.

**Caption:** "In April 2026, NASA's Artemis II flew four astronauts around the Moon, without landing. NASA plans the first Artemis landing for 2028. Photos: NASA, taken by the Artemis II crew."

## (b) List: "Sounds fake. It's real." (11.5 s)

All three hooks are the fact-checked wording in `hooks.md` #1–#3. A counter (1/3, 2/3, 3/3) sits beside the kicker.

| Time | On screen | Shot |
|---|---|---|
| 0.0–3.5 | 1/3 · Humans changed an **asteroid's orbit**. · NASA's DART hit Dimorphos on 26 Sep 2022 and shortened its orbit around Didymos. | DART's last full image of Dimorphos; its second-to-last image; DART's camera feed in its final seconds, labelled "sped up" (NASA/Johns Hopkins APL) |
| 3.5–7.0 | 2/3 · We've made **oxygen on Mars**. · MOXIE, on NASA's Perseverance rover, first did it on 20 Apr 2021. | Perseverance being lowered on landing day, 18 Feb 2021 (labelled); its selfie, 6 Apr 2021; MOXIE being lowered into the rover (labelled) |
| 7.0–10.5 | 3/3 · **47 of 47** people with motor-complete spinal cord injuries moved their legs on purpose. · With an implanted stimulator switched on. Not walking. One study (PNAS, 2026). | 47 dots light up, a giant "47/47", then all 47 lit. The credit line says "No footage from the study is shown." |
| 10.5–11.5 | Parallax · @parallaxprogress | End card |

**Sources:**
- DART: promise #167 (kept) and `posts` #428; NASA Science; PNAS 2023.
- MOXIE: `posts` #3 (Science Advances 2022); NASA release of 21 Apr 2021 for the date.
- 47/47: `posts` #310 (PNAS 2026, claim check ok).

**Caption:** the three captions in `hooks.md`, combined, with each source named.

## (c) POV: "You're a spacecraft about to hit an asteroid" (11 s)

DART's own camera is literally the point of view, addressed in the second person.

| Time | On screen | Shot |
|---|---|---|
| 0.0–1.5 | POV: you're a spacecraft about to hit an asteroid. **On purpose.** | DART's camera feed, closing in, labelled "sped up" |
| 1.5–3.5 | You launched in November 2021. | NASA DART launch views (rocket cameras), 23 Nov 2021, US time (two cuts) |
| 3.5–4.5 | Your target: the small one. | DART's image of Didymos and Dimorphos |
| 4.5–6.5 | Closer. | DART's feed in its final seconds, labelled "sped up", then its last frames at real speed |
| 6.5–7.0 | Impact. | Black, with a low hit |
| 7.0–8.5 | Mission control, 26 Sep 2022. | NASA broadcast: the Johns Hopkins APL control room cheering |
| 8.5–10.0 | The hit **shortened Dimorphos's orbit** around Didymos. | DART's last full image of Dimorphos |
| 10.0–11.0 | Parallax · @parallaxprogress | End card |

**Sources:**
- Promise #167 / `posts` #428: "DART launched in November 2021 and struck Dimorphos, the small moon of Didymos, on 26 September 2022. The impact shortened Dimorphos's orbit around Didymos."
- NASA media for the footage.

**Caption:** "On 26 September 2022, NASA crashed its DART spacecraft into Dimorphos, a small moon of the asteroid Didymos, on purpose, and shortened its orbit. Sources: NASA Science; PNAS, 2023. Footage: NASA/Johns Hopkins APL; parts are sped up, as labelled."

## (d) Reveal: one real photo, one slow move (11 s)

Added after the owner's reference Reel, which is one continuous 12 s shot with no cuts and no text (`research.md` §8). This Reel has no cuts. It opens on a big Earth in the Earthset photo and pulls back, in one eased move, to the grey far-side horizon Earth is setting behind, then drifts slowly.

| Time | On screen | Shot |
|---|---|---|
| 0.0–3.5 | This is a real photo. | Earthset, art002e021278 (NASA, Artemis II crew, 6 Apr 2026), full resolution (5568×3712), shown at 1:1 or smaller throughout |
| 3.5–10.0 | (no text) | The pull-back, then a drift |
| 10.0–11.0 | @parallaxprogress | Same shot |

**Source:** NASA's caption for art002e021278: "during the lunar flyby, the Artemis II crew captured a shot of Earthset as they passed behind the Moon's far side." Four astronauts: `posts` #28.

**Caption:** "Earthset. On 6 April 2026, during Artemis II's lunar flyby, the four astronauts photographed Earth setting behind the Moon's far side. It echoes Apollo 8's Earthrise from 1968. Photo: NASA (art002e021278)."

**QA note applied:** the Earthset appears only in this Reel. The loop now uses the crescent-Earth photo for "This is what they saw." The Earthset was also in the v4 pilots, so post only one Earthset video.

## Honest shortfalls

- **The 7–12 s length is a bet, not a platform rule.** Neither Instagram nor YouTube names an ideal length. The science Shorts with the most views that we could verify run about 60–80 s (`research.md` §7). Short videos make completion and loops easy, and Instagram counts seconds watched as well as the share watched. The owner asked for ≤12 s; we should test it, not assume it.
- **The "~1,000 viewers" first test has no platform source.** Instagram says "a small audience", then "a slightly wider audience", with no number.
- **DART appears in (b) and (c).** It's the same topic in two formats, so the comparison tests the format, with (a) as a third visual world. If the owner wants three different topics, (c) can become a scale comparison, but we'd first need a sourced size fact in the database.
- **47/47 has no footage.** It is a graphic and says so on screen. The study team's video, with its licence, would be stronger.
- **Source resolution:**
  - DART's camera feed comes from NASA's 1080p broadcast, so it is shown as a panel rather than full-bleed.
  - The MOXIE photo is 1280×720.
  - The Perseverance landing view is one panel of NASA's 4K quad layout.
  - Everything else is 4K or higher.
- **The launch shots in (a)** show SLS at liftoff on the pad, not the ascent.
- **The cut sounds and the placeholder beat are original and simple.** The point is for the owner to add a trending sound in Instagram.
- **QA hasn't checked v5 yet.**
