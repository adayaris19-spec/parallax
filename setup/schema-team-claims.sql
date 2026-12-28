-- PARALLAX team claims ("Claim your team") — run after schema-funding.sql. Undo: schema-team-claims-undo.sql.
--
-- A team Parallax already shows (from its charity list or federal grants) gets a page at #/claim/<key>:
-- what Parallax shows about it, and a ~5-minute sign-up. A claim is reviewed by the owner before
-- anything goes public. The page is not linked from the app.
--
--   claim_profiles          one row per team that can be claimed: the pilot list (Dec 28 2026)
--   claim_profile_problems  the problems Parallax links to each team, and where the link came from
--   team_claims             who claimed, with what evidence, and the owner's verdict
--
-- Every write goes through the `fund` function. People only read profiles (they hold public data).

-- Teams: new kinds, the profile they claimed, and the terms they accepted.
alter table teams drop constraint if exists teams_kind_check;
alter table teams add constraint teams_kind_check check (kind in ('lab', 'nonprofit', 'company', 'individual', 'fro', 'open_science'));
alter table teams add column if not exists claim_key text unique;
alter table teams add column if not exists terms_version text;
alter table teams add column if not exists terms_accepted_at timestamptz;
grant select (id, owner, name, kind, website, about, country, payouts_ready, approved, created_at, claim_key) on teams to anon, authenticated;

create table if not exists claim_profiles (
  key text primary key check (key ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
  name text not null,
  website text not null,                         -- official site, checked by hand
  domains text[] not null default '{}',          -- email domains that count as the team's own
  kind text not null check (kind in ('nonprofit', 'company', 'fro', 'open_science')),
  ein text,                                      -- digits only, as in goal_orgs
  summary text not null,                         -- Parallax's own one-line summary
  grant_recipient text,                          -- exact grant_awards.recipient, if any
  area text not null,
  added_from text not null check (added_from in ('charity list', 'grants', 'web')),
  created_at timestamptz not null default now()
);
alter table claim_profiles enable row level security;
drop policy if exists "claim profiles are public" on claim_profiles;
create policy "claim profiles are public" on claim_profiles for select using (true);
grant select on claim_profiles to anon, authenticated;

create table if not exists claim_profile_problems (
  key text not null references claim_profiles(key) on delete cascade,
  goal_id bigint not null references goals(id) on delete cascade,
  node_key text not null,
  source text not null check (source in ('charity list', 'grant', 'web')),
  primary key (key, goal_id, node_key)
);
alter table claim_profile_problems enable row level security;
drop policy if exists "claim problems are public" on claim_profile_problems;
create policy "claim problems are public" on claim_profile_problems for select using (true);
grant select on claim_profile_problems to anon, authenticated;

create table if not exists team_claims (
  id bigint generated always as identity primary key,
  claim_key text not null references claim_profiles(key) on delete cascade,
  team_id uuid not null references teams(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  person_name text not null check (char_length(person_name) between 2 and 80),
  person_role text not null check (char_length(person_role) between 2 and 80),
  email text not null,                           -- the signed-in address, copied from auth
  domain_match boolean not null default false,   -- email domain is one of the profile's domains
  legal_name text not null check (char_length(legal_name) between 2 and 120),
  tax_id text not null default '' check (char_length(tax_id) <= 30),
  ein_match boolean not null default false,
  evidence_url text not null default '' check (char_length(evidence_url) <= 300),
  -- draft: step 1 done, terms not yet accepted (the owner is not told). pending: sent for review.
  status text not null default 'draft' check (status in ('draft', 'pending', 'approved', 'rejected')),
  submitted_at timestamptz,
  review_note text not null default '' check (char_length(review_note) <= 500),
  reviewed_at timestamptz,
  created_at timestamptz not null default now()
);
-- One open or approved claim per profile; a rejected one can be followed by a new claim.
create unique index if not exists team_claims_one_live on team_claims (claim_key) where status in ('pending', 'approved');
alter table team_claims enable row level security;
drop policy if exists "people see their own claims" on team_claims;
create policy "people see their own claims" on team_claims for select using (user_id = auth.uid());
grant select on team_claims to authenticated;

-- Whether a profile is already claimed, without saying by whom.
create or replace view claim_status as
  select p.key, coalesce((select c.status from team_claims c where c.claim_key = p.key and c.status in ('pending', 'approved') limit 1), 'open') as status
  from claim_profiles p;
grant select on claim_status to anon, authenticated;

-- ---------------------------------------------------------------- pilot list (owner-approved Dec 28 2026)
-- Summaries for charity-list teams come from goal_orgs.why; the others paraphrase the team's own site.
insert into claim_profiles (key, name, website, domains, kind, ein, summary, grant_recipient, area, added_from) values
  ('open-lunar-foundation', 'Open Lunar Foundation', 'https://www.openlunar.org', '{openlunar.org}', 'nonprofit', '824265651', '', null, 'space', 'charity list'),
  ('seti-institute', 'SETI Institute', 'https://www.seti.org', '{seti.org}', 'nonprofit', '942951356', '', null, 'space', 'charity list'),
  ('b612-foundation', 'B612 Foundation', 'https://b612foundation.org', '{b612foundation.org}', 'nonprofit', '542078469', '', null, 'space', 'charity list'),
  ('the-mars-society', 'The Mars Society', 'https://www.marssociety.org', '{marssociety.org}', 'nonprofit', '311585646', '', null, 'space', 'charity list'),
  ('space-studies-institute', 'Space Studies Institute', 'https://ssi.org', '{ssi.org}', 'nonprofit', '222175320', '', null, 'space', 'charity list'),
  ('convergent-research', 'Convergent Research', 'https://www.convergentresearch.org', '{convergentresearch.org}', 'nonprofit', '883013217', '', null, 'future_tech', 'charity list'),
  ('arbor-neuroscience', 'Arbor Neuroscience (formerly Forest Neurotech)', 'https://www.arborneuroscience.org', '{arborneuroscience.org,forestneurotech.org}', 'fro', null,
     'A nonprofit focused research organisation, part of Convergent Research, building instruments to map brain circuits; its earlier work was a whole-brain ultrasound interface.', null, 'future_tech', 'web'),
  ('unitary-foundation', 'Unitary Foundation', 'https://unitary.foundation', '{unitary.foundation,unitaryfund.org}', 'open_science', null,
     'A nonprofit building open-source quantum software (mitiq for error mitigation, metriq for benchmarks, ucc as a compiler) and giving microgrants.', null, 'frontier_science', 'web'),
  ('high-temperature-superconductors', 'High Temperature Superconductors, Inc.', 'https://www.hitsuperconductors.com', '{hitsuperconductors.com,htsuperconductors.com}', 'company', null,
     'A company in Santa Barbara making high-temperature superconducting wire for fusion magnets, cables and electric machines.', 'High Temperature Superconductors, INC.', 'frontier_science', 'grants'),
  ('carbon-containment-lab', 'Carbon Containment Lab', 'https://carboncontainmentlab.org', '{carboncontainmentlab.org,cclab.org}', 'nonprofit', '934853247', '', null, 'energy_climate', 'charity list'),
  ('carbonplan', 'CarbonPlan', 'https://carbonplan.org', '{carbonplan.org}', 'nonprofit', '844378880', '', null, 'energy_climate', 'charity list'),
  ('cascade-climate', 'Cascade Climate', 'https://cascadeclimate.org', '{cascadeclimate.org}', 'nonprofit', '932117635', '', null, 'energy_climate', 'charity list'),
  ('cworthy', '[C]Worthy', 'https://www.cworthy.org', '{cworthy.org}', 'fro', null,
     'A nonprofit focused research organisation, with Convergent Research, building open-source models and data to measure ocean-based CO2 removal.', null, 'energy_climate', 'web'),
  ('ocean-visions', 'Ocean Visions', 'https://oceanvisions.org', '{oceanvisions.org}', 'nonprofit', '842130219', '', null, 'energy_climate', 'charity list'),
  ('openaq', 'OpenAQ', 'https://openaq.org', '{openaq.org}', 'open_science', '475324172', '', null, 'energy_climate', 'charity list'),
  ('secore-international', 'SECORE International', 'https://www.secore.org', '{secore.org}', 'nonprofit', '475385160', '', null, 'energy_climate', 'charity list'),
  ('aquaya-institute', 'Aquaya Institute', 'https://aquaya.org', '{aquaya.org}', 'nonprofit', '202977578', '', null, 'energy_climate', 'charity list'),
  ('inlyte-energy', 'Inlyte Energy', 'https://inlyteenergy.com', '{inlyteenergy.com}', 'company', null,
     'A company building iron-sodium long-duration batteries for utilities, data centres and commercial sites.', 'Inlyte Energy, INC.', 'energy_climate', 'grants'),
  ('phare-bio', 'Phare Bio', 'https://www.pharebio.org', '{pharebio.org}', 'nonprofit', '851085804', '', null, 'health', 'charity list'),
  ('tb-alliance', 'TB Alliance', 'https://www.tballiance.org', '{tballiance.org}', 'nonprofit', '134128413', '', null, 'health', 'charity list'),
  ('securebio', 'SecureBio', 'https://securebio.org', '{securebio.org}', 'nonprofit', '883068255', '', null, 'health', 'charity list'),
  ('buck-institute', 'Buck Institute for Research on Aging', 'https://www.buckinstitute.org', '{buckinstitute.org}', 'nonprofit', '943030609', '', null, 'health', 'charity list'),
  -- The mockup's example team; in the charity list and grants, site not checked by hand yet.
  ('coral-restoration-foundation', 'Coral Restoration Foundation', 'https://www.coralrestoration.org', '{coralrestoration.org}', 'nonprofit', '651054647', '', 'the Coral Restoration Foundation INC', 'energy_climate', 'charity list')
on conflict (key) do nothing;

-- Charity-list summaries: the first goal_orgs.why for the same EIN.
update claim_profiles p set summary = o.why
  from (select distinct on (ein) ein, why from goal_orgs where why <> '' order by ein, position) o
  where p.summary = '' and p.ein = o.ein;

-- Problems from the charity list (every goal the organisation is listed on).
insert into claim_profile_problems (key, goal_id, node_key, source)
  select p.key, o.goal_id, k, 'charity list'
  from claim_profiles p join goal_orgs o on o.ein = p.ein
  join goals g on g.id = o.goal_id and g.retired_at is null
  cross join lateral unnest(o.problems) k
  where p.added_from = 'charity list'
on conflict do nothing;
-- Problems from federal grants.
insert into claim_profile_problems (key, goal_id, node_key, source)
  select distinct p.key, a.goal_id, a.node_key, 'grant'
  from claim_profiles p join grant_awards a on a.recipient = p.grant_recipient
  join goals g on g.id = a.goal_id and g.retired_at is null
  where a.node_key is not null
on conflict do nothing;
-- Problems matched by hand from the team's own site (teams not yet in our data).
insert into claim_profile_problems (key, goal_id, node_key, source)
  select v.key, g.id, v.node_key, 'web'
  from (values
    ('arbor-neuroscience', 'brain-computer-interfaces', 'b1.4'),
    ('unitary-foundation', 'useful-quantum-computing', 'b4.4'),
    ('unitary-foundation', 'useful-quantum-computing', 'b5.2'),
    ('unitary-foundation', 'useful-quantum-computing', 'b6.1'),
    ('cworthy', 'carbon-removal', 'b4.3'),
    ('cworthy', 'carbon-removal', 'b5.1')
  ) v(key, slug, node_key) join goals g on g.slug = v.slug
  where exists (select 1 from nodes n where n.goal_id = g.id and n.key = v.node_key)
on conflict do nothing;

-- Check: every profile has a summary and at least one problem.
--   select key, summary = '' as no_summary, (select count(*) from claim_profile_problems q where q.key = p.key) problems from claim_profiles p order by 1;
