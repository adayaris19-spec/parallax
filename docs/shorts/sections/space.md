# Section: Space

Shared memory for this section's chats. Only this section's chats edit this file. Read `docs/shorts/HANDBOOK.md` first.

- **Goals:** A permanent human base on the Moon, Humans living on Mars.
- **Likely sources:** NASA, ESA, JAXA. Check rights for each item.
- **Chat now:** Shorts · Space · Moon base (started Dec 9).

## Videos

Status: planned → gates passed → sent, waiting for the owner → approved and saved, or changes asked (one re-render) → stopped and reported.

### A permanent human base on the Moon (`moon-base`)

| # | Title | Status | Sent (UTC+1) | Owner's verdict | Saved as |
|---|---|---|---|---|---|
| 1 | The night (one-take reel) | Render 58 not approved. Owner, Dec 10: "It looks low quality ... The movements look static and sahdows off. No details ... push yourself up to a higher standard." It was NASA's concept painting with effects, which can't move in depth or recompute shadows. Real-3D test round 1 (5 s clip + 3 stills; LOLA 5 m terrain, computed shadows from the true Sun, camera moving in depth) sent Dec 10 ~14:20 as a test. Own read: not yet real; NASA hardware looks like plastic and blows out at night, second half mostly black with the camera stopped, repeating pebble shadows. Round 2 (detailed hardware, no clipped white, lamp-lit night, camera pan, varied rocks) sent Dec 10 ~17:40. Own read: still reads as CG; lamp-lit ground flat and soft, hardware too clean. Owner, Dec 10: "the start is good. It's just like the way it's moving ... Definitely go a third round ... a lot of details ... physically what you're putting down is right, like the speed, the shadows". Round 3 (one clock for Sun, shadows and rover; 41 physics checks, 37 pass; raking work lights, VSAT arrays, rover chassis) sent Dec 11 ~00:50. Own read: best night frame yet; time-lapse middle jumps (shadows step, Earth's clouds flicker); hardware still clean. Waiting for the owner. No full render before the owner likes a test (scripts on claude/shorts-system, `tools/shorts-lab/film_*.py`) | Dec 10 00:57 (render 58); Dec 10 ~14:20 (3D test 1); Dec 10 ~17:40 (3D test 2); Dec 11 ~00:50 (3D test 3) | Render 58 not approved (Dec 10): low quality, static, shadows off, no detail. 3D test: owner, Dec 10 ~14:50 (via Manager), "on the right track"; exempt from the continuous-video rule (it is one take already) |  |
| 2 | Around the Moon | v2 planned Dec 9: counter (years since 1972), 2009 study clipping, timeline, light fill; Artemis II crew footage kept untouched. Waits for graphics, light |  |  |  |
| 3 | Polar ice | v3 rejected by the owner Dec 11 ("lit so boring"). v4 plan Dec 11: VIPER on sunlit polar ground, then a rise to orbit where the real M3 ice map (Li et al. 2018) appears. Sent to the Manager for the owner; not to render |
| 4 | Digging | v2 planned Dec 9: NASA/USRA study clipping, light fill, IPEx excavator composited on lunar ground (one sample to the owner first). Waits for graphics, light, composite |  |  |  |
| 5 | The plan | v2 planned Dec 9: day-to-night on lunar ground for the never-shuts-down line, light fill. Waits for light |  |  |  |
| 6 | Forecasts | v2 planned Dec 9: clippings of the 1990, 2005 and 2013 forecasts, night falling over empty ground. Waits for graphics, light |  |  |  |

### Humans living on Mars (`mars`)

| # | Title | Status | Sent (UTC+1) | Owner's verdict | Saved as |
|---|---|---|---|---|---|
| 1–6 | | not started | | | |

## Footage and sources found

(Per goal: exact originals with their rights, so the next chat doesn't search again.)

### Moon base (Dec 9)

All NASA items are US government works (public domain); credit as given.

| Source | Size | Use | Notes |
|---|---|---|---|
| SVS 4770 `southpole_2deg_2160p30.mp4` (147.4 s, a year of 2024 light within 2° of the south pole) | 3840×2160 | video 3 | The plain version still shows a faint graticule (a circle and cross lines). Never-lit floors are pure black. |
| SVS 4770 `sp_illum_2deg.tif` | 1920×1080, 8-bit | mask only | Share of 2024 each pixel was sunlit, same view as the 2deg film. 12.2% of the frame is 0 (never lit): the permanently shadowed floors. |
| SVS 5074 Mons Mouton (`horizon`, `flyin`, `tilt` 12 s, `nadir_plain`, `nadir_lola`, `telescope`, `earthview` 7 s, `earthrise` 10 s) | 3840×2160 | videos 3, 4 | `earthview`/`earthrise` show Earth on the polar horizon but the sky is about 45% of a vertical window: fails the 15% black limit. |
| NASA Moon Base update, Oct 2026 (rovers), 158.4–167.4 s | 4K | video 3 end | VIPER concept; black about 0.55 before the light fill. |
| VIPER real hardware: `VIPERMoonRoverEgressTest`, `GRC-2023-CM-0119`, `GRC-2022-CM-0102` | 1920×1080 | not usable | Below the 1920-px-tall window rule. |
| Henderson et al., EPSC 2026, doi 10.5194/epsc2026-1186 | text | video 3 clipping | Exact words: "the physical form, abundance, and spatial distribution of lunar volatiles remain poorly constrained." |
| LUWEX, Kiewiet & Zabel (DLR), 2025, elib.dlr.de/215973 | slides | video 3 clipping | Title: "A Complete Process Chain Demonstration of Lunar Water Extraction and Purification". The PDF is mostly images; the process claim comes from the Parallax post. |

## What worked and what didn't

- Dec 11, owner on v3 (a year of light over the pole from above): "I hate the moon base vid 3, it lit so boring all im looking is a random design of a moon close up." Lesson: start on a subject people recognise (a rover, a lander, a person); a data idea that is invisible to a normal viewer doesn't count as something happening.

- Dec 9: the year-integrated illumination map (SVS 4770 `sp_illum_2deg.tif`) marks exactly the never-lit ground, so the light recipe can lift only those floors and stay true to the data.
- Dec 10: SVS 4770's light sweeps round the pole in seconds, so a span that is sunlit at one sample can still be half in night at the shot's first frame. Measure brightness across the whole span (I sampled every 5 s; not enough).
- Open (ours): the clippings in videos 2 and 6 use the papers' titles; before render, swap in each paper's own sentence with the target year, or keep the title if none says it.
- Dec 9: real VIPER footage exists only at 1080p; Earth-on-the-horizon shots at the pole fail on black sky.


## Needs from the pipeline chat

(A recipe, gate or template change this section needs. The pipeline chat reads this.)

Asked Dec 9 by Shorts · Space · Moon base. The plans in `tools/shorts/plans/moon-base/` name these as a `recipes` list on each shot and a top-level `graphics` dictionary; rename fields freely, and tell us here.

1. **Plan hook:** `shots.py` reads `shot.recipes` (a list of `{name, ...params}`, applied in order) and top-level `graphics` (keyed items a shot names with `use`).
2. **`light`, mode `scatter_fill`** (video 3 first; also 2, 4, 5, 6): lift only pure-black ground to a never-black floor.
   - `mask`: an optional data image marking never-lit pixels (SVS 4770 `sp_illum_2deg.tif`, 1920×1080, same view as the 2160p film, so scale ×2).
   - `fill_from`: `plate_year_max` (each pixel's brightest look across the whole plate, for pixels ever lit) or `plate_own_shadows` (the colour of the plate's own shadows).
   - Never-lit floors have no detail in the source (the handbook's flat-grey risk). Please test s1 of video 3 first; if it reads flat, a LOLA-based relief for the fill is the next idea, or keep the lift very low.
3. **`light`, mode `day_to_night`** (videos 5 and 6): a travelling shadow edge along the plate's Sun direction, never-black fill.
4. **`graphics`**: kinds `clipping` (quote, cite), `timeline` (items), `counter` (from, to, unit). Thin type over moving footage.
5. **`composite`** (video 4, l6): the IPEx excavator from NASA's 2022 test footage onto sunlit lunar ground, lit to match. One sample to the owner before the video uses it.
6. **Graticule on SVS 4770's plain 2deg film:** a faint circle and cross lines are burned in. Either a static thin-line cleanup in `light` (the lines don't move; the terrain under them does) or a gate exception. Please say which.
7. **Pre-render and post-render gates disagree on light-lifted SVS 4770 shots** (Dec 10, Moon base 3). `pregate.py` passed s4 and s5, but the finished video had 37% black at s4's first frame (run 48519255327), then 15–29% across s5 at 140–146 s (run 48521887828; 12.67 s in the video). Either pregate samples too few frames of a plate whose light moves fast, or the lift in `shots.py` differs from what pregate measures. Please make pregate catch it, so no render is spent on a shot that will fail. Possibly also a stronger never-black floor in `scatter_fill`.
8. **Continuous video (Dec 10):** Moon base 3 v3 is one source with a speed ramp (about 2x on the descent, about 10x on the fixed year of light) and our slow push across the join. It needs `light` `plate_own_shadows` on a moving camera, and a speed ramp within one shot.
9. **Moon base 3 v4 (Dec 11)**, all to confirm before a render:
   - **Reverse playback:** a leg with a negative `speed` (the SVS 4770 descent played back as a rise).
   - **`data` on a NASA Moon view:** M3 surface-ice detections (Li et al. 2018, PNAS, doi 10.1073/pnas.1802345115) registered to the SVS 4770 polar view as the camera rises. Rights (checked Dec 11): the paper and its figures are CC BY-NC-ND 4.0 (Crossref), so no derivative and no commercial use. Don't overlay or restyle the paper's figure. Use the M3 data itself (NASA PDS, public domain), or NASA's own Aug 2018 release image of the map (credit NASA; not located yet). Fallback: a figure clipping (the study's map as an image in the `clipping` style).
   - **`lamps`** (optional): VIPER's lights on the concept animation, rover update 133.6–139.9 s.
