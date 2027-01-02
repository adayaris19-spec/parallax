# Parallax emails (plan; mockups Dec 26)

Asked for by the owner through the Manager: a short weekly email for everyone, and goal update alerts by email for Plus. Nothing is sent to real users until the owner OKs it.

## Weekly email (Mondays, every account; free and Plus)
- **Subject:** the week's biggest move, the weekly brief's headline.
- **Body, in order:**
  1. This week in 30 seconds: 3–5 lines from the brief.
  2. Top moves: up to 5, one line each, with the goal and a link.
  3. Number of the week: a curated, sourced card 2 figure from a goal's briefing, with its source link.
  4. Your goals: each followed goal gets one line, or "Quiet week" with its last update.
  5. See everything.
- **Free accounts** also get one quiet line saying Plus can email when a followed goal changes.
- **No AI:** it reuses the brief, the posts and the briefings.
- **Templates:** `setup/functions/digest/email.ts`. Phone first, light and dark. Dark mode uses `prefers-color-scheme`; clients without it keep the light look.

## Goal update alerts (Plus)
- **What triggers one:** a problem solved, a new bottleneck, a setback, a promise check or an advance, on goals the member follows.
- **Limits:** at most one email a day, as a roundup when there are several updates. Opt-in toggle in Settings, one-click unsubscribe in every email.
- **No AI:** the posts' own text is used as written.

## Resend (free plan: 100 emails a day, 3,000 a month)
- **Monthly use:** about 4.3 × readers + 30 × Plus members with alerts on.
- **Mondays:** readers + alert emails must stay at or under 100.
- **Today:** 1 account, so it fits, with room up to about 90 readers. Beyond that, spread the Monday send over several days or pay ($20/month for 50,000).
- **Domain:** sending to anyone but the Resend account's own address needs a verified domain. Verifying is free (3 domains on the free plan), but it needs a domain Parallax controls, such as the planned parallaxprogress.com.

## Mockups
Built from this week's real data: the Dec 21 brief, real posts from Dec 26, and the one real follow (Fusion).
- `mock-weekly-light.jpg` and `mock-weekly-dark.jpg`: the free version.
- `mock-alert-light.jpg` and `mock-alert-dark.jpg`: a 3-update roundup. Its set of followed goals is invented for the mockup.

## Bolder directions (owner: "fine, but too wordy"; Dec 26)
Three ways in, each with one hook, under 100 words and a subject line written to get the email opened. All use this week's real, sourced posts. Files: `direction-A/B/C-light/dark.jpg`; the top strip shows how each looks in an inbox. The "Mon 08:00" in that strip is just a placeholder.
- **A · The number:**
  - Subject: "A superconductor at −3°C. There's a catch."
  - Body: one giant figure, with its qualifier kept (above 200 GPa), and its source (Nature). Then "Two more" one-liners.
- **B · Scoreboard:**
  - Subject: "This week: 30 steps forward, 9 setbacks"
  - Body: the week's counts from the feed, then best win, biggest flop, and "Experts got it wrong" (a promise check).
- **C · You first, plus a deadline:**
  - Subject: "@Fusion went quiet. A 2027 deadline didn't."
  - Body: the reader's goals, a promise coming due, then a surprise of the week.

Recommendation: A as the default, plus C's one-line "Your goals" block for people who follow goals. If a week has no striking number, use B; if a promise falls due within the year, use C. All three are built from posts and promises, with no AI.

## Built (Dec 26; owner's choice: A by default, B when no number checks out; no "Your goals" in the weekly)
- `setup/functions/digest/email.ts`: the templates (`weeklyEmail` in A/B mode, `alertEmail`) and the number check (`backed`). Every number shown must appear as a whole number in its post's own text.
- `setup/functions/digest/index.ts`:
  - Sending: the weekly email to every account and the daily Plus alert roundups.
  - Owner-only until `EMAIL_DOMAIN` is set (`DOMAIN.md`).
  - One-click unsubscribe for each email type.
  - `preview` and `test` actions (both owner only).
- `setup/functions/intel/index.ts`: the weekly brief also returns `hook` (the A number, picked by post id) and `scoreboard` (B's picks). This is a few more output tokens on the existing weekly call. If the hook fails the number check, the email uses B.
- `setup/schema-emails.sql`: `email_prefs.alerts` (off by default) and `alerts_sent_at`, plus a daily cron at 17:07 UTC (18:07 UTC+1).
- `index.html` Settings: an Email card with the weekly switch for everyone, and the alert switch for Plus (shown but disabled for others).
- Examples (`example-A/B/alert-light|dark.jpg`): rendered by these templates with this week's real posts.
  - The A hook was filled in by hand, because this week's brief was written before the hook field existed. It passes the same number check.
  - The alert example uses the owner's real followed goals.

## Round 2 (owner, Dec 26: "too short", "just black text and some purple")
- **Length:** about 150–250 words. A runs about 220 words with 4 more stories; B about 235, with 2 more notable moves.
- **Why it matters:** every story gets a headline plus one line, taken from the last sentence of the post's own text (no AI).
- **Colour:**
  - the A number sits on a soft tinted panel, in the accent colour
  - stories get a kind tag and a left bar: advances teal, setbacks and new bottlenecks coral, promise checks amber, solved a light green
  - the B scoreboard tiles use the same colours
  - the button is accent blue
  - light and dark both work; inline CSS only, system fonts
- **Photos:** only checked post photos, always credited. A full-width photo goes on the lead story when it has one (in this week's examples only the alert's lead does), and small thumbnails on other stories that have one.
- **Picks:** the brief now picks 3–4 more stories for A and 1–2 notable moves for B. The examples' extra picks were filled in by hand, the same way as the A hook.

## Round 3: the site's own colours (owner, Dec 26)
The values below are what the live site computes, read in a browser, light / dark. The soft tints are flattened onto the card colour for Outlook.

| Email colour | Site token | Light | Dark |
|---|---|---|---|
| Kicker labels, the number, the button | `--accent` | #4F57E8 | #8F96FF |
| Button text | `--accent-ink` | #FFFFFF | #0B0B0D |
| Number panel | `--accent-soft` | rgba(79,87,232,.08) → #F1F2FD | → #191928 |
| Number panel border | `--accent-line` | rgba(79,87,232,.30) → #CACDF8 | → #262856 |
| Advance, solved, "Best win", advances tile | `--solved` (the site's green) | #3E9C78 | #5BC79C |
| Setback, new bottleneck, "Biggest flop", setbacks tile | `--blocked` | #B83B3A | #F07B7A |
| Promise check, "A forecast that missed", promises tile | `--progress` | #8F6C2C | #D6B477 |

On the site, the feed's own kind tags are grey (`--muted`) for advance, setback and promise, and `--blocked` for a bottleneck. So the email uses the site's status colours, the same ones as the map: solved, progress and blocked. Nothing else changed.

## The weekly email without an account (Jan 2 2027)

Visitors can get the free Monday email by address, with double opt-in (Design's spec). The back end lives in the `digest` function; the table is `setup/schema-digest-subscribers.sql`.

- **Sign up:** `POST …/functions/v1/digest` with `{"action":"subscribe","email","source","hp"}`. The answer is always `{"ok":true}`. `hp` is a hidden honeypot field: if it's filled, nothing happens. An IP address can make at most 5 calls an hour, counted by a salted one-way hash of the IP, kept for a day. An address gets at most one confirmation email a day, and at most 10 confirmation emails go out a day in all (`CONFIRMS_PER_DAY`), and at most 50 new sign-ups are taken an hour in all (`SIGNUPS_NEW_PER_HOUR`). The IP is the platform's own (cf-connecting-ip, x-real-ip or the last x-forwarded-for hop), never one the caller wrote.
- **Confirm:** the link in the confirmation email opens a page with a button, and the button confirms. This way, mail scanners that open links by themselves can't confirm anyone.
- **Monday:** confirmed addresses get the free weekly email, inside the same daily budget as accounts (`EMAILS_PER_RUN`, Resend's free plan allows 100 a day). An address that also has an account gets only the account's email.
- **Unsubscribe:** the link in every visitor email, and the one-click `List-Unsubscribe`, delete the row. An unconfirmed address is deleted 7 days after its confirmation email was actually sent.
- **Before `EMAIL_DOMAIN` is set,** nothing goes out to visitors. Their sign-ups wait as pending and are **not** deleted while no confirmation has been sent (the Manager, Jan 2, #375). Once sending is on, the daily alerts run sends the held confirmations oldest first, 10 a day (`CONFIRMS_PER_DAY`), and reports `held_signups`, the count still waiting. Each address then has 7 days to confirm.

## The Plus waitlist (Jan 2 2027)

Plus is a waitlist until the business is registered (the owner).
- **The switch:** `site_config` `plus_checkout`, set by `setup/schema-plus-waitlist.sql` (a missing row counts as off). While it isn't `on`, `billing`'s checkout action answers 403 `{waitlist: true}`, and `status` reports `checkout: "off"` for the site. Members, comped ones included, keep Plus and are answered `already`. To switch payments on: `update site_config set value = 'on' where key = 'plus_checkout';`.
- **Signing up:** the waitlist form sends `subscribe` with `source: "plus-waitlist"`, plus `weekly: true` if its box is ticked. It's the same row, double opt-in, limits and delete-on-unsubscribe as the weekly email.
- **What an address gets:** two flags, `weekly` and `plus_waitlist`, each turned on only by confirming. Asking for something new on a confirmed address sends a new confirmation that names only the new thing, so nobody can add someone else's address to a list. An unconfirmed request is dropped after 7 days.
- **Monday:** the weekly email goes only to `weekly` addresses.

## Deliverability (Jan 2 2027)

- **Every email** has an HTML part and a plain-text part (`textOf`), plus `List-Unsubscribe` and `List-Unsubscribe-Post: List-Unsubscribe=One-Click`, which point at the digest function so mail clients can POST to it directly.
- **The links in the email body** all point at parallaxprogress.com. Confirm and unsubscribe links open `#/email/<action>/<token>` on the site, and that page's button posts to the function. There are no link shorteners and no click tracking. Images are the posts' own checked photos, at most about 5 an email.
- **Reply-To** is sent only if `REPLY_TO` is set to a mailbox that really receives mail. It isn't set today.
- **Owner's side:** DMARC and the DNS for the sending domain. The postal address (`DIGEST_ADDRESS`) is known to be missing.
