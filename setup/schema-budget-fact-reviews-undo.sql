-- Undo setup/schema-budget-fact-reviews.sql (budget_facts itself is untouched by it).
drop table if exists budget_fact_reviews;
notify pgrst, 'reload schema';
