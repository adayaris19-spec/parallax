# Parallax reframe: research and three directions (Dec 14 2026)

These are mockups only; `main` is unchanged. Each direction is a stylesheet applied to the real page: `base.css` plus one of `a-editorial.css`, `b-instrument.css` or `c-stark.css`, with `../round2.js` adding the real-photo goal hero. The mockups are in `mockups/`: `all-phone.png` and `all-desktop.png`. In each, the rows are feed, goal (Moon base) and Watch, and the columns left to right are **live Bold · A Editorial · B Instrument · C Stark**. Watch plays a different goal's video on each load, so the videos differ between columns.

## Research: what makes 2026 design feel "now"

I measured the type on 11 live sites on Dec 14 2026 (desktop, 1440px, Playwright computed styles). Their screenshots are kept out of this public repo.

| Site | Display type (measured) | Imagery | Colour | Credibility signal |
|---|---|---|---|---|
| Apple, iPhone page | SF Pro Display, 80px, weight 600, −1.5% tracking | Product photography as the page; 1260px tiles | White and #F5F5F7, ink #1D1D1F, one blue | Restraint, precision, nothing extra |
| NASA Science | Inter 80px bold; Public Sans body 17.6px / 1.65 | Full-bleed photo hero (1710px) | White page, black bands, one red-orange accent | Small, widely spaced uppercase labels ("LEARN", "PARTICIPATE") |
| SpaceX, Starship | D-DIN Bold, 100px, uppercase, line-height 0.95 | Full-viewport photo and video | Black and white only | Stark: almost no UI chrome |
| ESA | Notes ESA, 60px bold | Full-bleed (1440px) | Navy and white | Uppercase outlined buttons |
| Vercel | Geist 64px, weight 400, **−6% tracking** | Almost none; a single object | #FAFAFA, ink | Huge whitespace, light weights |
| Anthropic | Serif display 41px, sans 61px bold | Editorial illustration | Warm off-white #FAF9F5 | Editorial voice |
| Polestar 3 | Unica 32px, weight 400, −4% tracking | Full-bleed car photography (1440px) | Grey and white | Spec sheet: figures in a table |
| Linear, OpenAI, Nothing | Inter or custom sans, 44–48px, weight 500–590 | Product UI | Mostly neutral | Product as proof |

What they share, and what makes Parallax look dated today:
1. **Display type is bigger and lighter.** Leaders run 64–100px at weights 400–600 with tight tracking. Parallax's 700–750 weight at around 44px reads as a 2020 startup.
2. **Real imagery runs large.** Photography is the hero, often full-bleed, and is not boxed into cards.
3. **Colour is disciplined.** Neutrals plus a single accent. Gradients are rare.
4. **Credibility comes from precision, not effects:** hairlines, small widely spaced labels (NASA), spec tables (Polestar), and figures with captions.
5. **The chrome is quiet.** Bars and buttons step back; there are few shadows, little glass and few borders.

## Three directions

### A · Editorial (recommended)
**Idea:** Parallax as a magazine of human progress. Huge type, big real photography, extreme restraint, white space doing the work.
**Borrows from:** Apple's product pages (scale, #F5F5F7 tiles, one blue), NASA Science (full-bleed photo heroes) and Anthropic (an editorial voice).
**Tokens:**
- Type: Inter with optical sizing. Display 600, 64–96px, −4.5%; body 17px; numbers Inter 600 at 40–64px.
- Colour: white, surface #F5F5F7, ink #1D1D1F, muted #6E6E73 (5.1:1), accent #0066CC (5.6:1 with white text).
- Spacing: 88px section rhythm, 24px card padding.
- Radii: 22–28px tiles, capsule buttons.
- Motion: 240ms fade and rise on scroll, nothing else.

### B · Instrument
**Idea:** Parallax as mission control. Data-forward, measured and technical, like a report figure or a spec sheet.
**Borrows from:** NASA's 1976 Graphics Standards Manual (Swiss discipline, one red), Polestar's spec layouts and NASA's monospace labels.
**Tokens:**
- Type: IBM Plex Sans 500, 40–72px; IBM Plex Mono for labels, numbers and buttons (11px uppercase, +12% tracking).
- Colour: paper #F4F4F1 with a faint 64px ruled baseline, ink #111, muted #5E5E5A (5.9:1), signal red #D62A12 (5.0:1 with white text), used only for actions and blockers.
- Spacing: a strict grid with 1px ink rules.
- Radii: 2px.
- Motion: none beyond 150ms state changes.
- Imagery: framed in a grid cell with a "FIG. 1" caption.

### C · Stark
**Idea:** Parallax as a launch site. Bold condensed uppercase, full-bleed photography, black on white and nothing else.
**Borrows from:** SpaceX (D-DIN-style uppercase, full-viewport imagery, ghost buttons) and ESA (outlined uppercase buttons), translated to light.
**Tokens:**
- Type: Barlow Semi Condensed 700 uppercase, 52–120px, line-height 0.9; Barlow for body; labels 600 uppercase, +14% tracking.
- Colour: white, black, muted #5C5C5C (6.7:1). No accent.
- Spacing: 2px black top rules instead of cards.
- Radii: 0.
- Motion: none beyond hard cuts.

All three are light only, use free Google Fonts (Inter, IBM Plex, Barlow), use real imagery and no decoration, and keep Ideas free of green.

## Recommendation: A · Editorial

It is the biggest visible change, as the owner asked, and it is the safest fit for "credible, premium science": it speaks the visual language of Apple and NASA Science without copying either. B is the most distinctive and data-honest, but it is dense and can feel like a dashboard to casual readers. C is striking on the goal page, but all-caps hurts reading in a news feed with long titles. B's monospace labels could later be borrowed into A for data rows if the owner wants more of a precision feel.

## Known limits

- Real photos are in place only for Moon base (Apollo 17, NASA). The other 25 goals need a bright, licensed real image each, or a clean hero with no image. A and C depend on photography most.
- Watch is still its own full-bleed video, so its look changes least.
- The feed's goal cards keep their current content; only their styling changes.

## Sources

- Apple, Liquid Glass announcement (Jun 9 2025): https://www.apple.com/newsroom/2025/06/apple-introduces-a-delightful-and-elegant-new-software-design/
- Apple WWDC25, "Meet Liquid Glass" (type now bolder and left-aligned): https://developer.apple.com/videos/play/wwdc2025/356/
- Blink UX, NASA.gov reimagining and the Horizon Design System: https://blinkux.com/ideas/reimagining-nasa-gov-to-tell-sciences-most-important-stories
- NASA brand guidelines (Helvetica and Garamond; the worm as a supporting logotype): https://www.nasa.gov/nasa-brand-center/brand-guidelines
- NASA, "The Worm is Back": https://www.nasa.gov/general/the-worm-is-back
- Design Week on the 1976 Graphics Standards Manual reissue: https://www.designweek.co.uk/issues/1-7-june-2020/the-worm-standards-manual-book/
- type.today, Styrene in use at Anthropic: https://type.today/en/journal/anthropic
- Webflow, web design trends 2026 (opinion): https://webflow.com/blog/web-design-trends-2026
- Live sites measured on Dec 14 2026: apple.com/iphone, nasa.gov, science.nasa.gov, spacex.com/vehicles/starship, esa.int, linear.app, vercel.com, anthropic.com, nothing.tech, polestar.com/us/polestar-3, openai.com
