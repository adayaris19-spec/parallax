> **Superseded (Dec 31, 2026).** This first draft was parked when the owner asked for research first (`research.md`, `ideas.md`), and its images were removed from the branch. The current work is in `mocks.md`.

# Parallax on Instagram and X: week 1 pack (draft for QA, then the owner)

Seven posts for **Mon Jan 4 to Sun Jan 10, 2027**. Every fact below comes from a row in our database, and that row is named under each post so QA can check it. Times are UTC+1. Nothing here has been posted; the owner posts by hand.

**Links:** Instagram captions can't hold clickable links, so they say "link in bio" (the bio link is parallaxprogress.com). X posts carry the full link with `?utm_source=x`. Bio and Story links use `?utm_source=instagram`. Note: the site has no analytics (the privacy page promises no trackers), so UTM tags only help if we count them ourselves later. For now, use the clicks each app reports (see the playbook).

**Posting times** are starting points, not measured results. Weekday lunchtime and early evening in UTC+1 also reach the US East Coast's morning. After week 1, move each slot to the hours that Instagram Insights shows our followers are online.

**Images:** `docs/social/week1/`, 1080×1350 feed posts and a 1080×1920 Story, in the site's own type and colours.

| Day | Date | Type | Post | Time (UTC+1) |
|---|---|---|---|---|
| 1 | Mon Jan 4 | Promise check | NASA's Ares V: broken | 13:00 |
| 2 | Tue Jan 5 | What moved | Superconductivity near 270 K under pressure (advance) | 18:00 |
| 3 | Wed Jan 6 | Big-picture chart | Fusion magnet research per year, 2000–2025 | 13:00 |
| 4 | Thu Jan 7 | Promise check | China's trachoma target: kept | 18:00 |
| 5 | Fri Jan 8 | What moved | Rock dust in a young Welsh forest removed little CO₂ (setback) | 13:00 |
| 6 | Sat Jan 9 | Story poll | Will a human crew fly to Mars by 2028? | 11:00 |
| 7 | Sun Jan 10 | Reel | "Back on the Moon by 2020": promise vs reality | 19:00 |

---

## Day 1 · Mon Jan 4 · Promise check: Ares V (broken)

**Image:** `week1/day1-promise-ares-v.png`

**Instagram caption**
> In 2006, NASA engineers wrote that "late next decade" the Ares V rocket would carry a lunar lander into orbit for crewed Moon missions.
>
> Verdict: broken. Ares V was cancelled in 2010 along with NASA's Constellation program and never flew, so no crewed Moon missions happened in the 2010s. Artemis II flew a crew around the Moon in April 2026, on a different rocket.
>
> Parallax tracks promises like this across every goal it follows and checks each one when its date passes.
>
> Promise: Sumrall et al., "A New Heavy-Lift Capability for Space Exploration: NASA's Ares V Cargo Launch Vehicle", NASA STI Repository, 2006. Verdict: Neufeld, "Back to the Moon ... to stay?", Physics Today, 2023; NASA's Artemis II page.
>
> Every promise and its sources: link in bio.
>
> #NASA #Artemis #SpaceHistory #MoonBase

**X (≤280)**
> 2006: NASA said its Ares V rocket would lift a lunar lander for crewed Moon missions by the late 2010s.
> Verdict: broken. Cancelled in 2010, never flew.
> Sources (NASA STI 2006; Physics Today 2023):
> parallaxprogress.com/?utm_source=x#/g/reusable-rockets/promises

**Tag:** NASA (Instagram `@nasa`, X `@NASA`). Nobody else: the promise and verdict sources are NASA's report and Physics Today.

**Database:** `promises` #179 (goal `reusable-rockets`): claim, quote, `source`, `verdict`, `verdict_sources`.

---

## Day 2 · Tue Jan 5 · What moved: La–Sc–H superconductivity (advance)

**Image:** `week1/day2-moved-la-sc-h.png`

**Instagram caption**
> A new Nature study reports superconductivity starting at 258–267 K in a lanthanum–scandium hydride.
>
> The team built tiny LaSc₂ starting pieces with ion-beam tools, then made the hydride at 240–260 GPa. The result backs earlier near-room-temperature reports that another study had failed to repeat.
>
> The catch: 240–260 GPa is more than two million times normal air pressure. This is physics progress, not a material you can build wires from.
>
> Source: Du et al., "Evidence for superconductivity onset close to 270 K in pressurized ternary La–Sc–H", Nature, 2026.
>
> Where room-temperature superconductors stand: link in bio.
>
> #Superconductors #Physics #MaterialsScience #Nature

**X (≤280)**
> Superconductivity onset at 258–267 K in a La–Sc hydride, made at 240–260 GPa. It backs earlier near-room-temperature reports another study couldn't repeat.
> Still needs crushing pressure.
> Du et al., Nature 2026: doi.org/10.1038/s41586-026-11367-w

**Tag:** Nature (Instagram `@nature`, X `@Nature`). Authors' labs only after checking their affiliations on the paper page and finding an official lab account; our database doesn't store affiliations.

**Database:** `posts` #358 (`room-temperature-superconductors`). QA's claim check marked it `fixed` and noted that "closest yet to room temperature" and a "−3 °C" figure were not supported. Neither is used here. "More than two million times air pressure" is our own arithmetic: 240 GPa ÷ 101,325 Pa ≈ 2.37 million.

---

## Day 3 · Wed Jan 6 · Big picture: fusion magnet research per year

**Image:** `week1/day3-chart-fusion-magnets.png` (bar chart, 2000–2025)

**Instagram caption**
> Strong magnets are one of the hard problems between fusion and the grid. Research on them is growing fast.
>
> Journal articles and reviews matching "high temperature superconducting magnet fusion" in the OpenAlex research database: 22 in 2000, 60 in 2010, 189 in 2020, 363 in 2025.
>
> These are search matches, so some papers will only touch the topic. The trend is what matters: roughly 16 times as many papers a year as in 2000.
>
> Source: OpenAlex, counted by publication year, articles and reviews only (preprints excluded). Counted by Parallax on Dec 30, 2026. 2026 is left out because the year isn't complete.
>
> Fusion's full map of problems: link in bio.
>
> #Fusion #FusionEnergy #Superconductors #CleanEnergy

**X (≤280)**
> Papers per year matching "high temperature superconducting magnet fusion" in OpenAlex:
> 2000: 22
> 2010: 60
> 2020: 189
> 2025: 363
> Magnets are one of fusion's hard problems.
> parallaxprogress.com/?utm_source=x#/g/fusion

**Tag:** OpenAlex (X `@OpenAlex_org`; QA to confirm the handle). No fusion company or lab: the chart counts the whole field and names no one.

**Database:** `node_field_years`, goal 3 (`fusion`), node `b4.1` ("Build reliable, very strong superconducting magnets at scale"), years 2000–2025. Search query from `nodes.query`; method in `setup/functions/library/index.ts` (`type:article|review`, Zenodo excluded). `goals.counts_at` = 2026-12-30. 363 ÷ 22 = 16.5.

---

## Day 4 · Thu Jan 7 · Promise check: China's trachoma target (kept)

**Image:** `week1/day4-promise-trachoma.png`

**Instagram caption**
> In 2014, a review reported that China aimed to eliminate blinding trachoma by 2016.
>
> Verdict: kept. A 2016 review reports China reached the goal in 2015, a year early. In 2019 the WHO validated China as having eliminated trachoma as a public health problem.
>
> Trachoma is an infectious eye disease and one of the leading infectious causes of blindness. Not every health deadline slips.
>
> Promise: Wang et al., "Research progress of the epidemic situation and the prevention and control of trachoma", 2014. Verdict: Wang et al., "A review of trachoma history in China", Science China Life Sciences, 2016; China's National Health Commission (en.nhc.gov.cn), 2019.
>
> More promises, kept and broken: link in bio.
>
> #Trachoma #GlobalHealth #Blindness #PublicHealth

**X (≤280)**
> Promise: China would eliminate blinding trachoma by 2016.
> Verdict: kept. Reached in 2015; WHO validated elimination as a public health problem in 2019.
> Sources (Sci China Life Sci 2016; NHC 2019):
> parallaxprogress.com/?utm_source=x#/g/restore-sight/promises

**Tag:** WHO (Instagram `@who`, X `@WHO`), named in the verdict as the body that validated it. No others.

**Database:** `promises` #36 (`restore-sight`), re-checked by QA on Dec 28. **For QA:** "one of the leading infectious causes of blindness" is general background and not in the verdict text. Keep it only if a source we hold supports it (for example the Nature Reviews Disease Primers "Trachoma" paper in promise #37's `verdict_sources`); otherwise cut the sentence.

---

## Day 5 · Fri Jan 8 · What moved: rock weathering in a young forest (setback)

**Image:** `week1/day5-moved-rock-weathering.png`

**Instagram caption**
> Spreading crushed rock on land is one proposed way to pull CO₂ from the air. A four-year trial in Wales found it removed little in a young forest.
>
> On an 11.5-hectare reforestation site, soil water tests showed about 0.02 ± 0.04 tonnes of CO₂ removed per hectare per year through base cation export. Most weathering products stayed in the soil.
>
> The authors conclude that ecosystem feedbacks limit how much CO₂ rock weathering removes in early reforestation.
>
> Source: Jones et al., "Ecosystem feedbacks constrain carbon dioxide removal via enhanced rock weathering in early reforestation", Nature Communications, 2026.
>
> What carbon removal still needs: link in bio.
>
> #CarbonRemoval #ClimateScience #EnhancedWeathering #ClimateAction

**X (≤280)**
> Setback for rock weathering: 4 years of rock dust on an 11.5 ha Welsh reforestation site removed ~0.02 ± 0.04 t CO₂/ha/yr via cation export. Most products stayed in the soil.
> Jones et al., Nat Commun 2026: doi.org/10.1038/s41467-026-81136-w

**Tag:** Nature Communications (X `@NatureComms`; Instagram: none known, QA to confirm). Authors' labs only after checking affiliations on the paper.

**Database:** `posts` #352 (`carbon-removal`). QA's claim check marked it `fixed`: keep the ± 0.04 uncertainty, say "reforestation", not "forest", and don't say "almost no". This copy follows all three. **For QA:** the first sentence ("one proposed way to pull CO₂ from the air") is background from the paper's title (enhanced rock weathering for CO₂ removal), not a number.

---

## Day 6 · Sat Jan 9 · Story poll: "Make your call" on Mars 2028

**Image:** `week1/day6-story-poll-mars-2028.png` (1080×1920, dark). The dashed box marks where the poll sticker goes.

**Instagram Story**
- Poll sticker: **"Crew to Mars by 2028?"** with the options **Yes** / **No**.
- Link sticker: `https://parallaxprogress.com/?utm_source=instagram#/g/mars`, labelled **Make your call**.
- Next day: a second Story frame with the poll result and "See what everyone on Parallax called" plus the same link. Only post the site's crowd split if 5 or more people have called it (the app's own rule).

**Text on the image:** the promise as recorded ("Elon Musk publicly aimed for SpaceX to fly a human crew to Mars by about 2028"), its source, and "When 2028 ends, we check it against the record and show who called it."

**X version (X has native polls, 2 options, 1 day)**
> Elon Musk publicly aimed for SpaceX to fly a human crew to Mars by about 2028. Will it happen?
> Poll: Yes / No
> Make your call and see who called it right: parallaxprogress.com/?utm_source=x#/g/mars
> Source: UCT thesis on Mars settlement, 2018

**Tag:** SpaceX (`@spacex` / `@SpaceX`). Optional, because the source is a thesis about the claim and not SpaceX itself. Don't tag Elon Musk.

**Database:** `promises` #5 (`mars`, status `pending`, due 2028). Its "Make your call" question is `prediction_questions` key `promise:5`: "Will this promise be kept by 2028?", with this resolution rule: kept is yes; partly kept or broken is no.

**For QA:** the source is a 2018 University of Cape Town thesis reporting Musk's aim, not a SpaceX statement, so the copy says "publicly aimed" and "as recorded in". Check that the thesis contains it.

---

## Day 7 · Sun Jan 10 · Reel: "Back on the Moon by 2020"

**Video (existing render, not in the repo):** https://pub-e82a364f182748dabb3f95b2209b8fa0.r2.dev/renders/ref-ig-reel-moon-by-2020.mp4 (18.7 MB, made Oct 28 for the unposted Instagram pack). The owner called this one "fire" (`docs/shorts/SUMMARY.md`). Frame sheet: `docs/shorts/reference/frames-ig-reel-moon-by-2020.jpg`.

**What's on screen:** "2005 · Back on the Moon by 2020. That was the plan." → "2020 came. Nobody went." → "2019 · New deadline: 2024. Even auditors doubted it." → "Orion was meant to fly crews in 2014. It took until 2026." → "April 2026 · Artemis II · Humans flew around the Moon. They didn't land." → "Still no landing. Still no base."

**Instagram caption**
> In 2005, a published paper said astronauts would be back on the Moon by 2020.
>
> 2020 came and nobody went. In 2019 the US reset its target to 2024 under Artemis, and that slipped too. Artemis II flew four astronauts around the Moon on 1–10 April 2026, without landing. NASA now plans the first Artemis landing on Artemis IV in 2028.
>
> Verdict: broken.
>
> Sources: "Space exploration – Surgical insights and future perspectives", International Journal of Surgery, 2005 (the promise); Orion's timeline from Parallax's promise check on the Orion capsule.
>
> The Moon base goal, every promise and what's in the way: link in bio.
>
> #Artemis #NASA #MoonBase #SpaceExploration

**X (≤280, attach the video)**
> 2005: "back on the Moon by 2020."
> 2020: nobody went.
> April 2026: Artemis II flew four astronauts around the Moon. No landing.
> Next try: Artemis IV, planned for 2028.
> parallaxprogress.com/?utm_source=x#/g/moon-base/promises

**Tag:** NASA (`@nasa` / `@NASA`).

**Database:** `promises` #10 (Moon by 2020, broken) and #6 (Orion crewed by 2014, partly kept: first crewed trip in 2026).

**Problems for QA and the owner before this goes out:**
1. **"Even auditors doubted it."** No row in our database supports this, so as it stands the Reel breaks the accuracy rule. Either QA finds and adds a source (for example a NASA Inspector General or GAO report on the 2024 date), or the Reel is re-cut without that line by the Shorts Pipeline chat.
2. **The 2019 "New deadline: 2024" frame shows a Space Shuttle launch.** The Shuttle retired in 2011. That's a footage mismatch, not a false claim, but someone could call it out.
3. The verdict's newer facts (Artemis III as a 2027 docking test, the Artemis IV landing in 2028) are from the promise check and aren't in the video. Only the caption uses them.

---

## QA checklist (everything this pack depends on)

| # | Claim | Where it comes from |
|---|---|---|
| 1 | Ares V promise, 2006 quote; cancelled 2010; never flew; Artemis II crewed lunar flyby Apr 2026 | `promises` #179 |
| 2 | La–Sc–H onset 258–267 K at 240–260 GPa; ion-beam LaSc₂ precursors; backs earlier reports another study failed to repeat | `posts` #358 + claim check |
| 3 | HTS-magnet search counts 22 / 60 / 189 / 363 (2000 / 2010 / 2020 / 2025) | `node_field_years` goal 3, `b4.1` |
| 4 | China trachoma: target 2016, reached 2015, WHO validated 2019 | `promises` #36 |
| 5 | Wales trial: 11.5 ha, ~0.02 ± 0.04 t CO₂/ha/yr, most products retained in soil | `posts` #352 + claim check |
| 6 | Musk's aim for a crewed Mars flight by about 2028, as recorded in a UCT thesis (2018) | `promises` #5, `prediction_questions` `promise:5` |
| 7 | Moon by 2020 (2005 paper); reset to 2024 in 2019; Artemis II 1–10 Apr 2026, no landing; Artemis IV landing planned 2028 | `promises` #10 |
| 8 | Orion crewed by 2014; first crewed trip 2026 | `promises` #6 |
| 9 | "Even auditors doubted it" (Reel) | **No source in the database** |
