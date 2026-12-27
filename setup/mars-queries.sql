-- PARALLAX: sharper search queries for Mars (proposal, Dec 27). Mars had no posts since Nov 25 because its
-- leaf searches leaned on the word "Mars" and returned general Mars reviews and self-published concept
-- papers; the model rightly posted nothing. These leaves now search the technology itself, so real
-- engineering papers that don't say "Mars" in the abstract are found. Tested on OpenAlex (Dec 27).
-- Undo: the old queries are in the comments.
update nodes n set query = v.q from (values
  ('b1.1', 'supersonic retropropulsion entry descent landing large payload'),        -- was: Mars entry descent landing heavy payload
  ('b1.2', 'reusable launch vehicle booster reuse launch cost'),                     -- was: reusable launch vehicle cost reduction Mars
  ('b2.1', 'space radiation shielding galactic cosmic rays dose materials'),         -- was: galactic cosmic ray shielding Mars transit
  ('b3.1', 'bioregenerative closed loop life support water recovery oxygen'),        -- was: closed loop life support water oxygen recycling
  ('b3.2', 'regolith sintering additive construction radiation shielding habitat'),  -- was: Martian regolith construction habitat shielding
  ('b4.1', 'solid oxide electrolysis carbon dioxide oxygen production MOXIE'),        -- was: in situ oxygen production Mars atmosphere scale
  ('b4.2', 'subsurface water ice extraction regolith mining purification'),         -- was: Mars subsurface water ice extraction
  ('b4.3', 'Sabatier reactor carbon dioxide methanation rocket propellant'),         -- was: Sabatier methane propellant production Mars
  ('b5.1', 'dust storm solar array power degradation surface power system')          -- was: Mars surface power dust storm
) v(key, q)
where n.goal_id = (select id from goals where slug = 'mars') and n.key = v.key;
