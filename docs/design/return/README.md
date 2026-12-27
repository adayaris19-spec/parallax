# Reasons to come back (Dec 27 2026)

The owner picked ideas 1, 2, 3, 5, 6 and 7 from the proposal; 4 (the post-donation follow) was skipped. This work is on branch `claude/return-reasons`, from `main` at px-v89; the cache is px-v90. Not merged or deployed. Every feature uses real data only, and all times are UTC+1.

1. **Live pulse:** the goal header shows "Updated 2d ago", plus "· N new posts today" when there are any. It comes from the goal's real `pulsed_at` (or `mapped_at`) and today's posts. The dot glows only if the update was in the last hour.
2. **Promise countdowns, then the verdict:**
   - A pending promise due within about a year shows "370 days left until the end of 2027, when this is checked", with **Remind me**. Promises are dated by year, so "due" means by the end of that year.
   - A judged promise now shows its first source right under "What happened"; the others stay under "The original promise and sources".
   - Remind me sends a push when that promise is judged. Without push, the verdict shows in the since strip instead.
3. **Since you were last here:** a strip at the top of the feed showing advances, setbacks and solved problems on followed goals and watched problems since the last visit to the feed, plus any watched promise that was judged. Each goal is a chip with its net count. The last visit is stored on the device only, and if storage is blocked the strip simply doesn't appear.
5. **"New" rings:** every avatar now carries its goal slug, and a followed goal gets an accent ring when it has a story you haven't seen yet. The stories code needs to fill `window.pxStoryIndex[slug]` with the time of that goal's newest story. Opening the goal marks it seen. Until stories are live, the index is empty, so no ring shows.
6. **Watch this problem:** a button on every problem sheet. It sends a push alert only when that one problem moves, and its posts also count in the since strip.
7. **A month ago:** on the goal overview, the goal's post from 26–35 days ago, linked, next to "Now: X of Y problems solved". The goal's history snapshots are not public, so the card shows no "then" figure. If a goal has no post from that window, there is no card.

## Function and schema changes (deploy only after the owner's OK)

- **New `setup/schema-watches.sql`:** `push_subscriptions.watches text[]`, with a GIN index. The entries look like `n:<goal_id>/<node_key>` for a problem or `pr:<promise_id>` for a promise. Only the service role reads or writes it.
- **`setup/functions/push/index.ts`:**
  - `subscribe` accepts and stores `watches` (validated, at most 200), and keeps a device that has watches but no followed goals.
  - `send` selects `node_key` on posts and reads `watches`. It alerts on posts about a watched problem ("Problem you watch · Advance") and on watched promises judged since the last run ("Promise checked: Kept/Partly kept/Broken"). The existing daily cap per device still applies.
- **`index.html`:** sends `watches` with every alerts subscribe or sync.

No new services, and no AI calls. The client works before the deploy: watches are kept on the device and show in the since strip.
