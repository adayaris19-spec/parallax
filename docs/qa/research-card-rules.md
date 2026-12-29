# Accuracy rules for daily research cards (one per goal per day, from newly dated papers)

QA, Dec 29 2026 (UTC+1). These apply to every card before it is shown. The accuracy rule still holds: no invented numbers, and every claim traces to the paper.

## 1. Source: the paper's own abstract only
- **Write from the full abstract** (as pulse's `fullAbstracts` returns it), plus the title, journal, publication date and type (paper or preprint). Never from a press release, a citing paper, a summary site, or the model's own knowledge.
- **No abstract, no card.** Don't write a one-liner from the title alone.
- **Skip retracted works** (OpenAlex `is_retracted`).

## 2. Say what kind of study it is, at the same strength as the paper
- **Pick the verb for the study type:**

  | The paper is… | Verb |
  |---|---|
  | an experiment, trial or observation | finds, reports, measured |
  | a model, simulation or calculation | models, estimates, simulates |
  | a design or proposal | proposes, designs |
  | a review | reviews, summarises |
  | a meta-analysis | pooled N studies |
  | a perspective or opinion | argues |

- **Keep the hedges.** If the abstract says "may", "could", "suggests" or "preliminary", the card says it too. Never upgrade "suggests" to "shows", or "associated with" to "causes".
- **Keep the scope:** in mice, in cells, in a lab, in simulation, the sample size (N = 24), one site or country, the trial phase. Never generalise beyond it.
- **Numbers:** only as the abstract gives them, with units. No derived numbers (no percentages, totals or years we work out). "About" is fine for rounding.
- **Banned words:** "breakthrough", "game-changing", "revolutionary", "solves", "cure". "First", "never", "no one has" and the like only as the authors' claim ("the authors say it is the first…"), and the 12-month rule applies (#236).

## 3. Preprints
- **Label every preprint:** "Preprint, not yet peer reviewed", from OpenAlex type, arXiv, bioRxiv or medRxiv.
- A preprint later published is the same paper: update the card, don't make a new one.

## 4. No progress claims
- **A card says what the paper did and found. Nothing more.** No "brings us closer", "a step toward", "could solve", "moves the problem forward".
- **A card never changes, or comments on, a problem's status.** Linking the paper to its problem ("about: <problem title>") is fine.
- **Medical goals:** no health advice; a trial is "one Phase 2 trial in 120 people"; never "cure".

## 5. Relevance, freshness and duplicates
- **Relevance:** the paper must pass the anchored link check (goal anchor term in the title or abstract, no exclusion phrase; #244) and be about the card's problem. If in doubt, no card that day. A loose match is worse than a quiet day.
- **Freshness:**
  - "Newly dated" means the real publication date (Crossref, PubMed or arXiv) is within the last 7 days.
  - Show "Published <date>".
  - Never backfill an older paper as new.
  - No fresh paper for a goal means no card that day.
- **Duplicates:** one paper, one card, ever (DOI, or OpenAlex id).

## 6. Checks before showing
- **Run the existing claim check** on every card against the full abstract. Anything other than ok or fixed means no card.
- **Store the abstract** the card was written from, so it can be audited.
- **Card layout:** the one-liner (at most about 25 words), title, journal, date, preprint label and link.

## 7. Spot check before go-live
QA samples **20 cards**:
- across at least 10 goals, including slow ones (fusion, Moon base);
- at least 5 preprints;
- at least 5 medical.

For each card, QA checks against the abstract:
1. the verb matches the study type and strength;
2. the scope is kept;
3. every number matches;
4. the preprint label is there where needed;
5. it's on topic;
6. it makes no progress claim;
7. the date is right.

**Pass:** 0 wrong numbers, 0 missing preprint labels, 0 progress claims, at most 1 verb-strength or scope issue, and at most 1 off-topic card in 20. **Fail:** fix, then sample again before launch. After launch, 10 cards a week.
