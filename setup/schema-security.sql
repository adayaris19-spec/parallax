-- PARALLAX: Supabase Security Advisor hardening (QA, Dec 29). Safe to run again.
-- Run after schema-health.sql and schema-accounts.sql, which hold the changed function bodies
-- (parallax_health output made safe to publish; profile handles never made from the email).
--
-- What the Advisor flagged and what this does:
-- 1. SECURITY DEFINER functions callable by the public key (anon) or any signed-in user (authenticated).
--    Postgres grants EXECUTE to PUBLIC by default, so each revoke names public, anon and authenticated,
--    then grants back only who calls it.
--    - parallax_new_profile, parallax_report_limit: trigger functions. A direct call fails anyway
--      ("trigger functions can only be called as triggers"); the grant was noise. Triggers keep firing:
--      EXECUTE is checked when a trigger is created, not when it fires.
--    - parallax_crossover_candidates: called only by the crossovers function (service role). A public call
--      could run its node_papers self-join with min_shared = 1 over and over (database load, no data).
--    - my_giving, my_giving_ref: signed-in only (the app calls them only with a session). For anon both
--      already returned nothing (they filter on auth.uid()).
--    - parallax_health: stays callable by anon on purpose. .github/workflows/health.yml calls it with the
--      site's public key; its lines are now safe to publish (see schema-health.sql).
--    - guess, parallax_view: stay public on purpose (signed-out guesses and page-view counts).
--    - delete_my_account: signed-in only, deletes only the caller (unchanged).
-- 2. function_search_path_mutable: the 5 functions below get a fixed search_path.
-- 3. materialized_view_in_api (node_links, node_years): kept public on purpose. They hold only research
--    counts derived from node_papers, which is public, and parallax_goal_page (SECURITY INVOKER, called
--    with the public key for every goal page) reads both. Revoking them would break goal pages.
-- Not changed (information level): rls_enabled_no_policy on 33 tables means "locked: only the service
-- role reads or writes them", which is what those tables (budget, jobs, donations, push subscriptions,
-- guesses...) should be.

-- 1. Who may call what.
revoke all on function public.parallax_new_profile() from public, anon, authenticated;
revoke all on function public.parallax_report_limit() from public, anon, authenticated;
revoke all on function public.parallax_crossover_candidates(integer) from public, anon, authenticated;
grant execute on function public.parallax_crossover_candidates(integer) to service_role;
revoke all on function public.my_giving() from public, anon;
grant execute on function public.my_giving() to authenticated, service_role;
revoke all on function public.my_giving_ref() from public, anon;
grant execute on function public.my_giving_ref() to authenticated, service_role;

-- 2. Fixed search_path (none of these is SECURITY DEFINER; this only removes the Advisor warning and
--    stops a caller's own search_path from changing which table a name means).
alter function public.parallax_contribution_guard() set search_path = public;
alter function public.parallax_goal_paper_count(bigint) set search_path = public;
alter function public.parallax_match_facts(text, integer) set search_path = public;
alter function public.parallax_match_visuals(text, integer) set search_path = public;
alter function public.parallax_match_visuals_many(text[], integer) set search_path = public;

notify pgrst, 'reload schema';
