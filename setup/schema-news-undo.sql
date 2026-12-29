-- Undo setup/schema-news.sql. Posts already made from news items stay (they are ordinary posts with their
-- sources); only the feed tables, the paper dates and the jobs go.
select cron.unschedule('parallax-news') where exists (select 1 from cron.job where jobname = 'parallax-news');
select cron.unschedule('parallax-paper-dates') where exists (select 1 from cron.job where jobname = 'parallax-paper-dates');
drop table if exists news_items;
drop table if exists news_feeds;
drop table if exists news_settings;
drop function if exists parallax_set_paper_dates(jsonb);
drop index if exists papers_undated;
alter table papers drop column if exists date_source;
alter table papers drop column if exists published_on;
notify pgrst, 'reload schema';
