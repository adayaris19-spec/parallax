-- Undo for qa-post40-2026-12-28.sql: puts promise 21 and post 40 back exactly.
begin;
update public.promises p set status = b.status, verdict = b.verdict, verdict_sources = b.verdict_sources, check_note = b.check_note
  from qa_backup.p40_promises_20261228 b where p.id = b.id;
update public.posts p set headline = b.headline, plain_headline = b.plain_headline, body = b.body, plain_body = b.plain_body, sources = b.sources
  from qa_backup.p40_posts_20261228 b where p.id = b.id;
commit;
