-- Undo for qa-promise-recheck-2026-12-28.sql.
begin;
update public.posts p set headline = b.headline, body = b.body, sources = b.sources, plain_headline = b.plain_headline, plain_body = b.plain_body
  from qa_backup.recheck_posts_20261228 b where p.id = b.id;
update public.promises p set verdict = b.verdict, verdict_sources = b.verdict_sources, check_note = b.check_note
  from qa_backup.recheck_promises_20261228 b where p.id = b.id;
commit;
