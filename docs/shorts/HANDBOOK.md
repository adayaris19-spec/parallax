# Shorts handbook (Dec 9, 2026)

For any chat working on Parallax's short videos. Read this first. Where an older plan differs from it (including `PILOT_V2.md` as written on Dec 9), this handbook wins until the owner says otherwise. Times are UTC+1.

## 1. Where things stand (Dec 9, evening)

- **Moon base video 1** (the one-take night reel):
  - Locked at render 57 on Dec 8.
  - Owner, Dec 9: "Overall its good just needs to realism earlier videos had along with attention to detail."
  - A final version (render 58) is being made in the original video chat ("Parallax short-form video"), on that chat's own machine. Its NASA source, astronaut cut, caches and star catalogue exist only there.
  - No other chat works on this video or edits its files (`tools/shorts-lab/night_fall.py`, `tools/shorts-lab/specs/night_v20_one.json`).
- **Pipeline** (branch `claude/shorts-pipeline`, skill `.claude/skills/parallax-shorts/`):
  - What's built: plan format, footage fetcher, voice with word check, auto-framing, pre-render gates and footage sheet, shot renderer, post-render gate and contact sheet, and the GitHub render workflow (up to 20 videos at once, free).
  - Pilot 1 (agency footage only): coral 1 and Moon base 2, 4, 5 and 6 pass every gate. Moon base 3 (polar ice) was not made: NASA's south-pole footage is 26–79% pure black.
- **Owner's verdict on pilot 1** (Dec 9): "I thought we agreed that these videos will not be fully published footage but also our own footage that we create here so that it has greater relevance and sense of story telling?" The six videos are to be redone with a mix of agency footage and our own.

## 2. Owner's decisions, newest first (don't re-ask)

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

1. Rewrite `PILOT_V2.md` from sections 3 and 4. Tell the owner the corrected plan in at most 8 lines, then start building. The owner already said "Build straight away".
2. Build the recipes above as a layer that `shots.py` calls, plus their gates (never pitch black, no flicker in added light, nothing appearing before its cause).
3. Make two videos first: **Moon base 3** and **coral 1** (the most of our own imagery). Run the gates, render each once, and send the owner each MP4 with its contact sheet.
4. After the owner's verdict, make Moon base 2, 4, 5 and 6 the same way. Then lock the template.
5. Then fan out: one fresh worker chat per batch of goals, each starting from this handbook and the skill.
6. Report Claude usage per video and any AI spend (expected $0).

## 6. Rules for every chat

- **Standing rules:** follow `CLAUDE.md`. The repository is public. No secrets, no paid services, no model names. Every claim sourced. Times in UTC+1. Show examples first.
- **Usage:**
  - Fresh, small chats; handoffs in repo files, not conversation.
  - Research once per goal.
  - Scripts measure pixels; Claude doesn't. One phone-level review with a light model.
  - Fix the template or a gate, not the single video.
  - Never wait in a chat for a render: GitHub runs it.
- **Branches:** `claude/shorts-pipeline` is the pipeline's. `claude/shorts-system` is the lab and the Moon base reel's: don't push there.
- **Where to read more:**
  - `SUMMARY.md`: history and verdicts.
  - `RULES.md`: the rules in full.
  - `SCALE_PLAN.md`: method and usage.
  - `PROGRESS.md`: every round.
  - `tools/shorts-lab/README.md`: the lab's tools.
  - The skill's `references/` folder.
- **Historical only:** `DECISION.md`, the AI-motion options of Nov 23.
