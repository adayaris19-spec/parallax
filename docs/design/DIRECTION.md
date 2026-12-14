# Parallax look: "Daylight Glass" (proposal, Phase 1)

Design chat, Dec 10 2026. Owner approved the proposal on Dec 11; applied to `index.html` on branch `claude/design-look` (screenshots in `docs/design/phase2/`), waiting for the owner to approve the result before merge.

## Rule (owner, Dec 14 2026)

**Parallax's identity is credible, premium science and progress, not playful or gamey.** Futuristic means precise, real and refined, like Apple's product pages, Stripe and high-end editorial science. It never means illustrated toys. So:
- No decorative illustrations, spheres, orbit rings or pastel washes behind media.
- Goal heroes use real photography or footage: bright, crisp, framed editorially and credited. A goal with no good bright image gets a clean light surface and no image.
- Accents such as the progress bead stay small and quiet.

## Why it looks old today

1. **It turns dark on its own.** `index.html` follows the phone's dark-mode setting (`prefers-color-scheme: dark`), so on a phone in dark mode the whole app is near-black.
2. **"Space windows."** Even in light mode, the goal page hero, the post covers and the problem maps are dark navy plates with starfields. They are the darkest, heaviest parts of the page.
3. **Flat grey surfaces.** Cards are white on warm grey with thin lines. Clean, but it reads like 2020 SaaS, not a 2026 product.

## The direction

Light only, always. Clear glass surfaces over a soft daylight sky, one electric accent, instrument-style numbers.

- **Material:** clear frosted glass (`backdrop-filter: blur(28px) saturate(1.9)`), a bright top edge that catches light, soft blue-tinted depth shadows. Same idea as Apple's Liquid Glass, applied with restraint so text stays readable.
- **Light:** a pale sky behind everything (faint blue, cyan and lilac light, no dark areas).
- **Dark plates become daylight windows:** the goal hero keeps its photo, under a white veil, with dark text. Readout tiles are frosted white.
- **Bars:** the phone tab bar floats as a glass capsule; the top bar is clear glass with no hard line.
- **Accent:** one indigo to violet to cyan gradient, used only for the main button, the selected tab and progress fills. Little green, per the owner's rule.
- **Type:** keep Geist and Geist Mono (free, already loaded). Tighter display tracking, headline ink that fades into indigo, numbers in mono.
- **Shape and motion:** capsule buttons, 22px cards, 14px inner radii. One easing curve (`cubic-bezier(.32,.72,0,1)`, 280ms), a 2px lift on hover, a 0.97 press. All motion is off under `prefers-reduced-motion`.
- **Watch:** the video stays full-bleed (video is the content). Buttons and chips become clear glass.

## Tokens

| Token | Value |
|---|---|
| Background | `#F3F5FA` plus sky light (`rgba(150,175,255,.35)`, `rgba(170,230,255,.32)`, `rgba(220,200,255,.30)`) |
| Ink / ink2 / muted | `#0A0F1F` / `#323A4E` / `#5D6578` (muted on background: about 5.3:1, passes WCAG AA) |
| Accent gradient | `#3A49F5` to `#7B5CFF` to `#1FB6E8` |
| Status | solved `#0B7A53`, progress `#9A5F00`, blocked `#C42F3A` (all about 4.8–5:1, AA as text) |
| Glass | `rgba(255,255,255,.58)`, edge `rgba(20,30,70,.07)`, highlight `rgba(255,255,255,.95)` |
| Shadow | `0 14px 34px -16px rgba(40,52,120,.18)` plus a 1px inner highlight |
| Radii | cards 22px, inner 14px, buttons and bars capsule |
| Type | Geist 400–700, Geist Mono 400–500 |
| Motion | `cubic-bezier(.32,.72,0,1)`, 280ms |

All of it is in `docs/design/daylight-glass.css`, a stylesheet loaded on top of the real page. Phase 2 folds it into `index.html`.

## Mockups

Rendered from the real page (live data) with Playwright, today on the left and proposed on the right: `docs/design/mockups/`.

- `feed-phone.png`, `feed-desk.png`
- `goal-phone.png`, `goal-desk.png` (Moon base)
- `watch-phone.png`

## References

- Apple, Liquid Glass, announced June 9 2025: https://www.apple.com/newsroom/2025/06/apple-introduces-a-delightful-and-elegant-new-software-design/
- Apple Human Interface Guidelines, Materials: https://developer.apple.com/design/human-interface-guidelines/materials
- Vercel's Geist design system (the typeface Parallax already uses): https://vercel.com/geist/introduction
- Stripe (stripe.com): light pages, soft gradient light, one strong accent.
- OpenAI (openai.com): light, airy, lots of white space, restrained type.

## Known limits

- Clear glass costs GPU on older phones. Blur stays on cards and bars only, not on every element.
- Post covers with photos get a white veil at the bottom, so some of the photo is lighter than today.
- `--faint` (`#8E95A6`, 2.75:1) is for icons and dividers only. Phase 2 moves any small text that uses it to `--muted`.
- The mockups cover feed, goal page and Watch. Phase 2 restyles every page (Ideas, Challenges, Plus, settings) with the same tokens, and checks contrast on each.
