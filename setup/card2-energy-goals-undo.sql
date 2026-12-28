-- PARALLAX: undo setup/card2-energy-goals.sql (puts back the Ember fossil-share cards of Dec 27).
update goals set kit = jsonb_set(kit, '{briefing,why}', '{"url":"https://ember-energy.org/countries-and-regions/world/","label":"share of world electricity made from fossil fuels in 2025, Ember data","value":"57%","source":"Ember, World"}'::jsonb)
  where slug = 'small-modular-reactors';
update goals set kit = jsonb_set(kit, '{briefing,why}', '{"url":"https://ember-energy.org/latest-insights/global-electricity-review-2026/electricity-demand-and-supply-trends/","label":"share of world electricity made from fossil fuels in 2025, Ember data","value":"57.4%","source":"Ember, Global Electricity Review 2026: Electricity demand and supply trends"}'::jsonb)
  where slug = 'space-solar-power';
