-- Undo for qa-promise-168-2026-12-29.sql: puts promise 168 and post 427 back exactly.
begin;
insert into public.promises overriding system value select * from qa_backup.p168_promises_20261229 on conflict do nothing;
insert into public.posts overriding system value select * from qa_backup.p168_posts_20261229 on conflict do nothing;
commit;
