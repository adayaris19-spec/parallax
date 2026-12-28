-- Duplicate promise verdicts (QA audit, Dec 28; owner's OK in the Finance plan). One transaction.
-- Undo: qa-promise-dupes-2026-12-28-undo.sql. Rows are copied first to the private qa_backup schema.
--   110 = 4    same paper, same claim (Mars water-extraction system test by 2020); both unclear, no posts
--   130 = 16   same paper (Sonoc 2015), same lithium-by-2023 claim, filed under two goals
--   151 = 33   same paper, same claim (no TB household facing ruinous costs by 2020); post 389 repeats post 78
--   134 = 22   same paper, same claim (air-captured fuels at $1.70-1.80 per litre by 2030/2031)
--   34, 35 = 37  three papers on the same 2020 trachoma target; post 102 (promise 37) stays, post 99 goes
-- Promise 16's verdict (post 34) has the same unsourced lithium-market story as the deleted post 382,
-- so it goes back to pending; the new checker re-judges it with web sources and writes a fresh post.
-- Re-checks: the unclear promises go back to pending too, and the hourly promises job re-judges them.
begin;
create schema if not exists qa_backup;
revoke all on schema qa_backup from public, anon, authenticated;
create table qa_backup.dupe_promises_20261228 as select * from public.promises where id in (110, 130, 151, 134, 34, 35, 16, 3, 4, 47, 48, 68, 111, 140);
create table qa_backup.dupe_posts_20261228 as select * from public.posts where id in (389, 99, 34);
delete from public.posts where id in (389, 99, 34);
delete from public.promises where id in (110, 130, 151, 134, 34, 35);
update public.promises set status = 'pending', verdict = null, verdict_sources = '[]'::jsonb, independent_sources = 0, checked_at = null,
  check_note = 'Reset by QA audit Dec 28 for a re-check with web sources'
  where id in (16, 3, 4, 47, 48, 68, 111, 140);
commit;
