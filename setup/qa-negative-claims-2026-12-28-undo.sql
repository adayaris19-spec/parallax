-- Undo for qa-negative-claims-2026-12-28.sql: puts promises 2 and 9 and posts 13, 25, 180 and 418 back exactly.
begin;
update public.promises p set verdict = b.verdict, verdict_sources = b.verdict_sources, check_note = b.check_note
  from qa_backup.neg_promises_20261228 b where p.id = b.id;
update public.posts p set headline = b.headline, plain_headline = b.plain_headline, body = b.body, plain_body = b.plain_body, sources = b.sources
  from qa_backup.neg_posts_20261228 b where p.id = b.id;
commit;
