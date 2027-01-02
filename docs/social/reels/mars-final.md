# Mars Reel: the final pass (Jan 2)

The owner asked for one finished version with the look pushed as far as Blender can go. The story, narration, voice, captions, timing, facts and goal card are unchanged from v3 (QA GO, fe76db5). Only the look changed.

## Weak spots fixed

- **CTX strip edges from high up:** the CTX mosaic (`mars_layers.py`) is now destriped. The script finds the strips' angle (−7°), then removes the brightness offsets that stay constant along a strip but step across it. Its pink colour blotches are calmed (chroma blurred more and softened to 60%). This changes brightness offsets between image strips only, not the shape of the terrain.
- **Grain in the low sky:** ground frames (13.4–22.8 s) render at 6 samples with a tighter noise threshold (0.02), and the denoiser uses the accurate prefilter.
- **Rim light on the rover:** a warm disk light sits behind the rover, opposite the camera. It reaches the rover only (light linking) and casts shadows, so only edges and wheel treads catch it.
- **HiRISE layer:** its brightness is renormalised to a mean of 1 after the contrast curve, with a round, soft edge instead of a square one.
- **The DTM edge artefact in the rise (24.2–24.7 s):** see the next section.

## The ridge and the square at 24.2 s (QA's question)

- **What QA saw:** in v3 there is a sharp ridge just left of the rover and a straight light band with a square outline to its right. The first final test removed both.
- **The test:** with the CTX DTM bump switched off, both disappear; with linear or cubic sampling, both stay. So both come through the CTX DTM bump, not the HiRISE layer or the colour mosaics.
- **Where they are:** a ray-cast from the 24.2 s camera to the ground gives their longitude.
  - **The band is at about 77.65°E,** about 21 km east of the site. That is inside the DTM's edge zone (the outer 12% of the file, 77.63–77.70°E). There, v3 blended the heights toward a flat mid value, so the real height stepped to that value and drew a false scarp along the file's edge. The "square" is that edge, all round. **This is an artefact, and it is removed.** The bump now uses the DTM's own heights and fades its strength at the edge instead.
  - **The ridge is at about 77.30–77.36°E,** 9–14 km west of the site, inside the DTM's full-weight area. There the DTM rises about 550 m: −2444 m at 6 km west, −2225 m at 8 km, −1897 m at 10 km. **This is real relief, and it is kept,** exaggerated ×3 like all the relief ("relief exaggerated" in the credits).
- **Earlier mistake, corrected:** my first note to the Manager and QA called the square "faceted 20 m CTX-DTM cells" and faded the bump near the rover. Both were wrong. The fade would have flattened real relief, so it was removed before the full render.
- **Evidence:** `mars-final-ridge-check.jpg`: the DTM hillshade with the ridge (cyan), the band (orange) and the edge zone (magenta) marked, then the v3 frame, the bump-off test and the final.

## Realism added

- **Rover:** a dust coat on every rover material, heavier on upward-facing parts, broken up by noise. After years in Jezero, Perseverance's upper deck is dusty in NASA's own photos.
- **Ship (the hook, 0–10 s).** It is still a generic design, not a real vehicle.
  - Panel seams with rivet rows, and slightly darker seam lines.
  - Crinkled silver MLI blankets on the habitat's end sections, and stronger crinkled gold foil on the service module.
  - Ribbed radiators, plus one more below the hull (kept out of the view of Mars).
  - 12 handrails with standoffs, 44 greebles and 8 small tanks.
  - Finer solar cells with frames and spars on both wings.
  - Paint wear and uneven roughness (specular breakup).
  - A cool rim light that lights the ship only.
  - A faint Earthshine fill while Earth is near.
- **Grade (`mars_post.py`):** a gentle S-curve and a wide warm halation on bright areas, on top of v3's grade.

## Cost

- **Per frame:** ground frames take about 75–85 s (v3: about 45 s). Ship frames are about +2 s. Dive and rise frames are about the same as v3.
- **Full render:** about 6.5 h in 2 h chunks, plus about 17 min of grading.

## Data and credits

The data is the same as v3: no new sources, so the credits are unchanged (`mars-v3.md`).
