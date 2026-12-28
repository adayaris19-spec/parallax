-- Absolute "never / no one has yet / still not" claims that no source supports today (QA, Dec 28, from the
-- Manager). Scanned: all posts and promise verdicts of the last 6 months (530 rows). Undo:
-- qa-negative-claims-2026-12-28-undo.sql. Rows are copied to qa_backup first.
--   promise 9 / post 25: "No mission has yet drilled into the Moon's polar ice" is unconfirmed; dropped. Also
--     VIPER's 2025 award is an OPTION to deliver, aiming for late 2027 (nasa.gov release, 19 Sep 2025).
--   promise 2 / post 13: "never flown, by 2017 or since" and "a full transfer ... has still not been
--     demonstrated" had no source after 2012. Replaced with NASA's own history: the CPST flight demo ran
--     Apr 2011 - Feb 2014; the eCryo ground project replaced it in FY15 (NASA STMD slides, Nov 2016).
--   post 418: "No public test has ever beamed power from orbit to ground" is out of date: Caltech's MAPLE
--     beamed detectable power to a receiver on its Pasadena campus on 22 May 2023 (caltech.edu, 1 Jun 2023).
--   post 180: "not yet tested in people" rests on a mouse study; now says only what the study shows.
begin;
create schema if not exists qa_backup;
revoke all on schema qa_backup from public, anon, authenticated;
create table qa_backup.neg_promises_20261228 as select * from public.promises where id in (2, 9);
create table qa_backup.neg_posts_20261228 as select * from public.posts where id in (13, 25, 180, 418);

-- VIPER (promise 9, post 25)
update public.promises set
  verdict = $q$Resource Prospector never launched: NASA cancelled it in 2018. Its successor rover, VIPER, was cancelled in 2024, then revived: in September 2025 NASA gave Blue Origin a contract with an option to land it at the Moon's south pole, aiming for late 2027. NASA said it would decide on that option after Blue Origin's first Blue Moon MK1 lander flight.$q$,
  check_note = 'Corrected by QA Dec 28: dropped an unconfirmed "no mission has yet" claim; VIPER delivery is an option (nasa.gov, Sep 2025)'
  where id = 9;
update public.posts set
  body = (select verdict from public.promises where id = 9), plain_body = null
  where id = 25;

-- Cryogenic propellant demo (promise 2, post 13)
update public.promises set
  verdict = $q$NASA worked on a single-spacecraft flight demonstration of storing and transferring super-cold propellant from April 2011 to February 2014, then turned it into a ground technology project; a ground demonstration project, Evolvable Cryogenics (eCryo), replaced it in fiscal year 2015. No NASA demonstration flew by 2017.$q$,
  verdict_sources = coalesce(verdict_sources, '[]'::jsonb) || $j$[{"title": "Cryogenic Fluid Management Investments Overview", "url": "https://www.nasa.gov/sites/default/files/atoms/files/nac_jsheehy_cryo_nov2016_tagged.pdf", "year": 2016, "venue": "nasa.gov", "kind": "web"}]$j$::jsonb,
  check_note = 'Corrected by QA Dec 28: replaced unsourced "never flown since / still not demonstrated" with NASA STMD project history (Nov 2016)'
  where id = 2;
update public.posts set
  body = (select verdict from public.promises where id = 2),
  plain_body = $q$NASA worked on a flight test of storing and moving super-cold rocket fuel in orbit from 2011 to early 2014, then dropped it. A ground test project replaced it in 2015, so no NASA demo flew by 2017.$q$,
  sources = sources || $j$[{"title": "Cryogenic Fluid Management Investments Overview", "url": "https://www.nasa.gov/sites/default/files/atoms/files/nac_jsheehy_cryo_nov2016_tagged.pdf", "year": 2016, "venue": "nasa.gov", "kind": "web"}]$j$::jsonb
  where id = 13;

-- Orbit-to-ground power (post 418)
update public.posts set
  headline = $q$A 2013 paper found no orbit-to-ground power test; Caltech beamed detectable power from orbit in 2023$q$,
  plain_headline = $q$Caltech beamed a detectable amount of power from orbit to the ground in 2023$q$,
  body = $q$A 2013 paper said no orbit-to-ground power transfer test mission had been publicly disclosed. In 2023, Caltech's MAPLE experiment in orbit beamed power that a receiver on the roof of a lab on its Pasadena campus detected on May 22. A proposed CubeSat swarm concept would demonstrate kW-scale wireless power, a scaled test of the concept ahead of full-scale systems.$q$,
  plain_body = $q$A 2013 paper said no orbit-to-ground power test had been made public. In May 2023, Caltech's MAPLE experiment beamed power from orbit that a receiver on its campus detected. A proposed CubeSat swarm would demonstrate kilowatt-scale wireless power as a smaller step before full systems.$q$,
  sources = sources || $j$[{"title": "In a First, Caltech's Space Solar Power Demonstrator Wirelessly Transmits Power in Space", "url": "https://www.caltech.edu/about/news/in-a-first-caltechs-space-solar-power-demonstrator-wirelessly-transmits-power-in-space", "year": 2023, "venue": "caltech.edu", "kind": "web"}]$j$::jsonb
  where id = 418;

-- Islet transplants (post 180)
update public.posts set
  body = $q$In mice given human immune systems, transplanting human islets alongside stromal cells engineered to make alpha-1 antitrypsin improved graft survival by dampening B- and T-cell responses. This could reduce the need for lifelong immune-suppressing drugs; the study was in mice, not people.$q$,
  plain_body = $q$In mice with human immune systems, islets transplanted with support cells engineered to make alpha-1 antitrypsin survived better, as B- and T-cell attacks were calmed. This could cut the need for lifelong immune drugs, but the study was in mice, not people.$q$
  where id = 180;
commit;
