-- PARALLAX one-off (Dec 29, QA round 3): news_items 78 and 79 are the same NASA story ("SpaceX Super Heavy Booster
-- Heads to Launch Pad") kept for two goals: 78 for moon-base (read, not used) and 79 for reusable-rockets (unread).
-- They aren't duplicates within a goal (news_items already has unique (url, goal_id)), and from this change pulse
-- posts a news link only once across all goals. Nothing to merge; this only records the check. Backup and no-op:
create table if not exists qa_backup.news_items_20261229 as select * from news_items where id in (78, 79);
select id, goal_id, url, sent_at, outcome from news_items where url in (select url from news_items group by url having count(*) > 1) order by url, id;
