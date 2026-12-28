-- Undo for qa-fixes-2026-12-28.sql: puts every changed row back exactly as it was, from qa_backup.
begin;
update public.posts p set kind = b.kind, headline = b.headline, body = b.body, plain_headline = b.plain_headline, plain_body = b.plain_body,
  sources = b.sources, independent_sources = b.independent_sources, meta = b.meta, media = b.media, image_query = b.image_query
  from qa_backup.posts_20261228 b where p.id = b.id;
insert into public.posts overriding system value select * from qa_backup.posts_20261228 b where not exists (select 1 from public.posts p where p.id = b.id);
update public.promises p set status = b.status, verdict = b.verdict, verdict_sources = b.verdict_sources,
  independent_sources = b.independent_sources, checked_at = b.checked_at, check_note = null
  from qa_backup.promises_20261228 b where p.id = b.id;
update public.briefs p set content = b.content from qa_backup.briefs_20261228 b where p.id = b.id;
-- The check_note column stays (the new promises code writes it). To remove it too: alter table public.promises drop column check_note;
commit;
-- When the owner is happy, the backup can go: drop schema qa_backup cascade;
