# Space solar power "what if" Reel v1: "What if the Sun never set on a solar panel?" (script, step 1)

Written Jan 2, 2027 (UTC+1) by "Reel: Space solar power". Step 1 only: the story, sources, scene and 4 key-frame stills. **Nothing is fully rendered or posted.** The full render waits for QA's GO on this script and the Manager's OK on the stills.

Goal: `space-solar-power` (@SpaceSolar), goal 30, "Solar power beamed to Earth from space". Built on the Mars v2 pipeline (`mars.py` / `mars.mjs`, `audio.py`, Kokoro `am_michael` at 1.12). The scene is `tools/social-render/solar.py`.

## The story in one line

A dream (a solar panel where the Sun never sets), the problem on the ground (night and cloud), the dream built (a huge array unfolds in full sunlight and beams power down to a receiver), then the dream dissolves and the real state is left: in 2023 a small Caltech prototype beamed power in orbit, and a rooftop receiver picked up a faint signal. The cliffhanger: usable power from orbit to the ground? Not yet. The real goal card ends it.

## Beats (about 29.6 s of 3D, then a 2.4 s goal card: about 32 s)

Line lengths are measured with Kokoro am_michael at speed 1.12 (Jan 2). Times are targets; the camera is retimed to them after the GO.

| # | Time (s) | Job | Narration (captions show the same words, 1–3 at a time) | Scene and camera | Sound |
|---|---|---|---|---|---|
| 1 | 0.3–3.0 | **Hook (the dream)** | "What if the Sun never set on a solar panel?" | Already moving: close over a huge array of solar tiles as it unfolds like a fan, a sun glint sliding across the cells | A low pad; soft mechanical ticks as rows lock open |
| 2 | 2.95–6.7 | **The problem** | "Down here, solar panels stop at night, and make less under cloud." | The camera drops past the array's edge to Earth below: the terminator, and the night side with its city lights | The pad darkens |
| 3 | 6.9–11.1 | **The promise** | "Up there, Caltech says, sunlight is constantly available: no night, no clouds." | The camera looks back up: the fully open array in hard sunlight above the night | The pad opens to a major chord |
| 4 | 11.4–14.3 | **The plan (rising)** | "So: collect it up there, and beam it down to the ground." | Wide: the transmitter under the array lights up; a soft beam reaches down to a receiver field on the night side, which glows. The camera rides the beam down | A riser peaks as the beam lands |
| – | 14.3–16.0 | **Breath: the dream dissolves** | (silence) | The beam fades, and the whole array dissolves to nothing. Only the real hardware is left | Near silence |
| 5 | 16.0–21.7 | **Turning point (real)** | "Then, in 2023, a Caltech prototype in orbit beamed power wirelessly," | A small, generic box-shaped test satellite in low orbit, close up. Its small antenna glows faintly | A warm, quiet hit on "beamed power" |
| 6 | 22.0–24.7 | **Landed** | "and a receiver on a Caltech rooftop picked it up." | A hair-thin, flickering thread from the satellite down to a small pulsing pin at Pasadena | Held |
| 7 | 25.0–29.6 | **Cliffhanger** | "But the signal was faint. Usable power, from orbit to the ground? Not yet." | The camera pulls away: the tiny satellite, the faint thread, the dark Earth. Nothing like the dream is there | The pad hangs unresolved |
| 8 | 29.6–32.0 | **Goal card** (2D, live) | (none) | The last frame holds and darkens under the card | A soft chime |

"Animation · not to scale" stays beside the corner logo for the whole 3D part.

### Why this shape

- **Build-up with tension:** the dream is shown big (beats 1–4), then taken away (the dissolve), so the real result lands small against it.
- **Turning point:** the only silence, a new subject (the real prototype) and a new scale.
- **Cliffhanger feel, honestly:** it ends on the open problem the DB names as the bottleneck (`b6.1`), then the real card.

## Sources, line by line (for QA)

| Line | Source | Exact wording in the source |
|---|---|---|
| "What if the Sun never set on a solar panel?" | (a question: the dream) | – |
| "Down here, solar panels stop at night, and make less under cloud." | DB `goals.why.today` (goal 30), citing Ember, Global Electricity Review 2026 | "solar panels on the ground still stop working at night and make less power under cloud" (wording corrected in the DB on Jan 2) |
| "Up there, Caltech says, sunlight is constantly available: no night, no clouds." | Caltech news, Jun 1, 2023, https://www.caltech.edu/about/news/in-a-first-caltechs-space-solar-power-demonstrator-wirelessly-transmits-power-in-space | "where the energy is constantly available without being subjected to the cycles of day and night, seasons, and cloud cover" |
| "So: collect it up there, and beam it down to the ground." | DB `goals.summary` (goal 30) | "Satellites in orbit would collect sunlight around the clock and send the energy safely to receivers on the ground" |
| "Then, in 2023, a Caltech prototype in orbit beamed power wirelessly," | DB `posts` #418 (b6.1, 3 independent sources); `nodes` b6.1 blocker; the Caltech release | #418: "In 2023, Caltech's MAPLE experiment in orbit beamed power"; Caltech: "A space solar power prototype that was launched into orbit in January is operational"; "Wireless power transfer was demonstrated on March 3 by MAPLE" |
| "and a receiver on a Caltech rooftop picked it up." | DB `posts` #418; the Caltech release | #418: "a receiver on the roof of a lab on its Pasadena campus detected on May 22"; Caltech: "detected by a receiver on the roof of the Gordon and Betty Moore Laboratory of Engineering … on May 22" |
| "But the signal was faint." | DB `nodes` b6.1 blocker | "Caltech's small MAPLE test satellite beamed a tiny amount of microwave power in orbit and picked up a faint signal on the ground" |
| "Usable power, from orbit to the ground? Not yet." | DB `nodes` b6.1 blocker (the goal's bottleneck, `posts` #417) | "no mission has yet delivered usable power from orbit to a ground receiver" |

**Questions for QA:**
1. **"Constantly available"** is Caltech's wording for space in general. A real satellite in low orbit does pass through Earth's shadow; the dream array is drawn high above Earth. Keep the line as Caltech's words, or soften it to "In orbit, sunlight can shine almost nonstop"? (That softer form would need its own source.)
2. **The prototype** is drawn as a generic box with two small panels and a small antenna, not Caltech's real SSPD-1 hardware, and the caption says so. Caltech's unfolding structure (DOLCE) is not shown as unfolding: the release says it had "not yet attempted to deploy DOLCE as of press time".
3. **No power figure** is given anywhere: the Caltech release gives none (it says the received energy lit "a pair of LEDs"). "Faint" comes from our node.
4. No money or cost talk, and no "first" claim is spoken. Caltech does say "for the first time"; it could go in the caption.

### Draft post caption

"What if the Sun never set on a solar panel? On the ground, panels stop at night and make less under cloud. In space, Caltech says, the Sun's energy is constantly available without day and night, seasons or cloud cover. The idea is to collect it in orbit and beam it down to receivers on the ground. In 2023, Caltech's MAPLE experiment on its Space Solar Power Demonstrator beamed power wirelessly in orbit, and on May 22 a receiver on the roof of a Caltech lab in Pasadena detected it. Caltech gives no power figure. But no mission has yet delivered usable power from orbit to a receiver on the ground. Animation, not to scale: the array, the beam and the satellite are generic illustrations, not any real design, and microwaves can't be seen. Sources: Caltech, Jun 1 2023; Parallax's map of this goal. Textures: NASA Blue Marble, Black Marble and Deep Star Maps."

## The goal card (2D, read live right before assembly)

    GOAL
    SOLAR POWER BEAMED TO EARTH FROM SPACE
    0 of 21 problems solved · as of Jan 2027
    Caltech beamed detectable power from orbit: 2023
    Tracked on Parallax · @parallaxprogress

- **Numbers today** (read-only query, Jan 2, 2027, 02:10 UTC+1): goal 30, `space-solar-power`, 21 problems (nodes with a parent), 0 solved. Re-run right before assembly (query in `tools/social-render/README.md`).
- **The milestone:** `posts` #418 ("Caltech beamed detectable power from orbit in 2023"), the bottleneck node b6.1. It is not a solved problem: b6.1 is still `in_progress`, so the card says "beamed detectable power", not "solved". The newest post for this goal is #482 (Dec 31, 2026: a lab study of perovskite cells recovering after proton damage); I chose #418 because it is the milestone the story is about. QA/Manager: say if you want the newest post instead.

## 3D assets

| Asset | Source | Used for |
|---|---|---|
| Earth by day, 8192×4096 | NASA SVS 3615 Blue Marble (`flat_earth_Largest_still.0330.jpg`) | The globe |
| City lights, resized to 8192×4096 | NASA Black Marble 2012 (images.nasa.gov `GSFC_20171208_Archive_e001589`, Suomi NPP) | The night side |
| Stars | NASA SVS 4851 Deep Star Maps 2020 (`starmap_2020_4k.exr`) | Background |
| Solar array, transmitter, beam, receiver field, prototype satellite, pin | Procedural, in `solar.py` | **Generic shapes, not any real or planned design** (no agency or company design or logo) |

None of the texture files is committed.

## What's honest and what isn't (for QA)

- **Not to scale:** the array is drawn a few screen-widths wide (the real idea is kilometres), it hangs close to Earth, and the prototype is huge next to the planet.
- **The beam is a picture of an idea.** Microwave beams can't be seen.
- **The receiver field's place is generic** (a desert plain in the US West, chosen for framing). No real site is named or implied.
- **The Pasadena pin** marks Caltech's campus (34.14°N, 118.13°W), where the rooftop receiver was.
- **The thread** from the prototype to Pasadena is a picture of a faint signal, not a measured path or timing.

## Key-frame stills (16 samples + OIDN, 1080×1920, Jan 2)

`solar-v1-stills.jpg`, left to right:

1. **1.0 s, the hook:** the array mid-unfold, its pleated rows still stacked, the Milky Way behind.
2. **7.0 s, the problem:** Earth's terminator and the night side's city lights below the array.
3. **11.2 s, the promise:** the array fully open, face-on, with the sun's glint on the cells.
4. **14.8 s, the plan:** the beam lands on the receiver field on the night side.
5. **21.5 s, the real 2023 state:** the small generic prototype and its faint thread down toward Pasadena.

**Known weak points, to fix before the full render:**
- The hook reads too dark; it needs the glint of still 3 and Earth in frame.
- City lights are blobby (the light threshold is too hard); they'll get a softer ramp.
- The Sun's disc is clipped in the corner at 7.0 s.
- The beam is too solid, and the thread at 21.5 s is too thick and bright: it should read as faint.
- The prototype's body is a flat cream box; it needs foil crinkle and more small parts (still generic).
- Render cost so far: about 40–60 s a still at 16 samples; the full render will use 4 samples like Mars (est. 2.5–3 h, in chunks).

## v2 (Jan 2, after QA's GO and the Manager's notes)

**Script:** QA's GO, with line 3 attributed as QA asked: "Up there, Caltech says, sunlight is constantly available: no night, no clouds." (4.95 s). The later lines move about 0.3 s: 0.3, 3.2, 6.6, 11.8, 15.9, 21.85, 24.8. The 3D runs to 29.8 s, then a 2.2 s card, about 32 s in all. The milestone stays #418.

**Stills v2:** `solar-v2-stills.jpg` (16 samples + OIDN, then `grade.py`): 1.0, 6.8, 10.4, 14.6 and 21.8 s.
- **Hook:** the camera is over the opening array, with glints sliding across the cells and Earth's limb beyond it: the day side, the orange sunrise band at the terminator, and city lights.
- **Earth:** the night side uses NASA Black Marble 2016 at full size (EO image 144898, 13500×6750), as is, with its moonlit land. The atmosphere rim is thicker and softer, and orange at the terminator.
- **Array:** four modules with gaps between them, a slight dish curve, a beam lattice under every row and column, diagonal booms with cables, and tiles sitting slightly off true so glints sparkle. The 10.4 s shot moves sideways past the sunlit face, with Earth behind.
- **Beam:** a faint heat-haze column (a slight refraction plus a very faint drifting glow), fading out at both ends. On screen it carries the label "Illustrated: microwaves are invisible". The receiver is a round field of tilted antenna panels with service lights round the edge, seen from altitude.
- **Prototype:** foil body, a strut frame, two wings of small thin-film tiles, an antenna panel with a patch grid underneath, and small equipment boxes. It is still generic. The thread to Pasadena is fainter.
- **Grade (`grade.py`):** bloom on highlights, cool shadows and warm highlights, a gentle S-curve, a vignette, and a faint lens flare when the Sun's disc is on screen (from the Sun position `solar.py` writes per frame).

## Full render (Jan 2 2027)

- 715 frames at 24 fps, 1080×1920, Cycles CPU at 4 samples with OIDN; rendered in two chunks (03:34–05:32 and 05:32–06:20 UTC+1), then graded with `grade.py`.
- Live card query re-run just before assembly: "Solar power beamed to Earth from space", 0 of 21 solved. Milestone from post #418 (node b6.1), still live.
- Output: `social-solar-v1.mp4`, 32.0 s (29.8 s scene + 2.2 s card), H.264 + AAC. Not in git.
- Frame sheet: `solar-v1-sheet.jpg` (16 frames from the MP4, 0.5 s to 30.8 s).
- v1b (re-voice, QA's request): line 2 is now "Down here, solar panels stop at night, and make less under cloud." (softened from the DB wording, because panels make less power under cloud rather than stopping). It starts at 2.95 s and line 3 moves to 6.75 s so they don't overlap. Same frames, no re-render. Strip: `solar-v1-line2.jpg`.

## FINAL pass (Jan 2 2027)

- Look only: the story, narration (v1.1), captions and card are unchanged. Test stills: `solar-final-stills.jpg`.
- Label timing: "Illustrated: microwaves are invisible" is now fully on from 12.8 s, when the beam starts to appear, until 15.4 s, when it is gone. It fades in over 12.5–12.8 s and out over 15.4–15.7 s. Before, it was on from 13.0 to 15.3 s, which left both ends of the beam uncovered.
- Data credits are unchanged: NASA Blue Marble (SVS 3615), Black Marble 2016 (NASA Earth Observatory), Deep Star Maps 2020 (SVS 4851).
