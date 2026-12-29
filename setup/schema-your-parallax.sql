-- PARALLAX "Your Parallax" (Dec 28): a private page per person. Giving is visible only to its owner,
-- never public, never ranked. Run in the SQL editor. Undo: setup/schema-your-parallax-undo.sql.

-- 1. A private reference per person, put on their Every.org donate links (never the email), so the
--    partner webhook can match a completed gift to them.
create table if not exists giving_refs (
  user_id uuid primary key references auth.users(id) on delete cascade,
  ref uuid not null unique default gen_random_uuid(),
  created_at timestamptz not null default now()
);
alter table giving_refs enable row level security;
drop policy if exists "own giving ref" on giving_refs;
create policy "own giving ref" on giving_refs for select using (auth.uid() = user_id);

-- Get (or create) the signed-in person's reference.
create or replace function my_giving_ref() returns uuid
language plpgsql security definer set search_path = public as $$
declare r uuid;
begin
  if auth.uid() is null then return null; end if;
  insert into giving_refs (user_id) values (auth.uid()) on conflict (user_id) do nothing;
  select ref into r from giving_refs where user_id = auth.uid();
  return r;
end $$;
revoke all on function my_giving_ref() from public;
grant execute on function my_giving_ref() to authenticated;

-- 2. Webhook gifts carry the reference (filled by the every-webhook function).
alter table donations add column if not exists user_ref uuid;
create index if not exists donations_user_ref on donations (user_ref) where user_ref is not null;

-- 3. Gifts a person records themselves ("+ Add a gift"): private, labelled "You added", never counted
--    in any public total.
create table if not exists my_gifts (
  id bigint generated always as identity primary key,
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  amount_cents bigint not null check (amount_cents between 100 and 100000000),
  org_name text not null check (char_length(org_name) between 1 and 120),
  goal_id bigint references goals(id) on delete set null,
  given_on date not null default current_date check (given_on <= current_date + 1),
  created_at timestamptz not null default now()
);
alter table my_gifts enable row level security;
drop policy if exists "own gifts read" on my_gifts;
drop policy if exists "own gifts add" on my_gifts;
drop policy if exists "own gifts delete" on my_gifts;
create policy "own gifts read" on my_gifts for select using (auth.uid() = user_id);
create policy "own gifts add" on my_gifts for insert with check (auth.uid() = user_id);
create policy "own gifts delete" on my_gifts for delete using (auth.uid() = user_id);
grant select, insert, delete on my_gifts to authenticated;

-- 4. One private list for the page: confirmed Every.org gifts plus the ones you added.
create or replace function my_giving()
returns table (source text, id text, amount_cents bigint, org_name text, goal_id bigint, given_at timestamptz, frequency text)
language sql stable security definer set search_path = public as $$
  select 'everyorg', d.charge_id, d.amount_cents, d.org_name, d.goal_id, d.created_at, d.frequency
    from donations d join giving_refs r on r.ref = d.user_ref
   where r.user_id = auth.uid() and d.status = 'completed'
  union all
  select 'self', g.id::text, g.amount_cents, g.org_name, g.goal_id, g.given_on::timestamptz, null
    from my_gifts g where g.user_id = auth.uid()
  order by 6 desc
$$;
revoke all on function my_giving() from public;
grant execute on function my_giving() to authenticated;

notify pgrst, 'reload schema';
