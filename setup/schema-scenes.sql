-- PARALLAX goal stories: one update story per goal, made only when something story-worthy happened
-- (written by the `scenes` function, shown in the circles at the top of the feed). A story is one
-- living scene (map, race board, promise timeline or counter) told in 4-6 beats, every number traced
-- to the posts' text or their papers' abstracts. It lives 7 days; a goal has at most one a week.
--
-- status: pending  -> waiting for the owner's OK (review mode, the first weeks)
--         live     -> public between starts_at and ends_at
--         rejected -> the owner said no
--         failed   -> it failed the checks; kept with the reasons, never shown
create table if not exists goal_stories (
  id bigserial primary key,
  goal_id bigint not null references goals(id) on delete cascade,
  trigger text not null,               -- promise | cluster | race | milestone | setback | beforeafter
  scene text not null,                 -- map | board | timeline | counter
  spec jsonb not null,                 -- the story: beats, scene data, watch list, sources
  post_ids bigint[] not null default '{}',
  checks jsonb not null default '[]',  -- [{check, ok, note}]
  status text not null default 'pending' check (status in ('pending', 'live', 'rejected', 'failed')),
  cost_usd numeric not null default 0,
  starts_at timestamptz,
  ends_at timestamptz,
  reviewed_at timestamptz,
  created_at timestamptz not null default now()
);
create index if not exists goal_stories_live on goal_stories (status, ends_at);
create index if not exists goal_stories_goal on goal_stories (goal_id, created_at desc);
alter table goal_stories enable row level security;
drop policy if exists "live goal stories are public" on goal_stories;
create policy "live goal stories are public" on goal_stories for select
  using (status = 'live' and starts_at <= now() and ends_at > now());
grant select on goal_stories to anon, authenticated;

-- When each goal was last checked for a story, so the hourly job only looks at goals with new posts.
create table if not exists goal_story_checks (
  goal_id bigint primary key references goals(id) on delete cascade,
  checked_at timestamptz not null default now(),
  result text
);
alter table goal_story_checks enable row level security; -- no policies: not public
notify pgrst, 'reload schema';

-- ---- AT LAUNCH ONLY (after the owner's OK): everything above can be created earlier; this part
-- switches the jobs. Hourly at :53, in the slot the old daily stories used. The command copies the reels job's (same
-- project URL and keys), pointed at /functions/v1/scenes. The old daily-stories job is removed.
select cron.unschedule('parallax-stories') where exists (select 1 from cron.job where jobname = 'parallax-stories');
select cron.unschedule('parallax-scenes') where exists (select 1 from cron.job where jobname = 'parallax-scenes');
select cron.schedule('parallax-scenes', '53 * * * *',
  replace((select command from cron.job where jobname = 'parallax-reels'), '/functions/v1/reels', '/functions/v1/scenes'));

-- ---------------------------------------------------------------------------------------------
-- RENDER GATE (run once, before deploying scenes with the render gate): two more statuses.
--   draft    -> made with {"hold":true}: kept for a look, no gate, no email ({"action":"notify"} sends it on)
--   checking -> passed the code checks, waiting for the render gate (tools/story-gate)
alter table goal_stories drop constraint if exists goal_stories_status_check;
alter table goal_stories add constraint goal_stories_status_check
  check (status in ('draft', 'checking', 'pending', 'live', 'rejected', 'failed'));
