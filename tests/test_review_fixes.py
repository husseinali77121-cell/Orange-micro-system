"""The bugs found in the December review, each with the test that proves the fix.

Every test here failed before its fix. They are kept together so that a later
change that brings a bug back is caught by name, and so that the review itself
is auditable: the number in each test name is the number in BUG_REPORT.md.
"""

import ast
import os
import sqlite3
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from ui import db, engine, rules  # noqa: E402

PAGES = os.path.join(ROOT, "pages")


@pytest.fixture(scope="module")
def ref():
    return db.reference()  # builds the database if a clone does not carry it


@pytest.fixture()
def work(tmp_path):
    con = sqlite3.connect(tmp_path / "w.db")
    con.row_factory = sqlite3.Row
    with open(os.path.join(ROOT, "db", "work_schema.sql"), encoding="utf-8") as fh:
        con.executescript(fh.read())
    con.commit()
    return con


# ------------------------------------------------------------- B-01 --------
# pages/6_QC.py bound a query result to the name `rules`, which was the rule
# module itself. The QC-failure path then called rules.results_affected_by on a
# list. The test is written for every page, not only that one, because the
# mistake is easy to repeat and a page cannot be covered by an import test.

def _imported_names(tree):
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                names.add(alias.asname or alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                names.add(alias.asname or alias.name)
    return names


def _rebound_names(tree, watched):
    hit = set()
    for node in ast.walk(tree):
        targets = []
        if isinstance(node, (ast.Assign, ast.For, ast.AsyncFor)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        elif isinstance(node, (ast.AnnAssign, ast.AugAssign, ast.NamedExpr)):
            targets = [node.target]
        elif isinstance(node, (ast.With, ast.AsyncWith)):
            targets = [i.optional_vars for i in node.items if i.optional_vars]
        for target in targets:
            for sub in ast.walk(target):
                if isinstance(sub, ast.Name) and sub.id in watched:
                    hit.add(sub.id)
    return hit


@pytest.mark.parametrize("page", sorted(f for f in os.listdir(PAGES) if f.endswith(".py")))
def test_b01_no_page_rebinds_a_module_it_imported(page):
    source = open(os.path.join(PAGES, page), encoding="utf-8").read()
    tree = ast.parse(source)
    clashes = _rebound_names(tree, _imported_names(tree))
    assert not clashes, (f"{page} assigns to {sorted(clashes)}, which it imported; "
                         f"a later call on that name hits the new value, not the module")


def test_b01_the_rule_module_still_has_what_the_qc_page_calls():
    for attribute in ("results_affected_by", "qc_cover", "BLOCK", "CONDITIONAL", "ALLOW"):
        assert hasattr(rules, attribute), f"pages/6_QC.py calls rules.{attribute}"


# ------------------------------------------------------------- B-03 --------
# breakpoints_for compared organism_id to '' while 326 breakpoint rows carry
# NULL, so every breakpoint held at AST-group level was lost: 557 of 1185
# organism-and-agent pairs on the panels had no breakpoint at all.

def test_b03_a_group_level_breakpoint_is_found(ref):
    pair = db.one(ref, """SELECT m.organism_id, b.agent_id
                          FROM breakpoint b
                          JOIN ast_group_member m USING (group_id)
                          WHERE b.organism_id IS NULL OR b.organism_id = ''
                          LIMIT 1""")
    assert pair, "no group-level breakpoint in the reference data to test with"
    found = engine.breakpoints_for(ref, pair["organism_id"], pair["agent_id"])
    assert found, (f"{pair['organism_id']} + {pair['agent_id']} has a breakpoint at group "
                   f"level and the engine returned none")


def test_b03_group_level_breakpoints_are_not_lost_in_bulk(ref):
    """The count, not one pair: a regression here is silent and large."""
    pairs = db.rows(ref, """SELECT DISTINCT m.organism_id, b.agent_id
                            FROM breakpoint b
                            JOIN ast_group_member m USING (group_id)
                            WHERE (b.organism_id IS NULL OR b.organism_id = '')
                            LIMIT 40""")
    missing = [p for p in pairs
               if not engine.breakpoints_for(ref, p["organism_id"], p["agent_id"])]
    assert not missing, f"{len(missing)} of {len(pairs)} group-level pairs returned nothing"


# ------------------------------------------------------------- B-02 --------
# "Undo the approval of this layer" deleted that table's approve rows from
# data/rule_audit.csv, so a signature could be made never to have happened.

def test_b02_withdrawing_an_approval_keeps_the_signature_on_the_record(tmp_path, monkeypatch):
    import shutil
    from db import approve_rows

    table = "collection_methods"
    csv_name = approve_rows.TABLES[table][0]
    for name in (csv_name, "rule_audit.csv"):
        shutil.copy(os.path.join(ROOT, "data", name), tmp_path / name)
    monkeypatch.setattr(approve_rows, "DATA", str(tmp_path))

    approve_rows.approve_table(table, "Tester (scientific officer)", "2026-12-17")
    _, after_approval = approve_rows._read("rule_audit.csv")
    approvals = [r for r in after_approval if r[0] == table and r[2] == "approve"]
    assert approvals, "nothing was signed, so there is no withdrawal to test"

    withdrawn = approve_rows.revoke_table(table, "Tester (scientific officer)",
                                          "2026-12-17", "the table was superseded")
    assert withdrawn
    _, after_withdrawal = approve_rows._read("rule_audit.csv")
    still_there = [r for r in after_withdrawal if r[0] == table and r[2] == "approve"]
    assert len(still_there) == len(approvals), \
        "the approval rows were removed from the audit file instead of being reversed"
    revocations = [r for r in after_withdrawal if r[0] == table and r[2] == "revoke"]
    assert len(revocations) == withdrawn, "a withdrawal has to leave its own audit row"
    assert all(r[3].strip() and r[7].strip() for r in revocations), \
        "every withdrawal names who withdrew it and why"


def test_b02_a_withdrawal_without_a_name_or_a_reason_is_refused(tmp_path, monkeypatch):
    import shutil
    from db import approve_rows

    table = "collection_methods"
    for name in (approve_rows.TABLES[table][0], "rule_audit.csv"):
        shutil.copy(os.path.join(ROOT, "data", name), tmp_path / name)
    monkeypatch.setattr(approve_rows, "DATA", str(tmp_path))

    with pytest.raises(ValueError):
        approve_rows.revoke_table(table, "", "2026-12-17", "a reason")
    with pytest.raises(ValueError):
        approve_rows.revoke_table(table, "Tester", "2026-12-17", "")


# ------------------------------------------------------------- B-05 --------
# reportable() printed an agent that was not on the organism's panel "as
# recorded", and never read work_ast.reported at all. Both are fail-open: a
# result the bench decided not to report reached the clinician.

def _a_case_with_an_isolate(ref, work):
    from ui import cases
    spec = db.one(ref, "SELECT * FROM specimen_master LIMIT 1")
    case_id = cases.create_case(work, {"accession": cases.next_accession(work),
                                       "specimen_id": spec["specimen_id"],
                                       "received_at": cases.now()}, [], "tester")
    isolate = cases.add_isolate(work, case_id, "", "iso", "tester")
    return case_id, isolate


def test_b05_an_agent_that_is_not_on_the_panel_is_not_printed(ref, work):
    case_id, isolate = _a_case_with_an_isolate(ref, work)
    results = [{"agent_id": "AB-999", "category": "S", "raw_value": "20", "reported": 1}]
    assert rules.reportable(ref, work, case_id, isolate, results, {}) == [], \
        "an agent with no panel row reached the report"
    held = rules.withheld(ref, work, isolate, results, {})
    assert len(held) == 1 and "panel" in held[0]["withheld_reason"]


def test_b05_an_agent_that_is_not_on_the_panel_can_still_be_released_by_name(ref, work):
    case_id, isolate = _a_case_with_an_isolate(ref, work)
    results = [{"agent_id": "AB-999", "category": "S", "raw_value": "20", "reported": 1}]
    rules.release_agent(work, case_id, isolate, "AB-999",
                        "requested by the treating physician", "Dr Ahmed")
    out = rules.reportable(ref, work, case_id, isolate, results, {})
    assert len(out) == 1 and "Dr Ahmed" in out[0]["report_note"], \
        "no rule in this engine is a dead end, including this one"


def test_b05_a_result_recorded_as_not_reported_is_not_printed(ref, work):
    case_id, isolate = _a_case_with_an_isolate(ref, work)
    row = db.one(ref, "SELECT * FROM v_organism_panel WHERE report_mode = 'routine' LIMIT 1")
    results = [{"agent_id": row["agent_id"], "category": "S", "raw_value": "20",
                "reported": 0}]
    by_agent = {row["agent_id"]: row}
    assert rules.reportable(ref, work, case_id, isolate, results, by_agent) == [], \
        "work_ast.reported = 0 was ignored"
    held = rules.withheld(ref, work, isolate, results, by_agent)
    assert len(held) == 1 and "not reported" in held[0]["withheld_reason"]


def test_b05_a_routine_reported_result_is_still_printed(ref, work):
    """The fix must not close the ordinary path."""
    case_id, isolate = _a_case_with_an_isolate(ref, work)
    row = db.one(ref, "SELECT * FROM v_organism_panel WHERE report_mode = 'routine' LIMIT 1")
    results = [{"agent_id": row["agent_id"], "category": "S", "raw_value": "20",
                "reported": 1}]
    assert len(rules.reportable(ref, work, case_id, isolate, results,
                                {row["agent_id"]: row})) == 1


# ------------------------------------------------------------- B-04 --------
# The report body was a text area: every engine decision could be typed around
# before the report was issued, and nothing recorded that it had been.

def test_b04_an_edited_report_is_recorded_against_a_name(ref, work):
    from ui import cases
    case_id, _ = _a_case_with_an_isolate(ref, work)
    generated = "Organism: Escherichia coli\n  Susceptibility:\n    Ampicillin   R"
    issued = generated.replace("    Ampicillin   R", "    Ampicillin   S")
    cases.save_report(work, case_id, issued, "Tester", generated_body=generated)

    edits = [e for e in cases.events(work, case_id) if e["step"] == "report_edited"]
    assert len(edits) == 1, "a hand edit to the report body left no audit entry"
    assert edits[0]["actor"] == "Tester"
    assert "Ampicillin" in edits[0]["detail"]
    report = cases.reports(work, case_id)[0]
    assert report["generated_body"] == generated, \
        "the generated text is not kept, so the edit cannot be checked later"


def test_b04_an_unedited_report_records_no_edit(ref, work):
    from ui import cases
    case_id, _ = _a_case_with_an_isolate(ref, work)
    body = "Organism: Escherichia coli"
    cases.save_report(work, case_id, body, "Tester", generated_body=body)
    assert [e for e in cases.events(work, case_id) if e["step"] == "report_edited"] == []


def test_b04_an_edited_report_cannot_be_issued_without_a_name(ref, work):
    from ui import cases
    case_id, _ = _a_case_with_an_isolate(ref, work)
    with pytest.raises(cases.ReleaseRefused):
        cases.save_report(work, case_id, "something else", "", generated_body="generated")


# ------------------------------------------------------------- B-16 --------
# An isolate whose identification is not confirmed printed the line "NOT
# REPORTED, confirmatory test outstanding" and its susceptibility table under it.

def test_b16_an_unconfirmed_isolate_carries_no_susceptibility(ref, work):
    case_id, isolate = _a_case_with_an_isolate(ref, work)
    row = db.one(ref, "SELECT * FROM v_organism_panel WHERE report_mode = 'routine' LIMIT 1")
    results = [{"agent_id": row["agent_id"], "category": "S", "raw_value": "20",
                "reported": 1}]
    by_agent = {row["agent_id"]: row}
    for state in sorted(rules.ID_STATES_WITHOUT_SUSCEPTIBILITY):
        assert rules.reportable(ref, work, case_id, isolate, results, by_agent, state) == [], \
            f"a susceptibility block was printed for an isolate that is {state}"
    held = rules.withheld(ref, work, isolate, results, by_agent, "needs_confirmation")
    assert len(held) == 1 and "confirmed" in held[0]["withheld_reason"]


def test_b16_a_confirmed_isolate_still_carries_its_susceptibility(ref, work):
    case_id, isolate = _a_case_with_an_isolate(ref, work)
    row = db.one(ref, "SELECT * FROM v_organism_panel WHERE report_mode = 'routine' LIMIT 1")
    results = [{"agent_id": row["agent_id"], "category": "S", "raw_value": "20",
                "reported": 1}]
    assert len(rules.reportable(ref, work, case_id, isolate, results,
                                {row["agent_id"]: row}, "confirmed")) == 1


def test_b16_the_report_page_gives_the_engine_the_identification_state():
    source = open(os.path.join(PAGES, "5_Report.py"), encoding="utf-8").read()
    assert 'panel_by_agent, iso["id_status"])' in source, \
        "the report page decides this itself again instead of asking the engine"


# ------------------------------------------------------------- B-17 --------
# The text and JSON downloads opened on the acknowledgement checkbox alone: no
# name, and no audit entry, although they leave the laboratory like a printed
# report does.

def test_b17_the_exports_need_a_name_and_leave_a_record():
    source = open(os.path.join(PAGES, "5_Report.py"), encoding="utf-8").read()
    assert "if open_gates and not (acknowledged and state.actor()):" in source, \
        "an export with open gates no longer requires a named person"
    exports = source[source.index("Download as text"):]
    assert exports.count("cases.log(") >= 2, \
        "a download and an export have to be written into the audit trail"
