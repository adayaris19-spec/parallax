-- PARALLAX Your Parallax: each member's own state (Dec 29). Card content is shared and never stored per member
-- (owner's rule: cards are made once per event per goal). This table holds only what the member chose:
--   widgets: the widget layout on Your feed, e.g. [{"id":"posts","goal":"mars"},{"id":"promise"}]
--   stack:   the 07:00 stack's state for one day, e.g. {"day":"2026-12-30","done":["post:369"],"kept":["rc:1:2026-12-30"]}
-- Additive only. Undo: drop table plus_state;
create table if not exists plus_state (
  user_id uuid primary key references auth.users(id) on delete cascade,
  widgets jsonb not null default '[]',
  stack jsonb not null default '{}',
  updated_at timestamptz not null default now()
);
alter table plus_state enable row level security;
drop policy if exists "own plus state" on plus_state;
create policy "own plus state" on plus_state for all using (auth.uid() = user_id) with check (auth.uid() = user_id);
grant select, insert, update, delete on plus_state to authenticated;
notify pgrst, 'reload schema';
