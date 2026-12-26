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
