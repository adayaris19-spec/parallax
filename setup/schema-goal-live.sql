-- PARALLAX goal live (Dec 29, owner-approved): one live item per goal for the Your Parallax "Live" widget, from free
-- public feeds that need no key (LIVE.md "Pass" list). Filled by the `live` function every hour. No AI.
-- Additive. RLS on: anyone may read (the widget reads it with the public key); only the service role writes.
-- Undo: select cron.unschedule('parallax-live'); drop table goal_live;
create table if not exists goal_live (
  goal_id bigint primary key references goals(id) on delete cascade,
  feed text not null,                  -- 'mars-raw' | 'co2-mlo' | 'usgs' | 'coral-baa' | 'll2-landing' | 'uk-nuclear' | 'who-don' | 'ctgov-new'
  data jsonb not null,                 -- what the widget shows: {kind: photo|number|list|map, headline, items, image, credit, source_url, ...}
  observed_at timestamptz,             -- when the source says the thing happened (image taken, reading day, quake time)
  fetched_at timestamptz not null default now()
);
alter table goal_live enable row level security;
drop policy if exists "goal live is public" on goal_live;
create policy "goal live is public" on goal_live for select using (true);
grant select on goal_live to anon, authenticated;

-- Hourly at :17. Reuses the promise-keeper job's headers, as schema-goal-dates.sql does.
select cron.unschedule(jobname) from cron.job where jobname = 'parallax-live';
select cron.schedule('parallax-live', '17 * * * *',
  replace((select command from cron.job where jobname = 'parallax-promises'), '/functions/v1/promises', '/functions/v1/live'));
notify pgrst, 'reload schema';
