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

## Visitors see a teaser, not the delivery (Dec 26 2026)

The owner: visitors should see what Plus holds, not the real content.

- **Server (`setup/functions/terminal/index.ts`):** non-Plus users no longer receive the plain-language findings (`answers`), the feed tape, or the sample items. Those samples were brief summaries and moves, trial titles, keystones, ripples, index rows, grant and organisation names, and opportunity examples. They now get only:
  - the section counts and the brief's headline;
  - when the next two calendar items are due and for which goal, without what they are;
  - the goal web's shape (which goals link, and how strongly);
  - the trial pipeline counts.

  The full data therefore can't be read from the network either. Like the calendar fix, this needs a deploy (Management API) after the owner's OK.
- **Page:** the visitor overview is now "What's inside Plus": the public key figures, then four locked cards (the weekly brief, Crossovers, Calendar and the goal index). Each card has its real count and one line, with blurred placeholder rows and "Included with Plus", followed by the existing $15/month offer. The Calendar tab shows "A Phase 2–3 trial readout · details with Plus" in place of titles. Subscribers see the calm overview described above.
- **Screenshots:** `teaser-phone.png` and `teaser-desktop.png` compare the visitor view before, the visitor view after, and the Plus view. The visitor view is rendered from the real response, trimmed exactly as the new server code trims it.

## Pricing: $12/month, $96/year, founding $60/year (Dec 28 2026)

Owner's prices, via the Manager. Branch `claude/plus-pricing`, cache px-v154. Not merged or deployed: billing and terminal deploys wait for the owner's OK.

- **What checkout really charges:** `billing` sells one plan through `terminalPrice()`, reading `TERMINAL_PRICE_CENTS` and `TERMINAL_YEAR_PRICE_CENTS`. `PLUS_*` is the old Plus-only plan and isn't sold. No price or trial secret is set in Supabase, so the code defaults apply: today $15/month and $150/year.
- **New defaults** (in code, no secret needed): `TERMINAL_PRICE_CENTS` 1200 and `TERMINAL_YEAR_PRICE_CENTS` 9600. `PLUS_YEAR_PRICE_CENTS` is also 9600, for consistency. Stripe prices are found by lookup key. When the amount changes, a new price takes the key and existing subscriptions keep theirs (`currentPrice()`), so existing subscribers keep their price.
- **Founding:** checkout plan `founding` while `foundingLeft() > 0`.
  - The count is `FOUNDING_SEATS` (200) minus paying members now (`subscriptions` with status `active` and a Stripe subscription; complimentary accounts don't count).
  - Founding uses an inline Stripe `price_data` of $60/year on the same product, and `subscription_data.metadata.founding = "true"`. The subscription holds that price on every renewal.
  - Once the places are taken, checkout answers "The founding places are taken" and the yearly price is $96.
- **Page:** the Plus offer adds "Founding member: N of 200 left" with a button, using the terminal's `founding_left`. "Two months free" became a computed figure: four months free. Terms now give the new prices, the founding rule, and "If you subscribed earlier at a different price, you keep the price you signed up at."
- **Trial:** `PRO_TRIAL_DAYS` isn't set, so it's 0 (off). Unchanged.
- **Shot:** `pricing-390.png` (the price block at 390 px; mock terminal answer with today's real count, 1 paying member, so 199 left).
