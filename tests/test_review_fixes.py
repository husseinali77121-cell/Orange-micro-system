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
    assert 'panel_by_agent, iso["id_status"],' in source, \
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


# ------------------------------------------------------------- B-06 --------
# release.evaluate() marked every verdict override_allowed=True, so a name typed
# in the sidebar signed past gates that release_rule marks as never passable.

def _qc_result(work, qc_id, target_type, target_id, lot, run_at, outcome="pass",
               expiry=""):
    work.execute("""INSERT INTO work_qc_result
                    (qc_result_id, qc_id, target_type, target_id, run_at, run_by,
                     lot_number, expiry, outcome)
                    VALUES (?, ?, ?, ?, ?, 'tester', ?, ?, ?)""",
                 (f"QR-{qc_id}-{lot}-{run_at}", qc_id, target_type, target_id,
                  run_at, lot, expiry, outcome))
    work.commit()


def _a_case(ref, work):
    from ui import cases
    spec = db.one(ref, "SELECT * FROM specimen_master LIMIT 1")
    case_id = cases.create_case(work, {"accession": cases.next_accession(work),
                                       "specimen_id": spec["specimen_id"],
                                       "received_at": cases.now()}, [], "tester")
    return cases.case(work, case_id)


def test_b06_a_gate_the_table_forbids_overriding_is_not_marked_overridable(ref, work):
    from ui import release
    verdicts = release.evaluate(ref, work, _a_case(ref, work))
    by_gate = {v["gate"]: v for v in verdicts}
    forbidden = db.rows(ref, "SELECT gate FROM release_rule WHERE override_allowed = 0")
    assert forbidden, "the fixture data no longer marks any gate as non-overridable"
    for row in forbidden:
        v = by_gate.get(row["gate"])
        if v:
            assert v["override_allowed"] is False, \
                f"{row['gate']} is marked overridable although the table forbids it"


def test_b06_a_gate_the_table_allows_overriding_stays_overridable(ref, work):
    from ui import release
    by_gate = {v["gate"]: v for v in release.evaluate(ref, work, _a_case(ref, work))}
    for row in db.rows(ref, "SELECT gate FROM release_rule WHERE override_allowed = 1"):
        v = by_gate.get(row["gate"])
        if v:
            assert v["override_allowed"] is True, \
                f"{row['gate']} can no longer be signed past, which closes the bench"


# ------------------------------------------------------------- B-07 --------
# A gate in the `ask` state was answered by a click. The answer is now the
# answer: a written note and a named person, on the page.

def test_b07_an_ask_gate_needs_a_written_answer_and_a_name():
    source = open(os.path.join(PAGES, "7_Release.py"), encoding="utf-8").read()
    assert "disabled=not (note.strip() and state.actor())" in source, \
        "an open question is settled again by a click with nothing written"


def test_b07_a_block_that_cannot_be_overridden_offers_no_signature():
    source = open(os.path.join(PAGES, "7_Release.py"), encoding="utf-8").read()
    assert 'v["override_allowed"]' in source, \
        "the release page does not read override_allowed, so it signs past anything"


# ------------------------------------------------------------- B-09 --------
# qc_cover() matched any passing control on the target. 81 of 131 targets carry
# more than one scheduled control, so a growth control answered for an
# inhibition control that was never run.

def _two_controls(ref):
    row = db.one(ref, """SELECT target_type, target_id FROM qc_schedule
                         GROUP BY target_type, target_id HAVING count(*) > 1 LIMIT 1""")
    scheds = db.rows(ref, """SELECT * FROM qc_schedule
                             WHERE target_type = ? AND target_id = ?""",
                     (row["target_type"], row["target_id"]))
    return row["target_type"], row["target_id"], scheds


def test_b09_one_control_does_not_answer_for_another(ref, work):
    target_type, target_id, scheds = _two_controls(ref)
    lot = "L-1"
    _qc_result(work, scheds[0]["qc_id"], target_type, target_id, lot, "2026-12-17T08:00:00")
    out = rules.qc_cover(ref, work, target_type, target_id, lot, "2026-12-17T09:00:00")
    assert out.state == rules.BLOCK, \
        "a single control covered a target that has more than one scheduled"
    assert scheds[1]["qc_id"] in out.reason or scheds[1]["qc_id"] == out.rule_ref


def test_b09_every_scheduled_control_together_covers_the_target(ref, work):
    target_type, target_id, scheds = _two_controls(ref)
    lot = "L-1"
    for sched in scheds:
        _qc_result(work, sched["qc_id"], target_type, target_id, lot,
                   "2026-12-17T08:00:00")
    out = rules.qc_cover(ref, work, target_type, target_id, lot, "2026-12-17T09:00:00")
    assert out.state != rules.BLOCK, out.reason


# ------------------------------------------------------------- B-10 --------
# 179 of 212 scheduled controls are per lot or per shipment and carry no time
# window, so with no lot recorded the newest pass on any lot covered the work.

def _per_lot_target(ref):
    row = db.one(ref, """SELECT target_type, target_id FROM qc_schedule
                         WHERE frequency IN ('each_lot','each_shipment')
                         GROUP BY target_type, target_id HAVING count(*) = 1 LIMIT 1""")
    sched = db.one(ref, """SELECT * FROM qc_schedule
                           WHERE target_type = ? AND target_id = ?""",
                   (row["target_type"], row["target_id"]))
    return row["target_type"], row["target_id"], sched


def test_b10_a_pass_on_another_lot_does_not_cover_this_one(ref, work):
    target_type, target_id, sched = _per_lot_target(ref)
    _qc_result(work, sched["qc_id"], target_type, target_id, "OLD-LOT",
               "2026-12-17T08:00:00")
    out = rules.qc_cover(ref, work, target_type, target_id, "NEW-LOT",
                         "2026-12-17T09:00:00")
    assert out.state == rules.BLOCK and "lot" in out.reason.lower()


def test_b10_a_lot_that_was_never_recorded_is_not_covered(ref, work):
    target_type, target_id, sched = _per_lot_target(ref)
    _qc_result(work, sched["qc_id"], target_type, target_id, "ANY-LOT",
               "2026-12-17T08:00:00")
    out = rules.qc_cover(ref, work, target_type, target_id, "", "2026-12-17T09:00:00")
    assert out.state == rules.BLOCK and "not recorded" in out.reason, \
        "a control covered a lot that nobody wrote down"


def test_b10_the_control_on_the_lot_in_use_covers_it(ref, work):
    target_type, target_id, sched = _per_lot_target(ref)
    _qc_result(work, sched["qc_id"], target_type, target_id, "NEW-LOT",
               "2026-12-17T08:00:00")
    out = rules.qc_cover(ref, work, target_type, target_id, "NEW-LOT",
                         "2026-12-17T09:00:00")
    assert out.state != rules.BLOCK, out.reason


# ------------------------------------------------------------- B-11 --------
# work_ast.lot_number was written by the bench and read by nothing, so the AST
# panel's own lot was never put to QC.

def test_b11_every_target_carries_the_lot_it_was_used_on():
    source = open(os.path.join(ROOT, "ui", "release.py"), encoding="utf-8").read()
    tree = ast.parse(source)
    fn = next(n for n in ast.walk(tree)
              if isinstance(n, ast.FunctionDef) and n.name == "_targets_used")
    collected = [n for n in ast.walk(fn)
                 if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                 and n.func.attr == "append"]
    assert collected, "_targets_used collects nothing"
    for call in collected:
        assert isinstance(call.args[0], ast.Tuple) and len(call.args[0].elts) == 3, \
            "a target is collected without the lot it was used on"
    assert 'result["lot_number"]' in ast.get_source_segment(source, fn), \
        "the AST method's own lot is still not put to QC"


def test_b11_qc_cover_is_asked_about_that_lot():
    source = open(os.path.join(ROOT, "ui", "release.py"), encoding="utf-8").read()
    assert "for target_type, target_id, lot in targets:" in source
    assert "rules.qc_cover(ref, work, target_type, target_id, lot)" in source, \
        "the release gate asks about the target without saying which lot"


# ------------------------------------------------------------- B-15 --------
# Six identification states are allowed on an isolate and the release gate read
# one of them, so an isolate still in progress, stopped or referred passed.

def _case_with_isolates(ref, work, states):
    from ui import cases
    spec = db.one(ref, "SELECT * FROM specimen_master LIMIT 1")
    case_id = cases.create_case(work, {"accession": cases.next_accession(work),
                                       "specimen_id": spec["specimen_id"],
                                       "received_at": cases.now()}, [], "tester")
    for state in states:
        isolate_id = cases.add_isolate(work, case_id, "", "iso", "tester")
        work.execute("UPDATE work_isolate SET id_status = ? WHERE isolate_id = ?",
                     (state, isolate_id))
    work.commit()
    return cases.case(work, case_id)


def _id_gate(ref, work, case):
    from ui import release
    return next(v for v in release.evaluate(ref, work, case)
                if v["gate"] == "identification_confirmed")


@pytest.mark.parametrize("state", ["needs_confirmation", "in_progress"])
def test_b15_an_unfinished_identification_blocks_the_release(ref, work, state):
    assert _id_gate(ref, work, _case_with_isolates(ref, work, [state]))["state"] == "block", \
        f"an isolate in state {state} passed the identification gate"


@pytest.mark.parametrize("state", ["presumptive", "referred", "stopped"])
def test_b15_an_identification_that_stopped_short_asks_before_release(ref, work, state):
    verdict = _id_gate(ref, work, _case_with_isolates(ref, work, [state]))
    assert verdict["state"] == "ask", \
        f"an isolate in state {state} left the identification gate green"
    assert state.replace("_", " ") in verdict["detail"]


def test_b15_a_finished_identification_passes(ref, work):
    assert _id_gate(ref, work,
                    _case_with_isolates(ref, work, ["identified"]))["state"] == "pass"


# ------------------------------------------------------------- B-20 --------
# 29 of 37 reporting rules were never carried out, and the AST page listed all
# of them under the word "applied". Two things were missing: nothing resolved
# action_target, and nothing recorded a phenotype, so the 13 rules scoped to one
# could never match.

def test_b20_an_agent_target_resolves_to_that_agent(ref):
    assert rules.agents_in_target(ref, "AB-001") == {"AB-001"}


def test_b20_a_drug_class_target_resolves_to_every_agent_in_it(ref):
    agents = rules.agents_in_target(ref, "beta_lactam")
    expected = {r["agent_id"] for r in db.rows(
        ref, "SELECT agent_id FROM antimicrobial_master WHERE drug_class = 'beta_lactam'")}
    assert agents == expected and len(agents) > 5, \
        "a rule written against a drug class still names no agent"


def test_b20_a_subclass_and_a_flag_target_resolve_too(ref):
    assert rules.agents_in_target(ref, "cephalosporin_3"), "a subclass target names no agent"
    flagged = rules.agents_in_target(ref, "urinary_only")
    assert flagged == {r["agent_id"] for r in db.rows(
        ref, "SELECT agent_id FROM antimicrobial_master WHERE urinary_only = 1")}


def test_b20_an_empty_target_names_no_agent(ref):
    assert rules.agents_in_target(ref, "") == set()


def test_b20_a_phenotype_rule_is_in_force_only_once_it_is_confirmed(ref, work):
    from ui import cases
    rule = db.one(ref, """SELECT * FROM ast_reporting_rule
                          WHERE action = 'force_resistant' AND scope_type = 'phenotype'
                            AND action_target LIKE 'AB-%' LIMIT 1""")
    case_id, isolate_id = _a_case_with_an_isolate(ref, work)
    args = (ref, work, isolate_id, "", "", "")
    assert rule["ast_rule_id"] not in {i["rule"]["ast_rule_id"]
                                       for i in rules.reporting_actions(*args)}, \
        "a phenotype rule was in force with no phenotype recorded"

    cases.record_phenotype(work, case_id, isolate_id, rule["scope_value"],
                           "positive", "pending", "", "tester")
    assert rule["ast_rule_id"] not in {i["rule"]["ast_rule_id"]
                                       for i in rules.reporting_actions(*args)}, \
        "a positive screen was taken for a confirmation"

    cases.record_phenotype(work, case_id, isolate_id, rule["scope_value"],
                           "positive", "confirmed", "", "tester")
    in_force = {i["rule"]["ast_rule_id"]: i for i in rules.reporting_actions(*args)}
    assert rule["ast_rule_id"] in in_force, "a confirmed phenotype left its rule out of force"
    assert rule["action_target"] in in_force[rule["ast_rule_id"]]["agents"]


def test_b20_a_confirmed_phenotype_forces_the_category_on_the_report(ref, work):
    from ui import cases
    rule = db.one(ref, """SELECT * FROM ast_reporting_rule
                          WHERE action = 'force_resistant' AND scope_type = 'phenotype'
                            AND action_target LIKE 'AB-%' LIMIT 1""")
    agent_id = rule["action_target"]
    case_id, isolate_id = _a_case_with_an_isolate(ref, work)
    cases.record_phenotype(work, case_id, isolate_id, rule["scope_value"],
                           "positive", "confirmed", "", "tester")
    panel = {agent_id: {"agent_id": agent_id, "report_mode": "routine",
                        "cascade_trigger_en": "", "report_comment_en": ""}}
    results = [{"agent_id": agent_id, "category": "S", "raw_value": "22", "reported": 1}]
    out = rules.reportable(ref, work, case_id, isolate_id, results, panel, "identified",
                           "", "", "")
    assert len(out) == 1, "the result vanished instead of being reported resistant"
    assert out[0]["category"] == "R", \
        "a susceptible category reached the report although the phenotype forbids it"
    assert out[0]["measured_category"] == "S", "the measured value was lost"
    assert rule["ast_rule_id"] in out[0]["report_note"]


def test_b20_a_site_rule_holds_its_agent_off_the_report(ref, work):
    rule = db.one(ref, """SELECT * FROM ast_reporting_rule
                          WHERE action = 'suppress_agent' AND scope_type = 'specimen_group'
                            AND action_target LIKE 'AB-%' LIMIT 1""")
    agent_id = rule["action_target"]
    case_id, isolate_id = _a_case_with_an_isolate(ref, work)
    panel = {agent_id: {"agent_id": agent_id, "report_mode": "routine",
                        "cascade_trigger_en": "", "report_comment_en": ""}}
    results = [{"agent_id": agent_id, "category": "S", "raw_value": "22", "reported": 1}]
    assert rules.reportable(ref, work, case_id, isolate_id, results, panel, "identified",
                            "", "", rule["scope_value"]) == [], \
        f"{agent_id} was printed for a {rule['scope_value']} isolate"
    assert rules.reportable(ref, work, case_id, isolate_id, results, panel, "identified",
                            "", "", "other_site"), \
        "the suppression reached a site the rule says nothing about"


def test_b20_the_ast_page_no_longer_calls_every_rule_applied():
    source = open(os.path.join(PAGES, "4_AST.py"), encoding="utf-8").read()
    assert "applied: nothing is reported for this isolate" not in source, \
        "the page tells the technologist a rule was applied when it was not"
    assert "rules.reporting_actions(" in source, \
        "the page lists the rules without asking which are in force"


def test_b20_the_isolate_check_reads_group_scope_too():
    source = open(os.path.join(ROOT, "ui", "rules.py"), encoding="utf-8").read()
    body = source[source.index("def ast_for_isolate"):source.index("def agent_policy")]
    assert "scope_type = 'group'" in body, "a rule written against the AST group is skipped"
    assert "scope_type = 'all'" not in body, \
        "an all-scope rule read here would refuse every isolate in the laboratory"


# ------------------------------------------------------------- B-23 --------
# critical_due() read two of the four trigger types, so the 10 phenotype rules
# and the 2 stain rules could not be triggered by anything.

def test_b23_a_confirmed_phenotype_raises_its_telephone_call(ref, work):
    from ui import cases, release
    rule = db.one(ref, "SELECT * FROM critical_result WHERE trigger_type = 'phenotype' LIMIT 1")
    case = _a_case(ref, work)
    isolate_id = cases.add_isolate(work, case["case_id"], "", "iso", "tester")
    assert rule["crit_id"] not in {c["crit_id"] for c in release.critical_due(ref, work, case)}
    cases.record_phenotype(work, case["case_id"], isolate_id, rule["trigger_value"],
                           "positive", "confirmed", "", "tester")
    assert rule["crit_id"] in {c["crit_id"] for c in release.critical_due(ref, work, case)}, \
        "a confirmed phenotype on the critical list raised no call"


def test_b23_a_positive_stain_raises_its_telephone_call(ref, work):
    from ui import cases, release
    rule = db.one(ref, "SELECT * FROM critical_result WHERE trigger_type = 'stain' LIMIT 1")
    case = _a_case(ref, work)
    isolate_id = cases.add_isolate(work, case["case_id"], "", "iso", "tester")
    cases.add_id_step(work, isolate_id, "", rule["trigger_value"], "negative", "", "tester")
    assert rule["crit_id"] not in {c["crit_id"] for c in release.critical_due(ref, work, case)}, \
        "a stain read as negative raised a call"
    cases.add_id_step(work, isolate_id, "", rule["trigger_value"],
                      "gram positive cocci seen", "", "tester")
    assert rule["crit_id"] in {c["crit_id"] for c in release.critical_due(ref, work, case)}, \
        "organisms seen on a sterile site stain raised no call"


def test_b23_an_unfinished_phenotype_workup_blocks_the_release(ref, work):
    from ui import cases, release
    case = _a_case(ref, work)
    isolate_id = cases.add_isolate(work, case["case_id"], "", "iso", "tester")
    work.execute("UPDATE work_isolate SET id_status = 'identified' WHERE isolate_id = ?",
                 (isolate_id,))
    pheno = db.one(ref, "SELECT phenotype_id FROM resistance_phenotype LIMIT 1")
    cases.record_phenotype(work, case["case_id"], isolate_id, pheno["phenotype_id"],
                           "positive", "not_done", "", "tester")
    gate = next(v for v in release.evaluate(ref, work, case)
                if v["gate"] == "phenotype_workup_complete")
    assert gate["state"] == "block", \
        "a phenotype screened positive and never confirmed passed the release gate"


# ------------------------------------------------------------- B-13 --------
# save_ast deleted the previous row before writing the new one, so a corrected
# value left nothing behind: no earlier reading, no time, no name. It is also
# called while the page renders, so every interaction rewrote every row.

def test_b13_a_corrected_reading_keeps_the_one_it_replaced(ref, work):
    from ui import cases
    case_id, isolate_id = _a_case_with_an_isolate(ref, work)
    cases.save_ast(work, case_id, isolate_id, "P-1", "AB-001", "disk_diffusion",
                   "22", "S", "BP-1", "first reader", 1, "")
    cases.save_ast(work, case_id, isolate_id, "P-1", "AB-001", "disk_diffusion",
                   "12", "R", "BP-1", "second reader", 1, "")
    standing = cases.ast_results(work, isolate_id)
    assert len(standing) == 1 and standing[0]["category"] == "R", \
        "the reading that stands is not the newest one"
    history = cases.ast_history(work, isolate_id, "AB-001")
    assert len(history) == 2, "the corrected reading was deleted instead of superseded"
    old = [h for h in history if h["superseded_at"]]
    assert len(old) == 1 and old[0]["raw_value"] == "22"
    assert old[0]["superseded_by"] == "second reader", \
        "nobody is named against the correction"


def test_b13_the_correction_is_written_into_the_audit_trail(ref, work):
    from ui import cases
    case_id, isolate_id = _a_case_with_an_isolate(ref, work)
    cases.save_ast(work, case_id, isolate_id, "P-1", "AB-001", "disk_diffusion",
                   "22", "S", "BP-1", "first reader", 1, "")
    cases.save_ast(work, case_id, isolate_id, "P-1", "AB-001", "disk_diffusion",
                   "12", "R", "BP-1", "second reader", 1, "")
    changes = [e for e in cases.events(work, case_id) if e["step"] == "ast_changed"]
    assert len(changes) == 1, "a changed susceptibility result left no event"
    assert "'S' to 'R'" in changes[0]["detail"] and "second reader" in changes[0]["actor"]


def test_b13_saving_the_same_reading_again_changes_nothing(ref, work):
    from ui import cases
    case_id, isolate_id = _a_case_with_an_isolate(ref, work)
    first = cases.save_ast(work, case_id, isolate_id, "P-1", "AB-001", "disk_diffusion",
                           "22", "S", "BP-1", "reader", 1, "")
    for _ in range(4):  # the page calls this on every rerun
        again = cases.save_ast(work, case_id, isolate_id, "P-1", "AB-001", "disk_diffusion",
                               "22", "S", "BP-1", "reader", 1, "")
        assert again == first
    assert len(cases.ast_history(work, isolate_id, "AB-001")) == 1, \
        "rendering the page rewrote the result"
    assert [e for e in cases.events(work, case_id) if e["step"] == "ast_changed"] == []


# ------------------------------------------------------------- B-12 --------
# "Go back one step" deleted the identification step outright: a test done on a
# patient's isolate disappeared on one click, with no name and no reason.

def test_b12_a_withdrawn_step_is_kept_with_a_name_and_a_reason(ref, work):
    from ui import cases
    case_id, isolate_id = _a_case_with_an_isolate(ref, work)
    cases.add_id_step(work, isolate_id, "ND-1", "IDT-001", "gram positive cocci", "", "tester")
    step = cases.id_steps(work, isolate_id)[0]
    cases.withdraw_id_step(work, case_id, step["step_id"], "wrong tube", "Dr Ahmed")
    assert cases.id_steps(work, isolate_id) == [], "the step still stands"
    gone = cases.withdrawn_id_steps(work, isolate_id)
    assert len(gone) == 1, "the step was deleted instead of withdrawn"
    assert gone[0]["withdrawn_by"] == "Dr Ahmed" and gone[0]["withdrawn_why"] == "wrong tube"
    assert gone[0]["result"] == "gram positive cocci", "the reading itself was lost"
    assert [e for e in cases.events(work, case_id) if e["step"] == "id_step_withdrawn"]


def test_b12_a_step_is_not_withdrawn_without_a_name_or_a_reason(ref, work):
    from ui import cases
    case_id, isolate_id = _a_case_with_an_isolate(ref, work)
    cases.add_id_step(work, isolate_id, "ND-1", "IDT-001", "cocci", "", "tester")
    step = cases.id_steps(work, isolate_id)[0]
    for why, who in (("", "Dr Ahmed"), ("wrong tube", "")):
        with pytest.raises(ValueError):
            cases.withdraw_id_step(work, case_id, step["step_id"], why, who)
    assert len(cases.id_steps(work, isolate_id)) == 1, "the step went anyway"


def test_b12_no_page_deletes_a_recorded_step_or_result():
    for name in sorted(os.listdir(PAGES)):
        if not name.endswith(".py"):
            continue
        source = open(os.path.join(PAGES, name), encoding="utf-8").read()
        assert "DELETE FROM work_" not in source, \
            f"{name} deletes a record of work instead of superseding it"
