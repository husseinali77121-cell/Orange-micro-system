"""Bench records: creating a case and writing what happened to it."""

from __future__ import annotations

import uuid
from datetime import datetime

from . import db


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


def next_accession(con) -> str:
    today = datetime.now().strftime("%Y%m%d")
    n = db.scalar(con, "SELECT COUNT(*) FROM work_case WHERE accession LIKE ?",
                  (f"C-{today}-%",)) or 0
    return f"C-{today}-{n + 1:03d}"


def log(con, case_id: str, step: str, detail: str = "", rule_ref: str = "",
        actor: str = "") -> None:
    con.execute("""INSERT INTO work_event (case_id, at, actor, step, detail, rule_ref)
                   VALUES (?,?,?,?,?,?)""", (case_id, now(), actor, step, detail, rule_ref))
    con.commit()


def create_case(con, fields: dict, factors: list, actor: str = "") -> str:
    case_id = _id("CASE")
    fields = dict(fields)
    fields.update({"case_id": case_id, "created_at": now(), "created_by": actor})
    cols = ", ".join(fields)
    marks = ", ".join("?" * len(fields))
    con.execute(f"INSERT INTO work_case ({cols}) VALUES ({marks})", list(fields.values()))
    for f in factors:
        con.execute("INSERT OR IGNORE INTO work_case_factor VALUES (?,?)", (case_id, f))
    con.commit()
    log(con, case_id, "received",
        f"{fields.get('specimen_id','')} received as {fields.get('acceptance','')}", actor=actor)
    return case_id


def case(con, case_id: str) -> dict | None:
    return db.one(con, "SELECT * FROM work_case WHERE case_id = ?", (case_id,))


def cases(con, status: str = "") -> list:
    if status:
        return db.rows(con, "SELECT * FROM work_case WHERE status = ? ORDER BY created_at DESC",
                       (status,))
    return db.rows(con, "SELECT * FROM work_case ORDER BY created_at DESC")


def factors(con, case_id: str) -> list:
    return [r["factor_id"] for r in
            db.rows(con, "SELECT factor_id FROM work_case_factor WHERE case_id = ?", (case_id,))]


def set_status(con, case_id: str, status: str, actor: str = "") -> None:
    con.execute("UPDATE work_case SET status = ? WHERE case_id = ?", (status, case_id))
    con.commit()
    log(con, case_id, status, "", actor=actor)


def add_plate(con, case_id: str, plan_id: str, media_id: str, protocol_id: str,
              media_role: str, actor: str = "") -> str:
    plate_id = _id("PLT")
    con.execute("""INSERT INTO work_plate (plate_id, case_id, plan_id, media_id, protocol_id,
                                           media_role, plated_at, plated_by)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (plate_id, case_id, plan_id, media_id, protocol_id, media_role, now(), actor))
    con.commit()
    log(con, case_id, "plated", f"{media_id} set up", plan_id, actor)
    return plate_id


def plates(con, case_id: str) -> list:
    return db.rows(con, "SELECT * FROM work_plate WHERE case_id = ? ORDER BY plated_at",
                   (case_id,))


def add_read(con, case_id: str, plate_id: str, values: dict, actor: str = "") -> str:
    read_id = _id("RD")
    row = {"read_id": read_id, "plate_id": plate_id, "case_id": case_id,
           "read_at": now(), "read_by": actor}
    row.update(values)
    cols = ", ".join(row)
    marks = ", ".join("?" * len(row))
    con.execute(f"INSERT INTO work_read ({cols}) VALUES ({marks})", list(row.values()))
    con.commit()
    log(con, case_id, "reading", f"{values.get('growth','')} on {plate_id}",
        values.get("rule_id", ""), actor)
    return read_id


def reads(con, case_id: str) -> list:
    return db.rows(con, "SELECT * FROM work_read WHERE case_id = ? ORDER BY read_at", (case_id,))


def add_isolate(con, case_id: str, plate_id: str, label: str, actor: str = "") -> str:
    isolate_id = _id("ISO")
    con.execute("""INSERT INTO work_isolate (isolate_id, case_id, plate_id, label, created_at)
                   VALUES (?,?,?,?,?)""", (isolate_id, case_id, plate_id, label, now()))
    con.commit()
    log(con, case_id, "identification", f"isolate {label} opened", actor=actor)
    return isolate_id


def isolates(con, case_id: str) -> list:
    return db.rows(con, "SELECT * FROM work_isolate WHERE case_id = ? ORDER BY created_at",
                   (case_id,))


def isolate(con, isolate_id: str) -> dict | None:
    return db.one(con, "SELECT * FROM work_isolate WHERE isolate_id = ?", (isolate_id,))


def update_isolate(con, isolate_id: str, **fields) -> None:
    sets = ", ".join(f"{k} = ?" for k in fields)
    con.execute(f"UPDATE work_isolate SET {sets} WHERE isolate_id = ?",
                [*fields.values(), isolate_id])
    con.commit()


def add_id_step(con, isolate_id: str, node_id: str, test_id: str, result: str,
                next_node: str, actor: str = "") -> None:
    con.execute("""INSERT INTO work_id_step (step_id, isolate_id, node_id, test_id, result,
                                             next_node, recorded_at, recorded_by)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (_id("STP"), isolate_id, node_id, test_id, result, next_node, now(), actor))
    con.commit()


def id_steps(con, isolate_id: str) -> list:
    return db.rows(con, "SELECT * FROM work_id_step WHERE isolate_id = ? ORDER BY recorded_at",
                   (isolate_id,))


def save_ast(con, case_id: str, isolate_id: str, panel_id: str, agent_id: str, method: str,
             raw_value: str, category: str, breakpoint_id: str, decided_by: str,
             reported: int, comment: str) -> None:
    con.execute("DELETE FROM work_ast WHERE isolate_id = ? AND agent_id = ?",
                (isolate_id, agent_id))
    con.execute("""INSERT INTO work_ast (ast_id, isolate_id, case_id, panel_id, agent_id,
                                         method, raw_value, category, breakpoint_id,
                                         decided_by, reported, comment, recorded_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (_id("AST"), isolate_id, case_id, panel_id, agent_id, method, raw_value,
                 category, breakpoint_id, decided_by, reported, comment, now()))
    con.commit()


def ast_results(con, isolate_id: str) -> list:
    return db.rows(con, "SELECT * FROM work_ast WHERE isolate_id = ? ORDER BY agent_id",
                   (isolate_id,))


def save_report(con, case_id: str, body: str, actor: str = "") -> str:
    report_id = _id("REP")
    con.execute("""INSERT INTO work_report (report_id, case_id, body, issued_at, issued_by)
                   VALUES (?,?,?,?,?)""", (report_id, case_id, body, now(), actor))
    con.commit()
    log(con, case_id, "reported", "final report issued", actor=actor)
    return report_id


def reports(con, case_id: str) -> list:
    return db.rows(con, "SELECT * FROM work_report WHERE case_id = ? ORDER BY issued_at DESC",
                   (case_id,))


def events(con, case_id: str) -> list:
    return db.rows(con, "SELECT * FROM work_event WHERE case_id = ? ORDER BY event_id", (case_id,))


# ------------------------------------------------------------- phase 5 ------

def record_qc(con, qc_id: str, target_type: str, target_id: str, outcome: str,
              lot_number: str, expiry: str, observed: str, action: str,
              qc_rule_id: str = "", actor: str = "") -> str:
    qc_result_id = _id("QCR")
    con.execute("""INSERT INTO work_qc_result (qc_result_id, qc_id, target_type, target_id,
                                               run_at, run_by, lot_number, expiry, outcome,
                                               observed_en, action_taken, qc_rule_id)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                (qc_result_id, qc_id, target_type, target_id, now(), actor, lot_number,
                 expiry, outcome, observed, action, qc_rule_id))
    con.commit()
    return qc_result_id


def qc_results(con, target_type: str = "", target_id: str = "") -> list:
    if target_type:
        return db.rows(con, """SELECT * FROM work_qc_result
                               WHERE target_type = ? AND target_id = ?
                               ORDER BY run_at DESC""", (target_type, target_id))
    return db.rows(con, "SELECT * FROM work_qc_result ORDER BY run_at DESC LIMIT 500")


def record_call(con, case_id: str, crit_id: str, whom: str, said: str, reached: int,
                actor: str = "") -> str:
    call_id = _id("CALL")
    con.execute("""INSERT INTO work_critical_call (call_id, case_id, crit_id, called_at,
                                                   called_by, called_whom, said_en, reached)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (call_id, case_id, crit_id, now(), actor, whom, said, reached))
    con.commit()
    log(con, case_id, "critical_call",
        f"{crit_id} telephoned to {whom}" if reached else f"{crit_id}: could not reach {whom}",
        crit_id, actor)
    return call_id


def calls(con, case_id: str) -> list:
    return db.rows(con, "SELECT * FROM work_critical_call WHERE case_id = ? ORDER BY called_at",
                   (case_id,))


def record_release(con, case_id: str, gate: str, decision: str, note: str,
                   actor: str = "") -> None:
    """A gate a person settled. It goes in the audit trail, never in a flag."""
    log(con, case_id, "release_gate", f"{gate}: {decision}. {note}".strip(), gate, actor)
