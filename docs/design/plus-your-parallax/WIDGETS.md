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

## Owner's picks (Dec 28, via the Manager)

**Keep:** Next due, Cheapest next step, Research heat, Money moving, New idea, Challenge for you, and one merged Promise widget (the latest verdict, with the kept / partly / broken record underneath). Your story, Goal tracker, Problem tracker and Your keystone stay too.

## Daily-change widgets: what really changes each day

Daily rates, measured on Dec 28 over the last 30 days:
- 6.7 posts a day across 32 goals.
- 27 of 32 goals got a daily story yesterday.
- About 4 new ideas a day.
- About 0.3 new grants a day.

So a member with 3 goals sees about 0.6 new posts a day. Daily widgets must handle quiet days honestly.

| Rank | Widget | What changes each day | Data | Size | Verdict |
|---|---|---|---|---|---|
| 1 | **Today's story** (Your story) | A new daily story for each goal | `daily_stories` (27 of 32 goals yesterday) | S | Keep: the most reliable daily change |
| 2 | **Days since the last move** (new) | Per pick, e.g. "Fusion: last advance Dec 27, 1 day ago". It ticks every day and resets when something moves | `posts` (kind, created_at) | S | Strong: honest, daily, no game |
| 3 | **Problem of the day** (new) | One of your goals' problems, rotating daily, with its status, blocker and sourced cost card. In about 25 days you've seen your whole map | `nodes`, `node_costs` (sourced only) | S | Strong: useful, and different every day |
| 4 | **Overnight** (Manager's 3) | One line: new posts, status changes and grants on your picks since your last visit, or "Quiet since yesterday" | `posts`, `goal_snapshots` (daily solved and blocked counts, for status changes), `grant_awards.first_seen` | S | Keep, as one line only, so it doesn't become the rejected digest |
| 5 | **The number, daily** (new; was weekly) | A different sourced spending fact on your goals every day | `budget_facts` (1,213 facts, about 38 a goal) | S | Good: more than a month of daily facts per goal |
| 6 | **Idea of the day** (folded into New idea) | The newest open idea on your goals, otherwise a daily rotation | `ideas` (about 4 new a day) | S | Fold into New idea |
| 7 | **Countdown** (Manager's 5) | Days to the nearest dated item | As Next due | none | Merge into Next due as "in N days". It already ticks daily |
| 8 | **Streak** (Manager's 1) | "You've checked in 5 days running", private, resetting quietly | Local only (`px.*` visit dates); no table | S | Weak: see the note below |
| — | **On this day** (Manager's 2) | — | — | — | Drop: no real day-level history (see below) |
| — | **Today's paper count** (Manager's 4) | — | — | — | Drop: the date isn't publication (see below) |

**Notes:**
- **Streak:** a run of visits is a game mechanic, close to the standing "no points, levels or ranks" rule, so it's the owner's call. A gentler option that still changes daily is "Following Fusion for 27 days" (from `follows.created_at`), with nothing to lose.
- **On this day:** posts only go back to Oct 25 2026, promises and papers carry a year but no day, and `records.published_at` has bad values (the earliest is "1500-01-01"). A day-accurate "on this day" would mean inventing dates.
- **Today's paper count:** `papers.created_at` is when Parallax fetched a paper, not when it was published. 33,600 were added in the last 24 hours by a library refresh, and papers carry only a year. "New papers today" would be misleading. Research heat already shows the honest yearly trend.

## Owner's verdicts on the daily widgets (Dec 28)

| Verdict | Widgets |
|---|---|
| Yes | Overnight; Streak (gentle and private: no badges, no shaming, a missed day resets quietly) |
| Try it | Number of the day |
| No | Days since the last move, Problem of the day |

Today's story isn't a widget: Your Parallax already opens to it when something moved.

## Retention: a reason to come back

**What exists today:**
- **`push`:** sends moves on followed goals, watched problems, promise verdicts, catalysts and ripples (Plus), and resolved calls. It's capped per day.
- **Email:** a weekly digest exists.
- **On the site:** the feed has "Since you were last here", and `#/you` has Milestones.

**The gap is reach and purpose, not pipes.** `push_subscriptions` has 1 row. Promise verdicts arrive in batches (16 this week, 1 the week before). Problem status changes are rare.

| Rank | Mechanic | What brings them back | Data and trigger | Frequency | Cost | Annoyance risk |
|---|---|---|---|---|---|---|
| 1 | **Waiting on → Resolved** (in `#/you`) | A list of the open loops you chose, each with its expected date: watched promises (due year), tracked trials (completion month), watched problems, your calls. When one resolves, it moves to Resolved with its verdict, and Your Parallax opens on it | `promises` (status, checked_at, due_year), `trial_pipeline.completion`, `nodes.status` with `goal_snapshots`, `predictions`/`prediction_questions` | Resolutions are rare but real; the list shows "next expected: Jul 2027" | $0 | Low: only what you chose |
| 2 | **Alerts that reach people** | The same `push`, offered at the moment it matters (just after Follow, Watch or a call), limited to big moves: verdicts, status changes, a date you track arriving. At most 3 a week by default. Email fallback: a "Resolved" line in the existing weekly email | `push_subscriptions`, `watch_alerts` (each sent once), existing `push` and digest | About 0–3 a week | $0 (web push; the existing email) | Medium if uncapped, so cap it and let members choose |
| 3 | **Overnight + streak, as the opener** | One line, "Since yesterday: 2 new posts on your goals" or "Quiet since yesterday", next to a private visit streak | `posts`, `goal_snapshots`, `grant_awards`, local visit dates | Daily | $0 | Low: private, nothing to lose |
| 4 | **Your calls** | Make a call on a dated question or promise ("kept by 2030?"). When it resolves you see it, and a push tells you. That's personal stakes without points | `prediction_questions` (57), `predictions` (1 call so far), push `res:` alerts exist | Rare resolutions | $0 | Low |
| 5 | **Unread on your map** | "3 problems on your goals changed since you looked; 1 unread", with per-problem read marks | `posts` per `node_key`, local read state | A few a week | $0 | Medium: inbox anxiety |
| 6 | **Number of the day** | A new sourced spending fact on your goals each day | `budget_facts` (1,213) | Daily | $0 | Low |
| 7 | **Your idea or challenge got a response** | When an idea you judged gets costed, or a challenge you took is reviewed, you see the result | `ideas`, `challenge_takers`/`challenge_work` | Rare | $0 | Low |
| 8 | **Date arrived** | On the day a trial completes or a promise year turns, a card: "Due now: no result in Parallax yet. See the trial record". Plus Calendar already has this logic | `node_evidence.extra.upcoming`, `promises.due_year` | Monthly at best | $0 | Low |

**My honest top 3:**
- **1 Waiting on → Resolved.** It's the purpose: you come back to see how things you chose turned out.
- **2 Alerts that reach people.** The pipes exist, but only 1 device is subscribed. Asking at the right moment is the biggest lever.
- **3 Overnight + streak.** It gives a reason on ordinary days, when nothing resolved.

Rows 1 and 2 cover the rare big moments; row 3 covers every other day.

## Standing rule for new ideas (owner, Dec 28)

Vet every idea before presenting it. Present only the ideas that pass, with a line on why each passed. Ask of each one:
- Would a real member open the app for this?
- Is it obvious or trivial?
- Is it already on the site, or on the rejected list?
- Does the data support it at today's volumes?
- Would it still be good after a month?

## Added by the owner: Goal posts

A square widget you swipe through: the posts of one goal you follow, newest first. One card per post shows the kind, the headline, the date and the source venue. Tapping a card opens the post. With several followed goals, there's one Goal posts widget per goal, or a goal switcher on the square.

- **Data:** `posts` (goal_id, kind, plain_headline, created_at, sources[0].venue), newest first, up to 10.
- **Volumes (30 days, live goals):** a median of 5 posts per goal; the range is 0 to 14. In total, goals have 1 to 28 posts; the newest goals have only a few, and one (a full wiring map of the human brain) has 1. A quiet goal shows its older posts with their real dates, never an empty square.
- **Why it passes:** it's the goal's own news in one place, it costs $0, it isn't on the rejected list, and every goal has posts. For quiet or new goals it shows the honest dates and fewer cards.

## Fresh batch, vetted (Dec 28)

I vetted 17 new candidates against the owner's rule. Three pass, plus one line to add to an existing widget. The rest failed for one of four reasons:
- already on the site (countries per goal, money by quarter, first-test costs, cost totals);
- misleading at today's data (trial enrollment sums run into the millions because of registries; the most-cited "shared" papers are generic reviews; research shares come from broad search queries);
- static after a month;
- a rejected idea again (comparing goals).

| Widget | What it shows | Data | Why it passes | Cost |
|---|---|---|---|---|
| **Back the problem** | A verified organisation working on a blocked or watched problem on your goals. For example, For All Moonkind and Open Lunar Foundation work on the Moon base's one blocked problem: international rules for lunar sites. Donate link included | `goal_orgs.problems` joined to `nodes` (blocked, or in your watches) | "How can I help with the part that's stuck?", answered exactly. 12 goals have an org on a blocked problem today. Not on the site in this form | $0 |
| **Who gets the money** | The top US federal recipients on your goal in the last 12 months, and who's new or rising. For example, Fusion: General Atomics $109.3M, up from $33.2M the year before | `goal_money.recipients` (rank, prior_rank, amount, prior), 30 goals, updated weekly | Recipients aren't shown anywhere on the site today. It changes each quarter, and it answers "who's actually being paid to do this?" | $0 |
| **Who leads the research** | The top institutions publishing on your goal in the last 3 years. For example, Moon base: Chinese Academy of Sciences 610 papers, NASA 466 | `goal_intel.institutions`, 29 goals | Countries are on the goal page, but institutions aren't. It answers "who are the labs to watch?", and it moves as papers accrue | $0 |
| *Add to Trials to watch* | One line: how many of the goal's trials are industry-sponsored. For example, 25 of 208 on Early cancer detection | `trial_pipeline.sponsor_class` | A real signal of commercial interest, at no cost. A line, not a widget | $0 |
