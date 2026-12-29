# Official news feeds and real paper dates

Built Dec 29 2026 (owner's go, via the Manager). Goal: slow goals get real, verified news more often than papers alone give them.

The feed list, measured: [FEEDS.md](FEEDS.md).

## How it works

1. **`news` function, hourly.** It reads every active feed in `news_feeds` (55 feeds: agencies, labs, health bodies, companies, university press offices).
   - It reads as a named bot (`ParallaxFeeds/1.0`), obeys robots.txt, and sends conditional requests (ETag / Last-Modified), so an unchanged feed costs one small request.
   - It keeps items from the last 10 days that match a goal:
     - A feed about one goal: every item is a candidate.
     - A feed about several goals or many subjects: the goal's words must be in the headline, or one of the goal's validated phrases in the headline or summary. Each goal has a reviewed word list in `NEWS_WORDS`. A new goal without a list uses the distinctive words of its name.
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
3. **The same claim check, plus two code checks.** The checker reads the news page's text and is told the source is the organisation's own release.
   - After the check, a post sourced only from news must name the organisation and say it says so; otherwise it is dropped.
   - Any post with a news source that talks about the future ("will", "plans to") is dropped.
   - News can't make a problem "solved": that still needs two independent research sources.
4. **Outcomes.** Each item is marked `sent_at` when a check reads it, then `outcome` = `posted` or `not used`.

## Real paper dates

- **`papers.published_on`:** when a paper really first appeared. Sources, in order: Crossref "created" (when the DOI was registered), arXiv "published" (version 1), PubMed's Entrez date. `date_source` records which one, or `none`.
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
| **Total** | **expected under $0.10; worst case about $0.25** |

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
- **Weekly goals wait longer.** A goal checked weekly (no followers, visits or priority area) reads its news at its next check, up to a week later.
