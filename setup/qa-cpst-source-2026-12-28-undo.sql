-- Undo for qa-cpst-source-2026-12-28.sql: puts promise 2 and post 13 back exactly.
begin;
update public.promises p set source = b.source, verdict = b.verdict, verdict_sources = b.verdict_sources, check_note = b.check_note
  from qa_backup.cpst_promises_20261228 b where p.id = b.id;
update public.posts p set sources = b.sources, headline = b.headline, plain_headline = b.plain_headline, body = b.body, plain_body = b.plain_body
  from qa_backup.cpst_posts_20261228 b where p.id = b.id;
commit;
