# Your Parallax (Dec 28 2026)

Branch `claude/your-parallax`, from `main` at px-v115. The cache is px-v117; v116 is taken by the support-layout PR, so recheck at PR time. Not merged. This builds the mockup at https://claude.ai/artifact/TFHJfR3fm1NqfDEhwNtL65.

**Route:** `#/you`. It's reached from the account menu ("Your Parallax") and from a "Your Parallax →" link at the end of the feed's "Since you were last here" strip.

**Rules:** no levels, points or ranks. Giving is visible only to its owner, never public, never ranked, and never counted in public totals.

## Sections
- **Milestones:** real events only, newest first, at most 5:
  - a problem you watch was marked solved
  - a promise you watch was checked (with its verdict and date)
  - a problem on a goal you follow was marked solved after you followed it
- **Your goals:** each followed goal, "Following since <date>", with the advances and setbacks since then.
  - Dates: signed-in follows use `follows.created_at`. On a device, follows made from now on are dated (`px.followAt`).
  - Older device follows without a date show "last 30 days".
- **Watching:** each watched problem and promise, tagged:
  - Problems: Solved, Moved (a post in the last 30 days) or "Quiet for 30 days".
  - Promises: "Not due yet · N days left" or "Checked: <verdict>".
- **Your giving** (signed in only):
  - The total, then each gift with organisation, goal, date and frequency.
  - Labels: "Every.org ✓" for gifts confirmed by the partner webhook, "You added" for self-recorded gifts, which can be removed.
  - "+ Add a gift" opens a form (amount, organisation, optional goal, date).
  - Signed out, it asks you to sign in. Before the schema is deployed, it says the record is being set up.

## Back end (deploy only after the owner's OK)
- `setup/schema-your-parallax.sql` (undo: `setup/schema-your-parallax-undo.sql`):
  - `giving_refs` (a private random reference per person) and `my_giving_ref()`
  - `donations.user_ref`
  - `my_gifts` (row-level security: each person can read, add and delete only their own)
  - `my_giving()`: confirmed Every.org gifts plus self-added gifts, for the signed-in person only
- `setup/functions/every-webhook/index.ts`: stores `partnerMetadata.u` (the private reference, checked as a UUID) as `donations.user_ref`.
- Donate links add `u` to `partner_metadata` when signed in. The reference is never the email.

## The owner's dashboard step (Every.org)
On every.org/developer, create a partner webhook pointing at the existing `every-webhook` address with its key from `app_config`, then put the token in `site_config.every_webhook_token`. Until then, confirmed gifts can't appear; "+ Add a gift" works as soon as the schema is in.

## Screenshots
- `phone.png`: a visitor (on this device) and signed in, light and dark.
- `desktop.png`
- The signed-in giving figures are example data injected for the screenshots. The goals, watches and milestone are live data.
