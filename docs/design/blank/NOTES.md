# Parallax from a blank canvas: calm luxury, ice and silver (Dec 14 2026)

These are standalone prototypes. They do not patch `index.html`, and `main` is unchanged. Open them over any local web server from this folder: `home-a.html`, `home-b.html`, `goal.html?g=<slug>` and `story.html?i=<n>`.

**Data:** a real snapshot taken from the live app on Dec 14 2026.
- `data.json`: 26 goals, 591 problems with their real states, chapters, and the years-to-go figures.
- `stories.json`: 10 recent sourced posts.

**Images:** public-domain NASA photos.
- Apollo 17 Station 5, as17-145-22162.
- New Caledonia lagoons from ASTER, PIA12502 (NASA/GSFC/METI/ERSDAC/JAROS, U.S./Japan ASTER Science Team).

**Fonts:** Instrument Serif and Inter, both free from Google Fonts.

The comparisons, with today's live app always in the first column, are in `mockups/`: `home-phone.png`, `goal-phone.png` (which includes the story screen), `home-desktop.png` and `goal-desktop.png`. The two 10-second home recordings are not in git; they were sent as files.

## The system

- **Feeling: calm luxury.** Huge space, few things on screen at once, everything aligned.
- **Colour: ice and silver.**
  - Background: ice white #F7F9FC to #EEF3F8.
  - Lines: silver #C9D3DE.
  - Text: cool ink #0D1522.
  - One deep blue, #2E5B94, for the "years to go" arc and accents.
  - Red #B4323C appears only for "blocked".
  - Always light.
- **Type:**
  - Goal names and headlines: Instrument Serif, an editorial serif.
  - Every number: Inter at weight 200, set very large (up to 184px), like a fine watch face.
  - Labels: small caps with wide tracking.
- **The dial:** each goal's signature. It is a watch-like instrument with one tick per real problem, arranged around the circle by chapter. The tick shows the state: solved is long, moving is medium, blocked is a red mark outside the ring, and not started is a short hairline. An outer ring is a year scale running clockwise from 2026, and the blue arc marks the "at today's pace" window. For Moon base that is 2041–2061, from the page's own "15–35 yrs". The big number in the centre is problems solved.
- **Motion:** slides fade and rise as they arrive, the dial's ticks draw in one after another, and the year arc sweeps in. The photos shift slightly against the text as you swipe. All of it is off under reduced motion.

## Screens and originality check

| Screen | What it is | What's new that Apple, NASA, SpaceX or Linear don't do |
|---|---|---|
| **Home A: full-screen swipe** | One goal fills the screen. The goal is either a real photo or, without one, its dial as the visual. The goal name is in serif, with one huge number (problems solved), years to go, what is moving, and the one blocked problem. Swipe to the next goal; a silver rail and a counter show where you are among the 26. | Every slide is a live measurement of a real goal, not a product or a story. You flip through humanity's goals like a portfolio, and each one carries its own distance. |
| **Home B: scrolling feed** | An editorial masthead with the date, then calm, widely spaced stories: serif headline, one-paragraph summary, the source, and a mini dial for the goal it moves. Every few stories, a glass "goal status" card with a photo, dial and figures. | Each story carries a tiny instrument of the goal it moves, so you see the news and the distance in the same glance. |
| **Goal: numbers first** | The dial is the hero (about 560px), with the solved count at its centre. Then three huge figures (years to go, moving, blocked), a real photo band, and the chapters as a calm list with their problem ticks. | The goal's own data is the centrepiece and the art: a unique dial per goal, readable in one look and drawn only from real problems. |
| **Story** | A large serif headline, the lede, the photo, a "What it moves" glass panel with the goal's dial and the problem it concerns, then its sources in large type. | Every story ends by showing exactly which problem it moves on the goal's dial, with the sources as prominent as the headline. |

## How the layout differs from today (the owner needs to confirm)

1. **Home:** today it is a landing hero, three tilted goal cards and stats. The new home is either **A**, one goal per full screen with swiping, or **B**, an editorial story feed with a masthead. Either way the landing hero goes.
2. **Navigation:** the phone's five-tab bottom bar becomes a slim floating capsule with four sections: Goals, Feed, Watch and Ideas. Challenges, Plus and sign-in would move behind it, to be decided. On desktop, a quiet text menu at the top replaces the search-first header. Search would move behind an icon.
3. **Goal page:**
   - Today: a photo card with title and two readout boxes, then tabs.
   - New: the dial leads, then big figures, a photo band and the chapter list.
   - The Overview, Posts and Promises tabs are not shown in the prototype. They would stay below, as sections or tabs.
4. **Stories:** the post card becomes a full reading page with a "What it moves" panel and sources.
5. **Not redesigned in this pass:** Watch, Ideas, Challenges, Plus and Settings. They would follow the same system after the owner picks a home.

## Limits

- Only Moon base and Coral reefs have real photos; other goals use their dial as the visual. Each goal needs a bright, licensed photo before launch, or keeps the dial.
- The snapshot is static; a real build would read the live data.
- The stories here are the "one to read" post per goal, so all ten are "Step forward" posts.
