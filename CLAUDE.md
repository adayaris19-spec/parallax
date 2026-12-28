# Parallax

Parallax is "the feed of human progress". It follows humanity's biggest goals (22 today: a Moon base, Mars, fusion, ending malaria, clean water, restoring coral reefs, and more; 5 were retired on Dec 27) and shows how close each one is, what moved, what's in the way, and how people can help.

Live at https://adayaris19-spec.github.io/parallax (a custom domain, parallaxprogress.com, is planned).

## Product

- **Feed:** sourced posts per goal (advances, setbacks, promises), sortable by Newest, Popular and Following.
- **Watch:** a vertical feed of short videos per goal, unseen first. This is the short-form section; all video work is documented in `docs/shorts/`.
- **Ideas and Challenges:** separate tabs. Ideas are proposals; challenges are tasks people can do from home.
- **Goal pages:** Why it matters → Right now → What it would take → Support → Field → Latest → ideas link.
- **Parallax Plus:** $12/month or $96/year; founding price $60/year for the first 200 members, kept while subscribed (owner, Dec 28). Existing subscribers keep their price. Its copy never says "for professionals".
- **Support:** donations via Every.org. There is also a weekly email digest.

## Stack and where things live

- **App:** a single page, `index.html`, served by GitHub Pages from `main`. Bump the cache version in `sw.js` (`px-vNN`) on every `index.html` change.
- **Back end:** Supabase (project `zfmjjazkmolvywvayjzj`).
  - Edge functions are in `setup/functions/<name>/index.ts`.
  - Schemas are in `setup/schema-*.sql`.
  - Deploy a function through the Management API (`/v1/projects/<ref>/functions/deploy?slug=<name>`); the `reels` function uses `verify_jwt: true`.
- **Media:** Cloudflare R2. Videos and renders are under `renders/`.
- **Videos:**
  - Scripts and footage: `setup/functions/reels`.
  - Rendering: `tools/watch-render/`.
  - News video job: `.github/workflows/watch-news.yml`.
- **AI budget:** the `parallax_budget` table, with `parallax_budget_status()` for the balance. Spend is logged in `ai_usage`. The balance is $100 a month and refreshes on the 8th at 10:15 (UTC+1); next on Jan 8 2027. Update `parallax_budget` (balance, as_of, refresh_on) after each refresh, or the guard turns off.

## How we ship

- Work on the session's branch; commit and push as you go.
- The owner's standing workflow: each finished change goes to `main` by pull request and merge, then the branch is synced with `main`.
- Commit messages end with the attribution lines this session gives. Never put model names in commits, PRs, code comments or docs.
- Never commit secrets, local SQL scratch files, or example MP4s. Store reference videos in R2 instead.

## Owner's standing rules

- **Accuracy:** strict. No AI fluff, no invented numbers. Every public claim traces to a source.
- **Times:** in UTC+1.
- **Show first:** examples before spending money or rolling anything out.
- **No new paid services** or subscriptions unless the owner asks. Small AI costs from the existing budget are fine; report them.
- **Secrets:** never ask the owner to paste secrets or keys in chat. They add them in the Supabase or GitHub dashboards themselves. Don't write to the Supabase secret store, and don't print or store credentials.
- **Privacy:** the owner's email and personal details stay private.
- **Design:** not much green in the Ideas UI.
- **Public repo:** this repository is public; anything committed here is visible to anyone.

## Chats

Several chats work on Parallax at once. Every chat reads `docs/CHATS.md` after this file: which chat does what, how chats are named, and who to report to. The Manager chat ("Parallax · Manager") keeps it and runs the team.

## Short-form video

Start with `docs/shorts/SUMMARY.md` (history, verdicts, settled decisions, open problems) and `docs/shorts/MASTER_PROMPT.md` (the plan for the video work). Progress is tracked in `docs/shorts/PROGRESS.md` once that work starts.
