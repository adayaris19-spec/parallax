-- Undo setup/schema-paper-dates-precision.sql (the dates themselves stay; re-run the news dates action to redo them).
create or replace function parallax_set_paper_dates(dates jsonb) returns integer
language sql security definer set search_path = public as $$
  with r as (select * from jsonb_to_recordset(dates) as x(id text, published_on date, date_source text)),
  u as (update papers p set published_on = r.published_on, date_source = r.date_source from r where p.id = r.id returning 1)
  select count(*)::int from u;
$$;
revoke all on function parallax_set_paper_dates(jsonb) from public, anon, authenticated;
grant execute on function parallax_set_paper_dates(jsonb) to service_role;
alter table papers drop column if exists date_precision;
notify pgrst, 'reload schema';
