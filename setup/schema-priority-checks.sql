-- PARALLAX priority checks (owner, Dec 27): goals in the owner's priority areas (space, frontier science,
-- future tech, energy and climate) are checked for new research on a fixed interval even without
-- visitors (pulse: PRIORITY_EVERY_HOURS, default 20 = daily). Other goals stay weekly until people visit.
-- `area` is the same column the new-goal priority change uses (schema-goal-priority.sql); safe to run
-- either first. Existing goals are tagged by hand here; new goals get their area from map-goal.
alter table goals add column if not exists area text; -- space | frontier_science | future_tech | energy_climate | health | other
grant select (area) on goals to anon, authenticated;
update goals set area = v.area from (values
  ('mars','space'), ('moon-base','space'),
  ('room-temperature-superconductors','frontier_science'), ('useful-quantum-computing','frontier_science'),
  ('brain-computer-interfaces','future_tech'),
  ('fusion','energy_climate'), ('grid-storage','energy_climate'), ('solid-state-batteries','energy_climate'),
  ('carbon-removal','energy_climate'), ('clean-air','energy_climate'), ('restore-coral-reefs','energy_climate'),
  ('clean-water','energy_climate'), ('cheap-desalination','energy_climate'), ('feed-ten-billion','energy_climate'),
  ('end-alzheimers','health'), ('cancer-blood-test','health'), ('slow-aging','health'), ('end-malaria','health'),
  ('end-tuberculosis','health'), ('cure-hiv','health'), ('lab-grown-organs','health'), ('spinal-cord-repair','health'),
  ('restore-sight','health'), ('end-depression','health'), ('cure-type-1-diabetes','health'),
  ('stop-pandemics','health'), ('end-superbugs','health')
) v(slug, area) where goals.slug = v.slug and goals.area is null;
notify pgrst, 'reload schema';
