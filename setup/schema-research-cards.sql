-- PARALLAX research cards (Dec 29 2026, owner-approved). One card per goal per day: "New research on your
-- problems", built from papers with a real published_on date (papers.published_on) linked to the goal's
-- problems. Written once per goal per day and shared by every member (no per-member AI).
-- Read through the terminal function (Plus). RLS on, no policies.
-- Undo: drop table research_cards; delete from app_config where key = 'research_cards';

create table if not exists research_cards (
  goal_id bigint not null references goals(id) on delete cascade,
  day date not null,                        -- UTC+1 day the card is for
  line text not null,                       -- the plain one-liner, checked by code (see the function)
  papers jsonb not null,                    -- [{id, title, venue, published_on, url, preprint, node_key, node_title, finding}]
  node_keys text[] not null default '{}',   -- the problems it touches
  model text,
  created_at timestamptz not null default now(),
  primary key (goal_id, day)
);
alter table research_cards enable row level security;

-- Pause switch and daily cap (service-only table). Set paused to true to stop all writing at once.
insert into app_config (key, value) values ('research_cards', '{"paused": false, "daily_cap": 33}')
  on conflict (key) do nothing;

-- Daily at 05:20 UTC (06:20 UTC+1), after the night's pulse and library runs. Same headers as promise-keeper.
select cron.unschedule(jobname) from cron.job where jobname = 'parallax-research-cards';
select cron.schedule('parallax-research-cards', '20 5 * * *',
  replace((select command from cron.job where jobname = 'parallax-promises'), '/functions/v1/promises', '/functions/v1/research-cards'));
