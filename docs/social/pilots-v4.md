# Pilots v4: 15-second "promise vs reality" remake + app-showcase Reel

Jan 1, 2027. This follows the owner's verdict on DART v3.1 ("universes away… a boring school project") and the Manager's brief. It's built on the settled standards in `docs/shorts/SUMMARY.md` §4–6 and on the Oct 28 references the owner called "fire" (`ref-ig-reel-moon-by-2020`, `-lunar-night`, `-lithium-2023`).

Renderer: `tools/social-render/cine.mjs`.
- **Picture:** full-bleed NASA originals only (Artemis II crew photos 22–45 MP; the 4K 60 fps launch), scaled down, never up. One slow push-in per shot, crossfades, a light film grade at 24 fps.
- **Voice and music:** the Kokoro `am_michael` narrator at 1.12, with the `score3` ambient score (the Moon Reel's sound) ducked under the voice.
- **Text:** big sentence-case lines; no labels, stamps or cards.

    KOKORO_DIR=<model dir> node tools/social-render/cine.mjs <out> moon2020 | app | app-founder

Output: `<out>/social-<reel>-v4.mp4`. MP4s stay out of the repo.

## Pilot 1: "Back on the Moon by 2020" (`moon2020`, about 17.9 s)

| Shot (all NASA, real) | Narration = on-screen line | Source |
|---|---|---|
| The lit lunar horizon, Artemis II crew photo `art002e012228` (6 Apr 2026) | In 2005, NASA planned to be back on the Moon by 2020. | promise #10: the quote ("NASA's space exploration initiative envisions a return to the moon by 2020") in a 2005 International Journal of Surgery paper |
| The Orientale basin, crew photo `art002e010232` | 2020 came. Nobody went. | promise #10 verdict |
| Artemis II liftoff, 4K 60 fps slow motion (`KSC-04012026-C4829`, 1 Apr 2026) | April 2026: Artemis II flew four astronauts around the Moon. | promise #10 verdict (1–10 Apr 2026) |
| A solar eclipse seen from Orion's solar-array camera, `art002e016318` (the Moon blocking the Sun) | They didn't land. | promise #10 verdict ("without landing") |
| Earthset from Orion, crew photo `art002e021278` | Next try: 2028. (spoken: "The next try is planned for 2028.") · Parallax mark | promise #10 verdict ("first Artemis landing on Artemis IV in 2028") |

The unsourced "Even auditors doubted it" line from the Oct 28 version is gone.

## Pilot 2: app showcase (`app`, about 17.5 s), plus a founder-hook variant (`app-founder`)

| Shot | Narration / on-screen | Source |
|---|---|---|
| Artemis II liftoff, 4K slow motion | "NASA's next Moon landing is planned for 2028." | promise #10 verdict |
| Earthset from Orion | "Will it happen? Parallax tracks every step." | — |
| **The real app**: parallaxprogress.com/#/g/moon-base, recorded in a 360×640 phone viewport at 3× (so native 1080×1920, no scaling up), in a thin device frame over the blurred Earthset. Scrolls to "Problems solved 0 of 26", then "Keep power on through the 2-week lunar night" | "Twenty-six problems between us and a Moon base. Solved so far: zero." | the app's own live data (`nodes`: 26 problems, 0 solved) |
| **The real app**: the Promises tab, scrolled to **Broken**: "Astronauts would return to the Moon by 2020", with its quote and "What happened" | "And every promise, checked when its date passes." | the app's own page text ("checked once the deadline passes") |
| Crescent Earth over the far side, crew photo `art002e015231` | Humanity's biggest goals, tracked. · Parallax · @parallaxprogress · parallaxprogress.com | — |

The founder variant opens with the on-screen line "I built an app that tracks humanity's biggest goals." over the launch, with no voice: a synthetic voice mustn't speak as the owner. Then "This is the Moon base goal." and the same app sequence. (Changed from "This is the Moon base." because no base exists yet; the frame sheet shows the new line.) The owner can record the first line on camera later.

## Renders and frame sheets

- `moon2020`: 17.9 s. Frames: `docs/social/reels/moon2020-v4-frames.jpg`
- `app`: 17.5 s. Frames: `docs/social/reels/app-v4-frames.jpg`
- `app-founder`: 15.8 s. Frames: `docs/social/reels/app-founder-v4-frames.jpg`

## Frame check against the references (done here, before QA)

**Better than every earlier version:**
- Every shot is a real NASA photo or 4K video, full-bleed and sharp, with no low-res feed and no upscaling.
- The references' story shape: a promise with a date, then reality, then the twist. It's short (15–18 s), and the narrator and score are the liked ones.
- The app segment is the live site, crisp, and ends on the actual "Broken" promise from pilot 1. So the two Reels tie together.

**Where they still fall short of the references (honestly):**
- **Stills.** Four of five shots in pilot 1 are photographs with a push-in. The references and the owner prefer motion. NASA's moving 4K material for the flyby is mostly visualisations; the crew photos are the real thing.
- **One shot doesn't match its line exactly.** "NASA's next Moon landing is planned for 2028" plays over the Artemis II launch, not an Artemis IV rocket, which doesn't exist yet. The side credit says "Artemis II launch, 1 Apr 2026".
- **Same photos in both Reels.** The Earthset is in both; the footage rule says never the same clip twice across a goal's videos. Fine for pilots; one of them would need a different shot before both go live.
- **The references' energy.** The references had bolder colour and music and a punchier cut. These are calmer (the ambient score, slow pushes), which is closer to the settled documentary look, but the owner's "fire" reaction was to the punchier Oct 28 cut.
- **The app segment** has no on-screen caption (the app's own "0 of 26" carries it), so with the sound off the "26 problems" line is read from the screen, not from a caption.
