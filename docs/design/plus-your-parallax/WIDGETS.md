# Your Parallax widgets: candidates and ranking (Dec 28 2026)

This is for the widget feed mock (https://claude.ai/artifact/AntJEg7mi8dS1omypif6T7). That mock already has 8 widgets. These are 13 more, all built from data we already have.

Every candidate:
- costs $0 a month, with no per-member AI;
- uses only numbers from the database;
- is scoped to the member's picks (see DATA.md).

The coverage figures are live counts from Dec 28, across the 32 live goals.

## New candidates

| # | Widget | What it shows | Data | Question it answers | Size |
|---|---|---|---|---|---|
| 1 | **What's blocking** | The blocked problems on your goals, with the plain blocker and its kind (funding, materials, knowledge, instruments, attention) | `nodes` (status, blocker_kind, plain_blocker) | What's in the way right now? (20 problems are blocked across all goals) | S |
| 2 | **What it needs most** | Your goals' problems counted by blocker kind, e.g. Fusion: 9 knowledge, 7 materials, 3 instruments, 2 attention, 1 funding | `nodes.blocker_kind` | Is it money, science or policy that's missing? | S |
| 3 | **Who's working on it** | Verified organisations on your goals and their problems, with city and donate link | `goal_orgs` (name, city, why, problems, donate_url) | Who's actually doing this, and can I back them? (32 of 32 goals) | S |
| 4 | **Next due** | The one next dated item across your picks, as a countdown: a trial readout, a promise year or a forecast date | `node_evidence.extra.upcoming`, `promises.due_year`, `prediction_questions.due` | What happens next, and when? | S |
| 5 | **Cheapest next step** | The lowest-cost **sourced** next step on your goal, with its range | `node_costs` (sourced only) | What would a small amount of money unlock? (26 of 32 goals have sourced cards) | S |
| 6 | **Research heat** | Papers a year on your goal or watched problem, and the 3-year change | `node_field_years`, `goal_intel` (growth, papers_3y) | Is attention on my problem rising or fading? (32 of 32) | S |
| 7 | **Money moving** | New US federal grants on your goals, with recipient, agency, amount and problem | `grant_awards` | Is money flowing to it, and to whom? (16 of 32 goals; 10 new grants in 30 days) | S |
| 8 | **Trials to watch** | Your goals' clinical trials by phase, with their completion dates | `trial_pipeline` (phase, status, sponsor, completion) | How close are treatments to patients? (12 health goals) | S |
| 9 | **The number** | One sourced spending fact on your goal, rotated weekly | `budget_facts` (fact, amount_usd, year, source_url) | How much is being spent, by whom? (32 of 32) | S |
| 10 | **Promise record** | How your goals' promises turned out: kept, partly, broken and still open | `promises.status` | Can I trust the timelines I hear? (21 judged so far; 12 goals have no promises) | S |
| 11 | **Neglected but rising** | A problem on your goal whose research is growing faster than typical on less money than typical | `radar_opportunities`, `node_field_years`, `grant_awards` | Where would help count most? (7 of 32 goals today) | S |
| 12 | **Newest paper** | The latest well-cited paper on a problem you watch, with its title, venue, year and link | `node_papers`, `papers` (year, cites, url) | What's the newest serious research on my problem? | S |
| 13 | **Make a call** | An open forecast question on your goal, with its due date; you record your call privately | `prediction_questions`, `predictions` | What do I think happens next? (7 goals; 1 call made so far) | M |

Dropped: **Fundraiser pulse**. `goal_fundraisers` has 170 rows, but none has `raised_cents` above 0, so there's nothing real to show yet. Video widgets are out (the owner doesn't want video in Plus).

## Ranking (all 21)

Ranked by how useful each is to a curious member:

| Rank | Widget | Note |
|---|---|---|
| 1 | Goal tracker | |
| 2 | What's blocking | |
| 3 | Problem tracker | |
| 4 | Who's working on it | |
| 5 | Your keystone | |
| 6 | Next due | |
| 7 | Cheapest next step | |
| 8 | Upstream goal | |
| 9 | What it needs most | |
| 10 | Your story | |
| 11 | Research heat | |
| 12 | Money moving | |
| 13 | Promise check | |
| 14 | The number | |
| 15 | Trials to watch | Health goals only |
| 16 | Promise record | |
| 17 | Newest paper | |
| 18 | New idea | |
| 19 | Neglected but rising | |
| 20 | Challenge for you | |
| 21 | Make a call | |

**The weakest, honestly:**
- **Make a call:** only 7 goals have open questions, and 1 call has ever been made.
- **Neglected but rising:** only 7 goals qualify today.
- **Challenge for you:** close to the "challenges presented differently" rejection.
- **Promise record:** thin data, and empty for 12 goals.
- **Trials to watch:** health goals only.

Each of these should hide itself when there's no data for your picks, rather than show an empty card.
