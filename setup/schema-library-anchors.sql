-- PARALLAX library anchors (QA, Dec 29 2026). Undo: schema-library-anchors-undo.sql.
--
-- The library used each problem's plain query as an OpenAlex relevance search and linked and counted
-- everything it returned, so other senses of a word came in (sensor fusion, smart grids, SLAM...).
-- Now every goal has an anchor (words that mean the goal) and exclusions (other senses), from
-- docs/qa/library-anchors.json on branch claude/qa-library-mislinks:
--   search = <anchor> AND (<problem query>) NOT (<exclusion> OR ...)
-- used for links and counts, plus a link-time check (an anchor term in the title or abstract, no
-- exclusion phrase). A problem whose query is too generic even with the anchor can get its own
-- tighter phrase in nodes.query_strict (used in place of nodes.query in the search).
-- field_holds logs problems whose yearly count is still above 10x their goal's median after a recount,
-- for review (the site already hides them, index.html fieldOutliers).

alter table goals add column if not exists query_anchor text;
alter table goals add column if not exists query_exclude text[] not null default '{}';
alter table nodes add column if not exists query_strict text;

create table if not exists field_holds (
  goal_id bigint not null references goals(id) on delete cascade,
  node_key text not null,
  year int not null,
  n int not null,
  goal_median numeric not null,
  query text not null default '',
  reviewed boolean not null default false,
  at timestamptz not null default now(),
  primary key (goal_id, node_key, year)
);
alter table field_holds enable row level security;  -- service role only

-- Anchors and exclusions for the 32 goals (by slug; goals not listed keep the plain query).
update goals g set query_anchor = v.anchor, query_exclude = v.excl
from (values
  ('mars', '(Mars OR martian)', array['regression splines','"MARS model"']::text[]),
  ('moon-base', '(lunar OR Moon OR regolith OR Artemis OR cislunar)', '{}'::text[]),
  ('fusion', '("fusion energy" OR "fusion power" OR "fusion reactor" OR "fusion plant" OR "nuclear fusion" OR "fusion plasma" OR "burning plasma" OR tokamak OR stellarator OR "inertial confinement" OR "inertial fusion" OR "magnetic confinement" OR tritium OR ITER OR "fusion materials" OR divertor)', array['"sensor fusion"','"data fusion"','"feature fusion"','"image fusion"','"information fusion"','"multimodal fusion"','"multi-modal fusion"','"decision fusion"','"late fusion"','"early fusion"','"spinal fusion"','"fusion protein"','"gene fusion"','"cell fusion"','"membrane fusion"','"visual-inertial"']::text[]),
  ('grid-storage', '("energy storage" OR battery OR batteries OR "pumped hydro" OR "hydrogen storage" OR "flow battery" OR "power grid" OR "electricity grid")', array['"test battery"','"battery of tests"','"neuropsychological battery"']::text[]),
  ('solid-state-batteries', '("solid electrolyte" OR "solid-state battery" OR "solid-state batteries" OR "all-solid-state" OR "solid-state lithium" OR "lithium metal" OR "sulfide electrolyte" OR "oxide electrolyte")', '{}'::text[]),
  ('carbon-removal', '("direct air capture" OR "carbon dioxide removal" OR "CO2 removal" OR "negative emissions" OR "carbon capture" OR "CO2 capture" OR "CO2 storage" OR sequestration OR "enhanced weathering" OR BECCS)', '{}'::text[]),
  ('room-temperature-superconductors', '(superconductor OR superconductors OR superconductivity OR superconducting)', array['qubit','qubits']::text[]),
  ('useful-quantum-computing', '(qubit OR qubits OR "quantum computing" OR "quantum computer" OR "quantum computers" OR "quantum error correction" OR "quantum processor" OR "quantum algorithm" OR "logical qubit")', '{}'::text[]),
  ('end-alzheimers', '(Alzheimer OR "Alzheimer''s" OR dementia OR amyloid OR tau)', '{}'::text[]),
  ('cancer-blood-test', '(cancer OR tumor OR tumour OR oncology OR carcinoma OR "liquid biopsy" OR ctDNA OR cfDNA)', '{}'::text[]),
  ('slow-aging', '(aging OR ageing OR senescence OR longevity OR lifespan OR "epigenetic clock" OR geroscience OR "biological age")', array['"battery aging"','"thermal aging"','"accelerated aging"','asphalt','concrete','polymer','insulation','"transformer oil"','"physical aging"']::text[]),
  ('end-malaria', '(malaria OR Plasmodium OR Anopheles OR antimalarial)', '{}'::text[]),
  ('end-tuberculosis', '(tuberculosis OR Mycobacterium OR "TB treatment" OR "TB vaccine")', '{}'::text[]),
  ('spinal-cord-repair', '("spinal cord")', '{}'::text[]),
  ('restore-sight', '(retina OR retinal OR photoreceptor OR photoreceptors OR "visual prosthesis" OR blindness OR blind OR "optic nerve" OR "vision loss" OR "low vision" OR "visual acuity" OR ophthalmology OR ophthalmic)', '{}'::text[]),
  ('brain-computer-interfaces', '("brain-computer interface" OR "brain-computer interfaces" OR "brain-machine interface" OR BCI OR "neural decoding" OR neuroprosthesis OR neuroprosthetic OR intracortical OR "neural implant" OR electrocorticography OR ECoG OR "neural recording")', '{}'::text[]),
  ('feed-ten-billion', '(crop OR crops OR agriculture OR agricultural OR farm OR farming OR farmers OR "food security" OR fertilizer OR livestock OR "food system" OR "food systems")', '{}'::text[]),
  ('clean-water', '("drinking water" OR "water treatment" OR desalination OR "water quality" OR "safe water" OR sanitation OR "water supply" OR "water access" OR "potable water")', '{}'::text[]),
  ('clean-air', '("air pollution" OR "air quality" OR PM2.5 OR "particulate matter" OR "nitrogen dioxide" OR "air pollutants" OR "vehicle emissions")', '{}'::text[]),
  ('restore-coral-reefs', '(coral OR corals OR reef OR reefs OR Symbiodiniaceae)', '{}'::text[]),
  ('stop-pandemics', '(pandemic OR pandemics OR epidemic OR outbreak OR pathogen OR pathogens OR "infectious disease" OR virus OR viral OR zoonotic OR influenza OR spillover)', array['"computer virus"','malware']::text[]),
  ('end-superbugs', '(antibiotic OR antibiotics OR antimicrobial OR "antimicrobial resistance" OR bacterial OR bacteria OR bacteriophage OR phage)', '{}'::text[]),
  ('planetary-defense', '(asteroid OR asteroids OR "near-Earth object" OR "near-Earth objects" OR NEO OR impactor OR "planetary defense" OR "planetary defence" OR meteoroid OR comet)', '{}'::text[]),
  ('small-modular-reactors', '("small modular reactor" OR "small modular reactors" OR "nuclear reactor" OR "nuclear power" OR "nuclear fuel" OR "molten salt reactor" OR TRISO OR HALEU OR "light water reactor" OR "nuclear plant")', array['"steam methane reforming"','"steam reforming"','"sensorimotor rhythm"']::text[]),
  ('space-solar-power', '("space solar power" OR "space-based solar power" OR "solar power satellite" OR "wireless power transmission" OR "microwave power transmission" OR rectenna OR "space solar cell" OR "space solar cells" OR "power beaming")', '{}'::text[]),
  ('quantum-internet', '("quantum network" OR "quantum networks" OR "quantum internet" OR "quantum repeater" OR "quantum memory" OR entanglement OR "quantum key distribution" OR QKD OR "quantum communication")', '{}'::text[]),
  ('humanoid-robots', '(humanoid OR biped OR bipedal OR "legged robot" OR robot OR robots OR robotic)', '{}'::text[]),
  ('human-connectome', '(connectome OR connectomics OR "electron microscopy" OR "neural circuit" OR "neural circuits" OR synapse OR synapses OR synaptic OR "brain mapping" OR "whole brain" OR "whole-brain")', '{}'::text[]),
  ('reusable-rockets', '(rocket OR rockets OR "launch vehicle" OR "launch vehicles" OR booster OR reentry OR "re-entry" OR "rocket engine" OR spacecraft)', '{}'::text[]),
  ('life-beyond-earth', '(biosignature OR biosignatures OR astrobiology OR "life detection" OR exoplanet OR exoplanets OR Mars OR Enceladus OR Europa OR habitable OR habitability OR "extraterrestrial life" OR SETI OR technosignature OR technosignatures)', '{}'::text[]),
  ('clean-orbits', '("space debris" OR "orbital debris" OR "space situational awareness" OR "space surveillance" OR "debris removal" OR satellite OR satellites OR "low Earth orbit" OR "resident space object")', '{}'::text[]),
  ('earthquake-early-warning', '(earthquake OR earthquakes OR seismic OR seismology OR "ground motion")', '{}'::text[])
) v(slug, anchor, excl)
where g.slug = v.slug;

-- Check: select slug, query_anchor is not null as anchored, cardinality(query_exclude) from goals order by 1;
