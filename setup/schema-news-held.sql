-- PARALLAX news publishing queue (Dec 29, Manager): pulse no longer posts a news change straight away. A change
-- that passes every check is held on its news item (held: the post, any problem update, its kind and the day it
-- stops being news), and each pulse run posts the best held changes across all goals within the daily cap:
-- milestones, setbacks and advances first, then the one closest to its window's end, at most 1 announcement a day
-- and only from 18:00 UTC. Run before deploying pulse from this change. Undo: schema-news-held-undo.sql.
alter table news_items add column if not exists held jsonb;
alter table news_items add column if not exists held_at timestamptz;
-- outcome: used | not used | held | posted | expired
create index if not exists news_items_held on news_items (held_at) where outcome = 'held';
notify pgrst, 'reload schema';
