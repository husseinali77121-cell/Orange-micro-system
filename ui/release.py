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

from . import cases, db, rules

ORDER = ["specimen_accepted", "rules_approved", "source_in_date", "strain_inventory_known",
         "qc_passed", "identification_confirmed", "breakpoint_present",
         "phenotype_workup_complete", "no_holding_report_rule", "critical_result_called"]


def _gate_rows(ref) -> dict:
    return {r["gate"]: r for r in db.rows(ref, "SELECT * FROM release_rule")}


def _targets_used(ref, work, case: dict) -> list:
    """Every medium, method, reagent and stain this case's result rests on.

    (kind, id, lot). The lot is what the work was actually done on, so that QC
    coverage can be asked about that lot and not merely about the target. Until
    the December review only media carried their lot here, and work_ast.lot_number
    was never used at all.
    """
    out = []
    for plate in cases.plates(work, case["case_id"]):
        out.append(("medium", plate["media_id"], (plate["lot_number"] or "").strip()))
    for iso in cases.isolates(work, case["case_id"]):
        for step in cases.id_steps(work, iso["isolate_id"]):
            if step["test_id"]:
                row = db.one(ref, "SELECT test_class FROM identification_test WHERE test_id = ?",
                             (step["test_id"],))
                kind = "stain" if row and row["test_class"] == "microscopy" else "reagent"
                out.append((kind, step["test_id"], ""))
        for result in cases.ast_results(work, iso["isolate_id"]):
            group = db.one(ref, "SELECT group_id FROM ast_group_member WHERE organism_id = ?",
                           (iso["organism_id"],))
            if group:
                method = db.one(ref, "SELECT method_id FROM ast_method WHERE group_id = ? "
                                     "AND method = ?", (group["group_id"], result["method"]))
                if method:
                    out.append(("ast_method", method["method_id"],
                                (result["lot_number"] or "").strip()))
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
    out = []
    for rid in sorted(set(used)):
        for table in TABLE_OF.get(rid.split("-")[0], ()):
            out.append((table, rid))
    return out


# An id alone does not name a rule. The specimen acceptance rules and the AST
# reporting rules both number their rows AR-001 upward, and every one of the 37
# reporting rules shares its id with an acceptance rule, so AR-005 is two
# different rules with two approval states of their own. This mapped AR to the
# reporting rules alone, which meant the release gate read the approval of a
# rule the case had never used. Both are checked, and whichever of them holds
# the id has to be signed. Neither layer is signed at all in the reference data
# as it stands, so the gate refused these ids either way; the wrong row would
# have been read the moment one of the two layers was signed.
TABLE_OF = {"CP": ("culture_plan",),
            "GR": ("growth_interpretation_rule",),
            "ND": ("identification_node",),
            "BP": ("breakpoint",),
            "AR": ("acceptance_rules", "ast_reporting_rule"),
            "IR": ("intrinsic_resistance",),
            "IDE": ("identification_entry",)}

ID_COLUMN = {"culture_plan": "plan_id", "growth_interpretation_rule": "rule_id",
             "identification_node": "node_id", "breakpoint": "breakpoint_id",
             "acceptance_rules": "rule_id", "ast_reporting_rule": "ast_rule_id",
             "intrinsic_resistance": "ir_id", "identification_entry": "entry_id"}


def _unapproved(ref, rules: list) -> list:
    """The ids whose rule is not signed. An id no table carries is not signed.

    Where a prefix belongs to more than one table, only the tables that hold
    the id are judged: an acceptance rule numbered past the reporting rules is
    not unapproved for being absent from the other table.
    """
    found, bad = {}, []
    for table, rid in rules:
        row = db.one(ref, f"SELECT review_date, reviewed_by FROM {table} "
                          f"WHERE {ID_COLUMN[table]} = ?", (rid,))
        if row is None:
            found.setdefault(rid, False)
            continue
        found[rid] = True
        if not (row["review_date"] or "").strip() or not (row["reviewed_by"] or "").strip():
            bad.append(rid)
    bad += [rid for rid, seen in found.items() if not seen]
    return sorted(set(bad))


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
                         # release_rule.override_allowed, as the data says it.
                         # This was hard-coded True until the December review, so
                         # a name in the sidebar passed gates the table marks as
                         # never passable - qc_passed and rules_approved among
                         # them. Answering a gate that asks a question is not an
                         # override: that is settling it, and it stays open to a
                         # named person with an answer.
                         "override_allowed": bool(rule["override_allowed"]),
                         "override_by": rule["override_by_en"] or
                                        rules.SPECIALIST_ACKNOWLEDGEMENT})

    # 1. the specimen itself
    if case["acceptance"] == "rejected":
        add("specimen_accepted", "block", "The specimen was rejected on receipt.")
    elif case["acceptance"] == "accepted_with_comment":
        add("specimen_accepted", "ask",
            f"Accepted with a comment, which must be printed: {case['acceptance_note']}")
    else:
        add("specimen_accepted", "pass", "Accepted on receipt.")

    # 2. the rules behind the result
    used_rules = _rules_used(ref, work, case)
    unapproved = _unapproved(ref, used_rules)
    if not used_rules:
        add("rules_approved", "ask", "No rule was recorded against this case yet.")
    elif unapproved:
        add("rules_approved", "block",
            f"{len(unapproved)} of {len(used_rules)} rules are unapproved: "
            f"{', '.join(unapproved[:6])}{' ...' if len(unapproved) > 6 else ''}")
    else:
        add("rules_approved", "pass", f"All {len(used_rules)} rules carry a signature.")

    # 3. the guideline editions - only the ones this case was interpreted from.
    # Checking every dated source would hold a CLSI-only report because an
    # unrelated EUCAST edition expired.
    used_sources = set()
    for table, rid in used_rules:
        # ID_COLUMN is the one place that knows every table a rule id can live
        # in. A second, shorter copy of it here left out acceptance_rules, so a
        # case received over a rejecting acceptance rule (which is logged as AR-nnn)
        # raised KeyError and the release and report pages could not be opened.
        row = db.one(ref, f"SELECT source_ref FROM {table} WHERE {ID_COLUMN[table]} = ?",
                     (rid,))
        if row:
            used_sources.add(row["source_ref"])
    expired = [r for r in db.rows(
        ref, "SELECT source_ref, valid_until FROM guideline_source "
             "WHERE valid_until != '' AND valid_until < ?", (date.today().isoformat(),))
        if r["source_ref"] in used_sources]
    if expired:
        add("source_in_date", "block",
            "Expired: " + ", ".join(f"{e['source_ref']} ({e['valid_until']})" for e in expired))
    elif used_sources:
        add("source_in_date", "pass",
            f"Every dated source this result used is current: {', '.join(sorted(used_sources))}")
    else:
        add("source_in_date", "pass", "No dated source has been used yet.")

    # 4. and 5. the controls
    targets = _targets_used(ref, work, case)
    unknown_strain, not_covered, failed_qc, part_covered = [], [], [], []
    for target_type, target_id, lot in targets:
        sched = db.rows(ref, "SELECT * FROM qc_schedule WHERE target_type = ? AND target_id = ?",
                        (target_type, target_id))
        if any(s["strain_available"] != "yes" for s in sched) or not sched:
            unknown_strain.append(f"{target_type} {target_id}")
        last = latest_qc(work, target_type, target_id)
        if last and last["outcome"] == "fail":
            failed_qc.append(f"{target_type} {target_id}")
            continue
        # The lot the work was actually done on, not merely the last control run.
        cover = rules.qc_cover(ref, work, target_type, target_id, lot)
        if cover.state == rules.CONDITIONAL:
            part_covered.append(f"{target_type} {target_id}: {cover.reason}")
        if cover.state == rules.BLOCK:
            not_covered.append(f"{target_type} {target_id}: {cover.reason}")
    missing_qc = not_covered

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
            add("qc_passed", "block", " | ".join(missing_qc[:4]) +
                (" ..." if len(missing_qc) > 4 else ""))
        elif part_covered:
            # Partial cover is not cover. Only BLOCK was collected until the
            # December review, so a conditional cover passed this gate in silence.
            add("qc_passed", "ask", " | ".join(part_covered[:4]) +
                (" ..." if len(part_covered) > 4 else ""))
        else:
            add("qc_passed", "pass",
                f"All {len(targets)} targets are covered by a passing control on the lot "
                f"that was used, within its interval.")

    # 6. the identification
    # Six states are allowed on an isolate, and until the December review this
    # gate read only one of them, so an isolate still in progress, stopped, or
    # sent away left the gate green.
    def _by_state(*states):
        return [i for i in isolates if i["id_status"] in states]

    unconfirmed = _by_state("needs_confirmation")
    unfinished = _by_state("in_progress")
    explainable = _by_state("presumptive", "referred", "stopped")
    if unconfirmed or unfinished:
        said = []
        if unconfirmed:
            said.append(f"{len(unconfirmed)} isolate(s) wait on a confirmatory test")
        if unfinished:
            said.append(f"{len(unfinished)} isolate(s) are still being identified")
        add("identification_confirmed", "block", " and ".join(said) + ".")
    elif explainable:
        add("identification_confirmed", "ask",
            "; ".join(f"{i['isolate_id']}: {i['id_status'].replace('_', ' ')}"
                      for i in explainable[:4]) +
            (" ..." if len(explainable) > 4 else "") +
            ". Say in the report what is being released and what is still to come.")
    elif isolates:
        add("identification_confirmed", "pass", "Every isolate is identified.")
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

    # 9. the one that a person settles
    # 8. the phenotypes, which the bench can now record. A screen that was read
    # as positive and never confirmed is the gap this gate was written for, and
    # it asked the question blindly until the December review.
    open_screens, confirmed_now = [], []
    for iso in isolates:
        for pheno in cases.phenotypes(work, iso["isolate_id"]):
            name = db.one(ref, "SELECT name_en FROM resistance_phenotype WHERE phenotype_id = ?",
                          (pheno["phenotype_id"],)) or {}
            said = f"{iso['isolate_id']} {name.get('name_en', pheno['phenotype_id'])}"
            if pheno["screen"] in ("positive", "equivocal") and \
                    pheno["confirmation"] in ("not_done", "pending"):
                open_screens.append(f"{said}: screen {pheno['screen']}, "
                                    f"confirmation {pheno['confirmation'].replace('_', ' ')}")
            elif pheno["confirmation"] == "confirmed":
                confirmed_now.append(said)
    if open_screens:
        add("phenotype_workup_complete", "block", " | ".join(open_screens[:4]) +
            (" ..." if len(open_screens) > 4 else ""))
    elif confirmed_now:
        add("phenotype_workup_complete", "ask",
            "Confirmed: " + "; ".join(confirmed_now[:4]) +
            ". Confirm the reporting consequence and the infection control notice.")
    else:
        add("phenotype_workup_complete", "ask",
            "No phenotype was screened on this case. Confirm that none was indicated.")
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


#: How the bench writes a stain that showed nothing. A microscopy result is free
#: text ("gram positive cocci in clusters"), so the negatives are listed and
#: anything else counts as something seen. Which words the laboratory uses is
#: Hussein's to settle; until he does, this fails safe by calling an unfamiliar
#: reading positive rather than silently skipping the telephone call.
STAIN_NOT_SEEN = ("", "not done", "pending", "negative", "no", "none",
                  "none seen", "not seen", "no organisms seen", "no organisms",
                  "no growth", "nil")


def _stain_is_positive(result: str) -> bool:
    return (result or "").strip().lower() not in STAIN_NOT_SEEN


def critical_due(ref, work, case: dict) -> list:
    """Which critical result rules this case has triggered.

    All four trigger types are read. Until the December review only organism and
    growth were, so the 10 phenotype rules and the 2 stain rules - the carbapenemase
    call, the vancomycin resistant enterococcus call, the acid fast stain - were
    rules nobody could trigger.
    """
    spec = db.one(ref, "SELECT specimen_group FROM specimen_master WHERE specimen_id = ?",
                  (case["specimen_id"],))
    group = spec["specimen_group"] if spec else ""
    due = []
    isolates = cases.isolates(work, case["case_id"])
    organisms = {i["organism_id"] for i in isolates if i["organism_id"]}
    phenotypes = set()
    stains = {}
    for iso in isolates:
        phenotypes |= {p["phenotype_id"] for p in cases.confirmed_phenotypes(work,
                                                                            iso["isolate_id"])}
        for step in cases.id_steps(work, iso["isolate_id"]):
            if step["test_id"] and _stain_is_positive(step["result"]):
                stains[step["test_id"]] = step["result"]
    for rule in db.rows(ref, "SELECT * FROM critical_result"):
        kind, value = rule["trigger_type"], rule["trigger_value"]
        if kind == "organism" and value in organisms:
            due.append(rule)
        elif kind == "phenotype" and value in phenotypes:
            due.append(rule)
        elif kind == "stain" and value in stains:
            # Only a stain that is read as positive, and only where the test the
            # rule names is the one that was done.
            row = db.one(ref, """SELECT test_class FROM identification_test
                                 WHERE test_id = ?""", (value,))
            if row and row["test_class"] == "microscopy":
                due.append(rule)
        elif kind == "growth" and value == group:
            if any(r["growth"] in ("growth", "mixed") for r in
                   cases.reads(work, case["case_id"])):
                due.append(rule)
    return due


def settled_gates(events: list) -> set:
    """The gates a named person has settled, from the audit trail."""
    return {e["rule_ref"] for e in events if e["step"] in ("release_gate", "override")}


def open_gates(verdicts: list, events: list) -> list:
    """The verdicts that still stand between this case and its report.

    One definition, used by the release page, the report page and the service
    that issues the report, so the three cannot disagree. A gate counts as
    settled when a named person recorded an answer for it, with one exception:
    a gate that is blocked and that the reference table marks as not overridable
    is never settled. A signature written while the gate was only asking a
    question must not carry over once the record has moved on and the same gate
    is blocking; until now the signature won and the blocked gate was waved
    through.
    """
    settled = settled_gates(events)
    out = []
    for v in verdicts:
        if v["state"] == "pass":
            continue
        if v["state"] == "block" and not v["override_allowed"]:
            out.append(v)
        elif v["gate"] not in settled:
            out.append(v)
    return out


def blocked(verdicts: list) -> bool:
    return any(v["state"] == "block" and v["rule"]["blocks_release"] for v in verdicts)


def outstanding_questions(verdicts: list) -> list:
    return [v for v in verdicts if v["state"] == "ask"]
