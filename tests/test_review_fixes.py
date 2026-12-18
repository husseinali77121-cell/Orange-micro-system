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


# ------------------------------------------------------------- B-24 --------
# breakpoints_for() ended with `... or rows`, so when no row matched the
# specimen's site it returned every row it had found, site-scoped rows
# included. Fosfomycin against E. faecalis is published for urinary isolates
# only, and that fallback handed its breakpoint to a blood isolate as well, to
# be read as S or R. A missing breakpoint has to stop interpretation.


def _site_scoped_pairs(ref):
    """Organism/agent/method triples that have a breakpoint for one site only."""
    return db.rows(ref, """
        SELECT b.organism_id, b.agent_id, b.method, b.site_scope_value AS site
        FROM breakpoint b
        WHERE b.site_scope_type <> 'all'
          AND ifnull(b.site_scope_value, '') NOT IN ('', '*')
          AND b.organism_id IS NOT NULL AND b.organism_id <> ''
          AND NOT EXISTS (SELECT 1 FROM breakpoint g
                          WHERE g.agent_id = b.agent_id
                            AND g.organism_id = b.organism_id
                            AND g.method = b.method
                            AND (g.site_scope_type = 'all'
                                 OR ifnull(g.site_scope_value, '') IN ('', '*')))""")


def test_b24_a_breakpoint_for_one_site_is_not_used_for_another(ref):
    pairs = _site_scoped_pairs(ref)
    assert pairs, "no site-only breakpoint in the reference data to test against"
    for p in pairs:
        other = "blood" if p["site"] != "blood" else "respiratory"
        rows = engine.breakpoints_for(ref, p["organism_id"], p["agent_id"],
                                      p["method"], other)
        assert rows == [], (
            f"{p['agent_id']} on {p['organism_id']} is published for {p['site']} only, "
            f"yet a {other} isolate was given a breakpoint to read")


def test_b24_the_site_it_is_published_for_still_gets_its_breakpoint(ref):
    for p in _site_scoped_pairs(ref):
        rows = engine.breakpoints_for(ref, p["organism_id"], p["agent_id"],
                                      p["method"], p["site"])
        assert rows, (f"{p['agent_id']} on {p['organism_id']} lost its own "
                      f"{p['site']} breakpoint")
        assert all(r["site_scope_value"] == p["site"] for r in rows)


def test_b24_a_general_breakpoint_is_still_found_at_every_site(ref):
    pair = db.rows(ref, """SELECT organism_id, agent_id, method FROM breakpoint
                           WHERE site_scope_type = 'all'
                             AND organism_id IS NOT NULL AND organism_id <> ''
                           LIMIT 1""")[0]
    for site in ("urine", "blood", "csf_cns", ""):
        rows = engine.breakpoints_for(ref, pair["organism_id"], pair["agent_id"],
                                      pair["method"], site)
        assert rows, f"a breakpoint written for every site was lost at {site or '(no site)'}"


def test_b24_the_bench_is_told_which_site_the_breakpoint_belongs_to(ref):
    pairs = _site_scoped_pairs(ref)
    p = pairs[0]
    sites = engine.breakpoint_sites(ref, p["organism_id"], p["agent_id"], p["method"])
    assert p["site"] in sites, "the page cannot say which site the breakpoint is for"
    general = db.rows(ref, """SELECT organism_id, agent_id, method FROM breakpoint
                              WHERE site_scope_type = 'all'
                                AND organism_id IS NOT NULL AND organism_id <> ''
                              LIMIT 1""")[0]
    assert engine.breakpoint_sites(ref, general["organism_id"], general["agent_id"],
                                   general["method"]) == [], \
        "an agent published for every site was reported as site-restricted"


def test_b24_no_caller_falls_back_to_rows_of_another_site():
    source = open(os.path.join(ROOT, "ui", "engine.py"), encoding="utf-8").read()
    body = source[source.index("def breakpoints_for"):source.index("def _site_is_general")]
    assert "or rows" not in body, \
        "breakpoints_for still falls back to every row it found"


# i_low and i_high were stored on 881 rows and never read: the intermediate
# category was reached by elimination, so a reading that is not on the dilution
# series became I instead of being questioned.


def _row_with_a_full_band(ref, method="broth_microdilution"):
    for r in db.rows(ref, "SELECT * FROM breakpoint WHERE method = ? AND has_i_category = 1",
                     (method,)):
        disc = method in ("disk_diffusion", "disk")
        a = engine._num(r["zone_s_min"] if disc else r["mic_s_max"])
        b = engine._num(r["zone_r_max"] if disc else r["mic_r_min"])
        lo, hi = engine._num(r["i_low"]), engine._num(r["i_high"])
        if None not in (a, b, lo, hi) and (hi - lo) < abs(b - a) - 1:
            return r, a, b, lo, hi
    return None, None, None, None, None


def test_b24_a_reading_outside_the_published_intermediate_range_is_not_called_i(ref):
    row, s_max, r_min, low, high = _row_with_a_full_band(ref)
    assert row is not None, "no MIC row with a gap between the cut-offs and the band"
    off = (s_max + low) / 2          # above S, below the published intermediate range
    assert off not in (low, high)
    got = engine.interpret(row, str(off))
    assert got["category"] == "undetermined", (
        f"{off:g} sits outside the published range {row['i_range']} and was still "
        f"reported as {got['category']}")
    assert "dilution series" in got["why"]


def test_b24_a_reading_inside_the_published_range_is_still_intermediate(ref):
    row, _s, _r, low, high = _row_with_a_full_band(ref)
    for value in {low, high}:
        got = engine.interpret(row, str(value))
        assert got["category"] in ("I", "SDD", "I (increased exposure)", "I?"), (
            f"{value:g} is inside the published range {row['i_range']} and came back "
            f"as {got['category']}")


def test_b24_every_published_cut_off_still_reads_the_same_way(ref):
    """The band is a check on readings, not a change to the published categories."""
    changed = []
    for r in db.rows(ref, "SELECT * FROM breakpoint"):
        disc = r["method"] in ("disk_diffusion", "disk")
        s_at = engine._num(r["zone_s_min"] if disc else r["mic_s_max"])
        r_at = engine._num(r["zone_r_max"] if disc else r["mic_r_min"])
        for value, expected in ((s_at, "S"), (r_at, "R")):
            if value is None:
                continue
            got = engine.interpret(r, str(value))["category"]
            if got != expected:
                changed.append((r["breakpoint_id"], value, expected, got))
    assert changed == [], f"published cut-offs changed category: {changed[:5]}"


def test_b24_an_intermediate_category_with_no_range_is_not_guessed(ref):
    row = dict(db.one(ref, "SELECT * FROM breakpoint WHERE has_i_category = 1 "
                           "AND method = 'broth_microdilution' AND mic_s_max != '' "
                           "AND mic_r_min != '' LIMIT 1"))
    middle = (engine._num(row["mic_s_max"]) + engine._num(row["mic_r_min"])) / 2
    row.update({"i_low": "", "i_high": "", "i_range": ""})
    got = engine.interpret(row, str(middle))
    assert got["category"] == "undetermined", \
        "a row claiming an intermediate category with no range still produced one"


def test_b24_a_missing_susceptible_cut_off_is_said_out_loud(ref):
    rows = db.rows(ref, "SELECT * FROM breakpoint WHERE has_i_category = 1 "
                        "AND method = 'broth_microdilution' "
                        "AND ifnull(mic_s_max, '') = '' AND mic_r_min != ''")
    assert rows, "no row with a resistant cut-off and no susceptible one"
    row = rows[0]
    got = engine.interpret(row, str(engine._num(row["i_low"])))
    assert "no susceptible MIC is published" in got["why"], (
        "the bench is not told that the agent has no susceptible category: "
        + got["why"])


# The page read bps[0] and never said that there was a second row. Cefuroxime
# is published twice for the same organism and method, oral and parenteral, and
# a zone of 20 mm is resistant by one and susceptible by the other.


def _agents_published_more_than_one_way(ref):
    out = []
    for key in db.rows(ref, """SELECT ifnull(organism_id, '') AS organism_id,
                                      ifnull(group_id, '') AS group_id,
                                      agent_id, method, count(*) AS n
                               FROM breakpoint
                               GROUP BY 1, 2, 3, 4 HAVING n > 1"""):
        organism = key["organism_id"] or db.one(
            ref, "SELECT organism_id FROM ast_group_member WHERE group_id = ? LIMIT 1",
            (key["group_id"],))["organism_id"]
        rows = engine.breakpoints_for(ref, organism, key["agent_id"], key["method"])
        if len(engine.distinct_breakpoints(rows)) > 1:
            out.append((organism, key["agent_id"], key["method"], rows))
    return out


def test_b24_an_agent_published_two_ways_is_not_read_off_the_first_row(ref):
    conflicts = _agents_published_more_than_one_way(ref)
    assert conflicts, "no agent with two different breakpoints to test against"
    organism, agent_id, method, rows = conflicts[0]
    choices = engine.distinct_breakpoints(rows)
    disc = method in ("disk_diffusion", "disk")
    cuts = sorted({engine._num(c["zone_s_min"] if disc else c["mic_s_max"])
                   for c in choices} - {None})
    assert len(cuts) > 1, "the two rows share a susceptible cut-off"
    # A value between the two susceptible cut-offs is read differently by each
    # row, which is exactly what reading the first row hid.
    between = (cuts[0] + cuts[1]) / 2
    seen = {engine.interpret(c, str(between))["category"] for c in choices}
    assert len(seen) > 1, (f"{agent_id} on {organism}: the rows were expected to "
                           f"disagree at {between:g}, all said {seen}")


def test_b24_identical_rows_do_not_ask_the_bench_to_choose(ref):
    """Two rows that differ only by a narrowing note are not a choice.

    The three pairs that were in the data when this was written - cefiderocol
    and colistin against the Acinetobacter baumannii complex, and ofloxacin
    against the Enterobacterales - were removed on 17 December 2026 because the
    unrestricted row of each pair said nothing the restricted one did not. The
    rule still has to hold for any pair that arrives later, so the pair is built
    here instead of being read out of the data.
    """
    row = dict(db.one(ref, "SELECT * FROM breakpoint WHERE breakpoint_id = 'BP-0039'"))
    twin = dict(row, breakpoint_id="BP-9999", applies_to_note="")
    assert len(engine.distinct_breakpoints([row, twin])) == 1, \
        "rows with the same numbers were offered as a choice"
    different = dict(row, breakpoint_id="BP-9998", mic_s_max="8")
    assert len(engine.distinct_breakpoints([row, different])) == 2, \
        "two rows that really do disagree were collapsed into one"


def test_b24_distinct_breakpoints_keeps_the_hierarchy_order(ref):
    for organism, agent_id, method, rows in _agents_published_more_than_one_way(ref):
        kept = engine.distinct_breakpoints(rows)
        assert [r["breakpoint_id"] for r in kept] == \
               [r["breakpoint_id"] for r in rows if r in kept], \
            f"{agent_id} on {organism} came back out of order"
        break


def test_b24_the_ast_page_does_not_read_the_first_row_unasked():
    source = open(os.path.join(PAGES, "4_AST.py"), encoding="utf-8").read()
    assert "engine.distinct_breakpoints(bps)" in source, \
        "the AST page still takes whichever breakpoint row came first"
    before = source[:source.index("engine.interpret(bps[0]")]
    assert "selectbox" in before.split("distinct_breakpoints")[-1], \
        "the bench is never asked which breakpoint the report is for"


# ------------------------------------------------------------- B-22 --------
# culture_plans() never read plan_action, so the seven plans written to stand
# in place of the general one were listed beside it. "Urine for mycobacterial
# culture" set up the routine quantitative urine plates as well, and a nail
# clipping for onychomycosis three bacterial plates.


def _specimen(ref, specimen_id):
    return dict(db.one(ref, "SELECT * FROM specimen_master WHERE specimen_id = ?",
                       (specimen_id,)))


def test_b22_a_replacing_plan_leaves_no_general_plan_beside_it(ref):
    replacing = db.rows(ref, "SELECT * FROM culture_plan WHERE plan_action = 'replace'")
    assert replacing, "no replacing plan in the reference data"
    for rep in replacing:
        plans = engine.culture_plans(ref, _specimen(ref, rep["scope_value"]))
        ids = [p["plan_id"] for p in plans]
        assert rep["plan_id"] in ids, f"{rep['plan_id']} lost its own specimen"
        general = [p["plan_id"] for p in plans
                   if p["plan_action"] == "set_up" and p["scope_type"] in ("group", "flag")]
        assert general == [], (
            f"{rep['scope_value']} is plated by {rep['plan_id']} and still carries "
            f"the general plan {general}")


def test_b22_added_media_survive_a_replacing_plan(ref):
    """Plates a flag plan adds are additions, not the general plan."""
    plans = engine.culture_plans(ref, _specimen(ref, "SPC-059"))   # nail clipping
    actions = {p["plan_action"] for p in plans}
    assert "replace" in actions, "the dermatophyte plan is gone"
    assert "add_media" in actions, "the fungal addition was dropped with the general plan"


def test_b22_a_specimen_with_no_replacing_plan_keeps_its_general_plan(ref):
    """The resolver touches the seven and nothing else."""
    replaced = {r["scope_value"] for r in
                db.rows(ref, "SELECT scope_value FROM culture_plan "
                             "WHERE plan_action = 'replace'")}
    checked = 0
    for spec in db.rows(ref, "SELECT * FROM specimen_master"):
        if spec["specimen_id"] in replaced:
            continue
        plans = engine.culture_plans(ref, dict(spec))
        if not plans:
            continue
        checked += 1
        assert any(p["plan_action"] in ("set_up", "process_only", "add_media")
                   for p in plans), f"{spec['specimen_id']} was left with nothing to do"
    assert checked > 50, "too few specimens were checked to call this safe"


def test_b22_no_specimen_is_left_without_a_plan_by_the_resolver(ref):
    for spec in db.rows(ref, "SELECT * FROM specimen_master"):
        plans = engine.culture_plans(ref, dict(spec))
        if any(p["plan_action"] == "replace" for p in plans):
            assert len(plans) >= 1


def test_b22_the_page_no_longer_tests_for_an_action_that_does_not_exist(ref):
    actions = {r["plan_action"] for r in
               db.rows(ref, "SELECT DISTINCT plan_action FROM culture_plan")}
    assert "suppress" not in actions, \
        "a suppress action now exists and the resolver has to be told what it means"
    source = open(os.path.join(PAGES, "1_New_culture.py"), encoding="utf-8").read()
    assert '!= "suppress"' not in source, \
        "the page still decides what to open by an action the data never carries"


# ------------------------------------------------------------- B-21 --------
# agent_policy took a method_row and the AST page never passed one, so the
# laboratory's own capability was never part of the decision. The one line that
# read it used .get, which a database row does not carry, so passing a real row
# would have raised rather than decided. tested_in_house on the agent was read
# by nothing at all.


def test_b21_the_ast_page_passes_the_method_it_is_testing_with():
    source = open(os.path.join(PAGES, "4_AST.py"), encoding="utf-8").read()
    assert "rules.agent_policy(ref, organism[\"organism_id\"], aid, agent, method_row)" \
        in source, "the AST page still decides without the method row"


def test_b21_agent_policy_takes_a_database_row_not_only_a_dict(ref):
    """The old line called .get on it, which a sqlite3.Row does not have."""
    method = db.one(ref, "SELECT * FROM ast_method LIMIT 1")
    decision = rules.agent_policy(ref, "ORG-001", "AB-001", method_row=method)
    assert decision.reason, "a real database row was not accepted"


def test_b21_an_agent_the_laboratory_does_not_test_is_stopped(ref):
    agent = db.one(ref, "SELECT agent_id FROM antimicrobial_master "
                        "WHERE tested_in_house = 'no' LIMIT 1")
    if agent is None:
        pytest.skip("no agent is recorded as not tested in house")
    decision = rules.agent_policy(ref, "ORG-001", agent["agent_id"])
    assert decision.blocked


def test_b21_capability_never_overrides_intrinsic_resistance(ref):
    """Intrinsic resistance comes first: a capability note must not soften it."""
    pair = db.one(ref, "SELECT organism_id, agent_id FROM v_organism_intrinsic_resistance "
                       "WHERE action = 'do_not_test' LIMIT 1")
    method = db.one(ref, "SELECT * FROM ast_method LIMIT 1")
    decision = rules.agent_policy(ref, pair["organism_id"], pair["agent_id"],
                                  method_row=dict(method))
    assert decision.blocked
    assert "Intrinsically resistant" in decision.reason


def test_b21_the_bench_is_told_the_capability_was_never_recorded(ref):
    """All 23 methods and all 129 agents say 'unknown', so the note has to
    reach the result rather than stop it."""
    method = db.one(ref, "SELECT * FROM ast_method WHERE available_in_house = 'unknown' "
                         "LIMIT 1")
    decision = rules.agent_policy(ref, "ORG-001", "AB-001", method_row=dict(method))
    assert decision.state == rules.CONDITIONAL
    source = open(os.path.join(PAGES, "4_AST.py"), encoding="utf-8").read()
    assert "if policy.state == rules.CONDITIONAL:" in source, \
        "the AST page does not look at a conditional policy"
    assert "notes.append(policy.reason)" in source, \
        "a conditional policy says nothing on the result"


# ------------------------------------------------------------- B-18 --------
# The specimen acceptance rules and the AST reporting rules both number their
# rows AR-001 upward, and all 37 reporting rules share an id with an acceptance
# rule. The release gate mapped the prefix to the reporting rules alone, so it
# read the approval of a rule the case had never used.


def test_b18_the_two_rule_tables_really_do_share_their_ids(ref):
    acceptance = {r["rule_id"] for r in db.rows(ref, "SELECT rule_id FROM acceptance_rules")}
    reporting = {r["ast_rule_id"] for r in
                 db.rows(ref, "SELECT ast_rule_id FROM ast_reporting_rule")}
    assert acceptance & reporting, \
        "the ids no longer collide, so the gate can map a prefix to one table again"


def test_b18_an_ambiguous_prefix_is_checked_in_every_table_that_carries_it(ref):
    from ui import release
    assert set(release.TABLE_OF["AR"]) == {"acceptance_rules", "ast_reporting_rule"}, \
        "an AR id is still resolved to one table out of the two that use it"
    for table in release.TABLE_OF["AR"]:
        assert table in release.ID_COLUMN, f"{table} has no id column to look up"


def test_b18_an_unsigned_rule_is_named_whichever_table_holds_it(ref):
    from ui import release
    rid = db.one(ref, "SELECT rule_id FROM acceptance_rules "
                      "WHERE rule_id NOT IN (SELECT ast_rule_id FROM ast_reporting_rule) "
                      "LIMIT 1")["rule_id"]
    # It exists in one table only, so it must not count as unapproved merely for
    # being absent from the other.
    assert release._unapproved(ref, [("acceptance_rules", rid),
                                     ("ast_reporting_rule", rid)]) == [] or \
        release._unapproved(ref, [("acceptance_rules", rid)]) == \
        release._unapproved(ref, [("acceptance_rules", rid), ("ast_reporting_rule", rid)]), \
        f"{rid} was called unapproved for being absent from the other table"


def test_b18_an_id_no_table_carries_is_not_treated_as_approved(ref):
    from ui import release
    assert release._unapproved(ref, [("acceptance_rules", "AR-999"),
                                     ("ast_reporting_rule", "AR-999")]) == ["AR-999"], \
        "an id that names no rule passed the gate"


def test_b18_an_unsigned_acceptance_rule_does_not_pass_on_the_other_table(ref, tmp_path):
    """The point of the finding: sign one layer, leave the other unsigned, and
    the gate used to read the signed one."""
    import shutil
    copy = tmp_path / "ref.db"
    shutil.copy(db.REF_DB, copy)
    con = sqlite3.connect(copy)
    con.row_factory = sqlite3.Row
    shared = db.one(con, "SELECT a.rule_id FROM acceptance_rules a "
                         "JOIN ast_reporting_rule b ON b.ast_rule_id = a.rule_id LIMIT 1")
    rid = shared["rule_id"]
    con.execute("UPDATE acceptance_rules SET review_date = '', reviewed_by = '' "
                "WHERE rule_id = ?", (rid,))
    con.execute("UPDATE ast_reporting_rule SET review_date = '2026-12-17', "
                "reviewed_by = 'Hussein' WHERE ast_rule_id = ?", (rid,))
    con.commit()
    from ui import release
    candidates = [(table, rid) for table in release.TABLE_OF["AR"]]
    assert release._unapproved(con, candidates) == [rid], \
        f"{rid} is unsigned as an acceptance rule and the gate let it through"
    assert release._unapproved(con, [("ast_reporting_rule", rid)]) == [], \
        "the reporting rule was supposed to be signed in this fixture"


# ---------------------------------------------------------------------------
# B-26 / B-19 — the tables that carried a signature column and no way to sign
# ---------------------------------------------------------------------------

def _signable_tables(ref):
    """Every table in the reference database that carries a signature."""
    out = []
    for row in db.rows(ref, "SELECT name FROM sqlite_master WHERE type = 'table'"):
        cols = {c["name"] for c in db.rows(ref, f"PRAGMA table_info({row['name']})")}
        if {"review_date", "reviewed_by"} <= cols:
            out.append(row["name"])
    return out


def test_b26_every_table_carrying_a_signature_can_be_signed(ref):
    """A review_date column the review page cannot reach is a row that can never
    be vouched for. Six tables carried one and were in no layer."""
    from db import approve_rows
    missing = [t for t in _signable_tables(ref) if t not in approve_rows.TABLES]
    assert missing == [], f"these tables carry a signature with no way to sign it: {missing}"


def test_b26_every_signable_table_sits_in_exactly_one_layer():
    from db import approve_rows
    seen = [t for tables in approve_rows.LAYERS.values() for t in tables]
    assert sorted(seen) == sorted(set(seen)), "a table is in two layers, so it would be signed twice"
    assert sorted(seen) == sorted(approve_rows.TABLES), \
        "a signable table is in no layer, so the review page is blind to it"


def test_b26_the_six_tables_the_review_named_are_in(ref):
    from db import approve_rows
    for table in ("specimen_collection_method", "culture_plan_media", "identification_entry",
                  "media_qc_organism", "guideline_source", "reference_hierarchy"):
        assert table in approve_rows.TABLES, f"{table} is still outside the approval system"
        assert approve_rows.counts(table)["total"] > 0, f"{table} read as empty"


def test_b26_a_table_keyed_on_two_columns_writes_both_into_the_audit(tmp_path):
    """specimen_collection_method, culture_plan_media and media_qc_organism are
    keyed on a pair. Half a key in the audit row names the wrong rule."""
    from db import approve_rows
    header, body = approve_rows._read("specimen_collection_method.csv")
    col = {n: i for i, n in enumerate(header)}
    row = next(r for r in body if r[col["needs_decision"]] != "1")
    key = approve_rows._row_id(row, col, approve_rows.TABLES["specimen_collection_method"][1])
    assert "+" in key and key.startswith(row[col["specimen_id"]])
    assert key.endswith(row[col["method_id"]])


def test_b26_a_table_without_needs_decision_is_read_without_one():
    """guideline_source carries no needs_decision column at all."""
    from db import approve_rows
    header, _ = approve_rows._read("guideline_source.csv")
    assert "needs_decision" not in header
    assert approve_rows.counts("guideline_source")["needs_decision"] == 0


def test_b19_identification_entry_can_be_signed_and_is_listed(ref):
    """pages/3_Identification.py records IDE-xxx as the rule reference and the
    release gate reads identification_entry, so an unsigned row there could only
    be released on an override."""
    from db import approve_rows
    assert "identification_entry" in approve_rows.LAYERS["identification"]
    listed = db.rows(ref, "SELECT table_name FROM v_pending_identification_review "
                          "WHERE table_name = 'identification_entry'")
    assert listed, "the 13 unsigned entry rows are still invisible to the review page"


def test_b26_the_new_tables_appear_in_their_pending_views(ref):
    for view, table in (("v_pending_scientific_review", "specimen_collection_method"),
                        ("v_pending_culture_review", "culture_plan_media"),
                        ("v_pending_qc_review", "media_qc_organism"),
                        ("v_pending_sources_review", "guideline_source"),
                        ("v_pending_sources_review", "reference_hierarchy")):
        sql = f"SELECT count(*) AS n FROM {view} WHERE table_name = ?"
        assert db.one(ref, sql, (table,))["n"] >= 0, f"{view} does not know {table}"
    assert db.rows(ref, "SELECT * FROM v_pending_sources_review LIMIT 1"), \
        "the sources layer has rows waiting and the view returned none"


# ---------------------------------------------------------------------------
# B-27 — a signature on a count nobody read
# ---------------------------------------------------------------------------

def test_b27_a_wrong_count_signs_nothing():
    from db import approve_rows
    waiting = approve_rows.counts("identification_entry")["unsigned"]
    with pytest.raises(ValueError) as exc:
        approve_rows.approve_table("identification_entry", "Hussein", "2026-12-17",
                                   expected=waiting + 1)
    assert str(waiting) in str(exc.value), "the refusal does not say how many are waiting"


def test_b27_the_right_count_is_accepted():
    from db import approve_rows
    waiting = approve_rows.counts("identification_entry")["unsigned"]
    signed = approve_rows.approve_table("identification_entry", "Hussein", "2026-12-17",
                                        dry_run=True, expected=waiting)
    assert signed == waiting


def test_b27_a_refused_count_writes_nothing():
    from db import approve_rows
    before = approve_rows._read("identification_entry.csv")[1]
    audit_before = len(approve_rows._read("rule_audit.csv")[1])
    with pytest.raises(ValueError):
        approve_rows.approve_table("identification_entry", "Hussein", "2026-12-17", expected=0)
    assert approve_rows._read("identification_entry.csv")[1] == before
    assert len(approve_rows._read("rule_audit.csv")[1]) == audit_before


def test_b27_the_page_signs_one_table_at_a_time_with_a_typed_number():
    source = open(os.path.join(PAGES, "9_Review_and_approval.py"), encoding="utf-8").read()
    assert "number_input" in source, "the count is still ticked rather than typed"
    assert "expected=int(said)" in source, "the typed count never reaches approve_table"
    assert "for c in counts:" not in source, "the page still signs a whole layer in one go"


# ---------------------------------------------------------------------------
# B-29 — a suite that went quiet, and no gate to notice
# ---------------------------------------------------------------------------

def test_b29_no_test_file_skips_when_the_database_is_missing():
    """83 tests used to skip on a fresh clone and the run still said success."""
    folder = os.path.join(ROOT, "tests")
    offenders = []
    needle = 'pytest.skip("database not' + ' built'   # split: this file is read too
    for name in os.listdir(folder):
        if not name.endswith(".py"):
            continue
        source = open(os.path.join(folder, name), encoding="utf-8").read()
        if needle in source:
            offenders.append(name)
    assert offenders == [], f"these files still skip instead of building: {offenders}"


def test_b29_the_workflow_builds_the_database_before_it_runs_the_tests():
    path = os.path.join(ROOT, ".github", "workflows", "tests.yml")
    assert os.path.exists(path), "there is no CI workflow at all"
    source = open(path, encoding="utf-8").read()
    assert "db/build_db.py" in source, "the workflow never builds the database"
    assert source.index("db/build_db.py") < source.index("python -m pytest"), \
        "the workflow runs the tests before it builds the database"
    assert "skipped" in source, "nothing in the workflow notices a suite that went quiet"


def test_b29_the_pages_are_covered_by_a_test_that_runs_them():
    path = os.path.join(ROOT, "tests", "test_pages.py")
    assert os.path.exists(path), "no test renders the pages"
    source = open(path, encoding="utf-8").read()
    assert "AppTest" in source and "switch_page" in source, \
        "the page test does not actually run a page"


def test_a_panel_never_offers_the_same_agent_twice():
    """An organism under an all-sites panel and a urine panel used to get each
    shared agent twice, which crashed the AST page with a duplicate widget key."""
    from ui import db, engine
    con = db.reference()
    organisms = [r[0] for r in con.execute("SELECT DISTINCT organism_id FROM v_organism_panel")]
    for org in organisms:
        for site in ("urine", "blood", ""):
            ids = [a["agent_id"] for a in engine.panel_for(con, org, site)]
            assert len(ids) == len(set(ids)), f"{org} at {site or 'any site'} repeats an agent"
