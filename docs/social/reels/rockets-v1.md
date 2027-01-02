# Reusable rockets "what if" Reel v1 (beat sheet, step 1)

Written Jan 2, 2027 (UTC+1) by "Reel: Reusable rockets", for the live goal `reusable-rockets` (goal 34, "Fully reusable rockets"). This is step 1: the script, its sources and the concept stills. **Nothing is fully rendered or posted.** The full render waits for QA's GO on the script and the Manager's OK on the stills.

It's built on the Mars pipeline (`mars-v1.md`, `mars-v2.md`):
- Scene: `tools/social-render/rockets.py` (Blender, Cycles on CPU).
- Assembly: `tools/social-render/rockets.mjs` (Kokoro am_michael at 1.12, captions, `audio.py` score, the goal card).

## The story in one line

A dream (a rocket that flies again within hours), then the booster's fall, the relight, the legs and the touchdown. The payoff (v2) is that SpaceX's Falcon 9 boosters now land almost every time. Then the twist: that's only the first stage, and no upper stage has come back from orbit and landed on a pad or been caught, then flown again. It ends on "Nobody has done it. Yet.", then the goal's real card.

## Beats (about 31.4 s: 28.8 s of 3D, then a 2.6 s goal card)

Times are the measured Kokoro am_michael line lengths at speed 1.12.

| # | Time (s) | Job | Narration | Scene and camera |
|---|---|---|---|---|
| 1 | 0.3–3.9 | Hook (a question) | "What if a rocket could land, refuel, and fly again within hours?" | High over Earth at a low sun: a generic booster falls engines-first, backlit. |
| 2 | 4.1–7.2 | Stakes: the fall | "First, the booster falls back toward Earth, engines first." | The camera orbits to its side. An orange entry glow builds at the base, and speed streaks rush past. |
| 3 | 6.8–9.4 | Relight | "To slow down, it relights its engines in flight." | At about 7.6 s the engines light, and the plume balloons in the thin air. At 9.9 s it punches through a cloud deck. |
| 4 | 10.6–11.6 | Legs | "Then the legs swing out." | Under the cloud, at dusk, the four legs swing down. |
| – | 12.6–13.6 | Touchdown and breath | (silence) | Touchdown at 13.0 s on a generic pad. The engines cut, and smoke rolls out. |
| 5 | 13.6–18.5 | Payoff | "Today, one company's boosters land almost every time. Hundreds of landings, very few losses." | A slow low orbit through the smoke, toward the sun. |
| 6 | 18.8–20.4 | Twist | "But that's only the first stage." | The camera starts to crane up past the booster's top. |
| 7 | 20.6–24.3 | Twist, the stakes | (v1 wording, superseded by v2 below) | It tilts to the sky, where a glowing upper stage streaks over, high up. |
| 8 | 24.6–28.7 | Cliffhanger | "So a rocket that flies again within hours? Nobody has shown one yet." | It holds on the streak and the booster. |
| 9 | 28.8–31.4 | Goal card | (none) | The last frame darkens under the real card. |

"Animation · not to scale" stays beside the corner logo for the whole 3D part.

## Sources, line by line (all from the DB, goal 34)

| Line | Source | Exact wording |
|---|---|---|
| "…fly again within hours?" (the question) | `nodes` b4.3 blocker | "Nobody has yet shown a stage that lands, refuels and relaunches within hours with almost no handling, the way an airliner does." |
| "the booster falls back toward Earth, engines first" | `nodes` b1.2 blocker; b1.2 evidence, Canham 2021 | "Guided landing of first-stage boosters is routine."; "Guidance, Navigation, and Control enabling Retrograde Landing of a First Stage Rocket" |
| "it relights its engines in flight" | `nodes` b3.3 (status `solved`) | "Falcon 9 boosters relight their Merlin engines in flight for landing burns as a routine part of most missions." |
| "Then the legs swing out." | `nodes` b2.2 blocker | "Falcon 9 landing legs are flown again and again" |
| "one company's boosters land almost every time. Hundreds of landings, very few losses." | `nodes` b2.1 blocker | "SpaceX lands Falcon 9 boosters almost every time, with hundreds of landings and very few losses. Other companies are still early in landing orbital boosters…" |
| "that's only the first stage" | the goal's tree | Branch b2 "Recovering the first stage reliably" versus b1 "Bringing the upper stage home" |
| "No upper stage has come back from orbit and landed on a pad or been caught, then flown again." (v2 wording) | `nodes` b1.2 blocker; b5.1 blocker | "No upper stage returning from orbit has yet been caught or landed on a pad and flown again"; "No fully reusable upper stage has yet been flown, recovered and refurbished" |
| "Nobody has shown one yet." | `nodes` b4.3 blocker | (as above) |

There's no money or cost talk: branch b5 isn't used.

## The goal card (read live right before assembly)

    GOAL
    FULLY REUSABLE ROCKETS
    2 of 20 problems solved · as of Jan 2027
    Latest: first Super Heavy booster in Florida moved to its pad · Dec 2026
    Tracked on Parallax · @parallaxprogress

- **Read-only query, Jan 2, 2027 (UTC+1):** 20 problems, 2 solved. The solved ones are b3.2 (methane fuels) and b3.3 (engine relight).
- **The milestone** is `posts` #473 (NASA, Dec 21, 2026): "Super Heavy Booster 24 … the first Super Heavy booster to arrive in Florida … being moved for prelaunch testing." QA may prefer the solved b3.3 instead.

## What's honest and what isn't (for QA)

- **Generic vehicles:**
  - The booster has 7 engines, 4 legs and 4 grid fins. It's deliberately not Falcon 9's 9 engines, and it carries no logo or livery.
  - The pad is a plain concrete circle with one painted ring, not any real landing zone's markings.
  - The upper stage is only a glowing streak.
- **Compressed:** the entry burn and the landing burn are shown as one continuous burn. The altitudes (about 60 km down to the cloud deck) are illustrative, not a flight profile.
- **Procedural:** the soot, the plume, the smoke and the clouds. Earth is NASA's Blue Marble (SVS 3615), public domain.

## Concept stills (8 samples + OIDN, 1080×1920)

`rockets-v1-stills.jpg` shows 1.0 s (the hook), 8.6 s (the relight), 11.6 s (the legs), 14.5 s (touchdown in smoke) and 23.5 s (the upper-stage streak).

**v1.1 (Jan 2):**
- The landing set's sky is now ground-level dusk, pink and orange. In v1 it stayed at the 14 km sky by mistake.
- A procedural cloud shell over the Blue Marble ocean (illustrative weather, not real data).
- Smaller pad lights, lighter smoke, and a warmer upper-stage streak.

Still weak:
- The grid fins read as flat tabs.
- The booster is mostly a silhouette at dusk.
- No bloom yet: it will be added in assembly.
- The streak's trail is still pale.

## v2 (Jan 2): the script fixes and the Manager's 7-point look pass

**Script (QA GO, Manager's calls).** The times are measured Kokoro lengths:
- 0.3: "What if a rocket could land, refuel, and fly again within hours?"
- 4.1: "First, it falls back to Earth, engines first."
- 6.8: "To slow down, it relights its engines in flight."
- 13.3: "Today, SpaceX's Falcon 9 boosters land almost every time." The source names them (b2.1).
- 17.5: "But that's only the first stage."
- 19.3: "No upper stage has come back from orbit and landed on a pad or been caught, then flown again." This is b1.2's qualifier in full (QA, Manager); the Space Shuttle orbiter landed on a runway.
- 24.9: "A rocket that flies again within hours? Nobody has done it. Yet." (b4.3, "Nobody has yet shown…")

"Then the legs swing out." is cut (shown, not said), and so is "Hundreds of landings…", for length. The 3D runs to 29.4 s, then a 2.6 s card: 32.0 s in all.

**Landing at sea on a generic drone ship.** b2.3 says "heavier missions still land on ships at sea". The ship is a plain steel barge with blast walls and two deckhouses. It has no markings except a worn painted ring.

**Look (`rockets-v2-stills.jpg`):**
- The booster: sooted white paint with ring and panel seams, raceways, vents, real lattice grid fins, 7 bells with glowing throats, and legs with strut fairings.
- Two close shots: the slide down the body at 4–7.4 s, and the relight at 7.4–10 s.
- Volumetric exhaust with shock diamonds and a volumetric entry glow.
- A volumetric cloud deck, seen from above and then punched through.
- A sunset sea with swell, and billowing steam lit by the engines and the sun.
- Bloom and grade come from `rockets_post.py`.

**Honesty notes (new):**
- The clouds over Earth are procedural, not real weather.
- The ship is generic.
- Earth's curve can't be seen from sea level, so the streak crosses the golden sunset sky instead.

**Still weak:**
- The soot reads light on the lit side, so the body looks more silver than used.
- The deck-level shot (16 s) is mostly a silhouette in the steam.
- The streak is pale white.

**Render cost:** about 30–100 s per frame at 8 samples. The high set is slowest, because of the volumes. At 4 samples the full 681 frames should take about 4–5 h, rendered in chunks of under 2 h.

## v2.1 full render (Jan 2 2027)

The v2.1 fixes came from QA and the Manager: darker soot, a bigger booster at 11.6 s, a warm key light on the deck, and a brighter streak.

**Render:**
- 706 frames at 24 fps, 1080×1920, 4 samples with the OIDN denoiser, rendered in 3 chunks of under 2 h.
- 5.4–9.5 s took about 100 s per frame. That's the entry glow and relight high over Earth.
- The sea and deck set took about 8–16 s per frame.
- Faster volume settings were tested: step rate 12, max steps 48, transparent bounces 4, indirect clamp 10, and a looser adaptive threshold. They took 190 s against 197 s for the same two stills, so they weren't used.

**Live card check:** 09:34 UTC+1, Jan 2 2027, read from the DB just before assembly.
- `reusable-rockets` has 20 problems, 2 of them solved.
- The latest milestone is post #473: NASA, the first Florida Super Heavy booster moved to the Kennedy launch pad.
- Card: "2 of 20 problems solved · as of Jan 2027" and "Latest: first Super Heavy booster in Florida moved to its pad · Dec 2026".

**Assembly fix:** the card's milestone line was clipped at the right edge. It now wraps, centred, at most 900 px wide.

**Output:**
- `social-rockets-v1.mp4`: 32.0 s, H.264 and AAC, −14.5 LUFS integrated.
- Not committed and not posted.
- Frame sheet: `rockets-v2-sheet.jpg`, 15 frames taken from the MP4.
