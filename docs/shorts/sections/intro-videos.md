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
