# Plus is Your Parallax: data and logic layer (Dec 28 2026)

Approved by the owner on Dec 28: Your Parallax, plus two add-ons (Upstream, Your keystones). The design chat (`session_011LtQFHT2di6LrwPCuVQhnX`) makes the visuals; this file is the data and logic they sit on. **Nothing here is built yet.** Building starts after the design mockups are approved, in the build order at the end. The Manager coordinates the px numbers.

Review page: https://claude.ai/artifact/S1RT5E4HJHQwo8gTWamswo (source: `index.html` in this folder).

## 1. Picks: what "your goals" and "your problems" are

There's nothing new to set up. Picks are what people already do:

| Pick | Where it lives today | Notes |
|---|---|---|
| Goals | `follows` (the Set in `index.html`; `px.follow` on a device, the `follows` table when signed in) | The date comes from `follows.created_at`, or `px.followAt` on a device |
| Problems | `px_watch` in localStorage, keys `n:<goal_id>/<node_key>` | **Device only today.** Plus should sync them for signed-in members (see 7) |
| Promises | `px_watch`, keys `p:…` | Used only for "Watching", as today |

`picks = { goals: [...follows], problems: px_watch keys starting with n: }`

## 2. Plus or free

- **Plus:** the terminal response already says it: `t.access === 'full'`. Keep this as the only Plus check, so the gate stays where it is today.
- **Free taste, "1 pick":** `firstPick` is the followed goal with the earliest follow date (`follows.created_at`, else `px.followAt`, else the first in the Set). For free users, Home's "Your goals today" and the feed's "For you" use `[firstPick]` only, and end with "Get Plus to add all your goals".
- Follow and Watch stay free and unlimited. Nothing free today goes behind the gate.

## 3. Ordering rules

**Feed, "For you" tab.** Sort posts into buckets, newest first inside each:

| Bucket | Rule | Reason line on the card |
|---|---|---|
| 0 | `goal_id/node_key` is a watched problem | "Problem you watch · <problem title>" |
| 1 | `goal_id` is a picked goal | "Your goal · <goal name>" |
| 2 | Plus only: the goal is upstream of a pick (rule 5), top 3 | "Upstream of <goal name>" |
| 3 | Everything else | none |

**Stories row and player.** Extend `orderStories`. Today's rank is: followed unseen 0, other unseen 1, seen 2. The new rank:

| Rank | Stories |
|---|---|
| 0 | Followed goals, unseen |
| 1 | Plus only: upstream goals (top 3 by rule 5), unseen |
| 2 | Other unseen |
| 3 | Seen |

Keep the existing "neighbours avoid the same scene" swap.

**Home, "Your goals today".** One row per picked goal:
- How close, as counts of the goal's problems: solved, moving (`in_progress`), blocked and barely started, drawn with the existing `statusBar()`, for example "0 of 26 solved". Not `goals.progress` as a percentage: the site retired "% of the way" because it counted moving problems as half done (agreed with Design · Polish v2, Dec 28).
- 30-day counts of `posts.kind` advance and setback.
- The latest post headline.

Then watched problems tagged Moved (a post on that node in 30 days) or "Quiet for 30 days". These are the same tags `#/you` already uses.

## 4. All goals ↔ My goals switches (Plus tabs)

- **Calendar:** today `termSel.cal` holds one goal slug or `''` for all, saved as `px.cal`.
  - Add the value `'mine'`, which filters the catalysts to `slug ∈ picks.goals`. The switch sets `''` or `'mine'`; single-goal chips stay.
  - If there are no picks, "My goals" shows "Follow a goal to use My goals".
- **Crossovers:** filter from what the terminal already sends to Plus (`t.crossovers.web.edges`, `t.crossovers.links` keyed `"a|b"`, `keystones`, `ripples`):
  - **My goals:** web edges and links where `a` or `b` is in `picks.goals`; keystones with any member slug in `picks.goals`; ripples whose `from.slug` or any `affects[].slug` is in `picks.goals`.
  - **Map:** picked goals at full strength, others dimmed. The switch is saved like `px.cal`, for example as `px.xo`.

Counts on Dec 28, live: 278 links in all. The terminal drops rejected links and links to retired goals; check with query Q1.

## 5. Upstream of your goals (add-on 1)

For each picked goal G:

```
candidates = web.edges where (a == G or b == G) and other ∉ picks.goals
score      = edge.n (shared links)
tiebreak   = ripples in 30 days from `other` that reach G, then goal name
show       = top 5, each with the best `why` from links[a|b] (most shared_papers, why not null)
```

- **"Moved upstream this month":** `ripples` where `from.slug ∉ picks.goals` and some `affects[].slug ∈ picks.goals`.
- **Feed:** these posts get bucket 2 and the reason "Upstream of G".
- **Example (Moon base, Dec 28):** Reusable rockets 28, Mars 19, Planetary defense 12, Life beyond Earth 11, Clean orbits 9. 0 upstream moves; 32 posts rippled between other goals.
- **Example (Moon base + Mars + Fusion, the design mockups):** 167 of 278 links touch the picks. Upstream across all three: Reusable rockets 50, Life beyond Earth 46, Planetary defense 23, Clean orbits 13. When there are several picks, sum the links into any pick.

## 6. Your keystones (add-on 2)

Problems that sit on 2 or more picked goals:

```
for each keystone k in t.crossovers.keystones:
  mine = distinct slugs of k.members that are in picks.goals
  keep if mine.length >= 2
rank by mine.length desc, then k.links.length, then k.moves30, then papers
card:
  - title (k.title)
  - "N of your goals + M more", where M = the other goals in k
  - members (goal · problem)
  - the best `why`
  - cost
```

- **Cost:** `fixes["<slug>/<key>"].cost` for the hub problem, shown **only when the cost card is sourced** (see the accuracy note below). Otherwise: "cost card not yet sourced".
- **Support:** a link only where Parallax has a verified organisation on that problem (existing `goal_orgs` and the donate flow). Otherwise none.
- **Empty state:** when your picks share no problem, show "Your goals don't share problems yet" and the top Upstream suggestion that would connect them.
- **Example (Moon base + Mars):**
  - 19 links between the two goals.
  - Space fission reactor: Moon base b3.2 and Mars b5.2, and it links to Small modular reactors b2.1 (HALEU fuel).
  - The Moon base cost card is sourced: next step $0.35–1.5B, to solve $2–5B.
  - The Mars b5.2 card is **not** sourced, so it's not shown.

### Accuracy note to raise now (also affects today's Plus Crossovers)

`setup/functions/terminal/index.ts` builds `fixes` from `node_costs` without the `sourced` column, so Plus shows unsourced cost cards today. For example, Mars b5.2 has `sourced = false`.

Fix: add `sourced` to the select, then either drop the unsourced cards or pass the flag so the page can label them. This needs a terminal deploy, so it waits for the owner's OK.

## 7. Storage changes (later, with the owner's OK)

- **Watched problems across devices:** today they're only in localStorage.
- **Option:** for signed-in members, store them in the existing `watchlists.rules` JSON, for example `rules.problems: ["12/b2.1", …]`. That needs no new table. Read and merge them on sign-in, the same way follows are merged.
- It's a write path to the database, so it waits for the owner's OK. Steps 1–5 don't need it.

## 8. Cost

- **AI:** none. Everything is filtering and sorting of data the client or terminal already has. About $0 per member a month.
- **Server:** the terminal response grows a little: `sourced` on fixes. No new service.

## 9. Build order (unchanged; sizes are mine)

| Step | Change | Size |
|---|---|---|
| 1 | Calendar `'mine'` switch | XS |
| 2 | Crossovers My goals switch, with the map dimming | S |
| 3 | `orderStories` with the new ranks; ships the rule-5 upstream function that steps 4 and 6 reuse | XS |
| 4 | Feed "For you" tab, with buckets and reasons | S–M |
| 5 | Home "Your goals today" | S |
| 6 | `#/you` "Your picks", the free 1-pick taste, the Plus gate copy (never "for professionals"), Upstream and Your keystones | M |
| 7 | Separately, with the owner's OK: `sourced` in the terminal fixes; syncing watches for signed-in members | |

## 10. Read-only queries for real numbers (Management API)

The goals in these examples:

| ID | Goal |
|---|---|
| 1 | Mars |
| 2 | Moon base |
| 3 | Fusion |
| 12 | Malaria |

```sql
-- Q1 live crossovers, counted as the terminal does
with c as (select c.* from crossovers c join goals a on a.id=c.goal_a join goals b on b.id=c.goal_b
  where coalesce(c.source,'')<>'rejected' and a.retired_at is null and b.retired_at is null)
select count(*) all_links, count(*) filter (where goal_a in (2,3,12) or goal_b in (2,3,12)) my_links from c;

-- Q2 upstream of one goal (here Moon base, id 2)
with c as (...as Q1...), e as (select case when goal_a=2 then goal_b else goal_a end other, count(*) n from c where 2 in (goal_a,goal_b) group by 1)
select g.slug, e.n from e join goals g on g.id=e.other order by n desc limit 5;

-- Q3 cost cards, sourced only
select g.slug, c.node_key, c.next_step, c.next_low, c.next_high, c.solve_low, c.solve_high, c.sourced
from node_costs c join goals g on g.id=c.goal_id where c.sourced;

-- Q4 Calendar trial readouts, next 18 months, live goals
select count(*), count(*) filter (where e.goal_id in (2,3,12)) from node_evidence e join goals g on g.id=e.goal_id,
  jsonb_array_elements(e.extra->'upcoming') u where g.retired_at is null and u->>'date'>='2026-12' and u->>'date'<'2028-06';
```

## 11. Widget: Goal posts (owner, Dec 28)

- **Source:** `posts` where `goal_id` is in `picks.goals`, newest first, at most 10 per goal. The page already loads posts for the feed, so there's no new query.
- **Card:** a kind chip (advance, setback, solved, bottleneck or promise), `plain_headline || headline`, the date, and `sources[0].venue`. Tapping a card opens `#/p/<id>`.
- **Several goals:** one square per followed goal, in the order of the picks, or a goal switcher on one square. That's for the design chat to decide.
- **Quiet goals:** show the latest posts with their real dates. Never show an empty card. Every live goal has at least 1 post, but new goals have only a few, so the swipe has fewer cards.
- **Free and Plus:** free members get the square for their first followed goal; Plus members for every pick, as with the other widgets.
