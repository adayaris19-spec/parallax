-- PARALLAX new goals (owner, Dec 26): anyone can suggest a goal, but it goes public only after the
-- owner's OK. map-goal inserts new goals with review = 'pending'; when mapping and the "new goal kit"
-- (draft why + briefing cards 2 and 5) are done the goal waits at status 'review'. The goal-review
-- function emails the owner and handles approve / reject. Background jobs only touch status 'ready'
-- goals, so a draft costs nothing more and writes nothing public until it is approved.

alter table goals add column if not exists review text not null default 'approved'; -- pending | approved | rejected
alter table goals add column if not exists kit jsonb;            -- {why, briefing:{dream,why,efforts}, checks, cost_usd, ...}
alter table goals add column if not exists review_sent_at timestamptz;
alter table goals add column if not exists reviewed_at timestamptz;
create index if not exists goals_review_idx on goals(review) where review <> 'approved';

-- Drafts and rejected goals are invisible to the public (feed, search, goal lists, goal pages).
-- Edge Functions use the service role and still see them.
drop policy if exists "public read goals" on goals;
create policy "public read goals" on goals for select using (review = 'approved');
drop policy if exists "public read nodes" on nodes;
create policy "public read nodes" on nodes for select
  using (exists (select 1 from goals g where g.id = nodes.goal_id and g.review = 'approved'));

-- The approved kit's briefing is public (the 26 older goals keep setup/goal-briefing.json).
grant select (review, kit) on goals to anon, authenticated;

-- parallax_goal_open also returns the goal's briefing from the database (null for the 26).
create or replace function parallax_goal_open(s text) returns jsonb
language sql stable security invoker set search_path = public as $$
  select case when g.id is null then null else jsonb_build_object(
    'goal', jsonb_build_object('id', g.id, 'slug', g.slug, 'handle', g.handle, 'name', g.name, 'summary', g.summary,
      'tagline', g.tagline, 'plain_summary', g.plain_summary, 'papers_count', g.papers_count, 'media', g.media,
      'status', g.status, 'stage', g.stage, 'progress', g.progress, 'horizon_low', g.horizon_low, 'horizon_high', g.horizon_high,
      'horizon_note', g.horizon_note, 'bottleneck_key', g.bottleneck_key, 'error', g.error, 'created_at', g.created_at,
      'mapped_at', g.mapped_at, 'pulsed_at', g.pulsed_at),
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
notify pgrst, 'reload schema';
