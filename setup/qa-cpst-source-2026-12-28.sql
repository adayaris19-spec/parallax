-- Post 13 / promise 2 (cryogenic propellant demo), QA Dec 28 (Manager's go).
--   Source: the cited NTRS 20130010978 is the IAC-12 slide deck ("late 2016 (TBR)"); the quoted sentence
--     "...leading to a flight demonstration in 2017" is in the conference paper, NTRS 20120016460 (James M.
--     Free, 63rd IAC, Naples, Oct 2012). The OpenAlex id W1587054184 belongs to the slide record, so it is
--     not kept.
--   Wording: "No NASA demonstration flew by 2017" and "never flew" had no source. NASA's NAC slides
--     (Nov 2016) give: CPST flight demonstration Apr 2011 - Feb 2014; eCryo replaced CPST in FY15.
--   Status stays "broken": the 2017 flight demo was ended in 2014.
-- Undo: qa-cpst-source-2026-12-28-undo.sql. Rows are copied to qa_backup first.
begin;
create schema if not exists qa_backup;
revoke all on schema qa_backup from public, anon, authenticated;
create table qa_backup.cpst_promises_20261228 as select * from public.promises where id = 2;
create table qa_backup.cpst_posts_20261228 as select * from public.posts where id = 13;

update public.promises set
  source = $j${"url": "https://ntrs.nasa.gov/citations/20120016460", "year": 2012, "title": "Concept Design of Cryogenic Propellant Storage and Transfer for Space Exploration", "venue": "63rd International Astronautical Congress (IAC-12), via NASA NTRS", "first_author": "James M. Free"}$j$::jsonb,
  verdict = $q$NASA worked on a single-spacecraft flight demonstration of storing and transferring super-cold propellant from April 2011 to February 2014, then turned it into a ground technology project; a ground demonstration project, Evolvable Cryogenics (eCryo), replaced it in fiscal year 2015.$q$,
  check_note = 'Corrected by QA Dec 28: source is the IAC-12 paper (NTRS 20120016460); unsourced "no demonstration flew" removed'
  where id = 2;
update public.posts set
  sources = jsonb_set(sources, '{0}', $j${"url": "https://ntrs.nasa.gov/citations/20120016460", "year": 2012, "title": "Concept Design of Cryogenic Propellant Storage and Transfer for Space Exploration", "venue": "63rd International Astronautical Congress (IAC-12), via NASA NTRS", "first_author": "James M. Free"}$j$::jsonb),
  headline = $q$In 2012, researchers expected an in-space cryogenic fuel transfer demo by 2017. NASA ended the flight demo in 2014.$q$,
  plain_headline = $q$A cryogenic fuel transfer demo expected by 2017 ended in 2014$q$,
  body = (select verdict from public.promises where id = 2),
  plain_body = $q$NASA worked on a flight test of storing and moving super-cold rocket fuel in orbit from 2011 to early 2014, then turned it into ground work. A ground test project, eCryo, replaced it in 2015.$q$
  where id = 13 and sources->0->>'url' like '%20130010978%';
commit;
