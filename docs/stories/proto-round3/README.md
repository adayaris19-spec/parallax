# Update stories, round 3 (Dec 2026)

Three update-first stories, each one continuous scene of its own kind:
- **Malaria** (`malaria-template.html`): a dot map the camera flies across. Build it the same way as `proto-malaria-v2` (put the world dots in place of `%%D%%`).
- **Quantum** (`quantum.html`): a race board that re-titles, re-sorts and grows bars.
- **TB** (`tb.html`): a promise timeline the camera pans along.

`common.js` + `common.css` hold the shared scene engine: beats, sound hits, sources sheet, progress line and the accent palette (ink and red as the base; blue, amber, violet and teal for players or tools; green for "what to watch next"). The fonts and photos are the ones in `proto-malaria-v2`. `snd.py` renders a recording's sound from the page's event log; `rec.js` records a story.
