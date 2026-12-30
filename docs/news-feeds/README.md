# Official news feeds and real paper dates

Built Dec 29 2026 (owner's go, via the Manager). Goal: slow goals get real, verified news more often than papers alone give them.

The feed list, measured: [FEEDS.md](FEEDS.md).

## How it works

1. **`news` function, hourly.** It reads every active feed in `news_feeds` (55 feeds: agencies, labs, health bodies, companies, university press offices).
   - It reads as a named bot (`ParallaxFeeds/1.0`), obeys robots.txt, and sends conditional requests (ETag / Last-Modified), so an unchanged feed costs one small request. A feed's ETag is kept only when the run took every item it matched, so an item held back by a cap is read again next hour. `{"force": true}` ignores them.
   - It keeps items that match a goal from the last 10 days, or 21 days for agency, lab, regulator and health feeds, which publish less often. Every item needs the goal's words, even in a feed scoped to that goal (in the headline or summary there; in the headline elsewhere):
     - A feed about one goal: every item is a candidate.
     - A feed about several goals or many subjects: the goal's words must be in the headline, or one of the goal's validated phrases in the headline or summary. Each goal has a reviewed word list in `NEWS_WORDS`. A new goal without a list uses the distinctive words of its name.
   - It skips low-value items by headline: talks, interviews, pictures of the day, events, explainers, appointments, finance notices, media advisories, exhibits, question headlines. It ranks the rest: items reporting something done or decided first, then agency, lab and regulator feeds, then feeds about one goal, then newest. No feed gives more than 2 items a day.
   - It skips items that duplicate one we already have (same link, or same headline for that goal) or that a post already cites.
   - Caps: at most 20 new items a day in all, and 3 per goal.
   - For each kept item it saves the linked page's text, for the claim check.
2. **The goal's next pulse check reads them.**
   - Up to 6 unread items go next to the goal's new papers, in the same call (batch, half price), marked as statements by the organisation.
   - Rules for the writer:
     - Word a change from news as the organisation's statement ("NASA says …", "UKAEA announced …"), never as independent fact.
     - Keep qualifiers.
     - Plans, schedules, contracts, funding, partnerships, events and appointments are not progress; only things that happened are.
     - Never write about the future.
3. **QA's guardrails** ([docs/qa/news-guardrails.md](https://github.com/adayaris19-spec/parallax/blob/claude/qa-news-guardrails/docs/qa/news-guardrails.md), Dec 29), applied before anything is saved:
   - **Claim check:** the same check, given the release's full text (up to 6,000 characters) with the publisher in the source header. Its numbers must appear as given, with no worked-out numbers, and superlatives only as the organisation's claim. The 12-month rule for "first / never" still applies.
   - **Exact scope and nothing added (QA, after re-test 1):** the writer keeps what the release says was done: the object (qualification model, prototype, flight unit), the kind of test, the stage and the scale. It prefers the release's own words and adds no context, negations or conclusions.
     - The claim check goes clause by clause and lists every clause the sources don't state, including negations like "no decision has been made".
     - A post the check calls "ok" with any unsupported clause is dropped.
   - **Re-test 3 fixes (Manager, Dec 29):**
     - For news, both sentences come from the release. There is no "why it matters" line: the claim check drops its allowance when every source is an organisation's statement. Agreements are named as what they are ("sign an MoU to explore …").
     - The future-tense check reads only the headline and the first sentence, so a future background line can't drop a real past event. The writer leaves future background out anyway.
     - A company alone can give a milestone only for an observable event: a launch, landing, deployment, rollout or static fire. It must be worded as the company's statement, with no result words ("validated", "proved", "record") and no performance figures; otherwise it's an announcement.
   - **Re-test 4 fixes (QA, Dec 29):**
     - Qualifiers that change the meaning ("proposed", "planned", "up to", "separate", "pilot", "prototype", "preliminary", "non-binding") stay, in the headline too.
     - Distinct agreements, deals or actors are never merged.
     - For a company, trade body, nonprofit or press source, every sentence, the headline included, says who says it ("World Nuclear News reports …", or "it says" after the first naming); otherwise the post is dropped. Such a headline may use up to 16 words.
     - The clause check tests the headline as well as the body.
   - **Who says it:** posts use the organisation's full name or one of its defined names (`news_feeds.aliases`, e.g. "FIA", "F4E", "NASA"), never a single word of its name such as "Fusion".
     - Whenever a company, trade body, nonprofit or press office is among the sources, even next to a paper, its name must be within a few words of "says", "said", "announced", "reported" or "confirmed", or follow "according to".
     - An agency, lab or regulator on its own must be named, and may be the actor ("The FDA approved").
   - **Kinds:**
     - A company's claim of a result with no paper, agency, lab or regulator behind it becomes an **announcement**. A preprint doesn't count here, because it is often the company's own paper. Announcements are shown as "Announced", never move a problem's status, never join its evidence, and never count as progress.
     - "Achieves", "proves" and "solves" on an organisation's word alone are dropped.
     - Marketing words ("breakthrough", "game-changing", "revolutionary", "historic", "unprecedented") are dropped.
   - **Future tense is a promise:**
     - A dated commitment goes to `promises` with the release's exact words: the quote must be word for word in the release, and the year must be in the quote.
     - Any other future tense in a news post is dropped.
   - **News can't make a problem "solved":** that still needs two independent research sources.
   - **Dedupe:**
     - Links are normalised (lower-case host, no `utm_*` / `fbclid`, no AMP, no trailing slash).
     - Recaps, "year in review" and round-ups are skipped.
     - The same problem and organisation within 14 days is one event only if the two also share the link, a number, or two distinctive words ("Artemis III"; one shared "Artemis" is a different event). Then the new source is added to the existing post.
     - Retired goals are never matched.
   - **Source type on every source:** paper, preprint, regulator, agency, lab, company or press. The app shows "company statement", "press release" or "preprint, not yet peer reviewed" next to the source.
   - **Dates:** posts from news carry `meta.event_date` (the newest source's date) and `meta.found_at` (when Parallax found it).
   - **The bar for news (after the Dec 29 dry run, which made 0 posts from 8 items):** news rarely solves a problem, so a concrete step that has happened gets a new kind, **milestone**, shown as "Milestone". Examples: hardware built, tested or moved to the pad; a launch, landing or test fire; a reactor reaching criticality; a licence or approval; a trial started.
     - A milestone sits on the closest problem and never changes its status or evidence.
     - From a company alone, it becomes an announcement.
     - Specific funding, contracts, sites and plans for the goal are announcements; generic ones are skipped.
4. **Publishing (Manager, Dec 29).** A news change that passes every check isn't posted at once. It's held on its news item (`held`: the post, any problem update, its kind, and the day it stops being news: 21 days after the event for agency, lab and regulator sources, 10 for the rest).
   - Each pulse run posts the best held changes across all goals, within the daily cap of 2 news posts.
   - Order: milestones, setbacks and advances first; then the one closest to its window's end; then the oldest held.
   - At most 1 announcement a day, and only from 18:00 UTC, so it can't take a slot a later milestone needs.
   - Held changes past their window are marked `expired`.
   - A news link already cited by a post on any goal in the last 14 days isn't posted again: one story, one post, even when it was kept for two goals.
   - Before posting, a held change is checked against the goal's posts from the last 14 days. On the same event (same problem, and the same link; or the same publisher with a shared number or two distinctive words; or another publisher naming the same thing with another shared word, like DOE's and World Nuclear News's MARVEL reports), its source joins the existing post instead.
   - `{"action":"news_queue"}` on pulse shows what would post now, without posting.
   - Outcomes: `used` (a source of a posted, held or promised change), `not used`, `held`, `posted`, `expired`.
5. **One switch** pauses the feeds and their use in pulse: `update news_settings set paused = true;` (and `false` to resume). Paper dating goes on.
6. **Pictures.** A feed item's own picture (`media:content`, `media:thumbnail` or an image enclosure) is kept in `news_items.image_url`. It goes on the post's source as `image: {url, credit, license, source_url}`, the form the photo step (#241) uses with no AI, only when the feed's picture licence is clear (`news_feeds.image_license`: NASA's own sites and ESO for now) and the picture is on the publisher's own site. Other feeds' pictures go to the normal photo search.

## Real paper dates

- **`papers.published_on`:** when a paper first became public. `date_source` says which date was used, or `none`; `date_precision` (`day` / `month` / `year`) says how exact it is, so a month-only date isn't read as day-precise.
  - Rule: the earliest day-precise publication date (Epub, online, print, issue). Failing that, a month- or year-only publication date (a journal issue reads as the 1st), but only if it's earlier than the record dates (PubMed's Entrez date, the DOI's registration). Otherwise the earliest record date.
  - Re-deposits (QA, Dec 29): if a DOI was registered more than 12 months before the chosen publication date, the registration date (`crossref-created`) is used, so a re-deposited old paper can't look new.
  - A publication date after today (a future journal issue, e.g. published-print 2026-12-31) is ignored; the next earliest date or the DOI's registration is used.
  - Crossref: published-online, published-print, published, issued or created (`crossref-published` / `crossref-created`).
  - arXiv: version 1 (`arxiv`).
  - PubMed: the Epub date, the publication date or the Entrez date (`pubmed-epub` / `pubmed-print` / `pubmed-entrez`). The Entrez date alone can be months late: pmid 43234539 has Epub 2026 Apr 29 and Entrez 2026 Dec 23 (fixed Dec 29).
  - Filled by `news` with `{"action":"dates"}`, about 2,000 papers a run, newest years first, for papers from 2025 on.
  - Run on a 10-minute cron until done, then hourly, which picks up new papers as the library adds them.
- **Pulse, for every check:** looks up its new papers' Crossref dates in one request.
  - It drops papers registered more than 45 days before the last check. A journal issue dated a year ahead made such papers pass "published since the last check" every day.
  - It puts each paper's real date on the post's source (`date`).

## Cost

From `ai_usage`, Dec 22–29: a claim check costs $0.0050 on average (about 1,300 input tokens). A news page is longer, so expect about $0.007–0.01 per check.

| Part | Per day |
|---|---|
| Reading feeds, page texts, paper dates | $0 (free APIs, no AI) |
| News in the pulse check: about 600 input tokens an item at batch price ($2/M) | at most 20 items, about $0.024 |
| Claim checks: only for changes the writer proposes (at most 3 a check) | expected well under 20; at most 20 × $0.01 = $0.20 |
| **Total before posting** | **expected under $0.10; worst case about $0.25** |
| After posting, per post (Manager, Dec 29): photo about $0.04 (none when the item has its own picture) and a plain-words rewrite about $0.04–0.08 | about $0.10 a post |

The dry run reports would-be posts per goal × $0.10 on top.

**Cap on posts (Finance, Dec 29):** at most 2 posts from news a day until the budget refresh on Jan 8 2027, then 5 a day (about $0.25 a day in all now; $0.50–0.75 a day, about $15–22 a month, after). The `NEWS_POSTS_DAILY_CAP` secret overrides it. A change held back by the cap leaves its item unread, so a later check can post it.

The cap (`NEWS_DAILY_CAP`, default 20) bounds the worst case. The dry run below measures the real rate before anything goes live.

## Deploy (Manager only, after the owner's go)

1. SQL: `setup/schema-news.sql`. It creates the tables, seeds 55 feeds, adds the paper-date columns and function. The crons are commented out. Undo: `setup/schema-news-undo.sql`.
2. Deploy the functions `news` (new, `verify_jwt` false like the others called by cron) and `pulse`.
3. Run `news` with `{"probe": true}` (saves nothing), then once with `{}`.
4. **Dry run:** call `pulse` with `{"slug": "<goal>", "dry": true}` for a few goals with news. This runs a full live check that saves nothing (logged in `ai_usage` as `pulse-dry`, about $0.05 a goal) and returns the posts it would make and what it dropped.
5. Only then turn on the two crons at the end of `schema-news.sql`.

## Known gaps

- **No feed found for:** ITER, Commonwealth Fusion, Helion, ESA's debris and exploration pages, ISRO, CNSA, Allen Institute, Janelia, NIH BRAIN, CEPI, USGS, Astroscale, ClearSpace, Neuralink. WHO's news feed stopped on Oct 10.
- **EurekAlert** refuses bots (403). Some company investor-relations feeds (Intuitive Machines, GRAIL, QuantumScape) also refused the named bot in testing. They stay in the list and are reported as errors in `news_feeds.last_status`.
- **Dates in the app:** a post whose event (`meta.event_date`) is 2 or more days before Parallax found it shows "Published 17 Dec"; others show how long ago it was found. Feeds still sort by when it was found.
- **Goals with unread news are checked at the normal 20-hour interval,** even ones otherwise checked weekly (no followers, visits or priority area), so their news doesn't wait a week.

## Follow-ups

- **Jan 6 2027: NRC and IAEA headline words.** On Dec 30 the US NRC feed had 167 items and IAEA 15 with none kept: their releases rarely say "small modular", "advanced reactor" or "fusion" in the headline. After a week of items, propose extra `NEWS_WORDS` for small-modular-reactors (and fusion for IAEA) with examples of the items they would have kept and any false matches, before changing the matcher.
- **Feed status:** AIMS and GBRMPA were deactivated on Dec 30 (403 to our named bot in 5 of 6 runs). General Fusion and TAE answered 403 on Dec 29 and recovered by Dec 30.
