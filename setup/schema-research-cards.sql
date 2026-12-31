-- PARALLAX research cards (Dec 29 2026, owner-approved; QA rules docs/qa/research-card-rules.md). At most one card
-- per goal per day, its one-liner about one new paper (real publication date within 7 days); other qualifying
-- papers as titles and links. Written once and shared by every member (no per-member AI).
-- Read through the terminal function (Plus). RLS on, no policies.
-- Undo: drop table research_cards; delete from app_config where key = 'research_cards';

create table if not exists research_cards (
  goal_id bigint not null references goals(id) on delete cascade,
  day date not null,                        -- UTC+1 day the card is for
  line text not null,                       -- the one-liner about ONE paper, after the code checks and the claim check
  study_type text not null,                 -- experiment | trial | observation | model | design | review | meta-analysis | opinion
  paper jsonb not null,                     -- {id, title, first_author, venue, published_on, date_source, url, preprint, node_key, node_title}
  also jsonb not null default '[]',         -- other qualifying papers that day: titles and links only, no summary
  branch jsonb not null default '[]',       -- the main paper's branch: [{node_key, node_title, status, papers_this_month, papers: [{id, title, url, venue, published_on, date_precision, preprint}] (3 newest)}]
  paper_ids text[] not null,                -- every paper on the card (one paper, one card, ever)
  node_keys text[] not null default '{}',   -- the problems it touches
  abstract text not null,                   -- the abstract the line was written from (for audit)
  "check" text not null,                    -- the claim check result: ok | fixed | ok after rewrite (the writer rewrote a fixed line; the rewrite checked ok)
  model text,
  created_at timestamptz not null default now(),
  primary key (goal_id, day)
);
create index if not exists research_cards_papers on research_cards using gin (paper_ids);
alter table research_cards enable row level security;

-- Pause switch and daily cap (service-only table). Set paused to true to stop all writing at once.
insert into app_config (key, value) values ('research_cards', '{"paused": false, "daily_cap": 33}')
  on conflict (key) do nothing;

-- Daily at 05:20 UTC (06:20 UTC+1), after the night's pulse and library runs. Same headers as promise-keeper.
select cron.unschedule(jobname) from cron.job where jobname = 'parallax-research-cards';
select cron.schedule('parallax-research-cards', '20 5 * * *',
  replace((select command from cron.job where jobname = 'parallax-promises'), '/functions/v1/promises', '/functions/v1/research-cards'));
