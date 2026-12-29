-- Undo for qa-field-outliers-2026-12-29.sql: puts the held-back yearly counts back.
begin;
insert into public.node_field_years select * from qa_backup.field_outliers_20261229
  on conflict (goal_id, node_key, year) do update set n = excluded.n;
commit;
