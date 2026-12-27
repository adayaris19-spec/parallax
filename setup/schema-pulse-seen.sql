-- PARALLAX pulse: papers already sent to the model for a goal (Finance fix A, Dec 27). pulse skips them, so a
-- daily check reads only papers it hasn't seen (83% of Fusion's daily papers were repeats). Ids only, so
-- the check doesn't download old abstracts. Last 120 days of checks.
create or replace function parallax_pulse_seen(gid bigint) returns setof text
language sql stable security definer set search_path = public as $$
  select distinct jsonb_object_keys(recs) from pulse_jobs
  where goal_id = gid and recs is not null and created_at > now() - interval '120 days';
$$;
revoke all on function parallax_pulse_seen(bigint) from public, anon, authenticated;
grant execute on function parallax_pulse_seen(bigint) to service_role;
notify pgrst, 'reload schema';
