# Parallax engagement playbook (Instagram @parallaxprogress, then X)

One page. No paid ads or paid tools. The owner posts and replies by hand. Same accuracy rule as the site: every fact we post or reply with comes from a row in our database, and we name the source. Times are UTC+1.

## 1. The daily 20 minutes

| Minutes | Do |
|---|---|
| 0–5 | **Reply to everyone** who commented or DMed in the last day. Answer questions with the source ("from the 2016 review in Science China Life Sciences, here: …"). |
| 5–15 | **Three sourced replies on big accounts.** Pick posts from the last few hours on space (NASA, ESA, SpaceX), fusion (ITER, Fusion for Energy, fusion companies) and biotech or health (WHO, Nature, big labs). Add one fact from our database the post doesn't have: a promise verdict, a paper, a count. One or two sentences, with the source named. No links in the reply, no "follow us". If we have nothing sourced to add, skip it. |
| 15–20 | **Check for big news** in the Parallax feed (newest posts, `milestone` kind). If something major broke, newsjack it (below). Otherwise, like and save a few posts in our niche so the account's interests stay clear to Instagram. |

**Newsjacking with promise checks.** When big news lands (a launch, an approval, a result), find the promise on that goal page and post it the same day: "In 2006, NASA said X by 2019. Today: Y." Example from this week's feed: the FDA approved Galleri, which it calls the first multi-cancer detection blood test (`posts` #472, FDA press release of Dec 15, 2026). That's the hook for a `cancer-blood-test` card. Only post it if QA has checked it the same day. If QA can't, wait: being late beats being wrong.

**Reply rules:** never argue; correct a mistake once, with the source; never guess a number in a reply; if we got something wrong, say so publicly and fix it on the site through QA.

## 2. Communities: where to share, their rules, and the order

Read each community's current rules on the day: they change. What's below is the usual pattern, not a quote.

| Where | Self-promo norm | How to show up |
|---|---|---|
| **Reddit:** r/space, r/fusion, r/Futurology, r/dataisbeautiful, r/science, r/geography-style data subs | Most subs limit self-promotion (Reddit's old guideline: about 1 post in 10 of your own). r/science only takes peer-reviewed research links, not our site. r/dataisbeautiful wants `[OC]` charts with the data source in a comment. | Post the **chart or promise check as an image**, the source in the first comment, and the site link only if the sub allows it. Comment helpfully in those subs for a week or two first, from the owner's own account. |
| **Hacker News, "Show HN"** | Show HN is for things people can try. No vote asking, no marketing tone. Posts get flagged when friends upvote them. | Title: "Show HN: Parallax: a sourced feed of how close humanity’s biggest goals are". First comment from the owner: why it exists, how sources and promise checks work, what's still rough. Stay and answer for the first few hours. |
| **Product Hunt** | Launch once. Asking for upvotes breaks the rules, but telling people you've launched is fine. | Needs a gallery (use this pack's cards), a short video (the Reel) and the owner as maker. Launch a weekday at 09:01 Pacific time (18:01 UTC+1), when the daily list resets. |
| **X lists and Bluesky** | Normal social rules. | Repost the week's cards with the X versions from `week1.md`. |

**Launch order (suggested):**
1. **Weeks 1–2:** Instagram and X only. Build a grid of 7–14 sourced posts, so a visitor sees a real account.
2. **Week 2:** the first Reddit posts, chart-first in r/dataisbeautiful and r/fusion, after a week of plain commenting there.
3. **Week 3:** Show HN, on a weekday morning US time (about 15:00–17:00 UTC+1). The site must hold up to a traffic spike; ask the Manager before.
4. **Week 4 or later:** Product Hunt, once Show HN feedback is fixed and there are some followers to tell.

## 3. Tagging researchers and labs

- **Only tag who is in the source:** the journal, the agency, or the lab whose paper it is. Never tag a famous name for reach.
- **Check before tagging:** our database stores authors, not affiliations. Open the paper, find the lab, and tag only its official account. If unsure, don't tag.
- **On X, quote the paper's own post** when the journal or the authors posted it. That's the most natural tag there is.
- **Write so the researcher would share it:** their exact numbers, their caveats (for example "± 0.04", "in simulation", "in mice"), and their paper named. Researchers reshare accurate summaries and avoid hype.
- **At most 2 tags a post.** Put them in the image tag on Instagram, not only in the caption.

## 4. From followers to the weekly email

The weekly email (Mondays, "the week's most surprising number or its scoreboard") goes to every account that hasn't switched it off. So a signup is a new Parallax account.

- **Bio:** "The feed of human progress. Sourced. Weekly email every Monday ↓" with the link `parallaxprogress.com/?utm_source=instagram`.
- **Each Monday Story:** a preview of that week's email number with a link sticker: "Get this every Monday."
- **Carousel posts:** make the last card "Every promise and its sources, plus a Monday email → link in bio."
- **The poll loop:** a "Make your call" poll on Stories, then "see if you were right" on the site. Making a call needs an account, and every account gets the Monday email.
- **Don't** promise anything the email doesn't do, and don't gate content behind signup.

## 5. Weekly numbers (every Sunday evening, one row a week)

| Metric | Where to read it |
|---|---|
| Followers (Instagram, X), and the change | Instagram Insights; X profile |
| Saves and shares per post | Instagram Insights, per post (the best signal that a card is useful) |
| Reel plays and average watch time | Instagram Insights, Reel |
| Link clicks | Instagram: "link taps" / "website taps" in Insights. X: "link clicks" in post analytics. |
| New accounts (the email signups) | Database: `select count(*) from profiles where created_at > now() - interval '7 days'`. This counts all signups, not only social ones. |
| Make your call answers | `predictions` rows in the last 7 days |

**About `?utm_source=instagram` / `x`:** keep them on every link, but the site doesn't record them today (there's no analytics, by design). The app reports above are the real click counts. If the owner wants site-side counts, the App chat could add a first-party, cookie-free tally of `utm_source` on page load. That's a product decision for the owner, through the Manager.

**After week 1:** keep the post types with the most saves and shares, move posting times to when Insights shows followers are online, and drop whatever got neither.
