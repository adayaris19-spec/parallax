# Four bolder formats only Parallax can make (concept mocks)

The owner's verdict on the mocks (Dec 31): "not really unique, it wouldn't catch engagement or attention." So these drop the plain text slide and build on what only Parallax has: **a map of each goal's problems with a status for every one, dated promises with verdicts, and a calendar of open calls.**

Each concept below has a hook line, keyframes (PNG/JPG under `docs/social/concepts/`, with the motion written on each frame), sound, an optional owner-on-camera version, why it stops the scroll, and the database rows behind every claim. Nothing has been posted. **QA: GO (Dec 31), with its fixes applied:** the loading-bar hook, the Promise Court countdown (no computed gap), the DART wording and source, and the Blocker's title taken from the node.

**Standing rule from QA:** no computed gaps, delays or percentage changes on screen unless a source states the number. Every Blocker episode uses the node's own `plain_title` and `plain_blocker`, re-checked when the episode is made.

**My ranking:**
1. **Promise Court**: the strongest identity and a built-in reason to follow (the next case).
2. **The Blocker**: the most ownable, because nobody else has the map.
3. **Loading bar**: instantly recognisable, but its percentage needs careful labelling (see the warning below).
4. **Guess before you swipe**: the cheapest to make and best for comments, but the least ownable.

---

## 1. "Humanity's loading bar" (Reel, about 16 s; one goal per episode)

**Hook:** "Parallax maps 26 problems between us and a Moon base." → "Solved so far: 0."

| Keyframe | What happens |
|---|---|
| `loading-bar/k1.jpg` (0:00–0:02) | Black screen. 26 empty slots tick in one by one, with "LOADING…" under them. |
| `loading-bar/k2.jpg` (0:02–0:07) | The slots fill by status: 25 amber (moving), 1 red (blocked). The counter "Solved so far: 0" pulses. |
| `loading-bar/k3.jpg` (0:07–0:11) | "Parallax progress score: 48%" counts up, with its definition on screen and the How it's made link. |
| `loading-bar/k4.jpg` (0:11–0:16) | Zoom into the bottleneck slot: "Keep the power on through the 2-week lunar night." Plus the one blocked problem (international rules for lunar sites). |

**Sound:** a soft tick per slot, a rising tone as they fill, a dull thud on the red slot. The same sound signature every episode.

**Why it stops the scroll:** "Loading…" is a universal visual, and "0 solved" contradicts what people expect. Every episode looks the same, so people learn to recognise it.

**⚠ The honest framing is the point.** The score is (solved × 1 + moving × ½) ÷ problems (`setup/functions/map-goal/index.ts`, line 561). Goals score 36–56%, and many of them have **0 problems solved**, because "moving" counts half. So a bare "Fusion 41%" bar would read as "41% of the way to fusion", which it isn't. The mock therefore leads with the **counts** (0 solved / 25 moving / 1 blocked), shows the % only with its definition, and links to `parallaxprogress.com/#/how/status`. I'd keep that rule for every episode.

**The all-goals episode:** across every goal Parallax tracks there are 727 problems: 17 solved, 644 moving, 20 blocked, 46 barely started. Hook: "We mapped 727 problems standing between us and humanity's biggest goals. 17 are solved."

**Owner on camera (optional):** a voiceover or face in the corner. "I mapped every problem standing between us and a Moon base. Here's how many are solved."

**Rows:** `goals.progress` and `bottleneck_key` (moon-base: 0.481, b3.1); `nodes` statuses for goal 2 (25 in_progress, 1 blocked: b6.4); all-goal counts from `nodes` on live goals, Dec 31.

---

## 2. "Promise Court" (Reel, about 18 s; numbered episodes)

**Hook:** a paper card: *"A return to the moon by 2020."* On record 2005 · deadline 2020 · NASA's plan. "The court will now check the record."

| Keyframe | What happens |
|---|---|
| `promise-court/k1.jpg` (0:00–0:03) | Case No. 001. The promise types onto a paper card, and a gavel sounds on "2020". The source quote is on the card. |
| `promise-court/k2.jpg` (0:03–0:08) | A countdown: years tick 2005 → 2020, the bar flashes at the deadline, then keeps running in red and lands on the label "Dec 2026: no landing yet". |
| `promise-court/k3.jpg` (0:08–0:14) | "The evidence": three dated exhibits drop in (2019 reset to 2024; Apr 2026 Artemis II around the Moon, no landing; landing now planned on Artemis IV in 2028), each with its source. |
| `promise-court/k4.jpg` (0:14–0:18) | The **BROKEN** stamp slams onto the card. Then the next case is teased: Ares V. |

**Sound:** typewriter, then a clock ticking faster, then silence, then the stamp's thud. The same courtroom open and close every episode, like a podcast intro.

**Why it stops the scroll:** a clear story structure (charge, evidence, verdict) and a built-in cliffhanger. Viewers guess the verdict during the countdown, and episode numbers give a reason to follow (moderate debate, plus a series people collect).

**The run is ready:** 20 verdicts (2 kept, 10 partly kept, 8 broken), so 20 episodes, and a mix of verdicts keeps it from becoming predictable. Episode ideas:
- No. 002 Ares V (#179, broken)
- No. 003 DART (#167, kept)
- No. 004 China trachoma (#36, kept)
- No. 005 Orion (#6, partly kept)

**Owner on camera (optional):** the owner as the clerk who reads the charge, then cut to the card. The stamp stays graphic.

**Rows:** promise #10: `quote` (verbatim, from the International Journal of Surgery 2005 paper describing NASA's plan), `made_year`, `due_year`, `verdict`, `verdict_sources` (Physics Today 2019; NASA 2026).

---

## 3. "Guess before you swipe" (carousel, 3 slides; also works as a Reel)

**Hook:** "In 2021, NASA's DART mission planned to crash a spacecraft into the asteroid system Didymos by late 2022. KEPT? BROKEN?"

| Slide | What's on it |
|---|---|
| `guess/s1.jpg` | The promise, plus two big answer buttons, KEPT? and BROKEN?. "Make your guess, then swipe →" |
| `guess/s2.jpg` | A clue: "It launched in November 2021." The target is Dimorphos, the small moon of Didymos. "Changed your guess? Swipe →" |
| `guess/s3.jpg` | The answer: a **KEPT** stamp. DART hit Dimorphos on 26 Sep 2022 and shortened its orbit, on schedule. "What did you guess? Tell us below." |

**Why it stops the scroll:** a curiosity gap that slide 3 closes (Loewenstein, in `research.md`). Most people expect space deadlines to slip, so a KEPT answer surprises them, and the swipe itself is engagement. Alternate kept and broken answers so it never becomes guessable.

**Avoiding engagement bait:** Meta demotes posts that ask people to comment a specific word (`research.md` §5). So the copy asks "What did you guess?", a real question, and never says "Comment KEPT".

**As a Reel:** a 3-second freeze on the question with a ticking timer, then the stamp.

**Owner on camera (optional):** the owner guesses on camera first and gets it wrong.

**Rows:** promise #167: claim and quote from Atchison et al., "Trajectory challenges and considerations for NASA's DART mission" (Johns Hopkins APL, 2021): "DART will launch in 2021 and impact the binary target Didymos in September or October of 2022." `made_year` 2021, `due_year` 2022, status kept, verdict (launched Nov 2021; struck Dimorphos 26 Sep 2022; shortened its orbit), `verdict_sources` (NASA Science "Didymos & Dimorphos"; PNAS 2023; Vandenberg Space Force Base).

---

## 4. My pick: "The Blocker" (Reel, about 18 s; one blocked problem per episode)

**Hook:** "Fusion power has 22 problems left. One is stuck."

| Keyframe | What happens |
|---|---|
| `the-blocker/k1.jpg` (0:00–0:02) | Fusion's real map of problems grows on screen: branches draw, nodes pop in by status. |
| `the-blocker/k2.jpg` (0:02–0:06) | The counts (18 moving, 3 barely started, 1 blocked). Everything dims except the red node, and the camera dives into it. |
| `the-blocker/k3.jpg` (0:06–0:13) | Inside the node: its `plain_title`, "Secure enough enriched lithium-6 for blankets." It isn't sold in the amounts fusion needs; the one proven large-scale method, COLEX, uses lots of mercury and is mostly shut down outside a few countries; cleaner methods are still lab or design work. |
| `the-blocker/k4.jpg` (0:13–0:18) | "Who's working on it, and what would unblock it?" The camera pulls back out to the whole map, with the red node still glowing, and the fusion page link. |

**Why it beats the other three:**
- **Nobody else has this picture.** The map of problems with a status per node is Parallax's core product, so this format can't be copied without building Parallax.
- **The surprise is specific:** "fusion is blocked by… a lithium isotope?" That's social currency, the kind of thing people send with "did you know?".
- **It leads into the product:** the CTA is "who's working on it", which is the goal page, Ideas and Challenges.
- **There are 20 episodes ready:** one for each blocked problem in the database today.

**Sound:** a low drone while the map grows, a "whoosh" on the dive, and narration over the node text.

**Owner on camera (optional):** the owner stands in front of the map (screen recording behind) and points: "this one".

**Rows:** `nodes` for goal 3 (statuses as rendered; b3.4 is blocked, `blocker_kind` materials, `plain_blocker` text verbatim, 6 independent sources). The map layout follows the real keys b1.1–b5.4.

**Next episodes ready:**
- Mars: radiation shielding for the trip (b2.1, 8 sources).
- Malaria: long-term funding (b5.1).
- Superbugs: Staph aureus and Klebsiella vaccines (b2.3).
- Moon base: international rules for lunar sites (b6.4).

---

## What these need to become real videos

- **Rendering:** all four are motion graphics with no stock footage, so they avoid the owner's footage complaints. The Shorts Pipeline chat can render them with the existing tools: HTML frames plus ffmpeg, as for the v2 videos.
- **Sound:** voice from the settled Kokoro voice. The scores are original, with no trending audio, since we don't know which trends are live when this posts; any trend has to be picked on posting day.
- **Look:** dark background, the `#5C64F0` accent, Geist type. Promise Court adds a paper card, a serif face (Instrument Serif) and a gold case number as its own identity.
- **Captions** follow the rules in `research.md`: hook first, source named, up to 5 hashtags.
- **Cost:** no new paid services.
