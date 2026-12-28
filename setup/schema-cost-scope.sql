-- "What it would take", split by kind of spending (QA audit, Dec 28). Run before deploying costs.
-- research_*: studies, pilots and the first working version. deploy_*: building it out at scale.
-- yearly_*: a running cost per year once it works, never also inside research or deploy.
-- overlap_keys: other problems whose cost this one includes (or that include it), left out of goal totals.
-- sourced: the total rests mainly on a cited figure about this kind of work (not our own judgement).
-- est_status: the problem's status when it was estimated; a status change triggers a re-estimate.
-- not_costed: no cited figure and a range of 10x or more (owner, Dec 28): shown as "not costed", left out of totals.
alter table node_costs
  add column if not exists research_low bigint,
  add column if not exists research_high bigint,
  add column if not exists deploy_low bigint,
  add column if not exists deploy_high bigint,
  add column if not exists yearly_low bigint,
  add column if not exists yearly_high bigint,
  add column if not exists overlap_keys text[] not null default '{}',
  add column if not exists sourced boolean,
  add column if not exists scoped_at timestamptz,
  add column if not exists est_status text,
  add column if not exists not_costed boolean not null default false;
-- Today's estimates count as made at the problem's current status, so the new rule doesn't redo them all at once.
update node_costs c set est_status = n.status from nodes n where n.goal_id = c.goal_id and n.key = c.node_key and c.est_status is null;
