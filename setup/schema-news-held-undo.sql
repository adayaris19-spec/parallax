-- Undo setup/schema-news-held.sql (held changes not yet posted are lost; their items stay as "held").
drop index if exists news_items_held;
alter table news_items drop column if exists held_at;
alter table news_items drop column if exists held;
notify pgrst, 'reload schema';
