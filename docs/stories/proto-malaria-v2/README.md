# Malaria story prototype, round 2 (Dec 2026)

The same story, told as an update (it opens on the event and its date) in one continuous scene: a single dot map that the camera flies across, with cards that grow out of each pin. There are no slide cuts.

- `template.html`: the page. `mkworld.py` writes the world dot map (GLOBE land mask) that is put in place of `%%D%%` to make `index.html`. The built file is about 330 KB, so it is not committed.
- `snd.py`: renders the recording's sound from the page's event log. `rec.js`: the recording script.
- Photos: CDC PHIL #5814 (Jim Gathany) and President's Malaria Initiative, both public domain. Fonts: Inter (SIL OFL 1.1).
