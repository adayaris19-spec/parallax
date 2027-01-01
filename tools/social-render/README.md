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

## Fast test Reels (`fast.mjs`, v5)

    node tools/social-render/fast.mjs <out dir> loop|fake3|pov|reveal

- **Output:** `<out>/social-<reel>-v5-slot.mp4` (cut sounds only, ready for a trending sound added in Instagram) and `-preview.mp4` (with an original placeholder beat, for judging the pacing). Both are 1080×1920, 30 fps, ≤12 s.
- **Needs:** Node with Playwright (Chromium), ffmpeg, and Python 3 with numpy and scipy. No narration model. About 50 s per Reel.
- **Sources:** NASA media fetched at run time (Artemis II crew photos and the 4K launch, DART's camera and images, Perseverance's landing and selfie, the MOXIE photo). Each is credited on screen. Shots and lines are in `docs/social/fast-v5.md`.

## Reveal Reels (`reveal.mjs`, v6)

    node tools/social-render/reveal.mjs <out dir> earthset|deepfield|mars [--line]

- **Output:** `social-<reel>-v6-slot.mp4` (silent) and `-preview.mp4` (an original ambient pad from `audio.py`). Both are 1080×1920, 24 fps, 11 s. `--line` adds the one optional text line.
- **Needs:** Node with Playwright, ffmpeg, and Python 3 with numpy, scipy and Pillow. About 1 min per Reel.
- **Camera:** each frame is a sub-pixel crop of the full-resolution original (PIL resize with a float box), eased with smootherstep. It refuses any window under 1920 px tall, so nothing is ever enlarged.
- **Sources:** NASA art002e021278 (Earthset), ESA/Webb weic2209a (Webb's First Deep Field) and NASA PIA24663 (Van Zyl Overlook). Shots, captions and sources are in `docs/social/reveal-v6.md`.

## 3D "what if" Reel (`whatif.py` + `whatif.mjs`, v7)

A Blender scene (Cycles, CPU) with one continuous camera move, then narration and pop captions.

1. Install the `bpy` wheel (`pip install bpy`). Put three textures in one folder: `earth_cl.jpg` (NASA Blue Marble), `night8k.jpg` (NASA Black Marble) and `starmap_2020_4k.exr` (NASA SVS Deep Star Maps 2020).
2. Render the frames: `python3 whatif.py <tex dir> <frames dir> --samples 16`. Use `--preview` for a fast low-res check, or `--start/--end/--step` for stills. A full render is 470 frames at about 10–25 s each on 4 CPU cores, so 2–2.5 h.
3. Assemble: `KOKORO_DIR=<kokoro model dir> node whatif.mjs <frames dir> <out dir>`. This writes `social-whatif-v7.mp4` (1080×1920, 24 fps, about 19.6 s).

The narration lines, their sources and the caption are in `docs/social/whatif-v7.md`. The Reel carries "Animation · not to scale" throughout.

**v7.1 end card.** Add `--card card.json` for a 2.2 s status card after the scene. This writes `social-whatif-v7.1.mp4`. The last frame holds and darkens under three lines: the goal name, "N of M problems solved · <extra>", and "Tracked on Parallax · @parallaxprogress". Pull N and M live at render time with a read-only query. M counts problems (nodes that have a parent) and N the solved ones:
`select g.name, count(*) filter (where n.parent_key is not null) total, count(*) filter (where n.status='solved') solved from goals g join nodes n on n.goal_id=g.id where g.slug='<goal>' group by g.name`

## Mars "what if" Reel (`mars.py`, v2)

The Mars version of the v7 scene: a crew ship, cosmic rays, a dive to Jezero Crater, NASA's Perseverance rover, a rise back out. Its beats, lines and sources are in `docs/social/reels/mars-v1.md`; the v2 detail pass is in `mars-v2.md`.

1. **Textures, in one folder (nothing is committed):**
   - `mars_8k.jpg`: `python3 mars_tiles.py Mars_Viking_MDIM21_ClrMosaic_global_232m 4 jpg mars_8k.jpg`
   - `mola_4k.png`: `python3 mars_tiles.py Mars_MGS_MOLA_DEM_mosaic_global_463m_8 3 png mola_4k.png`
   - `rover.blend`: NASA-3D-Resources `3D Models/Mars 2020 Perseverance Rover/Mars 2020 Perseverance Rover.blend`, from raw.githubusercontent.com. Use the `.blend`: the `.glb` is Draco-compressed, and the pip `bpy` can't import it.
   - `earth_8k.jpg`: NASA SVS 3615 `flat_earth_Largest_still-0330.jpg` (8192×4096, from assets.science.nasa.gov; v2). v1 used `earth.jpg`, the 2048 px `flat_earth03.jpg`.
   - **Jezero layers (v2):** run these in a scratch folder (each writes into `<tex dir>`), then `python3 mars_layers.py <tex dir>`. That script writes `L_viking.png`, `L_ctx.png`, `L_ctx6.png`, `L_mola.png` and `L_boxes.json`.
     - `python3 mars_region.py Mars_Viking_MDIM21_ClrMosaic_global_232m 7 jpg 67.45 87.45 8.44 28.44 <tex>/viking_z7.jpg`
     - `python3 mars_region.py Mars_MGS_MOLA_DEM_mosaic_global_463m_8 5 png 57.45 97.45 -1.56 38.44 <tex>/mola_z5.png`
     - `python3 mars_region.py Jezero_CTX_BlockAdj_dd 10 png 75.16 78.87 15.91 19.44 <tex>/ctx_jez_z10.png`
     - `python3 mars_region.py JEZ_ctx_B_soc_008_orthoMosaic_6m_Eqc_latTs0_lon0 12 png 77.161 77.699 18.212 18.721 <tex>/ctx6_z12.png`
   - `starmap_2020_4k.exr`: NASA SVS 4851.
2. **Stills:** `python3 mars.py <tex dir> <out dir> --samples 16 --at 0.8,7.2,16.6`. Add `--preview` for a fast quarter-size check of the camera path.
3. **Frames:** `python3 mars.py <tex dir> <frames dir>`. That's 653 frames at 4 samples, about 3 h on 4 cores for v2. A re-run skips frames that are already on disk, so it can resume.
4. **Assemble:** write `card.json` from the live query above (goal, solved, total, `asof`, `milestone`), then run `KOKORO_DIR=<dir> node mars.mjs <frames dir> <out dir> --card card.json`. This writes `social-mars-v1.mp4` (29.8 s). It needs `pip install kokoro-onnx soundfile scipy`.
