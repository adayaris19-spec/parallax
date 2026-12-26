# Six interactive touches (Dec 26 2026)

Built on branch `claude/interactive-touches`, from `main` at px-v82. The cache is px-v83. Not merged yet.

1. **Count-up numbers:** the big figures count up once, over 0.8 s, when they scroll into view. This covers the goal readout, the home stats, the briefing's "Where we are" and "Why it matters" numbers, and the Plus figures. Status bars fill as they appear. The real value always shows before and after; only the animation starts from zero.
2. **Since your last visit:** on a goal the visitor has opened before on this device, a badge such as "1 new advance since Mon" appears. It counts posts newer than the last visit; it says "advances" when all of them are advances and "posts" otherwise. The date is in UTC+1. It uses localStorage only, and if storage is blocked it shows nothing.
3. **Tappable problem map:** in the briefing's "What's in the way" card, each dot is one real problem. A tap shows the problem's title and status with an "Open this problem" link. When the card has a photo, the map appears under the text. The goal page's own problem map was already tappable.
4. **This week's movers:** a strip on the home page and the main feed: "Most movement this week: <goal> +3 · …". It counts posts from the last 7 days: each advance +1, each setback −1, added up per goal. It shows the top 3 by size, links each goal, and explains the count, with the date range, under "How it's counted". Promise checks and bottleneck posts are not counted.
5. **Share one number:** a share icon (or a long press) on a big number makes a 1080×1080 image card with the goal, the number, one line, **its source** and the goal's Parallax link. It uses the Web Share API with files where supported, and otherwise downloads the image.
6. **Follow feedback:** tapping Follow plays a quick fill and glow on the button, with `navigator.vibrate(10)` where supported.

**Motion:** every animation is off under `prefers-reduced-motion` and on low-end devices (2 or fewer CPU cores, or 3 GB of memory or less). The numbers then simply show their values.

**Checked:** Playwright on phone and desktop, in light and dark, with reduced motion and with storage blocked. No JS errors, and text contrast is WCAG AA. The screenshots are in this folder; the GIFs are not in git.
