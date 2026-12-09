# Pipeline: shared code, recipes and workflows

Shared memory for the pipeline chat ("Shorts · Pipeline"). Only that chat edits this file and the shared code. Section chats ask for changes in the "Needs from the pipeline chat" part of their own section file.

## Owned by the pipeline chat

- `tools/shorts/*.py`, `tools/shorts/template.json`, the gates, `.github/workflows/shorts-*.yml`, and the skill `.claude/skills/parallax-shorts/`.
- The recipe hook: a plan names a recipe and its few parameters, and `shots.py` calls `tools/shorts/recipes/<name>.py`.

## Recipes (our own footage)

See `HANDBOOK.md` sections 3 and 4.

| Recipe | What it does | File | Status |
|---|---|---|---|
| Light | Day to night or night to day on an agency plate: travelling shadow edge, never-black fill (scattered light, Earthshine) | `recipes/light.py` | to build |
| Sky | Stars, Earth and Sun at their real positions for the shot's date | `recipes/sky.py` | to build |
| Lights on objects | Lamps, headlights, engine glow on tracked objects | `recipes/lamps.py` | to build |
| Composite | A person or object from one agency shot placed in another, lit to match | `recipes/composite.py` | to build |
| Data on imagery | Real data over agency imagery (for example NOAA heat stress over NASA's Earth) | `recipes/data_overlay.py` | to build |
| Graphics | Clipping, counter, timeline, globe from NASA maps, chart: thin type over moving footage | `recipes/graphics.py` | to build |

A section chat may write a new recipe file itself when nothing here fits. It adds a row with its section's name and tells the pipeline chat in its section file.

## Workflows

- **Render:** `shorts-render.yml`, one video per job, up to 20 at once, free.
- **Save:** to build. When the owner approves a video, it copies the MP4 from its render run to R2 through the reels function's upload route (`POST ?upload=renders/<name>.mp4`, header `x-parallax-admin` with the `RENDER_TOKEN` repository secret).
  - Names have no subfolders: `renders/short-<goal>-<nn>-<slug>.mp4`.
  - The route refuses files over 40 MB.
  - Render artifacts expire after 14 days, so a video is saved soon after approval.
  - If `RENDER_TOKEN` is not set, the owner adds it in GitHub (Settings → Secrets → Actions). Never ask for its value.

## Changes made (newest first)

