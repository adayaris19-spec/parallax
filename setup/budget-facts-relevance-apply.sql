-- PARALLAX one-off (Dec 29): remove budget_facts rows judged not about their goal (budget_fact_reviews.keep = false).
-- Run only after the reviews are checked. Rows on retired goals and rows not reviewed are left alone.
-- Backup first; to undo: insert into budget_facts select * from qa_backup.budget_facts_20261229c where id in
--   (select id from budget_fact_reviews where keep = false) on conflict (id) do nothing;
create table if not exists qa_backup.budget_facts_20261229c as select * from budget_facts;
delete from budget_facts where id in (select id from budget_fact_reviews where keep = false);
