-- PARALLAX watches: a device can watch single problems and single promises, not only whole goals.
-- Items: "n:<goal_id>/<node_key>" (a problem) and "pr:<promise_id>" (a promise's verdict).
-- Written and read only by the push function (service role), like the goals column.
alter table push_subscriptions add column if not exists watches text[] not null default '{}';
create index if not exists push_subscriptions_watches on push_subscriptions using gin (watches);
notify pgrst, 'reload schema';
