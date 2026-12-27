-- PARALLAX new-goal priority (owner, Dec 27): frontier science, space and future tech first.
-- map-goal tags each suggestion with an area. A health suggestion waits as status 'queued' (unmapped, no
-- AI spend) until HEALTH_DEMAND requests ask for it, or the owner taps "Map it" in the queued notice.
alter table goals add column if not exists area text; -- space | frontier_science | future_tech | energy_climate | health | other
grant select (area) on goals to anon, authenticated;

-- One row per suggestion that matched a pending draft (the demand count). Not public.
create table if not exists goal_requests (
  id bigint generated always as identity primary key,
  goal_id bigint not null references goals(id) on delete cascade,
  created_at timestamptz not null default now()
);
alter table goal_requests enable row level security;
create index if not exists goal_requests_goal_idx on goal_requests(goal_id);
notify pgrst, 'reload schema';
