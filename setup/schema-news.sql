-- PARALLAX news feeds (Dec 29): official news (agencies, labs, health bodies, companies, university press
-- offices) read from their free RSS/Atom feeds, so slow goals get verified news more often than papers alone
-- give them. The `news` function reads the feeds every hour and keeps the items that match a goal; the
-- goal's next pulse check sees them next to its new papers, and any post they lead to goes through the
-- same claim check. Feed list and measurements: docs/news-feeds/FEEDS.md. Undo: schema-news-undo.sql.
--
-- Also: papers.published_on, the date a paper really first appeared (Crossref "created", the date its DOI
-- was registered; arXiv "published", the first version; PubMed's Entrez date). Publication years from the
-- archive can be a year ahead (an issue dated 2027), which made old papers look new every day.

create table if not exists news_feeds (
  id bigint generated always as identity primary key,
  name text not null,                 -- who publishes it, as posts name them ("NASA", "UKAEA")
  url text not null unique,
  kind text not null,                 -- regulator | agency | health | lab | university | company | trade | nonprofit
  aliases text[],                     -- names a post may use for it ("NASA", "FIA"); null = the full name only
  goals text[],                       -- goal slugs this feed is about; null = many subjects (matched by goal words)
  terms text,                         -- licence / terms note
  image_license text,                 -- licence of the feed's own pictures, only where it is clear (null = not used)
  image_credit text,
  active boolean not null default true,
  etag text,
  last_modified text,
  last_status text,                   -- last fetch: "200 12 items", "304", "error ..."
  fetched_at timestamptz
);

create table if not exists news_items (
  id bigint generated always as identity primary key,
  feed_id bigint not null references news_feeds(id) on delete cascade,
  goal_id bigint not null references goals(id) on delete cascade,
  url text not null,
  title text not null,
  summary text,                       -- the feed's own summary (private, for the check only)
  page_text text,                     -- the linked page's text, for the claim check (private)
  image_url text,                     -- the item's own picture from the feed, if any (the post then needs no made one)
  published_at timestamptz,
  created_at timestamptz not null default now(),
  sent_at timestamptz,                -- given to a pulse check
  outcome text,                       -- used (a post, promise or added source) | not used
  unique (url, goal_id)
);
create index if not exists news_items_goal_new on news_items (goal_id, created_at) where sent_at is null;

-- The one switch that pauses the feeds and their use in pulse (QA, Dec 29): update news_settings set paused = true;
create table if not exists news_settings (
  id int primary key default 1 check (id = 1),
  paused boolean not null default false,
  updated_at timestamptz not null default now()
);
insert into news_settings (id) values (1) on conflict do nothing;
alter table news_settings enable row level security;
revoke all on news_settings from anon, authenticated;

-- Private: only the service role (the functions) reads or writes these.
alter table news_feeds enable row level security;
alter table news_items enable row level security;
revoke all on news_feeds, news_items from anon, authenticated;
-- Duplicates are told apart by normalised link (the news function normalises before saving).

alter table papers add column if not exists published_on date;
alter table papers add column if not exists date_source text;  -- crossref-published | crossref-created | arxiv | pubmed-epub | pubmed-print | pubmed-entrez | none
create index if not exists papers_undated on papers (year) where date_source is null;
-- The news function's dates: [{id, published_on, date_source}].
create or replace function parallax_set_paper_dates(dates jsonb) returns integer
language sql security definer set search_path = public as $$
  with r as (select * from jsonb_to_recordset(dates) as x(id text, published_on date, date_source text)),
  u as (update papers p set published_on = r.published_on, date_source = r.date_source from r where p.id = r.id returning 1)
  select count(*)::int from u;
$$;
revoke all on function parallax_set_paper_dates(jsonb) from public, anon, authenticated;
grant execute on function parallax_set_paper_dates(jsonb) to service_role;
notify pgrst, 'reload schema';

-- The feeds checked on Dec 29 that work, allow robots, and published in the last 6 months.
insert into news_feeds (name, url, kind, goals, terms) values
  ('NASA', 'https://www.nasa.gov/news-release/feed/', 'agency', null, 'US government work, public domain'),
  ('NASA', 'https://www.nasa.gov/missions/artemis/feed/', 'agency', '{moon-base}', 'US government work, public domain'),
  ('NASA', 'https://www.nasa.gov/humans-in-space/feed/', 'agency', '{moon-base,mars}', 'US government work, public domain'),
  ('NASA', 'https://science.nasa.gov/feed/', 'agency', null, 'US government work, public domain'),
  ('NASA JPL', 'https://www.jpl.nasa.gov/feeds/news/', 'agency', null, 'NASA/Caltech; our own summary, linked'),
  ('ESA', 'https://www.esa.int/rssfeed/TopNews', 'agency', null, '© ESA; headline, link and our own summary only'),
  ('ESA', 'https://www.esa.int/rssfeed/Our_Activities/Human_Spaceflight', 'agency', '{moon-base,mars}', '© ESA; headline, link and our own summary only'),
  ('JAXA', 'https://global.jaxa.jp/rss/press.rdf', 'agency', null, 'JAXA; our own summary, linked'),
  ('ESO', 'https://www.eso.org/public/news/feed/', 'agency', '{life-beyond-earth}', 'CC BY 4.0'),
  ('SETI Institute', 'https://www.seti.org/rss.xml', 'nonprofit', '{life-beyond-earth}', 'nonprofit; our own summary, linked'),
  ('The Planetary Society', 'https://www.planetary.org/rss/articles', 'nonprofit', null, 'nonprofit; our own summary, linked'),
  ('Rocket Lab', 'https://www.rocketlabusa.com/updates/rss/', 'company', '{reusable-rockets}', 'company statements'),
  ('Firefly Aerospace', 'https://fireflyspace.com/feed/', 'company', '{moon-base,reusable-rockets}', 'company statements'),
  ('Intuitive Machines', 'https://investors.intuitivemachines.com/rss/news-releases.xml', 'company', '{moon-base}', 'company statements'),
  ('Space Solar', 'https://www.spacesolar.co.uk/feed/', 'company', '{space-solar-power}', 'company statements'),
  ('UKAEA', 'https://www.gov.uk/government/organisations/uk-atomic-energy-authority.atom', 'agency', '{fusion}', 'Open Government Licence v3'),
  ('Fusion Industry Association', 'https://www.fusionindustryassociation.org/feed/', 'trade', '{fusion}', 'trade body statements'),
  ('Fusion for Energy', 'https://fusionforenergy.europa.eu/feed/', 'agency', '{fusion}', 'EU agency; our own summary, linked'),
  ('LLNL National Ignition Facility', 'https://lasers.llnl.gov/rss.xml', 'lab', '{fusion}', 'US DOE lab; our own summary, linked'),
  ('TAE Technologies', 'https://tae.com/feed/', 'company', '{fusion}', 'company statements'),
  ('General Fusion', 'https://generalfusion.com/feed/', 'company', '{fusion}', 'company statements'),
  ('Tokamak Energy', 'https://tokamakenergy.com/feed/', 'company', '{fusion}', 'company statements'),
  ('IAEA', 'https://www.iaea.org/feeds/topnews', 'agency', '{fusion,small-modular-reactors}', 'UN agency; our own summary, linked'),
  ('US DOE Office of Nuclear Energy', 'https://www.energy.gov/ne/rss.xml', 'agency', '{small-modular-reactors}', 'US government work, public domain'),
  ('World Nuclear News', 'https://www.world-nuclear-news.org/rss', 'trade', '{small-modular-reactors,fusion}', 'World Nuclear Association (industry); our own summary, linked'),
  ('US NRC', 'https://www.nrc.gov/public-involve/rss?feed=news', 'regulator', '{small-modular-reactors}', 'US government work, public domain'),
  ('NIH', 'https://www.nih.gov/news-releases/feed.xml', 'health', null, 'US government work, public domain'),
  ('US FDA', 'https://www.fda.gov/about-fda/contact-fda/stay-informed/rss-feeds/press-releases/rss.xml', 'regulator', null, 'US government work, public domain'),
  ('CDC', 'https://tools.cdc.gov/api/v2/resources/media/132608.rss', 'health', null, 'US government work, public domain'),
  ('Gates Foundation', 'https://www.gatesfoundation.org/rss', 'nonprofit', null, 'foundation; our own summary, linked'),
  ('GARDP', 'https://gardp.org/feed/', 'nonprofit', '{end-superbugs}', 'nonprofit; our own summary, linked'),
  ('TB Alliance', 'https://www.tballiance.org/feed/', 'nonprofit', '{end-tuberculosis}', 'nonprofit; our own summary, linked'),
  ('The Global Fund', 'https://www.theglobalfund.org/data/rss-feeds/latest/', 'health', '{end-malaria,end-tuberculosis}', 'our own summary, linked'),
  ('GRAIL', 'https://investors.grail.com/rss/news-releases.xml', 'company', '{cancer-blood-test}', 'company statements'),
  ('FAO', 'https://www.fao.org/feeds/fao-newsroom-rss', 'agency', '{feed-ten-billion}', '© FAO; our own summary, linked'),
  ('Climeworks', 'https://climeworks.com/feed/news', 'company', '{carbon-removal}', 'company statements'),
  ('AIMS', 'https://www.aims.gov.au/rss.xml', 'agency', '{restore-coral-reefs}', 'Australian government; our own summary, linked'),
  ('GBRMPA', 'https://www2.gbrmpa.gov.au/rss.xml', 'agency', '{restore-coral-reefs}', 'Australian government; our own summary, linked'),
  ('Coral Restoration Foundation', 'https://coralrestoration.org/feed/', 'nonprofit', '{restore-coral-reefs}', 'nonprofit; our own summary, linked'),
  ('NOAA', 'https://www.noaa.gov/rss.xml', 'agency', null, 'US government work, public domain'),
  ('NIST', 'https://www.nist.gov/news-events/news/rss.xml', 'agency', null, 'US government work, public domain'),
  ('US NSF', 'https://www.nsf.gov/rss/rss_www_news.xml', 'agency', null, 'US government work, public domain'),
  ('Sandia National Laboratories', 'https://newsreleases.sandia.gov/feed/', 'lab', null, 'US DOE lab; our own summary, linked'),
  ('Fermilab', 'https://news.fnal.gov/feed/', 'lab', '{useful-quantum-computing,quantum-internet}', 'US DOE lab; our own summary, linked'),
  ('IBM Research', 'https://research.ibm.com/rss', 'company', '{useful-quantum-computing}', 'company statements'),
  ('Google', 'https://blog.google/technology/research/rss/', 'company', null, 'company statements'),
  ('Google Research', 'https://research.google/blog/rss/', 'company', null, 'company statements'),
  ('IonQ', 'https://ionq.com/news/rss.xml', 'company', '{useful-quantum-computing}', 'company statements'),
  ('QuantumScape', 'https://ir.quantumscape.com/rss/news-releases.xml', 'company', '{solid-state-batteries}', 'company statements'),
  ('MIT', 'https://news.mit.edu/rss/feed', 'university', null, 'university press office; our own summary, linked'),
  ('Caltech', 'https://www.caltech.edu/about/news/rss', 'university', null, 'university press office; our own summary, linked'),
  ('University of Cambridge', 'https://www.cam.ac.uk/news/feed', 'university', null, 'university press office; our own summary, linked'),
  ('UC Berkeley', 'https://news.berkeley.edu/feed/', 'university', null, 'university press office; our own summary, linked'),
  ('Harvard', 'https://news.harvard.edu/gazette/feed/', 'university', null, 'university press office; our own summary, linked'),
  ('ETH Zurich', 'https://ethz.ch/en/news-and-events/eth-news/news/_jcr_content.feed', 'university', null, 'university press office; our own summary, linked')
on conflict (url) do nothing;

-- The names a post may use for each publisher (QA, Dec 29: never a single word of the name, like "Fusion").
-- Pictures the photo step may use as they are (setup/functions/media: an open licence and a credit), only where
-- the licence is clear: NASA's own sites, and ESO (CC BY 4.0). Other feeds' pictures are not used.
update news_feeds set image_license = 'NASA media (not copyrighted)', image_credit = 'NASA'
  where url ~ '^https://(www|science)\.nasa\.gov/' and image_license is null;
update news_feeds set image_license = 'NASA media (not copyrighted)', image_credit = 'NASA/JPL-Caltech'
  where url ~ '^https://www\.jpl\.nasa\.gov/' and image_license is null;
update news_feeds set image_license = 'CC BY 4.0', image_credit = 'ESO' where url ~ '^https://www\.eso\.org/' and image_license is null;

update news_feeds f set aliases = v.a from (values
  ('NASA', '{"NASA"}'::text[]),
  ('NASA JPL', '{"JPL","NASA"}'::text[]),
  ('ESA', '{"ESA","European Space Agency"}'::text[]),
  ('JAXA', '{"JAXA"}'::text[]),
  ('ESO', '{"ESO","European Southern Observatory"}'::text[]),
  ('SETI Institute', '{"SETI Institute"}'::text[]),
  ('The Planetary Society', '{"Planetary Society"}'::text[]),
  ('Rocket Lab', '{"Rocket Lab"}'::text[]),
  ('Firefly Aerospace', '{"Firefly Aerospace","Firefly"}'::text[]),
  ('Intuitive Machines', '{"Intuitive Machines"}'::text[]),
  ('Space Solar', '{"Space Solar"}'::text[]),
  ('UKAEA', '{"UKAEA","UK Atomic Energy Authority"}'::text[]),
  ('Fusion Industry Association', '{"Fusion Industry Association","FIA"}'::text[]),
  ('Fusion for Energy', '{"Fusion for Energy","F4E"}'::text[]),
  ('LLNL National Ignition Facility', '{"Lawrence Livermore","LLNL","National Ignition Facility"}'::text[]),
  ('TAE Technologies', '{"TAE Technologies","TAE"}'::text[]),
  ('General Fusion', '{"General Fusion"}'::text[]),
  ('Tokamak Energy', '{"Tokamak Energy"}'::text[]),
  ('IAEA', '{"IAEA","International Atomic Energy Agency"}'::text[]),
  ('US DOE Office of Nuclear Energy', '{"DOE","Department of Energy","Energy Department"}'::text[]),
  ('World Nuclear News', '{"World Nuclear News"}'::text[]),
  ('US NRC', '{"NRC","Nuclear Regulatory Commission"}'::text[]),
  ('NIH', '{"NIH","National Institutes of Health"}'::text[]),
  ('US FDA', '{"FDA","Food and Drug Administration"}'::text[]),
  ('CDC', '{"CDC","Centers for Disease Control"}'::text[]),
  ('Gates Foundation', '{"Gates Foundation"}'::text[]),
  ('GARDP', '{"GARDP"}'::text[]),
  ('TB Alliance', '{"TB Alliance"}'::text[]),
  ('The Global Fund', '{"Global Fund"}'::text[]),
  ('GRAIL', '{"GRAIL"}'::text[]),
  ('FAO', '{"FAO","Food and Agriculture Organization"}'::text[]),
  ('Climeworks', '{"Climeworks"}'::text[]),
  ('AIMS', '{"AIMS","Australian Institute of Marine Science"}'::text[]),
  ('GBRMPA', '{"GBRMPA","Great Barrier Reef Marine Park Authority"}'::text[]),
  ('Coral Restoration Foundation', '{"Coral Restoration Foundation"}'::text[]),
  ('NOAA', '{"NOAA"}'::text[]),
  ('NIST', '{"NIST"}'::text[]),
  ('US NSF', '{"NSF","National Science Foundation"}'::text[]),
  ('Sandia National Laboratories', '{"Sandia"}'::text[]),
  ('Fermilab', '{"Fermilab"}'::text[]),
  ('IBM Research', '{"IBM"}'::text[]),
  ('Google', '{"Google"}'::text[]),
  ('Google Research', '{"Google"}'::text[]),
  ('IonQ', '{"IonQ"}'::text[]),
  ('QuantumScape', '{"QuantumScape"}'::text[]),
  ('MIT', '{"MIT"}'::text[]),
  ('Caltech', '{"Caltech"}'::text[]),
  ('University of Cambridge', '{"University of Cambridge","Cambridge"}'::text[]),
  ('UC Berkeley', '{"UC Berkeley","Berkeley"}'::text[]),
  ('Harvard', '{"Harvard"}'::text[]),
  ('ETH Zurich', '{"ETH Zurich","ETH"}'::text[])
) as v(name, a) where f.name = v.name and f.aliases is null;

-- Hourly at :41, reusing the admin headers of the promises job (as parallax-challenges does). Only after
-- the owner approves going live: until then the function is called by hand for the dry run.
-- select cron.schedule('parallax-news', '41 * * * *',
--   replace((select command from cron.job where jobname = 'parallax-promises'), '/functions/v1/promises', '/functions/v1/news'));
-- Paper dates: every 10 minutes until the backfill is done (each run dates about 2,000 papers), then change it
-- to hourly (it then dates new papers as the library adds them):
-- select cron.schedule('parallax-paper-dates', '*/10 * * * *',
--   replace(replace((select command from cron.job where jobname = 'parallax-promises'), '/functions/v1/promises', '/functions/v1/news'), '{}', '{"action":"dates"}'));
