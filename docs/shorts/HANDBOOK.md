# Shorts handbook (Dec 9, 2026)

For any chat working on Parallax's short videos. Read this first, then the board (`docs/shorts/sections/README.md`) and your section's file. This file and those are the shared memory of all the chats: what one chat learns goes there, not only in its conversation. Where an older plan differs from it (including `PILOT_V2.md` as written on Dec 9), this handbook wins until the owner says otherwise. Times are UTC+1.

## 1. Where things stand (Dec 9, evening)

- **Moon base video 1** (the one-take night reel):
  - Locked at render 57 on Dec 8.
  - Owner, Dec 9: "Overall its good just needs to realism earlier videos had along with attention to detail."
  - The final version (render 58) was sent to the owner on Dec 10 at 00:57 and waits for the verdict. It was made in the old coordinator chat (now "Parallax · Shorts · Moon base video 1"), on that chat's own machine. Its NASA source, astronaut cut, caches and star catalogue exist only there, so that chat also saves it if the owner approves.
  - No other chat works on this video or edits its files (`tools/shorts-lab/night_fall.py`, `tools/shorts-lab/specs/night_v20_one.json`).
- **Pipeline** (branch `claude/shorts-pipeline`, skill `.claude/skills/parallax-shorts/`):
  - What's built: plan format, footage fetcher, voice with word check, auto-framing, pre-render gates and footage sheet, shot renderer, post-render gate and contact sheet, and the GitHub render workflow (up to 20 videos at once, free).
  - Pilot 1 (agency footage only): coral 1 and Moon base 2, 4, 5 and 6 pass every gate. Moon base 3 (polar ice) was not made: NASA's south-pole footage is 26–79% pure black.
- **Owner's verdict on pilot 1** (Dec 9): "I thought we agreed that these videos will not be fully published footage but also our own footage that we create here so that it has greater relevance and sense of story telling?" The six videos are to be redone with a mix of agency footage and our own.

## 2. Owner's decisions, newest first (don't re-ask)

**Dec 14** (owner, in the Manager chat, after seeing coral 1 v4 and Moon base 3 v4):
- **Verdict: "The videos are bad."** The visual quality must be extremely high, and the cost must stay free. "Maybe the technique is strong enough but the context and all is bad."
- **The new visual bar:** five AI-generated short videos the owner sent (TikTok, 12–30 s). The owner: "Dont really look at the context just the visuals, they are amazing, exactly what we need to aim for." What they share:
  - A huge, beautiful subject fills the frame: the Sun, Jupiter's cloud tops, Saturn over a desert, Earth's rim at sunrise, astronauts at a base.
  - Cinematic light: strong contrast, rich colour, volumetric atmosphere (haze, dust, clouds, lightning, glow).
  - A camera that never stops, often first-person (a fall into Jupiter, a hand reaching into the frame).
  - Minimal, clean text: small centred captions with real facts (e.g. "NASA Galileo probe, 1995 · Last signal: ~23 atm").
- **AI video is now allowed.** This replaces the Dec 9 "AI motion: not used". Owner: "we can use ai video i just meant it that i want it to LOOK realistic and for accuracy as long as its close to being realistic it will do for now as long as the ai tries its best to make it as accurate as possible". So:
  - AI visuals must look photoreal and be as physically plausible as the model allows (right shapes, colours and scales where we can steer them).
  - Every fact in the voice or captions stays sourced, exactly as before.
  - Videos are labelled as AI-generated.
- **Free only.** First route: open-source video models on free GPU time (Kaggle), tested with one 5-second clip before anything else.
- The story-first method stands: the owner approves short pitches before footage work, one pilot before scaling, and fewer re-renders.

**Dec 10, about 14:50** (owner, in the Manager chat, after seeing coral 1 and Moon base 3):
- **Structure: a continuous video, not an edit.** Owner: "The structure is wrong: i dont want short clips merge toegther like an edit, i want a continuous video".
  - Allowed forms: **one unbroken shot** (one take, 20–25 s, the picture changes inside it: light, data, events), or **one continuous journey** (the camera travels, e.g. from space down to the reef and along it, and scenes flow into each other through the move; never a hard cut).
  - Not allowed: a montage of short clips. The old rule of 7–8 shots of 2–3.5 s is replaced.
- **Fewer graphics:** at most one graphic per video; the picture tells the rest. Subtitles stay.
- **More of our own imagery:** yes. Build the continuous shot from agency plates, maps and data with our own camera moves, light and transitions (the Moon base reel's skills).
- **Scope:** all videos. Coral 1 and Moon base 3 as cut on Dec 10 are not approved and are redone as continuous videos. Moon base video 1 is exempt; owner: it's "on the right track".

**Dec 9** (answers in the pipeline chat):
- What "our own footage" means: "Do u not have the example of the moonbase video and instructions from there? But overall its going to be a mix of all of these when we have a pool of videos. The moonbase is a great example but should not be copied obviously. The skills used is a good example tho"
- How much: "Depends on the purpose of video. When looking at the large pool it should be a mix with heavier weigh on our footage"
- The six pilot videos: "Redo them with the new mix"
- When rules conflict: "Story and relevance win"
- **AI motion (Hugging Face, `HF_TOKEN`): not used.** Owner: "we decided to not use that long time ago". Don't ask for the token again.

**Dec 8** (`SCALE_PLAN.md`), still in force:
- The bar: scripted checks, then one review for faults visible on a phone, then the owner's approval.
- Parallel worker chats are allowed.
- Right the first time, with usage kept low: "we cannot afford to make mistakes on those videos, because then that's just gonna take like double the usage."
- At most one re-render per video.
- The Dec 8 rule "agency footage is the default" is replaced by the Dec 9 answers above.

**Settled earlier** (`SUMMARY.md` section 5, `RULES.md` section 0):
- Voice: Kokoro `am_michael`, speed 1.12.
- Subtitles: documentary style, a phrase at a time. **No labels, kickers, stamps or dark cards.**
- Look: Netflix/Apple documentary, 20–25 s, one visual journey, graphics over footage and never on black.
- Graphics: study clipping, counter, timeline, globe from NASA maps, chart.
- Never the same clip twice in a goal. Every claim sourced, with its qualifiers kept. No ask to donate or follow.
- Money: no paid services or credits.

## 3. What "our own footage" means: the skills of the Moon base reel

**What worked: a real agency plate, changed with physics computed from real data, so the picture shows what the line says.** In the Moon base reel (`tools/shorts-lab/README.md`, `PROGRESS.md`), on NASA's own 4K sunlit animation of a base:
- **Night falls across the base.** The shadow edge follows the Sun's path. Shadowed ground takes the colour of NASA's own shadows in that shot. It is never pitch black: ground in shadow is lit by sunlit ground nearby and by Earthshine.
- **Lamps on real objects.** They are tracked through the shot and come on only after the dark reaches them.
- **True sky.** Stars from a real catalogue at their true places. Earth at its true phase and position (JPL ephemeris), with that day's clouds (NASA GIBS).
- **Composited astronaut.** An astronaut from another NASA shot, lit to match the scene.
- **Synthesised sound** (`sfx.py`): relays, radio tones, breathing, booms.

The owner's response:
- Nov 23: "so much better", "you're starting to understand much better". The record adds that our own night and lamps on NASA's shot are accepted if they belong there and are physically correct.
- Dec 9: "Overall its good".

**What failed (don't repeat):**
- **Fully computer-made 3D scenes:** Blender Moon globes, terrain flights, modelled habitats, suits and orbiters.
  - Nov 1: "they look like blocks".
  - Nov 15: "repetitive Moon spheres" rejected.
  - Nov 22: "the same moon, just either zoomed in or zoomed out"; Earth "spinning too fast… too close to the Moon"; the orbiter, the Moon with the counter and the big Earth "need to be changed completely".
  - Nov 23, on the Blender terrain scenes: "You need to scrap this method… this is still not the level of detail that we are aiming for. The physics of this is still wrong."
- **Additions without a job:** "you just put a bunch of things on the Moon. Is that realistic? Is that what the goal is?" Every addition must show what its line says.
- **Drifting away from the plate:** Dec 8, render 56 looked "more animated and less realistic". Realism comes from keeping the agency plate's own pixels and adding only what is physically right.
- **Cost:** one bespoke shot took about 2,000 lines of settings, 56 renders and pixel-level review rounds. For the pool, each skill becomes a small reusable recipe with a few parameters, judged at phone level, with one re-render at most.

## 4. Corrections to `PILOT_V2.md` (Dec 9 draft)

| In the draft | Change | Why |
|---|---|---|
| R5 AI motion, `HF_TOKEN` | Remove | Owner, Dec 9: not used |
| R4 labels pinned to places | Remove the labels. Keep lamps and other physical additions | Settled: no labels |
| R2 Moon turning in space; Moon through its phases | Remove | Rejected Nov 15 and Nov 22 |
| R3 Blender terrain flight over the pole | Don't build it as the main shot. Use an agency plate with physics added (section 3). A pure-render shot goes to the owner as a single sample before any video uses it | Scrapped Nov 23 |
| R2 Earth with NOAA heat data (coral) | Keep, as the globe graphic (NASA/NOAA maps), once per video | Graphic types approved |
| R1 graphics | Keep: thin type over moving footage | Approved |

**Recipes to build instead (one small script each, deterministic, running on GitHub's free machines):**
- **Time of day and light** on an agency plate:
  - day to night or night to day, with a travelling shadow edge;
  - a never-black fill from scattered light and Earthshine.
  - For Moon base 3: lift NASA's black polar footage this way before inventing terrain. Test on one shot first: where the source holds no detail at all, a lifted black reads as flat grey.
- **True sky:** stars, Earth and the Sun at their real positions for the shot's date.
- **Lights and events on tracked objects:** lamps, a rover's headlights, a lander's engine glow. Only where the line needs them.
- **Composite:** a person or object from one agency shot placed into another, lit to match.
- **Data on agency imagery:** for example NOAA heat-stress over NASA's Earth imagery, or a study's own figure as a clipping.
- **Sound:** `sfx.py` events tied to what happens on screen.

Borrow the methods from `tools/shorts-lab/night_fall.py`, but don't import that file whole. Write lean versions into `tools/shorts/`.

## 5. Next steps for the pilot

Who does what is in section 7.

1. **Pipeline chat:**
   - Build the recipes of section 4 as files that `shots.py` calls, plus their gates: never pitch black, no flicker in added light, nothing appearing before its cause.
   - Build the save workflow (section 8).
   - Record each recipe's status in `sections/pipeline.md`.
2. **Space chat:** Moon base video 3 first (agency plates with the light and sky recipes), then videos 2, 4, 5 and 6 redone with the new mix.
3. **Earth chat:** coral reef video 1 first, then videos 2–6.
4. Research, scripts and plans start right away. A video renders once the recipes it needs are marked ready.
5. Until the owner has approved a section's first video, that section renders nothing else. After that, keep going while waiting for verdicts.
6. Once Space and Earth have approved videos, the template is locked and the other four sections get their chats.
7. Report Claude usage per video and any AI spend (expected $0).

## 6. Rules for every chat

- **Standing rules:** follow `CLAUDE.md`. The repository is public. No secrets, no paid services, no model names. Every claim sourced. Times in UTC+1. Show examples first.
- **Usage:**
  - Fresh, small chats; handoffs in repo files, not conversation.
  - Research once per goal.
  - Scripts measure pixels; Claude doesn't. One phone-level review with a light model.
  - Fix the template or a gate, not the single video.
  - Never wait in a chat for a render: GitHub runs it.
- **Branches:**
  - All shorts chats work on `claude/shorts-pipeline`.
  - Run `git pull --rebase` before every commit, commit only the files your chat owns (section 7), and never force-push.
  - `claude/shorts-system` is the lab and Moon base video 1's branch: don't push there.
- **Where to read more:**
  - `SUMMARY.md`: history and verdicts.
  - `RULES.md`: the rules in full.
  - `SCALE_PLAN.md`: method and usage.
  - `PROGRESS.md`: every round.
  - `tools/shorts-lab/README.md`: the lab's tools.
  - The skill's `references/` folder.
- **Historical only:** `DECISION.md`, the AI-motion options of Nov 23.

## 7. How the work is organised (owner, Dec 9)

The owner: "dedicate chats to maybe similar goals vids", "organize it neatly in dedicated sections", and "Make sure its shared memory across chats and every chat knows the deal."

- **Six sections of similar goals**, which share sources and skills:
  - Space;
  - Earth, oceans and climate;
  - Energy and new physics;
  - Infectious disease;
  - Brain, nerves and senses;
  - Medicine and long life.

  Goals and chats are on the board, `docs/shorts/sections/README.md`.
- **One chat, one goal.**
  - A goal's 6 videos are made in one chat, written together so they don't repeat clips or angles.
  - The section's next goal starts in a fresh chat, which reads the section file. That chat is named "Parallax · Shorts · <section> · <goal>" and tagged `parallax-team`, `parallax-shorts` and its section tag.
- **Pipeline chat** ("Parallax · Shorts · Pipeline"):
  - Owns the shared code: template, gates, recipes, workflows, skill.
  - Makes no goal videos.
  - Section chats ask it for changes in their section file.
- **Manager** ("Parallax · Manager", since Dec 10; it replaced the coordinator):
  - Runs every Parallax chat (`docs/CHATS.md`); all shorts chats report to it with `send_message`.
  - Keeps this handbook and the board, and starts and retires chats.
  - Lifts lessons that apply to everyone from the section files into this handbook.
- **Shared memory, in the repo, on `claude/shorts-pipeline`:**
  - This handbook: the deal for everyone.
  - The board.
  - One file per section: its videos and their status, footage found with rights, what worked, needs from the pipeline.
  - `sections/pipeline.md`: recipes and workflows.

  Each chat edits only its own files, so chats never overwrite each other. Before each step, a chat runs `git pull --rebase` to see what the others learned.

## 8. When a video finishes (owner's rules, Dec 9 and 10)

The owner, Dec 9: "once a video finishes i get notfied and if i say its good then we can save it". Dec 10: "just send me the vids done on the manager, let it be there task that they show me the videos and if there are problems etc etc and then if i like the vid then u can start on smth else".

1. **Show it through the Manager.** When a video passes the post-render gate, the chat that made it does not send it to the owner itself.
   - It sends the Manager (`send_message`):
     - the goal, the video number and title, and the length;
     - the render run's id and link (its artifacts hold the MP4 and the contact sheet);
     - every problem a gate flagged or the chat noticed.
   - The Manager fetches the MP4 and sheet and sends them to the owner in the Manager chat (`SendUserFile`, status `proactive`), with one line and the problems in plain words. If it can't fetch them, it gives the owner the run link.
   - The chat sets the video to "sent, waiting for the owner" in its section file.
2. **Nothing is saved before the owner says it's good.** Not stored as final, not counted as done, not published.
3. **Owner says it's good** (to the Manager, which passes it to the chat):
   - The chat saves it: it runs the save workflow, which copies the MP4 to R2 (`renders/short-<goal>-<nn>-<slug>.mp4`).
   - It freezes the plan, adds the clips to the goal's used list, and writes "approved and saved", the time (UTC+1) and the R2 name in its section file.
   - Only then does the chat start its next video. One video at a time per chat.
   - Going live in the Watch tab is a separate go-ahead from the owner, per goal or batch.
4. **Owner asks for changes:** one re-render, shown through the Manager again. If it would need a second, stop and tell the owner why, through the Manager.

