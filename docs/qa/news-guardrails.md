# Guardrails for official news feeds (agency, lab and company feeds, plus real paper dates)

QA, Dec 29 2026 (UTC+1). These apply to every item that comes from the new feeds before it reaches the feed. The accuracy rule still holds: no invented numbers, and every public claim traces to a source.

## 1. Wording: who says it

A press release is a primary source for **what an organisation says**, not for whether it is true.

- **Attribute every claim from a release or company feed.** Headline and body say who: "NASA says…", "Helion announced…", "The FDA approved…". The agency or regulator is the actor for its own decisions; a company is only ever the speaker for its own results.
- **A company's result is never stated as fact on its word alone.** "Achieves", "proves", "breakthrough" and "solves" are not used unless a paper, regulator or agency reports the same result. Otherwise: "X says it…".
- **Numbers are the organisation's numbers.** They must appear in the source text as given (same value and unit), attributed: "the company says the test ran for 100 seconds". No derived numbers (no percentages, years or totals we work out ourselves).
- **Superlatives** ("first", "record", "largest", "only") only as an attributed quote, and the 12-month rule applies: a "first/never/no one has" claim needs a source from the last 12 months (pulse claim check, #236).
- **Future tense is a promise, not news.** "Will launch in 2027", "plans to", "aims to" go to the promises table with their date and source, not into an advance.
- No marketing language, even in quotes used as headlines ("game-changing", "revolutionary").

## 2. Kinds: advance vs announcement

| Kind | What it is | Evidence needed |
|---|---|---|
| advance | A completed, checkable result: a test that ran, a launch that happened, a regulator's approval, a published result | A paper, an agency or lab report of its own completed work, or a regulator's decision. A company's claim of a completed result counts only when a second, independent source (regulator, agency, paper, or a reputable outlet that saw it) confirms it |
| setback | A delay, cancellation, failed test or rejection, officially reported | The organisation's own statement or the regulator's decision, attributed |
| milestone (added Dec 29) | A concrete step that has happened on the goal's path without solving a problem: hardware built, tested or moved to the pad; a launch, landing or test fire; reactor criticality; a licence or approval; a trial started or finished | An agency, lab, regulator or paper source. From a company or press office alone it is an announcement. It goes on the closest problem but never changes its status or evidence, and never counts as progress |
| promise | A dated commitment ("by 2027") | Goes to promises, with the quote, the date said and the source |
| announcement (new) | Funding, contracts, partnerships, hires, plans without a date, unconfirmed company results | Shown as "Announced" and attributed; never counted as progress, never moves a problem's status, never feeds "moves" counts or the problem map |

When in doubt, it is an announcement.

## 3. Dedupe

- **Keys:** a paper by its DOI (or OpenAlex id). A feed item by its normalised URL: lower-case host, no tracking parameters (utm_*, fbclid…), no trailing slash, no AMP variant.
- **Same event, many sources = one post.** The same goal, the same problem (node), within 14 days, naming the same organisation and the same thing (same mission, device, trial id or number) is one event. Attach the new source to the existing post instead of making a new one.
- **Source of truth, in order:** paper > regulator or agency > lab > company > press. Claims come from the best source attached; a release is kept for quotes.
- **A paper and its press release are one post.** A preprint that is later published updates the existing post (new date, journal), not a new post.
- **Re-announcements** (the same milestone restated in a later release, a recap or a "year in review") make no new post.
- **Retired goals:** items for a retired goal are dropped (see the Dec 28 Crossovers bug).

## 4. Dates

- A post's date is **the event's date** (paper publication date, or the date the release says the thing happened). When Parallax found it is a separate field and is what "new" means.
- An item published more than 90 days before Parallax found it is labelled "Published <date>" and is not shown at the top as news.
- Preprint vs published is always stated.

## 5. Checks before saving

- Run the existing claim check on every feed item, with the **full release text** (not a summary) and the publisher in the source header, so attribution and numbers are checked against the actual words.
- Keep a source type on every source: paper, regulator, agency, lab, company or press. The UI can then show "Company announcement" honestly.

## 6. Spot check after the first day

QA samples **20 new items** from the first day's run:

- at least 8 from company feeds, 6 from agency or lab feeds and 6 papers with new dates;
- plus every item with a superlative or a number in the headline.

For each item, QA checks against the source:

1. attribution is right ("X says" wherever needed);
2. every number and date matches the source;
3. the kind is right (advance, setback, promise, announcement);
4. it does not duplicate an existing post;
5. the date is the event date;
6. the link works and points at the primary source.

**Pass:** 0 unattributed company claims, 0 wrong numbers or dates, at most 1 wrong kind and at most 1 duplicate in 20. **Fail:** the feeds are paused (one switch) and fixed before day 2, then sampled again. After that, 10 items a week.
