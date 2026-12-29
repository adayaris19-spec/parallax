-- PARALLAX Make your call: every question has a stored source and resolution rule (Manager and QA, Dec 29).
-- Additive only: two new columns on prediction_questions, then a one-off backfill of the open questions.
-- The plus function writes both columns for every new question; the widget shows only questions that have both.
-- Undo: alter table prediction_questions drop column if exists source_url, drop column if exists resolution_rule;
alter table prediction_questions add column if not exists source_url text;       -- the page the question rests on
alter table prediction_questions add column if not exists resolution_rule text;  -- how and from what it resolves

-- Backfill. The rules are word for word what the plus function writes (and what the resolve function does).
-- Trials: the ClinicalTrials.gov study page.
update prediction_questions set
  source_url = 'https://clinicaltrials.gov/study/' || substr(key, 7),
  resolution_rule = 'Resolves after the trial''s primary completion month, from ClinicalTrials.gov. Results posted with a p-value under 0.05 for the main outcome: yes. All at or above 0.05, or stopped early (unless it stopped because it worked): no. Withdrawn before it started: void.'
where kind = 'trial' and key like 'trial:NCT%' and (source_url is null or resolution_rule is null);
-- Promises: the source the promise is quoted from.
update prediction_questions q set
  source_url = p.source->>'url',
  resolution_rule = 'Resolves after ' || p.due_year || ' from Parallax''s promise check, which cites its sources: kept is yes; partly kept or broken is no; unclear stays open.'
from promises p
where q.kind = 'promise' and q.key = 'promise:' || p.id and coalesce(p.source->>'url', '') <> '' and (q.source_url is null or q.resolution_rule is null);

-- Launch check (must return 0): open questions on live goals that would be shown without a source or a rule.
-- select count(*) from prediction_questions q join goals g on g.id = q.goal_id
--   where g.retired_at is null and g.status = 'ready' and q.checked_at is null and (q.source_url is null or q.resolution_rule is null);
notify pgrst, 'reload schema';
