-- Orange Microbiology Intelligence System
-- Phase 1: Specimen Master layer
-- Schema version: 0.1.0
--
-- Governance model for every scientific table in this system:
--   source_ref    : where the row's content comes from (guideline family, lab SOP, or NEEDS_DECISION)
--   rule_version  : version string of the row, set by the scientific officer on approval
--   review_date   : date the scientific officer reviewed/approved the row (ISO date, empty = not yet reviewed)
--   reviewed_by   : who approved it (empty = not yet reviewed)
--   needs_decision: 1 when the row is lab-dependent or sources disagree and Hussein must decide
--
-- No standard edition numbers are stored here. source_ref names the guideline FAMILY only
-- (for example CLSI-M40, CLSI-M47, ASM-CMPH). The exact edition is entered by the
-- scientific officer in guideline_source once verified.

PRAGMA foreign_keys = ON;

-- ---------------------------------------------------------------
-- 0. Guideline source registry (edition numbers live here, unverified by default)
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS guideline_source (
    source_ref        TEXT PRIMARY KEY,          -- e.g. CLSI-M40
    title             TEXT NOT NULL,
    publisher         TEXT,
    edition           TEXT DEFAULT '',           -- left empty on purpose: to be verified
    edition_verified  INTEGER NOT NULL DEFAULT 0 CHECK (edition_verified IN (0,1)),
    scope             TEXT,                      -- what this source is used for in the system
    adopted_by_lab    INTEGER NOT NULL DEFAULT 0 CHECK (adopted_by_lab IN (0,1)),
    -- The date the edition stops being current, where the publisher states one.
    -- An expired source blocks release (release_rule REL-004); it is not a warning.
    valid_until       TEXT NOT NULL DEFAULT '',
    review_date       TEXT DEFAULT '',
    reviewed_by       TEXT DEFAULT '',
    notes             TEXT DEFAULT ''
);

-- ---------------------------------------------------------------
-- 1. Anatomical source master
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS specimen_source_master (
    source_id         TEXT PRIMARY KEY,
    source_name_en    TEXT NOT NULL,
    source_name_ar    TEXT NOT NULL,
    body_system       TEXT NOT NULL,
    site_sterility    TEXT NOT NULL CHECK (site_sterility IN ('sterile','non_sterile','variable')),
    normal_flora      TEXT NOT NULL CHECK (normal_flora IN ('none','sparse','moderate','heavy')),
    flora_notes       TEXT DEFAULT '',
    source_ref        TEXT DEFAULT '',
    rule_version      TEXT DEFAULT '',
    review_date       TEXT DEFAULT '',
    reviewed_by       TEXT DEFAULT '',
    needs_decision    INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1)),
    FOREIGN KEY (source_ref) REFERENCES guideline_source(source_ref)
);

-- ---------------------------------------------------------------
-- 2. Collection methods
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS collection_methods (
    method_id         TEXT PRIMARY KEY,
    method_name_en    TEXT NOT NULL,
    method_name_ar    TEXT NOT NULL,
    method_class      TEXT NOT NULL CHECK (method_class IN ('swab','aspirate','biopsy','voided','catheterised','lavage','venepuncture','device','scraping','expressed','environmental')),
    invasiveness      TEXT NOT NULL CHECK (invasiveness IN ('non_invasive','minimally_invasive','invasive','surgical')),
    performed_by      TEXT NOT NULL,
    aseptic_required  INTEGER NOT NULL DEFAULT 1 CHECK (aseptic_required IN (0,1)),
    skin_prep         TEXT DEFAULT '',
    description       TEXT NOT NULL,
    common_errors     TEXT DEFAULT '',
    quality_impact    TEXT DEFAULT '',            -- how a wrong technique changes interpretation
    source_ref        TEXT DEFAULT '',
    rule_version      TEXT DEFAULT '',
    review_date       TEXT DEFAULT '',
    reviewed_by       TEXT DEFAULT '',
    needs_decision    INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1)),
    FOREIGN KEY (source_ref) REFERENCES guideline_source(source_ref)
);

-- ---------------------------------------------------------------
-- 3. Specimen master
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS specimen_master (
    specimen_id           TEXT PRIMARY KEY,
    specimen_code         TEXT NOT NULL UNIQUE,
    name_en               TEXT NOT NULL,
    name_ar               TEXT NOT NULL,
    specimen_group        TEXT NOT NULL,
    source_id             TEXT NOT NULL,
    site_sterility        TEXT NOT NULL CHECK (site_sterility IN ('sterile','non_sterile','variable')),
    normal_flora          TEXT NOT NULL CHECK (normal_flora IN ('none','sparse','moderate','heavy')),
    container             TEXT NOT NULL,
    transport_medium      TEXT DEFAULT '',
    min_volume            TEXT DEFAULT '',
    optimal_volume        TEXT DEFAULT '',
    max_transport_rt_min  INTEGER,               -- minutes at room temperature, NULL = not defined yet
    max_transport_cold_min INTEGER,              -- minutes at 2-8 C, NULL = refrigeration not allowed/not defined
    transport_time_note   TEXT DEFAULT '',    -- original text where the limit is not a plain number (immediate / no limit)
    transport_temp        TEXT NOT NULL,
    refrigeration         TEXT NOT NULL CHECK (refrigeration IN ('allowed','not_allowed','conditional')),
    anaerobic_suitable    INTEGER NOT NULL DEFAULT 0 CHECK (anaerobic_suitable IN (0,1)),
    afb_suitable          INTEGER NOT NULL DEFAULT 0 CHECK (afb_suitable IN (0,1)),
    fungal_suitable       INTEGER NOT NULL DEFAULT 0 CHECK (fungal_suitable IN (0,1)),
    stat_priority         TEXT NOT NULL CHECK (stat_priority IN ('routine','urgent','critical')),
    special_handling      TEXT DEFAULT '',
    clinical_notes        TEXT DEFAULT '',
    source_ref            TEXT DEFAULT '',
    rule_version          TEXT DEFAULT '',
    review_date           TEXT DEFAULT '',
    reviewed_by           TEXT DEFAULT '',
    needs_decision        INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1)),
    FOREIGN KEY (source_id)  REFERENCES specimen_source_master(source_id),
    FOREIGN KEY (source_ref) REFERENCES guideline_source(source_ref)
);

-- ---------------------------------------------------------------
-- 4. Specimen <-> collection method link (many to many)
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS specimen_collection_method (
    specimen_id       TEXT NOT NULL,
    method_id         TEXT NOT NULL,
    is_default        INTEGER NOT NULL DEFAULT 0 CHECK (is_default IN (0,1)),
    acceptability     TEXT NOT NULL CHECK (acceptability IN ('preferred','acceptable','discouraged','unacceptable')),
    notes             TEXT DEFAULT '',
    source_ref        TEXT DEFAULT '',
    rule_version      TEXT DEFAULT '',
    review_date       TEXT DEFAULT '',
    reviewed_by       TEXT DEFAULT '',
    needs_decision    INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1)),
    PRIMARY KEY (specimen_id, method_id),
    FOREIGN KEY (specimen_id) REFERENCES specimen_master(specimen_id),
    FOREIGN KEY (method_id)   REFERENCES collection_methods(method_id)
);

-- ---------------------------------------------------------------
-- 5. Acceptance rules
-- ---------------------------------------------------------------
-- scope_type/scope_value let one rule apply to ALL specimens, a whole group, or one specimen.
CREATE TABLE IF NOT EXISTS acceptance_rules (
    rule_id             TEXT PRIMARY KEY,
    scope_type          TEXT NOT NULL CHECK (scope_type IN ('all','group','specimen')),
    scope_value         TEXT NOT NULL DEFAULT '*',
    rule_category       TEXT NOT NULL,           -- identification, container, volume, transport, quality, clinical, safety
    condition_en        TEXT NOT NULL,           -- the condition the system evaluates
    decision            TEXT NOT NULL CHECK (decision IN ('accept','conditional','reject')),
    reason_en           TEXT NOT NULL,           -- reason text recorded on the culture record
    reason_ar           TEXT NOT NULL,
    action_en           TEXT NOT NULL,           -- what the lab does next
    recollect_required  INTEGER NOT NULL DEFAULT 0 CHECK (recollect_required IN (0,1)),
    contact_requester   INTEGER NOT NULL DEFAULT 0 CHECK (contact_requester IN (0,1)),
    override_allowed    TEXT NOT NULL CHECK (override_allowed IN ('no','scientific_officer','documented_clinical_justification')),
    report_comment_en   TEXT DEFAULT '',         -- comment that must appear on the final report if processed
    severity            TEXT NOT NULL CHECK (severity IN ('info','warning','blocking')),
    source_ref          TEXT DEFAULT '',
    rule_version        TEXT DEFAULT '',
    review_date         TEXT DEFAULT '',
    reviewed_by         TEXT DEFAULT '',
    needs_decision      INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1)),
    FOREIGN KEY (source_ref) REFERENCES guideline_source(source_ref)
);

-- ---------------------------------------------------------------
-- 6. Audit trail (every change to a scientific row is recorded)
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS rule_audit (
    audit_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    table_name        TEXT NOT NULL,
    row_key           TEXT NOT NULL,
    change_type       TEXT NOT NULL CHECK (change_type IN ('insert','update','delete','approve','revoke','retire')),
    changed_by        TEXT NOT NULL,
    changed_at        TEXT NOT NULL,
    old_value         TEXT DEFAULT '',
    new_value         TEXT DEFAULT '',
    justification     TEXT DEFAULT ''
);

CREATE INDEX IF NOT EXISTS ix_specimen_group   ON specimen_master(specimen_group);
CREATE INDEX IF NOT EXISTS ix_specimen_source  ON specimen_master(source_id);
CREATE INDEX IF NOT EXISTS ix_specimen_pending ON specimen_master(needs_decision);
CREATE INDEX IF NOT EXISTS ix_rules_scope      ON acceptance_rules(scope_type, scope_value);
CREATE INDEX IF NOT EXISTS ix_rules_severity   ON acceptance_rules(severity);

-- ---------------------------------------------------------------
-- Views used by the intake screen
-- ---------------------------------------------------------------
CREATE VIEW IF NOT EXISTS v_specimen_full AS
SELECT s.specimen_id, s.specimen_code, s.name_en, s.name_ar, s.specimen_group,
       src.source_name_en, src.source_name_ar, src.body_system,
       s.site_sterility, s.normal_flora, s.container, s.transport_medium,
       s.min_volume, s.optimal_volume, s.max_transport_rt_min, s.max_transport_cold_min,
       s.transport_temp, s.refrigeration, s.anaerobic_suitable, s.afb_suitable,
       s.fungal_suitable, s.stat_priority, s.special_handling, s.clinical_notes,
       s.source_ref, s.rule_version, s.review_date, s.reviewed_by, s.needs_decision
FROM specimen_master s
JOIN specimen_source_master src ON src.source_id = s.source_id;

CREATE VIEW IF NOT EXISTS v_pending_scientific_review AS
SELECT 'specimen_master' AS table_name, specimen_id AS row_key, name_en AS label, source_ref, needs_decision
FROM specimen_master WHERE review_date = '' OR needs_decision = 1
UNION ALL
SELECT 'specimen_source_master', source_id, source_name_en, source_ref, needs_decision
FROM specimen_source_master WHERE review_date = '' OR needs_decision = 1
UNION ALL
SELECT 'collection_methods', method_id, method_name_en, source_ref, needs_decision
FROM collection_methods WHERE review_date = '' OR needs_decision = 1
UNION ALL
SELECT 'acceptance_rules', rule_id, condition_en, source_ref, needs_decision
FROM acceptance_rules WHERE review_date = '' OR needs_decision = 1
UNION ALL
-- Keyed on a pair of columns, which is why it was outside the review system
-- until the December review. The key names both halves.
SELECT 'specimen_collection_method', specimen_id || '+' || method_id,
       acceptability, source_ref, needs_decision
FROM specimen_collection_method WHERE review_date = '' OR needs_decision = 1;

-- ===============================================================
-- Phase 2: Culture Workflow Engine
-- Schema version: 0.2.0
--
-- Same governance model as phase 1: every scientific row carries
-- source_ref, rule_version, review_date, reviewed_by, needs_decision.
-- No quantitative threshold and no standard edition is asserted here.
-- ===============================================================

-- ---------------------------------------------------------------
-- 7. Culture media master
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS culture_media_master (
    media_id          TEXT PRIMARY KEY,
    media_code        TEXT NOT NULL UNIQUE,
    name_en           TEXT NOT NULL,
    name_ar           TEXT NOT NULL,
    media_class       TEXT NOT NULL CHECK (media_class IN
                        ('nonselective','enriched','selective','differential','selective_differential',
                         'chromogenic','broth','fungal','mycobacterial','specialised')),
    physical_form     TEXT NOT NULL CHECK (physical_form IN ('plate','slope','broth','biphasic','bottle','plate_contact')),
    selects_for       TEXT NOT NULL,              -- what the medium is meant to recover
    inhibits          TEXT DEFAULT '',            -- what it suppresses, and therefore what it will miss
    differential_basis TEXT DEFAULT '',           -- how colonies are told apart on it
    atmosphere        TEXT NOT NULL CHECK (atmosphere IN ('air','co2','anaerobic','microaerophilic','any')),
    temp_c            TEXT NOT NULL,              -- working temperature as text (range allowed)
    storage           TEXT DEFAULT '',
    shelf_life        TEXT DEFAULT '',            -- manufacturer dependent: empty where not verified
    qc_organism_growth    TEXT DEFAULT '',        -- strain that must grow / give the expected reaction
    qc_organism_inhibited TEXT DEFAULT '',        -- strain that must be inhibited on a selective medium
    qc_expected_reaction  TEXT DEFAULT '',
    qc_frequency      TEXT DEFAULT '',
    biosafety_note    TEXT DEFAULT '',
    lab_available     TEXT NOT NULL DEFAULT 'unknown' CHECK (lab_available IN ('yes','no','unknown')),
    notes             TEXT DEFAULT '',
    source_ref        TEXT DEFAULT '',
    rule_version      TEXT DEFAULT '',
    review_date       TEXT DEFAULT '',
    reviewed_by       TEXT DEFAULT '',
    needs_decision    INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1)),
    FOREIGN KEY (source_ref) REFERENCES guideline_source(source_ref)
);

-- ---------------------------------------------------------------
-- 8. Incubation protocols
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS incubation_protocol (
    protocol_id       TEXT PRIMARY KEY,
    name_en           TEXT NOT NULL,
    name_ar           TEXT NOT NULL,
    atmosphere        TEXT NOT NULL CHECK (atmosphere IN ('air','co2','anaerobic','microaerophilic')),
    temp_c            TEXT NOT NULL,
    humidity          TEXT DEFAULT '',
    min_duration_h    INTEGER,                    -- NULL = not defined yet, never a guessed number
    max_duration_h    INTEGER,
    first_read_h      INTEGER,
    read_schedule     TEXT NOT NULL,              -- when the plate is read, in words
    extension_rule    TEXT DEFAULT '',            -- when incubation is prolonged and why
    extended_max_h    INTEGER,
    discard_rule      TEXT DEFAULT '',            -- when a negative may be reported and the plate discarded
    notes             TEXT DEFAULT '',
    source_ref        TEXT DEFAULT '',
    rule_version      TEXT DEFAULT '',
    review_date       TEXT DEFAULT '',
    reviewed_by       TEXT DEFAULT '',
    needs_decision    INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1)),
    FOREIGN KEY (source_ref) REFERENCES guideline_source(source_ref)
);

-- ---------------------------------------------------------------
-- 9. Patient factors (deliberately not part of the specimen definition)
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS patient_factor (
    factor_id         TEXT PRIMARY KEY,
    factor_type       TEXT NOT NULL CHECK (factor_type IN
                        ('age_band','pregnancy','immune_status','comorbidity','device','exposure','care_setting',
                         'organ_function','allergy','severity')),
                      -- organ_function, allergy and severity were added in phase 4: therapeutic
                      -- appropriateness cannot be modelled without renal and hepatic function,
                      -- beta-lactam allergy and the severity of the infection.
    name_en           TEXT NOT NULL,
    name_ar           TEXT NOT NULL,
    definition_en     TEXT NOT NULL,              -- how the factor is decided, so it is not a feeling
    culture_effect_en TEXT NOT NULL,              -- what it changes in the culture plan
    reporting_effect_en TEXT DEFAULT '',          -- what it changes in interpretation or reporting
    mutually_exclusive_group TEXT DEFAULT '',     -- only one factor of a group can apply at a time
    source_ref        TEXT DEFAULT '',
    rule_version      TEXT DEFAULT '',
    review_date       TEXT DEFAULT '',
    reviewed_by       TEXT DEFAULT '',
    needs_decision    INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1)),
    FOREIGN KEY (source_ref) REFERENCES guideline_source(source_ref)
);

-- ---------------------------------------------------------------
-- 10. Culture plan (the join phase 2 exists for)
-- ---------------------------------------------------------------
-- Scoped three ways. 'group' covers a whole specimen group, 'specimen' one row,
-- and 'flag' covers every specimen whose capability flag is set
-- (anaerobic_suitable, afb_suitable, fungal_suitable). The flag scope exists so an
-- anaerobic, mycobacterial or fungal panel can never be attached to a specimen the
-- specimen layer says does not support that workflow: it is safe by construction.
-- Evaluation order is flag then group then specimen, most specific wins.
-- method_scope and factor_scope are '*' when the plan does not depend on them.
CREATE TABLE IF NOT EXISTS culture_plan (
    plan_id           TEXT PRIMARY KEY,
    scope_type        TEXT NOT NULL CHECK (scope_type IN ('group','specimen','flag')),
    scope_value       TEXT NOT NULL,             -- group name, specimen_id, or a specimen capability flag
    method_scope      TEXT NOT NULL DEFAULT '*',
    factor_scope      TEXT NOT NULL DEFAULT '*',
    workflow          TEXT NOT NULL CHECK (workflow IN
                        ('bacterial_routine','quantitative','anaerobic','fungal','mycobacterial',
                         'screening','sterility','special')),
    plan_action       TEXT NOT NULL DEFAULT 'set_up' CHECK (plan_action IN ('set_up','add_media','suppress','replace','process_only')),
    indication_en     TEXT NOT NULL,              -- when this plan applies
    direct_examination TEXT DEFAULT '',           -- Gram, KOH, wet mount, AFB smear
    processing_en     TEXT DEFAULT '',            -- grinding, concentration, lysis, sonication
    bench_priority    TEXT NOT NULL DEFAULT 'routine' CHECK (bench_priority IN ('routine','urgent','critical')),
    notes             TEXT DEFAULT '',
    source_ref        TEXT DEFAULT '',
    rule_version      TEXT DEFAULT '',
    review_date       TEXT DEFAULT '',
    reviewed_by       TEXT DEFAULT '',
    needs_decision    INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1)),
    FOREIGN KEY (source_ref) REFERENCES guideline_source(source_ref)
    -- factor_scope is '*' or a patient_factor id. It is not a foreign key because
    -- '*' is a legitimate value; the loader and the test suite check it instead.
);

-- ---------------------------------------------------------------
-- 11. Culture plan media (one plan, several media, each with its own protocol)
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS culture_plan_media (
    plan_id           TEXT NOT NULL,
    media_id          TEXT NOT NULL,
    media_role        TEXT NOT NULL CHECK (media_role IN ('primary','selective','enrichment','backup','confirmatory')),
    inoculation_method TEXT NOT NULL,
    plate_count       INTEGER NOT NULL DEFAULT 1,
    protocol_id       TEXT NOT NULL,
    mandatory         INTEGER NOT NULL DEFAULT 1 CHECK (mandatory IN (0,1)),
    notes             TEXT DEFAULT '',
    source_ref        TEXT DEFAULT '',
    rule_version      TEXT DEFAULT '',
    review_date       TEXT DEFAULT '',
    reviewed_by       TEXT DEFAULT '',
    needs_decision    INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1)),
    PRIMARY KEY (plan_id, media_id, media_role),
    FOREIGN KEY (plan_id)     REFERENCES culture_plan(plan_id),
    FOREIGN KEY (media_id)    REFERENCES culture_media_master(media_id),
    FOREIGN KEY (protocol_id) REFERENCES incubation_protocol(protocol_id),
    FOREIGN KEY (source_ref)  REFERENCES guideline_source(source_ref)
);

-- ---------------------------------------------------------------
-- 12. Growth interpretation rules (quantitative thresholds live here)
-- ---------------------------------------------------------------
-- threshold_value is TEXT and is empty wherever the number has not been decided.
-- A row may not carry a number while its source_ref is NEEDS-DECISION: the test
-- suite enforces that, so no threshold can enter the system silently.
CREATE TABLE IF NOT EXISTS growth_interpretation_rule (
    rule_id           TEXT PRIMARY KEY,
    scope_type        TEXT NOT NULL CHECK (scope_type IN ('all','group','specimen')),
    scope_value       TEXT NOT NULL DEFAULT '*',
    rule_type         TEXT NOT NULL CHECK (rule_type IN
                        ('quantitative','qualitative','mixed_growth','normal_flora','no_growth','device','time_to_positivity')),
    condition_en      TEXT NOT NULL,
    threshold_value   TEXT NOT NULL DEFAULT '',   -- empty until decided, never a guess
    threshold_unit    TEXT NOT NULL DEFAULT '',
    significance      TEXT NOT NULL CHECK (significance IN
                        ('significant','probable','doubtful','contaminant','not_significant','undecided')),
    interpretation_en TEXT NOT NULL,
    interpretation_ar TEXT NOT NULL,
    action_en         TEXT NOT NULL,              -- what the bench does next
    report_comment_en TEXT DEFAULT '',
    ast_allowed       TEXT NOT NULL DEFAULT 'conditional' CHECK (ast_allowed IN ('yes','no','conditional')),
    decision_options_en TEXT DEFAULT '',          -- the choices put to the scientific officer
    source_ref        TEXT DEFAULT '',
    rule_version      TEXT DEFAULT '',
    review_date       TEXT DEFAULT '',
    reviewed_by       TEXT DEFAULT '',
    needs_decision    INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1)),
    FOREIGN KEY (source_ref) REFERENCES guideline_source(source_ref)
);

CREATE INDEX IF NOT EXISTS ix_plan_scope     ON culture_plan(scope_type, scope_value);
CREATE INDEX IF NOT EXISTS ix_plan_workflow  ON culture_plan(workflow);
CREATE INDEX IF NOT EXISTS ix_plan_media     ON culture_plan_media(media_id);
CREATE INDEX IF NOT EXISTS ix_growth_scope   ON growth_interpretation_rule(scope_type, scope_value);

-- ---------------------------------------------------------------
-- Phase 2 views
-- ---------------------------------------------------------------
CREATE VIEW IF NOT EXISTS v_culture_plan_full AS
SELECT p.plan_id, p.scope_type, p.scope_value, p.method_scope, p.factor_scope,
       p.workflow, p.plan_action, p.indication_en, p.direct_examination, p.bench_priority,
       m.media_id, md.media_code, md.name_en AS media_name_en, md.name_ar AS media_name_ar,
       m.media_role, m.inoculation_method, m.plate_count, m.mandatory,
       ip.protocol_id, ip.atmosphere, ip.temp_c, ip.read_schedule, ip.extension_rule,
       p.needs_decision AS plan_needs_decision, m.needs_decision AS media_link_needs_decision
FROM culture_plan p
JOIN culture_plan_media m    ON m.plan_id = p.plan_id
JOIN culture_media_master md ON md.media_id = m.media_id
JOIN incubation_protocol ip  ON ip.protocol_id = m.protocol_id;

-- Every medium a given specimen would receive, group plan and specimen plan together.
CREATE VIEW IF NOT EXISTS v_specimen_culture_media AS
SELECT s.specimen_id, s.specimen_code, s.name_en AS specimen_name_en, s.specimen_group,
       v.plan_id, v.scope_type, v.workflow, v.plan_action, v.method_scope, v.factor_scope,
       v.media_id, v.media_code, v.media_name_en, v.media_role, v.plate_count, v.protocol_id
FROM specimen_master s
JOIN v_culture_plan_full v
  ON (v.scope_type = 'group'    AND v.scope_value = s.specimen_group)
  OR (v.scope_type = 'specimen' AND v.scope_value = s.specimen_id)
  OR (v.scope_type = 'flag'     AND ((v.scope_value = 'anaerobic_suitable' AND s.anaerobic_suitable = 1)
                                  OR (v.scope_value = 'afb_suitable'       AND s.afb_suitable = 1)
                                  OR (v.scope_value = 'fungal_suitable'    AND s.fungal_suitable = 1)));

-- Fail-safe view: any culture plan that would be used before approval.
CREATE VIEW IF NOT EXISTS v_pending_culture_review AS
SELECT 'culture_media_master' AS table_name, media_id AS row_key, name_en AS label, source_ref, needs_decision
FROM culture_media_master WHERE review_date = '' OR needs_decision = 1
UNION ALL
SELECT 'incubation_protocol', protocol_id, name_en, source_ref, needs_decision
FROM incubation_protocol WHERE review_date = '' OR needs_decision = 1
UNION ALL
SELECT 'patient_factor', factor_id, name_en, source_ref, needs_decision
FROM patient_factor WHERE review_date = '' OR needs_decision = 1
UNION ALL
SELECT 'culture_plan', plan_id, indication_en, source_ref, needs_decision
FROM culture_plan WHERE review_date = '' OR needs_decision = 1
UNION ALL
SELECT 'growth_interpretation_rule', rule_id, condition_en, source_ref, needs_decision
FROM growth_interpretation_rule WHERE review_date = '' OR needs_decision = 1
UNION ALL
SELECT 'culture_plan_media', plan_id || '+' || media_id, media_role, source_ref,
       needs_decision
FROM culture_plan_media WHERE review_date = '' OR needs_decision = 1;

-- ===============================================================
-- Phase 3: Identification Engine
-- Schema version: 0.3.0
--
-- organism_master is the vocabulary the first two phases were missing. Phases 1
-- and 2 name organisms in prose for a human reader; from here on every organism
-- mention that the engine acts on is a key into this table.
-- ===============================================================

-- ---------------------------------------------------------------
-- 13. Organism master
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS organism_master (
    organism_id       TEXT PRIMARY KEY,
    organism_code     TEXT NOT NULL UNIQUE,
    name_en           TEXT NOT NULL,              -- scientific name as it is reported
    name_ar           TEXT NOT NULL,
    taxon_rank        TEXT NOT NULL CHECK (taxon_rank IN ('species','subspecies','complex','group','genus','family')),
    genus             TEXT NOT NULL,
    family_en         TEXT DEFAULT '',
    gram_reaction     TEXT NOT NULL CHECK (gram_reaction IN ('positive','negative','variable','not_applicable')),
    morphology        TEXT NOT NULL CHECK (morphology IN
                        ('cocci','bacilli','coccobacilli','curved_bacilli','branching_filamentous',
                         'spirochaete','yeast','mould','dimorphic_fungus','pleomorphic')),
    arrangement       TEXT DEFAULT '',
    oxygen_requirement TEXT NOT NULL CHECK (oxygen_requirement IN
                        ('obligate_aerobe','facultative_anaerobe','obligate_anaerobe',
                         'microaerophile','capnophile','aerotolerant','not_applicable')),
    catalase          TEXT NOT NULL DEFAULT 'not_applicable' CHECK (catalase IN ('positive','negative','variable','not_applicable')),
    oxidase           TEXT NOT NULL DEFAULT 'not_applicable' CHECK (oxidase IN ('positive','negative','variable','not_applicable')),
    spore_forming     INTEGER NOT NULL DEFAULT 0 CHECK (spore_forming IN (0,1)),
    motility          TEXT NOT NULL DEFAULT 'unknown' CHECK (motility IN ('motile','non_motile','variable','unknown','not_applicable')),
    grows_on_macconkey TEXT NOT NULL DEFAULT 'unknown' CHECK (grows_on_macconkey IN ('yes','no','variable','unknown','not_applicable')),
    haemolysis        TEXT DEFAULT '',
    colony_notes      TEXT DEFAULT '',
    growth_time       TEXT DEFAULT '',            -- how long before it is visible, which is itself a character
    clinical_role     TEXT NOT NULL CHECK (clinical_role IN
                        ('primary_pathogen','opportunist','commensal','environmental','rare_pathogen')),
    biosafety_level   TEXT NOT NULL DEFAULT 'BSL-2' CHECK (biosafety_level IN ('BSL-1','BSL-2','BSL-3','unknown')),
    notifiable        TEXT NOT NULL DEFAULT 'unknown' CHECK (notifiable IN ('yes','no','unknown')),
    referral_required INTEGER NOT NULL DEFAULT 0 CHECK (referral_required IN (0,1)),
    id_difficulty     TEXT NOT NULL DEFAULT 'routine' CHECK (id_difficulty IN ('routine','difficult','reference_only')),
    confusable_with   TEXT DEFAULT '',            -- the organisms it is actually mistaken for at the bench
    notes             TEXT DEFAULT '',
    source_ref        TEXT DEFAULT '',
    rule_version      TEXT DEFAULT '',
    review_date       TEXT DEFAULT '',
    reviewed_by       TEXT DEFAULT '',
    needs_decision    INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1)),
    FOREIGN KEY (source_ref) REFERENCES guideline_source(source_ref)
);

-- ---------------------------------------------------------------
-- 14. Identification tests
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS identification_test (
    test_id           TEXT PRIMARY KEY,
    test_code         TEXT NOT NULL UNIQUE,
    name_en           TEXT NOT NULL,
    name_ar           TEXT NOT NULL,
    test_class        TEXT NOT NULL CHECK (test_class IN
                        ('microscopy','biochemical','enzymatic','physiological','serological',
                         'chromogenic','antimicrobial_disc','mass_spectrometry','molecular','commercial_panel')),
    principle_en      TEXT NOT NULL,
    applies_to_en     TEXT NOT NULL,              -- the group of organisms the test is valid for
    specimen_source   TEXT NOT NULL DEFAULT 'colony' CHECK (specimen_source IN ('colony','broth','primary_specimen','isolate_suspension')),
    result_values     TEXT NOT NULL,              -- the allowed readings, separated by |
    read_after        TEXT NOT NULL,
    qc_positive_organism TEXT DEFAULT '',         -- FK to organism_master once the strain is named
    qc_negative_organism TEXT DEFAULT '',
    qc_frequency      TEXT DEFAULT '',
    pitfalls_en       TEXT NOT NULL,              -- what the test cannot distinguish, and how it misleads
    cannot_distinguish TEXT DEFAULT '',
    turnaround        TEXT DEFAULT '',
    biosafety_note    TEXT DEFAULT '',
    notes             TEXT DEFAULT '',
    source_ref        TEXT DEFAULT '',
    rule_version      TEXT DEFAULT '',
    review_date       TEXT DEFAULT '',
    reviewed_by       TEXT DEFAULT '',
    needs_decision    INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1)),
    FOREIGN KEY (source_ref) REFERENCES guideline_source(source_ref),
    FOREIGN KEY (qc_positive_organism) REFERENCES organism_master(organism_id),
    FOREIGN KEY (qc_negative_organism) REFERENCES organism_master(organism_id)
);

-- ---------------------------------------------------------------
-- 15. Identification tree
-- ---------------------------------------------------------------
-- A node asks one test. Each node carries the result that brought the bench to it,
-- so the path through the tree is the evidence trail for the identification.
-- outcome_type says what happens when the node is reached:
--   next_test          -> keep walking, outcome_ref is the next node
--   organism           -> an identification, outcome_ref is an organism_id
--   presumptive        -> an identification that may be reported only with a comment
--   needs_confirmation -> an identification that may not be reported until a
--                         confirmatory test in confirm_test_id agrees
--   refer              -> beyond what this lab identifies; outcome_ref names where it goes
--   stop_safety        -> stop and move to containment before going further
CREATE TABLE IF NOT EXISTS identification_node (
    node_id           TEXT PRIMARY KEY,
    tree_id           TEXT NOT NULL,              -- which tree this node belongs to
    parent_node_id    TEXT DEFAULT '',            -- empty for the root of a tree
    entry_result      TEXT NOT NULL DEFAULT '',   -- the parent test result that leads here
    test_id           TEXT DEFAULT '',            -- the test asked at this node, empty at a leaf
    outcome_type      TEXT NOT NULL CHECK (outcome_type IN
                        ('next_test','organism','presumptive','needs_confirmation','refer','stop_safety')),
    outcome_ref       TEXT DEFAULT '',
    confirm_test_id   TEXT DEFAULT '',
    confidence        TEXT NOT NULL DEFAULT 'presumptive' CHECK (confidence IN ('presumptive','probable','definitive')),
    report_comment_en TEXT DEFAULT '',
    notes             TEXT DEFAULT '',
    source_ref        TEXT DEFAULT '',
    rule_version      TEXT DEFAULT '',
    review_date       TEXT DEFAULT '',
    reviewed_by       TEXT DEFAULT '',
    needs_decision    INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1)),
    FOREIGN KEY (test_id)         REFERENCES identification_test(test_id),
    FOREIGN KEY (confirm_test_id) REFERENCES identification_test(test_id),
    FOREIGN KEY (source_ref)      REFERENCES guideline_source(source_ref)
);

-- ---------------------------------------------------------------
-- 16. Identification tree entry points
-- ---------------------------------------------------------------
-- Which tree a colony enters, decided by what the Gram stain and the primary
-- plates already showed. This is where phase 2 hands over to phase 3.
CREATE TABLE IF NOT EXISTS identification_entry (
    entry_id          TEXT PRIMARY KEY,
    tree_id           TEXT NOT NULL,
    gram_reaction     TEXT NOT NULL CHECK (gram_reaction IN ('positive','negative','variable','not_applicable')),
    morphology        TEXT NOT NULL,
    extra_condition_en TEXT DEFAULT '',           -- any further condition, such as growth on MacConkey
    root_node_id      TEXT NOT NULL,
    notes             TEXT DEFAULT '',
    source_ref        TEXT DEFAULT '',
    rule_version      TEXT DEFAULT '',
    review_date       TEXT DEFAULT '',
    reviewed_by       TEXT DEFAULT '',
    needs_decision    INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1)),
    FOREIGN KEY (root_node_id) REFERENCES identification_node(node_id),
    FOREIGN KEY (source_ref)   REFERENCES guideline_source(source_ref)
);

-- ---------------------------------------------------------------
-- 17. Organism plausibility by site
-- ---------------------------------------------------------------
-- The table the phase 2 growth rules were written against. "A recognised pathogen"
-- and "normal flora" are decided here, by organism and site, instead of by prose.
CREATE TABLE IF NOT EXISTS organism_site_plausibility (
    plausibility_id   TEXT PRIMARY KEY,
    organism_id       TEXT NOT NULL,
    scope_type        TEXT NOT NULL CHECK (scope_type IN ('all','group','specimen','source')),
    scope_value       TEXT NOT NULL DEFAULT '*',
    role              TEXT NOT NULL CHECK (role IN
                        ('pathogen','probable_pathogen','coloniser','flora','contaminant','unexpected',
                         'site_dependent')),
    report_rule       TEXT NOT NULL CHECK (report_rule IN
                        ('report','report_with_comment','report_on_request','suppress','telephone')),
    ast_rule          TEXT NOT NULL CHECK (ast_rule IN ('yes','no','conditional')),
    rationale_en      TEXT NOT NULL,
    report_comment_en TEXT DEFAULT '',
    source_ref        TEXT DEFAULT '',
    rule_version      TEXT DEFAULT '',
    review_date       TEXT DEFAULT '',
    reviewed_by       TEXT DEFAULT '',
    needs_decision    INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1)),
    FOREIGN KEY (organism_id) REFERENCES organism_master(organism_id),
    FOREIGN KEY (source_ref)  REFERENCES guideline_source(source_ref)
);

-- ---------------------------------------------------------------
-- 18. High risk organisms
-- ---------------------------------------------------------------
-- The list growth rule GR-110 waits on. Until this table exists the bench safety
-- alert depends on a human recognising the organism.
CREATE TABLE IF NOT EXISTS high_risk_organism (
    organism_id       TEXT PRIMARY KEY,
    risk_type         TEXT NOT NULL CHECK (risk_type IN
                        ('laboratory_acquired','public_health','outbreak','both')),
    containment       TEXT NOT NULL,
    trigger_en        TEXT NOT NULL,              -- what makes the bench suspect it before it is identified
    immediate_action_en TEXT NOT NULL,
    stop_bench_work   INTEGER NOT NULL DEFAULT 1 CHECK (stop_bench_work IN (0,1)),
    notification_en   TEXT DEFAULT '',
    referral_en       TEXT DEFAULT '',
    source_ref        TEXT DEFAULT '',
    rule_version      TEXT DEFAULT '',
    review_date       TEXT DEFAULT '',
    reviewed_by       TEXT DEFAULT '',
    needs_decision    INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1)),
    FOREIGN KEY (organism_id) REFERENCES organism_master(organism_id),
    FOREIGN KEY (source_ref)  REFERENCES guideline_source(source_ref)
);

-- ---------------------------------------------------------------
-- 19. Media QC organisms as keys rather than prose
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS media_qc_organism (
    media_id          TEXT NOT NULL,
    organism_id       TEXT NOT NULL,
    qc_role           TEXT NOT NULL CHECK (qc_role IN ('growth','inhibition','reaction')),
    strain_designation TEXT NOT NULL,             -- the control strain, e.g. ATCC 25922
    expected_result_en TEXT NOT NULL,
    strain_held_by_lab TEXT NOT NULL DEFAULT 'unknown' CHECK (strain_held_by_lab IN ('yes','no','unknown')),
    source_ref        TEXT DEFAULT '',
    rule_version      TEXT DEFAULT '',
    review_date       TEXT DEFAULT '',
    reviewed_by       TEXT DEFAULT '',
    needs_decision    INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1)),
    PRIMARY KEY (media_id, organism_id, qc_role),
    FOREIGN KEY (media_id)    REFERENCES culture_media_master(media_id),
    FOREIGN KEY (organism_id) REFERENCES organism_master(organism_id),
    FOREIGN KEY (source_ref)  REFERENCES guideline_source(source_ref)
);

CREATE INDEX IF NOT EXISTS ix_organism_genus     ON organism_master(genus);
CREATE INDEX IF NOT EXISTS ix_organism_gram      ON organism_master(gram_reaction, morphology);
CREATE INDEX IF NOT EXISTS ix_node_tree          ON identification_node(tree_id, parent_node_id);
CREATE INDEX IF NOT EXISTS ix_plausibility_org   ON organism_site_plausibility(organism_id);
CREATE INDEX IF NOT EXISTS ix_plausibility_scope ON organism_site_plausibility(scope_type, scope_value);

-- ---------------------------------------------------------------
-- Phase 3 views
-- ---------------------------------------------------------------
CREATE VIEW IF NOT EXISTS v_identification_step AS
SELECT n.node_id, n.tree_id, n.parent_node_id, n.entry_result,
       n.test_id, t.name_en AS test_name_en, t.name_ar AS test_name_ar,
       t.result_values, t.read_after, t.pitfalls_en,
       n.outcome_type, n.outcome_ref,
       o.name_en AS organism_name_en, o.name_ar AS organism_name_ar,
       n.confirm_test_id, n.confidence, n.report_comment_en, n.needs_decision
FROM identification_node n
LEFT JOIN identification_test t ON t.test_id = n.test_id
LEFT JOIN organism_master o     ON o.organism_id = n.outcome_ref AND n.outcome_type IN
                                   ('organism','presumptive','needs_confirmation');

-- What an organism means at a given site, with the specimen layer's own flora data beside it.
CREATE VIEW IF NOT EXISTS v_organism_at_site AS
SELECT p.plausibility_id, o.organism_id, o.name_en, o.name_ar, o.clinical_role,
       p.scope_type, p.scope_value, p.role, p.report_rule, p.ast_rule,
       p.rationale_en, p.report_comment_en, p.needs_decision
FROM organism_site_plausibility p
JOIN organism_master o ON o.organism_id = p.organism_id;

-- Fail-safe view: identification rows not yet approved.
CREATE VIEW IF NOT EXISTS v_pending_identification_review AS
SELECT 'organism_master' AS table_name, organism_id AS row_key, name_en AS label, source_ref, needs_decision
FROM organism_master WHERE review_date = '' OR needs_decision = 1
UNION ALL
SELECT 'identification_test', test_id, name_en, source_ref, needs_decision
FROM identification_test WHERE review_date = '' OR needs_decision = 1
UNION ALL
SELECT 'identification_node', node_id, outcome_ref, source_ref, needs_decision
FROM identification_node WHERE review_date = '' OR needs_decision = 1
UNION ALL
SELECT 'organism_site_plausibility', plausibility_id, organism_id || ' at ' || scope_value, source_ref, needs_decision
FROM organism_site_plausibility WHERE review_date = '' OR needs_decision = 1
UNION ALL
SELECT 'high_risk_organism', organism_id, trigger_en, source_ref, needs_decision
FROM high_risk_organism WHERE review_date = '' OR needs_decision = 1
UNION ALL
SELECT 'identification_entry', entry_id,
       gram_reaction || ' ' || morphology, source_ref, needs_decision
FROM identification_entry WHERE review_date = '' OR needs_decision = 1;

-- ===============================================================
-- Phase 4: AST Intelligence Engine
-- Schema version: 0.4.0
--
-- Two principles shape every table below.
--
-- 1. What the laboratory may test and report is not the same thing as what is
--    appropriate for this patient. Those are two tables (ast_panel and
--    therapeutic_appropriateness) and the engine must never collapse them.
-- 2. No agent is ever suggested from the organism name alone. Every reporting
--    decision reads the organism, the site, and the growth interpretation; every
--    therapeutic verdict reads the site and at least one patient factor.
--
-- Reference order adopted by Orange Lab on 2026-12-17 (Hussein, scientific
-- officer): IDSA first for the clinical question, CLSI for interpretation, and
-- EUCAST only to fill what CLSI leaves unanswered. It is stored as data in
-- reference_hierarchy, not as a comment, so the engine can act on it.
-- ===============================================================

-- ---------------------------------------------------------------
-- 21. Reference hierarchy (the lab's standing decision on which source wins)
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS reference_hierarchy (
    hierarchy_id     TEXT PRIMARY KEY,
    precedence       INTEGER NOT NULL,          -- 1 wins over 2 wins over 3
    source_ref       TEXT NOT NULL REFERENCES guideline_source(source_ref),
    role_en          TEXT NOT NULL,             -- what this source decides
    role_ar          TEXT NOT NULL,
    may_set_breakpoints INTEGER NOT NULL DEFAULT 0 CHECK (may_set_breakpoints IN (0,1)),
    fills_gaps_only  INTEGER NOT NULL DEFAULT 0 CHECK (fills_gaps_only IN (0,1)),
    notes            TEXT DEFAULT '',
    source_ref_decision TEXT NOT NULL REFERENCES guideline_source(source_ref),
    rule_version     TEXT NOT NULL DEFAULT '1.0',
    review_date      TEXT DEFAULT '',
    reviewed_by      TEXT DEFAULT '',
    needs_decision   INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1))
);

-- ---------------------------------------------------------------
-- 22. Antimicrobial master
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS antimicrobial_master (
    agent_id         TEXT PRIMARY KEY,
    agent_code       TEXT NOT NULL UNIQUE,      -- the abbreviation printed on the report
    name_en          TEXT NOT NULL,
    name_ar          TEXT NOT NULL,
    drug_class       TEXT NOT NULL,
    drug_subclass    TEXT DEFAULT '',
    agent_kind       TEXT NOT NULL CHECK (agent_kind IN ('antibacterial','antifungal','antimycobacterial')),
    route            TEXT NOT NULL CHECK (route IN ('oral','parenteral','oral_parenteral','topical','inhaled','oral_topical')),
    urinary_only     INTEGER NOT NULL DEFAULT 0 CHECK (urinary_only IN (0,1)),
    -- an agent that does not reach a site must never be reported for that site,
    -- whatever the disc says in vitro.
    poor_penetration_sites TEXT DEFAULT '',
    is_combination   INTEGER NOT NULL DEFAULT 0 CHECK (is_combination IN (0,1)),
    is_surrogate     INTEGER NOT NULL DEFAULT 0 CHECK (is_surrogate IN (0,1)),
    surrogate_for    TEXT DEFAULT '',           -- cefoxitin reports methicillin, not itself
    tested_in_house  TEXT NOT NULL DEFAULT 'unknown' CHECK (tested_in_house IN ('yes','no','unknown')),
    pitfalls_en      TEXT DEFAULT '',
    notes            TEXT DEFAULT '',
    source_ref       TEXT NOT NULL REFERENCES guideline_source(source_ref),
    rule_version     TEXT NOT NULL DEFAULT '1.0',
    review_date      TEXT DEFAULT '',
    reviewed_by      TEXT DEFAULT '',
    needs_decision   INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1))
);

-- ---------------------------------------------------------------
-- 23. AST organism groups (the axis CLSI organises its tables on)
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS ast_organism_group (
    group_id         TEXT PRIMARY KEY,
    name_en          TEXT NOT NULL,
    name_ar          TEXT NOT NULL,
    clsi_table_ref   TEXT DEFAULT '',           -- e.g. 'Table 2A'. Table number only, never a breakpoint.
    testable_in_house TEXT NOT NULL DEFAULT 'unknown' CHECK (testable_in_house IN ('yes','no','unknown')),
    method_note_en   TEXT DEFAULT '',
    notes            TEXT DEFAULT '',
    source_ref       TEXT NOT NULL REFERENCES guideline_source(source_ref),
    rule_version     TEXT NOT NULL DEFAULT '1.0',
    review_date      TEXT DEFAULT '',
    reviewed_by      TEXT DEFAULT '',
    needs_decision   INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1))
);

CREATE TABLE IF NOT EXISTS ast_group_member (
    member_id        TEXT PRIMARY KEY,
    group_id         TEXT NOT NULL REFERENCES ast_organism_group(group_id),
    organism_id      TEXT NOT NULL REFERENCES organism_master(organism_id),
    notes            TEXT DEFAULT '',
    source_ref       TEXT NOT NULL REFERENCES guideline_source(source_ref),
    rule_version     TEXT NOT NULL DEFAULT '1.0',
    review_date      TEXT DEFAULT '',
    reviewed_by      TEXT DEFAULT '',
    needs_decision   INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1)),
    UNIQUE (group_id, organism_id)
);

-- ---------------------------------------------------------------
-- 24. Intrinsic resistance
-- The table that lets the engine refuse to report a result that cannot be true.
-- Organism scope and agent scope are both deliberately general: intrinsic
-- resistance is often a property of a whole family against a whole class.
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS intrinsic_resistance (
    ir_id            TEXT PRIMARY KEY,
    organism_scope_type  TEXT NOT NULL CHECK (organism_scope_type IN ('organism','genus','family','group')),
    organism_scope_value TEXT NOT NULL,         -- organism_id, genus, family_en, or group_id
    agent_scope_type TEXT NOT NULL CHECK (agent_scope_type IN ('agent','class','subclass')),
    agent_scope_value TEXT NOT NULL,            -- agent_id, drug_class, or drug_subclass
    mechanism_en     TEXT NOT NULL,             -- named, not implied
    action           TEXT NOT NULL CHECK (action IN ('do_not_test','report_resistant','suppress_result')),
    rationale_en     TEXT NOT NULL,
    report_comment_en TEXT DEFAULT '',
    source_ref       TEXT NOT NULL REFERENCES guideline_source(source_ref),
    rule_version     TEXT NOT NULL DEFAULT '1.0',
    review_date      TEXT DEFAULT '',
    reviewed_by      TEXT DEFAULT '',
    needs_decision   INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1))
);

-- ---------------------------------------------------------------
-- 25. AST method (how the test is physically performed, per group)
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS ast_method (
    method_id        TEXT PRIMARY KEY,
    group_id         TEXT NOT NULL REFERENCES ast_organism_group(group_id),
    method           TEXT NOT NULL CHECK (method IN
                        ('disk_diffusion','broth_microdilution','gradient_diffusion',
                         'agar_dilution','automated_system','molecular','refer_out')),
    medium_en        TEXT NOT NULL,
    inoculum_en      TEXT NOT NULL,
    atmosphere       TEXT NOT NULL CHECK (atmosphere IN ('ambient','co2','anaerobic','any')),
    incubation_h     TEXT NOT NULL,             -- a range is legitimate; stored as written
    temperature_c    TEXT NOT NULL DEFAULT '35',
    qc_strain_en     TEXT DEFAULT '',
    available_in_house TEXT NOT NULL DEFAULT 'unknown' CHECK (available_in_house IN ('yes','no','unknown')),
    pitfalls_en      TEXT DEFAULT '',
    source_ref       TEXT NOT NULL REFERENCES guideline_source(source_ref),
    rule_version     TEXT NOT NULL DEFAULT '1.0',
    review_date      TEXT DEFAULT '',
    reviewed_by      TEXT DEFAULT '',
    needs_decision   INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1))
);

-- ---------------------------------------------------------------
-- 26. AST panels: what the laboratory tests and reports
-- This table answers "may it be reported", never "should it be given".
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS ast_panel (
    panel_id         TEXT PRIMARY KEY,
    group_id         TEXT NOT NULL REFERENCES ast_organism_group(group_id),
    scope_type       TEXT NOT NULL CHECK (scope_type IN ('all','group','specimen','flag')),
    scope_value      TEXT NOT NULL DEFAULT '*', -- specimen group, specimen_id, or '*'
    indication_en    TEXT NOT NULL,
    notes            TEXT DEFAULT '',
    source_ref       TEXT NOT NULL REFERENCES guideline_source(source_ref),
    rule_version     TEXT NOT NULL DEFAULT '1.0',
    review_date      TEXT DEFAULT '',
    reviewed_by      TEXT DEFAULT '',
    needs_decision   INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1))
);

CREATE TABLE IF NOT EXISTS ast_panel_agent (
    panel_agent_id   TEXT PRIMARY KEY,
    panel_id         TEXT NOT NULL REFERENCES ast_panel(panel_id),
    agent_id         TEXT NOT NULL REFERENCES antimicrobial_master(agent_id),
    tier             TEXT NOT NULL CHECK (tier IN ('primary','secondary','supplemental','investigational')),
    report_mode      TEXT NOT NULL CHECK (report_mode IN ('routine','selective','cascade','on_request','suppress')),
    cascade_trigger_en TEXT DEFAULT '',         -- a cascade agent must say what releases it
    report_comment_en TEXT DEFAULT '',
    source_ref       TEXT NOT NULL REFERENCES guideline_source(source_ref),
    rule_version     TEXT NOT NULL DEFAULT '1.0',
    review_date      TEXT DEFAULT '',
    reviewed_by      TEXT DEFAULT '',
    needs_decision   INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1)),
    UNIQUE (panel_id, agent_id)
);

-- ---------------------------------------------------------------
-- 27. Resistance phenotypes (what must be detected, confirmed and declared)
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS resistance_phenotype (
    phenotype_id     TEXT PRIMARY KEY,
    name_en          TEXT NOT NULL,
    name_ar          TEXT NOT NULL,
    group_id         TEXT NOT NULL REFERENCES ast_organism_group(group_id),
    screening_test_en TEXT NOT NULL,
    confirmation_test_en TEXT NOT NULL,
    reporting_consequence_en TEXT NOT NULL,     -- what the phenotype changes on the report
    infection_control_en TEXT DEFAULT '',
    detectable_in_house TEXT NOT NULL DEFAULT 'unknown' CHECK (detectable_in_house IN ('yes','no','unknown')),
    source_ref       TEXT NOT NULL REFERENCES guideline_source(source_ref),
    rule_version     TEXT NOT NULL DEFAULT '1.0',
    review_date      TEXT DEFAULT '',
    reviewed_by      TEXT DEFAULT '',
    needs_decision   INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1))
);

-- ---------------------------------------------------------------
-- 28. AST reporting rules (suppression, cascade release, mandatory comments)
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS ast_reporting_rule (
    ast_rule_id      TEXT PRIMARY KEY,
    scope_type       TEXT NOT NULL CHECK (scope_type IN ('all','group','organism','specimen','specimen_group','phenotype')),
    scope_value      TEXT NOT NULL,
    condition_en     TEXT NOT NULL,
    action           TEXT NOT NULL CHECK (action IN
                        ('suppress_agent','release_agent','force_resistant','force_not_reported',
                         'add_comment','require_confirmation','refer_out','notify_clinician')),
    action_target    TEXT DEFAULT '',            -- agent_id or class the action applies to
    report_comment_en TEXT DEFAULT '',
    rationale_en     TEXT NOT NULL,
    source_ref       TEXT NOT NULL REFERENCES guideline_source(source_ref),
    rule_version     TEXT NOT NULL DEFAULT '1.0',
    review_date      TEXT DEFAULT '',
    reviewed_by      TEXT DEFAULT '',
    needs_decision   INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1))
);

-- ---------------------------------------------------------------
-- 29. Breakpoints
-- Structure only. The project rule is absolute: nothing is stored here until the
-- standard, its edition and its verification are entered in guideline_source and
-- the exact table of that edition is named in table_ref. A breakpoint on an
-- unverified edition is worse than no breakpoint at all, because it reads as
-- authoritative.
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS breakpoint (
    breakpoint_id    TEXT PRIMARY KEY,
    group_id         TEXT NOT NULL REFERENCES ast_organism_group(group_id),
    organism_id      TEXT DEFAULT NULL REFERENCES organism_master(organism_id),
    agent_id         TEXT NOT NULL REFERENCES antimicrobial_master(agent_id),
    site_scope_type  TEXT NOT NULL DEFAULT 'all' CHECK (site_scope_type IN ('all','group','specimen')),
    site_scope_value TEXT NOT NULL DEFAULT '*',
    method           TEXT NOT NULL CHECK (method IN ('disk_diffusion','broth_microdilution','gradient_diffusion','agar_dilution')),
    mic_s_max        TEXT DEFAULT '',           -- mg/L, '<=' bound, stored as written in the table
    mic_r_min        TEXT DEFAULT '',
    zone_s_min       TEXT DEFAULT '',           -- mm
    zone_r_max       TEXT DEFAULT '',
    has_i_category   INTEGER NOT NULL DEFAULT 0 CHECK (has_i_category IN (0,1)),
    i_range          TEXT DEFAULT '',           -- the I or SDD value exactly as the source prints it
    i_low            TEXT DEFAULT '',           -- the parsed lower bound of that range
    i_high           TEXT DEFAULT '',           -- the parsed upper bound
    i_meaning        TEXT NOT NULL DEFAULT '' CHECK (i_meaning IN
                        ('','intermediate','susceptible_dose_dependent',
                         'susceptible_increased_exposure',
                         'intermediate_or_sdd_not_distinguished_in_source')),
    -- CLSI's susceptible-dose-dependent is not 'intermediate': it names a specific
    -- higher dose, and a report that calls it intermediate changes the prescription.
    -- EUCAST's 'susceptible, increased exposure' is a third statement again, so all
    -- three are stored separately and none is inferred from another.
    applies_to_note  TEXT DEFAULT '',           -- the source's own qualifier: 'oral', 'MSSA only', 'high level'
    fda_match        TEXT NOT NULL DEFAULT 'unknown' CHECK (fda_match IN ('yes','no','unknown')),
    fda_comment      TEXT DEFAULT '',           -- why CLSI and FDA differ, in the source's words
    table_ref        TEXT NOT NULL,             -- the exact table of the exact edition
    source_ref       TEXT NOT NULL REFERENCES guideline_source(source_ref),
    rule_version     TEXT NOT NULL DEFAULT '1.0',
    review_date      TEXT DEFAULT '',
    reviewed_by      TEXT DEFAULT '',
    needs_decision   INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1))
);

-- ---------------------------------------------------------------
-- 30. Therapeutic appropriateness
-- The second principle, kept in its own table on purpose. A row here says
-- nothing about whether the laboratory may report the agent; it says whether the
-- agent fits this site and this patient. The engine reads both and reports the
-- laboratory answer with the therapeutic answer beside it, never instead of it.
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS therapeutic_appropriateness (
    ta_id            TEXT PRIMARY KEY,
    agent_id         TEXT NOT NULL REFERENCES antimicrobial_master(agent_id),
    site_scope_type  TEXT NOT NULL CHECK (site_scope_type IN ('all','group','specimen','source')),
    site_scope_value TEXT NOT NULL,
    factor_id        TEXT DEFAULT NULL REFERENCES patient_factor(factor_id),
    factor_note_en   TEXT DEFAULT '',           -- when the dimension is a factor type, not one row
    verdict          TEXT NOT NULL CHECK (verdict IN ('appropriate','avoid','contraindicated','adjust_dose','specialist_decision')),
    rationale_en     TEXT NOT NULL,
    report_comment_en TEXT DEFAULT '',
    is_laboratory_decision INTEGER NOT NULL DEFAULT 0 CHECK (is_laboratory_decision IN (0)),
    -- always 0: nothing in this table is a laboratory reporting decision.
    source_ref       TEXT NOT NULL REFERENCES guideline_source(source_ref),
    rule_version     TEXT NOT NULL DEFAULT '1.0',
    review_date      TEXT DEFAULT '',
    reviewed_by      TEXT DEFAULT '',
    needs_decision   INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1))
);

-- ---------------------------------------------------------------
-- Phase 4 views
-- ---------------------------------------------------------------
-- What the laboratory tests for an organism, with the organism's own group beside it.
CREATE VIEW IF NOT EXISTS v_organism_panel AS
SELECT o.organism_id, o.name_en AS organism_name_en, o.name_ar AS organism_name_ar,
       g.group_id, g.name_en AS group_name_en, g.clsi_table_ref,
       p.panel_id, p.scope_type AS site_scope_type, p.scope_value AS site_scope_value,
       a.agent_id, a.agent_code, a.name_en AS agent_name_en, a.name_ar AS agent_name_ar,
       a.drug_class, a.urinary_only,
       pa.tier, pa.report_mode, pa.cascade_trigger_en, pa.report_comment_en,
       pa.needs_decision
FROM ast_group_member m
JOIN organism_master o      ON o.organism_id = m.organism_id
JOIN ast_organism_group g   ON g.group_id = m.group_id
JOIN ast_panel p            ON p.group_id = g.group_id
JOIN ast_panel_agent pa     ON pa.panel_id = p.panel_id
JOIN antimicrobial_master a ON a.agent_id = pa.agent_id;

-- Every agent an organism must never be reported susceptible to.
CREATE VIEW IF NOT EXISTS v_organism_intrinsic_resistance AS
SELECT o.organism_id, o.name_en AS organism_name_en, a.agent_id, a.agent_code,
       a.name_en AS agent_name_en, ir.ir_id, ir.action, ir.mechanism_en,
       ir.report_comment_en, ir.needs_decision
FROM intrinsic_resistance ir
JOIN organism_master o ON (
        (ir.organism_scope_type = 'organism' AND ir.organism_scope_value = o.organism_id)
     OR (ir.organism_scope_type = 'genus'    AND ir.organism_scope_value = o.genus)
     OR (ir.organism_scope_type = 'family'   AND ir.organism_scope_value = o.family_en)
     OR (ir.organism_scope_type = 'group'    AND ir.organism_scope_value IN
            (SELECT group_id FROM ast_group_member WHERE organism_id = o.organism_id)))
JOIN antimicrobial_master a ON (
        (ir.agent_scope_type = 'agent'    AND ir.agent_scope_value = a.agent_id)
     OR (ir.agent_scope_type = 'class'    AND ir.agent_scope_value = a.drug_class)
     OR (ir.agent_scope_type = 'subclass' AND ir.agent_scope_value = a.drug_subclass));

-- The therapeutic answer, which is never the laboratory answer.
CREATE VIEW IF NOT EXISTS v_therapeutic_view AS
SELECT t.ta_id, a.agent_id, a.agent_code, a.name_en AS agent_name_en, a.name_ar AS agent_name_ar,
       t.site_scope_type, t.site_scope_value,
       t.factor_id, f.name_en AS factor_name_en, f.factor_type, t.factor_note_en,
       t.verdict, t.rationale_en, t.report_comment_en, t.needs_decision
FROM therapeutic_appropriateness t
JOIN antimicrobial_master a ON a.agent_id = t.agent_id
LEFT JOIN patient_factor f  ON f.factor_id = t.factor_id;

-- Fail-safe view: AST rows not yet approved.
CREATE VIEW IF NOT EXISTS v_pending_ast_review AS
SELECT 'antimicrobial_master' AS table_name, agent_id AS row_key, name_en AS label, source_ref, needs_decision
FROM antimicrobial_master WHERE review_date = '' OR needs_decision = 1
UNION ALL
SELECT 'ast_organism_group', group_id, name_en, source_ref, needs_decision
FROM ast_organism_group WHERE review_date = '' OR needs_decision = 1
UNION ALL
SELECT 'ast_group_member', member_id, group_id || ' <- ' || organism_id, source_ref, needs_decision
FROM ast_group_member WHERE review_date = '' OR needs_decision = 1
UNION ALL
SELECT 'intrinsic_resistance', ir_id, organism_scope_value || ' vs ' || agent_scope_value, source_ref, needs_decision
FROM intrinsic_resistance WHERE review_date = '' OR needs_decision = 1
UNION ALL
SELECT 'ast_method', method_id, group_id || ' by ' || method, source_ref, needs_decision
FROM ast_method WHERE review_date = '' OR needs_decision = 1
UNION ALL
SELECT 'ast_panel', panel_id, indication_en, source_ref, needs_decision
FROM ast_panel WHERE review_date = '' OR needs_decision = 1
UNION ALL
SELECT 'ast_panel_agent', panel_agent_id, panel_id || ' / ' || agent_id, source_ref, needs_decision
FROM ast_panel_agent WHERE review_date = '' OR needs_decision = 1
UNION ALL
SELECT 'resistance_phenotype', phenotype_id, name_en, source_ref, needs_decision
FROM resistance_phenotype WHERE review_date = '' OR needs_decision = 1
UNION ALL
SELECT 'ast_reporting_rule', ast_rule_id, condition_en, source_ref, needs_decision
FROM ast_reporting_rule WHERE review_date = '' OR needs_decision = 1
UNION ALL
SELECT 'breakpoint', breakpoint_id, group_id || ' / ' || agent_id, source_ref, needs_decision
FROM breakpoint WHERE review_date = '' OR needs_decision = 1
UNION ALL
SELECT 'therapeutic_appropriateness', ta_id, agent_id || ' at ' || site_scope_value, source_ref, needs_decision
FROM therapeutic_appropriateness WHERE review_date = '' OR needs_decision = 1;

-- ===========================================================================
-- Phase 5: QC and Reporting Engine (schema 0.5.0)
--
-- The layer that decides whether a result may leave the laboratory at all.
-- Three ideas hold it together:
--
--   * A control that was never run is not a control that passed. Nothing here
--     treats a missing QC record as a pass.
--   * A medium, a method or an agent whose control strain the laboratory does
--     not hold cannot be quality controlled, and therefore cannot release a
--     result. The strain inventory is data, not an assumption.
--   * Releasing is a gate, not a formatting step. Every gate in release_rule is
--     a reason a result is held, and each one names who may lift it, if anyone.
--
-- The recorded control results themselves are NOT here: they are bench records
-- and live in work_schema.sql with the patient data, for the same reason the
-- culture reads do.
-- ===========================================================================

-- What must be controlled, with what, and how often.
CREATE TABLE IF NOT EXISTS qc_schedule (
    qc_id               TEXT PRIMARY KEY,
    target_type         TEXT NOT NULL CHECK (target_type IN
                            ('medium','ast_method','agent','stain','reagent','equipment')),
    target_id           TEXT NOT NULL,
    control_organism_id TEXT NOT NULL DEFAULT '',
    strain_designation  TEXT NOT NULL DEFAULT '',
    qc_role             TEXT NOT NULL DEFAULT '' CHECK (qc_role IN
                            ('','growth','inhibition','differential','susceptibility',
                             'reaction','sterility','performance')),
    frequency           TEXT NOT NULL CHECK (frequency IN
                            ('each_lot','each_shipment','each_run','daily','weekly',
                             'monthly','on_repair','per_lab_policy')),
    trigger_event_en    TEXT NOT NULL DEFAULT '',
    acceptance_en       TEXT NOT NULL,
    -- Deliberately not a boolean: the laboratory has not yet said which strains
    -- it holds, and 'unknown' must stay sayable.
    strain_available    TEXT NOT NULL DEFAULT 'unknown'
                        CHECK (strain_available IN ('yes','no','unknown')),
    documented_in_en    TEXT NOT NULL DEFAULT '',
    source_ref          TEXT NOT NULL,
    rule_version        TEXT NOT NULL DEFAULT '',
    review_date         TEXT NOT NULL DEFAULT '',
    reviewed_by         TEXT NOT NULL DEFAULT '',
    needs_decision      INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1)),
    FOREIGN KEY (source_ref) REFERENCES guideline_source(source_ref)
);

-- What a failed control does to the results around it.
CREATE TABLE IF NOT EXISTS qc_rule (
    qc_rule_id      TEXT PRIMARY KEY,
    scope_type      TEXT NOT NULL CHECK (scope_type IN
                        ('all','target_type','target','frequency')),
    scope_value     TEXT NOT NULL DEFAULT '*',
    condition_en    TEXT NOT NULL,
    hold_scope      TEXT NOT NULL CHECK (hold_scope IN
                        ('none','current_run','since_last_pass','all_on_target',
                         'all_using_lot')),
    blocks_release  INTEGER NOT NULL DEFAULT 1 CHECK (blocks_release IN (0,1)),
    action_en       TEXT NOT NULL,
    repeat_en       TEXT NOT NULL DEFAULT '',
    escalate_en     TEXT NOT NULL DEFAULT '',
    report_comment_en TEXT NOT NULL DEFAULT '',
    source_ref      TEXT NOT NULL,
    rule_version    TEXT NOT NULL DEFAULT '',
    review_date     TEXT NOT NULL DEFAULT '',
    reviewed_by     TEXT NOT NULL DEFAULT '',
    needs_decision  INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1)),
    FOREIGN KEY (source_ref) REFERENCES guideline_source(source_ref)
);

-- The shape of the released report, per specimen group.
CREATE TABLE IF NOT EXISTS report_template (
    template_id       TEXT PRIMARY KEY,
    scope_type        TEXT NOT NULL CHECK (scope_type IN ('all','group','specimen')),
    scope_value       TEXT NOT NULL DEFAULT '*',
    section_order     TEXT NOT NULL,
    no_growth_en      TEXT NOT NULL DEFAULT '',
    no_growth_ar      TEXT NOT NULL DEFAULT '',
    growth_header_en  TEXT NOT NULL DEFAULT '',
    growth_header_ar  TEXT NOT NULL DEFAULT '',
    quantity_shown    INTEGER NOT NULL DEFAULT 0 CHECK (quantity_shown IN (0,1)),
    show_therapeutic  INTEGER NOT NULL DEFAULT 0 CHECK (show_therapeutic IN (0,1)),
    footer_en         TEXT NOT NULL DEFAULT '',
    footer_ar         TEXT NOT NULL DEFAULT '',
    notes             TEXT NOT NULL DEFAULT '',
    source_ref        TEXT NOT NULL,
    rule_version      TEXT NOT NULL DEFAULT '',
    review_date       TEXT NOT NULL DEFAULT '',
    reviewed_by       TEXT NOT NULL DEFAULT '',
    needs_decision    INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1)),
    FOREIGN KEY (source_ref) REFERENCES guideline_source(source_ref)
);

-- The final gate. Each row is a reason a result is held back.
CREATE TABLE IF NOT EXISTS release_rule (
    release_id      TEXT PRIMARY KEY,
    gate            TEXT NOT NULL UNIQUE CHECK (gate IN
                        ('rules_approved','qc_passed','strain_inventory_known',
                         'source_in_date','identification_confirmed','breakpoint_present',
                         'phenotype_workup_complete','no_holding_report_rule',
                         'critical_result_called','specimen_accepted')),
    condition_en    TEXT NOT NULL,
    blocks_release  INTEGER NOT NULL DEFAULT 1 CHECK (blocks_release IN (0,1)),
    severity        TEXT NOT NULL CHECK (severity IN ('block','warn')),
    override_allowed INTEGER NOT NULL DEFAULT 0 CHECK (override_allowed IN (0,1)),
    override_by_en  TEXT NOT NULL DEFAULT '',
    action_en       TEXT NOT NULL,
    rationale_en    TEXT NOT NULL,
    source_ref      TEXT NOT NULL,
    rule_version    TEXT NOT NULL DEFAULT '',
    review_date     TEXT NOT NULL DEFAULT '',
    reviewed_by     TEXT NOT NULL DEFAULT '',
    needs_decision  INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1)),
    FOREIGN KEY (source_ref) REFERENCES guideline_source(source_ref)
);

-- What is telephoned rather than printed.
CREATE TABLE IF NOT EXISTS critical_result (
    crit_id         TEXT PRIMARY KEY,
    trigger_type    TEXT NOT NULL CHECK (trigger_type IN
                        ('organism','phenotype','specimen_group','growth','stain')),
    trigger_value   TEXT NOT NULL,
    condition_en    TEXT NOT NULL,
    call_within_min TEXT NOT NULL DEFAULT '',
    call_whom_en    TEXT NOT NULL,
    message_en      TEXT NOT NULL,
    record_en       TEXT NOT NULL,
    unreachable_en  TEXT NOT NULL DEFAULT '',
    also_notify_en  TEXT NOT NULL DEFAULT '',
    source_ref      TEXT NOT NULL,
    rule_version    TEXT NOT NULL DEFAULT '',
    review_date     TEXT NOT NULL DEFAULT '',
    reviewed_by     TEXT NOT NULL DEFAULT '',
    needs_decision  INTEGER NOT NULL DEFAULT 0 CHECK (needs_decision IN (0,1)),
    FOREIGN KEY (source_ref) REFERENCES guideline_source(source_ref)
);

-- What is controlled, and whether the control can be run at all.
CREATE VIEW IF NOT EXISTS v_qc_plan AS
SELECT q.qc_id, q.target_type, q.target_id,
       COALESCE(m.name_en, am.name_en, q.target_id) AS target_name_en,
       q.control_organism_id, o.name_en AS control_organism_en, q.strain_designation,
       q.qc_role, q.frequency, q.acceptance_en, q.strain_available,
       q.source_ref, q.needs_decision
FROM qc_schedule q
LEFT JOIN culture_media_master m   ON m.media_id = q.target_id
LEFT JOIN antimicrobial_master am  ON am.agent_id = q.target_id
LEFT JOIN organism_master o        ON o.organism_id = q.control_organism_id;

-- Everything that stands between a finished bench result and a released report.
CREATE VIEW IF NOT EXISTS v_release_gates AS
SELECT release_id, gate, condition_en, severity, blocks_release, override_allowed,
       override_by_en, action_en, needs_decision
FROM release_rule
ORDER BY CASE severity WHEN 'block' THEN 0 ELSE 1 END, release_id;

-- Fail-safe view: QC and reporting rows not yet approved.
CREATE VIEW IF NOT EXISTS v_pending_qc_review AS
SELECT 'qc_schedule' AS table_name, qc_id AS row_key,
       target_type || ' ' || target_id AS label, source_ref, needs_decision
FROM qc_schedule WHERE review_date = '' OR needs_decision = 1
UNION ALL
SELECT 'qc_rule', qc_rule_id, condition_en, source_ref, needs_decision
FROM qc_rule WHERE review_date = '' OR needs_decision = 1
UNION ALL
SELECT 'report_template', template_id, scope_type || ' ' || scope_value, source_ref, needs_decision
FROM report_template WHERE review_date = '' OR needs_decision = 1
UNION ALL
SELECT 'release_rule', release_id, gate, source_ref, needs_decision
FROM release_rule WHERE review_date = '' OR needs_decision = 1
UNION ALL
SELECT 'critical_result', crit_id, trigger_type || ' ' || trigger_value, source_ref, needs_decision
FROM critical_result WHERE review_date = '' OR needs_decision = 1
UNION ALL
SELECT 'media_qc_organism', media_id || '+' || organism_id,
       qc_role || ' ' || strain_designation, source_ref, needs_decision
FROM media_qc_organism WHERE review_date = '' OR needs_decision = 1;

-- ---------------------------------------------------------------
-- The sources the rest of the data cites. They carry review_date and
-- reviewed_by like every other scientific row and were in no layer, so the
-- editions this laboratory works from could be loaded and never vouched for.
-- guideline_source carries no needs_decision column: nothing in it waits on a
-- fact, so it reports 0.
-- ---------------------------------------------------------------
CREATE VIEW IF NOT EXISTS v_pending_sources_review AS
SELECT 'guideline_source' AS table_name, source_ref AS row_key, title AS label,
       source_ref AS source_ref, 0 AS needs_decision
FROM guideline_source WHERE review_date = ''
UNION ALL
SELECT 'reference_hierarchy', hierarchy_id, role_en, source_ref_decision, needs_decision
FROM reference_hierarchy WHERE review_date = '' OR needs_decision = 1;
