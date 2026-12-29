-- Library mislinks (QA, Dec 29): paper links whose title uses another sense of the goal's word ("sensor
-- fusion", "data fusion", "fusion protein", "steam methane reforming" for SMR...) and names nothing of the goal.
-- Precise, not complete: links with no goal word at all are left for the anchored re-link (see
-- docs/qa/library-mislinks.md). Lists: docs/qa/library-anchors.json. Undo: qa-library-mislinks-2026-12-29-undo.sql.
begin;
create schema if not exists qa_backup;
revoke all on schema qa_backup from public, anon, authenticated;
create table qa_backup.mislinks_20261229 as
select np.* from public.node_papers np join (
  select np.goal_id, np.node_key, np.paper_id from public.node_papers np join public.goals g on g.id=np.goal_id and g.slug='mars' join public.papers p on p.id=np.paper_id
   where p.title ~* '\mregression splines\M|\mMARS model\M' and p.title !~* '\mMars\M|\mmartian\M' union all
  select np.goal_id, np.node_key, np.paper_id from public.node_papers np join public.goals g on g.id=np.goal_id and g.slug='fusion' join public.papers p on p.id=np.paper_id
   where p.title ~* '\msensor fusion\M|\mdata fusion\M|\mfeature fusion\M|\mimage fusion\M|\minformation fusion\M|\mmultimodal fusion\M|\mmulti-modal fusion\M|\mdecision fusion\M|\mlate fusion\M|\mearly fusion\M|\mspinal fusion\M|\mfusion protein\M|\mgene fusion\M|\mcell fusion\M|\mmembrane fusion\M|\mvisual-inertial\M' and p.title !~* '\mfusion energy\M|\mfusion power\M|\mfusion reactor\M|\mfusion plant\M|\mnuclear fusion\M|\mfusion plasma\M|\mburning plasma\M|\mtokamak\M|\mstellarator\M|\minertial confinement\M|\minertial fusion\M|\mmagnetic confinement\M|\mtritium\M|\mITER\M|\mfusion materials\M|\mdivertor\M' union all
  select np.goal_id, np.node_key, np.paper_id from public.node_papers np join public.goals g on g.id=np.goal_id and g.slug='grid-storage' join public.papers p on p.id=np.paper_id
   where p.title ~* '\mtest battery\M|\mbattery of tests\M|\mneuropsychological battery\M' and p.title !~* '\menergy storage\M|\mbattery\M|\mbatteries\M|\mpumped hydro\M|\mhydrogen storage\M|\mflow battery\M|\mpower grid\M|\melectricity grid\M' union all
  select np.goal_id, np.node_key, np.paper_id from public.node_papers np join public.goals g on g.id=np.goal_id and g.slug='room-temperature-superconductors' join public.papers p on p.id=np.paper_id
   where p.title ~* '\mqubit\M|\mqubits\M' and p.title !~* '\msuperconductor\M|\msuperconductors\M|\msuperconductivity\M|\msuperconducting\M' union all
  select np.goal_id, np.node_key, np.paper_id from public.node_papers np join public.goals g on g.id=np.goal_id and g.slug='slow-aging' join public.papers p on p.id=np.paper_id
   where p.title ~* '\mbattery aging\M|\mthermal aging\M|\maccelerated aging\M|\masphalt\M|\mconcrete\M|\mpolymer\M|\minsulation\M|\mtransformer oil\M|\mphysical aging\M' and p.title !~* '\maging\M|\mageing\M|\msenescence\M|\mlongevity\M|\mlifespan\M|\mepigenetic clock\M|\mgeroscience\M|\mbiological age\M' union all
  select np.goal_id, np.node_key, np.paper_id from public.node_papers np join public.goals g on g.id=np.goal_id and g.slug='stop-pandemics' join public.papers p on p.id=np.paper_id
   where p.title ~* '\mcomputer virus\M|\mmalware\M' and p.title !~* '\mpandemic\M|\mpandemics\M|\mepidemic\M|\moutbreak\M|\mpathogen\M|\mpathogens\M|\minfectious disease\M|\mvirus\M|\mviral\M|\mzoonotic\M|\minfluenza\M|\mspillover\M' union all
  select np.goal_id, np.node_key, np.paper_id from public.node_papers np join public.goals g on g.id=np.goal_id and g.slug='small-modular-reactors' join public.papers p on p.id=np.paper_id
   where p.title ~* '\msteam methane reforming\M|\msteam reforming\M|\msensorimotor rhythm\M' and p.title !~* '\msmall modular reactor\M|\msmall modular reactors\M|\mnuclear reactor\M|\mnuclear power\M|\mnuclear fuel\M|\mmolten salt reactor\M|\mTRISO\M|\mHALEU\M|\mlight water reactor\M|\mnuclear plant\M'
) bad using (goal_id, node_key, paper_id);
delete from public.node_papers np using qa_backup.mislinks_20261229 b
  where np.goal_id = b.goal_id and np.node_key = b.node_key and np.paper_id = b.paper_id;
commit;
-- Expected on Dec 29: 96 links (fusion 89, small-modular-reactors 6, room-temperature-superconductors 1).
