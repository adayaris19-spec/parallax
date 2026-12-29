-- Retire promise 168 and its post 427 (QA, Dec 29; Manager rejected story 41 "Webb launched on time").
-- The "promise" is a 2018 TU Delft student thesis restating the James Webb Space Telescope's schedule
-- ("scheduled to launch in 2021"). The thesis author is not the promise-maker; NASA owns Webb, and NASA's
-- own commitment then (27 June 2018, "NASA Completes Webb Telescope Review, Commits to Launch in Early
-- 2021") targeted 30 March 2021. Webb launched 25 December 2021, so "kept" overstates it. Webb is also a
-- general observatory, not a planetary-defense commitment, so the promise is retired rather than rewritten.
-- Story 41 (goal_stories) is already rejected and is left as it is.
-- Undo: qa-promise-168-2026-12-29-undo.sql. Rows are copied to qa_backup first.
begin;
create schema if not exists qa_backup;
revoke all on schema qa_backup from public, anon, authenticated;
create table qa_backup.p168_promises_20261229 as select * from public.promises where id = 168;
create table qa_backup.p168_posts_20261229 as select * from public.posts where id = 427;
delete from public.posts where id = 427 and meta->>'promise_id' = '168';
delete from public.promises where id = 168;
commit;
