"""The bugs found in the three-pass line-by-line review of December 19.

Each test here failed before its fix. They are kept apart from
test_review_fixes.py, which belongs to the earlier review, and the names say
what went wrong rather than carrying a number.
"""

import contextlib
import csv
import io
import os
import shutil
import sqlite3
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "db"))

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


def _case(work, ref, status="plated", acceptance="accepted"):
    spec = db.rows(ref, "SELECT specimen_id FROM specimen_master ORDER BY specimen_id LIMIT 1")[0]
    return cases.create_case(
        work, {"accession": cases.next_accession(work), "specimen_id": spec["specimen_id"],
               "received_at": cases.now(), "status": status, "acceptance": acceptance,
               "patient_ref": "P-1"}, [], "tester")


# ---------------------------------------------------------------- release ---

def test_release_gate_survives_a_specimen_received_over_a_rejecting_rule(ref, work):
    """evaluate() raised KeyError('acceptance_rules') once an AR-nnn override was logged."""
    case_id = _case(work, ref, acceptance="accepted_with_comment")
    rejecting = db.rows(ref, "SELECT rule_id FROM acceptance_rules WHERE decision = 'reject' "
                             "LIMIT 1")[0]["rule_id"]
    rules.override(work, case_id, "acceptance", rejecting, "processed on request", "tester")
    verdicts = release.evaluate(ref, work, cases.case(work, case_id))
    assert {v["gate"] for v in verdicts} >= {"specimen_accepted", "rules_approved"}


def _verdict(gate, state, override):
    return {"gate": gate, "state": state, "override_allowed": override}


def _signed(gate):
    return {"step": "release_gate", "rule_ref": gate}


def test_a_signed_gate_that_became_a_block_without_override_is_open():
    verdicts = [_verdict("identification_confirmed", "block", False)]
    assert release.open_gates(verdicts, [_signed("identification_confirmed")])


def test_a_signed_question_stays_settled():
    verdicts = [_verdict("no_holding_report_rule", "ask", False)]
    assert not release.open_gates(verdicts, [_signed("no_holding_report_rule")])


def test_a_signed_overridable_block_stays_settled():
    verdicts = [_verdict("strain_inventory_known", "block", True)]
    assert not release.open_gates(verdicts, [_signed("strain_inventory_known")])


def test_unsigned_gates_are_open_and_passes_are_not():
    verdicts = [_verdict("a", "ask", True), _verdict("b", "pass", True),
                _verdict("c", "block", True)]
    assert [v["gate"] for v in release.open_gates(verdicts, [])] == ["a", "c"]


def test_report_cannot_be_issued_over_a_signed_but_unpassable_block(ref, work):
    """The service used to look at signatures first, so the signature won."""
    case_id = _case(work, ref)
    iso = cases.add_isolate(work, case_id, "", "isolate 1", "tester")
    cases.update_isolate(work, iso, id_status="needs_confirmation")
    # signed earlier, when the gate was only a question
    cases.record_release(work, case_id, "identification_confirmed", "confirmed",
                         "ok at the time", "tester")
    with pytest.raises(cases.ReleaseRefused):
        cases.save_report(work, case_id, "body", "tester", ref=ref, acknowledged=True,
                          generated_body="body")


# ----------------------------------------------------------- interpretation --

@pytest.fixture(scope="module")
def mic_bp(ref):
    return db.rows(ref, "SELECT * FROM breakpoint WHERE breakpoint_id = 'BP-0001'")[0]


@pytest.fixture(scope="module")
def disk_bp(ref):
    return db.rows(ref, """SELECT * FROM breakpoint WHERE method = 'disk_diffusion'
                           AND zone_s_min != '' AND zone_r_max != '' LIMIT 1""")[0]


def test_mic_greater_than_the_susceptible_breakpoint_is_not_susceptible(mic_bp):
    """'>0.25' was read as 0.25 and came out S against a susceptible breakpoint of 0.25."""
    assert engine.interpret(mic_bp, ">0.25")["category"] != "S"
    assert engine.interpret(mic_bp, "0.25")["category"] == "S"


def test_mic_limit_signs_are_read(mic_bp):
    assert engine.interpret(mic_bp, "<=0.25")["category"] == "S"
    assert engine.interpret(mic_bp, "≤0.25")["category"] == "S"
    assert engine.interpret(mic_bp, ">=8")["category"] == "R"
    assert engine.interpret(mic_bp, ">32")["category"] == "R"


def test_mic_limit_that_does_not_settle_the_category_is_undetermined(mic_bp):
    assert engine.interpret(mic_bp, "<0.5")["category"] == "undetermined"
    assert engine.interpret(mic_bp, ">0.5")["category"] == "undetermined"


def test_disk_limits_point_the_other_way(disk_bp):
    s_min, r_max = float(disk_bp["zone_s_min"]), float(disk_bp["zone_r_max"])
    assert engine.interpret(disk_bp, f">={s_min:g}")["category"] == "S"
    assert engine.interpret(disk_bp, f"<={r_max:g}")["category"] == "R"
    assert engine.interpret(disk_bp, f"<{s_min + 5:g}")["category"] == "undetermined"
    assert engine.interpret(disk_bp, f">{r_max - 1:g}")["category"] == "undetermined"


def test_decimal_comma_and_arabic_digits_are_read(mic_bp):
    assert engine.interpret(mic_bp, "0,25")["category"] == "S"
    assert engine.interpret(mic_bp, "٠٫٢٥")["category"] == "S"
    assert engine.interpret(mic_bp, "abc")["category"] == "undetermined"


# ------------------------------------------------------------------ cases ---

def test_a_reported_case_is_not_taken_back_by_a_stage_button(ref, work):
    case_id = _case(work, ref, status="ast")
    cases.set_status(work, case_id, "reported", "tester")
    for later in ("ast", "identification", "reading"):
        cases.set_status(work, case_id, later, "tester")
    assert cases.case(work, case_id)["status"] == "reported"


def test_a_rejected_case_stays_rejected(ref, work):
    case_id = _case(work, ref, status="rejected", acceptance="rejected")
    cases.set_status(work, case_id, "plated", "tester")
    assert cases.case(work, case_id)["status"] == "rejected"


def test_accession_continues_after_a_gap(ref, work):
    first = _case(work, ref)
    second = _case(work, ref)
    work.execute("DELETE FROM work_case WHERE case_id = ?", (first,))
    work.commit()
    third = cases.next_accession(work)
    assert third not in {c["accession"] for c in cases.cases(work)}
    assert cases.case(work, second)["accession"] < third


def _save(work, case_id, iso, value, category, bp="BP-0001"):
    return cases.save_ast(work, case_id, iso, "PNL-1", "AB-001", "broth_microdilution",
                          value, category, bp, "tester", 1, "", "LOT1")


def test_a_failed_insert_leaves_the_earlier_reading_standing(ref, work):
    case_id = _case(work, ref)
    iso = cases.add_isolate(work, case_id, "", "isolate 1", "tester")
    _save(work, case_id, iso, "0.25", "S")
    with pytest.raises(sqlite3.Error):
        # decided_by is NOT NULL in the schema's sense of a text column, so a None
        # inside the tuple breaks the INSERT on its panel_id NOT NULL instead.
        cases.save_ast(work, case_id, iso, None, "AB-001", "broth_microdilution",
                       "8", "R", "BP-0001", "tester", 1, "", "LOT1")
    standing = cases.ast_results(work, iso)
    assert [r["raw_value"] for r in standing] == ["0.25"]


def test_clearing_a_value_retracts_the_reading_and_keeps_it_in_the_history(ref, work):
    case_id = _case(work, ref)
    iso = cases.add_isolate(work, case_id, "", "isolate 1", "tester")
    _save(work, case_id, iso, "0.25", "S")
    assert cases.retract_ast(work, case_id, iso, "AB-001", "tester")
    assert cases.ast_results(work, iso) == []
    history = cases.ast_history(work, iso, "AB-001")
    assert len(history) == 1 and history[0]["superseded_by"] == "tester"
    assert not cases.retract_ast(work, case_id, iso, "AB-001", "tester")
    steps = [e["step"] for e in cases.events(work, case_id)]
    assert "ast_retracted" in steps


# ------------------------------------------------------------ the database ---

@pytest.fixture()
def build_copy(tmp_path, monkeypatch):
    import build_db
    shutil.copytree(os.path.join(ROOT, "data"), tmp_path / "data")
    monkeypatch.setattr(build_db, "DATA", str(tmp_path / "data"))
    monkeypatch.setattr(build_db, "DB_PATH", str(tmp_path / "x.db"))
    return build_db, tmp_path


def _build(build_db):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = build_db.build()
    return code, out.getvalue()


def test_a_withdrawn_approval_does_not_break_the_build(build_copy):
    """The schema did not allow change_type 'revoke', which revoke_table writes."""
    build_db, tmp = build_copy
    with open(tmp / "data" / "rule_audit.csv", "a", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerow(["culture_media_master", "MED-001", "revoke", "Tester",
                                 "2026-12-19", "review_date=2026-12-17;reviewed_by=x",
                                 "review_date=;reviewed_by=", "a reason"])
    code, out = _build(build_db)
    assert code == 0, out[out.find("PROBLEMS"):]


def test_a_build_that_stops_part_way_keeps_the_old_database(build_copy):
    build_db, tmp = build_copy
    code, _ = _build(build_db)
    assert code == 0
    before = (tmp / "x.db").read_bytes()
    path = tmp / "data" / "organism_master.csv"
    lines = path.read_text(encoding="utf-8").splitlines()
    lines[1] = lines[1] + ",one,field,too,many"          # a ragged row raises ValueError
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    with pytest.raises(ValueError), contextlib.redirect_stdout(io.StringIO()):
        build_db.build()
    assert (tmp / "x.db").read_bytes() == before


def test_a_misspelt_group_on_a_growth_critical_rule_is_caught(build_copy):
    build_db, tmp = build_copy
    path = tmp / "data" / "critical_result.csv"
    rows = list(csv.DictReader(open(path, newline="", encoding="utf-8")))
    header = list(rows[0])
    for r in rows:
        if r["trigger_type"] == "growth":
            r["trigger_value"] = "no_such_group"
            break
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=header)
        w.writeheader()
        w.writerows(rows)
    code, out = _build(build_db)
    assert code == 1 and "no_such_group" in out


# -------------------------------------------------------------------- theme ---

def test_the_header_escapes_what_was_typed_into_it():
    import html
    text = open(os.path.join(ROOT, "ui", "theme.py"), encoding="utf-8").read()
    assert "html.escape(str(title))" in text
    assert html.escape("<script>") == "&lt;script&gt;"


def test_rejection_button_is_not_disabled_by_the_rejecting_rule():
    """A specimen that is simply rejected needs no signature: only processing it anyway does."""
    src = open(os.path.join(os.path.dirname(__file__), "..", "pages", "1_New_culture.py"),
               encoding="utf-8").read()
    assert "blocked_unsigned = verdict.blocked and acknowledge and not" in src
