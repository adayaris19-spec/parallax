# Pilot, second version: agency plates changed with physics, plus the approved graphics (plan, Dec 9, corrected)

This follows `HANDBOOK.md` sections 3 and 4, which replace the first Dec 9 draft of this file. Times UTC+1.

Owner's direction (Dec 9): the six pilot videos are redone with a mix of agency footage and our own, more of our own across the pool, and where rules conflict, story and relevance win. "Our own footage" means what the Moon base reel did: **a real agency plate, changed with physics computed from real data, so the picture shows what the line says**, plus the approved graphics.

Not used: AI motion (no `HF_TOKEN`); labels pinned to places; Moon globes, Moon phases or terrain flights made in Blender as main shots (rejected Nov 15, 22, 23). A pure-render shot goes to the owner as one sample before any video uses it.

## Recipes (`tools/shorts/recipes/`, one small deterministic script each, called by `shots.py`)

| Recipe | What it does to the plate | Built from |
|---|---|---|
| `light` | Day to night or night to day with a travelling shadow edge; shadowed ground lifted by scattered light and Earthshine, never pitch black, taking the colour of the plate's own shadows | the plate itself (for a year-long illumination plate, each pixel's own sunlit look), the Sun's path |
| `sky` | Stars at their catalogue places, Earth and Sun at their real positions for the shot's date | star catalogue, JPL ephemeris |
| `lights` | Lamps, headlights, an engine glow on tracked objects, on only after their cause | point tracking on the plate |
| `composite` | A person or object from one agency shot placed into another, lit to match | two agency plates |
| `data` | Measured data laid on agency imagery, e.g. NOAA heat stress over NASA's Earth | NOAA Coral Reef Watch, NASA GIBS |
| `graphics` | Study clipping, counter, timeline, chart: thin type over moving footage, never over black | the line's own source |
| `sfx` | Sound events tied to what happens on screen | the lab's `sfx.py` methods |

Gates added with them: never pitch black after the change; no flicker in added light; nothing appears before its cause.

## Order

1. **Moon base 3** (polar ice) and **coral 1** first, the two with the most of our own imagery. Gates, one render each, then each MP4 and its contact sheet to the owner.
   - Moon base 3: NASA's year-long south-pole illumination plate with its black shadows lifted by `light` (test on one shot first: where the source holds no detail, a lifted black reads as flat grey); a clipping of the 2026 ice study; NASA's VIPER concept; the LUWEX lab result as a clipping over NASA's polar terrain; VIPER planned for late 2027.
   - Coral 1: NASA's Earth with NOAA's 2023–25 bleaching-level heat stress laid over it (`data`, once); the 84% as a counter; the breeding study as a clipping; Komodo's coral cover 0% → about 45% as a chart over reef footage; NOAA and NASA reef footage.
2. After the owner's verdict: Moon base 2, 4, 5 and 6 the same way, then lock the template.
3. Then one worker chat per batch of goals, starting from `HANDBOOK.md` and the skill.

Usage per video and any AI spend (expected $0) are reported in `PROGRESS.md`.
