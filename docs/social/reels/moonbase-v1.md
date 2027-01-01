# Moon base v1: "What if" 3D Reel: "Could we live on the Moon?" (beat sheet, step 1)

Written Jan 1, 2027 (UTC+1) by the chat "Parallax · Social · Reel: Moon base". This is step 1 only: the story, the sources, the camera plan and three low-sample stills. Nothing is rendered in full, nothing is posted. The full render waits for the Manager's go, after the owner approves the story template on the asteroid Reel (v8).

Style reference: astry.studios, "Could We Build A Bridge to Mars?". Pipeline: the v7 Blender pipeline (`tools/social-render/whatif.py` + `whatif.mjs`). The new scene is `tools/social-render/moonbase.py`.

## QA ruling (Jan 1, 2027): GO after these fixes, all applied here

1. Beat 7 now says "first **crewed** landing since 1972" (robotic landers have touched down since then); the caption says "first crewed Artemis landing".
2. Post #369's only source is a preprint: the caption marks it "(Abbott et al., 2026, preprint)".
3. The caption says "Part of Shackleton crater's rim is real NASA LOLA topography; the rest is modelled."
4. Beat 4 is now "So the idea: build with what's there." (from `goals.why`). It's still the first line to cut if the track runs long.
5. Beat 5 shows the real lab (blocks on a bench, the water rig in a chamber), not the Moon. If the printer ever appears on the rim, it needs "Concept" on screen the whole time it's visible.
6. The crater shot's floor is lifted by fill light, so it's never described as what the floor really looks like.

## Manager's calls (Jan 1, 2027)

- **Printer:** don't show lab results as if they were on the Moon. Either put "Concept" on screen in beat 5, or show the real lab (blocks on a bench) and keep the Moon scene for the base idea only. To be settled with QA.
- **Model:** fix the toy-looking printer or drop it.
- **"Since 1972":** the Apollo 17 page is added (see the sources).
- **The "0 of 26" card stays:** honest status is the point.
- **Render:** under 3 hours (fewer samples plus denoise, reuse frames). The full render waits for the Manager's go.

## The story in one line

Open on a question (Could we live on the Moon? Nobody has been there since 1972), stack up three problems that get harder (a 354-hour night, water nobody has measured, no building material), turn on "but": people are already solving them in the lab, then rise to the payoff that answers the opening: four astronauts flew around the Moon in April 2026, and the first crewed landing since 1972 is planned for 2028. The loop closes twice: "since 1972" comes back in the last line, and the camera that started on Earth looking at the Moon ends on the Moon looking at Earth.

This answers the owner's note on v7 ("left me on a cliffhanger", more build-up and excitement): the stakes rise over three beats before the turn, and the last line is an answer, not a question.

## Beats as rendered (29.8 s of scene + 2.2 s goal card = 32.0 s)

Measured from the voice (Kokoro am_michael, speed 1.12). The QA-approved lines ran 35.9 s, so they were trimmed to fit; QA approved the trims (marked ✂) on Jan 1, with the tense fix in beat 5.

| # | Time | Beat | Narration (captions show the same words, with digits) | Source |
|---|---|---|---|---|
| 1 | 0.30–4.38 | Hook | "Could we live on the Moon? No one's been there since 1972." | `goals.why.today` (goal 2); NASA Apollo 17 page |
| 2 | 4.60–8.45 | Stakes 1: the night | "First, the night. It lasts about 354 hours." ✂ dropped "and batteries struggle in the cold" | `posts` #7 |
| 3 | 8.70–13.98 | Stakes 2: water | "Then, water. There may be ice in craters that never see sunlight. Nobody knows how much." | `posts` #9; NASA Moon water and ices page |
| 4 | — | Stakes 3 | ✂ cut, as planned if the track ran long ("So the idea: build with what's there.") | — |
| 5 | 14.20–20.78 | Turning point | "But in labs, water's been pulled from fake icy Moon soil, and lasers have turned fake soil into blocks." ✂ reworded: dropped "it's already started" and "and cleaned"; "fake soil" is the same fake Moon soil; "have turned" per QA (one lab study, not routine practice) | `posts` #8 (LUWEX, DLR 2025) and `posts` #369 (Abbott et al., 2026, preprint) |
| 6 | 21.00–24.80 | Rise | "In April 2026, four astronauts flew around the Moon." | `promises` #10; NASA Artemis II page |
| 7 | 25.00–29.53 | Payoff | "The first crewed landing since 1972? Planned for 2028." ✂ reworded as a question and answer; still "crewed" and "planned" | `promises` #10; NASA Artemis page |
| card | 29.8–32.0 | Goal card (2D) | (no narration) | Live read, see below |

About 60 words of narration.

**Wording rules kept:** "may be ice", "planned for 2028" (not "will"), "fake Moon soil" and "in labs" (the qualifiers stay), no computed numbers or percentages, "about 354 hours" as the post says it.

### NASA primary pages (checked Jan 1, 2027)

- **Artemis II** (nasa.gov/mission/artemis-ii/): launched April 1, 2026, splashdown April 10, 2026; crew Reid Wiseman, Victor Glover, Christina Koch and CSA's Jeremy Hansen; the page title is "NASA's First Crewed Lunar Flyby in 50 Years". Supports beat 6.
- **The 2028 landing** (nasa.gov/humans-in-space/artemis/): "NASA's first crewed Moon landing under the Artemis program will take place in 2028" (Artemis IV); Artemis III is a 2027 docking test in low Earth orbit. NASA writes "will"; we say "planned", per the rules. Supports beat 7.
- **Ice in dark craters** (science.nasa.gov/moon/moon-water-and-ices/): "water ice could stick to the bottom of craters on the Moon that never receive light from the Sun"; an image caption places Shackleton "in a permanently shadowed region". Backs beat 3 and the choice of Shackleton.
- **"Since 1972"** is from our `goals.why`, and backed by NASA's Apollo 17 page (nasa.gov/mission/apollo-17/): "The Apollo Program's last lunar landing mission"; launch "Dec. 7, 1972", splashdown "Dec. 19, 1972"; Cernan was "the last person to leave his footprints on the surface of the Moon".

## Scenes as rendered: four segments, three short dissolves

The camera is continuous inside each segment. Between them are 0.4 s dissolves, because the segments work at different scales (the globe, 100 m units on the terrain, metres in the lab). This is a change from "no cuts" in the first outline. "Animation · not to scale" stays beside the corner logo the whole time.

| Segment | Time | Scene | Camera |
|---|---|---|---|
| A | 0.0–9.0 | Above Earth's limb, the Moon ahead; the Moon grows; the camera skims its day side, crosses the terminator into night, and comes over the south pole (which sits on the terminator) | Rises off Earth, a long approach, then a low orbit from day into dark, ending looking down at the pole |
| B | 8.6–14.5 | Shackleton from high above (real LOLA heights, the rest modelled): the lit rim ring around a black bowl; down into the bowl | Descends from about 34 km, swings round over the lit west rim, then drops into the dark floor |
| C | 14.1–21.0 | The lab on Earth (QA ruling): a vacuum chamber with a tray of frosty fake icy soil seen through its port, then a laser gantry printing a course of blocks, the melt pool glowing | Pushes in on the chamber port, then tracks right along the bench to the laser, ending close on the melt pool |
| D | 20.6–29.8 | Shackleton's sunlit rim at ground level: Orion (simplified) crosses high in the sky, then Earth low on the horizon | Tilts up to follow Orion, comes down to the horizon, then pushes in on Earth (a lens zoom, 24 → 85 mm) |

**Honesty notes (for QA):**
- Beat 5 (settled by QA and the Manager): both results were lab tests on Earth with fake Moon soil, so the beat shows the real lab (blocks on a bench, the water rig in a vacuum chamber), not the Moon. The printer isn't shown on the rim; if it ever is, "Concept" stays on screen the whole time it's visible.
- Orion in beat 6 is simplified, and it's drawn passing close and low overhead for the camera. Artemis II's real flyby went round the far side, thousands of kilometres up, not over the south pole. It is shown as "around the Moon", not its true path.
- The lab in segment C is a simplified stand-in for the two rigs (LUWEX's vacuum chamber, Abbott et al.'s 2 kW laser printer); it is not a model of either.
- Shackleton's west rim and inner wall are real LOLA laser-altimeter heights at 5 m per pixel (a 16 × 16 km patch). The rest of the crater beyond the patch is modelled from its size and depth so that its far rim casts the real shadow; the hills beyond are procedural. Small craters and grain under 5 m are procedural bump.
- The sun's elevation (1.5°) is realistic for the pole; its azimuth is chosen, per shot, where the LOLA horizon lets it through. Shadowed ground is lifted by a faint fill so it reads as very dark, not as a black screen (real permanently shadowed floors are far darker).
- Earth in still 3 is at its true distance and apparent size (about 1.9°). Its direction from the pole (low, toward the near side) is approximate.
- Earth and the Moon in still 1 are far too close together (not to scale, labelled).

## v2: the detail pass (owner asked for more detail; story, captions and timing unchanged)

Stills: `docs/social/reels/moonbase-v2-stills.jpg`. What changed, and what's real:
- **Shackleton and all the land around it are real NASA LOLA heights:** the 20 m PDS south polar map `LDEM_875S_20M` (87.5° S to the pole; `height = DN × 0.5` m, polar stereographic, verified against the 5 m Site04 patch to within about 3 m) around the 5 m patch. The modelled far rim and procedural hills from v1 are gone.
- **Boulders** on the crater floor and the rim are procedural (LOLA can't resolve objects this small), sitting on the LOLA surface.
- **The Moon globe** has true-scale LOLA relief (`ldem_16`, not exaggerated) as geometry, and the 16k LROC colour map (`lroc_color_poles_16k.tif`, SVS 4720).
- **Earth's open** is lit on its day side. The Moon is turned with the flight path so its south pole still sits on the terminator.
- **Orion** is a real-size simplified model (crew module with heat shield, adapter, service module with the main engine and auxiliary thrusters, four three-panel wings, about 19 m tip to tip). It passes close to the camera; not its real path.
- **The lab** gets worn steel, a vacuum gauge, hoses and cables, an optical breadboard, frost on the sample, printed-layer texture on the blocks, a faint glow around the beam and lights in the room behind. It is still a simplified stand-in for the two rigs.

The v2 caption (QA, Jan 1) is in the Caption section. The fill light stays in the honesty notes: the shadowed crater floor is lifted, so it's never described as what it really looks like.

## The full render (v1)

- `python3 tools/social-render/moonbase.py <tex dir> <frames>/A --seg A --samples 8`, the same for B, C and D, then
  `KOKORO_DIR=<dir> node tools/social-render/moonbase.mjs <frames> <out dir> --card card.json`, which writes `social-moonbase-v1.mp4`.
- Cycles on CPU, 8 samples with adaptive sampling, OpenImageDenoise, motion blur, persistent data (the terrain is built once per segment).
- Frame re-use: from 26.2 s the camera only zooms, so one plate is rendered at 85/60 of full size and each frame is a centre crop of it, scaled down (never enlarged). That saves 87 frames.
- The dissolves are blends of the overlapping frames (`moonbase.mjs`).

## The goal card (2D overlay, 2.2 s)

Read live from Supabase (read-only SELECT through the Management API) right before the render. Today's read, Jan 1, 2027:

    GOAL
    A permanent human base on the Moon
    0 of 26 problems solved · as of Jan 2027
    Artemis II flew 4 astronauts around the Moon · Apr 2026
    Tracked on Parallax · @parallaxprogress

- Query: `select g.name, count(*) filter (where n.parent_key is not null) total, count(*) filter (where n.parent_key is not null and n.status='solved') solved from goals g join nodes n on n.goal_id=g.id where g.slug='moon-base' group by g.name` → "A permanent human base on the Moon", 26, 0. Of the 26: 25 in progress, 1 blocked ("Agree on international rules for using lunar sites and resources").
- The milestone line is `promises` #10's verdict (Artemis II, 1–10 April 2026). An alternative, more recent milestone: `posts` #463, "NASA moves Artemis III rocket stack to Pad 39B for tanking test" (Dec 28, 2026, NASA blog).
- **For the Manager / owner:** "0 of 26 problems solved" is honest but blunt. It follows a payoff about a planned landing, so it reads as "the work ahead", not as a failure, but the owner should see it before the render.

## 3D assets (all NASA, public domain)

| Asset | File | Source |
|---|---|---|
| Moon colour | `lroc_color_poles_8k.tif` (8192 × 4096; the version with filled poles) | NASA SVS 4720, CGI Moon Kit (LRO LROC WAC) |
| Moon relief | `ldem_16.tif` (16 px/degree, km, float) | NASA SVS 4720, CGI Moon Kit (LRO LOLA) |
| Shackleton rim | `Site04_final_adj_5mpp_surf.tif` (3200 × 3200, 5 m/px, metres, south polar stereographic) | NASA GSFC PGDA product 78, "High-Resolution LOLA Topography for Lunar South Pole Sites" (Barker et al., 2021) |
| Earth | `flat_earth_Largest_still-0330.jpg` (8192 × 4096) | NASA SVS 3615 (Blue Marble; "courtesy of Reto Stöckli, NASA/GSFC"). Its south polar band has an artefact; both shots keep it out of view |
| Stars | `starmap_2020_4k.exr` | NASA SVS 4851, Deep Star Maps 2020 |
| Printer, blocks, Orion | procedural models | ours (simplified, labelled an animation) |

Still to add for the full render: the Black Marble city lights (as in v7) for Earth's night side in beat 1, and a simplified Orion for beat 6.

## The stills (step 1 proof, 16 samples, 1080 × 1920)

`docs/social/reels/moonbase-v1-stills.jpg`: still 1 (beat 1, ~1.5 s), still 2 (beat 3, ~10.5 s), still 3 (beat 5, ~18 s). Made with:

    python3 tools/social-render/moonbase.py <tex dir> <out dir> --shot space|crater|rim --samples 16

Render time on this machine (4 CPU cores): 22 s (space), 41 s (crater) and 45 s (rim) a still at 16 samples, plus scene load. A full 30 s Reel at 24 fps is 720 frames, so about 6–9 hours at 16 samples with motion blur: about 3× v7. The full render may need a lighter terrain mesh in the far shots, or running the render in the GitHub job in parts.

**What the stills show, and what's still weak:**
- Still 1 works: Earth's curve, the Moon ahead, a clean start for the flight.
- Still 2 reads as a dark bowl under a glowing rim, with a small crater on the floor. The lit band is flat white at 16 samples and wants more texture; the foreground is very dark by design (the "never sees sunlight" beat).
- Still 3 has the idea (the wall, the beam, Earth over the rim) but the printer looks like a blocky toy: it needs a real model, and the blocks need sintered texture and edge wear. The foreground ground is too dark. These are the first things to fix before a full render.
- The owner rejected "blocks"-looking animation in November (`docs/shorts/SUMMARY.md` §3). Still 3 is at risk of that; stills 1 and 2 aren't.

## Caption (draft)

"Could we live on the Moon? No one has been there since 1972. A lunar night lasts about 354 hours, and there may be water ice in polar craters that never see sunlight, though how much is still unknown. In labs, researchers have pulled water from fake icy Moon soil and cleaned it, and printed solid blocks from fake Moon soil with a laser (Abbott et al., 2026, preprint). In April 2026, Artemis II flew four astronauts around the Moon. NASA plans the first crewed Artemis landing for 2028. Animation, not to scale. Shackleton crater's shape is NASA LOLA topography; its boulders, the lighting, Orion's path and the lab are animation. Sources: NASA; DLR (LUWEX, 2025); Abbott et al., 2026; Song Lei et al., 2025. Textures and heights: NASA LOLA (PDS, PGDA) and LROC (CGI Moon Kit), Blue Marble, Deep Star Maps."

(v2 caption, per QA on Jan 1. The v1 line "Part of Shackleton crater's rim is real NASA LOLA topography; the rest is modelled" is retired.)
