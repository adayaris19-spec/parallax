# New goals: suggest, map, review, publish

Owner's decisions, Dec 26: anyone can suggest a goal, but it goes public only after the owner's OK.

1. **Suggest:** someone searches a goal Parallax doesn't have and taps "Map this goal".
   - If it matches a public goal, they are taken to that goal.
   - If it matches a draft, they get the thank-you message and the suggestion joins that draft.
   - A new goal is inserted as a draft (`goals.review = 'pending'`), and the person sees "Thanks, your goal is being mapped and reviewed."
2. **Map:** `map-goal` runs its usual stages, then a `kit` stage. Drafts are hidden by row-level security (`setup/schema-new-goals.sql`) from the feed, search, goal lists and goal pages. Mapping ends at status `review`, not `ready`, so no other job (pulse, videos, costs, ...) runs on a draft. Its opening posts wait in `goals.work` until approval.
3. **New goal kit** (`goals.kit`): the why line (same shape as `setup/goal-why.json`) and briefing cards 2 and 5, made by the same method as the 26 (see `docs/briefing/README.md`).
   - Two Claude calls run in parallel with web search and web fetch, using primary sources only.
   - The function then fetches every cited link itself. An item is kept only if its numbers (card 2, the why line) or its name and figures (card 5) are on the page, either our own copy or the page Claude read.
   - Items that fail are left out and listed as failed in `kit.checks`.
   - With no sourced effort left, card 5 shows "No funded effort targets this yet".
   - Each kit is capped at $1 (`KIT_CAP_USD`). If it goes over, the kit stops and the goal stays pending with a "kit failed" note. Spend is logged in `ai_usage` as `goal-kit`; prompt caching keeps a kit around $0.50.
4. **Review:** the `goal-review` function emails the owner via Resend, to the `REVIEW_EMAIL` secret, else `CONTACT_EMAIL`: "New goal: X. Approve?". The email holds the briefing, each link check and a signed link (HMAC with `ADMIN_TOKEN`).
   - The link opens `#/review/<slug>/<sig>`: the draft goal page and briefing as they would go public, a "Sources and checks" list with each source's check result, and Approve / Reject buttons.
   - The page does the approving, not the link itself, so mail scanners that open links can't approve anything.
5. **Approve:** `review = 'approved'`, `status = 'ready'`, `why` is set from the kit, the opening posts are published, and cost estimates and videos start. **Reject:** `review = 'rejected'`; the goal stays hidden for good, and suggesting it again gets a polite no.

The briefing code reads `setup/goal-briefing.json` for the 26 and `goals.kit.briefing` (through `parallax_goal_open`) for goals added since.

## End-to-end test (Dec 26)

- "malaria vaccine for all children" deduped to `end-malaria`.
- "ending antibiotic resistance" became the draft `end-superbugs` (@EndSuperbugs, 21 problems; bottleneck: getting drugs through the Gram-negative outer membrane).
- **Kit runs:**
  1. $0.64. Card 5 empty: the search tool ran out of uses.
  2. Stopped by the cap at $1.54, because one uncached request read 265k tokens. Caching was added.
  3. Dropped cards 2 and 5: the smaller page limit cut off WHO's figures.
  4. $0.47. Every link confirmed:
     - card 2 and the why line: WHO's AMR fact sheet, "4.7 million" deaths in 2021, with WHO's "more than" and "estimate" kept
     - card 5: the Gr-ADI Grand Challenges call, one of whose four aims is compound entry
- Each run sent a review email through Resend, so the owner got four notices for this one draft.

Screenshots: `1-suggester-message.jpg`, `2-review-notice.jpg` (the email template rendered with the draft's data; the signed link is left out), `3a-review-page.jpg`, `4-card-1..5.jpg` (the draft briefing). The review page and briefing screenshots use the real draft data, loaded into the branch build; the signed link itself is only in the owner's email.

## Priority: frontier science, space and future tech first (owner, Dec 27)
Health is 16 of 27 goals today. Nothing is removed, but new goals lean away from medicine.
- **Tagging:** `map-goal` tags each suggestion with an area: space, frontier_science, future_tech, energy_climate, health or other.
- **Non-health suggestions:** they map straight away and go to review as before.
- **Health suggestions:** they wait as status `queued`, unmapped, so nothing is spent on them. Each later suggestion matching the draft adds a row to `goal_requests`. At `HEALTH_DEMAND` requests (default 5) mapping starts automatically.
- **The breakthrough exception is the owner's call:** the "Health goal queued" notice links to the review page, which has Map it and Reject.
- **The sourcing bar is unchanged:** a queued goal that gets mapped goes through the same kit and the same approval.
- **Files:**
  - `setup/schema-goal-priority.sql`: `goals.area` and `goal_requests`
  - `setup/functions/map-goal`
  - `setup/functions/goal-review`: the queued notice, `map` action, and reject while queued
  - `index.html`: the queued review page
