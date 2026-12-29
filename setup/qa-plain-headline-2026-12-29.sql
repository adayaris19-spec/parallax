-- QA 2026-12-29: posts.plain_headline drift from posts.headline (lost qualifier, unit or number).
-- Run by the Manager. Backup first; undo is in qa-plain-headline-2026-12-29-undo.sql.
begin;
create table if not exists qa_backup.posts_plain_headline_20261229 as
  select id, plain_headline from posts where id in (7,13,71,104,143,219,249,296,306,330);
update posts p set plain_headline = v.t from (values
  (7,   'Lunar nights last about 354 hours, and batteries struggle in the cold'),
  (13,  'A cryogenic fuel transfer demo expected by 2017 was cancelled in 2014'),
  (71,  'Models estimate Zanzibar residents likely brought in more malaria than visitors did'),
  (104, 'Utah brain implants kept usable recordings for about 622 days on average'),
  (143, 'Controlled blood-stage malaria infection model set up in 12 Tanzanian men'),
  (219, 'Recovering lithium from LFP battery waste takes 62.2 kWh per kg of lithium carbonate'),
  (249, 'Simulations suggest large stellarators could produce runaway electrons'),
  (296, 'Mostly outdoor-biting Anopheles coustani confirmed carrying malaria parasites in Ethiopia'),
  (306, 'Disordered lithium framework electrolyte reported stable from 0 to 5.1 volts'),
  (330, 'Reloaded ytterbium–rubidium atom array keeps ytterbium coherent about 15.7 seconds')
) as v(id, t) where p.id = v.id;
select id, plain_headline from posts where id in (7,13,71,104,143,219,249,296,306,330) order by id;
commit;
