-- Runtime (bench) layer for the Orange Microbiology Intelligence System.
--
-- The reference layer (db/orange_micro.db) is knowledge: it is generated from
-- data/*.csv and is never written to at the bench. This file is the other half:
-- what actually happened to one specimen, written by the microbiologist as the
-- work moves. Keeping the two in separate files is deliberate - the knowledge
-- base can be rebuilt or re-approved at any time without touching a single
-- patient record, and a patient record never silently changes because a rule
-- was edited.
--
-- Every table carries the reference id it was decided from (plan_id, rule_id,
-- node_id, breakpoint_id) so that any result can be traced back to the rule that
-- produced it, and so that an external system (Microbiology CDSS / Orange
-- Microbiology New) can be handed a case with its full reasoning attached.

CREATE TABLE IF NOT EXISTS work_case (
    case_id          TEXT PRIMARY KEY,
    accession        TEXT NOT NULL UNIQUE,
    patient_ref      TEXT NOT NULL DEFAULT '',
    patient_name     TEXT NOT NULL DEFAULT '',
    age_years        TEXT NOT NULL DEFAULT '',
    sex              TEXT NOT NULL DEFAULT '',
    ward             TEXT NOT NULL DEFAULT '',
    requested_by     TEXT NOT NULL DEFAULT '',
    clinical_details TEXT NOT NULL DEFAULT '',
    specimen_id      TEXT NOT NULL,
    method_id        TEXT NOT NULL DEFAULT '',
    collected_at     TEXT NOT NULL DEFAULT '',
    received_at      TEXT NOT NULL,
    status           TEXT NOT NULL DEFAULT 'received'
                     CHECK (status IN ('received','rejected','plated','reading',
                                       'identification','ast','reported')),
    acceptance       TEXT NOT NULL DEFAULT 'accepted'
                     CHECK (acceptance IN ('accepted','accepted_with_comment','rejected')),
    acceptance_note  TEXT NOT NULL DEFAULT '',
    created_at       TEXT NOT NULL,
    created_by       TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS work_case_factor (
    case_id   TEXT NOT NULL,
    factor_id TEXT NOT NULL,
    PRIMARY KEY (case_id, factor_id)
);

CREATE TABLE IF NOT EXISTS work_plate (
    plate_id    TEXT PRIMARY KEY,
    case_id     TEXT NOT NULL,
    plan_id     TEXT NOT NULL,
    media_id    TEXT NOT NULL,
    protocol_id TEXT NOT NULL DEFAULT '',
    media_role  TEXT NOT NULL DEFAULT '',
    lot_number  TEXT NOT NULL DEFAULT '',
    lot_expiry  TEXT NOT NULL DEFAULT '',
    plated_at   TEXT NOT NULL DEFAULT '',
    plated_by   TEXT NOT NULL DEFAULT '',
    discarded   INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS work_read (
    read_id       TEXT PRIMARY KEY,
    plate_id      TEXT NOT NULL,
    case_id       TEXT NOT NULL,
    read_at       TEXT NOT NULL,
    read_by       TEXT NOT NULL DEFAULT '',
    growth        TEXT NOT NULL CHECK (growth IN ('no_growth','growth','mixed','overgrown')),
    colony_count  TEXT NOT NULL DEFAULT '',
    count_unit    TEXT NOT NULL DEFAULT '',
    morphology    TEXT NOT NULL DEFAULT '',
    rule_id       TEXT NOT NULL DEFAULT '',
    significance  TEXT NOT NULL DEFAULT '',
    ast_allowed   TEXT NOT NULL DEFAULT '',
    notes         TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS work_isolate (
    isolate_id   TEXT PRIMARY KEY,
    case_id      TEXT NOT NULL,
    plate_id     TEXT NOT NULL DEFAULT '',
    label        TEXT NOT NULL DEFAULT '',
    tree_id      TEXT NOT NULL DEFAULT '',
    node_id      TEXT NOT NULL DEFAULT '',
    organism_id  TEXT NOT NULL DEFAULT '',
    outcome_type TEXT NOT NULL DEFAULT '',
    id_status    TEXT NOT NULL DEFAULT 'in_progress'
                 CHECK (id_status IN ('in_progress','identified','presumptive',
                                      'needs_confirmation','referred','stopped')),
    id_comment   TEXT NOT NULL DEFAULT '',
    created_at   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS work_id_step (
    step_id    TEXT PRIMARY KEY,
    isolate_id TEXT NOT NULL,
    node_id    TEXT NOT NULL,
    test_id    TEXT NOT NULL DEFAULT '',
    result     TEXT NOT NULL DEFAULT '',
    next_node  TEXT NOT NULL DEFAULT '',
    recorded_at TEXT NOT NULL,
    recorded_by TEXT NOT NULL DEFAULT '',
    -- A step that was taken back. The row stays: a test was done on a patient's
    -- isolate and the record of it is not the laboratory's to erase. Until the
    -- December review "go back one step" deleted it outright, with no name.
    withdrawn_at TEXT NOT NULL DEFAULT '',
    withdrawn_by TEXT NOT NULL DEFAULT '',
    withdrawn_why TEXT NOT NULL DEFAULT ''
);

-- A susceptibility result. A row is never rewritten: a new reading supersedes
-- the old one, which stays with the time and the name of whoever replaced it.
CREATE TABLE IF NOT EXISTS work_ast (
    ast_id        TEXT PRIMARY KEY,
    isolate_id    TEXT NOT NULL,
    case_id       TEXT NOT NULL,
    panel_id      TEXT NOT NULL DEFAULT '',
    agent_id      TEXT NOT NULL,
    method        TEXT NOT NULL DEFAULT '',
    raw_value     TEXT NOT NULL DEFAULT '',
    lot_number    TEXT NOT NULL DEFAULT '',
    category      TEXT NOT NULL DEFAULT '',
    breakpoint_id TEXT NOT NULL DEFAULT '',
    decided_by    TEXT NOT NULL DEFAULT '',
    reported      INTEGER NOT NULL DEFAULT 1,
    comment       TEXT NOT NULL DEFAULT '',
    recorded_at   TEXT NOT NULL,
    superseded_at TEXT NOT NULL DEFAULT '',
    superseded_by TEXT NOT NULL DEFAULT ''
);

-- body is what left the laboratory. generated_body is what the engines built
-- from the record. They differ only when somebody edited the text by hand, and
-- keeping both is what makes that edit visible afterwards.
CREATE TABLE IF NOT EXISTS work_report (
    report_id      TEXT PRIMARY KEY,
    case_id        TEXT NOT NULL,
    body           TEXT NOT NULL,
    issued_at      TEXT NOT NULL,
    issued_by      TEXT NOT NULL DEFAULT '',
    generated_body TEXT NOT NULL DEFAULT ''
);

-- Every bench action, in order. This is the table an external system reads to
-- replay a case, and the one that answers "who did what, when, and under which rule".
CREATE TABLE IF NOT EXISTS work_event (
    event_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id    TEXT NOT NULL,
    at         TEXT NOT NULL,
    actor      TEXT NOT NULL DEFAULT '',
    step       TEXT NOT NULL,
    detail     TEXT NOT NULL DEFAULT '',
    rule_ref   TEXT NOT NULL DEFAULT ''
);

CREATE INDEX IF NOT EXISTS ix_plate_case   ON work_plate(case_id);
CREATE INDEX IF NOT EXISTS ix_read_case    ON work_read(case_id);
CREATE INDEX IF NOT EXISTS ix_isolate_case ON work_isolate(case_id);
CREATE INDEX IF NOT EXISTS ix_ast_isolate  ON work_ast(isolate_id);
CREATE INDEX IF NOT EXISTS ix_event_case   ON work_event(case_id);

-- Phase 5: the control results themselves. Knowledge says what must be
-- controlled and how often; this says what was actually run, by whom, on which
-- lot. A control with no lot number proves nothing, so lot_number is required
-- by qc_rule QCR-010 even though the column allows an empty string for a
-- control that has not been completed yet.
CREATE TABLE IF NOT EXISTS work_qc_result (
    qc_result_id TEXT PRIMARY KEY,
    qc_id        TEXT NOT NULL,
    target_type  TEXT NOT NULL,
    target_id    TEXT NOT NULL,
    run_at       TEXT NOT NULL,
    run_by       TEXT NOT NULL DEFAULT '',
    lot_number   TEXT NOT NULL DEFAULT '',
    expiry       TEXT NOT NULL DEFAULT '',
    outcome      TEXT NOT NULL CHECK (outcome IN ('pass','fail','not_run')),
    observed_en  TEXT NOT NULL DEFAULT '',
    action_taken TEXT NOT NULL DEFAULT '',
    qc_rule_id   TEXT NOT NULL DEFAULT ''
);

-- A critical result that was telephoned. The call is part of the result, so it
-- is recorded beside it rather than in a notebook.
CREATE TABLE IF NOT EXISTS work_critical_call (
    call_id     TEXT PRIMARY KEY,
    case_id     TEXT NOT NULL,
    crit_id     TEXT NOT NULL,
    called_at   TEXT NOT NULL,
    called_by   TEXT NOT NULL DEFAULT '',
    called_whom TEXT NOT NULL,
    said_en     TEXT NOT NULL DEFAULT '',
    reached     INTEGER NOT NULL DEFAULT 1 CHECK (reached IN (0,1))
);

CREATE INDEX IF NOT EXISTS ix_qc_target ON work_qc_result(target_type, target_id, run_at);
CREATE INDEX IF NOT EXISTS ix_call_case ON work_critical_call(case_id);

-- A rule that was lifted, by whom and why. Nothing is ever bypassed silently:
-- the engine refuses, and the only way past it is a row here.
CREATE TABLE IF NOT EXISTS work_override (
    override_id   TEXT PRIMARY KEY,
    case_id       TEXT NOT NULL,
    scope         TEXT NOT NULL,
    rule_ref      TEXT NOT NULL,
    reason_en     TEXT NOT NULL,
    authorised_by TEXT NOT NULL,
    at            TEXT NOT NULL
);

-- A result released against a report mode that holds it back (cascade, on
-- request, selective). The release is the record; without it the agent does not
-- appear on the report.
CREATE TABLE IF NOT EXISTS work_ast_release (
    release_id TEXT PRIMARY KEY,
    case_id    TEXT NOT NULL,
    isolate_id TEXT NOT NULL,
    agent_id   TEXT NOT NULL,
    reason_en  TEXT NOT NULL,
    released_by TEXT NOT NULL,
    at         TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_override_case ON work_override(case_id);
CREATE INDEX IF NOT EXISTS ix_astrel_isolate ON work_ast_release(isolate_id);

-- A resistance phenotype looked for on an isolate: what the screen showed and
-- what the confirmation showed. 21 phenotypes are described in the reference
-- tables, 10 critical result rules and 13 reporting rules key on one, and until
-- the December review the bench had nowhere to write one down, so every one of
-- those rules was unreachable. A screen that was read is a finding whatever it
-- showed, so a negative screen is recorded too.
CREATE TABLE IF NOT EXISTS work_phenotype (
    pheno_id     TEXT PRIMARY KEY,
    case_id      TEXT NOT NULL,
    isolate_id   TEXT NOT NULL,
    phenotype_id TEXT NOT NULL,
    screen       TEXT NOT NULL DEFAULT 'not_done'
                 CHECK (screen IN ('not_done','positive','negative','equivocal')),
    confirmation TEXT NOT NULL DEFAULT 'not_done'
                 CHECK (confirmation IN ('not_done','pending','confirmed','excluded')),
    note_en      TEXT NOT NULL DEFAULT '',
    recorded_by  TEXT NOT NULL DEFAULT '',
    recorded_at  TEXT NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS ix_pheno_isolate
    ON work_phenotype(isolate_id, phenotype_id);
