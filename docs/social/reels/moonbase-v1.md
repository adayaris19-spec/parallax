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

## Beats (28.0 s of scene + 2.2 s goal card = 30.2 s; trimmed to 30 s at assembly)

Timings are estimates for Kokoro am_michael at speed 1.12 (the v7 pace, about 2.6 words a second with pauses). The real line lengths set the final keys, as in v7.

| # | Time | Beat | Narration (captions show the same words, 1–3 at a time, digits as numbers) | Source |
|---|---|---|---|---|
| 1 | 0.0–3.6 | Hook | "Could we live on the Moon? No one's been there since 1972." | `goals.why.today` for moon-base (goal 2): "No one has been on the Moon since 1972." |
| 2 | 3.6–8.2 | Stakes 1: the night | "First problem: the night. It lasts about 354 hours, and batteries struggle in the cold." | `posts` #7 (bottleneck, b3.1): "Lunar nights last about 354 hours, and batteries struggle in the cold" (Song Lei et al., *Advances in Mechanical Engineering*, 2025) |
| 3 | 8.2–13.2 | Stakes 2: water | "Then, water. There may be ice in craters that never see sunlight. Nobody knows how much." | `posts` #9 (setback, b4.1): "Data from orbit point to water in craters that never see sunlight… how much ice there is… still poorly known" (Henderson et al., EPSC 2026) |
| 4 | 13.2–16.0 | Stakes 3: shelter | "So the idea: build with what's there." | `goals.why.changes` ("Using Moon water and soil instead of shipping everything from Earth") and `posts` #369. QA ruling; the earlier "You can't ship a whole city" had no source |
| 5 | 16.4–22.6 | Turning point | "But in labs, it's already started. Water pulled from fake icy Moon soil, and cleaned. Lasers turning fake Moon soil into solid blocks." | `posts` #8 (LUWEX, DLR 2025: "extracts and cleans water from fake icy Moon soil") and `posts` #369 (Abbott et al., Research Square 2026: "Lander-sized laser printer turns fake Moon soil into solid blocks") |
| 6 | 22.6–25.4 | Rise | "In April 2026, four astronauts flew around the Moon." | `promises` #10 verdict ("Artemis II flew four astronauts around the Moon on 1–10 April 2026, without landing"), verdict source nasa.gov/mission/artemis-ii/ |
| 7 | 25.4–28.0 | Payoff | "And the first crewed landing since 1972 is planned for 2028." | `promises` #10 verdict ("NASA now plans the first Artemis landing on Artemis IV in 2028"), verdict source nasa.gov/humans-in-space/artemis/; "since 1972" from `goals.why` |
| card | 28.0–30.2 | Goal card (2D) | (no narration) | Live read, see below |

About 68 words of narration. If the spoken track runs long, cut beat 4 first (the turning point still works straight after beat 3).

**Wording rules kept:** "may be ice", "planned for 2028" (not "will"), "fake Moon soil" and "in labs" (the qualifiers stay), no computed numbers or percentages, "about 354 hours" as the post says it.

### NASA primary pages (checked Jan 1, 2027)

- **Artemis II** (nasa.gov/mission/artemis-ii/): launched April 1, 2026, splashdown April 10, 2026; crew Reid Wiseman, Victor Glover, Christina Koch and CSA's Jeremy Hansen; the page title is "NASA's First Crewed Lunar Flyby in 50 Years". Supports beat 6.
- **The 2028 landing** (nasa.gov/humans-in-space/artemis/): "NASA's first crewed Moon landing under the Artemis program will take place in 2028" (Artemis IV); Artemis III is a 2027 docking test in low Earth orbit. NASA writes "will"; we say "planned", per the rules. Supports beat 7.
- **Ice in dark craters** (science.nasa.gov/moon/moon-water-and-ices/): "water ice could stick to the bottom of craters on the Moon that never receive light from the Sun"; an image caption places Shackleton "in a permanently shadowed region". Backs beat 3 and the choice of Shackleton.
- **"Since 1972"** is from our `goals.why`, and backed by NASA's Apollo 17 page (nasa.gov/mission/apollo-17/): "The Apollo Program's last lunar landing mission"; launch "Dec. 7, 1972", splashdown "Dec. 19, 1972"; Cernan was "the last person to leave his footprints on the surface of the Moon".

## Scenes and the one continuous camera

Everything is one flying camera, no cuts. "Animation · not to scale" sits beside the corner logo the whole time, as in v7.

| # | Scene | Camera move |
|---|---|---|
| 1 | Low Earth orbit: Earth's curve fills the bottom of the frame (Blue Marble), the Moon hangs ahead, stars. **Still 1.** | Starts skimming above Earth's limb, then pushes forward and up, away from Earth, toward the Moon (distance compressed). |
| 2 | The Moon grows (CGI Moon Kit colour and LOLA relief). The terminator crosses the frame: the camera flies from day into the night side, the ground going dark. | A long accelerating dive, curving along the terminator into shadow, then south. |
| 3 | The south pole: Shackleton crater from above, the real LOLA heights. The sun is 1.5° up: the rim glows, the floor is black. **Still 2.** | Crests the rim, hangs over the black bowl, then tilts down into it (the darkest moment of the Reel). |
| 4 | Still in the shadow, the camera turns back up toward the lit rim. | A slow rise out of the dark, toward the light: the visual "stakes" peak. |
| 5 | **Changed (QA ruling):** the real lab, not the Moon. A lab bench with laser-printed blocks of fake Moon soil, and the water rig in a vacuum chamber. The camera passes through it as a window inside the flight, then returns to the rim. Still 3 (printer on the rim) is retired for this beat. | A slow track along the bench, then a pull back out to the rim. |
| 6 | On the sunlit rim, Earth low on the horizon (still 3 without the printer). Orion (simplified) passes high overhead against the stars, heading round the Moon. | Tilts up to follow it across the sky. |
| 7 | Back down to Earth on the horizon over the rim. | A slow push in on Earth, held, then the goal card fades in over the last frame. |

**Honesty notes (for QA):**
- Beat 5 (settled by QA and the Manager): both results were lab tests on Earth with fake Moon soil, so the beat shows the real lab (blocks on a bench, the water rig in a vacuum chamber), not the Moon. The printer isn't shown on the rim; if it ever is, "Concept" stays on screen the whole time it's visible.
- Orion in beat 6 is simplified. Artemis II's real flyby went round the far side, high above the surface, not over the south pole. It is shown as "around the Moon", not its true path.
- Shackleton's west rim and inner wall are real LOLA laser-altimeter heights at 5 m per pixel (a 16 × 16 km patch). The rest of the crater beyond the patch is modelled from its size and depth so that its far rim casts the real shadow; the hills beyond are procedural. Small craters and grain under 5 m are procedural bump.
- The sun's elevation (1.5°) is realistic for the pole; its azimuth is chosen, per shot, where the LOLA horizon lets it through. Shadowed ground is lifted by a faint fill so it reads as very dark, not as a black screen (real permanently shadowed floors are far darker).
- Earth in still 3 is at its true distance and apparent size (about 1.9°). Its direction from the pole (low, toward the near side) is approximate.
- Earth and the Moon in still 1 are far too close together (not to scale, labelled).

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

"Could we live on the Moon? No one has been there since 1972. A lunar night lasts about 354 hours, and there may be water ice in polar craters that never see sunlight, though how much is still unknown. In labs, researchers have pulled water from fake icy Moon soil and cleaned it, and printed solid blocks from fake Moon soil with a laser (Abbott et al., 2026, preprint). In April 2026, Artemis II flew four astronauts around the Moon. NASA plans the first crewed Artemis landing for 2028. Animation, not to scale. Part of Shackleton crater's rim is real NASA LOLA topography; the rest is modelled. Sources: NASA; DLR (LUWEX, 2025); Abbott et al., 2026; Song Lei et al., 2025. Textures: NASA CGI Moon Kit, Blue Marble, Deep Star Maps."
