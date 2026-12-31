# Social Reel renderer

Renders the audience-builder Reels in `docs/social/hooks.md` (47/47, DART, MOXIE) as finished vertical videos: 1080×1920, 30 fps, H.264 + AAC, loudness-normalised. It uses public-domain NASA images and audio (downloaded at run time from NASA URLs), on-screen text, a small corner logo, an intro end card and an original sound bed. Every line on screen, with its source, is in `docs/social/reels-text.md`.

    node tools/social-render/render.mjs <out dir> [paralysis|dart|moxie ...]

- **Output:** `<out>/social-<reel>-v1.mp4` and a cover `social-<reel>-v1.jpg` (frame 1).
- **Needs:** Node with Playwright (Chromium), ffmpeg, Python 3 with numpy and scipy, and network access to nasa.gov and Google Fonts. About 35 s per Reel.
- **Sound:** `audio.py` synthesises a soft pad and effects (no samples, nothing licensed) and layers in NASA's real MOXIE recording (PIA26041).
- **Don't commit the MP4s.** In R2 they would be named `renders/social-<reel>-v1.mp4`: the reels function's upload action accepts only `renders/<name>.mp4`, with no subfolders.
