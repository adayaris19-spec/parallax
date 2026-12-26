# Plus: calm overview and a fresh calendar (Dec 26 2026)

This work is on branch `claude/plus-tidy`, built from `main` at px-v86; the cache is now px-v87. It is not merged.

## Why the calendar showed November

Trial readout dates come from `node_evidence.extra.upcoming`, which the evidence job saves when it runs. The `terminal` function sorted these dates but never dropped the ones that had passed since, so a November 2026 readout still led the calendar in late December. The one-day `terminal_cache` was not the cause: the copy is rebuilt every 5 minutes once a visitor comes by. Promise dates are years and were fine. The weekly brief's label ("week of 21 December") is current.

## Fix

- **Page (`index.html`):** when the data arrives, the calendar keeps only items due from this month on (UTC+1). Items whose date has passed move to a collapsed "Recently due" list. It shows each one honestly: a trial as "No result in Parallax yet: see the trial record", with its link, and a promise as "Waiting to be judged". The "Next up" summary line is rebuilt from the upcoming items. This works on today's data without any back-end change.
- **`setup/functions/terminal/index.ts`:** the same filter on the server, plus a `catalysts_recent` list for subscribers and in the preview. With this, the totals ("63 catalysts") and the server's summary lines leave out dates that have passed. This change needs a deploy through the Management API, which waits for the owner's OK. Until then, the visitor preview's "The next 2 of 63" still counts a few past items.

## Overview

One layout for visitors and subscribers. It replaces the subscriber "front page", which showed the full brief, the wire and all 27 goals at once:
1. **This week in 30 seconds:** four lines at most: the brief's headline, advances and setbacks, ripples, and the next item due.
2. **The key figures,** which count up.
3. **Four cards,** each with one figure and one line:
   - The weekly brief, with "Read the brief" opening it in place.
   - Crossovers, with "See all crossovers".
   - The calendar, with "See the calendar".
   - The goal index, with "Show the index" opening it in place.

The content is the same as before; only the presentation changed.

## Screenshots

- `overview-phone.png` and `overview-desktop.png`.
- `calendar-phone.png` and `calendar-desktop.png`.

Each shows the before and after side by side. The "subscriber" columns replay the real visitor data with access set to full, so their counts (for example 4 catalysts, 1 brief item) are mock values; a real subscriber sees their full data in the same layout.
