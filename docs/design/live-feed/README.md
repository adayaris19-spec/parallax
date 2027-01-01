# The feed as a live newsroom: mockup (owner, Jan 1)

This is a mockup only. It isn't built into the app. It's drawn on the live `#/feed`, from real timestamps only:
- `posts.created_at`
- `promises.checked_at`
- `goal_stories.created_at`
- `goals.pulsed_at` (the last check)

- **The live strip:** it sits above Newest, Popular and Following. It shows a dot, then either "Reporting now" (only when a post landed under an hour ago) or "Last update N ago". Then the count of new posts in the last hour, the count today (UTC+1), and "last check N ago", plus a "today on Parallax" counter. When nothing has landed for hours, it says so plainly.
- **The desk:** the latest 8 things Parallax did, newest first, each with its time: posts by kind, promise checks and stories. A check that made a post is shown once, as the post.
- **Badges:** "Just in · 12 min ago" for under an hour, and "New · 3 h ago" for under 6 hours, taken from each tile's own time.
- **"↑ 2 new posts · tap to show":** a pill that would appear only when posts land while the page is open. A tap slides them in without a reload. It's shown here for the look only.
- **Signed in** (`in-*`): the same page without the intro. The counts cover only the goals you follow ("4 today on your goals").

The screenshots:
- `out-*`: signed out, real data at 16:30 UTC on Jan 1. The newest post was 69 minutes old, so the strip says "Last update 1 h 9 min ago".
- `live-*`: **simulated**, labelled on screen. It's the same data shown as if it were 12 minutes after that post: a pulsing dot and "Reporting now".
- `in-*`: signed in, with 5 followed goals.
- `quiet-*`: **simulated**, labelled on screen. A slow afternoon: "Last update 3 h ago · Nothing new since then."
