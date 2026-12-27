-- PARALLAX retire goals (owner, Dec 27). Retiring hides a goal from lists and search and stops every
-- job on it (they all run on status 'ready' only), but keeps all its data: tree, posts, evidence, kit.
-- Its page stays reachable with a short note; a merged goal sends visitors to the goal it went into.
-- Followers of a merged goal follow the goal it went into; alerts (watchlists, push) move with it,
-- or stop for a plain retire. Every change is logged in goal_retirements so retire-goals-undo.sql
-- puts it all back exactly.
--
-- Run once in the SQL Editor (or the Management API). Undo: setup/retire-goals-undo.sql, which un-retires
-- newest first (each retirement logs alert lists as they were after the one before it).

alter table goals add column if not exists retired_at timestamptz;
alter table goals add column if not exists retired_into text;   -- slug of the goal it was merged into
alter table goals add column if not exists retired_node text;   -- the problem there that covers it
grant select (retired_at, retired_into, retired_node) on goals to anon, authenticated;

create table if not exists goal_retirements (
  goal_id bigint primary key references goals(id) on delete cascade,
  prior_status text not null,
  into_goal_id bigint references goals(id),
  follows_added uuid[] not null default '{}',      -- users who now follow the target because of the merge
  watchlists jsonb not null default '[]',           -- [{user_id, goals}] before the change
  pushes jsonb not null default '[]',               -- [{endpoint, goals}] before the change
  at timestamptz not null default now()
);
alter table goal_retirements enable row level security; -- not public

create or replace function parallax_retire_goal(p_slug text, p_into text default null, p_node text default null)
returns jsonb language plpgsql security definer set search_path = public as $$
declare g goals; t goals; added uuid[]; wl jsonb; ps jsonb;
begin
  select * into g from goals where slug = p_slug;
  if g.id is null then raise exception 'no goal %', p_slug; end if;
  if g.status = 'retired' then return jsonb_build_object('slug', p_slug, 'note', 'already retired'); end if;
  if p_into is not null then
    select * into t from goals where slug = p_into and status = 'ready';
    if t.id is null then raise exception 'no ready goal %', p_into; end if;
  end if;
  select coalesce(jsonb_agg(jsonb_build_object('user_id', user_id, 'goals', goals)), '[]') into wl from watchlists where p_slug = any(goals);
  select coalesce(jsonb_agg(jsonb_build_object('endpoint', endpoint, 'goals', goals)), '[]') into ps from push_subscriptions where p_slug = any(goals);
  if t.id is not null then
    -- Followers of the merged goal now follow the goal it went into (only new follows are logged).
    with ins as (
      insert into follows (user_id, goal_id) select f.user_id, t.id from follows f where f.goal_id = g.id
      on conflict do nothing returning user_id)
    select coalesce(array_agg(user_id), '{}') into added from ins;
    update watchlists set goals = array(select distinct unnest(array_replace(goals, p_slug, t.slug))) where p_slug = any(goals);
    update push_subscriptions set goals = array(select distinct unnest(array_replace(goals, p_slug, t.slug))) where p_slug = any(goals);
  else
    added := '{}';
    update watchlists set goals = array_remove(goals, p_slug) where p_slug = any(goals);
    update push_subscriptions set goals = array_remove(goals, p_slug) where p_slug = any(goals);
  end if;
  insert into goal_retirements (goal_id, prior_status, into_goal_id, follows_added, watchlists, pushes)
    values (g.id, g.status, t.id, added, wl, ps)
    on conflict (goal_id) do update set prior_status = excluded.prior_status, into_goal_id = excluded.into_goal_id,
      follows_added = excluded.follows_added, watchlists = excluded.watchlists, pushes = excluded.pushes, at = now();
  update goals set status = 'retired', retired_at = now(), retired_into = t.slug, retired_node = case when t.id is null then null else p_node end, updated_at = now()
    where id = g.id;
  return jsonb_build_object('slug', p_slug, 'into', t.slug, 'followers', (select count(*) from follows where goal_id = g.id),
    'follows_moved', coalesce(array_length(added, 1), 0), 'watchlists', jsonb_array_length(wl), 'push_devices', jsonb_array_length(ps));
end $$;

create or replace function parallax_unretire_goal(p_slug text)
returns jsonb language plpgsql security definer set search_path = public as $$
declare g goals; r goal_retirements; x jsonb;
begin
  select * into g from goals where slug = p_slug;
  select * into r from goal_retirements where goal_id = g.id;
  if g.id is null or r.goal_id is null then raise exception 'no retirement logged for %', p_slug; end if;
  if r.into_goal_id is not null and array_length(r.follows_added, 1) > 0 then
    delete from follows where goal_id = r.into_goal_id and user_id = any(r.follows_added);
  end if;
  for x in select * from jsonb_array_elements(r.watchlists) loop
    update watchlists set goals = array(select jsonb_array_elements_text(x->'goals')) where user_id = (x->>'user_id')::uuid;
  end loop;
  for x in select * from jsonb_array_elements(r.pushes) loop
    update push_subscriptions set goals = array(select jsonb_array_elements_text(x->'goals')) where endpoint = x->>'endpoint';
  end loop;
  update goals set status = r.prior_status, retired_at = null, retired_into = null, retired_node = null, updated_at = now() where id = g.id;
  delete from goal_retirements where goal_id = g.id;
  return jsonb_build_object('slug', p_slug, 'status', r.prior_status);
end $$;
revoke all on function parallax_retire_goal(text, text, text) from public, anon, authenticated;
revoke all on function parallax_unretire_goal(text) from public, anon, authenticated;

-- The goal page learns that a goal is retired, and where it went (same function as before, plus 3 fields).
create or replace function parallax_goal_open(s text) returns jsonb
language sql stable security invoker set search_path = public as $$
  select case when g.id is null then null else jsonb_build_object(
    'goal', jsonb_build_object('id', g.id, 'slug', g.slug, 'handle', g.handle, 'name', g.name, 'summary', g.summary,
      'tagline', g.tagline, 'plain_summary', g.plain_summary, 'papers_count', g.papers_count, 'media', g.media,
      'status', g.status, 'stage', g.stage, 'progress', g.progress, 'horizon_low', g.horizon_low, 'horizon_high', g.horizon_high,
      'horizon_note', g.horizon_note, 'bottleneck_key', g.bottleneck_key, 'error', g.error, 'created_at', g.created_at,
      'mapped_at', g.mapped_at, 'pulsed_at', g.pulsed_at,
      'retired_at', g.retired_at, 'retired_into', g.retired_into, 'retired_node', g.retired_node),
    'briefing', g.kit->'briefing',
    'page', case when g.status = 'ready' then parallax_goal_page(g.id) end,
    'listings', coalesce((select jsonb_agg(jsonb_build_object('id', tp.id, 'node_key', tp.node_key, 'node_title', tp.node_title,
        'plan', tp.plan, 'target_cents', tp.target_cents,
        'teams', (select jsonb_build_object('id', t.id, 'name', t.name, 'kind', t.kind, 'website', t.website, 'country', t.country, 'about', t.about) from teams t where t.id = tp.team_id))
        order by tp.created_at) from team_problems tp where tp.goal_id = g.id and tp.status = 'active'), '[]'),
    'per_node', coalesce((select jsonb_agg(jsonb_build_object('node_key', f.node_key, 'raised_cents', f.raised_cents, 'backers', f.backers))
        from problem_funding f where f.goal_id = g.id), '[]'),
    'challenges', coalesce((select jsonb_agg(jsonb_build_object('id', ch.id, 'node_key', ch.node_key, 'title', ch.title, 'useful', ch.useful, 'task', ch.task,
        'done_when', ch.done_when, 'resources', ch.resources, 'skills', ch.skills, 'size', ch.size, 'status', ch.status, 'solved_post_id', ch.solved_post_id,
        'solved_by', (select p.meta->>'by_handle' from posts p where p.id = ch.solved_post_id),
        'takers', (select count(*) from challenge_takers t where t.challenge_id = ch.id)) order by ch.id)
        from challenges ch where ch.goal_id = g.id and ch.status <> 'retired'), '[]'),
    'idea_scores', coalesce((select jsonb_agg(jsonb_build_object('idea_id', sc.idea_id, 'promising', sc.promising, 'flawed', sc.flawed, 'tried', sc.tried, 'test', sc.test))
        from idea_scores sc where sc.idea_id in (select i.id from ideas i where i.goal_id = g.id and i.status = 'open')), '[]'),
    'idea_notes', coalesce((select jsonb_agg(to_jsonb(x) order by x.created_at desc) from (select n.idea_id, n.kind, n.note, n.created_at, n.handle, n.display_name
        from idea_notes n where n.idea_id in (select i.id from ideas i where i.goal_id = g.id and i.status = 'open') order by n.created_at desc limit 500) x), '[]')
  ) end
  from (select 1) one left join goals g on g.slug = s;
$$;
grant execute on function parallax_goal_open(text) to anon, authenticated;

-- The owner's decision (Dec 27): 5 goals. restore-sight and spinal-cord-repair stay.
select parallax_retire_goal('cheap-desalination', 'clean-water', 'b1.1');
select parallax_retire_goal('cure-hiv');
select parallax_retire_goal('lab-grown-organs');
select parallax_retire_goal('cure-type-1-diabetes');
select parallax_retire_goal('end-depression');
notify pgrst, 'reload schema';
