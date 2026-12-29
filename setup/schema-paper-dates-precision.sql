-- PARALLAX paper dates, precision (Dec 29, Manager): a month-only date (a journal issue, which reads as the 1st)
-- or a year-only one must not be taken as day-precise by "new since yesterday". The news function now prefers a
-- day-precise publication date and records the precision of the date it keeps. Run before deploying news from
-- this change. Undo: schema-paper-dates-precision-undo.sql.
alter table papers add column if not exists date_precision text;  -- day | month | year
create or replace function parallax_set_paper_dates(dates jsonb) returns integer
language sql security definer set search_path = public as $$
  with r as (select * from jsonb_to_recordset(dates) as x(id text, published_on date, date_source text, date_precision text)),
  u as (update papers p set published_on = r.published_on, date_source = r.date_source, date_precision = r.date_precision
        from r where p.id = r.id returning 1)
  select count(*)::int from u;
$$;
revoke all on function parallax_set_paper_dates(jsonb) from public, anon, authenticated;
grant execute on function parallax_set_paper_dates(jsonb) to service_role;
-- Re-date everything dated under the earlier rules (Entrez dates, DOI registration dates, no precision):
update papers set published_on = null, date_source = null where date_source in ('crossref', 'pubmed', 'crossref-published', 'crossref-created', 'pubmed-epub', 'pubmed-print', 'pubmed-entrez');
update papers set date_precision = 'day' where date_source = 'arxiv' and date_precision is null;
notify pgrst, 'reload schema';
