# Launch-readiness audit: live parallaxprogress.com (px-v250), Jan 2

**Scope.** 18 routes, each at 390×844 and 1280×800. Each was loaded fresh with the service worker off, scrolled to the end, then checked for:
- errors and failed requests;
- sideways scrolling;
- broken images;
- "undefined" or "NaN" on screen;
- leftover spinners and empty states;
- text under 12px and taps under 32px.

I also tested sign-in, donate and the "Your Parallax" link by hand.

**Clean on every page:** 0 page errors, 0 failed requests, 0 broken images, no undefined or NaN, no stuck spinners. Sign-in works on phone and desktop.

Ranked by how bad each would look to someone arriving from a Reel. Owner column: **D** = Design, **C** = content/data, **P** = Plus or back end, **M** = a decision for the Manager or owner.

| # | Issue | Where | Owner |
|---|---|---|---|
| 1 | **The page scrolls sideways on a phone (603px wide).** The source line under "Why it matters" doesn't wrap. It also reads "(current NASA estimate; page does not give a data year)", which sounds like an internal note. | @PlanetaryDefense, the first Reel's landing page (`01-*`) | D (wrap), C (wording) |
| 2 | **No film on the goal page yet.** A visitor comes from the Reel and the film isn't there. | every Reel goal | D (films row) |
| 3 | **Goals with no picture:** reusable-rockets and life-beyond-earth (both Reel goals) and quantum-internet. They show grey blobs or "RE" initials in the feed, Ideas and Challenges, and a bare chip in "Most movement" (`03-*`). | feed, Ideas, Challenges, goal hero | C |
| 4 | **The feed takes 3.8–4.3 s to show posts**, phone and desktop. The landing page takes 1.4 s; goal pages take 1.6–2.9 s. | #/feed | P |
| 5 | **"No team is raising on this goal yet."** It's on every goal's Support box, so half of "Two ways to help" is empty everywhere (`05-*`). | every goal page | M (hide "Back a team" until one exists?) |
| 6 | **Two pages called "Your Parallax":** the product page and the personal page `#/you` ("Kept on this device", `06-*`). | nav, #/you | M (rename #/you "You" or "Your profile") |
| 7 | **Bottom nav labels are 10.5px** (Feed, Challenges, Ideas, Sign in), on every phone page. | phone, everywhere | D |
| 8 | **Watch:** over 400 bits of text under 12px (video credits 10.5px; Sound, Follow and Share 11px; "Meet the goal" 10.9px). At 1280×800 the card is taller than the screen, so "Dive into @…" is cut at the bottom (`08-*`). | #/watch | D |
| 9 | **Small taps:** the hero's share-number button is 30×30; "Where a little money goes far" and "Show all 6 organisations" are 22px tall; the Posts week bars are 23px wide; the feed's Newest/Popular/Following are 29px tall; inline source links are 14–17px. | goal pages, feed | D |
| 10 | **Small type on Ideas and Challenges:** the kickers are 11px, the featured labels 10.5px and the counts 11.7px. | #/lab, #/challenges | D |
| 11 | **No weekly email signup for visitors.** The Monday email is only a setting after sign-in, so a Reel visitor can't subscribe without an account. | everywhere | M/P |
| 12 | **Feed, first phone screen:** the intro card, "Most movement" and the goal circles fill it, and the first post starts under the bottom nav. "Got it" wraps onto its own line (`04-*`). | #/feed phone | D |
| 13 | **"Why it matters" at 21px on a phone** is heavy for a long paragraph; 18px would read better. | goal pages, phone | D (mine, from #340) |
| 14 | **A tile in a goal row gets an empty band** when its neighbours are taller (@StopPandemics). | feed | D |
| 15 | **The hero's "A month ago · 2 De…" line is 11px.** | @EndMalaria hero | D |
| 16 | **Desktop header links are short taps:** "Your Parallax" is 22px tall and the logo 27px. | desktop header | D |

**Not verifiable from here.** The Every.org donate links (the fundraiser pages) answer with a bot checkpoint to automated browsers, so someone should tap "Donate" once on a real phone. The links are built correctly: each opens a new tab with `success_url` back to the goal.
