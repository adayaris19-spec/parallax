-- PARALLAX goal dates (Dec 28 2026). Dated, sourced events for the Plus Calendar that aren't trials or
-- promises: launches from Launch Library 2 and milestones computed from JPL data (Horizons, close
-- approaches). Filled by the `missions` function once a day, read through the terminal function.
-- RLS on, no policies: only the service role reads and writes.

create table if not exists goal_dates (
  id text primary key,                 -- 'll2:<launch uuid>' or 'jpl:<name>'
  goal_id bigint not null references goals(id) on delete cascade,
  node_key text,                       -- the problem it belongs to, when known
  kind text not null check (kind in ('launch', 'flyby')),
  date text not null,                  -- 'YYYY-MM' (month precision) or 'YYYY-MM-DD'
  at timestamptz,                      -- the exact time, when the source gives one
  precision text,                      -- LL2's date precision: D, M, Q1–Q4, H1–H2, Y (null for computed dates)
  title text not null,
  detail text,
  url text,
  source text not null,                -- 'Launch Library 2' or 'JPL Horizons' or 'JPL SBDB close approaches'
  updated_at timestamptz not null default now()
);
create index if not exists goal_dates_goal on goal_dates (goal_id);
alter table goal_dates enable row level security;

-- Daily at 05:41 UTC (06:41 UTC+1). Reuses the promise-keeper job's headers, as schema-intel.sql does.
select cron.unschedule(jobname) from cron.job where jobname = 'parallax-missions';
select cron.schedule('parallax-missions', '41 5 * * *',
  replace((select command from cron.job where jobname = 'parallax-promises'), '/functions/v1/promises', '/functions/v1/missions'));
