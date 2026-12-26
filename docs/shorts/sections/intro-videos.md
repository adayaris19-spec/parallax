# Intro videos (pilot): notes

Chat: Parallax · Shorts · Intro videos. Started Dec 26 (UTC+1). Reports to the Manager.

**The job (owner, Dec 26):** the Watch feed is paused. Each of the 26 goals gets ONE intro video (12–20 s, 9:16), made once, played at the top of its goal page. Pilot: 3 videos (Moon base, coral reefs, fusion), cap 350 Higgsfield credits (Plus plan, 1,210 a month). Bar: HANDBOOK Dec 14 (huge subject, cinematic light, camera never stops, photoreal, one take).

**Method:** make the opening frame as an image, check it, then animate it as start_image. Compare models on the first goal with 5 s drafts, then use the best quality per credit.

## Goals and the true thing each video shows

Facts are from `setup/goal-why.json` (the app's "Right now" text).

| Goal | Shot | True thing it shows | Caption to add later (sourced) |
|---|---|---|---|
| Moon base | Low drone glide over south-pole regolith to a small shielded outpost; Sun ~2° up, black sky, Earth ~2° wide, low on the horizon | What a base needs: shielding from radiation (regolith mounds), power (a vertical solar mast for the low polar Sun) | "No one has been on the Moon since 1972." (goal-why) |
| Coral reefs | Glide along a shallow reef, living coral giving way to bleached white coral | Bleaching | "Since 2023, heat stress strong enough to bleach coral has hit about 84% of the world's reefs." (NOAA Coral Reef Watch, 2025) |
| Fusion | Inside a tokamak's ring-shaped vessel, plasma glow following the ring | Today's machines make plasma; none sends power to a grid yet | "No machine has yet sent net electricity to a grid." (goal-why) |

## Log

Times are UTC+1. Credits are Higgsfield credits.

- **Prices (Dec 26):** Nano Banana Pro image at 2k: 2. Video per 5 s, 9:16: Seedance 2.6 at 720p is 35 (7 a second); Kling 4.5 Preview at 1080p is 12.5; MiniMax H3 is 10; Seedance 2.6 Flash at 720p and Wan 2.6 at 720p are 7.5 each.
- **Opening frames:** 5 images, 10 credits.
  - Moon v1: good, but Earth came out ~4° wide and too high. A model edit (v2) made Earth bigger and full instead. Fixed by hand for free (v3): Earth shrunk to ~2° and moved down to just above the horizon, lit from the same side as the ground.
  - Coral v1: passed (god-rays, living coral in front, a bleached patch behind).
  - Fusion v1: failed (a straight tunnel with a smoke swirl). v2 passed: a central column, a ring-shaped chamber, soft plasma glow, like real spherical-tokamak camera footage.
- **Model comparison on Moon base (5 s drafts, same frame and prompt):** Kling 4.5 Preview (12.5), Seedance 2.6 (35), Seedance 2.6 Flash (7.5).
  - **Kling 4.5 Preview (12.5):** best. 1080p (1072×1928), a smooth forward glide that keeps the start frame, with fixed hard shadows, no haze, a small Earth, and sharp base detail at the end. Small glyph-like marks on the habitat hatches.
  - **Seedance 2.6 (35):** strong, dynamic motion (it rises from rock level), but 720p at 3× Kling's price, and it ended on the start frame instead of opening on it.
  - **Seedance 2.6 Flash (7.5):** the camera sinks toward the ground instead of travelling; the foreground smears by the end, and the solar mast glows like a lamp.
  - **Choice:** Kling 4.5 Preview at 1080p for all finals (2.5 credits a second; 37.5 for 15 s).

## Finished pilot videos (Dec 26, ~01:50 UTC+1): sent to the Manager, waiting for the owner

All three: Kling 4.5 Preview, 1080p (1072×1928), 24 fps, from the checked opening frame as start_image, one 15 s generation each (37.5 credits). The model adds an ambient audio track (around −27 dB mean); no captions yet. Files are in this chat's `review/final/` (not in git) and on Higgsfield's CDN (links in the Manager message).

| Goal | File | Length | Credits (frame + video) | Own read and known problems |
|---|---|---|---|---|
| Moon base | `moon_base_intro_v1_12s.mp4` (trimmed from the 15 s original, audio removed: no sound in a vacuum) | 12 s | 2 + 37.5 (+ a share of the drafts) | One glide to the shielded habitat, past the solar mast, ending on two astronauts, a crater and Earth. Black sky, no haze, hard shadows. Problems: Earth grows from ~2° to ~3° as the camera moves (the model zooms); shadow directions drift a little mid-shot; the habitat hatches have small glyph-like marks; lamp light on sunlit ground is not physical. Cut at 12 s because the original's last 3 s drift onto empty ground |
| Coral reefs | `coral_reefs_intro_v1.mp4` | 15 s | 2 + 37.5 | The best of the three: a tilt down from god-rays, a glide over living table and staghorn coral with fish, into a field of bleached white staghorn. Natural underwater colour. Problem: the ambient audio is model-made |
| Fusion | `fusion_intro_v1.mp4` | 15 s | 4 + 37.5 | Orbits a spherical tokamak's central column with the plasma ring glowing along the divertor and the walls; steady geometry. Problems: it reads closer to MAST-style machines than to ITER; the glow is evenly pink, while real visible-light images vary more |

**Spend:** 177.5 credits in all (images 10, drafts 55, finals 112.5). Balance 1,210 → 1,032.5.

**Lessons:** make the frame first and fix it by hand when only one object is wrong (a model edit made Earth worse). Kling 4.5 at 1080p keeps the start frame, moves smoothly and is the cheapest at good quality; ask for 15 s and trim. Over 15 s, Kling tends to keep travelling past the subject, so end the prompt on the subject or plan a trim.

## Owner's verdict on v1 (Dec 26, via the Manager)

The quality is "really, really good", but the videos fail as intros: "I'm just looking at pretty things… there's no plot line… nothing really happening… it doesn't really tell me why I should care." The Moon base video had no sound. Retry all 3 within the pilot cap.

**The rule from now on:** each intro is a 3-beat micro-story inside ONE continuous move, and the goal's real blocker happens on screen as an event:
1. **Hook (0–4 s):** the dream and the stakes.
2. **Obstacle (4–11 s):** the blocker from the app's data (`nodes` table, the goal's first-level blockers).
3. **Turn (11–18 s):** what people are doing, how close we are, an open question.

Plus a score, and narration in Kokoro am_michael at speed 1.12 with captions and an "AI-generated" label. The narration and captions carry the facts, never the model.

## v2 (Dec 26, ~02:15 UTC+1): sent to the Manager

Method: one Kling 4.5 Preview 16 s clip per goal (1080p, 40 credits), with the timed beats written in the prompt and a score asked for in the prompt. The model hit the events but not always on time, so I retime the clip for free: a speed ramp in `tools/intro-videos/assemble.py`. That script also mixes the voice over the model's score (ducked) and burns in the captions (template style) and the label. Loudness is −16 LUFS. Each line was checked with faster-whisper small.en: "crewed" came back as "crude" and "Then night" as "The night", so both lines were reworded.

| Goal | Blocker (app data) | Event on screen | Narration (sources) | Credits | Known problems |
|---|---|---|---|---|---|
| Moon base | b3 "Power through the lunar night" | Sunlit base, then night sweeps over it; the panels go dark and the lamps dim. The clip is ramped 1.5× then 0.75× so night lands under its line | "A base on the Moon would run on sunlight. / Then the long night comes, about fourteen days, and the panels go dark. / Small landers survived it by shutting down. / No base with people inside has ever made it through one." (nodes b3.1; Song Lei 2025, doi 10.1177/16878132251362316; Landis 1989 NASA) | 40 (reused the v1 frame) | The lamps only dim at the end and don't go out; the last 0.75× part is slightly soft (blended frames); the score is model-made |
| Coral reefs | b1 "Corals that survive hotter oceans" | A thriving reef, then a heatwave turns it white as the camera glides; a few corals still have colour at the end | "Coral reefs shelter about a quarter of all ocean life. / Since 2023, bleaching heat has hit about 84% of them. / Scientists are breeding corals that handle heat better. / Can they keep up?" (goal-why; NOAA Coral Reef Watch 2025; Humanes et al. 2024, Nat Commun, doi 10.1038/s41467-024-52895-1) | 2 + 40 | "Bleaching heat" shortens "heat stress strong enough to bleach coral"; the bleaching is a time-lapse simplification (real bleaching takes weeks) |
| Fusion | b1 "Sustained net energy from the plasma" | A dark chamber; the plasma ignites (4 s), burns, flashes and collapses (~12 s); back to dark | "Fusion, the power source of the Sun, can happen in machines like this. / But none has yet made more fusion energy than the heat put in. / The machines built to pass that line are still under construction." (nodes b1.1: no magnetic machine past breakeven; SPARC and ITER still being built; Creely 2020, doi 10.1017/s0022377820001257) | 2 + 40 | The video's machine is a generic spherical tokamak; "none" means magnetic machines (laser fusion at NIF reached ignition, and the line doesn't claim otherwise); real disruptions last milliseconds; a 2.3 s hold on the dark chamber at the end |

**Spend for v2:** 124 credits (2 frames at 4, 3 clips at 120). **Pilot total:** 301.5 of 350. Balance 1,032.5 → 908.5.

**Lessons:** write the beats with seconds in the prompt, then retime in assembly rather than regenerate. Kling ignores exact timings but does stage events in order. Asking for "score only, no sound effects" in the prompt gave a usable score for the Moon.

**Reuse:** `tools/intro-videos/` has `tts.py` (Kokoro voice lines from `lines.json`), `assemble.py` (retime, mix, captions, label; per-goal timings in PLANS, RETIME, TAILS and PHR) and `lines.json`. Word timings come from faster-whisper small.en.

## Batch 2: 5 new intros (Dec 26, ~02:45 UTC+1): sent to the Manager

One 15 s Kling 4.5 clip each (1080p, 37.5 credits) from a checked Nano Banana Pro frame (2 credits). Each has its own camera move. Same assembly as v2, plus a stronger "AI-generated" label: the old one vanished on sand. Narration is in `tools/intro-videos/lines-batch2.json`; every line was checked with whisper.

| # | Goal (section) | Camera move | Blocker (nodes) | Event on screen | Narration sources | Known problems |
|---|---|---|---|---|---|---|
| 1 | Mars (Space) | First-person fall beside the entry capsule | b1.1 landing 20+ t payloads | Plasma entry, the heat shield drops (~6 s), braking rockets fire and kick up dust (~11 s) | goal-why ("No human has travelled farther than the Moon"); b1.1 (heaviest landings ~1 t; parachutes don't scale) | The lander design is invented; it ends before touchdown |
| 2 | Clean water (Earth) | Rising crane and pull-back reveal | b2.1 a cheap household filter | One jerrycan by a muddy hole, then a queue of cans and walkers, then a vast dry plain | WHO/UNICEF 2022 (2.2 billion); b2.1 (clay pot filters: most bacteria, too few viruses; better ones unproven in homes) | The cans form a neat spiral that looks staged; the "diarrhoea" line was cut for length |
| 3 | Malaria (Infections) | Locked off | b3.1 insecticide resistance | A mosquito on a treated net, unharmed; three more land | WHO World Malaria Report 2024 (~600,000 deaths in 2023, most children under five); b3.1 (resistance; newer PBO and chlorfenapyr nets work better) | The mosquitoes read as dark silhouettes; "unharmed" is implied, not shown |
| 4 | Alzheimer's (Brain) | Orbit around a neuron | b3.1 drugs only slow decline | Plaques grow, the antibody drugs swarm in and break them up, the neuron still dims | WHO 2021 (57 million); b1.1 and b3.1 (lecanemab and donanemab slow early decline by about a quarter to a third; none stops it) | A stylised science visualisation; the orbit is subtle |
| 5 | Cancer blood test (Medicine) | Tracking alongside the blood flow | b1.1 a faint signal | Passes a tumour on the vessel wall that sheds a few gold DNA pieces, which get lost among the rest | WHO 2020 (10 million a year; most cancers have no screening test); b1.1 (a stage I tumour: a few DNA pieces per tube); b1.2 (no trial has yet shown lives saved) | Gold strands already appear briefly before the tumour |

**Spend for batch 2:** 197.5 credits (5 frames at 10, 5 clips at 187.5) of the 230 cap. Balance 908.5 → 711. All of it is Higgsfield credits; no other cost.

## Owner on batch 2 (Dec 26): "amazing. Let's keep going."

The remaining 18 go in batches of 6, sent to the Manager as each batch is done. Keep the camera varied, with no move repeated by neighbouring goals. Keep at least 60 credits for the end-of-run fixes.

**Budget math (Dec 26, before batch 3):** 711 credits for 18 videos with a 60 reserve. At 39.5 each, that runs out after ~16 videos, so the clips are now **13 s (32.5) + frame (2) = 34.5 each**: 621 for 18, about 90 left. The narration is cut to 3 lines (~11–12 s of speech).

**End-of-run fix list (if credits remain):** OG3 second pass (Moon base, Coral, Fusion: less forward motion, Moon lamps fully out, soft ending); Clean water re-do (the staged-looking jerrycan spiral); Spinal cord (batch 3: the camera barely moves and nothing happens until the stimulator lights).

**Tools:** `assemble.py` now auto-splits captions for lines without a hand-set PHR entry, using balanced phrases, breaks after commas and full stops, and no small word at a break.

## Batch 3 (Dec 26, ~03:10 UTC+1): sent to the Manager

13 s Kling 4.5 clips. Narration: `tools/intro-videos/lines-batch3.json`.

| Goal | Move | Blocker (nodes) | Event | Sources | Known problems |
|---|---|---|---|---|---|
| HIV | Push-in | b1 the hidden reservoir; b1.1 | Drugs wash the virus away, one resting cell keeps a hidden glow, then virus bursts out of it | UNAIDS 2023 (40 million; daily pills for life, it comes back); b1.1 (tests can't find every intact copy) | The push-in is gentle |
| Spinal cord | Sideways dolly (barely moves) | b4.1 epidural stimulation | Signals stop at the scar; the stimulator pulses and the fibres below flicker | WHO 2024 (15 million; no repairing treatment); b4.1 (stimulators help some stand and take steps; results vary) | Weakest of the batch: near-static until ~8 s (first 8 s sped up 1.3×); on the fix list |
| Grid storage | Locked time-lapse | goal-why; b6.1 | Sunset; the wind stops and turbines halt; the gas plant fires up | goal-why (cheapest power; weather; grids lean on gas and coal) | none noted |
| Carbon removal | Crane pull-back | goal-why; b2.1 | A direct air capture plant shrinks to a speck on a vast plain | Global Carbon Project (~40 Gt CO2 a year); IPCC (billions of tonnes to remove); goal-why (today's removal is a tiny fraction) | The distant industry plumes came out faint |
| Type 1 diabetes | Orbit | b2, b5.1 | Immune cells darken the islet; new glowing cells arrive and are surrounded | T1D Index 2021 (8 million); b5.1 (replacement cells freed some from insulin, but need risky immune drugs) | none noted |
| Quantum computing | Vertical descent | b1.1, b4.1 | Down the cryostat to a chip whose qubits flicker red with errors | goal-why; b4.1 (no quantum chemistry run has beaten classical methods) | The cryostat is a side view rather than straight down; sped-up ramp |

**Spend for batch 3:** 207 (6 frames at 12, 6 clips at 195).

## Batch 4 (Dec 26, ~03:25 UTC+1): sent to the Manager

13 s Kling 4.5 clips. Narration: `tools/intro-videos/lines-batch4.json`. Lines now default to automatic timing (one after another from 0.3 s; the end freeze is sized to fit). The speech check caught "sight" heard as "sites", "WHO" read as the word "who", and "crack" heard as "cracked"; all reworded.

| Goal | Move | Blocker (nodes) | Event | Sources | Known problems |
|---|---|---|---|---|---|
| Tuberculosis | Pull-back | b2.1 the 4-month cure; persisters | Drugs kill most bacteria; a few slow-growing rods survive and spread | WHO Global TB Report 2024 (1.25 million deaths in 2023); b2.1 (shortest proven cure ~4 months; persisters) | none noted |
| Feeding 10 billion | Aerial drift | b1.1 yields | The forest edge is cleared into crop plots | FAO 2024 (700+ million hungry in 2023); Our World in Data (farming uses ~half of habitable land); b1.1 (smallholder yields barely rose 2008–2019) | The "yields" line has no visual of its own |
| Restoring sight | First-person dive | b3.1 implant resolution | Into the retina: light cells, a dead patch, an implant chip sparking | Lancet Global Health 2021 (43 million blind); goal-why; b3.1 (no implant gives reading- or face-level sight) | The cells don't clearly die on screen |
| Solid-state batteries | Locked macro | b2.1 dendrites | A lithium spike grows through the solid layer and sparks | goal-why; b2.1 (no fix lasts a car battery's lifetime) | Lab background (wall sockets) is plain |
| Lab-grown organs | Orbit (subtle) | b2.1 reseeding | A heart scaffold in a bioreactor turns pink only in patches | HRSA (100,000+ waiting in the US; ~17 die a day); b2.1 (can't refill scaffolds with enough cells) | The orbit is hard to see |
| Clean air | Tracking | b3.1 clean stoves | The street disappears into thickening smog, then homes | WHO (99% breathe air above guidelines; 6.7 million early deaths a year); b3.1 (clean stoves exist; many can't afford fuel) | Cooking smoke isn't distinct |

**Spend for batch 4:** 207 (6 frames at 12, 6 clips at 195).

## Batch 5 (Dec 26, ~03:35 UTC+1): sent to the Manager. All 26 goals now have an intro

13 s Kling 4.5 clips. Narration: `tools/intro-videos/lines-batch5.json`. "COVID-19" came out garbled in the voice, so the line says "COVID".

| Goal | Move | Blocker (nodes) | Event | Sources | Known problems |
|---|---|---|---|---|---|
| Brain implants | Push-in | b1.1 signal stability | Strong signals from the array, then scar tissue covers it and they fade | goal-why (millions paralysed or without speech; implants let a few trial volunteers type and talk); b1.1 (signals often fade within months to years) | The frame is a whole brain (2nd try); the signals look like stylised lightning |
| Desalination | Rising crane | goal-why (energy cost) | From the brine plume up to the plant on a vast desert coast | Mekonnen & Hoekstra 2016 (~4 billion face severe water shortage at least a month a year); goal-why (energy-hungry, too expensive for many) | none noted |
| Depression | Locked time-lapse | b3.1 no predictive test | An empty bedroom over days; pill bottles pile up; the curtain opens briefly, then closes | WHO (~280 million); goal-why (many don't improve on first treatments); b3.1 (no test predicts response) | Mood shown only through objects (no people) |
| Superconductors | Orbit (subtle) | b5.1 | The nitrogen fog boils off and the levitating magnet drops | goal-why (MRI and fusion magnets; deep cooling); b5.1 (nothing superconducts at room temperature and normal pressure) | The orbit is subtle |
| Slowing aging | Tracking (barely moves) | b3.1, b4.1 | A row of healthy cells turns grey as senescence spreads | goal-why; b3.1 and b4.1 (no large trial has proven a drug slows human aging) | The camera barely tracks |
| Pandemics | Descent | b1.1, b3.1 | Descending over a city at night to the wastewater plant | b3.1 (home tests took most of a year during COVID); b1.1 (cities test sewage for known viruses; a new germ within days is unproven) | The red spread is faint; loudness −17.3 LUFS |

**Spend for batch 5:** 209 (6 frames plus 1 retry at 14, 6 clips at 195). **Balance 88** (reserve kept: ≥ 60).

**End-of-run fix list (88 credits ≈ 2 clips):** OG3 second pass (Moon base, Coral, Fusion), Clean water spiral, Spinal cord (static). The weaker camera moves to consider later: Slowing aging, Lab-grown organs, Superconductors.

## Rule for medical goals (owner, Dec 26, after batch 4: "good… keep going")

The intros set inside a cell or the body (HIV, Alzheimer's, type 1 diabetes, cancer blood test, tuberculosis, restoring sight) are fine and stay, but they are the most repetitive. **For medical goals from now on, prefer human-scale or world-scale scenes:** a lab, a clinic, a city, a person seen at a distance, or the object itself. Use the microscopic view only when nothing else can show the blocker.

- Batch 5 (already paid for when this arrived): **Slowing aging** is a cell interior, so it goes on the fix list. Brain implants is at organ level (an array on the brain surface), not inside a cell.
- **Budget note (Manager, Dec 26):** all 26 goals came first; the OG3 and Clean water re-dos wait for next month's credits. All 26 are done with 88 left.
- **Fix list for next month:** OG3 second pass (Moon base, Coral, Fusion); Clean water (staged can spiral); Spinal cord (static); Slowing aging (cell interior, camera barely tracks); weaker moves on Lab-grown organs and Superconductors.

## Desalination and Depression redone (Dec 26, ~03:50 UTC+1): sent to the Manager

Owner: "those are just literally still frames and they're just zooming out." The reserve was lifted for these two (cap 80). Fix: real motion in the scene, prompted explicitly, and checked frame by frame (mean frame-to-frame difference over time) before counting.

- **Desalination v2** (32.5; the original frame reused, because a new dusk frame was flagged by the safety filter and not charged): a low fast pass over the churning brine jet and plume, over the steaming pipes, then sunset with the plant and power lines lit. Motion is high all the way through.
- **Depression v2** (2 + 32.5; new frame with an untouched plate, pills and a phone): the camera drifts in from the doorway, daylight sweeps the room, the phone lights up again and again at night, clothes pile up. Problem: the dark middle (~4.5–9 s) is calm apart from the phone flashes.
- **Spend:** 67 credits. Balance 88 → 21.

**Lesson:** prompts must name what moves in the scene (water, light, objects), not just the camera, or Kling returns a slow zoom on a still.
