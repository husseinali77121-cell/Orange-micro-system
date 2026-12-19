"""Bench records: creating a case and writing what happened to it."""

from __future__ import annotations

import difflib
import uuid
from datetime import datetime

from . import db


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


def next_accession(con) -> str:
    """The next accession of the day: one past the highest number already used.

    It used to count the day's rows, which is one short of the next free number
    whenever a number was ever skipped, and the accession column is UNIQUE, so
    the next registration then failed outright.
    """
    today = datetime.now().strftime("%Y%m%d")
    prefix = f"C-{today}-"
    highest = 0
    for r in db.rows(con, "SELECT accession FROM work_case WHERE accession LIKE ?",
                     (prefix + "%",)):
        tail = r["accession"][len(prefix):]
        if tail.isdigit():
            highest = max(highest, int(tail))
    return f"{prefix}{highest + 1:03d}"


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


#: Statuses a case never leaves by the bench simply carrying on with its work.
FINAL_STATUSES = ("reported", "rejected")


def set_status(con, case_id: str, status: str, actor: str = "") -> None:
    """Move a case to a new stage.

    A reported or rejected case stays that way. The pages set a stage whenever
    the bench presses a button (opening a further isolate sets 'identification',
    finishing AST sets 'ast'), so pressing one on a case that had already been
    reported silently took it back to 'ast' and out of the Reported count with
    no report withdrawn.
    """
    current = db.one(con, "SELECT status FROM work_case WHERE case_id = ?", (case_id,))
    if current and current["status"] in FINAL_STATUSES and status != current["status"]:
        return
    con.execute("UPDATE work_case SET status = ? WHERE case_id = ?", (status, case_id))
    con.commit()
    log(con, case_id, status, "", actor=actor)


def add_plate(con, case_id: str, plan_id: str, media_id: str, protocol_id: str,
              media_role: str, actor: str = "", lot_number: str = "",
              lot_expiry: str = "") -> str:
    """Set up a plate. The lot number is part of the record, because quality
    control is per lot: without it nothing can say which control covered it."""
    plate_id = _id("PLT")
    con.execute("""INSERT INTO work_plate (plate_id, case_id, plan_id, media_id, protocol_id,
                                           media_role, plated_at, plated_by, lot_number,
                                           lot_expiry)
                   VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (plate_id, case_id, plan_id, media_id, protocol_id, media_role, now(), actor,
                 lot_number, lot_expiry))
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
    """The steps that stand. A withdrawn step is history, not a deleted row."""
    return db.rows(con, """SELECT * FROM work_id_step
                           WHERE isolate_id = ? AND withdrawn_at = ''
                           ORDER BY recorded_at""", (isolate_id,))


def withdrawn_id_steps(con, isolate_id: str) -> list:
    return db.rows(con, """SELECT * FROM work_id_step
                           WHERE isolate_id = ? AND withdrawn_at != ''
                           ORDER BY recorded_at""", (isolate_id,))


def withdraw_id_step(con, case_id: str, step_id: str, why: str, actor: str = "") -> None:
    """Take back an identification step without erasing it.

    "Go back one step" deleted the row until the December review: a test that was
    done on a patient's isolate disappeared on one click, with no name and no
    reason. The step stays and is marked withdrawn instead.
    """
    if not actor.strip() or not why.strip():
        raise ValueError("a step is withdrawn by a named person, with a reason")
    step = db.one(con, "SELECT * FROM work_id_step WHERE step_id = ?", (step_id,))
    if not step:
        return
    con.execute("""UPDATE work_id_step SET withdrawn_at = ?, withdrawn_by = ?, withdrawn_why = ?
                   WHERE step_id = ?""", (now(), actor, why, step_id))
    log(con, case_id, "id_step_withdrawn",
        f"{step['test_id'] or step['node_id']} read as {step['result']!r} on "
        f"{step['isolate_id']}, withdrawn: {why}", step["node_id"], actor)
    con.commit()


#: The fields a reading is made of. A save that changes none of them changes
#: nothing, which is what stops the page rewriting every row on every rerun.
AST_FIELDS = ("method", "raw_value", "category", "breakpoint_id", "reported",
              "comment", "lot_number")


def save_ast(con, case_id: str, isolate_id: str, panel_id: str, agent_id: str, method: str,
             raw_value: str, category: str, breakpoint_id: str, decided_by: str,
             reported: int, comment: str, lot_number: str = "") -> str:
    """Record a susceptibility reading, keeping the one it replaces.

    This deleted the previous row until the December review, so a value that was
    corrected left nothing behind: no previous reading, no time, no name. A
    patient's result is not the laboratory's to erase, and a laboratory that
    cannot show what a result used to say cannot answer a query about it.

    It is also called while the page renders, not from a button, so returning
    early when nothing changed is what keeps one reading from being rewritten
    on every interaction.
    """
    incoming = {"method": method, "raw_value": raw_value, "category": category,
                "breakpoint_id": breakpoint_id, "reported": int(reported),
                "comment": comment, "lot_number": lot_number}
    current = db.one(con, """SELECT * FROM work_ast
                             WHERE isolate_id = ? AND agent_id = ? AND superseded_at = ''
                             ORDER BY recorded_at DESC LIMIT 1""", (isolate_id, agent_id))
    changed = []
    if current:
        changed = [f for f in AST_FIELDS
                   if str(current.get(f, "")) != str(incoming[f])]
        if not changed:
            return current["ast_id"]

    # The new row is written first and the old one is superseded in the same
    # transaction, committed once. log() commits, and it used to run between
    # the supersede and the insert, so a failed insert left the old reading
    # superseded and no reading standing at all.
    ast_id = _id("AST")
    stamp = now()
    con.execute("""INSERT INTO work_ast (ast_id, isolate_id, case_id, panel_id, agent_id,
                                         method, raw_value, category, breakpoint_id,
                                         decided_by, reported, comment, recorded_at,
                                         lot_number)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (ast_id, isolate_id, case_id, panel_id, agent_id, method, raw_value,
                 category, breakpoint_id, decided_by, reported, comment, stamp, lot_number))
    if current:
        con.execute("""UPDATE work_ast SET superseded_at = ?, superseded_by = ?
                       WHERE ast_id = ?""", (stamp, decided_by, current["ast_id"]))
    con.commit()
    if current:
        log(con, case_id, "ast_changed",
            f"{agent_id} on {isolate_id}: " + "; ".join(
                f"{f} {current.get(f, '')!r} to {incoming[f]!r}" for f in changed),
            breakpoint_id, decided_by)
    return ast_id


def retract_ast(con, case_id: str, isolate_id: str, agent_id: str, actor: str = "") -> bool:
    """Take a reading back without erasing it.

    Clearing the value box on the AST page changed nothing: nothing is saved for
    an empty value, so the earlier reading kept standing and kept printing on
    the report while the screen showed an empty box. The reading is now marked
    superseded by whoever cleared it, which is how a corrected one is already
    kept, and no reading stands for the agent. Returns whether one was retracted.
    """
    current = db.one(con, """SELECT * FROM work_ast
                             WHERE isolate_id = ? AND agent_id = ? AND superseded_at = ''
                             ORDER BY recorded_at DESC LIMIT 1""", (isolate_id, agent_id))
    if not current:
        return False
    con.execute("""UPDATE work_ast SET superseded_at = ?, superseded_by = ?
                   WHERE ast_id = ?""", (now(), actor, current["ast_id"]))
    con.commit()
    log(con, case_id, "ast_retracted",
        f"{agent_id} on {isolate_id}: {current['raw_value']!r} {current['category']} "
        f"taken back, value cleared", current["breakpoint_id"], actor)
    return True


def ast_results(con, isolate_id: str) -> list:
    """The reading that stands for each agent. Superseded rows are history."""
    return db.rows(con, """SELECT * FROM work_ast
                           WHERE isolate_id = ? AND superseded_at = ''
                           ORDER BY agent_id""", (isolate_id,))


def ast_history(con, isolate_id: str, agent_id: str = "") -> list:
    """Every reading recorded for an agent, newest first, superseded ones included."""
    sql = "SELECT * FROM work_ast WHERE isolate_id = ?"
    params = [isolate_id]
    if agent_id:
        sql += " AND agent_id = ?"
        params.append(agent_id)
    return db.rows(con, sql + " ORDER BY recorded_at DESC", params)


class ReleaseRefused(Exception):
    """Raised when a report is saved while a release gate is still open."""


def save_report(con, case_id: str, body: str, actor: str = "", ref=None,
                acknowledged: bool = False, generated_body: str | None = None) -> str:
    """Issue a report.

    The check lives here, in the service, not in the screen. Hiding a button
    cannot get around it, and neither can another page, a script or an export.
    A gate that is still open can be passed, but only by a named person saying
    so: `acknowledged` has to be True and `actor` has to be a name, and the
    acknowledgement is written into the audit trail with the gates it covered.
    """
    if ref is not None:
        from . import release as _release
        verdicts = _release.evaluate(ref, con, case(con, case_id))
        # release.open_gates is the single definition of "still open", shared
        # with the two pages. It never lets an earlier signature settle a gate
        # that is blocked and not overridable: this function used to filter on
        # the signatures first and look for unpassable gates afterwards, so a
        # gate signed while it was a question passed once it had become a block.
        still_open = _release.open_gates(verdicts, events(con, case_id))
        # A gate the reference table marks as blocking without override is not
        # passed by an acknowledgement. Until the December review every gate was
        # treated as overridable, so a name in the sidebar released a case over
        # failed QC or unapproved rules.
        unpassable = [v["gate"] for v in still_open
                      if v["state"] == "block" and not v["override_allowed"]]
        if unpassable:
            raise ReleaseRefused(
                "these release gates cannot be passed by a signature: " +
                ", ".join(unpassable) +
                ". The reference table marks them as blocking without override, so the "
                "condition itself has to be met before this report can be issued.")
        open_gates = [v["gate"] for v in still_open]
        if open_gates:
            if not acknowledged or not actor.strip():
                raise ReleaseRefused(
                    "open release gates: " + ", ".join(open_gates) +
                    ". They may be passed, but only by a named person acknowledging them.")
            log(con, case_id, "release_gate",
                "issued with open gates, acknowledged by " + actor + ": " +
                ", ".join(open_gates), "acknowledged_open_gates", actor)
    # A report that was typed over is not the report the engines built. The
    # difference is recorded here, in the service, because the screen cannot be
    # trusted to report its own editing.
    edited_lines = []
    if generated_body is not None:
        edited_lines = _body_difference(generated_body, body)
        if edited_lines and not actor.strip():
            raise ReleaseRefused(
                "the report text was edited by hand. An edited report can only be issued "
                "by a named person, because the edit is recorded against that name.")
    report_id = _id("REP")
    con.execute("""INSERT INTO work_report
                       (report_id, case_id, body, issued_at, issued_by, generated_body)
                   VALUES (?,?,?,?,?,?)""",
                (report_id, case_id, body, now(), actor,
                 generated_body if generated_body is not None else body))
    con.commit()
    if edited_lines:
        log(con, case_id, "report_edited",
            f"the issued text differs from the generated report in {len(edited_lines)} "
            f"line(s): " + "; ".join(edited_lines[:6]),
            "hand_edited_report", actor)
    log(con, case_id, "reported", "final report issued", actor=actor)
    return report_id


def _body_difference(generated: str, issued: str) -> list:
    """A short, readable account of how an issued report differs from the built one."""
    changes = []
    for line in difflib.unified_diff(generated.splitlines(), issued.splitlines(), n=0,
                                     lineterm=""):
        if line.startswith("+++") or line.startswith("---") or line.startswith("@@"):
            continue
        if line.startswith(("+", "-")) and line[1:].strip():
            mark = "added" if line.startswith("+") else "removed"
            changes.append(f"{mark}: {line[1:].strip()[:90]}")
    return changes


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


def record_phenotype(con, case_id: str, isolate_id: str, phenotype_id: str,
                     screen: str, confirmation: str, note: str = "",
                     actor: str = "") -> str:
    """What the bench looked for on this isolate and what it found.

    One row per isolate and phenotype, rewritten as the work goes on: the screen
    is read first and the confirmation follows it.
    """
    existing = db.one(con, """SELECT pheno_id FROM work_phenotype
                              WHERE isolate_id = ? AND phenotype_id = ?""",
                      (isolate_id, phenotype_id))
    pheno_id = existing["pheno_id"] if existing else _id("PHE")
    if existing:
        con.execute("""UPDATE work_phenotype SET screen = ?, confirmation = ?, note_en = ?,
                                                 recorded_by = ?, recorded_at = ?
                       WHERE pheno_id = ?""",
                    (screen, confirmation, note, actor, now(), pheno_id))
    else:
        con.execute("""INSERT INTO work_phenotype (pheno_id, case_id, isolate_id, phenotype_id,
                                                   screen, confirmation, note_en,
                                                   recorded_by, recorded_at)
                       VALUES (?,?,?,?,?,?,?,?,?)""",
                    (pheno_id, case_id, isolate_id, phenotype_id, screen, confirmation,
                     note, actor, now()))
    log(con, case_id, "phenotype",
        f"{phenotype_id} on {isolate_id}: screen {screen}, confirmation {confirmation}",
        phenotype_id, actor)
    con.commit()
    return pheno_id


def phenotypes(con, isolate_id: str) -> list:
    return db.rows(con, "SELECT * FROM work_phenotype WHERE isolate_id = ? ORDER BY phenotype_id",
                   (isolate_id,))


def confirmed_phenotypes(con, isolate_id: str) -> list:
    """Only the ones a person recorded as confirmed. A positive screen is not one."""
    return db.rows(con, """SELECT * FROM work_phenotype
                           WHERE isolate_id = ? AND confirmation = 'confirmed'
                           ORDER BY phenotype_id""", (isolate_id,))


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
