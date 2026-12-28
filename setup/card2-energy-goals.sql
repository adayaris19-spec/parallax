-- PARALLAX: goal-specific card 2 for two energy goals (owner, Dec 28). Both showed the world's fossil-fuel share of
-- electricity (Ember, 57% and 57.4%). Each now gets its own figure from a primary source, checked on the page
-- (Dec 28) the same way as the kit: every number appears word for word on the cited page.
--
-- small-modular-reactors: IAEA, Nuclear Power Reactors in the World (Reference Data Series No. 2, 2025 edition),
--   Table 1 total row "417 ... 2617.3" and "2617.3 TWh was reported in 2024, a 2.6% increase from 2023".
--   (IEA's share figure was not used: iea.org answers 403 to automated checks.)
-- space-solar-power: NASA Office of Technology, Policy, and Strategy, Space-Based Solar Power (Jan 2024):
--   "The baseline lifecycle cost of electricity for RD1 is 0.61 $/kWh and for RD2 is 1.59 $/kWh. Launch is the
--   largest cost driver (71% of RD1 and 77% of RD2)".
-- Undo: setup/card2-energy-goals-undo.sql.
update goals set kit = jsonb_set(kit, '{briefing,why}', '{"value":"417","label":"nuclear power reactors operating worldwide at the end of 2024; together they made 2617.3 TWh that year, IAEA","source":"IAEA, Nuclear Power Reactors in the World, 2025 edition","url":"https://www-pub.iaea.org/MTCD/Publications/PDF/RDS-2-45_web.pdf"}'::jsonb)
  where slug = 'small-modular-reactors';
update goals set kit = jsonb_set(kit, '{briefing,why}', '{"value":"$0.61/kWh","label":"NASA''s 2024 baseline estimate of lifetime electricity cost for the cheaper of two space solar designs; launch is 71% of it","source":"NASA Office of Technology, Policy, and Strategy, Space-Based Solar Power (2024)","url":"https://www.nasa.gov/wp-content/uploads/2024/01/otps-sbsp-report-final-tagged-approved-1-8-24-tagged-v2.pdf"}'::jsonb)
  where slug = 'space-solar-power';
