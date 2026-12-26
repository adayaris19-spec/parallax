-- PARALLAX goal briefing: the five cards at the top of each goal page (docs/briefing/README.md).
-- goals.briefing = {dream, why: {value, label, source, url}, photos: {dream, blocker, at}}.
-- The curated facts come from setup/goal-briefing.json (re-run this file after editing it); the photos
-- are written by the media function. Everything else on the cards is Parallax's live data.
alter table goals add column if not exists briefing jsonb;
grant select (briefing) on goals to anon, authenticated;
update goals g set briefing = coalesce(g.briefing, '{}'::jsonb) || v.b
from (values
  ('moon-base', '{"dream": "People living and working on the Moon all year round.", "why": {"value": "1972", "label": "the last time anyone walked on the Moon", "source": "NASA, Apollo 17 mission (December 1972)", "url": "https://www.nasa.gov/mission/apollo-17/"}}'::jsonb),
  ('restore-coral-reefs', '{"dream": "Reefs that grow back faster than heat and storms can kill them.", "why": {"value": "84%", "label": "of the world''s reef area hit by bleaching-level heat since 2023", "source": "NOAA Coral Reef Watch, 2025", "url": "https://coralreefwatch.noaa.gov/"}}'::jsonb),
  ('fusion', '{"dream": "Steady, low-carbon power from the reaction that lights the Sun.", "why": {"value": "~80%", "label": "of the world''s energy still comes from fossil fuels", "source": "IEA, World Energy Outlook 2024", "url": "https://www.iea.org/reports/world-energy-outlook-2024"}}'::jsonb)
) as v(slug, b) where g.slug = v.slug;
notify pgrst, 'reload schema';
