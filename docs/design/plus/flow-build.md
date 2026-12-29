# Plus flow build: awards, mission dates, waiting list, alerts (Dec 28 2026)

These are owner-approved items 1, 2, 6 and 7 from the value audit (`docs/design/plus-your-parallax/VALUE.md` on `claude/plus-personal-v2`), plus B (the waiting list lives in Calendar). Branch `claude/plus-flow`, cache px-v155. Not merged or deployed.

Deploying needs, in order:
1. Run `setup/schema-goal-dates.sql`.
2. Deploy the functions `missions`, `market`, `terminal` and `push`.
3. Merge the page.

## 1. NASA and DOE contracts in Money moving (`market`)

- A second USAspending search per goal: contracts (types A–D) from NASA and DOE, $1M and up, last 90 days, on the goal's existing validated phrases. It's kept to on-topic awards, with the same rule as grants.
- The results go into `grant_awards`. A contract's `award_id` starts with `CONT_`, a grant's with `ASST_`.
- Checked live on Dec 28 with the Moon base phrases: it returns, for example, a $9.0M NASA contract to Lanteris Space for lunar regolith sampling (SAMPLR).
- **Limit:** USAspending's time filter matches awards with any money moved in the window. So, as with grants today, an older award can appear when it gets a new obligation.

## 2. Mission and launch dates in Calendar (`missions`, new; `goal_dates`, new)

- **Launches:** daily, from Launch Library 2's upcoming launches (free; 2 calls a day). A launch is matched to a live goal by whole-word keywords in its name and mission description. "Asteroid" alone doesn't count, so mining missions don't land under Planetary defense.
  - The date keeps LL2's precision: an exact day, or "no earlier than February 2027", "Q1 2027" or "second half of 2027".
  - Test on Dec 28: 11 launches matched, for example Griffin Mission One (Feb 2027), IM-3 (Q1 2027) and Blue Moon Pathfinder 2 with VIPER (Q4 2027).
- **Milestones, computed from JPL for missions our maps cite:**
  - Europa Clipper's arrival at Jupiter, from the Horizons trajectory (Life beyond Earth b3.2): Apr 11 2030, about 810,000 km from Jupiter's centre at a 6-hour step.
  - Apophis's 2029 Earth flyby, from SBDB close approaches (Planetary defense b2.3): Apr 13 2029, about 38,000 km from Earth's centre.
- **Calendar:** shows them as "Launch" and "Arrival". The heading is now "Coming up", because these go past 18 months.

## 6. Ripples and keystones count more than posts (`terminal`)

- **Ripples:** a federal award of $5M+ is labelled a contract or a grant. A trial readout date that came due last month or this month on a linked problem is now a ripple too ("Came due").
- **Keystones:** a problem's 30-day moves now count new $1M+ awards on it, as well as posts.

## 7. Alerts offered up front

- A "Get an alert … Turn on alerts" card at the top of Your Parallax and of Calendar. It shows only while this browser can still be asked (https, not yet decided, not declined), and it's gone once alerts are on.
- Follow and Watch already offer alerts; that's unchanged.

## B. The waiting list in Calendar

- **Every Calendar item** (trial, promise, launch, arrival) has "Add to waiting list" (quiet) and "Alert me" (adds it and turns alerts on). The keys go into `px_watch`: `tr:<nct>`, `pr:<id>`, `dt:<goal_dates id>`.
- **A "Waiting list N" chip** filters the Calendar to them.
- **"Resolved"** lists promises judged in the last 90 days, each with its verdict (Kept, Partly kept, Broken, Unclear) and the verdict text. It opens on the waiting list.
- **Push:** a waiting-list trial month or launch or arrival date that arrives sends one alert ("Launch due", "Arrival due", "Trial readout due this month"). Exact times come from LL2; month dates arrive on the 1st at 09:00 UTC+1. Promise verdicts already alert, through `pr:` keys.
- **Shots:** `calendar-waiting-390.png` and `calendar-waiting-list-390.png`, from a mock terminal answer built from real items.

## 4. Promise discovery: no run needed

11 live goals have no promises:
- 8 were searched between Dec 8 and Dec 28 and found none (the harvest only keeps explicit dated promises).
- 3 were never searched: Clean orbits, Earthquake early warning and Life beyond Earth. The hourly promises job takes never-searched goals first, so it reaches them on its own, at about $0.05 each (one harvest call).

A manual re-run of the 8 would read the same papers and likely find nothing again, so I didn't run it, and nothing was spent.

## Checks

All four functions bundle with esbuild, and the page's inline scripts pass `node --check`. The Calendar was rendered in Chromium at 390 px with no page errors.
