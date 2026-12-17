"""The bench layer, exercised the way a case actually moves.

These tests do not open a browser. They drive the same functions the Streamlit
pages call, so a change that breaks the workflow fails here rather than in front
of a microbiologist.
"""

import os
import sqlite3
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from ui import cases, db, engine  # noqa: E402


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


def urine(ref):
    return db.one(ref, "SELECT * FROM specimen_master WHERE specimen_group = 'urine' "
                       "AND name_en LIKE '%idstream%' LIMIT 1")


# ------------------------------------------------------------ the knowledge --

def test_a_specimen_earns_a_plan_and_the_plan_names_its_media(ref):
    spec = urine(ref)
    plans = engine.culture_plans(ref, spec)
    assert plans, "a midstream urine must earn at least one culture plan"
    media = [m for p in plans for m in engine.plan_media(ref, p["plan_id"])]
    assert media, "a plan that sets up a culture must name the media to set up"


def test_a_flag_plan_never_reaches_a_specimen_without_that_flag(ref):
    """The safety guarantee of the culture layer, checked from the bench side."""
    for spec in engine.specimens(ref):
        full = engine.specimen(ref, spec["specimen_id"])
        for plan in engine.culture_plans(ref, full):
            if plan["scope_type"] == "flag":
                assert str(full[plan["scope_value"]]) == "1", (
                    f"{plan['plan_id']} reached {full['specimen_id']} which does not carry "
                    f"{plan['scope_value']}")


def test_the_identification_tree_is_walkable_from_every_entry_point(ref):
    for entry in db.rows(ref, "SELECT * FROM identification_entry"):
        node = engine.node(ref, entry["root_node_id"])
        assert node, f"{entry['entry_id']} points at a node that does not exist"
        if node["outcome_type"] == "next_test":
            assert engine.node_children(ref, node["node_id"]), (
                f"{node['node_id']} asks for a test and publishes no branch")


def test_a_panel_is_read_with_the_site_applied(ref):
    """A urinary only agent must not appear on a panel for a blood isolate."""
    organism = db.one(ref, "SELECT organism_id FROM ast_group_member LIMIT 1")["organism_id"]
    blood = engine.panel_for(ref, organism, "blood")
    assert all(a["urinary_only"] != 1 for a in blood)


def test_interpretation_never_invents_a_category(ref):
    bp = db.one(ref, "SELECT * FROM breakpoint WHERE method = 'disk_diffusion' "
                     "AND zone_s_min != '' LIMIT 1")
    assert engine.interpret(bp, "")["category"] == "undetermined"
    assert engine.interpret(bp, str(float(bp["zone_s_min"]) + 5))["category"] == "S"


def test_sdd_is_never_called_intermediate(ref):
    for bp in db.rows(ref, "SELECT * FROM breakpoint WHERE i_meaning = "
                           "'susceptible_dose_dependent' LIMIT 20"):
        low = engine._num(bp["i_low"]) or engine._num(bp["mic_s_max"])
        if low is None:
            continue
        got = engine.interpret(bp, str(low))["category"]
        assert got != "I", f"{bp['breakpoint_id']} reported SDD as intermediate"


def test_an_agent_with_no_breakpoint_is_reported_as_undetermined_not_susceptible(ref):
    bp = dict(db.one(ref, "SELECT * FROM breakpoint LIMIT 1"))
    bp.update({"mic_s_max": "", "mic_r_min": "", "zone_s_min": "", "zone_r_max": ""})
    assert engine.interpret(bp, "16")["category"] == "undetermined"


# --------------------------------------------------------------- the bench --

def test_a_case_moves_from_receipt_to_report_and_every_step_is_logged(ref, work):
    spec = urine(ref)
    case_id = cases.create_case(work, {
        "accession": cases.next_accession(work), "patient_ref": "P-1",
        "specimen_id": spec["specimen_id"], "received_at": cases.now(),
    }, [], "tester")

    plan = engine.culture_plans(ref, spec)[0]
    media = engine.plan_media(ref, plan["plan_id"])[0]
    plate_id = cases.add_plate(work, case_id, plan["plan_id"], media["media_id"],
                               media["protocol_id"] or "", media["media_role"], "tester")
    rule = engine.growth_rules(ref, spec)[0]
    cases.add_read(work, case_id, plate_id, {
        "growth": "growth", "colony_count": "10^5", "count_unit": "cfu/mL",
        "rule_id": rule["rule_id"], "significance": rule["significance"],
        "ast_allowed": rule["ast_allowed"]}, "tester")

    isolate_id = cases.add_isolate(work, case_id, plate_id, "isolate 1", "tester")
    organism = db.one(ref, "SELECT organism_id FROM ast_group_member LIMIT 1")["organism_id"]
    cases.update_isolate(work, isolate_id, organism_id=organism, id_status="identified")

    agent = engine.panel_for(ref, organism, spec["specimen_group"])[0]
    cases.save_ast(work, case_id, isolate_id, agent["panel_id"], agent["agent_id"],
                   "disk_diffusion", "22", "S", "", "tester", 1, "")
    cases.save_report(work, case_id, "report body", "tester")
    cases.set_status(work, case_id, "reported", "tester")

    assert cases.case(work, case_id)["status"] == "reported"
    steps = [e["step"] for e in cases.events(work, case_id)]
    for expected in ("received", "plated", "reading", "identification", "reported"):
        assert expected in steps, f"{expected} left no trace in the audit trail"


def test_one_agent_holds_one_result_per_isolate(ref, work):
    spec = urine(ref)
    case_id = cases.create_case(work, {
        "accession": cases.next_accession(work), "specimen_id": spec["specimen_id"],
        "received_at": cases.now()}, [], "tester")
    isolate_id = cases.add_isolate(work, case_id, "", "isolate 1", "tester")
    for value, category in (("18", "I"), ("22", "S")):
        cases.save_ast(work, case_id, isolate_id, "P", "AB-001", "disk_diffusion",
                       value, category, "", "tester", 1, "")
    results = cases.ast_results(work, isolate_id)
    assert len(results) == 1 and results[0]["category"] == "S", (
        "a corrected reading must replace the earlier one, not sit beside it")


def test_the_bench_database_is_a_separate_file_from_the_knowledge_base():
    assert db.WORK_DB != db.REF_DB
    assert "work" in db.WORK_DB
