-- PARALLAX research counts (Dec 29): node_field_years.n now counts journal articles and reviews only, never Zenodo
-- (setup/functions/library). Preprints can be counted apart, in their own column, with the PREPRINT_COUNTS=1 secret
-- (one more OpenAlex request per problem). Only needed if that is turned on. Undo: drop the column.
alter table node_field_years add column if not exists preprints integer;
notify pgrst, 'reload schema';
