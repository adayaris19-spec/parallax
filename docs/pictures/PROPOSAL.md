# Story and post pictures: audit and proposal

Chat: Parallax · App · Story pictures. Branch `claude/story-pictures`. Dec 26 2026 (UTC+1).
Status: **approved Dec 26 (build, glass fallback, hide Watch and the Recap chips). Being built**; final screenshots go to the owner before any merge.

## 1. Audit (40 recent items, no changes made)

Sample: the 24 newest feed posts (one per goal) and 16 of the Dec 25 daily stories, as the app shows them today.
Contact sheets: `audit-sheet-1.jpg` (items 0–19) and `audit-sheet-2.jpg` (items 20–39).

### Where pictures come from today

- **Feed cards** don't use the post's own picture. Each card shows one of its goal's 3–8 video stills (`goal_pictures`), picked by `post id × 7`. So the picture is about the goal, not the post.
- **Stories** (daily and post stories) play the goal's own reel clips, rotated by day, or clips matched from the visuals library.
- **Licences:** of the 269 clips in reels, 242 are Pixabay (Pixabay Content Licence), 19 are Parallax animations, 7 are NASA and 1 is Unsplash. Every clip carries a credit.
- **The `media` function** already looks for a real picture for each post (NASA, or Wikimedia Commons under CC0, PD, CC BY or CC BY-SA, at least 1200 px). A Claude check keeps a picture only if it scores 7/10 or more. 14 of the last 200 posts have one, and they are good: real, on-topic and 1920 px. **The feed never shows them**, and stories show them only when a goal has no clips. The other 186 posts are marked "no visual".

### Counts (40 items)

| | Count | Notes |
|---|---|---|
| No picture at all | 0 / 40 | Something always shows, because of the goal-still fallback |
| Picture made for this post or story | 0 / 40 | None of the 24 sampled posts has its own picture |
| Shows the actual subject | 2 / 40 | A real coral reef (#19); a NASA test chamber for the Moon post (#7), related but not the printer |
| Generic stock or CGI on the goal's theme | 26 / 40 | DNA helices, glowing brains, glowing batteries, particle fields |
| Irrelevant or misleading | 12 / 40 | Malaria shown as a virus (#11, malaria is a parasite); a cigarette for Africa's climate plan (#20); a fish farm for bumblebees (#15); an ocean for desert air-water (#14); clouds for brake dust (#29); Earth from space for a Welsh forest trial (#17) |
| Cartoonish, or text in the picture | 3 / 40 | Cartoon DNA and pills for TB (#23, #36); "Rechargeable" printed on a battery (#32) |
| Low resolution as displayed | 17 / 24 feed cards | Feed covers are 720 × 405 thumbnails. Stories are 1280 × 720 landscape video cut to a vertical phone screen, about 405 px wide in practice |
| Duplicates | 2 pairs in the sample | TB #23 = #36, Alzheimer's #6 = #39. Across the 200 newest posts, only 109 different covers are used; one slow-ageing still is on 12 posts |

**In short:** almost nothing is wrong technically, but 0 of 40 pictures were chosen for the story they sit on. About two thirds are generic CGI, and a third are off-topic or misleading. Much of the CGI (glowing brains, DNA helices, cartoon pills) reads "gamey" against the glass design.

A technical finding too: the 14 stored Commons pictures are hotlinked from `thumb.wikimedia.org`, which rate-limits (HTTP 429). Half of them failed to load during this audit. Pictures must be copied to our R2 before they're shown.

## 2. Proposal

### Sources, best first

1. **Real public-domain or open-licence pictures of the actual thing.** In order: NASA, ESA, NOAA, NIH and NIAID, CDC PHIL, USGS, then Wikimedia Commons (CC0, PD, CC BY, CC BY-SA, always credited), then the paper's own figure only if the paper is CC BY or CC0 and the figure is a photo, not a chart. The `media` function already does NASA and Commons; I'd add ESA, NOAA and NIH/CDC searches and the paper figure.
2. **Unsplash and Pixabay** (keys we already have), only when the subject itself is shown: a real bumblebee, not "nature". Same relevance check.
3. **A free AI picture, labelled "AI illustration"**, only when nothing real fits. It must be photoreal, with no text and no cartoon style. This needs a $0 source; if none is good enough, skip this step. Not Higgsfield, which is kept for the goal intro videos.
4. **Nothing passes: no picture.** The card shows the plain glass cover (dark glass with the goal's colour glow), not an unrelated still. I recommend this over the current goal-still fallback. If the owner prefers, the fallback can stay for goals with fewer than about 30% of posts covered.

### Quality gate (every picture, every source)

- **Size:** at least 1200 px on the long side. For stories, at least 1080 px on the short side.
- **Relevance:** the Claude check already in `media` stays (score 7/10 or more), with stricter instructions: it must show the post's own subject (the organism, machine, place or procedure), never a stand-in. Reject anything misleading (a virus for a parasite), cartoons, CGI "science" art, charts, logos, and any text or watermark.
- **No duplicates:** the same picture never appears twice within a goal's latest 40 posts or within one day's stories. Checked by a perceptual hash, so recrops count as duplicates.
- **Licence check:** only the licences above. NC and ND are refused. Credit, licence and source link are stored with the picture.
- **Rehosted:** copied to R2 (`pictures/<goal>/<id>.jpg`, one 1920 px copy and one 720 px phone copy). The page never hotlinks Wikimedia or anyone else.

### Presentation (glass cards)

- **Feed card:** the picture fills the cover at 16:10 on phones and 2:1 on desktop, framed slightly above centre (`center 40%`), under the existing dark gradient so the white headline stays readable.
- **Credit line:** directly under the cover, small and muted, linking to the source: "Photo: NASA / Kennedy Space Center · NASA media". It sits outside the picture, so it never covers the image or the Recap chip.
- **Stories:** the same picture full-screen, with a slow 9-second zoom (Ken Burns) and a different framing per slide, so 3 slides don't look frozen. The credit stays in its usual spot at the bottom.
- **Daily stories:** each slide gets the picture of the post or fact it's about. If that has none, it gets the best checked picture from the goal's posts this week, never a repeat from the last 3 days.

### Story design (the owner gave this chat the creative lead, Dec 26)

Phone first. Inspired by a science magazine's cover, not a social story. Shown in `stories-1.jpg` and `stories-2.jpg` (8 real stories, before and after) and `story-two-slides.jpg`.

- **The photo is the story.** It fills the screen. The top third stays clear, so the subject shows, and a deep shade from the middle down carries the text. Today's frosted text box goes: it hid half the picture and made every story look like the same template.
- **Type, not stickers.** Today's rotated yellow and pink label stickers read as gamey. They're replaced by a small monospace label with a dot in the post's colour (green Step forward, red Setback, amber Hardest part), then a big, tight, left-aligned headline and a muted line of context.
- **A source chip on slide 1:** "Source · Science Advances 2026", "Preprint · arXiv 2026", or "3 independent sources · …". This is the credibility signal, and preprints are labelled as preprints.
- **Movement without video:** a slow 9-second zoom per slide, with a different framing of the same photo on each slide, so 2–3 slides don't feel frozen.
- **Credit:** one quiet line at the very bottom, linking to the source page.
- **The Sound button is hidden** on picture stories, because there's no audio. Follow and Share stay.
- **Daily stories** use the same layout. Their stat slides keep the big number, set in the same monospace.

### The "Recap" chip on feed cards

With Watch hidden and stories as pictures, the "▶ Recap" chip (a video icon) promises a video that no longer exists. Proposal: the same chip becomes **"Story"**, with a small three-bar icon (the slides), and opens the post's picture story. Same place, same glass chip, one tap. Shown in `compare-cards-1.jpg` and `compare-cards-2.jpg`. A post with no picture keeps the chip; its story uses the plain glass background.

### Cost

- **$0 in new services.** NASA, ESA, NOAA, NIH, CDC and Commons are free; Unsplash and Pixabay keys exist; storage is our R2.
- **AI:** the existing relevance check, from the current budget. I'd move it from Opus to Sonnet to cut it about in half, and report the spend after the backfill.
- Higgsfield is not used.

### Screenshots (Playwright, iPhone 13 and 1440 px desktop)

Real posts and real stored pictures. "After" is a scratch prototype and isn't committed to `index.html`.

- `compare-cards-1.jpg`: Moon base laser printer (NASA REACT laser regolith test), trapped-ion quantum codes (NIST), seawater brine salt farm, prescribed burns
- `compare-cards-2.jpg`: malaria mosquito in Kenya (CDC / Jim Gathany, PD), Great Barrier Reef bleaching (Oregon State University, CC BY-SA 2.0), Varroa mite on a honey bee (USDA ARS, PD), cell reprogramming (CC BY-SA 4.0)
- `stories-1.jpg`, `stories-2.jpg`: the same 8 posts as stories, today vs the new design
- `story-two-slides.jpg`: slides 1 and 2 of one story, the same photo framed differently
- `compare-desktop.jpg`: desktop feed
- `compare-tabbar.jpg`: **the tab bar without Watch** (Feed · Challenges · Ideas · Sign in). This is only a mockup; the live app is unchanged until the owner OKs it. Watch would be hidden, not deleted: the `#/watch` route stays, so old links still work.

Known gaps:
- The 8 posts are #369, #365, #319, #284, #269, #255, #227 and #216. #207 was dropped because the app keeps one story per goal per day, and #365 shares its goal.
- Wikimedia's search API rate-limited this container, so I couldn't search new Commons pictures here. The live function runs from Supabase and isn't affected the same way, but it should back off and retry.

## 3. After the OK (the plan)

1. `media`: add the extra sources, the stricter check, the duplicate hash and the copy to R2. Run it on every new post, not only the ones marked "visual".
2. `stories`: store a `picture` per slide.
3. `index.html`: feed cards and stories use the post's own picture, with the credit line; the plain glass cover when there is none. Bump `sw.js`.
4. Backfill the last 30 days of posts and daily stories, then send final screenshots before any merge.
5. Hide Watch, if approved.

## 4. Variety (owner, Dec 26: "make sure the stories are not too repetitive")

**Pictures (being built):**
- A photo is never reused within a goal's last 80 posts; this is matched on the source page, so a recrop counts as a reuse.
- The judge records the kind of shot (lab, field, orbit, people at work, the object, microscope, aerial, place). When two photos fit about equally, it prefers a kind the goal hasn't used in its last 4 pictures.
- A daily-story slide shows a photo only when its headline clearly matches a post that has one (2 or more shared key words); otherwise it gets the goal-tinted glass background.

**Stories and posts: what the data shows** (the 200 newest posts and the Dec 23–25 daily stories):
- Near-duplicate posts are rare: 1 pair in 200 had similar headlines (two solid-state lithium cell results).
- The feed is monotone: 155 of 200 posts are "advances", and three posts of the same kind in a row happen 98 times.
- Daily stories repeat a little: one fact came back the next day (the insulin-cell gel, Dec 24 and 25). 15 of 180 slides restate a post that the same goal's post story is already showing in the story row.

**Proposed fixes** (small; not built until the owner OKs them):
1. `stories`: don't repeat facts from the goal's last 7 days of slides (today it checks 3) or from its post headlines of the last 48 hours. Drop any slide whose words overlap 40% or more with one of those.
2. Story row: when a goal's daily story and post story tell the same news, show only one.
3. Feed order "Newest": after two posts of the same kind, move the next post of a different kind (a setback or a promise check) up, within the same day. Goals already come in rows, so the same goal never shows twice in a row.

## 5. Built and backfilled (Dec 26)

- **`media` function, version 27, deployed.** Rules as in section 2. Two fixes found during the backfill:
  - Commons thumbnails now come from `thumb.wikimedia.org`, because `upload.wikimedia.org` refuses shared servers with HTTP 429.
  - No photo repeats anywhere in the recent feed. The first version only checked within each goal, so one blood-tube stock photo had reached 4 goals.
- **Backfill:** every post from the last 45 days (215) was checked twice.
  - **66 (31%) have a photo, so 69% use the glass cover.** That's the honest result at a 7/10 bar. Most rejects scored 5–6 ("loosely related" stock), and many posts are about molecules, models or policy, which have no true photo.
  - No duplicates. Sources: Pixabay, Commons, Unsplash and NASA. Shots are spread over object, lab, people, microscope, place and field.
  - Reef post #255 now shows a recognisable Acropora coral (Diego Delso, Commons), replacing the mudflat-looking picture.
- **AI cost: about $2.75 from the existing budget,** for 3 passes plus tests. New posts are picked up hourly by the existing cron job.
- **`index.html`** (sw.js px-v80):
  - photo and credit on post cards and stories, and the glass cover when there's no photo
  - the editorial story layout
  - Watch hidden: tab, top tab, goal-page button, intro link and Recap chips. The `#/watch` route still works.
  - the narrow compact card fixed
- **Final screenshots** (live data):
  - `final-cards-1.jpg`, `final-cards-2.jpg`: cards with photos
  - `final-fallback.jpg`: glass covers
  - `final-stories.jpg`: daily stories on glass and the reef post
  - `final-tabbar.jpg`: phone tab bar
  - `final-desktop.jpg`: desktop feed
- **Not changed:** goal avatars and the story-row circles still use the goal's old video stills (`goal_pictures`). They belong with the goal intro videos another chat is making.
- **Lowering the fallback share further**, if the owner wants it: a free photoreal AI illustration, labelled "AI illustration" (no $0 source chosen yet), or more real-photo sources such as NIH, CDC PHIL and NOAA.
