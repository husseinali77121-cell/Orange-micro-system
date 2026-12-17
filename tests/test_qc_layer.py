"""The QC and reporting layer: the rules that decide whether anything leaves the
laboratory at all.

The tests that matter most here are the ones that fail safe. A control that was
never run must not read as a pass; an unapproved rule must not release a result;
and no row may claim the laboratory holds a strain it has not said it holds.
"""

import os
import sqlite3
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from ui import cases, db, release  # noqa: E402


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


def a_case(ref, work):
    spec = db.one(ref, "SELECT * FROM specimen_master WHERE specimen_group = 'urine' LIMIT 1")
    case_id = cases.create_case(work, {
        "accession": cases.next_accession(work), "specimen_id": spec["specimen_id"],
        "received_at": cases.now()}, [], "tester")
    return cases.case(work, case_id), spec


# ------------------------------------------------------------- the schedule --

def test_every_medium_and_method_has_a_control(ref):
    for mid, name in db.rows(ref, "SELECT media_id, name_en FROM culture_media_master"):
        pass
    missing = db.rows(ref, """SELECT media_id FROM culture_media_master
                              WHERE media_id NOT IN (SELECT target_id FROM qc_schedule
                                                     WHERE target_type = 'medium')""")
    assert not missing, f"media with no control: {missing}"
    missing = db.rows(ref, """SELECT method_id FROM ast_method
                              WHERE method_id NOT IN (SELECT target_id FROM qc_schedule
                                                      WHERE target_type = 'ast_method')""")
    assert not missing, f"AST methods with no control: {missing}"


def test_no_schedule_claims_a_strain_the_laboratory_has_not_claimed(ref):
    """The capability rule of the whole project, applied to QC."""
    claimed = db.rows(ref, "SELECT qc_id FROM qc_schedule WHERE strain_available = 'yes'")
    held = db.rows(ref, "SELECT 1 FROM media_qc_organism WHERE strain_held_by_lab = 'yes'")
    assert not claimed or held, (
        "a QC schedule says the strain is available while no inventory row says so")


def test_every_control_says_what_counts_as_a_pass(ref):
    blank = db.rows(ref, "SELECT qc_id FROM qc_schedule WHERE trim(acceptance_en) = ''")
    assert not blank, f"controls with no acceptance criterion: {blank}"


def test_a_method_without_a_control_strain_is_flagged_not_hidden(ref):
    for row in db.rows(ref, """SELECT q.qc_id, q.needs_decision, m.qc_strain_en
                               FROM qc_schedule q JOIN ast_method m ON m.method_id = q.target_id
                               WHERE q.target_type = 'ast_method'"""):
        if not row["qc_strain_en"].strip():
            assert row["needs_decision"] == 1, (
                f"{row['qc_id']} has no control strain and is not flagged as a question")


# ---------------------------------------------------------------- the rules --

def test_a_failure_that_blocks_release_holds_something(ref):
    for r in db.rows(ref, "SELECT qc_rule_id, hold_scope FROM qc_rule WHERE blocks_release = 1"):
        assert r["hold_scope"] != "none", f"{r['qc_rule_id']} blocks release and holds nothing"


def test_the_three_fail_safe_gates_exist_and_block(ref):
    for gate in ("rules_approved", "qc_passed", "breakpoint_present"):
        row = db.one(ref, "SELECT blocks_release, severity FROM release_rule WHERE gate = ?",
                     (gate,))
        assert row and row["blocks_release"] == 1 and row["severity"] == "block", (
            f"the {gate} gate must block")


def test_a_gate_that_may_be_lifted_names_who_may_lift_it(ref):
    for r in db.rows(ref, """SELECT release_id, override_by_en FROM release_rule
                             WHERE override_allowed = 1"""):
        assert r["override_by_en"].strip(), f"{r['release_id']} names nobody"


def test_every_high_risk_organism_is_on_the_telephone_list(ref):
    missing = db.rows(ref, """SELECT organism_id FROM high_risk_organism
                              WHERE organism_id NOT IN
                                    (SELECT trigger_value FROM critical_result
                                     WHERE trigger_type = 'organism')""")
    assert not missing, f"high risk organisms nobody would be told about: {missing}"


def test_a_critical_rule_says_who_is_called_and_how_it_is_recorded(ref):
    bad = db.rows(ref, """SELECT crit_id FROM critical_result
                          WHERE trim(call_whom_en) = '' OR trim(record_en) = ''""")
    assert not bad, bad


def test_the_call_time_limit_is_left_empty_rather_than_invented(ref):
    """CLSI does not publish a number; the laboratory agrees one with its clinicians."""
    invented = db.rows(ref, "SELECT crit_id FROM critical_result WHERE call_within_min != ''")
    assert not invented, (
        "a time limit was written that no source in this project supports")


def test_there_is_a_default_report_template_and_no_duplicate_scope(ref):
    assert db.one(ref, "SELECT 1 FROM report_template WHERE scope_type = 'all'")
    rows = db.rows(ref, "SELECT scope_type, scope_value, count(*) n FROM report_template "
                        "GROUP BY 1,2 HAVING n > 1")
    assert not rows, rows


def test_a_screening_report_carries_no_susceptibility(ref):
    row = db.one(ref, "SELECT show_therapeutic FROM report_template WHERE scope_value = 'screening'")
    assert row and row["show_therapeutic"] == 0, (
        "a screening result answers a colonisation question, not a treatment one")


def test_nothing_in_phase_five_is_approved_yet(ref):
    for table, key in (("qc_schedule", "qc_id"), ("qc_rule", "qc_rule_id"),
                       ("report_template", "template_id"), ("release_rule", "release_id"),
                       ("critical_result", "crit_id")):
        signed = db.rows(ref, f"SELECT {key} FROM {table} WHERE review_date != ''")
        assert not signed, f"{table} carries a signature nobody gave: {signed[:3]}"


# ----------------------------------------------------------------- the gate --

def test_a_control_that_was_never_run_does_not_read_as_a_pass(ref, work):
    case, spec = a_case(ref, work)
    from ui import engine
    plan = engine.culture_plans(ref, spec)[0]
    media = engine.plan_media(ref, plan["plan_id"])[0]
    cases.add_plate(work, case["case_id"], plan["plan_id"], media["media_id"],
                    media["protocol_id"] or "", media["media_role"], "tester")
    verdicts = {v["gate"]: v for v in release.evaluate(ref, work, case)}
    assert verdicts["qc_passed"]["state"] == "block"
    assert release.blocked(release.evaluate(ref, work, case))


def test_a_failed_control_blocks_even_after_a_pass_was_recorded_earlier(ref, work):
    case, spec = a_case(ref, work)
    from ui import engine
    plan = engine.culture_plans(ref, spec)[0]
    media = engine.plan_media(ref, plan["plan_id"])[0]
    cases.add_plate(work, case["case_id"], plan["plan_id"], media["media_id"],
                    media["protocol_id"] or "", media["media_role"], "tester")
    cases.record_qc(work, "QC-0001", "medium", media["media_id"], "pass", "L1", "", "", "")
    cases.record_qc(work, "QC-0001", "medium", media["media_id"], "fail", "L2", "", "", "")
    verdicts = {v["gate"]: v for v in release.evaluate(ref, work, case)}
    assert verdicts["qc_passed"]["state"] == "block"


def test_a_pass_without_a_lot_number_is_not_a_pass(ref, work):
    case, spec = a_case(ref, work)
    from ui import engine
    plan = engine.culture_plans(ref, spec)[0]
    media = engine.plan_media(ref, plan["plan_id"])[0]
    cases.add_plate(work, case["case_id"], plan["plan_id"], media["media_id"],
                    media["protocol_id"] or "", media["media_role"], "tester")
    cases.record_qc(work, "QC-0001", "medium", media["media_id"], "pass", "", "", "", "")
    verdicts = {v["gate"]: v for v in release.evaluate(ref, work, case)}
    assert verdicts["qc_passed"]["state"] == "block"


def test_an_unapproved_rule_blocks_the_result_it_produced(ref, work):
    case, spec = a_case(ref, work)
    from ui import engine
    rule = engine.growth_rules(ref, spec)[0]
    plan = engine.culture_plans(ref, spec)[0]
    media = engine.plan_media(ref, plan["plan_id"])[0]
    plate = cases.add_plate(work, case["case_id"], plan["plan_id"], media["media_id"],
                            media["protocol_id"] or "", media["media_role"], "tester")
    cases.add_read(work, case["case_id"], plate, {
        "growth": "growth", "rule_id": rule["rule_id"],
        "significance": rule["significance"], "ast_allowed": rule["ast_allowed"]}, "tester")
    verdicts = {v["gate"]: v for v in release.evaluate(ref, work, case)}
    if not rule["review_date"].strip():
        assert verdicts["rules_approved"]["state"] == "block"


def test_an_identification_waiting_on_confirmation_cannot_be_released(ref, work):
    case, _ = a_case(ref, work)
    isolate = cases.add_isolate(work, case["case_id"], "", "isolate 1", "tester")
    cases.update_isolate(work, isolate, id_status="needs_confirmation")
    verdicts = {v["gate"]: v for v in release.evaluate(ref, work, case)}
    assert verdicts["identification_confirmed"]["state"] == "block"


def test_a_critical_result_is_not_released_before_it_is_telephoned(ref, work):
    case, _ = a_case(ref, work)
    organism = db.one(ref, "SELECT trigger_value FROM critical_result "
                           "WHERE trigger_type = 'organism' LIMIT 1")["trigger_value"]
    isolate = cases.add_isolate(work, case["case_id"], "", "isolate 1", "tester")
    cases.update_isolate(work, isolate, organism_id=organism, id_status="identified")
    verdicts = {v["gate"]: v for v in release.evaluate(ref, work, case)}
    assert verdicts["critical_result_called"]["state"] == "block"
    rule = db.one(ref, "SELECT crit_id FROM critical_result WHERE trigger_type = 'organism' "
                       "AND trigger_value = ?", (organism,))
    cases.record_call(work, case["case_id"], rule["crit_id"], "Dr on call", "told", 1, "tester")
    verdicts = {v["gate"]: v for v in release.evaluate(ref, work, case)}
    assert verdicts["critical_result_called"]["state"] == "pass"


def test_a_rejected_specimen_blocks_release(ref, work):
    case, _ = a_case(ref, work)
    work.execute("UPDATE work_case SET acceptance = 'rejected' WHERE case_id = ?",
                 (case["case_id"],))
    work.commit()
    case = cases.case(work, case["case_id"])
    verdicts = {v["gate"]: v for v in release.evaluate(ref, work, case)}
    assert verdicts["specimen_accepted"]["state"] == "block"


def test_a_gate_the_record_cannot_answer_asks_rather_than_passes(ref, work):
    case, _ = a_case(ref, work)
    verdicts = {v["gate"]: v for v in release.evaluate(ref, work, case)}
    assert verdicts["phenotype_workup_complete"]["state"] == "ask"
    assert verdicts["no_holding_report_rule"]["state"] == "ask"


def test_an_expired_guideline_edition_blocks_rather_than_warns(ref, work):
    case, _ = a_case(ref, work)
    row = db.one(ref, "SELECT valid_until FROM guideline_source WHERE source_ref = 'EUCAST-BP'")
    assert row["valid_until"], "the EUCAST expiry date is what this gate is for"
    rule = db.one(ref, "SELECT severity, blocks_release FROM release_rule "
                       "WHERE gate = 'source_in_date'")
    assert rule["severity"] == "block" and rule["blocks_release"] == 1
