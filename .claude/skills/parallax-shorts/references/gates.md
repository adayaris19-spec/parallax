# Gates

Limits live in `tools/shorts/template.json` (`timing`, `words`, `gates`). Change a limit there, once, with the reason in `docs/shorts/PROGRESS.md`; never per video.

## Before rendering (`voice.py`, `pregate.py`)

| Check | Limit | Fail or warn | When it fails |
|---|---|---|---|
| Every script word heard back by the recogniser | 100% | fail | Reword (a word the recogniser mishears, a viewer may too: "crewed" → "with people") |
| Length | 20.0–25.0 s | fail | Cut or add words; the message says by how much |
| Hook starts / ends | by 1.0 s / by 3.0 s | fail / warn | Shorter hook |
| Hook words, sentence words | ≤ 10, ≤ 12 | warn | Split the sentence |
| Peak start | 50–70% of the length | warn | Move a line before or after the peak, or `pause_before` |
| Shots | 7–9; 2.0–3.5 s each (last ≤ 4.5) | warn (under 2.0 s: fail) | Add or merge shots, `weight` |
| Enlargement | window ≥ 1920 source px tall all through the move (scale ≤ 1.0) | fail | Larger `h`, a smaller move, or a 4K/vertical original |
| Window inside the frame | — | fail | Move `cx`/`cy` |
| Source span | `in` + length × speed ≤ `out` and the file's end | fail | Earlier `in`, or less narration on that line |
| Cut inside the span | frame-to-frame jump > 28 levels and 4× the median | fail | Put `in`/`out` between the source's cuts (`scan.py` lists them) |
| Picture change inside the span | structure match < 0.45 between samples 0.5 s apart (low-res, blurred, normalised) | fail | A dissolve, cut or overlay in the source: choose another span |
| Brightness swing (fade) | max/min > 1.8 | warn | Usually a fade in the source |
| Text or logo | OCR score ≥ 0.6, every 1 s and at in/mid/out | fail | Another span or crop; `allow_text` only for real lettering in the scene |
| Black pixels (< 6/255) | > 15% fail, > 2% warn | | Space sky is the usual warning; keep it under 15% |
| Flat cells (6×10 grid, std < 2) | > 40% fail, > 15% warn | | Reframe onto the subject |
| Dark frame | mean < 14 | fail | |
| First frame | mean ≥ 35 | fail | Open on the brightest, fullest picture |
| Still | only `made: true`, with a move | fail | |
| Light across a cut | ×2 | warn | Pick spans with closer brightness or reorder |
| Same clip in another plan of the goal; already seen by the owner | overlap of spans | fail | Another clip |

## After rendering (`postgate.py`)

| Check | Limit |
|---|---|
| Length, size | 20–25 s; 1080×1920 |
| Loudness, true peak | −16 to −14 LUFS; ≤ −1.0 dBTP |
| Black / flat in any frame, dark frames, first frame | as above |
| Frame-to-frame flash (not at a cut) | mean jump > 40, or a one-frame spike > 15 |
| Light at each cut | ×2 (warn) |
| Subtitles | ≥ 1.2 s each (warn), ≤ 22 characters a second (warn), one line ≤ 830 px (warn; two lines fail), never two at once, inside the video |
| Repeated picture across the goal's videos | difference hash of each shot's middle frame, ≤ 8 bits apart |

The contact sheet shows each shot's middle frame, brightness, black and flat share, momentary loudness, and the subtitles on a timeline, with every fail and warning.

## Owner decisions

`"accept": {"<gate word>": "reason"}` on a shot turns that gate's fails for that shot into "OWNER DECISION NEEDED" warnings on both sheets. Only for limits marked draft in `RULES.md`, never for settled rules, and always named in the hand-over.

## Known limits of the gates

- OCR finds text and lettered logos; a logo with no letters is not found. The footage sheet look covers it.
- An inset picture that fades in slowly over a zoom (NASA compilations do this) can pass the structure gate.
- The gates cannot judge whether a picture shows what its line says, or whether a claim is true. That is the writer's job and the one look at the footage sheet.
