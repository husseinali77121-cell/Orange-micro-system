"""The rule engine: rules that are enforced, and that can be passed by a name.

Hussein's rule for this layer is that nothing is a dead end. So every test here
comes in two halves: the engine stops the work, and a named person with a reason
gets past it. A rule that could not be passed would be as wrong as a rule that
was never applied.
"""

import os
import sqlite3
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from ui import cases, db, engine, release, rules  # noqa: E402


@pytest.fixture(scope="module")
def ref():
    return db.reference()


@pytest.fixture()
def work(tmp_path):
    con = sqlite3.connect(tmp_path / "w.db")
    con.row_factory = sqlite3.Row
    with open(os.path.join(ROOT, "db", "work_schema.sql"), encoding="utf-8") as fh:
        con.executescript(fh.read())
    con.commit()
    return con


def a_case(ref, work, group="urine"):
    spec = db.one(ref, "SELECT * FROM specimen_master WHERE specimen_group = ? LIMIT 1",
                  (group,))
    case_id = cases.create_case(work, {
        "accession": cases.next_accession(work), "specimen_id": spec["specimen_id"],
        "received_at": cases.now()}, [], "tester")
    return cases.case(work, case_id), spec


# ----------------------------------------------------------- acceptance -----

def test_a_rejecting_acceptance_rule_is_obeyed_not_displayed(ref):
    spec = db.one(ref, "SELECT * FROM specimen_master LIMIT 1")
    questions = rules.acceptance_questions(ref, spec)
    rejecting = [q for q in questions if q["decision"] == "reject"]
    assert rejecting, "this specimen has no rejecting rule to test with"
    verdict = rules.acceptance(ref, spec, [rejecting[0]["rule_id"]])
    assert verdict.blocked
    assert verdict.rule_ref == rejecting[0]["rule_id"]


def test_an_acceptance_rejection_can_be_passed_by_a_named_person(ref, work):
    case, spec = a_case(ref, work)
    rejecting = [q for q in rules.acceptance_questions(ref, spec)
                 if q["decision"] == "reject"][0]
    verdict = rules.acceptance(ref, spec, [rejecting["rule_id"]])
    assert verdict.override_allowed, "no rule in this engine is a dead end"
    rules.override(work, case["case_id"], "acceptance", verdict.rule_ref,
                   "clinician confirmed the specimen cannot be recollected", "Dr Ahmed")
    assert rules.lifted(work, case["case_id"], verdict.rule_ref)


def test_an_override_without_a_name_or_a_reason_is_refused(ref, work):
    case, _ = a_case(ref, work)
    with pytest.raises(ValueError):
        rules.override(work, case["case_id"], "acceptance", "AR-001", "", "Dr Ahmed")
    with pytest.raises(ValueError):
        rules.override(work, case["case_id"], "acceptance", "AR-001", "because", "")


def test_a_specimen_with_no_rule_met_is_simply_accepted(ref):
    spec = db.one(ref, "SELECT * FROM specimen_master LIMIT 1")
    assert rules.acceptance(ref, spec, []).state == rules.ALLOW


# ------------------------------------------------------- may this be tested --

def test_a_force_not_reported_rule_stops_the_whole_susceptibility(ref):
    """E. coli O157: a susceptibility report on it can cause harm."""
    decision = rules.ast_for_isolate(ref, "ORG-034", "stool_gi")
    assert decision.blocked
    assert decision.rule_ref.startswith("AR-")
    assert decision.override_allowed


def test_an_organism_that_is_flora_at_that_site_stops_the_susceptibility(ref):
    row = db.one(ref, """SELECT organism_id, scope_value FROM organism_site_plausibility
                         WHERE ast_rule = 'no' AND scope_type = 'group' LIMIT 1""")
    decision = rules.ast_for_isolate(ref, row["organism_id"], row["scope_value"])
    assert decision.blocked, "a plausibility row saying no AST must stop the AST"


def test_a_pathogen_at_that_site_is_simply_allowed(ref):
    row = db.one(ref, """SELECT organism_id, scope_value FROM organism_site_plausibility
                         WHERE ast_rule = 'yes' AND scope_type = 'group' LIMIT 1""")
    assert rules.ast_for_isolate(ref, row["organism_id"], row["scope_value"]).state == rules.ALLOW


def test_do_not_test_blocks_entry_rather_than_warning(ref):
    pair = db.one(ref, """SELECT organism_id, agent_id FROM v_organism_intrinsic_resistance
                          WHERE action = 'do_not_test' LIMIT 1""")
    decision = rules.agent_policy(ref, pair["organism_id"], pair["agent_id"])
    assert decision.blocked
    assert decision.rule_ref.startswith("IR-")


def test_report_resistant_fills_the_category_in_instead_of_measuring_it(ref):
    pair = db.one(ref, """SELECT organism_id, agent_id FROM v_organism_intrinsic_resistance
                          WHERE action = 'report_resistant' LIMIT 1""")
    decision = rules.agent_policy(ref, pair["organism_id"], pair["agent_id"])
    assert decision.auto == "R"
    assert decision.state == rules.ALLOW


def test_a_method_the_laboratory_cannot_run_is_stopped(ref):
    """Recorded as 'no'. Every row in the reference data still says 'unknown',
    which is a different answer and is tested below."""
    method = dict(db.one(ref, "SELECT * FROM ast_method LIMIT 1"))
    method["available_in_house"] = "no"
    decision = rules.agent_policy(ref, "ORG-001", "AB-001", method_row=method)
    assert decision.blocked
    assert "capability" in decision.reason


def test_a_method_whose_capability_was_never_recorded_is_said_not_stopped(ref):
    """Blocking on 'unknown' would stop every agent on every panel: the
    laboratory has recorded nothing for any of the 23 methods. The bench works
    and the result carries the fact that nobody recorded it."""
    method = db.one(ref, "SELECT * FROM ast_method WHERE available_in_house = 'unknown' "
                         "LIMIT 1")
    decision = rules.agent_policy(ref, "ORG-001", "AB-001", method_row=dict(method))
    assert not decision.blocked
    assert decision.state == rules.CONDITIONAL
    assert "has not recorded" in decision.reason


# ------------------------------------------------- what reaches the report ---

def test_a_suppressed_agent_never_reaches_the_report(ref, work):
    case, spec = a_case(ref, work)
    isolate = cases.add_isolate(work, case["case_id"], "", "iso", "tester")
    panel_row = db.one(ref, "SELECT * FROM v_organism_panel WHERE report_mode = 'suppress' LIMIT 1")
    results = [{"agent_id": panel_row["agent_id"], "category": "S", "raw_value": "20"}]
    out = rules.reportable(ref, work, case["case_id"], isolate, results,
                           {panel_row["agent_id"]: panel_row})
    assert out == [], "a suppressed agent was printed"


def test_a_cascade_agent_is_held_until_somebody_releases_it_by_name(ref, work):
    case, _ = a_case(ref, work)
    isolate = cases.add_isolate(work, case["case_id"], "", "iso", "tester")
    panel_row = db.one(ref, "SELECT * FROM v_organism_panel WHERE report_mode = 'cascade' LIMIT 1")
    results = [{"agent_id": panel_row["agent_id"], "category": "S", "raw_value": "20"}]
    by_agent = {panel_row["agent_id"]: panel_row}
    assert rules.reportable(ref, work, case["case_id"], isolate, results, by_agent) == []
    rules.release_agent(work, case["case_id"], isolate, panel_row["agent_id"],
                        "primary agents all resistant", "Dr Ahmed")
    out = rules.reportable(ref, work, case["case_id"], isolate, results, by_agent)
    assert len(out) == 1 and "Dr Ahmed" in out[0]["report_note"]


def test_on_request_and_selective_are_held_the_same_way(ref, work):
    case, _ = a_case(ref, work)
    isolate = cases.add_isolate(work, case["case_id"], "", "iso", "tester")
    for mode in ("on_request", "selective"):
        row = db.one(ref, "SELECT * FROM v_organism_panel WHERE report_mode = ? LIMIT 1", (mode,))
        results = [{"agent_id": row["agent_id"], "category": "S", "raw_value": "20"}]
        assert rules.reportable(ref, work, case["case_id"], isolate, results,
                                {row["agent_id"]: row}) == [], f"{mode} was printed unasked"


def test_a_routine_agent_needs_no_release(ref, work):
    case, _ = a_case(ref, work)
    isolate = cases.add_isolate(work, case["case_id"], "", "iso", "tester")
    row = db.one(ref, "SELECT * FROM v_organism_panel WHERE report_mode = 'routine' LIMIT 1")
    results = [{"agent_id": row["agent_id"], "category": "S", "raw_value": "20"}]
    assert len(rules.reportable(ref, work, case["case_id"], isolate, results,
                                {row["agent_id"]: row})) == 1


# ------------------------------------------------------------------ the QC ---

def test_a_control_on_another_lot_does_not_cover_this_lot(ref, work):
    # One scheduled control, so that the target is covered once this one passes:
    # since the December review each scheduled control answers only for itself.
    target = db.one(ref, """SELECT qc_id, target_id FROM qc_schedule
                            WHERE target_type = 'medium' AND frequency = 'each_lot'
                              AND target_id IN (SELECT target_id FROM qc_schedule
                                                GROUP BY target_type, target_id
                                                HAVING count(*) = 1) LIMIT 1""")
    cases.record_qc(work, target["qc_id"], "medium", target["target_id"], "pass", "LOT-A", "",
                    "grew", "")
    assert rules.qc_cover(ref, work, "medium", target["target_id"], "LOT-B").state == rules.BLOCK
    covered = rules.qc_cover(ref, work, "medium", target["target_id"], "LOT-A")
    assert covered.state in (rules.ALLOW, rules.CONDITIONAL)


def test_a_daily_control_goes_stale(ref, work):
    target = db.one(ref, """SELECT qc_id, target_id FROM qc_schedule
                            WHERE target_type = 'ast_method'
                              AND target_id IN (SELECT target_id FROM qc_schedule
                                                GROUP BY target_type, target_id
                                                HAVING count(*) = 1) LIMIT 1""")
    work.execute("""INSERT INTO work_qc_result (qc_result_id, qc_id, target_type, target_id,
                                                run_at, run_by, lot_number, expiry, outcome,
                                                observed_en, action_taken, qc_rule_id)
                    VALUES ('old',?,'ast_method',?,'2020-01-01T08:00:00','t','LOT-1','',
                            'pass','in range','','')""",
                 (target["qc_id"], target["target_id"]))
    work.commit()
    decision = rules.qc_cover(ref, work, "ast_method", target["target_id"], "LOT-1")
    assert decision.state == rules.BLOCK
    assert "days old" in decision.reason


def test_a_failure_reaches_back_to_the_last_passing_control(ref, work):
    case, spec = a_case(ref, work)
    plan = engine.culture_plans(ref, spec)[0]
    media = engine.plan_media(ref, plan["plan_id"])[0]
    cases.record_qc(work, "QC-0001", "medium", media["media_id"], "pass", "LOT-A", "", "", "")
    cases.add_plate(work, case["case_id"], plan["plan_id"], media["media_id"],
                    media["protocol_id"] or "", media["media_role"], "tester", "LOT-A")
    affected = rules.results_affected_by(work, "medium", media["media_id"], cases.now())
    assert any(a["case_id"] == case["case_id"] for a in affected), (
        "a case plated since the last passing control was not flagged by the failure")


# ----------------------------------------------------------- the patient -----

def test_two_factors_from_one_exclusive_group_are_caught(ref):
    pair = db.rows(ref, """SELECT factor_id FROM patient_factor
                           WHERE mutually_exclusive_group = 'age' LIMIT 2""")
    clashes = rules.factor_conflicts(ref, [p["factor_id"] for p in pair])
    assert clashes and clashes[0][0] == "age"


def test_unrelated_factors_do_not_clash(ref):
    a = db.one(ref, "SELECT factor_id FROM patient_factor WHERE mutually_exclusive_group = 'age' LIMIT 1")
    b = db.one(ref, "SELECT factor_id FROM patient_factor WHERE mutually_exclusive_group = 'renal' LIMIT 1")
    assert rules.factor_conflicts(ref, [a["factor_id"], b["factor_id"]]) == []


def test_pregnancy_marks_the_agent_on_the_panel(ref):
    """Hussein's addition: the patient's state is visible while the panel is read,
    not only when the report is written."""
    row = db.one(ref, """SELECT agent_id FROM therapeutic_appropriateness
                         WHERE factor_id = 'PF-007' AND verdict = 'contraindicated' LIMIT 1""")
    flags = rules.patient_flags(ref, row["agent_id"], "urine", ["PF-007"])
    assert flags and flags[0]["verdict"] == "contraindicated"
    assert rules.worst_flag(flags)["icon"] == "🔴"


def test_a_patient_flag_never_removes_the_agent_from_the_panel(ref):
    """The laboratory answer about the organism and the note about the patient stay apart."""
    row = db.one(ref, """SELECT t.agent_id, p.organism_id FROM therapeutic_appropriateness t
                         JOIN v_organism_panel p ON p.agent_id = t.agent_id
                         WHERE t.factor_id = 'PF-007' AND t.verdict = 'contraindicated'
                         LIMIT 1""")
    if row:
        panel = engine.panel_for(ref, row["organism_id"], "urine")
        assert any(a["agent_id"] == row["agent_id"] for a in panel), (
            "a patient factor removed an agent from the laboratory's own panel")


# --------------------------------------------------------- the service gate --

def test_the_report_cannot_be_saved_around_the_gate(ref, work):
    case, _ = a_case(ref, work)
    with pytest.raises(cases.ReleaseRefused):
        cases.save_report(work, case["case_id"], "body", "Dr Ahmed", ref=ref)


def test_the_report_can_be_issued_by_a_named_person_acknowledging_the_gates(ref, work):
    case, _ = a_case(ref, work)
    cases.save_report(work, case["case_id"], "body", "Dr Ahmed", ref=ref, acknowledged=True)
    trail = [e for e in cases.events(work, case["case_id"])
             if e["rule_ref"] == "acknowledged_open_gates"]
    assert trail and "Dr Ahmed" in trail[0]["detail"]


def test_an_acknowledgement_without_a_name_is_refused(ref, work):
    case, _ = a_case(ref, work)
    with pytest.raises(cases.ReleaseRefused):
        cases.save_report(work, case["case_id"], "body", "", ref=ref, acknowledged=True)


def test_an_expired_source_only_blocks_the_cases_that_used_it(ref, work):
    """The review's point: a CLSI-only report must not be held by a EUCAST expiry."""
    case, _ = a_case(ref, work)
    verdicts = {v["gate"]: v for v in release.evaluate(ref, work, case)}
    assert verdicts["source_in_date"]["state"] == "pass"


def test_the_reference_hierarchy_decides_which_breakpoint_is_used(ref):
    order = {r["source_ref"]: r["precedence"] for r in
             db.rows(ref, "SELECT source_ref, precedence FROM reference_hierarchy")}
    rows = engine.breakpoints_for(ref, "ORG-017", "AB-002", "broth_microdilution", "urine")
    if len(rows) > 1:
        ranks = [order.get(r["source_ref"], 99) for r in rows]
        assert ranks == sorted(ranks), "breakpoints were not ordered by the reference hierarchy"
