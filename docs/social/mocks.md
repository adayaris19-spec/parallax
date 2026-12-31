# Mocks: the top 3 ideas (for QA, then the owner)

Finished-looking mocks of the three strongest ideas from `ideas.md`, in the site's look (the logo, the `#5C64F0` accent, Geist type, dark cards). Nothing has been posted. The phone and X frames are mockups: they show no likes or view counts, because those would be invented numbers. Built Dec 31, 2026.

Every slide image is a real 1080×1350 post (feed) or 1080×1920 frame (Reel), ready to upload once QA and the owner approve.

| Idea | Instagram mock | X mock | Post assets |
|---|---|---|---|
| 1. NASA Moon scorecard (carousel, 7 slides) | `mocks/ig-scorecard.png` | `mocks/x-scorecard.png` | `mocks/scorecard/slide-1.png` … `slide-7.png` |
| 2. "This exists now": the Artemis III rollout (Reel storyboard, 5 frames) | `mocks/ig-reel.png` | `mocks/x-reel.png` | `mocks/reel/frame-1.png` … `frame-5.png` |
| 3. The promise record (carousel, 3 slides) | `mocks/ig-record.png` | `mocks/x-record.png` | `mocks/record/slide-1.png` … `slide-3.png` |

---

## 1. NASA Moon scorecard: "6 NASA Moon deadlines. 0 kept."

**Slides**
1. Hook: "6 NASA Moon deadlines. 0 kept." Six tiles (2 amber for partly kept, 4 red for broken), then "Swipe for each one →".
2. Ares I and Ares V (said 2006, due 2015 and 2019): **Broken ×2**. Both cancelled in 2010; Ares I flew one suborbital test in 2009; Ares V never flew.
3. Orion to and from the Moon by 2014 (said 2010): **Partly kept**. Built, but uncrewed tests only in 2014 and 2022; first crewed trip around the Moon in April 2026; no landing.
4. A lunar fission power demo by 2013 (said 2009): **Partly kept**.
5. A NASA ice-drilling rover launching in 2020 (said 2013): **Broken**. Cancelled in 2018; VIPER cancelled in 2024, then revived.
6. Astronauts back on the Moon by 2020 (said 2005): **Broken**. Target moved to 2024 in 2019 and slipped; Artemis II flew around the Moon in April 2026 without landing.
7. Next deadline: NASA astronauts at the south pole by 2030; the first Artemis landing is now planned for Artemis IV in 2028. Call to action: "Kept or broken? Make your call. parallaxprogress.com · link in bio".

Each slide names the promise's source and its verdict sources at the bottom.

**Instagram caption**
> NASA set six dated Moon deadlines between 2005 and 2013. We checked each one against what happened: 0 kept, 2 partly kept, 4 broken.
>
> Ares I and Ares V were cancelled in 2010. Orion flew its first crew around the Moon in 2026, 12 years after the 2014 date. Resource Prospector never launched. And "back on the Moon by 2020" didn't happen: Artemis II flew around the Moon in April 2026 without landing.
>
> Next up: astronauts at the south pole by 2030. Kept or broken?
>
> Sources are on every slide. Every promise and its verdict: link in bio.
>
> #NASA #Artemis #MoonBase #SpaceHistory #SpaceExploration

**X (thread of 7, one slide per post)**
> NASA's dated Moon deadlines, 2005–2013, checked against what happened:
>
> 0 kept
> 2 partly kept
> 4 broken
>
> Every verdict sourced 🧵

The link goes in the last reply.

**Sources:** promises #178, #179, #6, #8, #9, #10, #11 (`promises`: `claim`, `made_year`, `due_year`, `status`, `verdict`, `verdict_sources`).

**For QA**
- **#8 (lunar fission demo):** the status is `partly`, but the verdict text only says NASA did *not* show the system by 2013. Either the verdict needs the partial part (what *was* tested) or the status is `broken`. If it becomes broken, the hook is still "0 kept" (1 partly, 5 broken), and slides 1 and 4 change.
- **#6:** "April 2026" for Artemis II comes from the verdict text. Its only `verdict_sources` entry is IEEE Aerospace Conference 2019, so the slide also cites NASA 2026 (from promise #10's sources). Please confirm.
- **#10:** the promise source is a surgery journal paper *describing* NASA's plan, not NASA itself. Slide 6 says so.
- **"Said" years** are the `made_year` of each source document, not necessarily the year NASA first announced the date.
- **Caption:** "12 years after the 2014 date" is our arithmetic (2026 − 2014).

---

## 2. "This exists now": the Artemis III rocket rolls out (Reel storyboard, about 22 s)

| Time | Frame | On-screen text | Photo used in the mock |
|---|---|---|---|
| 0:00–0:02 (hook) | `reel/frame-1.png` | "The next Artemis rocket just rolled out." | NASA / John Kraus, `NHQ20261228_admin_0026`: the stack next to the Vehicle Assembly Building, Dec 28, 2026 |
| 0:02–0:07 | `reel/frame-2.png` | "4 miles on a crawler." / "From the Vehicle Assembly Building to Launch Pad 39B." | NASA / Sam Lott, `SLS_KSC_Artemis III Short Stack Rollout_11` |
| 0:07–0:12 | `reel/frame-3.png` | "Core stage and twin boosters." / "Next: a fuelling test at the pad." | NASA / Sam Lott, `SLS_KSC_Artemis III Short Stack Rollout_1` |
| 0:12–0:18 | `reel/frame-4.png` | "Artemis III: a 2027 docking test in Earth orbit." / "The Moon landing is planned for Artemis IV, in 2028." | NASA / John Kraus, `NHQ20261228_admin_0029` |
| 0:18–0:22 (end) | `reel/frame-5.png` | "NASA's plan: back on the Moon by 2020. Will 2028 hold?" / "Make your call · parallaxprogress.com" | Logo card |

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

## 3. The promise record: "We checked 21 big promises after their deadline passed. 2 were kept."

**Slides**
1. Hook plus a stacked bar: 2 kept · 11 partly kept · 8 broken. Footnote: what was counted (deadline passed, checkable against sources, as of Dec 31, 2026), and that 12 more were too unclear to call and aren't counted.
2. "The 2 that were kept":
   - NASA's DART hit the asteroid moon Dimorphos on 26 Sep 2022 (#167; verdict: PNAS 2023, The Planetary Science Journal 2022).
   - China ended blinding trachoma in 2015, a year early (#36).
3. "The 8 that were broken", each with its deadline year and promise #: #7, #176, #178, #2, #179, #10, #9, #33. Then "45 more are still open. Make your call on them."

**Instagram caption**
> We checked 21 big promises after their deadline passed. 2 were kept.
>
> 11 were partly kept and 8 were broken. The two that held: NASA's DART spacecraft hitting an asteroid moon in 2022, on schedule, and China ending blinding trachoma a year early.
>
> These are the promises Parallax tracks whose deadline has passed and that could be checked against sources. 12 more were too unclear to call. Every verdict cites its sources: link in bio.
>
> 45 more are still open. Which one would you bet on?
>
> #ScienceNews #SpaceExploration #GlobalHealth #Progress

**X:** "We checked 21 big promises after their deadline passed. 2 were kept. 11 partly. 8 broken. The 2 kept: NASA's DART asteroid hit, and China ending blinding trachoma a year early." The link goes in a reply.

**Sources:** `promises` joined to `goals` where `goals.status = 'ready'`. Counts by status on Dec 31, 2026: kept 2, partly 11, broken 8, unclear 12, pending 45.

**For QA**
- "21 big promises" is our label for the 21 checked promises. Our set is what our pipeline found in papers, not every promise ever made, and the footnote says so.
- "On schedule" for DART: the promise said launch in 2021 and impact in late 2022; the verdict says November 2021 and 26 Sep 2022.
- #7 (a Shuttle-tank habitat "could be achievable by 2000") is a 1990 feasibility estimate rather than a commitment. Is it fair to list it as "broken"? If not, drop it and change slide 3 and the totals.
- The counts change as promises are checked, so re-run the query on the day of posting.

---

## New database rows the next formats need (proposal; nothing written)

These are for the Manager and QA, who decide and run SQL. I'm read-only. Exact figures must be read from each source before a row is added; the values below are what public coverage reports.

### Every Mars date Musk has given (new `promises` rows, goal `mars`)

| Said | Claim to record | Due | Source to cite (check the primary) |
|---|---|---|---|
| 2016 | An uncrewed SpaceX vehicle to Mars as early as 2018 | 2018 | Coverage of Musk's 2016 Mars plan; [Aerospace America (AIAA)](https://aerospaceamerica.aiaa.org/features/a-closer-look-at-spacexs-mars-plan/) |
| 2016 | A first crewed Mars mission launching around 2024 | 2024 | Same |
| 2020 | Humans on Mars by 2026 (2025 best case) | 2026 | News coverage; find the original interview |
| Mar 2022 | Humans landing on Mars in 2029 | 2029 | News coverage; find the original post or interview |
| Sep 2024 | About five uncrewed Starships to Mars in two years; crewed flights four years out if they land, so 2028 | 2026 / 2028 | [Reuters via KSL, Sep 2024](https://www.ksl.com/article/51135792/spacex-plans-to-send-five-uncrewed-starships-to-mars-in-two-years-musk-says) |
| May 2025 | A 50-50 chance of an uncrewed Starship to Mars at the end of 2026 | 2026 | [Al Jazeera, May 30 2025](https://www.aljazeera.com/news/2025/5/30/musk-says-50-50-chance-of-sending-uncrewed-starship-to-mars-by-late-2026) |

Existing row #5 (crewed by about 2028) overlaps with the Sep 2024 row; QA should merge them or keep one. The 2018, 2024 and 2026 deadlines have already passed, so they can be checked now. A 2000 claim ("humans on Mars as early as 2009") appears only in secondary coverage; add it only if a primary source is found.

### "Then vs now" prices (new `budget_facts` rows)

| Goal | Fact | Source |
|---|---|---|
| `reusable-rockets` | Cost to launch 1 kg to low Earth orbit: the Space Shuttle vs Falcon 9 (and Falcon Heavy), in constant dollars | [CSIS Aerospace Security, "Space Launch to Low Earth Orbit: How Much Does It Cost?"](https://aerospace.csis.org/data/space-launch-to-low-earth-orbit-how-much-does-it-cost/) (updated Sep 2022); also [Our World in Data](https://ourworldindata.org/grapher/cost-space-launches-low-earth-orbit) |
| `grid-storage` or a solar goal | Solar PV module price per watt, 1976 vs the latest year (reported as about $96.5/W in 1976 and $0.31/W in 2023, in 2024 dollars) | [Our World in Data, solar PV prices](https://ourworldindata.org/grapher/solar-pv-prices) (IRENA and Nemet data). Read the exact values from the CSV |
| `cancer-blood-test` or `slow-aging` | Cost per human genome, 2001 vs the latest year | [NHGRI, DNA Sequencing Costs: Data](https://www.genome.gov/sequencingcostsdata). NHGRI warns these are estimates for a human-sized genome |
| `grid-storage` | Already in the database: battery storage $165 → $117/kWh, 2024 → 2025 | `budget_facts` #128 (BloombergNEF) |

Our goals don't include a solar-power goal. The solar row fits `grid-storage` only loosely, so the Manager should decide where it goes.
