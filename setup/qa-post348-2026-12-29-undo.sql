-- Undo for qa-post348-2026-12-29.sql.
begin;
update public.posts p set headline = b.headline, plain_headline = b.plain_headline from qa_backup.post348_20261229 b where p.id = b.id;
commit;
