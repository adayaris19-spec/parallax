-- PARALLAX library recent pass (Manager, Jan 2 2027). Needed only before the first {"recent": true, "write": true} call;
-- a dry run (the default) doesn't read or write this column.
--
-- goals.recent_at: when the library's daily recent pass (setup/functions/library, POST {"recent": true}) last
-- added this goal's papers from the last 10 days. The pass skips goals done in the last 20 hours. Nothing else
-- reads it. Undo: alter table goals drop column if exists recent_at;
alter table goals add column if not exists recent_at timestamptz;
