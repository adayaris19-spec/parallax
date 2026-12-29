# Your Parallax (Plus): build spec (Dec 29 2026)

This is what the owner locked (Dec 29, via the Manager): **Plus = "Your Parallax", $15/month.** It's Parallax personalised to your goals, with three tabs: **Your feed · Crossovers · Calendar**. Its line is "Stay informed on the future you care about."

This file says what's built, what's left and in what order. **Design (session_011LtQFHT2di6LrwPCuVQhnX) owns the look; this file owns data and logic. Nothing here is deployed by this chat.**

## 0. Where things stand (Dec 29, 00:30 UTC+1)

| Piece | State |
|---|---|
| Your Parallax page `#/you` (milestones, your goals, watching, giving) | Live (#214) |
| Feed tabs Newest, Popular, Following; "Since you were last here" | Live |
| Crossovers, Calendar (goal filter, waiting list, Alert me, Resolved, launches and arrivals), alert cards | Live (#235, #239), px-v155 |
| `missions` fix (Luna 26 under Mars; year-only dates) | **PR #240, open**: deploy `missions`, then merge |
| Cost cards labelled sourced or not (Plus and goal page) | **PR #237, open**: needed before "Cheapest next step" |
| Official news feeds and real paper dates | **`claude/news-feeds`** (another chat): news items go through pulse and the claim check and come out as ordinary **posts** that name the organisation. `papers.published_on` holds real dates |
| Pricing PR | #238, draft and parked (Plus stays $15) |

**What "all verified news" means in data:** it's `posts`. A news item is never shown raw; only the posts that passed the claim check appear (rows in `news_items` with `outcome = 'not used'` never show). So Your feed needs no new content table, only the right filter.

## 1. Feed personalisation over the widened sources

**The Plus tabs:** `TTABS` becomes `[['feed', 'Your feed'], ['crossovers', 'Crossovers'], ['calendar', 'Calendar']]`. Today's Overview (weekly brief, key figures) loses its tab. See open decision 1.

**What Your feed shows:** posts where `goal_id ∈ picks.goals` or `goal_id/node_key ∈ watched problems` (from DATA.md: picks = follows plus `px_watch` `n:` keys), newest first. Each card has:
- the reason line from DATA.md §3 ("Problem you watch · …", "Your goal · …");
- **who says it** (the post's first source):
  - a paper: "Paper · Nature Communications";
  - a news-sourced post: "From NASA" (`news_feeds.name`, `kind`);
- the real date, from `papers.published_on` for papers.

**What's left:**
1. **Posts need their source kind:** pulse should write `sources[i].kind` ('paper' or 'news') and `sources[i].org` on news-sourced posts. That's one line in the news-feeds branch; coordinate with that chat.
2. **The tab:**
   - It reuses the existing feed card renderer, filtered by picks, at 30 posts per page.
   - The "Since you were last here" strip stays on top.
   - Empty state: "Follow a goal to make this your feed."
3. **Free vs Plus:** see open decision 2.

**Size:** S–M. It's index.html only, once the news posts exist.

## 2. The widget layer (drag-and-drop, like phone widgets)

**Where it lives:** at the top of Your feed, a strip of widgets in a grid of 1×1 and 2×1 tiles. You can drag to reorder, long-press to remove, and add one from a gallery. Each widget is tied to one goal, or to "all my goals" where that makes sense.

**Storage (new, small):**
```sql
create table widget_layouts (
  user_id uuid primary key references auth.users(id) on delete cascade,
  layout jsonb not null default '[]',
  updated_at timestamptz not null default now()
);
-- layout: [{ "w": "goal_posts", "goal": "fusion", "size": "1x1" }, ...]
alter table widget_layouts enable row level security;
create policy own_row on widget_layouts for all using (auth.uid() = user_id) with check (auth.uid() = user_id);
```
- **On a device or signed out:** the layout lives in `localStorage['px.widgets']` and merges into the table on sign-in, the same way follows do.
- **Default layout:** a member with no layout gets Overnight, plus Goal posts and Next due for their first followed goal.

**The kept widgets and their data** ("Client" means the page reads it with the public key; "Terminal" means it comes from Plus's terminal answer):

| Widget | Shows | Data | Read via | Size |
|---|---|---|---|---|
| **Goal posts** | Swipe one goal's posts, newest first, up to 10 | `posts` by goal_id | Client (`rest('posts?goal_id=…')`, already used) | S |
| **Next due** | The next dated item on your picks, as "in N days" | `t.catalysts` (trials, promises, launches, arrivals) filtered by picks | Terminal (Plus) | XS |
| **Cheapest next step** | The lowest **sourced** next-step cost on the goal; later the $1M–$1B slider | `node_costs` (sourced only) | Client (public; returns `sourced`) | S, after #237 |
| **Money moving** | New $1M+ grants and NASA/DOE contracts on your goals | `t.awards` filtered by picks (`grant_awards` is private) | Terminal | XS |
| **Promise check + record** | The latest verdict, with kept / partly / broken / open counts underneath | `promises` (public), `t.catalysts_resolved` | Client and terminal | S |
| **New idea** | The newest open idea on the goal | `ideas?status=eq.open` | Client (already used) | XS |
| **Challenge** | An open challenge on the goal | `challenges` | Client (already used) | XS |
| **Overnight** | One line: new posts, status changes and new awards on your picks since your last visit, or "Quiet since yesterday" | `posts` since `px.lastFeed`, `goal_snapshots` daily diff, `t.awards` first_seen | Client and terminal | S |
| **Live** (where a feed exists) | The goal's best free live feed (LIVE.md): a photo, a number or a short list | New `live` function and `goal_live` cache | Client (public cache) | M |

**The Live widget's back end:**
- **`live` function** (no AI), hourly. It fetches each goal's feed from LIVE.md, server-side, which avoids CORS and keeps OpenAQ's free key off the page. It writes `goal_live(goal_id, kind, payload jsonb, source, fetched_at)`.
- **Feeds:** Mars raw images, the NOAA Coral Reef Watch map, NOAA Mauna Loa CO2, USGS, UK Carbon Intensity (nuclear share), WHO DON titles, ClinicalTrials.gov new-trial counts, and booster landings from LL2.
- **Two exceptions:**
  - The goals marked Weak or None in LIVE.md get no Live widget offered.
  - Clean air ("your city") needs the member's city, so the widget asks for it once and stores it in the layout entry. The `live` function then serves the station nearest to that city on request: a GET with lat/lon, cached for an hour.
- **Cost:** $0, using free feeds; one OpenAQ free key, which the owner adds in the dashboard.

**The gallery:** only widgets with data for your picks. A widget whose goal has no data hides itself; it's never an empty card.

**Free vs Plus:** free gets the layer with the default layout for its first followed goal, and can't add widgets. Plus gets the full gallery and any number of widgets.

## 3. Alerts

**Built:**
- `push` sends:
  - followed-goal posts (advance, setback, solved, bottleneck, promise);
  - watched problems (`n:`) and watched promise verdicts (`pr:`);
  - waiting-list dates (`tr:`, `dt:`);
  - Plus watchlist extras (catalysts, ripples, opportunities);
  - resolved calls.
- **Caps:** 3 a day (6 for Plus), each item sent once.
- **Offers:** "Turn on alerts" cards on `#/you` and Calendar, and after Follow and Watch.

**News-sourced posts** are ordinary posts, so **they alert automatically** for followed goals once news-feeds ships. There's nothing to build there, but watch the cap: more news means the daily cap fills sooner. The ordering already puts solved first, then advance.

**Left:**
1. **Alert settings in Your feed:**
   - per goal: "Alert me: big moves only / everything / off";
   - quiet hours, 22:00–07:00 UTC+1 by default.
   - It's stored in `push_subscriptions` (add `prefs jsonb`) and read by `push`. Size S–M.
2. **"Big moves only" means:** solved, a status change, a promise verdict, or a waiting-list date. Ordinary advances don't count.
3. **Email fallback:** a "Resolved this week" line in the existing weekly email, for members without push. Size S, in the digest code.

## Build order (smallest and safest first)

1. **Prerequisites:** deploy and merge #240 (`missions`) and #237 (sourced cost labels), and ship news-feeds, with posts carrying `sources[].kind` and `org`.
2. **Your feed tab:** the TTABS change, the picks filter, reason lines and source chips (S–M).
3. **The widget shell:** the grid, drag, add and remove, the gallery, `px.widgets` plus `widget_layouts` (new table), and the default layout (M).
4. **The client-only widgets:** Goal posts, New idea, Challenge, Promise check + record (S).
5. **The terminal widgets:** Next due, Money moving, Overnight, Cheapest next step (S).
6. **Live:** the `live` function, the `goal_live` table, the widget, and the OpenAQ key from the owner (M).
7. **Alert settings** (per goal, big moves only, quiet hours), then the email "Resolved" line (S–M).

Every step is a separate PR with its own px number from the Manager. The schema files (`widget_layouts`, `goal_live`, `push_subscriptions.prefs`) need the owner's OK before they're run.

## Open decisions for the owner

1. **Overview's content** (weekly brief, key figures) once the Plus tabs are Your feed · Crossovers · Calendar. Options: (a) drop it; (b) make the brief a widget; (c) put a "This week" card at the top of Your feed. I suggest (b), because it fits the widget idea.
2. **"Far more than free shows."** Posts are public today, so free and Plus see the same verified news; Plus only organises it. For Plus to show more, either:
   - free's general feed shows a selection (for example the top post per goal per day, with the rest under "More with Plus"); or
   - news-sourced posts appear in the free feed after a delay of, say, 24 hours.

   This is a product call, and the code is small either way.
3. **Live widget for clean air:** OpenAQ needs a free API key, added in the Supabase dashboard by the owner.

**Running cost of everything above:** about $0 a month. There's no new AI: news and claim-check costs sit with the news-feeds work, and alerts, widgets and Live are computed or come from free feeds.
