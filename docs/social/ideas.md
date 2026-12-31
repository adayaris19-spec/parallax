# Parallax post ideas, ranked by expected reach

The brainstorm from `research.md`, for the owner's review. Nothing here is made yet. Once the owner has reviewed it, the week pack (`week1.md`, parked as a draft) gets rebuilt around the winners.

**How they're ranked:** by how well each idea hits what drives reach (section 6 of `research.md`): sends, awe, moderate debate, recurring formats, timing. That's a judgement, not a forecast. Week 1's numbers will reorder the list.

**Accuracy stays strict.** Each idea names the database rows it needs. Where we don't have the data yet, it says so.

**What we have today** (Dec 31, 2026):
- 78 promises on live goals: 2 kept, 11 partly kept, 8 broken, 12 unclear, 45 still open;
- 838 sourced cost facts (`budget_facts`);
- yearly research counts for every problem (`node_field_years`);
- 61 rendered Watch videos in R2;
- sourced posts every day, plus the app's goal globe.

## The ranked list

| # | Idea | Format | Why it should spread | Needs |
|---|---|---|---|---|
| 1 | **"NASA's Moon plans, checked: the scorecard."** Six dated NASA plans recorded between 2005 and 2013, each with its verdict: 0 kept, 2 partly, 4 broken. | Carousel (cover + one slide per promise + "next up: Artemis") | Big name, a clear scoreboard, moderate debate ("is that fair?"), save-worthy. Spreads on Artemis news. | Promises #6, #8, #9, #10, #178, #179. Count verified: #6 and #8 partly kept; #9, #10, #178 and #179 broken. Sources are NASA reports (#9, #178, #179) or papers describing NASA's plan (#6, #8, #10); the slides must say which. **Ad candidate.** |
| 2 | **"This exists now": the Artemis III rocket on the pad** | Reel, 15–20 s, real NASA footage + our text | Awe; the post itself is news; NASA footage is public domain. Hook: "NASA's next crewed rocket just rolled to the pad." | `posts` #463 (NASA: the Artemis III SLS core stage and boosters reached Pad 39B on Dec 28 for a tanking test). New footage from NASA's library needs the Shorts chat. **Ad candidate.** |
| 3 | **"Will a crew fly to Mars by 2028?"** | Story poll + X poll, then a feed card of the results | A famous name, a real date, a debate everyone has an opinion on. Ties to Make your call. | Promise #5 and `prediction_questions` `promise:5`. Only one Musk Mars date is in the database, so a full "every Mars date Musk has given" scorecard needs more promises added and checked first (ask the Manager or QA). |
| 4 | **"The promise record."** Of 21 promises Parallax could check after their date passed: 2 kept, 11 partly kept, 8 broken. | One-image chart, then a carousel of the most famous ones | A shocking ratio, social currency ("did you know?"), our own original data. | `promises` on live goals with status kept/partly/broken. Must say "promises Parallax tracks", not "all promises". |
| 5 | **Launch-day promise check** (newsjack template) | A ready-made card that QA has checked days earlier, posted within 1 hour of liftoff | Timing: launch days bring the biggest space audiences (Artemis II streams peaked near 4 million live viewers). | The goal's promises with verdicts. Template below. |
| 6 | **"Then vs now": battery storage cost** | Two-number card | Practical value plus a surprise. "One year: $165 → $117 per kWh." | `budget_facts` #128 (BloombergNEF 2025: $117/kWh, down 31% from $165). |
| 7 | **"Then vs now": the cost of flying to space** | Two-number card | Huge number contrast; space fans share it. | Shuttle: $409M per flight in 2010 (`budget_facts` #1869). **There's no reusable-rocket price in the database yet.** It has to be added with a source before this can run. |
| 8 | **"FDA approves the first multi-cancer blood test"**, plus what it costs and what's still unproven | Carousel | Personal stakes (health), news people want to send to their parents. | `posts` #472 (FDA, Dec 15), `budget_facts` #435 ($949 list price, not covered by Medicare). The source headline also says the main trial missed its goal; the carousel must include that. |
| 9 | **"22 papers → 363": the fusion magnet race** | Chart (built, `week1/day3`) | A clear chart and takeaway is what OWID says spreads best. | `node_field_years` fusion b4.1. |
| 10 | **"A superconductor at −6 °C… at 2 million atmospheres"** | Single card or 15 s Reel | Curiosity gap ("room-temperature superconductors?") closed honestly. | `posts` #358. "−6 °C" is our conversion of 267 K, labelled as such. |
| 11 | **"Not every deadline slips": China ended blinding trachoma a year early** | Card | Rare good news; awe at the human scale. | Promise #36 (built, `week1/day4`). |
| 12 | **"Back on the Moon by 2020." Promise vs reality Reel** | Reel (existing render) | The owner's "fire" format. | Promises #10, #6. **On hold:** the "Even auditors doubted it" line needs a source or a re-cut (Manager, Dec 31). |
| 13 | **"Open questions with a date"**: a weekly "Will it happen?" on a different goal each time | Story poll series | A recurring format plus a debate; each poll feeds Make your call. | `prediction_questions` with `kind = 'promise'` (4 today: #181, #17, #5, #177). |
| 14 | **"What moved this week" in 5 slides** | Weekly carousel, every Monday | A recurring, save-worthy habit; the same day as the Monday email. | That week's `posts`, claim-checked. |
| 15 | **"The problem nobody talks about"**: one bottleneck per goal (for example tritium breeding for fusion) | Carousel | Curiosity gap plus feeling in the know. | `nodes` (`plain_title`, `plain_why`) and that node's papers. |
| 16 | **"Setback of the week"** | Card | Honesty builds trust and invites debate; rarer than hype posts. | Setback `posts` (for example #352 rock weathering). |
| 17 | **Collab posts with a lab or student space society** | Any of the above, co-authored | Lands in both audiences' feeds. | A partner who agrees; the owner asks them. |
| 18 | **"How close is it?"**: the goal globe or progress bar for 4 goals | Reel or carousel | Identity ("my goal") and a comparison. | `goals.progress`. QA should check how progress is computed before we show it publicly. |

## The 5 formats the Manager asked for, with examples

### 1. Promise tracker scorecards
- **Hook:** "NASA's Moon plans, 2005–2013. We checked every date."
- **Slides:**
  1. Cover: "0 kept. 2 partly. 4 broken."
  2. Ares I: crewed flights early 2010s → broken (#178).
  3. Ares V: lander for crewed Moon missions late 2010s → broken (#179).
  4. Orion carrying astronauts to and from the Moon by 2014 → partly kept, first crewed trip around the Moon in 2026 (#6).
  5. Lunar fission power demo by 2013 → partly kept (#8).
  6. Resource Prospector launch 2020 → broken, cancelled in 2018 (#9).
  7. Astronauts back by 2020 → broken (#10).
  8. "Next: astronauts at the south pole by 2030. Make your call." (#11)
- **Caption:** "Six dated NASA Moon plans in our records, from 2005 to 2013. Here's each one, checked against what happened, with sources on every slide. The next date is 2030. Kept or broken?" plus up to 5 hashtags.
- **X:** "NASA's dated Moon plans, 2005–2013, checked: 0 kept, 2 partly, 4 broken. Every verdict sourced 🧵". A thread of 6 posts, link in the last reply.
- **Why it spreads:** a big name, a verdict people argue about, save-worthy, and evergreen. It re-spreads whenever Artemis is in the news.
- **"Every Mars date Musk has given":** not possible yet. Only one is in the database (#5). It needs new promise rows with sources (Manager or QA).

### 2. Then vs now
- **Hook:** "2024: $165. 2025: $117." Then: "The price of a complete grid battery system, per kWh, in one year."
- **Card:** two big numbers, the % change, the source (BloombergNEF Energy Storage Systems Cost Survey 2025).
- **Caption:** "A complete battery storage system cost $165 per kWh on average in 2024. BloombergNEF's 2025 survey: $117, down 31%. In China it was $101. Cheaper storage is what lets solar and wind run at night. Source: BloombergNEF, Energy Storage Systems Cost Survey 2025."
- **X:** "Grid battery systems, global average price per kWh: 2024 $165 → 2025 $117 (−31%). China: $101. Source: BloombergNEF 2025 survey."
- **Why it spreads:** a surprise plus practical value; easy to understand in 1 second.
- **Gaps:** the sun's and the genome's price falls and launch cost per kg aren't in our database. Each needs a sourced `budget_facts` row first.
- **For QA:** "lets solar and wind run at night" is general background; keep it only if a source we hold supports it.

### 3. "This exists now" wow Reels (15–25 s)
- **Example A: Artemis III's rocket on the pad.**
  - 0–1.5 s: wide shot of the stack, text "This just rolled to the launch pad."
  - 1.5–8 s: the crawler move, "A 4-mile trip on NASA's crawler, for Artemis III."
  - 8–15 s: "Next: a fuelling test at Pad 39B."
  - 15–20 s: "Artemis III is planned as a 2027 docking test in Earth orbit. The Moon landing comes on Artemis IV, in 2028." (From the verdict on promise #10.) Don't call Artemis III a Moon flight: it isn't one.
  - Source: `posts` #463 (NASA).
  - The footage must actually show this rocket (the owner's rule: footage has to show the story). NASA images are public domain.
- **Example B: ITER.** Fusion for Energy says two more machines for ITER's port plugs have arrived (`posts` #478). Only if real ITER footage exists in our library; otherwise skip.
- **Why it spreads:** awe (the strongest positive share driver in the research), news, and real footage.
- **Needs:** the Shorts Pipeline chat to cut it from public-domain footage. Our 61 live Watch renders are the older v2 style the owner finds "empty" (`docs/shorts/SUMMARY.md`), so don't post those as they are.

### 4. "Will it happen?" polls
- **Hook:** "Crew to Mars by 2028?" (Story poll; the X poll runs for 1 day).
- **Script:** the promise as recorded, its source, the poll, "make your call on Parallax", and a next-day result frame. Built: `week1/day6-story-poll-mars-2028.png`.
- **Others ready:**
  - "Mouse brain fully mapped by 2028?" (#177)
  - "Australia 50–100% wind and solar by 2027?" (#17)
  - "Life-detection instruments for Mars under $200M by 2026?" (#181; due now)
- **Why it spreads:** moderate controversy, identity, and taking part.

### 5. Newsjack templates (post within 1 hour)
- **A. Launch:** "[Rocket] just launched. In [year], [agency] said [promise]. Verdict: [kept/broken]." Card: our standard promise card with a red "LIVE" kicker.
  - Prepare before each launch, with QA checking 24 h ahead.
  - Upcoming in our feed: Super Heavy on the Florida pad (`posts` #473), Artemis III's fuelling test (#463).
- **B. Fusion headline:** "[Lab] reports [result]. Where fusion stands: [the one bottleneck it touches] and [its research curve]."
  - Ready: the magnets chart, plus the node's plain title.
  - Post only with the lab's own release or paper as the source.
- **C. Health approval:** "[Agency] approved [X]. What it does, what it costs, what's still unproven." (The Galleri structure.)
- **Rule for all three:** if QA can't check it within the hour, wait. Late beats wrong.

## Ideas that need the owner on camera (optional)

Faces drive reach for the biggest science accounts (Hank Green, Everyday Astronaut).

1. **"I checked every dated NASA Moon plan"**: the owner talking to camera over the scorecard slides. Combines the strongest idea (#1) with a face.
2. **Launch-day reaction:** a selfie video at liftoff with the promise card. Launch days are peak attention.
3. **"Answering your comments"**: reply to a real comment with a sourced Reel, Hank Green's highest-performing format.
4. **"Why I built Parallax"**, 30 s: the founder story for Show HN and Product Hunt week.
5. **"Make your call" with me**: the owner says their own call on a promise and explains why, then invites viewers to make theirs.

## The 3 ad candidates (if the owner boosts at $5–10/day)

1. **The NASA Moon scorecard carousel** (#1): evergreen, sourced, invites debate, and saves keep paying off.
2. **"This exists now": the Artemis III rocket** (#2): the widest appeal, with awe and no prior knowledge needed.
3. **"The promise record" chart** (#4): unique to Parallax, and it explains the product in one image.

Ads are the owner's decision and a new spend, so this is a suggestion only. Boost a post only after it has already done well organically.
