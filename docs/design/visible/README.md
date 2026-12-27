# Phone audit (Dec 27 2026)

Branch `claude/phone-audit`, from `main` at px-v92. The cache is px-v93; px-v91 may still be the stories chat's, so take the next free number at PR time. Not merged.

**Checked:** 22 screens and states at 360 and 390 px, in light and dark.
- Screens: feed (Newest and Popular), Following, Watch, Challenges, Ideas, the goal page (overview, Briefing, posts, promises, problem sheet), Explore, search, Plus (overview, Crossovers, Calendar), settings, How it works, the homepage, an unknown goal, and the sign-in sheet.
- Checks: horizontal overflow, clearance above the bottom bar, touch targets under 32 px, text under 11 px, low contrast, and JS errors.
- Limits: signed-in screens were simulated with follows on the device; no real account was used. The share sheet couldn't be opened in the test browser.

| # | Issue | Screen | Severity | Status |
|---|-------|--------|----------|--------|
| 1 | Post cards were 366 px wide on a 360 px phone, cutting off the share button and photo credit (a flex item's minimum width) | Feed and goal posts, 360 px | High | Fixed: cards fit, with the next one peeking in |
| 2 | "Since you were last here" vanished after opening a post and coming back (the visit time was overwritten on every load) | Feed | High | Fixed: read once per session |
| 3 | "Since you were last here" never showed on a first visit, or for anyone before #181 | Feed | High | Fixed: falls back to "This week" on what you follow |
| 4 | The since strip could land below the movers strip | Feed | Medium | Fixed: always first |
| 5 | Promise countdown only on the Promises tab, more than 2 screens down | Goal | Medium | Fixed: "Next promise check · N days" card with Remind me on the overview |
| 6 | Touch targets of 20–30 px: share-number icons, Briefing map dots, "How it's counted", "Read more", post filter chips, Plus "See …" links and linkish buttons, since chips, checkboxes | Several | Medium | Fixed: invisible hit areas of 44 px or more, chips 36 px tall, checkboxes 20 px |
| 7 | 10.5 px labels (post kinds, mono labels, readout labels) | Several | Low | Fixed: 11 px on phones |
| 8 | Signed-out visitors opening the site get the homepage, where the movers strip is below the first screen | Homepage | Low | Not changed (intentional landing) |
| 9 | "Watch this problem" only inside a problem sheet | Goal | Low | Not changed yet |
| 10 | Count-up and follow animation are off when the phone has Reduce Motion on | All | Info | By design |

**Found clear:**
- No page-wide horizontal overflow; the story strip and carousels scroll on purpose.
- Content clears the bottom bar by 56 px on every screen.
- The status bar style is `default`, so there is no overlap at the notch.
- Dark mode is consistent, with no low-contrast text found.
- 0 JS errors.
