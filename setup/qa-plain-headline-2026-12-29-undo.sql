-- Undo for qa-plain-headline-2026-12-29.sql
begin;
update posts p set plain_headline = b.plain_headline
  from qa_backup.posts_plain_headline_20261229 b where p.id = b.id;
commit;
