# The 3 audience-builder Reels: every line on screen (for QA)

**QA: GO (Dec 31)**, with its fixes applied: the DART credit line and source URLs, the frame-1 label visible from frame 1, the MOXIE sound date and photo label, and no repeated lines in 47/47.

Rendered Dec 31 with `tools/social-render/render.mjs`: 1080×1920, 30 fps, H.264 + AAC, loudness-normalised. A small corner logo ("Parallax") shows throughout, except on the end card, which does the introduction. The sound is an original pad and effects synthesised by `tools/social-render/audio.py` (no samples, nothing licensed), plus NASA's real recording of MOXIE in the MOXIE Reel. Files: `social-paralysis-v2.mp4` (21.2 s), `social-dart-v2.mp4` (23.2 s), `social-moxie-v2.mp4` (21.2 s), each with a cover JPG (frame 1). The MP4s aren't in the repo.

## 1. 47/47 (spinal cord), 21.2 s

| Time | On screen | Source |
|---|---|---|
| 0–4 s (frame 1) | **47/47** · people with "motor complete" spinal cord injuries moved their legs on purpose · with an implanted stimulator switched on. | PNAS 2026 (`posts` #310), wording per QA |
| 4–8 s | About eight years after their injury, on average. | PNAS 2026 (8.3 ± 8.1 years) |
| 8–14 s | The trick: mild electrical stimulation from an implant on the lower spinal cord. · Every participant moved their legs voluntarily while it was on. · Not walking. One study. · Source line: "Reactivating spinal circuits to enable voluntary movement after clinically complete paralysis", PNAS, 2026 | PNAS 2026 |
| 14–17 s | Where does spinal cord repair really stand? | — |
| 17–21 s (end card) | Parallax tracks humanity's biggest goals: what moved, what's in the way. · This one: Repairing spinal cord injuries · @parallaxprogress · parallaxprogress.com | — |

Visual: a motion graphic of the spine with pulsing stimulation points. No footage, because none is in the public domain.

## 2. DART, 23.2 s (all images are real DART images except the crate photo)

| Time | On screen | Visual and source |
|---|---|---|
| 0–3.5 s (frame 1) | **Humans have already changed an asteroid's orbit.** · label: "Real image taken by NASA's DART, 2.5 minutes before impact" | DRACO image of Didymos and Dimorphos (NASA/Johns Hopkins APL). Label from NASA, "DART's Final Images Prior to Impact" ("about 2.5 minutes before the impact… from a distance of 570 miles (920 kilometers)") |
| 3.5–7 s | This is the spacecraft that did it. · NASA's DART, arriving at Vandenberg in its shipping crate, October 2021. | NASA photo KSC-20211002-PH-DNQ01_0011 (USSF 30th Space Wing); the caption is NASA's |
| 7–10.5 s | 26 September 2022. · label: "Dimorphos, 11 seconds before impact, from 68 km away" | DRACO image; NASA page: "11 seconds before impact… from a distance of 42 miles (68 kilometers)"; date: NASA Science |
| 10.5–12.6 s | label: "2 seconds before impact" | DRACO penultimate image (NASA image article "DART's Penultimate View": about 2 seconds before impact) |
| 12.6–13.6 s | label: "The last image. The signal stopped at impact." · the sound cuts to silence | DRACO final partial image; NASA page: "impact occurred during transmission of the final image to Earth, resulting in a partial picture" |
| 13.6–17 s | It hit Dimorphos on purpose. · Dimorphos is a small moon of the asteroid Didymos. The impact shortened its orbit. · Source line: Date: NASA Science, "Didymos & Dimorphos". Orbit change: PNAS, 2023. Images: NASA, "DART's Final Images Prior to Impact". | Promise #167 verdict sources |
| 17–19 s | NASA estimates less than half of the near-Earth objects 140 m or bigger have been found. · Source line: NASA, Near-Earth Object Observations Program | `goals.why` (planetary-defense) |
| 19–23 s (end card) | Parallax tracks humanity's biggest goals: what moved, what's in the way. · This one: Earth protected from asteroid impacts · @parallaxprogress · parallaxprogress.com | — |

**Image sources:** the timing and distance labels come from NASA's captions: https://www.nasa.gov/missions/dart/darts-final-images-prior-to-impact/ (2.5 min / 920 km; 11 s / 68 km; the final partial image) and https://www.nasa.gov/image-article/darts-penultimate-view (2 s / 12 km). QA: GO. The DART caption credits add "DRACO images shown as recorded on the detector (mirror-flipped, per NASA). Credit: NASA/Johns Hopkins APL." Images are not re-flipped. The red area in the last frame is part of NASA's image (where the data stopped), not our overlay. In v2 that frame has no darkening at all, so the strip of surface at the top shows as NASA published it.

## 3. MOXIE, 21.2 s

| Time | On screen | Visual and source |
|---|---|---|
| 0–4 s (frame 1) | **We've already made oxygen on Mars.** · label: "Real photo: NASA's Perseverance rover on Mars, April 2021" | PIA24542 (NASA/JPL-Caltech/MSSS), taken 6 Apr 2021 |
| 4–9 s | 20 April 2021. · A small device inside NASA's Perseverance rover, called MOXIE, split carbon dioxide from Martian air to make a small amount of oxygen. · label: "MOXIE being lowered into Perseverance (NASA/JPL-Caltech) · Sound: MOXIE on Mars, recorded 27 May 2021 (NASA/JPL-Caltech/CNES/IRAP)" · Source line: Date: NASA, "NASA's Perseverance Mars Rover Extracts First Oxygen from Red Planet", 21 Apr 2021 | Photo PIA24176 (NASA/JPL-Caltech). Sound: PIA26041, "The Sound of MOXIE at Work on Mars" (NASA/JPL-Caltech/CNES/IRAP), 9.6 s from 0:08, under the music |
| 9–14 s | It did it seven times that year. · A rocket home from Mars needs tens of tons of oxygen. Making it there could cut what has to be launched from Earth. · Source line: "Mars Oxygen ISRU Experiment (MOXIE): preparing for human Mars exploration", Science Advances, 2022 | `posts` #3; QA: "seven times between landing and the end of 2021" is supported |
| 14–17 s | Breathable air is one of the problems between us and Mars. | — |
| 17–21 s (end card) | Parallax tracks humanity's biggest goals: what moved, what's in the way. · This one: Humans living on Mars · @parallaxprogress · parallaxprogress.com | — |

## A one-line "what is Parallax" for each caption

Added to the end of every caption: "Parallax tracks humanity's biggest goals: what moved, what's in the way. This one is on parallaxprogress.com (link in bio)." This is the same line as the end card.
