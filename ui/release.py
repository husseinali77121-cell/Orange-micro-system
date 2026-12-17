"""The release gate.

Every row in `release_rule` is a reason a result is held back. This module
answers one question per gate, for one case, and never answers "pass" because
it could not find a problem: a gate it cannot evaluate from the record returns
`ask`, which the release page turns into something a person has to confirm and
sign. The three states are:

    pass  - the record shows the gate is satisfied
    block - the record shows it is not
    ask   - the record cannot show it either way, so a person decides and the
            decision is written into the audit trail

A missing QC record counts as `block`, not `ask`: a control that was not run is
not a control that passed.
"""

from __future__ import annotations

from datetime import date

from . import cases, db

ORDER = ["specimen_accepted", "rules_approved", "source_in_date", "strain_inventory_known",
         "qc_passed", "identification_confirmed", "breakpoint_present",
         "phenotype_workup_complete", "no_holding_report_rule", "critical_result_called"]


def _gate_rows(ref) -> dict:
    return {r["gate"]: r for r in db.rows(ref, "SELECT * FROM release_rule")}


def _targets_used(ref, work, case: dict) -> list:
    """Every medium, method, reagent and stain this case's result rests on."""
    out = []
    for plate in cases.plates(work, case["case_id"]):
        out.append(("medium", plate["media_id"]))
    for iso in cases.isolates(work, case["case_id"]):
        for step in cases.id_steps(work, iso["isolate_id"]):
            if step["test_id"]:
                row = db.one(ref, "SELECT test_class FROM identification_test WHERE test_id = ?",
                             (step["test_id"],))
                kind = "stain" if row and row["test_class"] == "microscopy" else "reagent"
                out.append((kind, step["test_id"]))
        for result in cases.ast_results(work, iso["isolate_id"]):
            group = db.one(ref, "SELECT group_id FROM ast_group_member WHERE organism_id = ?",
                           (iso["organism_id"],))
            if group:
                method = db.one(ref, "SELECT method_id FROM ast_method WHERE group_id = ? "
                                     "AND method = ?", (group["group_id"], result["method"]))
                if method:
                    out.append(("ast_method", method["method_id"]))
    return sorted(set(out))


def _rules_used(ref, work, case: dict) -> list:
    """(table, row id) for every rule the case's result was produced by."""
    used = []
    for event in cases.events(work, case["case_id"]):
        if event["rule_ref"]:
            used.append(event["rule_ref"])
    for read in cases.reads(work, case["case_id"]):
        if read["rule_id"]:
            used.append(read["rule_id"])
    for iso in cases.isolates(work, case["case_id"]):
        for step in cases.id_steps(work, iso["isolate_id"]):
            used.append(step["node_id"])
        for result in cases.ast_results(work, iso["isolate_id"]):
            if result["breakpoint_id"]:
                used.append(result["breakpoint_id"])
    table_of = {"CP": "culture_plan", "GR": "growth_interpretation_rule",
                "ND": "identification_node", "BP": "breakpoint", "AR": "ast_reporting_rule",
                "IR": "intrinsic_resistance", "IDE": "identification_entry"}
    out = []
    for rid in sorted(set(used)):
        prefix = rid.split("-")[0]
        table = table_of.get(prefix)
        if table:
            out.append((table, rid))
    return out


def _unapproved(ref, rules: list) -> list:
    key = {"culture_plan": "plan_id", "growth_interpretation_rule": "rule_id",
           "identification_node": "node_id", "breakpoint": "breakpoint_id",
           "ast_reporting_rule": "ast_rule_id", "intrinsic_resistance": "ir_id",
           "identification_entry": "entry_id"}
    bad = []
    for table, rid in rules:
        row = db.one(ref, f"SELECT review_date, reviewed_by FROM {table} "
                          f"WHERE {key[table]} = ?", (rid,))
        if not row or not row["review_date"].strip() or not row["reviewed_by"].strip():
            bad.append(rid)
    return bad


def latest_qc(work, target_type: str, target_id: str):
    return db.one(work, """SELECT * FROM work_qc_result
                           WHERE target_type = ? AND target_id = ?
                           ORDER BY run_at DESC LIMIT 1""", (target_type, target_id))


def evaluate(ref, work, case: dict) -> list:
    """One verdict per gate, in the order a person would check them."""
    gates = _gate_rows(ref)
    isolates = cases.isolates(work, case["case_id"])
    verdicts = []

    def add(gate, state, detail):
        rule = gates.get(gate)
        if not rule:
            return
        verdicts.append({"gate": gate, "state": state, "detail": detail,
                         "rule": rule, "severity": rule["severity"],
                         "override_allowed": bool(rule["override_allowed"]),
                         "override_by": rule["override_by_en"]})

    # 1. the specimen itself
    if case["acceptance"] == "rejected":
        add("specimen_accepted", "block", "The specimen was rejected on receipt.")
    elif case["acceptance"] == "accepted_with_comment":
        add("specimen_accepted", "ask",
            f"Accepted with a comment, which must be printed: {case['acceptance_note']}")
    else:
        add("specimen_accepted", "pass", "Accepted on receipt.")

    # 2. the rules behind the result
    rules = _rules_used(ref, work, case)
    unapproved = _unapproved(ref, rules)
    if not rules:
        add("rules_approved", "ask", "No rule was recorded against this case yet.")
    elif unapproved:
        add("rules_approved", "block",
            f"{len(unapproved)} of {len(rules)} rules are unapproved: "
            f"{', '.join(unapproved[:6])}{' ...' if len(unapproved) > 6 else ''}")
    else:
        add("rules_approved", "pass", f"All {len(rules)} rules carry a signature.")

    # 3. the guideline editions
    expired = db.rows(ref, "SELECT source_ref, valid_until FROM guideline_source "
                           "WHERE valid_until != '' AND valid_until < ?",
                      (date.today().isoformat(),))
    if expired:
        add("source_in_date", "block",
            "Expired: " + ", ".join(f"{e['source_ref']} ({e['valid_until']})" for e in expired))
    else:
        add("source_in_date", "pass", "Every dated source is still current.")

    # 4. and 5. the controls
    targets = _targets_used(ref, work, case)
    unknown_strain, missing_qc, failed_qc = [], [], []
    for target_type, target_id in targets:
        sched = db.rows(ref, "SELECT * FROM qc_schedule WHERE target_type = ? AND target_id = ?",
                        (target_type, target_id))
        if any(s["strain_available"] != "yes" for s in sched) or not sched:
            unknown_strain.append(f"{target_type} {target_id}")
        last = latest_qc(work, target_type, target_id)
        if not last or last["outcome"] == "not_run":
            missing_qc.append(f"{target_type} {target_id}")
        elif last["outcome"] == "fail":
            failed_qc.append(f"{target_type} {target_id}")
        elif not last["lot_number"].strip():
            missing_qc.append(f"{target_type} {target_id} (no lot number recorded)")

    if not targets:
        add("strain_inventory_known", "ask", "Nothing on this case depends on a controlled target yet.")
        add("qc_passed", "ask", "No controlled target has been used yet.")
    else:
        if unknown_strain:
            add("strain_inventory_known", "block",
                f"The laboratory has not said it holds the control strain for: "
                f"{', '.join(unknown_strain[:6])}"
                f"{' ...' if len(unknown_strain) > 6 else ''}")
        else:
            add("strain_inventory_known", "pass", "Every control strain is recorded as held.")
        if failed_qc:
            add("qc_passed", "block", f"The last control failed for: {', '.join(failed_qc)}")
        elif missing_qc:
            add("qc_passed", "block",
                f"No passing control on record for: {', '.join(missing_qc[:6])}"
                f"{' ...' if len(missing_qc) > 6 else ''}")
        else:
            add("qc_passed", "pass", f"All {len(targets)} targets have a passing control "
                                     f"with its lot number.")

    # 6. the identification
    unconfirmed = [i for i in isolates if i["id_status"] == "needs_confirmation"]
    if unconfirmed:
        add("identification_confirmed", "block",
            f"{len(unconfirmed)} isolate(s) wait on a confirmatory test.")
    elif isolates:
        add("identification_confirmed", "pass", "No identification waits on confirmation.")
    else:
        add("identification_confirmed", "pass", "No isolate to confirm.")

    # 7. the breakpoints
    blank = []
    for iso in isolates:
        for result in cases.ast_results(work, iso["isolate_id"]):
            if result["reported"] and not result["breakpoint_id"] and \
                    result["category"] not in ("undetermined", "R"):
                blank.append(result["agent_id"])
    if blank:
        add("breakpoint_present", "block",
            f"Reported with no breakpoint behind the category: {', '.join(blank)}")
    else:
        add("breakpoint_present", "pass",
            "Every reported category names the breakpoint it came from.")

    # 8. and 9. the two that a person settles
    add("phenotype_workup_complete", "ask",
        "Confirm that any phenotype screened positive has been worked up.")
    add("no_holding_report_rule", "ask",
        "Confirm that the reporting rules in force have been applied, not bypassed.")

    # 10. the telephone
    due, called = critical_due(ref, work, case), {
        c["crit_id"] for c in db.rows(work, "SELECT crit_id FROM work_critical_call "
                                            "WHERE case_id = ? AND reached = 1",
                                      (case["case_id"],))}
    outstanding = [d for d in due if d["crit_id"] not in called]
    if outstanding:
        add("critical_result_called", "block",
            f"{len(outstanding)} critical result(s) not yet telephoned and recorded.")
    elif due:
        add("critical_result_called", "pass", f"All {len(due)} critical results were called.")
    else:
        add("critical_result_called", "pass", "Nothing on this case is on the critical list.")

    order = {g: i for i, g in enumerate(ORDER)}
    verdicts.sort(key=lambda v: order.get(v["gate"], 99))
    return verdicts


def critical_due(ref, work, case: dict) -> list:
    """Which critical result rules this case has triggered."""
    spec = db.one(ref, "SELECT specimen_group FROM specimen_master WHERE specimen_id = ?",
                  (case["specimen_id"],))
    group = spec["specimen_group"] if spec else ""
    due = []
    organisms = {i["organism_id"] for i in cases.isolates(work, case["case_id"])
                 if i["organism_id"]}
    for rule in db.rows(ref, "SELECT * FROM critical_result"):
        if rule["trigger_type"] == "organism" and rule["trigger_value"] in organisms:
            due.append(rule)
        elif rule["trigger_type"] == "growth" and rule["trigger_value"] == group:
            if any(r["growth"] in ("growth", "mixed") for r in
                   cases.reads(work, case["case_id"])):
                due.append(rule)
    return due


def blocked(verdicts: list) -> bool:
    return any(v["state"] == "block" and v["rule"]["blocks_release"] for v in verdicts)


def outstanding_questions(verdicts: list) -> list:
    return [v for v in verdicts if v["state"] == "ask"]
