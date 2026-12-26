-- PARALLAX: outdated numbers, Dec 26 2026 (docs/numbers/UPDATE-2026-12.md, approved by the owner).
-- Run through the Management API. Step 1 shows the current values; step 2 changes only the text, one row
-- per statement by primary key, in one transaction. setup/goal-why.json carries the same goals.why text.

-- 1. Current values (keep this output: it is the undo).
select id, slug, why->>'today' as today, why->>'source' as source from goals where id in (12,13,21,19,22,15,14,10) order by id;
select id, key, why, plain_why, blocker, plain_blocker from nodes where id in (346, 373) order by id;

-- 2. The updates.
begin;
update goals set why = jsonb_set(jsonb_set(why, '{today}', to_jsonb('Malaria killed an estimated 634,000 people in 2025, most of them children under five in Africa. Cases are rising again where funding has fallen.'::text)), '{source}', to_jsonb('WHO, Malaria fact sheet (2025 data)'::text)) where id = 12; -- end-malaria
update goals set why = jsonb_set(jsonb_set(why, '{today}', to_jsonb('TB killed an estimated 1.13 million people in 2025, making it the deadliest single infection. Treatment takes months, and drug-resistant strains are spreading.'::text)), '{source}', to_jsonb('WHO Global TB Report, 2026'::text)) where id = 13; -- end-tuberculosis
update goals set why = jsonb_set(jsonb_set(why, '{today}', to_jsonb('About 645 million people went hungry in 2025, while farming already uses about half of the world''s habitable land and drives most forest loss.'::text)), '{source}', to_jsonb('FAO et al., SOFI 2026; Our World in Data'::text)) where id = 21; -- feed-ten-billion
update goals set why = jsonb_set(jsonb_set(why, '{today}', to_jsonb('About 322 million people live with depression. Many don''t get better on the first treatments they try, and in poorer countries most people get no treatment at all.'::text)), '{source}', to_jsonb('WHO, Depression fact sheet'::text)) where id = 19; -- end-depression
update goals set why = jsonb_set(jsonb_set(why, '{today}', to_jsonb('About 2.1 billion people still lack safely managed drinking water. Dirty water spreads diarrhoea and other diseases that hit young children hardest.'::text)), '{source}', to_jsonb('WHO, Drinking-water fact sheet (2024 data)'::text)) where id = 22; -- clean-water
update goals set why = jsonb_set(jsonb_set(why, '{today}', to_jsonb('More than 100,000 people are on the US transplant waiting list alone, and about 13 died each day waiting for an organ in 2023.'::text)), '{source}', to_jsonb('UNOS, 2025'::text)) where id = 15; -- lab-grown-organs
update goals set why = jsonb_set(jsonb_set(why, '{today}', to_jsonb('About 41 million people live with HIV. Pills keep the virus in check, but they must be taken every day for life, and if they stop, the virus comes back.'::text)), '{source}', to_jsonb('WHO, HIV fact sheet (end of 2025)'::text)) where id = 14; -- cure-hiv
update goals set why = jsonb_set(why, '{source}', to_jsonb('WHO, Cancer fact sheet (2024 data)'::text)) where id = 10; -- cancer-blood-test
update nodes set blocker = 'No vaccine has yet been shown in a large trial to prevent lung TB in teens and adults. The M72/AS01E candidate protected about half of infected adults in a mid-size trial, while BCG revaccination did not protect adolescents from sustained infection in a 2025 trial (NEJM). The confirming large-scale M72 trial is still running, and no candidate has crossed the finish line.', plain_blocker = 'No vaccine has passed a large trial yet. M72/AS01E protected about half of infected adults in a mid-size trial; BCG revaccination did not protect teens from sustained infection in a 2025 trial. The large M72 trial is still running.' where id = 346; -- end-tuberculosis b1.1
update nodes set why = 'A cure that only rich health systems can give would leave most of the world''s 41 million people with HIV behind.', plain_why = 'A cure only rich health systems can give would leave most of the world''s 41 million people with HIV behind.' where id = 373; -- cure-hiv b5
commit;

-- 3. Check: the same selects as step 1.
select id, slug, why->>'today' as today, why->>'source' as source from goals where id in (12,13,21,19,22,15,14,10) order by id;
select id, key, why, plain_why, blocker, plain_blocker from nodes where id in (346, 373) order by id;
