# Proposal: store Launch Library 2 launch history (Dec 29)

Status: **proposal only.** Nothing here is built. The Manager takes it to the owner.

## Why
Design's locked Your Parallax mock has three cards that can't go live, because we don't store the data they need:
- **Starship cadence** (`ss`, the Starship 3D chart): every Starship flight, with its date, result and the gap since the previous flight.
- **Booster** (`b97`): each Falcon 9 booster's flights, its first and last launch, and its status, to rank how often active boosters fly.
- **Launch calls** (`c17`, `c494`, and the result card `rev`): "Will it fly before X?", resolved from the launch record.

Today we only keep upcoming dates in `goal_dates`, written by the `missions` function. Past flights and booster records aren't kept, so every number on these cards would have to be typed by hand, which the accuracy rule forbids.

## The source
- [Launch Library 2](https://thespacedevs.com/llapi) by The Space Devs. Its page says: "The whole database is open to everyone, for free. … You can make 15 requests an hour without a key."
- Checked from here on Dec 29 (`/2.3.0/api-throttle/`): `your_request_limit` 15, `limit_frequency_secs` 3600.
- `/2.3.0/launches/previous/?search=Starship` returned 25 records. Design counts 16 Starship test flights, so the job must filter to Starship vehicle launches; the search alone catches more.
- `/2.3.0/launchers/?launcher_config__family__name=Falcon&flight_proven=true` returned 150 boosters, each with `flights`, `first_launch_date`, `last_launch_date`, `status`, `successful_landings`, `attempted_landings` and `fastest_turnaround`.
- **For the owner to confirm:** that the free tier's terms allow use in a paid product (Plus). The page says the data is open to everyone, but I found no commercial-use clause.
- Every card that uses this data already credits it: "Source: Launch Library 2 ↗".

## What we'd store (two tables, additive)
- `launch_history`, one row per past launch on the families we follow (Starship, Falcon 9 and Falcon Heavy to start):
  - `ll2_id` (the primary key), `name`, `net` (timestamptz), `status` (LL2's abbreviation: Success, Failure, Partial Failure)
  - `family`, `config`, `mission`, `launcher_serials` (text[]), `url`, `fetched_at`
- `launchers`, one row per booster:
  - `serial` (the primary key), `ll2_id`, `family`, `status`
  - `flights`, `first_launch_date`, `last_launch_date`, `successful_landings`, `attempted_landings`, `fastest_turnaround`, `fetched_at`
- Both public read, like `goal_dates`. Writes come only from the job.

## The job
- A daily cron run through `missions` (or a new `launches` function). It writes no AI text, so it costs **$0 from the AI budget**.
- Requests a day, well under 15 an hour:
  - 1 for new launches since the latest `net` we hold
  - 1 for Starship launches
  - 2 pages of Falcon boosters at 100 a page
- The first backfill takes about 5–10 requests, which fits in one hour.

## What it unlocks
- `ss`: the gap between the last two flights (hero), arcs per gap, the result per flight, and "Next: {month}" from `goal_dates`.
- `b97`: flights and months in service for the next booster flying, plus the scatter of active boosters with 5+ flights. "Flies most often" shows only when that booster ranks first.
- Launch calls: these would become rows in `prediction_questions` (kind `launch`) with a stored `source_url` (the LL2 launch page) and a `resolution_rule`, such as "Yes if LL2 lists the launch as flown (status Success or Partial Failure, or Failure after liftoff) before {deadline}, UTC+1." The `resolve` function would read `launch_history`. That rule follows the Make your call rule that every question has a stored source and resolution rule.

## Not included
- **The rocket → problem link.** The mock's line "Linked to your @Mars problem 'Cut launch costs…'" was hand-picked. Either we drop that line, or the owner approves a small `node_launchers` table (goal, node_key, family), filled by hand and reviewed once. Design flagged this.
- A 07:00 push. The Manager has parked it as a later idea.

## Effort if approved
- Schema plus the job: about half a day.
- Then the three card builders, with Design's code from mock version 1798569014-d011: about a day.
- QA checks each card's numbers against LL2.
