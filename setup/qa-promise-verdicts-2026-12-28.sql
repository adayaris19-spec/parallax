-- Promise verdicts missing 2025-2026 events, and promise posts cut off mid-sentence (QA, Dec 28, after the
-- Manager's story review). Undo: qa-promise-verdicts-2026-12-28-undo.sql. Rows are copied first to qa_backup.
--   promise 10 / post 28: leaves out Artemis II (crewed lunar flyby, 1-10 April 2026) and the current plan
--     (Artemis III: a 2027 docking test in Earth orbit; first Artemis landing on Artemis IV in 2028). nasa.gov.
--   promise 9 / post 25: VIPER was cancelled in 2024 but revived in 2025; Blue Origin is to land it in late
--     2027 (nasa.gov). Post 25 also ended mid-sentence.
--   posts 24 and 26: ended mid-sentence (an October fact-check pass cut corrected text at 400 characters).
begin;
create schema if not exists qa_backup;
revoke all on schema qa_backup from public, anon, authenticated;
create table qa_backup.verdict_promises_20261228 as select * from public.promises where id in (9, 10);
create table qa_backup.verdict_posts_20261228 as select * from public.posts where id in (24, 25, 26, 28);

update public.promises set
  verdict = $q$No astronauts returned to the Moon by 2020: in 2019 the US reset its target to 2024 under Artemis, and that slipped too. Artemis II flew four astronauts around the Moon on 1-10 April 2026, without landing; NASA now plans the first Artemis landing on Artemis IV in 2028, after a 2027 docking test in Earth orbit on Artemis III.$q$,
  verdict_sources = verdict_sources || $j$[{"title": "Artemis II: NASA's First Crewed Lunar Flyby in 50 Years", "url": "https://www.nasa.gov/mission/artemis-ii/", "year": 2026, "venue": "nasa.gov", "kind": "web"}, {"title": "Artemis - NASA", "url": "https://www.nasa.gov/humans-in-space/artemis/", "year": 2026, "venue": "nasa.gov", "kind": "web"}]$j$::jsonb,
  check_note = 'Corrected by QA Dec 28: Artemis II and the current Artemis plan, from nasa.gov'
  where id = 10;
update public.posts set
  headline = $q$In 2005, researchers expected astronauts back on the Moon by 2020. No landing yet.$q$,
  body = (select verdict from public.promises where id = 10),
  sources = sources || $j$[{"title": "Artemis II: NASA's First Crewed Lunar Flyby in 50 Years", "url": "https://www.nasa.gov/mission/artemis-ii/", "year": 2026, "venue": "nasa.gov", "kind": "web"}, {"title": "Artemis - NASA", "url": "https://www.nasa.gov/humans-in-space/artemis/", "year": 2026, "venue": "nasa.gov", "kind": "web"}]$j$::jsonb,
  plain_headline = null, plain_body = null
  where id = 28;

update public.promises set
  verdict = $q$Resource Prospector never launched: NASA cancelled it in 2018. Its successor rover, VIPER, was cancelled in 2024, then revived in 2025, with Blue Origin to land it at the lunar south pole in late 2027. No mission has yet drilled into the Moon's polar ice, so how much water is there and how easy it is to reach remain open questions.$q$,
  verdict_sources = verdict_sources || $j$[{"title": "NASA Selects Blue Origin to Deliver VIPER Rover to Moon's South Pole", "url": "https://www.nasa.gov/news-release/nasa-selects-blue-origin-to-deliver-viper-rover-to-moons-south-pole/", "year": 2025, "venue": "nasa.gov", "kind": "web"}]$j$::jsonb,
  check_note = 'Corrected by QA Dec 28: VIPER revived in 2025, from nasa.gov'
  where id = 9;
update public.posts set
  body = (select verdict from public.promises where id = 9),
  sources = sources || $j$[{"title": "NASA Selects Blue Origin to Deliver VIPER Rover to Moon's South Pole", "url": "https://www.nasa.gov/news-release/nasa-selects-blue-origin-to-deliver-viper-rover-to-moons-south-pole/", "year": 2025, "venue": "nasa.gov", "kind": "web"}]$j$::jsonb,
  plain_headline = null, plain_body = null
  where id = 25;

-- Post 24: the full text is its promise's (7) verdict.
update public.posts set body = (select verdict from public.promises where id = 7), plain_headline = null, plain_body = null where id = 24;
-- Post 26: keep its two complete, sourced sentences (Artemis II from nasa.gov); the cut third one is dropped.
update public.posts set
  body = $q$Orion was built, but the Constellation program it belonged to was cancelled in 2010. The capsule flew only uncrewed test missions in 2014 and 2022, and its first crewed trip around the Moon, Artemis II, came in April 2026, without a landing.$q$,
  sources = sources || $j$[{"title": "Artemis II: NASA's First Crewed Lunar Flyby in 50 Years", "url": "https://www.nasa.gov/mission/artemis-ii/", "year": 2026, "venue": "nasa.gov", "kind": "web"}]$j$::jsonb,
  plain_headline = null, plain_body = null
  where id = 26;
commit;
