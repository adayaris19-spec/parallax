# Mocks: the top 3 ideas (for QA, then the owner)

Finished-looking mocks of the three strongest ideas from `ideas.md`, in the site's look (the logo, the `#5C64F0` accent, Geist type, dark cards). Nothing has been posted. The phone and X frames are mockups: they show no likes or view counts, because those would be invented numbers. Built Dec 31, 2026.

Every slide image is a real 1080×1350 post (feed, PNG) or 1080×1920 frame (Reel, JPG), ready to upload once QA and the owner approve.

**Updated Dec 31 with QA's fact-check** (passed on by the Manager): promise #8 is now broken, the promise record is recounted from the live database to 20 (#7 is now unclear and out; #33 now has sources and stays in). The Reel was cleared as it is. Photo-based images are now JPG, which brings the folder from 14 MB to under 4 MB.

| Idea | Instagram mock | X mock | Post assets |
|---|---|---|---|
| 1. NASA Moon scorecard (carousel, 7 slides) | `mocks/ig-scorecard.jpg` | `mocks/x-scorecard.jpg` | `mocks/scorecard/slide-1.png` … `slide-7.png` |
| 2. "This exists now": the Artemis III rollout (Reel storyboard, 5 frames) | `mocks/ig-reel.jpg` | `mocks/x-reel.jpg` | `mocks/reel/frame-1.jpg` … `frame-5.jpg` |
| 3. The promise record (carousel, 3 slides) | `mocks/ig-record.jpg` | `mocks/x-record.jpg` | `mocks/record/slide-1.png` … `slide-3.png` |

---

## 1. NASA Moon scorecard: "6 NASA Moon deadlines. 0 kept."

**Slides**
1. Hook: "6 NASA Moon deadlines. 0 kept." Six tiles (1 amber for partly kept, 5 red for broken), then "Swipe for each one →". Footnote: "Six dated NASA Moon-programme deadlines, recorded between 2005 and 2013".
2. Ares I and Ares V (said 2006, due 2015 and 2019): **Broken ×2**. Both cancelled in 2010; Ares I flew one suborbital test in 2009; Ares V never flew.
3. Orion to and from the Moon by 2014 (said 2010): **Partly kept**. Built, but uncrewed tests only in 2014 and 2022; first crewed trip around the Moon in April 2026; no landing.
4. A lunar fission power demo by 2013 (said 2009): **Broken**. No complete system was shown working in realistic conditions by 2013.
5. A NASA ice-drilling rover launching in 2020 (said 2013): **Broken**. Cancelled in 2018; VIPER cancelled in 2024, then revived.
6. Astronauts back on the Moon by 2020 (said 2005): **Broken**. Target moved to 2024 in 2019 and slipped; Artemis II flew around the Moon in April 2026 without landing.
7. Next deadline: NASA astronauts at the south pole by 2030; the first Artemis landing is now planned for Artemis IV in 2028. Call to action: "Kept or broken? Make your call. parallaxprogress.com · link in bio".

Each slide names the promise's source and its verdict sources at the bottom.

**Instagram caption**
> Six dated NASA Moon-programme deadlines, 2005–2013. We checked each one against what happened: 0 kept, 1 partly kept, 5 broken.
>
> Ares I and Ares V were cancelled in 2010. Orion flew its first crew around the Moon in April 2026; the deadline was 2014. No complete lunar fission power system was shown by 2013. Resource Prospector never launched. And "back on the Moon by 2020" didn't happen: Artemis II flew around the Moon in April 2026 without landing.
>
> Next up: astronauts at the south pole by 2030. Kept or broken?
>
> Sources are on every slide. Every promise and its verdict: link in bio.
>
> #NASA #Artemis #MoonBase #SpaceHistory #SpaceExploration

**X (thread of 7, one slide per post)**
> Six dated NASA Moon-programme deadlines, 2005–2013, checked against what happened:
>
> 0 kept
> 1 partly kept
> 5 broken
>
> Every verdict sourced 🧵

The link goes in the last reply.

**Sources:** promises #178, #179, #6, #8, #9, #10, #11 (`promises`: `claim`, `made_year`, `due_year`, `status`, `verdict`, `verdict_sources`).

**QA notes (applied)**
- #8 is now `broken` in the database, so the hook stays "0 kept" with 1 partly kept and 5 broken.
- #6 now lists NASA's Artemis II page in its `verdict_sources`, and slide 3 cites it.
- #10's source is a surgery-journal review describing NASA's plan; slide 6 says so. I tried to cite NASA's Exploration Systems Architecture Study (2005) instead, but the copy I could get was only the preface and contents, so I couldn't confirm its wording. If QA has a text copy, slide 6 can cite it.
- "Said" years are the `made_year` of each source document, not necessarily the year NASA first announced the date.

---

## 2. "This exists now": the Artemis III rocket rolls out (Reel storyboard, about 22 s)

| Time | Frame | On-screen text | Photo used in the mock |
|---|---|---|---|
| 0:00–0:02 (hook) | `reel/frame-1.jpg` | "The next Artemis rocket just rolled out." | NASA / John Kraus, `NHQ20261228_admin_0026`: the stack next to the Vehicle Assembly Building, Dec 28, 2026 |
| 0:02–0:07 | `reel/frame-2.jpg` | "4 miles on a crawler." / "From the Vehicle Assembly Building to Launch Pad 39B." | NASA / Sam Lott, `SLS_KSC_Artemis III Short Stack Rollout_11` |
| 0:07–0:12 | `reel/frame-3.jpg` | "Core stage and twin boosters." / "Next: a fuelling test at the pad." | NASA / Sam Lott, `SLS_KSC_Artemis III Short Stack Rollout_1` |
| 0:12–0:18 | `reel/frame-4.jpg` | "Artemis III: a 2027 docking test in Earth orbit." / "The Moon landing is planned for Artemis IV, in 2028." | NASA / John Kraus, `NHQ20261228_admin_0029` |
| 0:18–0:22 (end) | `reel/frame-5.jpg` | "NASA's plan: back on the Moon by 2020. Will 2028 hold?" / "Make your call · parallaxprogress.com" | Logo card |

All four photos are real Artemis III rollout photos from NASA's image library (images.nasa.gov, Dec 28, 2026). NASA media isn't copyrighted, and the credit is printed on each frame.

**Instagram caption**
> The next Artemis rocket just rolled to the pad.
>
> On Dec 28, NASA moved the Artemis III core stage and twin solid rocket boosters 4 miles from the Vehicle Assembly Building to Launch Pad 39B on crawler-transporter 2, for a tanking test.
>
> Artemis III is planned as a 2027 docking test in Earth orbit. The first Artemis Moon landing is planned for Artemis IV, in 2028. In 2005, the plan was the Moon by 2020.
>
> Sources: NASA (Dec 28, 2026 rollout); Parallax's promise check on "back on the Moon by 2020". Photos: NASA / John Kraus, Sam Lott.
>
> #Artemis #NASA #SLS #MoonBase #SpaceExploration

**X:** "The next Artemis rocket just rolled out: core stage and twin boosters, 4 miles on a crawler to Pad 39B. Artemis III is a 2027 docking test in Earth orbit. The Moon landing is planned for Artemis IV, in 2028." Attach the video; the link goes in a reply.

**Sources:** `posts` #463 (NASA: the core stage and boosters moved on crawler-transporter 2 from the VAB to Pad 39B, about 4 p.m. EST on Dec 28, for a tanking test); promise #10 (verdict: Artemis III docking test in 2027, Artemis IV landing in 2028; the 2005 source).

**What the Shorts chat needs for the real cut**
- **Video, not stills:** NASA's own rollout video of Dec 28, 2026, from NASA's YouTube or images.nasa.gov video (a time-lapse of the crawler, the move out of the VAB doors, arrival at Pad 39B). Search images.nasa.gov for "Artemis III Short Stack Rollout", media type video.
- **If there's no video:** a slow push-in on these four stills. The owner rejected slideshow feel, so this is a fallback only.
- **Sound and voice:** the settled voice (Kokoro `am_michael`, speed 1.12) and documentary subtitles, per `docs/shorts/SUMMARY.md`.
- **What not to use:** Artemis II footage presented as Artemis III, or the Shuttle.
- Other usable NASA photos from the same day: the Artemis III crew on the crawlerway (`NHQ20261228_admin_0034`). Naming the astronauts needs a source in our database first, so the mock leaves them out.

**For QA**
- "The next Artemis rocket": Artemis III comes after Artemis II, as stated in promise #10's verdict.
- "Fuelling test" is our plain word for NASA's "tanking test".
- The mock avoids "crewed", because our database doesn't say whether Artemis III flies a crew.

---

## 3. The promise record: "We checked 20 promises after their deadline passed. 2 were kept."

**Slides**
1. Hook plus a stacked bar: 2 kept · 10 partly kept · 8 broken. Footnote: what was counted (deadline passed, checkable against sources, as of Dec 31, 2026); 13 more were too unclear to call and aren't counted.
2. "The 2 that were kept":
   - NASA's DART hit the asteroid moon Dimorphos on 26 Sep 2022 (#167; verdict: NASA Science, "Didymos & Dimorphos"; PNAS 2023).
   - China ended blinding trachoma in 2015, a year early (#36).
3. "The 8 that were broken", each with its deadline year and promise #: #176, #8, #178, #2, #179, #10, #9, #33 (the WHO's 2020 target that no TB-affected household would face catastrophic costs). Then "45 more are still open. Make your call on them."

**Instagram caption**
> We checked 20 promises after their deadline passed. 2 were kept.
>
> 10 were partly kept and 8 were broken. The two that held: NASA's DART spacecraft hitting an asteroid moon in 2022, on schedule, and China ending blinding trachoma a year early.
>
> These are the promises Parallax tracks whose deadline has passed and that could be checked against sources. 13 more were too unclear to call. Every verdict cites its sources: link in bio.
>
> 45 more are still open. Which one would you bet on?
>
> #ScienceNews #SpaceExploration #GlobalHealth #Progress

**X:** "We checked 20 promises after their deadline passed. 2 were kept. 10 partly. 8 broken. The 2 kept: NASA's DART asteroid hit, and China ending blinding trachoma a year early." The link goes in a reply.

**Sources:** `promises` joined to `goals` where `goals.status = 'ready'`. Live counts on Dec 31, 2026, matching QA's: kept 2, partly 10, broken 8 (20 checked), unclear 13, pending 45.

**QA notes (applied)**
- #7 is now `unclear` and isn't counted.
- #33 now has `verdict_sources` (García Baena et al. 2021, "The Global and Individual Economics of Tuberculosis"; Portnoy et al. 2023, "Costs incurred by people receiving tuberculosis treatment in low-income and middle-income countries") and stays broken.
- #8 is broken, with NASA sources (the 2013 Technology Demonstration Unit plans and 2016 test results).
- The DART slide cites NASA Science's "Didymos & Dimorphos" page.
- "On schedule" for DART: the promise said launch in 2021 and impact in late 2022; the verdict says November 2021 and 26 Sep 2022.
- **On the posting day:** re-run the count and re-render if it has changed. The counts move as promises are checked.

---

## New database rows the next formats need (proposal; nothing written)

For the Manager and QA, who decide and run SQL. I'm read-only. QA's rules: Musk dates only from verbatim primary sources; a forecast isn't a promise; and no solar row for now.

### Musk's Mars dates (goal `mars`)

| Action | Claim | Due | Primary source to quote verbatim |
|---|---|---|---|
| New row | First crewed Mars flight around 2024, with cargo flights in 2022 (the 2017 plan) | 2024 | Musk's published text of his 2017 IAC talk, "Making Life Multi-Planetary", *New Space* (2018). QA: confirm the DOI and the exact sentence. |
| New row | The 2016 plan's dates for the first uncrewed and crewed flights | per text | Musk, "Making Humans a Multi-Planetary Species", *New Space* (2017), his 2016 IAC talk. QA: quote the dates as written; the 2018 uncrewed and 2024 crewed dates in news coverage may not be in this text. |
| Merge into #5 | Sep 2024: uncrewed Starships to Mars in two years, crewed flights in four if they land safely (2028) | 2028 | Musk's own post on X, Sep 2024 (reported by [Reuters via KSL](https://www.ksl.com/article/51135792/spacex-plans-to-send-five-uncrewed-starships-to-mars-in-two-years-musk-says)). Add the post's URL to #5's `source` and quote it. |
| Skip | 2020 "humans on Mars by 2026" and Mar 2022 "2029" | — | Add only if the original interview or post is found and quoted. |
| Skip | May 2025 "50-50 chance of an uncrewed Starship at the end of 2026" | — | A forecast, not a promise (QA). |
| Skip | 2000 "humans on Mars as early as 2009" | — | Secondary sources only (QA). |

### "Then vs now" prices (`budget_facts`)

| Goal | Fact | Source and caveat |
|---|---|---|
| `reusable-rockets` | Cost to launch 1 kg to low Earth orbit, Space Shuttle vs Falcon 9 | [CSIS Aerospace Security, "Space Launch to Low Earth Orbit: How Much Does It Cost?"](https://aerospace.csis.org/data/space-launch-to-low-earth-orbit-how-much-does-it-cost/) (updated Sep 1, 2022). Record the dollar year with the number: CSIS describes its trend in then-year dollars, and [Our World in Data's copy](https://ourworldindata.org/grapher/cost-space-launches-low-earth-orbit) uses constant 2021 dollars, so check which one the figure is in, and say the figure is for a dedicated launch. |
| `cancer-blood-test` | Cost per human genome, 2001 vs the latest year | [NHGRI, DNA Sequencing Costs: Data](https://www.genome.gov/sequencingcostsdata). The row and any post must carry NHGRI's caveat: it is an *estimate* for sequencing a human-sized genome, not the cost of a specific project. |
| `grid-storage` | Already in the database: battery storage $165 → $117/kWh, 2024 → 2025 | `budget_facts` #128 (BloombergNEF) |
| (none) | Solar module price | No solar row for now (QA). |
