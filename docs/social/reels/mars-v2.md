# Mars Reel v2: the detail pass (Jan 1)

The owner liked v1 and asked for more detail. The Manager approved five changes, done in this order: 1, 4, 3, 2, 5. The story, lines, captions, voice and timing are unchanged from the QA-approved v1 (`mars-v1.md`), and so is the assembly (`mars.mjs`). Nothing here is a new public claim except the rover's position (see "For QA").

**Test stills:** `mars-v2-stills.jpg` (v1 on top, v2 below, at the same 7 moments). The full render waits for the Manager's go.

## What changed

1. **Sharp Jezero, orbit to ground.**
   - Nested map layers from NASA Mars Trek, each blended into the globe with feathered edges (`mars_region.py`, `mars_layers.py`):
     - Viking colour at zoom 7 (about 8× v1's globe) over 20°;
     - the MRO CTX Jezero mosaic (zoom 10, 3.7°);
     - the controlled CTX 6 m mosaic around the landing site (zoom 12).
   - CTX is greyscale: brightness comes from CTX, and only smoothed colour comes from Viking, so Viking's whitish rim artefact doesn't carry over.
   - **Dive re-pathed:** in v1 the dive ended about 21° away from Jezero, and the camera jumped to the rover at 13.6 s; the blank haze frames hid the cut. The v2 dive comes down continuously onto the rover, along the same timing.
   - Less motion blur in the dive and the rise (shutter 0.12 instead of 0.35).
2. **Pin and MOXIE.**
   - The pin is now a small dot and a thin pulsing ring, kept the same size on screen. The large white blob is gone.
   - MOXIE's patch is brighter, with more light spilling onto the ground, plus a soft additive blue halo with a slow pulse. It fades to nothing, never to black.
3. **Dust haze and the limb glow.**
   - Camera rays fade toward the sky's horizon colour with distance, near the ground only (1 − e^(−d/9), up to 55%).
   - The glow at the planet's edge is now thinner and brighter.
4. **Real ground.**
   - The floor mesh is 640×640, dense near the rover.
   - Its relief comes from the MOLA layer (zoom 5, smoothed), read at each vertex's latitude and longitude and **exaggerated ×3**, so Jezero's rim shows on the horizon.
   - Rover-scale ripples and bumps stay within about 2.5 units of the rover, and the rocks sit on the new ground.
   - The fine procedural grit fades out with camera distance.
5. **Space.**
   - An 8k Blue Marble Earth (NASA SVS 3615) replaces the 2k one.
   - Ship detail: solar-cell grids on the wings, crinkled foil, equipment boxes and thrusters. It is still a generic ship, not a real design.

## For QA (GO on all three, Jan 1, 22:17 UTC+1)

QA confirmed the coordinates (NASA PIA24483, "Welcome to Octavia E. Butler Landing") and the data use. The caption now credits CTX as NASA/JPL-Caltech/MSSS and says "relief exaggerated" (`mars-v1.md`, draft caption).


- **Rover position:** the rover and pin now sit at Perseverance's landing site, **18.4447°N, 77.4508°E** (Octavia E. Butler Landing, NASA/JPL), instead of a generic point inside Jezero at 18.38°N, 77.58°E. The narration and caption don't name the spot. Please confirm the coordinates against NASA's page.
- **Data:** all served by NASA Mars Trek: Viking MDIM 2.1 (USGS/NASA), MRO CTX (NASA/JPL/MSSS; the Jezero mosaics were made for Mars 2020), MGS MOLA. Please confirm that the CTX mosaics are fine to use as public-domain NASA data.
- **Relief and haze:** the relief is exaggerated ×3, and the haze and limb glow are stylised. Both are covered by "Animation · not to scale".

## Render

- **Cost:** about 22–29 s per frame as stills (space about 6 s). A full v2 render is about 3 h CPU, and every frame changes. It runs in 2 h chunks and resumes.
- **Still weak:**
  - 12.2–12.8 s, the last fast part of the dive: the ground is heavily motion-blurred. It reads as speed, not detail.
  - The ground beyond the rover shows faint strip seams from the CTX source mosaic.
  - Viking's bluish dark basalt shows as a blue-violet patch east of Jezero in the rise.

## Full render (Jan 2, v2.0)

- **Tweaks before the render (Manager, Jan 1):** the motion blur shutter in 12.2–12.8 s is cut from 0.12 to 0.05, and the Jezero pin ring is 1.75× bigger.
- **Render:** 653 frames. It ran from 22:31 to about 01:20 UTC+1 in two chunks, and all frames passed a PIL check.
- **MP4:** 29.79 s, 1080×1920, 24 fps, H.264 + AAC, about 35 MB. It is not in git.
- **Live card check (Jan 2, 01:23 UTC+1):** `Humans living on Mars`, 0 of 25 solved. This matches `card.json`.
- **Frame sheet:** `mars-v2-sheet.jpg` (15 frames, 1.0–28.6 s).
- **Story, captions, voice and timing:** unchanged from the QA-approved v1.
