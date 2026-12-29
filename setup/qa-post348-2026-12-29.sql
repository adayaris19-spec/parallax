-- Post 348 (clean air, Li et al., Commun Earth Environ, 16 Dec 2026): the headline said "could prevent 40,600
-- deaths". The abstract gives a model estimate of avoided PREMATURE deaths (40,600; 95% UI 28,400-51,100,
-- outside Africa by the 2030s), conditional on Agenda 2063 being implemented. Wording only (QA, Dec 29).
-- Undo: qa-post348-2026-12-29-undo.sql. The row is copied to qa_backup first.
begin;
create schema if not exists qa_backup;
revoke all on schema qa_backup from public, anon, authenticated;
create table qa_backup.post348_20261229 as select * from public.posts where id = 348;
update public.posts set
  headline = $q$Model estimates Africa's climate plan could avoid about 40,600 premature deaths outside Africa by the 2030s$q$,
  plain_headline = $q$A model estimates Africa's climate plan could prevent about 40,600 early deaths outside Africa by the 2030s$q$
  where id = 348;
commit;
