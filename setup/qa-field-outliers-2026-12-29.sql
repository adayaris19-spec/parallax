-- Stopgap for inflated public research counts (QA, Dec 29), until the anchored recount lands.
-- A problem whose 2025 paper count is more than 10x its goal's median problem is held back: its yearly
-- counts are moved to qa_backup, so the goal page shows no bars for it and Plus leaves it out of
-- papers_last, growth and the funding-vs-growth chart (both handle a missing count). Active goals only.
-- Dry counts (docs/qa/library-mislinks.md) show most of these fall 10-100x with an anchored query.
-- Undo: qa-field-outliers-2026-12-29-undo.sql. Re-run the recount (library function) after the fix instead
-- of undoing.
begin;
create schema if not exists qa_backup;
revoke all on schema qa_backup from public, anon, authenticated;
create table qa_backup.field_outliers_20261229 as
with y as (select f.goal_id, f.node_key, sum(f.n) filter (where f.year = 2025) n25
             from public.node_field_years f join public.goals g on g.id = f.goal_id and g.status = 'ready' group by 1, 2),
     m as (select goal_id, percentile_cont(0.5) within group (order by n25) med from y group by 1),
     o as (select y.goal_id, y.node_key from y join m using (goal_id) where y.n25 > 10 * m.med)
select f.* from public.node_field_years f join o using (goal_id, node_key);
delete from public.node_field_years f using qa_backup.field_outliers_20261229 b
  where f.goal_id = b.goal_id and f.node_key = b.node_key and f.year = b.year;
commit;
