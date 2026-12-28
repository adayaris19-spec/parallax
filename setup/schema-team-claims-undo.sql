-- Undo schema-team-claims.sql. Safe while no team has claimed (team_claims empty).
drop view if exists claim_status;
drop table if exists team_claims;
drop table if exists claim_profile_problems;
drop table if exists claim_profiles;
alter table teams drop column if exists terms_accepted_at;
alter table teams drop column if exists terms_version;
alter table teams drop column if exists claim_key;
alter table teams drop constraint if exists teams_kind_check;
alter table teams add constraint teams_kind_check check (kind in ('lab', 'nonprofit', 'company', 'individual'));
revoke select on teams from anon, authenticated;
grant select (id, owner, name, kind, website, about, country, payouts_ready, approved, created_at) on teams to anon, authenticated;
