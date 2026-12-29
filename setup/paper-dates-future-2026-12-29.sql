-- PARALLAX one-off (Dec 29, QA round 3): re-date papers dated after today (a future journal issue taken as the
-- publication date; 14 on Dec 29). Run after deploying news with the no-future-dates rule; the next hourly dates run
-- re-dates them. Backup first.
create table if not exists qa_backup.papers_future_dates_20261229 as
  select id, published_on, date_source, date_precision from papers where published_on > current_date;
update papers set published_on = null, date_source = null, date_precision = null where published_on > current_date;
