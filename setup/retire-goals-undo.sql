-- PARALLAX undo setup/retire-goals.sql: puts each retired goal back exactly as it was (status, follows,
-- watchlists, push alerts), from the log in goal_retirements. The added columns and functions stay;
-- they are harmless while no goal is retired.
-- Newest first: each retirement logged the alert lists as they were after the one before it.
select parallax_unretire_goal('end-depression');
select parallax_unretire_goal('cure-type-1-diabetes');
select parallax_unretire_goal('lab-grown-organs');
select parallax_unretire_goal('cure-hiv');
select parallax_unretire_goal('cheap-desalination');
notify pgrst, 'reload schema';
