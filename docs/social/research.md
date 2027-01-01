# What makes posts spread: research for Parallax's social launch

Written Dec 31, 2026 for the owner's review. Every claim has a source with its date. Where sources disagree, or only marketing blogs say something, this file says so. Most of what's known about the algorithms comes from what platform heads say in public plus vendor studies of their own users. None of it is controlled science, so treat it as direction, not law.

## 1. How the platforms rank posts

### Instagram (Reels, carousels, Stories)

- **The three signals that matter most: watch time, likes, and sends** (sharing a post by DM). Adam Mosseri, head of Instagram, said this in 2025. **Likes count more for reaching followers; sends count more for reaching non-followers.** That makes sends the growth signal for a new account. Sources: [Social Media Today, 2025](https://www.socialmediatoday.com/news/instagram-shares-algorithm-insights-for-2025/738034/), [Buffer, 2026 guide](https://buffer.com/resources//instagram-algorithms/).
- In 2024 Mosseri went further: "sends per reach" tracks overall reach more closely than anything else, in his experience. Source: [Search Engine Journal](https://www.searchenginejournal.com/instagram-algorithm-shift-why-sends-matter-more-than-ever/521389/), [t3n](https://t3n.de/news/instagram-chef-mosseri-warum-viele-reels-views-kein-zeichen-fuer-erfolg-sind-1744320/).
- Instagram's own explainer: each surface (Feed, Reels, Stories, Explore) has its own ranking, built on predictions of what you'll do with a post. Source: [Instagram, "Instagram Ranking Explained"](https://about.instagram.com/blog/announcements/instagram-ranking-explained) (2023, still the official text).
- **Originality matters, and it's getting stricter.**
  - Since 2022 Instagram has preferred original posts over reposts ([TechCrunch, Apr 2022](https://techcrunch.com/2022/04/20/instagram-ranking-system-recommend-original-content/?tpcc=tcplustwitter)).
  - In 2024: Reels from accounts that post unoriginal content 10 or more times in 30 days stop being recommended ([Engadget](https://www.engadget.com/instagrams-algorithm-overhaul-will-reward-original-content-and-penalize-aggregators-130018977.html)).
  - In April 2026 the same rule was extended to photos and carousels, judged on what an account posts over a month ([PetaPixel, Apr 30 2026](https://petapixel.com/2026/04/30/new-instagram-policies-target-reposted-content/), [Tubefilter](https://tubefilter.com/2026/04/30/instagram-removes-algorithm-recommendations-repost-content-aggregator)).
  - Reels showing another app's watermark (for example TikTok's) aren't recommended. Our own logo is fine ([Social Media Today](https://www.socialmediatoday.com/news/instagram-clarifies-that-including-your-own-logo-on-a-reel-is-ok/730852/)).
  - **For Parallax:** our cards and charts are original. Reposting NASA's photos or videos as they are is not, so we always add our own layer: a verdict, a chart, a timeline.
- **Hashtags help search, not reach.** In December 2025 Instagram capped hashtags at 5 a post. Mosseri calls hashtags-for-reach a myth and suggests 3–5 relevant ones. Sources: [Social Media Today, Dec 2025](https://www.socialmediatoday.com/news/instagram-implements-new-limits-on-hashtag-use/808309/), [Business Today, Dec 19 2025](https://www.businesstoday.in/technology/news/story/no-more-hashtag-stuffing-instagram-limits-hashtag-usage-to-just-5-per-reel-and-post-507444-2025-12-19).
- **Reels can run to 3 minutes** (since Jan 2025, up from 90 s). Reports disagree on whether longer Reels lose reach. A report attributes "no ideal length; it depends on the story" to Mosseri, but I couldn't confirm that from Instagram itself. Sources: [Social Media Today](https://www.socialmediatoday.com/news/instagram-will-recommend-longer-reels/737913/), [Marketing Dive](https://www.marketingdive.com/news/instagram-reels-tips-3-minutes-unfiltered-nyc/742335/).
- **Trial Reels** go to non-followers first, so you can test a hook without showing it to followers. Launched Dec 2024. Reports say it needs a public account with **1,000+ followers**, so we can't use it at the very start. Sources: [Instagram Creators blog](https://creators.instagram.com/blog/instagram-trial-reels), [TechCrunch, Dec 2024](https://techcrunch.com/2024/12/10/instagram-rolls-out-trial-reels-that-arent-shown-to-a-creators-followers).
- **Carousels vs Reels.** Socialinsider's 2025 study of brand accounts:
  - Average engagement: carousels 0.55%, Reels 0.52%.
  - Reels lead on shares and comments; carousels lead on saves.
  - Source: [Socialinsider 2026 benchmarks](https://www.socialinsider.io/instagram-benchmarks).
  - [Buffer](https://buffer.com/resources/instagram-reach-engagement-analysis/) finds the same split: **Reels for reach, carousels for engagement.**
  - The vendors' figures use different methods and can't be compared exactly.
- **Posting often doesn't seem to hurt.** Mosseri says there's no perfect number and that a second Reel shouldn't affect one that's taking off. Buffer's data (2.1 million posts, correlational) shows reach per post rising with frequency, with 3–5 posts a week as a sensible target. Sources: [Buffer](https://buffer.com/resources/how-often-to-post-on-instagram/), [Inc.](https://inc.com/michael-tasner/instagram-adam-mosseri-algorithm-marketing-content/91404321).
- **Collab posts** appear on both accounts' profiles and in both audiences' feeds, and the engagement is shared. This is the biggest free reach lever for a small account. The number of co-authors allowed varies by source (3–5), so check in the app. Sources: [Hootsuite](https://blog.hootsuite.com/instagram-collab-post/), [Sprout Social](https://sproutsocial.com/insights/instagram-collab-post/).

### X

- **The code is public but the weights aren't.** In January 2026 X published its "For You" ranking code (Grok-based; it predicts how likely you are to reply, repost, like and so on). The trained model isn't published. Sources: [TechCrunch, Jan 20 2026](https://techcrunch.com/2026/01/20/x-open-sources-its-algorithm-while-facing-a-transparency-fine-and-grok-controversies/), [GitHub xai-org/x-algorithm](https://github.com/xai-org/x-algorithm), [heise](https://heise.de/-11147699).
- **Replies count far more than likes.** In the 2023 release, a reply was worth about 27 retweets, and a reply the author answered about 75. That's the old system; the 2026 weights aren't public. **Blocks, mutes and reports count against a post**, so bait backfires. Source: [Engadget on the 2026 release](https://www.engadget.com/social-media/xs-open-source-algorithm-isnt-a-win-for-transparency-researchers-say-181836233.html?src=rss); the 2023 figures are as reported there.
- **Links are disputed.**
  - In 2024 Musk said X deprioritises link posts ([Washington Times, Nov 2024](https://m.washingtontimes.com/news/2024/nov/26/elon-musk-hints-x-deprioritizes-links-keep-users-p/)).
  - Buffer found link posts from non-Premium accounts got a median engagement of zero from March 2025 ([Buffer](https://buffer.com/resources/links-on-x/)).
  - In July 2026 X's head of product said the penalty ended over a year earlier ([PPC Land](https://ppc.land/x-drops-year-old-link-penalty-musk-tells-zuckerberg-on-platform/)).
  - **Practical rule for us:** the post itself carries the image and the fact; the link goes in the first reply. Test both ways in weeks 1–2.

## 2. Accounts worth learning from

What's documented about them, not guesses. Follower numbers change; dates are given where we have them.

| Account | What they do | What's documented |
|---|---|---|
| **The Daily Aus** (Instagram news, Australia) | Explainer carousels | Three years of daily bulletins with little growth, then 3,000 → 40,000 followers in 12 months in 2020, when they repackaged dense COVID briefings into carousels that answered people's immediate questions. The founders credit sharing in small group chats and not buying followers. 85% of the audience is under 35. Later 549,000 followers and a 180,000-subscriber newsletter. [UNSW BusinessThink](https://businessthink.unsw.edu.au/articles/daily-aus-youth-news-sam-koslowski), [Wikipedia](https://en.wikipedia.org/wiki/The_Daily_Aus), [Mediaweek](https://mediaweek.com.au/how-the-daily-aus-is-reaching-young-people-through-newsletters) |
| **Our World in Data** | One chart, one takeaway | Their own year-end review: nearly 60 million views of their posts across social media in 2025. Their team says "a clear chart and takeaway" is one of the most successful ways their work is shared on X and Instagram. Their newsletter brings the most survey responses. [OWID, Top of the Charts 2025](https://ourworldindata.org/top-of-the-charts-2025), [OWID audience survey](https://ourworldindata.org/audience-survey-results) |
| **Visual Capitalist** | Big single-image infographics | Their 2018 review: a global GDP chart got 37,000 social shares and 750,000 views. Old, but the format still works. [Visual Capitalist, 2018](https://visualcapitalist.com/our-top-infographics-of-2018) |
| **NASA** | Real images with "interesting information attached" | A Goddard social lead: share every story on at least one platform; on Instagram, compelling images with information attached. NASA's main Instagram passed 4.6 million followers in a little over two years. NASA is now cutting its number of accounts ("Fewer Feeds, More Focus"). [TIME LightBox](https://time.com/3810761/lightbox-follow-friday-nasa-goddard), [PopSci](https://www.popsci.com/how-nasa-trains-astronauts-for-instagram-and-beyond/), [NASA social media](https://www.nasa.gov/social-media/) |
| **ESA** | Satellite images, mission updates and ISS views as carousels | [Marie Curie Alumni newsletter](https://www.mariecuriealumni.eu/newsletters/45th-mcaa-newsletter/special-issue-science-communication-making-research-accessible-tiktok-trust-rethinking-science) |
| **Kurzgesagt** | Deeply researched, optimistic explainers | Their own pages: a deep dive into books and papers before scripting; the feeling they aim for is optimism. Now over 60 staff. [Kurzgesagt, process](https://kurzgesagt.org/youtube/), [who we are](https://kurzgesagt.org/who-we-are) |
| **Hank Green** (TikTok) | Answers viewers' questions on camera | His most popular TikToks answer questions followers send in. He said he first thought "you can't do science communication in a minute". [Yale Scientific, 2021](https://www.yalescientific.org/2021/04/into-the-newsroom-teaching-through-tiktoks), [MIT News, 2025](https://news.mit.edu/2025/3-questions-hank-green-science-communication-and-curiosity-0529) |
| **Everyday Astronaut** (Tim Dodd) | Launch livestreams, a face, explainers | For Artemis II (Apr 2026), Streams Charts ranked him the most-watched individual, non-media streamer; his replay has 1.5 million views. The NASA stream peaked near 4 million concurrent viewers. [Tubefilter, Apr 2026](https://www.tubefilter.com/2026/04/07/nasa-is-broadcasting-history-live-on-youtube/), [Streams Charts](https://streamscharts.com/news/artemis-ii-lanch-becomes-top-tier-streaming-event-reaching-10-million-live-viewers) |
| **NASASpaceflight** | Live launch coverage, fast news | 1.56 million YouTube subscribers on Dec 2 2026, up from 1.01 million in Apr 2024. [vidIQ](https://vidiq.com/youtube-stats/channel/@nasaspaceflight/about/), [Wikipedia](https://www.wikipedia.org/wiki/NASASpaceFlight) |
| **Women astronaut influencers** (academic study) | News shares, interview clips, flight suits and microgravity footage | [Journal of Science Communication, 2026](https://jcom.sissa.it/article/pubid/JCOM_2506_2026_A08/) |

**Research on science accounts in general.** A 2025 study of 170 science profiles on TikTok, Instagram and YouTube found TikTok had the highest engagement, and that emotional tone alone didn't predict success. For Instagram, it recommends pairing facts with an inspirational tone. [Computers in Human Behavior, 2025](https://www.sciencedirect.com/science/article/pii/S0747563225003139), [PsyPost summary](https://www.psypost.org/how-science-goes-viral-the-hidden-rules-of-tiktok-instagram-and-youtube/).

**What they have in common:**
- one clear takeaway per post;
- real images, not illustrations of illustrations;
- a recurring format people recognise;
- being fast on live events (launches);
- a person on camera for the biggest accounts (Hank Green, Tim Dodd).

## 3. Why people share

- **High-arousal emotion spreads; low-arousal doesn't.** Awe, excitement, anger and anxiety make articles more likely to be shared; sadness makes them less likely. This held after controlling for how useful or surprising the article was, and **awe-inspiring content was among the most shared**. Berger & Milkman, "What Makes Online Content Viral?", *Journal of Marketing Research* 2012, about 7,000 New York Times articles plus experiments. [PDF](https://faculty.wharton.upenn.edu/wp-content/uploads/2011/11/Virality.pdf)
- **STEPPS**, Berger's six reasons people share (*Contagious*, 2013):
  - **Social currency:** it makes the sharer look in the know.
  - **Triggers:** it's on people's minds.
  - **Emotion.**
  - **Public:** it's visible.
  - **Practical value.**
  - **Stories.**
  - Sources: [Stanford GSB](https://www.gsb.stanford.edu/insights/why-do-some-ideas-spread), [APA podcast](https://www.apa.org/news/podcasts/speaking-of-psychology/viral).
- **Curiosity gaps.** Curiosity is the feeling of a gap between what you know and what you want to know. It's strongest when people expect the answer to close the gap. Loewenstein, "The Psychology of Curiosity", *Psychological Bulletin* 1994 ([PDF](https://www.cmu.edu/dietrich/sds/docs/loewenstein/PsychofCuriosity.pdf)); Golman & Loewenstein ([PDF](https://www.cmu.edu/dietrich/sds/docs/golman/golman_loewenstein_curiosity.pdf)). **For us:** a hook has to open a gap we actually close in the post ("NASA promised this 3 times. Here's what happened.").
- **Controversy only works in moderation.** It raises conversation up to a moderate level, then lowers it as discomfort takes over. Moderate controversy got the most interest when people were anonymous; when they expected to be identified, they preferred safer topics. Chen & Berger, *Journal of Consumer Research* 2013. [Penn repository](https://repository.upenn.edu/marketing_papers/350/), [Wharton summary](https://knowledge.wharton.upenn.edu/article/finding-companys-controversy-sweet-spot/). **For us:** "Will Musk's Mars date hold?" is moderate and invites debate. Politics is past the peak; avoid it.
- **Identity and stakes.** People share what says something about them ("I'm into space", "I care about malaria"); STEPPS calls this social currency. A promise with a date and a verdict gives stakes, a scoreboard and a winner.
- **Save-for-later value.** Carousels earn the most saves (section 1). Explainers, timelines and "every X in one place" lists are the save-worthy types.

## 4. Hooks, captions, first frames, sound, length

The evidence is weakest here: mostly marketing blogs, not platforms or studies.

- **First seconds.** Marketing sites agree the first 2–3 seconds decide the scroll ([Metricool](https://metricool.com/instagram-reels-length/), [Renderforest](https://www.renderforest.com/blog/how-long-should-instagram-reel-be)). I found no Instagram statement giving a number. Our own shorts research found that speech in the first 3 seconds holds viewers better than music alone ([Emplifi](https://emplifi.io/?p=23678), in `docs/shorts/SUMMARY.md` §11).
- **Hook patterns that fit our accuracy rules:**
  - a dated promise plus a verdict: "In 2005 they said 2020.";
  - a number and its change: "22 papers → 363";
  - "this exists now" with real footage;
  - a question with a real resolution date.
- **Text on screen.** Put the claim on screen in the first frame, large, in sentence case: many people watch muted. This matches the owner's settled shorts rule of documentary subtitles with no speech boxes.
- **Captions.** First line = the hook, because it shows before "more". Then the fact, the source and one question to answer in the comments. Up to 5 hashtags.
- **Covers and first frames.** One readable claim, a real photo, no clutter. Carousel slide 1 is the cover; it should open a curiosity gap that slide 2 starts to close.
- **Length.** No official sweet spot; Instagram allows 3 minutes. The owner's best videos were the Oct 28 Instagram pack, at 21–25 s (`docs/shorts/SUMMARY.md`). Start at 15–30 s and lengthen only if watch time holds.
- **Sound.** Use an original score or voice. Don't post silent Reels. One secondary source says muted Reels rank lower ([Buffer](https://buffer.com/resources//instagram-algorithms/)); not confirmed by Instagram.

## 5. Growing from zero

- **Collabs** with labs, science communicators and student space societies: the post lands in both feeds (section 1).
- **Reply where the audience already is.** Sourced replies on NASA, ESA, SpaceX, ITER and Nature posts within the first hour. On X, replies are the highest-value action (section 1).
- **Live events.** Launch days bring the biggest audiences in space (Artemis II streams, above). Have a promise-check card ready before the launch window.
- **Communities.** Reddit, Hacker News and Product Hunt, as set out in `playbook.md`.
- **A newsletter for an audience we own.** The Daily Aus calls Instagram "a rented audience" ([Splice](https://splicemedia.com/pink/the-daily-auss-zara-seidler-on-how-they-built-a-modern-news-business-for-young-people-on-instagram)). Our Monday email is that owned audience.
- **What not to do:**
  - **Engagement bait** ("comment YES", "tag a friend", "like if…") is demoted by Meta's own policy ([Meta, 2017](https://about.fb.com/news/2017/12/news-feed-fyi-fighting-engagement-bait-on-facebook/), [Meta Transparency Center](https://transparency.meta.com/features/approach-to-ranking/content-distribution-guidelines/engagement-bait/)). "Which do you think?" with a real question is fine; "comment 🚀 for part 2" isn't.
  - **Reposting** others' videos or photos unchanged: it costs recommendations (section 1).
  - **Buying followers, follow-for-follow, engagement pods.** The Daily Aus credits not buying their audience for their credibility. Fake followers would also drag down the per-reach rates that Instagram watches (our inference, not a published rule).
  - **Hashtag stuffing.** Capped at 5 anyway.
  - **Rage bait on X:** mutes, blocks and reports count against a post.

## 6. What this means for Parallax (the brainstorm starts in `ideas.md`)

1. **Optimise for sends.** Every post should be something you'd DM a friend: "look, NASA said 2020". Promise verdicts and "this exists now" are built to be sent.
2. **Reels for reach, carousels for saves.** Start with Reels and carousels, with single images as the third format.
3. **Awe, plus a scoreboard.** Awe drives sharing; dated promises add stakes and moderate debate.
4. **Recurring series** people recognise: "Promise check", "Then vs now", "This exists now", "Make your call".
5. **Be first on launch days,** with a pre-checked card ready.
6. **Collabs and sourced replies** are the free distribution. Ads come later and only if the owner chooses.

## 7. The first test audience, and formats built for it (added Jan 1, 2027)

Researched for the v5 test Reels (`fast-v5.md`) after the owner's note: Instagram shows a new Reel to a small test group and pushes it wider only if that group engages. The research drew only on pages, articles, transcripts and data listings; no videos were watched. Labels: **(platform)** = Instagram's or YouTube's own words; **(press)** = reported by the press; **(vendor/creator)** = a company's or creator's claim.

### How the first test works

- **Instagram (platform, 26 Feb 2025):** "When you post a reel on Instagram, it's shown to both followers and non-followers. Among non-followers, your reel is initially recommended and shown to a small audience of people we think will enjoy it… the best-performing reels are then shown to a slightly wider audience." The signals it names are "watch time, retention, shares, likes, and comments." [Instagram Creators](https://creators.instagram.com/blog/helping-creators-of-all-sizes-break-through). It described the same mechanism on 30 Apr 2024: [Instagram Creators, "Recommendations and originality"](https://creators.instagram.com/recommendations-and-originality).
- **The "~1,000 viewers" test pool has no platform source.** Instagram and YouTube both say only "small audience" or "seed audience". The number circulates in vendor blogs and is easily confused with the 1,000-follower rule for Trial Reels.
- **Trial Reels (platform, Dec 2024, updated Jun 2025):**
  - They go to non-followers only, and metrics show after about 24 hours.
  - A creator can auto-share one to followers if it performs well "within the first 72 hours".
  - Access widened in Jul 2025 to public accounts with 1,000+ followers (press).
  - Sources: [Meta Newsroom](https://about.fb.com/news/2024/12/trial-reels-try-content-non-followers-first/), [Social Samosa](https://www.socialsamosa.com/news-2/instagram-introduces-wider-access-trial-reels-9493132).
- **YouTube Shorts (platform via press, 25 Aug 2023):** Shorts lead Todd Sherman: the algorithms "effectively find like a seed audience… And depending on how that goes, it may get a lot more traffic or it may taper off." [TechCrunch](https://techcrunch.com/2023/08/25/youtube-demystifies-the-shorts-algorithm-views-and-answers-other-creator-questions/)

### The signals that decide expansion

- **Instagram (platform, 31 May 2023):** "The most important predictions we make are how likely you are to reshare a reel, watch a reel all the way through, like it, and go to the audio page." [Instagram Ranking Explained](https://about.instagram.com/blog/announcements/instagram-ranking-explained/)
- **Mosseri (press, Jan 2025):** "The top three signals… are watch time, likes and sends"; sends matter slightly more for reaching non-followers. He suggests tracking average watch time, likes per reach and sends per reach. [Social Media Today](https://www.socialmediatoday.com/news/instagram-shares-algorithm-insights-for-2025/738034/)
- **Mosseri (press, Feb 2025):** "we look at not only the percentage of a video that was watched, but also the number of seconds." [Social Media Today](https://www.socialmediatoday.com/news/instagram-longer-video-watch-time-versus-completion-rate/740916/)
- **The first 3 seconds:**
  - Instagram Insights now shows "skip rate": "the percentage of views from people who decided to skip your reel during those first 3 seconds". It sits beside a retention chart. [Social Media Today, Aug 2025](https://www.socialmediatoday.com/news/instagram-adds-retention-insights-reels/758464/)
  - YouTube shows "viewed vs swiped away". [YouTube Help](https://support.google.com/youtube/answer/12942217)
- **Loops on YouTube (platform via press, from 31 Mar 2025):** a Shorts view counts every time a Short "starts to play or replay". "Engaged views", which exclude loops, are still used for pay. So loops raise the public count but not engaged views. [TechCrunch](https://techcrunch.com/2025/03/26/youtube-is-changing-how-youtube-shorts-views-are-counted)
- **Saves and follows from a post** are not named as top signals in any platform source we found.

### Real numbers from studies

- **Paddy Galloway and Chris Gileta (creator, Apr 2023):** 5,400 Shorts across 33 channels. "Shorts with under 60% VVSA [viewed vs swiped away] rarely performed well. The best performing shorts were typically between 70 and 90%", though a high figure doesn't guarantee success. [Thread](https://threadreaderapp.com/thread/1646898356419981315.html)
- **vidIQ (vendor, Jul 2026), 367,243 new Shorts channels:** median 30-day views were 1,362 for the first Short and 1,344 for the tenth, against 8,832 for the best of the first ten. A new account should expect a flat start and judge a format over about 10 posts. [vidIQ Research](https://vidiq.com/research/youtube-first-10-videos-study/)
- **Virlo (vendor, Oct–Nov 2026), 70,787 videos:** measured as views relative to similar videos, "silent, no voice" faceless videos scored 1.59× on TikTok (n=741) and 1.06× on Reels, against 0.98× for faceless voiceover on Reels. It shows correlation only, with no split for new accounts. [Virlo](https://virlo.ai/data/faceless-content)

### Length

- Neither platform names an ideal length; both allow up to 3 minutes.
- **The "7–12 s is best" idea is creator folklore.** The evidence we found points the other way:
  - Galloway found longer, well-held Shorts did best.
  - The top science Shorts we could verify run about 60–80 s (vidIQ listings, snapshot 31 Dec 2026):
    - Kurzgesagt, "The Deadly Power of a Coin-Sized Black Hole", 20.41M views.
    - Astrum, "The Gravity Illusion", 9.17M.
  - Sources: [vidIQ Kurzgesagt](https://vidiq.com/youtube-stats/channel/@kurzgesagt/videos/), [vidIQ Astrum](https://vidiq.com/youtube-stats/channel/@astrumspace/videos/).
- Going ≤12 s is a deliberate bet on completion and loops. It needs testing, and it isn't proven.

### Formats (structures are our reading of breakdown posts, not measured)

- **"Sounds fake, but it's real":** the claim in frame 1 opens a loop of disbelief; the proof closes it. We found no solid per-video view count for a space example. One general "facts" creator's claims were reported as not all holding up, which is a risk for this format.
- **"POV: you're…":** the caption is the whole hook, over one immersive first-person view. NASA posted "POV: You're looking at the Moon outside of your window on the Orion spacecraft" (a visualisation). A mirror reported about 1.1M views, but we couldn't open it, so the figure is unverified.
- **Scale comparisons:** each step promises a bigger thing, so the open loop renews every beat (see Kurzgesagt above).
- **Rapid-fire lists:** the visible counter (1/3, 2/3, 3/3) works as a progress bar, with the strongest item last.
- **Loop edits:**
  - Practitioners describe these tricks:
    - the last line reads into the first;
    - the last frame matches the first;
    - the sound joins cleanly at the restart.
  - One guide advises ending "mid-momentum, not mid-sentence". [Virvid, Feb 2026](https://virvid.ai/blog/looping-structure-shorts-retention-2026); [vidIQ](https://vidiq.com/blog/post/double-youtube-watch-time-looping-shorts)
- **Text-first edits on trending audio:** one short line per beat, no voice. Instagram names "go to the audio page" as a key prediction. No platform source says trending audio itself boosts reach.
- **Safe zone (platform):** Meta's documentation says "keep the bottom 35% of your 9:16 creative free of text, logos, and other key elements." [Meta for Developers](https://developers.facebook.com/docs/marketing-api/creative/reels-ads)

### What we take from this for v5 (our inference)

1. Judge each test by skip rate (Instagram) and viewed vs swiped away (YouTube). Galloway's 70–90% is a rough guide, not a platform threshold.
2. Sends drive reach to non-followers. End on one fact a viewer would DM to a friend, with its source on screen.
3. Keep it original (our own edit, text and sequencing over NASA footage) with no other app's watermark.
4. Test ≤12 s against a longer version later; the evidence doesn't settle it.
5. Judge over about 10 posts, not one. Once the account has 1,000 followers, use Trial Reels to test hooks on non-followers.

## 8. The owner's reference Reels and National Geographic (added Jan 1, 2027)

### The owner's reference Reels

- **DbWPjm4I_N7: "Sky at Night on Mars"** by @echoesofunboundcuriosity, posted 28 Jul 2026.
  - I read it through Instagram's public embed and downloaded the video. The embed metadata shows 8,903,272 views, about 1M likes and 3,195 comments.
  - **Measured with ffmpeg:**
    - It runs 12.1 s, at 720×1280.
    - There are no cuts. The only visual change is at 2.5 s.
    - It is one slow, continuous move: it starts on the rover deck and the Martian ground, rises into a dense Milky Way over a Mars horizon, and drifts down to sunlit rocks.
    - There is no text on screen.
    - The sound is "Original audio", loud (mean −10.7 dB). It was not listened to.
  - **The claim is in the caption:** "No artificial lights, no atmosphere and no light pollution… Millions of stars visible every single night. This is 250 million kilometres away from us."
  - **The lesson:** the energy comes from one astonishing image held and slowly revealed, not from fast cuts.
  - **The warning:** Mars has a thin atmosphere, so the caption is wrong. The image could not be found as a NASA photo and is probably a composite. We copy the form only, never the claims, and we use only imagery we can source.
- **DTbBvMHiagy:** not accessible.
  - The public page redirects to login.
  - Both embed URLs (/reel/ and /p/, plain and captioned) answer "The link to this photo or video may be broken, or the post may have been removed", both with curl and in a real browser.
  - I got no caption, length or account. The Manager is asking the owner for a screen recording.

### National Geographic (@natgeo Reels, @NatGeo Shorts), read 2027-01-01

**Method.** YouTube and Instagram blocked video and audio downloads. Cuts were therefore counted from YouTube's storyboard thumbnails (1 frame per second), so shot counts are lower bounds, and no audio was heard. For Instagram, only captions were available, with no views or lengths.

**Length (measured).** Ten recent science Shorts ran 22–61 s (22, 23, 30, 32, 42, 54, 56, 56, 61, 61). None was under 20 s. Of 48 Shorts on the tab, 10 were labelled "Paid content".

**Pacing (measured, approximate).** It is measured, not frantic:
- "Why is Arctic ice so blue?" (30 s, 25,878 views): about 7 shots, roughly 4.3 s each, in near-static photos.
- Mangroves (22 s, 23,669 views): about 8 shots, roughly 2.8 s each.
- Neil deGrasse Tyson's "space facts" (32 s and 56 s): a shot roughly every 2.3 s, cutting from his face to archival NASA/ESA-style imagery.

**Openings (measured).** Text is on screen from frame 0 every time:
- a series tag ("A YEAR OF SPACE FACTS", "OUR WORLD IN COLOR / ARCTIC BLUE");
- the fact itself ("The atmosphere of Mars is only 1% as thick as Earth's.").

**Words.** There are two modes:
- on-screen sentences, 1–2 lines, each held about 4 s (Arctic Blue);
- the talent's own voice with plain burned-in subtitles (Tyson).

Neither uses word-by-word karaoke captions.

**Endings (measured).** None of the four is built to loop. They end in one of three ways:
- the logo drawn over the last shot;
- a spoken call to action ("Want more space facts?");
- a show title card.

**Credits.**
- Instagram captions credit "Video by @handle".
- Tyson's Shorts carry small edge text over archival images, probably image credits, though it was unreadable at storyboard resolution.

**Strategy (reported).**
- Digiday, 31 Oct 2023: EVP David Miller said "the natural, more authentic, less highly produced [content on] TikTok, or Instagram Reels actually works better". Contributors are retrained to shoot vertical and get extra days for social assets. [Digiday](https://digiday.com/media/how-national-geographic-is-tapping-its-contributor-network-to-refresh-it-social-media-changes/)
- Online Journalism Awards 2023 entry: "custom video formats", with photographers coached to film vertical in the field. [OJA](https://awards.journalists.org/entries/national-geographic-tiktok/)

Example URLs:
- https://www.youtube.com/shorts/tDp1uqfOTEw
- https://www.youtube.com/shorts/mNMWttSyY00
- https://www.youtube.com/shorts/NhM-Y89s8yo
- https://www.youtube.com/shorts/xriDMr2NIxE

### What we take from it (our inference)

1. Both references point away from frantic cutting. The viral reference is one continuous shot. Nat Geo holds shots for 2–4 s, with one idea per shot and the claim on screen at frame 0.
2. Hence the fourth test, "reveal": one real photo and one slow move. The rapid-fire v5 tests stay, so the two styles can be compared.
3. Use plain white sentence-case text, credits on screen, sources and "Photo by" in the caption, and a quiet brand mark over the last shot rather than a separate end card.

## 9. National Geographic, deeper: what their most-viewed Shorts actually do (added Jan 1, 2027)

**Method.**
- Views were read at about 03:03 UTC+1 on 2027-01-01 from the public @NatGeo Shorts list: all 432 Shorts, from about Jul 2025 to Dec 2026.
- The individual Shorts pages returned YouTube's "confirm you're not a bot" login wall. That block was respected, not worked around, so length and cuts could not be measured for the most-viewed group; its format notes come from public thumbnails.
- Ten recent Shorts were measured from YouTube's storyboards at 1 frame per second; cuts under 1 s are missed.
- No Instagram pages were fetched, and no public 2025–2026 @natgeo Reel view counts were found.
- Music is unknown for all; no page carried a music credit.

**The most-viewed editorial Shorts** (views measured; format from frame 0 and in-video thumbnails):

| # | Short | Published | Views | What it is |
|---|---|---|---|---|
| 1 | [Flamingos courtship](https://www.youtube.com/shorts/I3gNr7UoIB4) | Aug 2025 | 2,185,846 | Pure footage, no caption or voice seen; vertical "Video: Tim Laman" credit on the left edge |
| 2 | [Cheetah hunt](https://www.youtube.com/shorts/gp1QYwNi3oY) | Dec 2025 | 641,060 | Show footage, host's voice, small subtitles, show and streaming logos |
| 3 | [Beaver kit eating](https://www.youtube.com/shorts/dqTO_5FVXE0) | Oct 2025 | 514,104 | Pure footage, no words; photographer credit |
| 4 | [Lost in the Jungle](https://www.youtube.com/shorts/F69w8tQkR4o) | Sep 2025 | 338,629 | Interview, subtitles |
| 5 | [Attenborough turns 100](https://www.youtube.com/shorts/mBgek078dxQ) | May 2026 | 328,583 | Several speakers, subtitles |
| 6 | [Artemis II at 2,000 fps](https://www.youtube.com/shorts/p4m6LUgD_Hk) | Apr 2026 | 291,188 | Slow-motion launch, bold hook caption at frame 0 |
| 7 | [Window washer, 9/11](https://www.youtube.com/shorts/56vdP2TNu18) | Aug 2026 | 269,334 | Title card, interviews |
| 8 | [Pangolin feeding](https://www.youtube.com/shorts/hfzSVUaufjA) | Oct 2026 | 259,471 | Pure footage, no words (presented by Rolex) |
| 9 | [Scarlet macaws](https://www.youtube.com/shorts/y0jkQW8rHBs) | Sep 2025 | 224,055 | Pure footage, no words |
| 10 | [Pangolin drinking](https://www.youtube.com/shorts/XrdGM7gNvU8) | Oct 2026 | 222,304 | Pure footage, no words |
| 11 | [Cheetah cubs](https://www.youtube.com/shorts/CL4JHCaUgLw) | Jan 2026 | 190,812 | Show footage, subtitles |
| 12 | [Young pangolin](https://www.youtube.com/shorts/zqydcyabedo) | Oct 2026 | 186,361 | Pure footage, no words |
| 13 | [9/11 Reunited](https://www.youtube.com/shorts/YIrAzTnDaPQ) | Aug 2026 | 165,314 | Fact card, then interviews |
| 14 | [Jane Goodall chimp call](https://www.youtube.com/shorts/xxCWGWXtsEg) | Oct 2025 | 149,199 | Bold captions with yellow keywords |
| 15 | [Remembering Jane](https://www.youtube.com/shorts/-fyUTV6vaXg) | Oct 2025 | 136,163 | Archive footage, no caption seen |

The three most-viewed Shorts overall are PepsiCo paid content, with 2.4–4.2M views but only about 1K likes each. The flamingos Short has 15K likes on 2.2M views. So paid views aren't organic reach, and they're left out above.

Channel-wide, the median Short has 28K views, and the 90th percentile is 65K.

**Ten recent Shorts, measured at 1 frame per second:**
- They run 22–61 s, with a median of 48 s.
- The median shot lasts about 2.5 s.
- 9/10 have text at frame 0.
- 8/10 have a voice with subtitles.
- 7 are one series, Neil deGrasse Tyson's "A Year of Space Facts", with a talking head and a book plug at the end.
- The two without a voice are Rolex-branded nature films:
  - "Arctic blue": about 7 shots of about 4.3 s each, with large on-screen sentences.
  - "Mangroves": about 8 shots.
- All 10 end on a branded card, a call to action or the logo.

**The National Geographic rules** (counts from the tables above):
1. **Let strong footage run with no words.** 3 of the top 4 editorial Shorts have no hook caption at frame 0.
2. **Don't caption pure footage.** 6/15 of the top editorial Shorts carry nothing but a thin vertical photographer credit.
3. **Credit the photographer by name, on screen.** 7/15 have a vertical edge credit.
4. **An explainer opens on its question on screen.** 9/10 of the measured Shorts do.
5. **Give explainers a recurring series card.** All 7 space explainers use the same card.
6. **Burn in subtitles whenever someone speaks.** Every Short with a speaker had them (15/15).
7. **Explainers are short-ish and cut every 2–3 s.** The median is 48 s, and the longest is 61 s. Pure-footage clips hold their shots longer.
8. **End on a brand mark or a call to action, never a bare fade.** 10/10 of the measured Shorts do.
9. **Don't read paid views as reach.** The top 3 by views are paid, with about 1K likes each.
10. **Tie it to a person or a news moment when you can.** 6/15 of the top editorial Shorts are tied to one: Attenborough at 100, Jane Goodall, Artemis II, 9/11 at 25.

Style note: yellow is their only caption highlight colour.

**Instagram (reported).** Digiday (Oct 2023) says less-produced vertical video works better on Reels and TikTok, and that 200–300 contributing photographers feed the social team. The Shorty Awards entry for "30 Seconds of Baby Animals" describes 30 s packages cut from library footage. No Reel view counts were published. [Digiday](https://digiday.com/media/how-national-geographic-is-tapping-its-contributor-network-to-refresh-it-social-media-changes/), [Shorty Awards](https://shortyawards.com/18th/30-seconds-of-baby-animals)

**What we take (our inference).** Their biggest unpaid Shorts are either:
- a beautiful real clip with no words and a photographer credit; or
- a person or moment people already care about.

For Parallax with no presenter, that means the first: one stunning real image, no words on screen, a credit on the edge, the claim in the caption, a brand mark at the end. That is v6 (`reveal-v6.md`).
