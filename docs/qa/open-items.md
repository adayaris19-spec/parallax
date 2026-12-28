# QA open items

Things QA found that another chat (or a re-run) has to finish. Newest first. Times are UTC+1.

## Dec 28: reel 190 (Watch, post 13) still has the old wording

Post 13 and promise 2 were corrected on Dec 28 (`setup/qa-negative-claims-2026-12-28.sql`). The Watch video made from post 13, reel 190 ("The fuel demo that never flew", renders `renders/mars-190-p*-v2.mp4`), was not changed. Its text is burned into the render, so a fix means new scenes and a re-render. Scene captions that don't meet the accuracy rule:

- "Shifting budgets reshaped the plan. 2017 was a fair goal at the time." This is an opinion, and no source gives the cause. NASA's own record (STMD slides, Nov 2016) only says the CPST flight demo ran Apr 2011 to Feb 2014 and a ground project, eCryo, replaced it in FY15.
- "No open model shows how much fuel a multi-tanker refueling campaign would lose." This is a "no one has" claim with no recent source.
- "Without it, far less can be sent to Mars." No source is attached in the reel.

Reel 190 is hidden from Watch since Dec 28 (`setup/qa-hide-reel190-2026-12-28.sql`; its scenes were emptied, and the undo restores them). Its title, "The fuel demo that never flew", must change too: the sources show the flight demo was ended in 2014 (post 13 now says "NASA ended the flight demo in 2014"), not that nothing flew. Re-render list: reel 190.

No video chat was working on Watch reels on Dec 28 (Shorts · Pipeline was last active Dec 11), so this is noted here for whoever picks reels up next.

## Dec 28: post 40 (carbon removal promise)

"No air-capture plant making chemicals from CO2 has shown it can break even" and "policy gains that have not yet materialised" rest on one 2021 paper. Its claim check (post_claim_checks) is "unsure". It needs a recent source or narrowing to what the 2021 paper says. Not changed yet.
