-- PARALLAX pulse: keep each batch's outcome (Dec 27). Before, every collected batch was marked "done" and its
-- answer dropped, so a goal with no posts (Mars, since Nov 25) couldn't show whether the model found
-- nothing, its answer was unreadable, or its changes were filtered out. result = {slug, new_records,
-- posts, returned, stop} or {note: "..."}.
alter table pulse_jobs add column if not exists result jsonb;
notify pgrst, 'reload schema';
