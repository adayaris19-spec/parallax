-- Undo for qa-library-mislinks-2026-12-29.sql: puts the removed paper links back.
begin;
insert into public.node_papers select * from qa_backup.mislinks_20261229 on conflict do nothing;
commit;
