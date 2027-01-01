# Social Reel renderer

Renders the audience-builder Reels in `docs/social/hooks.md` (47/47, DART, MOXIE) as finished vertical videos: 1080×1920, 30 fps, H.264 + AAC, loudness-normalised. It uses public-domain NASA images and audio (downloaded at run time from NASA URLs), on-screen text, a small corner logo, an intro end card and an original sound bed. Every line on screen, with its source, is in `docs/social/reels-text.md`.

    node tools/social-render/render.mjs <out dir> [paralysis|dart|moxie ...]

- **Output:** `<out>/social-<reel>-v2.mp4` and a cover `social-<reel>-v2.jpg` (frame 1).
- **Needs:** Node with Playwright (Chromium), ffmpeg, Python 3 with numpy and scipy, and network access to nasa.gov and Google Fonts. About 35 s per Reel.
- **Sound:** `audio.py` synthesises a soft pad and effects (no samples, nothing licensed) and layers in NASA's real MOXIE recording (PIA26041).
- **Don't commit the MP4s.** In R2 they would be named `renders/social-<reel>-v2.mp4`: the reels function's upload action accepts only `renders/<name>.mp4`, with no subfolders.

## Cinematic pilots (`cine.mjs`)

    KOKORO_DIR=<dir with kokoro-v1.0.onnx and voices-v1.0.bin> node tools/social-render/cine.mjs <out dir> moon2020|app|app-founder

- **Needs:** `pip install kokoro-onnx soundfile numpy scipy`. The Kokoro model files come from the kokoro-onnx GitHub release `model-files-v1.0`.
- **Score:** `cine.mjs` uses `tools/watch-render/score3.py`. It adds `tools/watch-render` to Python's path itself, in both `sys.path` and `PYTHONPATH`, so it runs from any folder and any checkout path, including paths with spaces.
- **Sources:** it fetches NASA originals (the Artemis II crew photos and a 40 s window of the 4K launch) and records the live site for the app Reels. About 3–4 min per Reel.
