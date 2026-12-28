-- Post 40 / promise 21 (carbon removal): the verdict "no air-capture plant making chemicals from CO2 has
-- shown it can break even" and "policy gains that have not yet materialised" had no source; its only
-- source is the 2021 paper the promise comes from. Narrowed to what that paper says (abstract, Carbon
-- Capture Science & Technology 2021, doi 10.1016/j.ccst.2021.100025). With no source on the outcome and
-- the due year (2026) not yet over, the status goes from "broken" to "unclear" (QA, Dec 28).
-- Undo: qa-post40-2026-12-28-undo.sql. Rows are copied to qa_backup first.
begin;
create schema if not exists qa_backup;
revoke all on schema qa_backup from public, anon, authenticated;
create table qa_backup.p40_promises_20261228 as select * from public.promises where id = 21;
create table qa_backup.p40_posts_20261228 as select * from public.posts where id = 40;

update public.promises set
  status = 'unclear',
  verdict = $q$The 2021 study designed a direct air capture plant that turns captured CO2 into chemicals with a solid oxide electrolysis unit. It calculated a net present value of -$4.6 billion and a levelised cost of $382 per ton of CO2, and its scenario analysis suggested both could reach break-even within 4-5 years as the technology matured and the net-zero economy grew. Parallax has no source yet on whether such a plant has broken even.$q$,
  check_note = 'Corrected by QA Dec 28: unsourced "no plant has broken even" removed; narrowed to the 2021 paper; status broken -> unclear'
  where id = 21;
update public.posts set
  headline = $q$In 2021, researchers suggested air-capture-to-chemicals plants could break even within 4-5 years$q$,
  plain_headline = $q$A 2021 study said air-capture-to-chemicals plants could break even within 4-5 years$q$,
  body = (select verdict from public.promises where id = 21),
  plain_body = $q$A 2021 study designed a plant that pulls CO2 from the air and turns it into chemicals. It found the plant would lose money at first ($382 per ton of CO2) but could break even within 4-5 years as the technology improved. Parallax has no source yet on whether one has.$q$
  where id = 40;
commit;
