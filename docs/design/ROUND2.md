# Parallax look: Round 2 (mockup, Dec 14 2026)

This is a mockup only; `main` is unchanged. It sits on top of the live Bold look. The mockup files are `docs/design/round2.css` and `docs/design/round2.js`, which are injected into the real page for screenshots. The comparisons, live Bold next to Round 2, are in `docs/design/round2/`: feed, goal (Moon base, Cancer blood test), Watch, Ideas and Plus on phone, and feed, goal, Ideas and Plus on desktop.

## What's new

1. **Goal "planets" instead of dark footage.** Every goal's hero is a light-glass scene drawn in code: a glass sphere holding the goal's own avatar image, orbit rings, a light trail and the glowing progress bead. Each goal gets its own tint from its name. It is bright on all 26 goals and needs no new photos, so there are no new licences. The goal's video stays one tap away under Watch.
2. **One identity.** A lit logo mark (the apex is the glowing bead), a single 1.75px icon stroke, a glass pill under the active tab that morphs between tabs, gradient focus rings, and the bead reused in the loader and the heroes.
3. **Motion and the quieter pages.** Pages fade in, cards settle and progress bars fill, all in 300ms or less. Motion is off for reduced motion and on low-end phones. Ideas and Challenges get glass tiles lit in the goal's hue, not green. Plus and other page titles get the hero type. Watch's chrome becomes glass. Loading shows shimmering placeholders, and empty states are glass cards.

## Notes

- The hero visual is decorative: it shows no numbers and makes no claims. Imagery: each goal's existing avatar image, already used in the app today.
- Phase 2 builds the hero visual and logo into `index.html`'s render code, and adds numbers counting up. That can't be shown in still images.
- Option, if the owner prefers real photos: NASA and ESA public-domain or CC images for the space goals. That is more sourcing work, with a credit for each image.
