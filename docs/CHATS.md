# Parallax chats

Which chat does what, so nothing gets mixed up. Every chat reads `CLAUDE.md`, then this file, then its own area's docs. The Manager chat keeps this file. Times are UTC+1.

## How chats are named and tagged

- **Names:**
  - `Parallax · Manager`: there is one.
  - `Parallax · <area> · <job>` for working chats, for example `Parallax · Shorts · Space · Moon base` or `Parallax · App · Weekly digest`.
  - `Retired · <old name>` for chats whose job is over. They are kept as history.
- **Tags:**
  - Every current chat has `parallax-team`, plus a tag for its area (`parallax-shorts`, `parallax-app`, ...).
  - The Manager also has `parallax-manager`.
- **Pinned:** the owner pins the Manager and the chats that are working now. Claude can't pin chats, so when a chat starts or retires, the Manager tells the owner which one to pin or unpin.

## Current chats

| Chat | Session | Job | Branch | Reports to |
|---|---|---|---|---|
| Parallax · Manager | `session_011LtQFHgkt9dr9DqDsA6GE6` | Runs the team: knows the whole project, keeps chats moving, starts and retires chats, keeps this file | `claude/shorts-pipeline` for now | the owner |
| Parallax · Design · Look and feel | `session_011LtQFJMhgJV9mndChGiDuM` | Started Dec 10. The app's look (aesthetics only, not layout or content): research premium brands' design, propose a light, futuristic direction with mockups, then restyle `index.html` after the owner's OK | `claude/design-look` | Manager |
| Parallax · App · New goals & emails | `session_011LtQFJEnD1q7in5xh7jbnJ` | New goals with owner review (live Dec 26, PR #177). Now also: a shorter weekly email for everyone, and goal update alerts for Plus members | `claude/new-goals` | Manager |
| Parallax · App · Story pictures | `session_011LtQFJuaLNms5ZwegHz9SN` | Started Dec 26. A relevant, high-res, credited picture for every story and post (free sources first, AI illustration only as a last resort, labelled); also hiding the Watch tab after the owner OKs it | `claude/story-pictures` | Manager |
| Parallax · Shorts · Intro videos | `session_011LtQFEHYnMk3D3McWk7Do2` | Started Dec 26. One intro video per goal (26, made once) with Higgsfield Plus via its Claude connector; pilot of 3 first, capped at 350 credits | `claude/shorts-pipeline` | Manager |
| Parallax · Shorts · Pipeline | `session_011LtQFFqjpfeBZNxnJBkoik` | Shared shorts code: recipes, checks, render and save workflows. Makes no goal videos | `claude/shorts-pipeline` | Manager |
| Parallax · Shorts · Space · Moon base | `session_011LtQFGm4KSXJsQ1GbXCB7z` | Moon base videos 2–6 (3 first) | `claude/shorts-pipeline` | Manager |
| Parallax · Shorts · Earth · Coral reefs | `session_011LtQFGFeVQXNWkNvJYmKZK` | Coral reef videos 1–6 (1 first) | `claude/shorts-pipeline` | Manager |
| Parallax · Shorts · Moon base video 1 | `session_011LtQFGpxiVmpk3NdnWbNfF` | The old coordinator. Now only Moon base video 1. Render 58 was not approved (Dec 10, about 10:55: "low quality… movements look static and shadows off. No details"). It is making one 3D test shot (~5 s, real south-pole terrain, true Sun) for the owner before anything full is rendered. The files exist only on this chat's machine | `claude/shorts-system` | Manager |

The Manager forwards the owner's verdict on Moon base video 1 to `session_011LtQFGpxiVmpk3NdnWbNfF` with `send_message`.

## Retired and older chats (history, not working)

| Chat | Session | What it was |
|---|---|---|
| Retired · Parallax · Shorts · AI video | `session_011LtQFHFMAVqjaerVYRWG9u` | Dec 14–26: tried free AI video (Wan 2.2 on Kaggle). About 2 h per 5 s clip, below the owner's bar; findings in `docs/shorts/sections/ai-video.md`. Replaced by Intro videos (Higgsfield) |
| Retired · Shorts · Old pipeline chat | `session_011LtQFH6tRPF2DmVwJn8vqX` | First shorts pipeline builder. Retired Dec 9 because its history got too long; its work is on `claude/shorts-pipeline` |
| Parallax project brainstorm | `session_01NWaYGsX8xkcTiwACgsLAUj` | The owner's planning chat (Oct 25 to Nov 21). Started the shorts coordinator |
| Deploy Parallax feed v1 to Supabase | `session_014qh8CfzKFyf55mMmy3YfYm` | Oct 25. Stopped waiting for network settings; not resumed |
| Parallax idea validation and research gaps | `session_016AUeEZ7tjBWLEXpRYk1BUC` | Sep 5 |
| Parallax mechanism brainstorm | `session_01Usz8Xb9R6W6E3FcJdHQb4e` | Aug 11 to Sep 5 |
| Original idea for Parallax | `session_01Am27qmBzNaTNr5xAnoFB7e` | Aug 10 (archived) |
| Design handoff documentation | `session_01NGfvL5UCnsmsYhMjT6uLT7` | Aug 9–11 |
| Parallax app design reevaluation | `session_01DaGMyhprzk4oDMryispNy7` | Aug 9 |
| PARALLAX scientific interface design | `session_01QuyFjaNhCtoWjufm7iMbog` | Aug 6–9 |

## Branches

- **`main`:** the live app (GitHub Pages). `parallax-bot` commits "Update share previews" about once a day. Changes reach `main` by pull request and merge (the owner's standing workflow in `CLAUDE.md`).
- **`claude/shorts-pipeline`:** all short-video work now: `docs/shorts/`, `tools/shorts/`, the shorts workflows, and this file.
- **`claude/shorts-system`:** Moon base video 1's code (`tools/shorts-lab/`). Only the Moon base video 1 chat uses it.
- **`add-shotform`:** the Shotform basketball shot tracker, merged to `main` on Dec 2 (#166) as `/shotform.html`.
- Older `claude/*` branches (Aug to Nov) are history from the older chats above.

## Rules for every chat

- **One chat, one job.** Don't take on another chat's job; ask the Manager.
- **Shared memory is in the repo.** What a chat learns goes in its own files (for shorts: its section file), not only in its conversation.
- **Git:**
  - Edit only your own files.
  - Run `git pull --rebase` before every commit.
  - Never force-push.
- **Report to the Manager** with `send_message` (session id above). Report when you finish something, get blocked, or need the owner. Keep it to a few lines.
- **Finished work goes to the owner through the Manager** (owner, Dec 10: "just send me the vids done on the manager, let it be there task that they show me the videos and if there are problems ... and then if i like the vid then u can start on smth else").
  - The chat sends the Manager what it made, where it is, and every problem it knows of.
  - The Manager shows it to the owner and passes the verdict back.
  - Nothing is saved, published or merged as final before the owner says it's good.
  - A chat starts its next piece of work only after the owner approves the current one.
  - Shorts follow `docs/shorts/HANDBOOK.md` section 8.
- **The owner's standing rules in `CLAUDE.md` apply everywhere:** accuracy, UTC+1, show first, no new paid services, secrets, privacy, and the repo being public.

## The Manager's job

- **Know the whole project:**
  - `CLAUDE.md`, this file, and `docs/shorts/SUMMARY.md`, `HANDBOOK.md` and `sections/README.md`.
  - The app (`index.html`, `sw.js`), the back end (`setup/functions/`, `setup/schema-*.sql`), and the workflows (`.github/workflows/`).
  - The older chats above when history matters. Read them with `list_events`.
- **Keep chats moving:**
  - When the owner comes in, or a chat reports, check every current chat (`list_sessions`, then `list_events` on any that are blocked or failed).
  - Collect the questions that need the owner and put them to the owner in plain words, in one place.
  - Pass the owner's answers back to the chat that asked.
  - A chat that is stuck or going in circles gets a short steer. If its history is too long, start a fresh chat for the same job from its files.
- **Show the owner finished work:**
  - Fetch what a chat made (for videos: the render run's artifacts) and send it to the owner with `SendUserFile` (status `proactive`).
  - Add one line on what it is and the problems in plain words.
  - Pass the verdict back to the chat. The chat waits for an approval before starting its next piece of work.
- **Start chats when the owner wants something built:**
  - One chat per job, named and tagged as above.
  - Use the template below and add its row here.
  - Tell the owner its name, so they can pin it.
- **Retire chats when their job is over:**
  - Rename it `Retired · ...` and move its row here.
  - Tell the owner they can unpin it.
  - Never archive or delete a chat unless the owner says so.
- **Stay light:**
  - Hand bigger builds to a dedicated chat, so the Manager's own history stays short.
  - Small answers and small fixes are fine.
  - When its history gets long, the Manager writes a handover here and starts a fresh Manager, after telling the owner.
- **Keep the shared files true:** this file, `docs/shorts/HANDBOOK.md` and `docs/shorts/sections/README.md`.

## Starting a new chat (template)

`create_session` settings:
- `source_url`: `https://github.com/adayaris19-spec/parallax`
- `source_revision`: `main` for app work, `claude/shorts-pipeline` for shorts
- `title` and `tags`: as above

Prompt:

> You are "<title>". Your job: <job, with what done looks like>. Read `CLAUDE.md`, then `docs/CHATS.md`, then <the docs for this area>. If `docs/CHATS.md` is not on your branch, read it with `git show origin/claude/shorts-pipeline:docs/CHATS.md`. Work on branch <branch>, and commit and push as you go. Report to the Manager (`session_011LtQFHgkt9dr9DqDsA6GE6`) with `send_message` when you finish something, get blocked, or need the owner. Finished work goes to the Manager, not straight to the owner: say what it is, where it is, and any problems. The Manager shows it to the owner. Start your next piece of work only after the owner approves the current one. The owner's rules in `CLAUDE.md` apply.

## Owner's backlog (to remember, not started)

Kept by the Manager. Newest first. Each becomes a chat when the owner says go.

- **Intro videos dropped from the app (Dec 26).** Owner: the AI videos "are good but still weak… I wouldn't wanna post these to advertise", and obvious AI weakens trust. Replaced by a real-photo, data-led "Goal briefing" (5 tappable cards) that the Story pictures chat is building. The 26 videos stay listed in `tools/intro-videos/manifest.json` for possible later social use. The OG3 and fix-list re-dos are cancelled. Higgsfield: turn off renewal.
- **"OG3" intro videos, a second pass (Dec 26).** Moon base, Coral reefs and Fusion (v2) are accepted for now as "not horrible, but not good". Revisit them at the end if Higgsfield credits remain: more varied camera than straight forward, the Moon lamps fully out, the soft ending fixed.
- **Weekly email digest is too long (Dec 26). Now in progress** (New goals & emails chat), with goal update alerts for Plus. Owner: the emails work, "but what we put in the emails is just like a really, really long list." Redesign it to be short and scannable (top moves, a few lines each, links), in the app's look.
- **Weekly recap video for Plus (Dec 26).** One "This week in human progress" video, the same for every subscriber, made with Higgsfield. Owner: "probably an idea that I'm gonna be really willing to go back to"; not everyone wants to read the brief. Decide after the intro-video pilot shows quality and credits per video. Could double as a public social teaser.
- **Marketing (Dec 26).** Plan agreed in outline: intro videos on TikTok, Reels and Shorts; daily sourced stories on X; a weekly carousel; tagging the researchers and organisations we feature; the Every.org partners; search traffic on goal pages with the custom domain parallaxprogress.com; one launch day (Product Hunt and Show HN). A "Parallax · Marketing" chat starts after the intro videos and story pictures. Nothing posts without the owner's OK at first.
- **Higgsfield plan (Dec 26).** Use this month's Plus credits on the intro videos, then drop to the cheapest plan before renewal, unless the weekly recap video is approved.

## Open housekeeping

- **Child-chat alerts:** the shorts chats were started by the Moon base video 1 chat, so their automatic failure alerts go there. Until that chat retires, it forwards them to the Manager.
