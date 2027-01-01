# Video craft: what makes a science short hold to the end (research + the DART pilot)

Written Jan 1, 2027, after the owner's verdict on the v2 Reels: "the videos are ass… no plot, no key turning point, nothing exciting, nothing makes me want to stay till the end." Research first, then one pilot (DART v3, below).

**Read first:** `docs/shorts/SUMMARY.md`, `DECISION.md` and `sections/ai-video.md` on `claude/shorts-pipeline`. This builds on their verdicts rather than repeating them:
- Agency footage first (option B, Nov 23).
- Free AI video (Wan 2.2 on Kaggle) looked weak: wrong colours, no camera move, generic hardware.
- Paid AI video (Kling, Veo, Higgsfield) was declined.
- The owner rejects the slideshow feel, "speech boxes", black screens and camera shake. The bar is NASA/SpaceX imagery and "prestige".

**How good the evidence is:** the platform and psychology findings are in `research.md`. The editing advice below comes mostly from creator and vendor blogs: consistent with each other, but not controlled studies. I couldn't watch or download third-party YouTube or Instagram shorts from this session, so the beat-by-beat breakdowns below are of **NASA's own DART videos**, which I could download and time from their subtitle files, plus our pilot. To break down other accounts' shorts, a person needs to watch them with the template in section 1.

---

## 1. Story structure for a 20–45 s science short

The shape every guide converges on, with its job at each stage:

| Beat | When | Job | Sources |
|---|---|---|---|
| **Hook** | 0–2 s | The scroll decision is made here. Say one surprising, concrete thing, and make the **line and the first frame tell the same story** | [Opus Pro](https://www.opus.pro/blog/youtube-shorts-hook-formulas); [TokCount](https://tokcount.com/blog/scripting-for-retentive-attention-using-the-narrative-open-loop-strategy) |
| **Stakes / the question** | 2–8 s | Why should I care? What could go wrong? Open a loop (a question) you'll only close at the end | [TokCount](https://tokcount.com/blog/scripting-for-retentive-attention-using-the-narrative-open-loop-strategy); Loewenstein's information gap (`research.md` §3) |
| **Rising tension** | middle | Escalate with small pieces of evidence; each beat should raise the stakes or narrow the question | [socialync](https://www.socialync.io/blog/short-form-video-structure-guide-2026) ("hook–escalation–payoff") |
| **Turning point** | about ⅔ | The moment the story changes direction: the impact, the result, the twist. A twist built on an unresolved consequence beats surprise alone | [DEV, short-drama cliffhangers](https://dev.to/cartney/how-to-write-cliffhangers-for-short-drama-that-hook-viewers-2jb8) |
| **Payoff / reveal** | end | Close the loop the hook opened, tied directly to its promise. Write the payoff first | [socialync](https://www.socialync.io/blog/short-form-video-structure-guide-2026); [CapCut, 60-second arc](https://www.capcut.com/create/short-form-video-storytelling-60-second-arc) |
| **Loop** | last 1 s | An ending that flows back into the start gets rewatched (anecdotal) | [Opus Pro, length and format](https://www.opus.pro/blog/ideal-youtube-shorts-length-format-retention) |

**Why v1 and v2 failed against this:** they had a hook and a fact, but no question, no tension and no turning point. They stated the result in frame 1 ("Humans have already changed an asteroid's orbit"), so there was nothing left to wait for. The v3 hook opens the loop ("NASA crashed this spacecraft into an asteroid. On purpose.") and only closes it at 33 s ("33 minutes.").

### Breakdown A: NASA's "DART Recap Video" (107 s, 2026), from its subtitle file and frames

| Time | What happens | Why it holds |
|---|---|---|
| 0:01–0:06 | Voice: "We're embarking on a new era of humankind." Newspaper headlines flash by | Big-stakes claim plus proof it was news |
| 0:11–0:26 | Year cards 1996, 2003, 2017 ("Didymos discovered", "Dimorphos discovered", "DART selected"); "We're doing this mission to prove that we can deflect an asteroid." | The question is set up: *can we?* |
| 0:28–0:45 | "5, 4, 3, 2, 1. And liftoff…" with real launch fire | A countdown is built-in tension |
| **0:45–0:53** | "Even if we do everything right… we might still miss." | **The doubt line**: the stakes made personal |
| 0:54–0:59 | "4, 3, 2, 1." Final DART frames | A second countdown mirrors the first |
| **0:59–1:04** | Cheering and applause in mission control | **Turning point**: the release |
| 1:04–1:12 | "For the first time ever, humanity has changed the orbit of a planetary object." | The payoff |
| 1:14–1:46 | Confirmation, telescopes, "a watershed moment…", Earth, NASA logo | Resolution |

Lesson: two countdowns, one line of doubt, one eruption, one sentence of payoff. It lands at about 60 s; a 40 s short has to compress the first 28 s into about 8.

### Breakdown B: NASA's live impact broadcast, the final approach (from the video and its audio levels)

- The DART camera image grows frame by frame (about 1 per second, as the spacecraft sent them), with the countdown graphic on screen.
- The last complete image is followed by a partial one: the signal stops at impact.
- A beat of near-silence, then mission control erupts: loud cheering a second or two after the red frame.
- **Lesson:** the strongest moment is the *absence* of picture and sound right before the release. We copy it: silence from "Signal lost." to the cheer.

### Template for breaking down other shorts (for a person to fill in)

For every 1–2 s, note: shot (what's on screen), text on screen, voice/sound, what question is open, and whether a new piece of information arrives. Mark the hook, the stakes line, the turning point and the payoff. A short that's working brings something new every 1–2 s and keeps one question open until the end.

---

## 2. Retention editing techniques

| Technique | What to do | Evidence |
|---|---|---|
| **Cut pace** | A new shot or a new piece of information every 1.5–3 s in the setup; slow down into the climax (real time for the final seconds) | Guides disagree: 2–3 s to 8–12 s (`docs/shorts/SUMMARY.md` §11). The pilot uses 2–4 s shots with a slowed-down climax |
| **Speed ramps** | Compress boring travel (the approach at ×4.4), then real time at the end | Standard documentary practice; the pilot does this |
| **Punch-ins / slow push** | Every shot moves a little (3–18% zoom), so nothing feels like a slide | Owner: "slideshow feel" rejected; push-in liked in the v4 journey |
| **Kinetic typography** | Words arrive with the beat: *slam* for the turning point, *pop* for numbers, *type* for a quote. One idea per card, large | [Opus Pro](https://www.opus.pro/blog/youtube-shorts-hook-formulas); owner liked big text (Oct 25) |
| **Pattern interrupts** | A hard cut, a flash, a colour change (the red frame) or silence where the viewer expects more of the same | [Opus Pro](https://www.opus.pro/blog/youtube-shorts-hook-formulas); [Pixflow](https://pixflow.net/blog/?p=93140) |
| **Curiosity gap to the end** | Hold the answer ("did it move?") until the last 10 s; never state the result in the hook | Loewenstein 1994; [TokCount](https://tokcount.com/blog/scripting-for-retentive-attention-using-the-narrative-open-loop-strategy) |
| **Sound design** | Risers into the climax, accelerating ticks (heartbeat), a hard cut to silence, then a hit on the reveal; real sound (launch roar, cheering) beats music | Standard practice; owner rejected club/beat music (SUMMARY §4) |
| **Voiceover or none** | A voice in the first 3 s helps ([Emplifi](https://emplifi.io/?p=23678)). The settled voice is Kokoro `am_michael`. The pilot uses NASA's **real** voices and sound instead; a Kokoro narration pass is the next test | SUMMARY §5, §11 |
| **Captions** | Documentary style, a phrase at a time, sentence case, no "speech boxes"; sources as one small line, not a card | SUMMARY §5 (settled) |
| **Faces** | A human reaction (mission control) is the emotional turning point | [DEV, face-centred clips](https://dev.to/kyle_clipspeedai/the-science-of-viral-moments-what-ai-found-after-analyzing-10000-short-form-clips-861) (vendor data) |

---

## 3. Tools: free or open-source, closer to pro editing

| Tool | What it is | Licence / cost | Verdict for us |
|---|---|---|---|
| **ffmpeg** (filters: `zoompan`, `setpts`, `crop`, `overlay`, `loudnorm`, `xfade`) | The cutting engine | LGPL/GPL, free | **Used in the pilot** for the real-footage cut, speed ramps, punch-ins and loudness |
| **Playwright + HTML/CSS** (our current tool) | Renders animated text as transparent frames over the footage | Apache 2.0, free | **Kept for typography only**. Never again as the whole video |
| **Remotion** | React-based video, with timeline, compositions, audio and captions | Free for individuals and **companies of up to 3 people**, commercial use included; bigger companies pay (creators $25/seat/month; automators $0.01/render, $100/month minimum) ([pricing](https://www.remotion.dev/docs/license/pricing), [licence](https://remotion.dev/docs/license)) | **Best next step** if Parallax is ≤3 people: real video timelines, frame-exact audio. Confirm the headcount with the owner |
| **Motion Canvas** | TypeScript animation library + editor | MIT ([GitHub](https://WWW.GITHUB.COM/motion-canvas/motion-canvas); a GPL switch was discussed in [#1015](https://github.com/orgs/motion-canvas/discussions/1015)) | Good for explainer graphics (orbits, timelines); weaker for footage-heavy cuts |
| **Kokoro-82M** (TTS) | Open voice model | Apache 2.0 ([model card](https://huggingface.co/hexgrad/Kokoro-82M)); depends on espeak-ng (GPLv3) | Already our settled voice |
| **Piper** (TTS) | Lighter TTS | Engine MIT; many voices are non-commercial ([tts.ai](https://tts.ai/tools/open-source-tts/)) | Not needed |
| After Effects-style templates | — | Free templates usually need After Effects (paid) | Skip: no new paid services |
| AI video (Wan 2.2, LTX) | — | See `sections/ai-video.md` | Already tested; below the bar. Not for this |

---

## 4. Real footage (video, not stills): public-domain NASA sources found

NASA media is generally not copyrighted. Credit NASA, imply no endorsement, and don't use the NASA logo on its own ([NASA media guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media)). Partner-tagged material may carry the partner's rights.

| Footage | Source | Use |
|---|---|---|
| DART impact: the official NASA broadcast (94 min, 1080p; DART camera feed, countdown, mission control at impact) | images.nasa.gov `20220926-GSFC-DARTs_Impact_with_Asteroid_Dimorphos_REV1a` | **Used** (a 75 s window). Graphics are burned in, so it's cropped to the DART camera box and the control-room shot |
| DART launch, rocket cameras (506 s, 720p, natural sound) | images.nasa.gov `KSC-20211123-MH-AJW01-0001-SpaceX_DART_Isolated_Launch_Views_WON_3290675` | **Used** (liftoff, space) |
| DART Recap Video (107 s, 1080p, 2026) | images.nasa.gov `DART Recap Video` | **Used: the observatory and star field shots only.** Its music isn't used, and its close-up impact images (probably ASI's LICIACube) are avoided until their licence is checked |
| DART's final images (stills) | nasa.gov "DART's Final Images Prior to Impact"; "DART's Penultimate View" | **Used** |
| NASA's Oct 11, 2022 announcement (60 min) | images.nasa.gov "NASA's DART Mission, First-Ever Planetary Defense Test" | Next version: the "confirmed" moment |
| Perseverance / MOXIE | images.nasa.gov (Perseverance selfie PIA24542, MOXIE PIA24176) and the MOXIE audio (PIA26041) | For a MOXIE v3 |
| Paralysis study | no public-domain video found | Ask the study team (PNAS 2026) |

---

## 5. The pilot: DART v3.1 (`tools/social-render/dart-v3.mjs`, 42.8 s; output `social-dart-v3.1.mp4`)

**The plot:** a crash on purpose (hook) → the mission and its doubt (stakes) → the approach (rising tension) → signal lost, silence, mission control erupts (turning point) → "But did it move?" (the question reopens) → 73 seconds needed, 33 minutes achieved (reveal) → the first time in history (payoff) → Parallax end card.

| Time | Shot (real footage) | On screen | Sound |
|---|---|---|---|
| 0.0–2.4 | DART's live camera, surface rushing in | **NASA crashed this spacecraft into an asteroid.** → *slam* "On purpose." | hit |
| 2.4–5.0 | Launch camera, liftoff | November 2021. The mission: prove we can push an asteroid off course. | NASA's real launch roar |
| 5.0–7.2 | Launch camera, in space | 10 months. More than 400 million miles. | whoosh |
| 7.2–9.8 | DART's image of Didymos and Dimorphos | The target: Dimorphos. · A 170-metre moon of the asteroid Didymos. Neither is a threat to Earth. | whoosh |
| 9.8–16.2 | DART's camera, the approach (×4.4 speed; label "DART's camera · sped up") | It had never been tested at full scale. → *typed* "Even if we do everything right… we might still miss." | riser |
| 16.2–19.6 | Final seconds (near real time) | Final seconds. | accelerating ticks, second riser |
| 19.6–20.4 | The partial last image | **Signal lost.** | hard cut to silence |
| 20.4–21.0 | Black | — | silence |
| 21.0–24.6 | Mission control, 26 Sep 2022 | *slam* **IMPACT.** (white flash) | NASA's real cheering + hit |
| 24.6–28.4 | Observatory, then star field | But did it move? · Before impact, one orbit around Didymos took about 12 hours. | whoosh |
| 28.4–32.2 | DART's image of Dimorphos | Success meant cutting it by at least **73 seconds.** | pad |
| 32.2–36.2 | Star field, dimmed | Telescopes on Earth measured it: it cut it by → *slam* **33 minutes.** · "Source: NASA Science" | hit |
| 36.2–38.6 | DART's surface image | The first time humanity purposely changed the motion of a celestial object. | pad resolves |
| 38.6–42.8 | End card | Parallax tracks humanity's biggest goals: what moved, what's in the way. · This one: Earth protected from asteroid impacts · @parallaxprogress | chime |

**QA: GO (Jan 1) after 3 fixes, all applied:** 170 m (not 160 m); "DART's camera · sped up" on the sped-up approach (the hook's label says "sped up" too); "Before impact, one orbit around Didymos took about 12 hours.", then on the reveal: "Telescopes on Earth measured it: it cut it by 33 minutes." (v3.1)

**Sources for every line (for QA):**
- "On purpose", "first full-scale demonstration" → "never been tested at full scale", "not a threat to Earth", "about 12 hours", "at least 73 seconds", "33 minutes", "purposely changed the motion of a celestial object": NASA Science, [Didymos & Dimorphos](https://science.nasa.gov/solar-system/asteroids/didymos/).
- 170 m: NASA Science, [Didymos & Dimorphos](https://science.nasa.gov/solar-system/asteroids/didymos/) (updated Nov 2026: "about 560 feet (170 meters) in diameter"; QA). The 2022 figure of 160 m is superseded.
- "Prove we can push an asteroid off course": the NASA recap video, "We're doing this mission to prove that we can deflect an asteroid."
- "10 months. More than 400 million miles": the NASA recap video's on-screen text ("10 months and more than 400,000,000 miles traveled").
- The quote: NASA, "DART Recap Video" (2026), https://images.nasa.gov/details/DART%20Recap%20Video, at 0:45.8–0:53.5. Full sentence: "Even if we do everything right — our sensors work well, our spacecraft is doing well — even then, we might still miss." On screen it's shortened to "Even if we do everything right… we might still miss." The ellipsis stands for "— our sensors work well, our spacecraft is doing well — even then,". NASA doesn't name the speaker in the video or its subtitles, so it's credited to the video.
- November 2021: NASA launch video (Nov 23, 2021, US time); promise #167.
- Mission control, 26 Sep 2022: NASA broadcast.
- Signal lost: NASA ("impact occurred during transmission of the final image").

**Still weak, and the next steps:**
- The DART camera feed is low-resolution by nature, and its crop is upscaled a little.
- The control-room shot is a crop of the broadcast (about 2×), so it's softer than the rest.
- A Kokoro voiceover pass is the next test: the research says voice helps in the first 3 s.
- The Remotion port (if the ≤3-person licence applies) would give cleaner timing and transitions.
