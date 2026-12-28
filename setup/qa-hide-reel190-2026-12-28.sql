-- Hide reel 190 (Watch, post 13 "The fuel demo that never flew") until it is re-rendered: three of its
-- burned-in captions make claims no source supports (see docs/qa/open-items.md). Reels have no status
-- column; Watch (index.html), the share-page builder and the reels function all skip a reel whose scenes
-- are empty, so emptying scenes hides it everywhere while the row stays (post 13 is still counted as used,
-- so no duplicate reel is made). The rendered files in R2 are untouched. (QA, Dec 28)
-- Undo: qa-hide-reel190-2026-12-28-undo.sql. The row is copied to qa_backup first.
begin;
create schema if not exists qa_backup;
revoke all on schema qa_backup from public, anon, authenticated;
create table qa_backup.reel190_20261228 as select * from public.reels where id = 190;
update public.reels set scenes = '[]'::jsonb where id = 190;
commit;
