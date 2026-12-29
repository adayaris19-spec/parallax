-- QA 2026-12-29. Run by the Manager. Undo: qa-p56-p359-2026-12-29-undo.sql. Rows are copied to qa_backup first.
--
-- (1) Post 359: plain_headline "only well below resistance drop" -> the source's number. The arXiv abstract
--     (2612.27090): the pair-breaking peak "emerges only near the onset of diamagnetic shielding, some 30 K
--     below the resistive onset". "well below" is vague; the number is in the source.
-- (2) Promise 56 and its post 225 are retired, as promise 168 was (#246). The "promise" is a 2009 University of
--     Toronto MASc thesis (Abu El Samid, TSpace hdl 1807/17148) restating NASA's plan in one sentence. The thesis
--     author is not the promise-maker (promises v31 now skips papers that report another organisation's plan,
--     maker "other"). The sentence also overstates NASA's plan: the 2005 plan (ESAS / Constellation) was a crewed
--     return by 2018 with a permanent outpost later, not "permanently by 2018".
--     Not referenced by any reel or live story (checked Dec 29). The Plus Stack mock uses it: Design must swap it.
begin;
create schema if not exists qa_backup;
revoke all on schema qa_backup from public, anon, authenticated;
create table qa_backup.p359_posts_20261229 as select id, plain_headline from public.posts where id = 359;
create table qa_backup.p56_promises_20261229 as select * from public.promises where id = 56;
create table qa_backup.p56_posts_20261229 as select * from public.posts where id = 225;
update public.posts set plain_headline = 'Squeezed nickelate shows electron-pair signal only about 30 K below the resistance drop' where id = 359;
delete from public.posts where id = 225 and meta->>'promise_id' = '56';
delete from public.promises where id = 56;
commit;
