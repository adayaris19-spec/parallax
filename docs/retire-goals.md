# Retiring and merging goals (owner, Dec 27)

To focus Parallax on fewer, more interesting goals, a goal can be retired without losing anything:
- **Status `retired`:** every job (pulse, media, stories, costs, ideas, promises, emails, share previews) runs only on `ready` goals, so its AI spend stops at once. Seeds don't touch it.
- **Data kept:** its tree, posts, evidence and kit stay. Its old posts stay in the feed's history.
- **Hidden from search and suggestions:** goal lists already show only `ready` goals.
- **Its page:** stays reachable with a short "This goal is retired" note. A **merged** goal redirects to the goal it went into, at the problem that covers it. Its share page `/g/<slug>/` becomes a redirect too (`scripts/build-share.mjs`).
- **Followers and alerts:**
  - For a merge, followers now follow the target goal, and watchlist and push alerts switch to it.
  - For a plain retire, its alerts stop and the follows stay as history.
- **Undo:** everything is logged in `goal_retirements`. `setup/retire-goals-undo.sql` restores it exactly, newest first. This was tested on a local Postgres, before and after.

Applied by `setup/retire-goals.sql`:
- `cheap-desalination` merged into `clean-water` (problem b1.1, "Make seawater desalination cheap and low-energy enough for poor coastal regions")
- `cure-hiv` retired
- `lab-grown-organs` retired
- `cure-type-1-diabetes` retired
- `end-depression` retired
- `restore-sight` and `spinal-cord-repair` stay (frontier tech: bionic eyes, gene therapy, neural bypass)

To retire another goal later: `select parallax_retire_goal('<slug>');`, or `select parallax_retire_goal('<slug>', '<into-slug>', '<node-key>');` for a merge. Undo with `select parallax_unretire_goal('<slug>');`, newest first.

Saving: about $0.7–0.9 a month per quiet goal (4 weekly checks at about $0.07, plus post-driven photos, stories and rewrites), so about $3.5–4.5 a month for these five.

Priority checks (pulse `PRIORITY_EVERY_HOURS`): off by default. Daily checks for every priority-area goal were about $20 a month, which the owner turned down; a cheaper plan comes from the Finance chat.
