-- Undo for qa-p56-p359-2026-12-29.sql: puts post 359's plain headline, promise 56 and post 225 back exactly.
begin;
update public.posts p set plain_headline = b.plain_headline from qa_backup.p359_posts_20261229 b where p.id = b.id;
insert into public.promises overriding system value select * from qa_backup.p56_promises_20261229 on conflict do nothing;
insert into public.posts overriding system value select * from qa_backup.p56_posts_20261229 on conflict do nothing;
commit;
