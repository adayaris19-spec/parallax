-- Undo for qa-promise-dupes-2026-12-28.sql: puts the promises and posts back exactly as they were.
-- If the promises job has re-judged a reset promise and written a new post since, delete that post first:
--   delete from public.posts where kind = 'promise' and (meta->>'promise_id')::int in (16, 3, 4, 47, 48, 68, 111, 140) and created_at > '2026-12-28';
begin;
insert into public.promises overriding system value select * from qa_backup.dupe_promises_20261228 b where not exists (select 1 from public.promises p where p.id = b.id);
update public.promises p set status = b.status, verdict = b.verdict, verdict_sources = b.verdict_sources, independent_sources = b.independent_sources,
  checked_at = b.checked_at, check_note = b.check_note
  from qa_backup.dupe_promises_20261228 b where p.id = b.id;
insert into public.posts overriding system value select * from qa_backup.dupe_posts_20261228 b where not exists (select 1 from public.posts p where p.id = b.id);
commit;
