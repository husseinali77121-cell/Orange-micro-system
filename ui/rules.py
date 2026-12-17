"""The unified rule engine.

Every rule in `data/` used to be shown to the microbiologist and left to them.
This module is the difference between a program that says "this rule applies"
and one that will not let the rule be broken without a named person writing down
why.

Hussein's rule for this engine: a rule never slams a door. It stops the work,
says plainly what it is and why, and then lets the microbiologist carry on - but
only by signing for it. Every block is passable by a named person giving a
reason, and that signature is written into `work_override` and into the audit
trail beside the result. The difference from before is not that the program
refuses; it is that it is no longer possible to break a rule without anyone
knowing who did it and why.

It answers, for one case at a time:

    acceptance(...)        may this specimen be worked up at all
    ast_for_isolate(...)   may this isolate be tested at all
    agent_policy(...)      may this agent be tested, and may its result be reported
    reportable(...)        which results actually appear on the report
    qc_cover(...)          is there a control that covers this lot, now

Each answer carries the rule it came from. Nothing returns "allowed" because no
rule was found to forbid it: where the tables are silent the answer is
`conditional`, which the screens turn into a question that has to be answered in
writing. The only way past a blocking answer is an override row, which names the
rule, the reason and the person. There is no other door.

SPECIALIST_ACKNOWLEDGEMENT is who may sign one. Every blocking decision this
engine returns is signable, by the policy above; what differs between rules is
how loudly the screen says it and what the signature is worth in the audit
trail.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta

from . import db

ALLOW, CONDITIONAL, BLOCK = "allow", "conditional", "block"

# Who may sign past a rule. No rule in this engine is unsignable: the rule is
# shown, and the specialist takes it on their own name.
SPECIALIST_ACKNOWLEDGEMENT = "Microbiologist, by explicit acknowledgement"


class Decision:
    """One answer, with the rule behind it and what it takes to get past it."""

    def __init__(self, state: str, reason: str, rule_ref: str = "",
                 override_allowed: bool = True, override_by: str = "",
                 auto: str = ""):
        self.state = state
        self.reason = reason
        self.rule_ref = rule_ref
        # A blocking answer is always signable. The data may say a rule is not
        # overridable, and that is kept as data; what it changes is who the
        # screen names as able to sign, not whether a signature exists.
        self.override_allowed = override_allowed or state == BLOCK
        self.override_by = override_by or (SPECIALIST_ACKNOWLEDGEMENT
                                           if state == BLOCK else "")
        self.auto = auto          # a category the engine fills in itself, e.g. 'R'

    @property
    def blocked(self) -> bool:
        return self.state == BLOCK

    def __repr__(self):
        return f"Decision({self.state}, {self.rule_ref}, {self.reason[:40]!r})"


# --------------------------------------------------------------- overrides ---

def override(work, case_id: str, scope: str, rule_ref: str, reason: str,
             authorised_by: str) -> str:
    if not reason.strip() or not authorised_by.strip():
        raise ValueError("an override needs a reason and the name of whoever authorised it")
    override_id = f"OVR-{uuid.uuid4().hex[:8]}"
    work.execute("""INSERT INTO work_override (override_id, case_id, scope, rule_ref,
                                               reason_en, authorised_by, at)
                    VALUES (?,?,?,?,?,?,?)""",
                 (override_id, case_id, scope, rule_ref, reason, authorised_by,
                  datetime.now().isoformat(timespec="seconds")))
    work.execute("""INSERT INTO work_event (case_id, at, actor, step, detail, rule_ref)
                    VALUES (?,?,?,?,?,?)""",
                 (case_id, datetime.now().isoformat(timespec="seconds"), authorised_by,
                  "override", f"{scope}: {reason}", rule_ref))
    work.commit()
    return override_id


def overrides(work, case_id: str) -> dict:
    return {r["rule_ref"]: r for r in
            db.rows(work, "SELECT * FROM work_override WHERE case_id = ?", (case_id,))}


def lifted(work, case_id: str, rule_ref: str) -> bool:
    return bool(db.one(work, "SELECT 1 FROM work_override WHERE case_id = ? AND rule_ref = ?",
                       (case_id, rule_ref)))


# -------------------------------------------------------------- acceptance ---

def acceptance_questions(ref, spec: dict) -> list:
    """The acceptance rules that can refuse this specimen, as questions.

    The condition is prose, so the engine does not pretend to read it: it asks
    the microbiologist whether the condition is met and then decides. Deciding
    is the part that was missing.
    """
    rows = db.rows(ref, """
        SELECT * FROM acceptance_rules
        WHERE decision IN ('reject', 'accept_with_comment', 'conditional')
          AND ((scope_type = 'all')
            OR (scope_type = 'group'    AND scope_value = ?)
            OR (scope_type = 'specimen' AND scope_value = ?))
        ORDER BY CASE decision WHEN 'reject' THEN 0 ELSE 1 END, severity DESC, rule_id""",
        (spec["specimen_group"], spec["specimen_id"]))
    return rows


def acceptance(ref, spec: dict, met: list) -> Decision:
    """`met` is the ids of the rules whose condition the microbiologist says is true."""
    questions = {r["rule_id"]: r for r in acceptance_questions(ref, spec)}
    rejecting = [questions[r] for r in met if r in questions
                 and questions[r]["decision"] == "reject"]
    if rejecting:
        rule = rejecting[0]
        return Decision(BLOCK,
                        f"{rule['condition_en']} — {rule['action_en']}",
                        rule["rule_id"],
                        override_by=("Scientific officer" if rule["override_allowed"]
                                     else SPECIALIST_ACKNOWLEDGEMENT))
    commenting = [questions[r] for r in met if r in questions]
    if commenting:
        return Decision(CONDITIONAL,
                        "; ".join(f"{r['rule_id']}: {r['report_comment_en'] or r['reason_en']}"
                                  for r in commenting),
                        commenting[0]["rule_id"])
    return Decision(ALLOW, "No acceptance rule was reported as met.")


# ------------------------------------------------------- may this be tested ---

def ast_for_isolate(ref, organism_id: str, specimen_group: str,
                    group_id: str = "") -> Decision:
    """Whether susceptibility may be done on this organism from this site.

    Two tables decide, and neither of them was being obeyed before: the
    organism's role at that site, and any reporting rule that forbids a
    susceptibility report for the organism outright.

    Group scope is read here too; it was skipped before. The five rules written
    at `all` scope are deliberately NOT read here: each of them states a
    condition ("an agent suppressed by intrinsic resistance but a result exists")
    rather than a ban on the isolate, and each is enforced where that condition
    is computed. Reading them here would refuse every isolate in the laboratory.
    """
    for rule in db.rows(ref, """SELECT * FROM ast_reporting_rule
                                WHERE action = 'force_not_reported'
                                  AND ((scope_type = 'organism' AND scope_value = ?)
                                    OR (scope_type = 'group' AND scope_value = ?)
                                    OR (scope_type = 'specimen_group' AND scope_value = ?))""",
                        (organism_id, group_id, specimen_group)):
        return Decision(BLOCK, f"{rule['condition_en']} — {rule['report_comment_en']}",
                        rule["ast_rule_id"])

    plaus = db.one(ref, """SELECT * FROM organism_site_plausibility
                           WHERE organism_id = ? AND scope_value IN (?, '*')
                           ORDER BY scope_value DESC LIMIT 1""",
                   (organism_id, specimen_group))
    if not plaus:
        return Decision(CONDITIONAL,
                        "No rule records what this organism means at this site, so the "
                        "decision to test it has to be made and written down.", "")
    if plaus["ast_rule"] == "no":
        return Decision(BLOCK,
                        f"At this site the organism is recorded as {plaus['role']}. "
                        f"{plaus['rationale_en']}",
                        plaus["plausibility_id"], override_by="Scientific officer")
    if plaus["ast_rule"] == "conditional":
        return Decision(CONDITIONAL,
                        f"{plaus['role']} at this site. {plaus['rationale_en']}",
                        plaus["plausibility_id"])
    return Decision(ALLOW, f"{plaus['role']} at this site.", plaus["plausibility_id"])


def agent_policy(ref, organism_id: str, agent_id: str, panel_row: dict | None = None,
                 method_row: dict | None = None) -> Decision:
    """Whether this agent may be tested, and what happens to its result.

    Intrinsic resistance comes first, because a result that cannot be true must
    not be entered at all:

        do_not_test      the agent is not offered and no value may be entered
        report_resistant the category is filled in by the table, not measured
        suppress_result  the value may be recorded and never reaches the report
    """
    for ir in db.rows(ref, """SELECT * FROM v_organism_intrinsic_resistance
                              WHERE organism_id = ? AND agent_id = ?""",
                      (organism_id, agent_id)):
        if ir["action"] == "do_not_test":
            return Decision(BLOCK,
                            f"Intrinsically resistant: {ir['mechanism_en']} "
                            f"The result could not be true, so it is not entered.",
                            ir["ir_id"])
        if ir["action"] == "report_resistant":
            return Decision(ALLOW, f"Reported resistant by the table: {ir['mechanism_en']}",
                            ir["ir_id"], auto="R")
        if ir["action"] == "suppress_result":
            return Decision(CONDITIONAL,
                            f"May be tested, never reported: {ir['mechanism_en']}",
                            ir["ir_id"])

    # available_in_house on the method and tested_in_house on the agent were
    # both stored and never read: method_row was never passed in, and the one
    # line that used it read it with .get, which a database row does not carry.
    # 'no' and 'unknown' are not the same answer. A laboratory that has recorded
    # it cannot run a method must not report it; a laboratory that has recorded
    # nothing is the state this reference data is actually in, for all 23
    # methods and all 129 agents, so that stops no work and is said on the
    # result instead.
    unrecorded = []
    if method_row is not None:
        state = _value(method_row, "available_in_house") or "unknown"
        name = _value(method_row, "method") or "this method"
        if state == "no":
            return Decision(BLOCK,
                            f"The laboratory has recorded that it cannot run {name}. "
                            f"Scientific possibility is not laboratory capability.",
                            _value(method_row, "method_id"),
                            override_by="Scientific officer")
        if state != "yes":
            unrecorded.append(f"the laboratory has not recorded whether it can run {name}")

    agent = db.one(ref, "SELECT tested_in_house, name_en FROM antimicrobial_master "
                        "WHERE agent_id = ?", (agent_id,))
    if agent is not None:
        if agent["tested_in_house"] == "no":
            return Decision(BLOCK,
                            f"The laboratory has recorded that it does not test "
                            f"{agent['name_en']}.", agent_id,
                            override_by="Scientific officer")
        if agent["tested_in_house"] != "yes":
            unrecorded.append("nor whether it tests this agent")

    if unrecorded:
        return Decision(CONDITIONAL,
                        "May be tested, and " + ", ".join(unrecorded) +
                        ". Record the laboratory's own capability before these results "
                        "are relied on.", "capability_not_recorded")
    return Decision(ALLOW, "No rule forbids testing this agent.")


def _value(row, key: str):
    """One field of a row that may be a dict or a database row."""
    try:
        return row[key]
    except (KeyError, IndexError):
        return ""


# -------------------------------------------------- what reaches the report ---

HELD_MODES = {"cascade", "on_request", "selective"}


def report_policy(ref, panel_row: dict) -> Decision:
    """What the panel's report mode does to a finished result."""
    mode = panel_row["report_mode"]
    if mode == "suppress":
        return Decision(BLOCK,
                        panel_row["report_comment_en"] or
                        "Tested for the laboratory's own use and never reported.",
                        panel_row.get("panel_agent_id", ""))
    if mode == "cascade":
        return Decision(CONDITIONAL,
                        f"Released only when: {panel_row['cascade_trigger_en'] or 'the cascade trigger is met'}",
                        panel_row.get("panel_agent_id", ""))
    if mode == "on_request":
        return Decision(CONDITIONAL,
                        "Reported only against a request that is recorded with the result.",
                        panel_row.get("panel_agent_id", ""))
    if mode == "selective":
        return Decision(CONDITIONAL,
                        "Selective reporting: released only when the selective criterion is "
                        "met, and the reason is recorded.",
                        panel_row.get("panel_agent_id", ""))
    return Decision(ALLOW, "Routine reporting.")


def release_agent(work, case_id: str, isolate_id: str, agent_id: str, reason: str,
                  released_by: str) -> None:
    if not reason.strip() or not released_by.strip():
        raise ValueError("releasing a held agent needs a reason and a name")
    work.execute("""INSERT INTO work_ast_release (release_id, case_id, isolate_id, agent_id,
                                                  reason_en, released_by, at)
                    VALUES (?,?,?,?,?,?,?)""",
                 (f"REL-{uuid.uuid4().hex[:8]}", case_id, isolate_id, agent_id, reason,
                  released_by, datetime.now().isoformat(timespec="seconds")))
    work.commit()


def released_agents(work, isolate_id: str) -> dict:
    return {r["agent_id"]: r for r in
            db.rows(work, "SELECT * FROM work_ast_release WHERE isolate_id = ?", (isolate_id,))}


# An identification in one of these states carries no susceptibility on the
# report. The report used to print "NOT REPORTED, confirmatory test outstanding"
# and the susceptibility table underneath it, which reads as a result.
ID_STATES_WITHOUT_SUSCEPTIBILITY = {"needs_confirmation", "in_progress", "stopped", "referred"}


def reportable(ref, work, case_id: str, isolate_id: str, results: list,
               panel_by_agent: dict, id_status: str = "", organism_id: str = "",
               group_id: str = "", specimen_group: str = "") -> list:
    """Filter finished results down to the ones that may be printed.

    This is the function the report is built from. It is the engine, not the
    screen, that decides, so hiding or disabling a button cannot change it.
    """
    return [row for row, reason
            in _report_decisions(ref, work, isolate_id, results, panel_by_agent, id_status,
                                 organism_id, group_id, specimen_group)
            if reason is None]


def withheld(ref, work, isolate_id: str, results: list, panel_by_agent: dict,
             id_status: str = "", organism_id: str = "", group_id: str = "",
             specimen_group: str = "") -> list:
    """The results reportable() did not print, each with the reason it was held.

    The bench has to be able to see what was withheld and why, otherwise
    fail-closed looks like data loss. This is for the screen, not the report.
    """
    return [dict(r, withheld_reason=reason)
            for r, reason in _report_decisions(ref, work, isolate_id, results,
                                               panel_by_agent, id_status, organism_id,
                                               group_id, specimen_group)
            if reason is not None]


# ------------------------------------------------ the reporting rules -------
# 37 rules sit in ast_reporting_rule and until the December review the engine
# read one action of one of them. The AST page listed every rule under the
# heading "applied", which told the technologist something that was not true.
#
# Two things were missing: nothing resolved action_target, which holds an agent
# id, a drug class, a drug subclass or the name of a flag column; and nothing
# recorded a resistance phenotype, so the 13 rules scoped to one could never
# match. Both exist now.

#: The actions the engine carries out, and in one line what it does.
ENFORCED_ACTIONS = {
    "force_not_reported": "no susceptibility is issued for this isolate",
    "suppress_agent": "the agent is held off the report",
    "force_resistant": "the category is reported resistant whatever the value shows",
    "require_confirmation": "the agent is held until the confirmation is recorded",
    "add_comment": "the comment is printed with the result",
}

#: The actions the engine does not carry out, and what each waits on. The page
#: says this in these words rather than calling them applied.
UNENFORCED_ACTIONS = {
    "notify_clinician": "telephoned under the critical result rules, not by this rule",
    "release_agent": "a held agent is released by name on this page, not automatically",
    "refer_out": "the isolate is referred by hand; the laboratory has no referral record yet",
}


def agents_in_target(ref, target: str) -> set:
    """Which agents an ast_reporting_rule.action_target names.

    One column, four kinds of value, and nothing read it before:

        AB-001          one agent
        beta_lactam     every agent of that drug class
        cephalosporin_3 every agent of that drug subclass
        urinary_only    every agent the master marks with that flag

    An empty target is not an agent at all: the rule is about the isolate.
    """
    target = (target or "").strip()
    if not target:
        return set()
    if target.startswith("AB-"):
        return {target}
    if target == "urinary_only":
        return {r["agent_id"] for r in
                db.rows(ref, "SELECT agent_id FROM antimicrobial_master WHERE urinary_only = 1")}
    return {r["agent_id"] for r in
            db.rows(ref, """SELECT agent_id FROM antimicrobial_master
                            WHERE drug_class = ? OR drug_subclass = ?""", (target, target))}


def reporting_actions(ref, work, isolate_id: str, organism_id: str, group_id: str,
                      specimen_group: str) -> list:
    """Every reporting rule that is in force on this isolate, resolved.

    [{rule, action, agents, whole_isolate}]. Phenotype-scoped rules are in force
    only where a person recorded that phenotype as confirmed: a positive screen
    is not a confirmation, and the table says which test confirms it.

    Rules written at `all` scope are not returned. Each of the five states a
    condition the engine computes elsewhere - an agent suppressed by intrinsic
    resistance, growth called insignificant, a missing breakpoint, an unapproved
    rule - except the urinary-only one, which is a site condition and is
    returned when the specimen is not urine.
    """
    from . import cases
    confirmed = {p["phenotype_id"] for p in cases.confirmed_phenotypes(work, isolate_id)} \
        if isolate_id else set()
    out = []
    for rule in db.rows(ref, "SELECT * FROM ast_reporting_rule ORDER BY ast_rule_id"):
        scope, value = rule["scope_type"], rule["scope_value"]
        if scope == "organism":
            in_force = value == organism_id
        elif scope == "group":
            in_force = value == group_id
        elif scope == "specimen_group":
            in_force = value == specimen_group
        elif scope == "phenotype":
            in_force = value in confirmed
        elif scope == "all":
            in_force = (rule["action_target"] or "").strip() == "urinary_only" \
                and specimen_group != "urine"
        else:
            in_force = False
        if not in_force:
            continue
        agents = agents_in_target(ref, rule["action_target"])
        out.append({"rule": rule, "action": rule["action"], "agents": agents,
                    "whole_isolate": not agents})
    return out


def forced_resistant(ref, work, isolate_id: str, agent_id: str, organism_id: str,
                     group_id: str, specimen_group: str) -> dict | None:
    """The rule that makes this agent resistant, whatever the measurement says.

    This is the rule that stops a laboratory reporting a cephalosporin as
    susceptible for an MRSA isolate, and it was listed but never carried out.
    """
    for item in reporting_actions(ref, work, isolate_id, organism_id, group_id, specimen_group):
        if item["action"] == "force_resistant" and agent_id in item["agents"]:
            return item["rule"]
    return None


def confirmation_recorded(work, isolate_id: str, phenotype_id: str) -> bool:
    """Whether the phenotype a rule waits on has been settled either way."""
    row = db.one(work, """SELECT confirmation FROM work_phenotype
                          WHERE isolate_id = ? AND phenotype_id = ?""",
                 (isolate_id, phenotype_id))
    return bool(row) and row["confirmation"] in ("confirmed", "excluded")


def _report_decisions(ref, work, isolate_id: str, results: list, panel_by_agent: dict,
                      id_status: str = "", organism_id: str = "", group_id: str = "",
                      specimen_group: str = "") -> list:
    """(row, None) for a result that is printed, (row, reason) for one that is not.

    Fail closed. A result reaches the report when the panel says it may, or when
    a named person released it; anything else is withheld. Until the December
    review an agent with no panel row was printed "as recorded", and the
    reported flag on the result was never read at all.
    """
    released = released_agents(work, isolate_id)
    # Always asked. A phenotype-scoped rule needs no organism or site to be in
    # force: the confirmation recorded on the isolate is what puts it in force.
    actions = reporting_actions(ref, work, isolate_id, organism_id, group_id,
                                specimen_group) if isolate_id else []
    suppressed, forced, awaiting, comments = {}, {}, {}, {}
    for item in actions:
        rule, action = item["rule"], item["action"]
        for agent_id in (item["agents"] or {"*"}):
            if action in ("suppress_agent", "force_not_reported"):
                suppressed.setdefault(agent_id, rule)
            elif action == "force_resistant":
                forced.setdefault(agent_id, rule)
            elif action == "require_confirmation":
                # Scoped to a phenotype, the rule is satisfied once that
                # phenotype has been settled either way; otherwise the bench has
                # to record the test the rule names.
                if rule["scope_type"] == "phenotype" and \
                        confirmation_recorded(work, isolate_id, rule["scope_value"]):
                    continue
                awaiting.setdefault(agent_id, rule)
            elif action == "add_comment":
                comments.setdefault(agent_id, []).append(rule)

    def _for(agent_id, table):
        return table.get(agent_id) or table.get("*")

    out = []
    for r in results:
        note = ""
        if r["agent_id"] in released:
            note = f"released by {released[r['agent_id']]['released_by']}: " \
                   f"{released[r['agent_id']]['reason_en']}"
        if id_status in ID_STATES_WITHOUT_SUSCEPTIBILITY and not note:
            out.append((r, f"the identification is {id_status.replace('_', ' ')}; no "
                           f"susceptibility is reported until it is confirmed"))
            continue
        panel_row = panel_by_agent.get(r["agent_id"])
        if panel_row is None:
            if note:
                out.append((dict(r, report_note=note + " (not on this organism's panel)"), None))
            else:
                out.append((r, "not on this organism's panel; a named release is needed "
                               "before it can be reported"))
            continue
        if not _is_reported(r):
            if note:
                out.append((dict(r, report_note=note + " (recorded as not reported)"), None))
            else:
                out.append((r, "recorded as not reported at the bench"))
            continue
        policy = report_policy(ref, panel_row)
        if policy.state == BLOCK:
            out.append((r, policy.reason))
            continue
        if policy.state == CONDITIONAL and r["agent_id"] not in released:
            out.append((r, policy.reason))
            continue

        # The reporting rules, which were listed and never carried out.
        held = _for(r["agent_id"], suppressed)
        if held and not note:
            out.append((r, f"{held['ast_rule_id']}: {held['report_comment_en']}"))
            continue
        wait = _for(r["agent_id"], awaiting)
        if wait and not note:
            out.append((r, f"{wait['ast_rule_id']}: {wait['report_comment_en']}"))
            continue

        printed = dict(r, report_note=note)
        force = _for(r["agent_id"], forced)
        if force:
            # Reported resistant whatever the measurement shows. The measured
            # value is kept beside it, because the bench has to see both.
            printed["measured_category"] = r["category"]
            printed["category"] = "R"
            printed["forced_by"] = force["ast_rule_id"]
            printed["report_note"] = "; ".join(
                x for x in (note, f"{force['ast_rule_id']}: {force['report_comment_en']}") if x)
        said = comments.get(r["agent_id"], []) + comments.get("*", [])
        if said:
            printed["report_note"] = "; ".join(
                x for x in [printed.get("report_note", "")] +
                [f"{c['ast_rule_id']}: {c['report_comment_en']}" for c in said] if x)
        out.append((printed, None))
    return out


def _is_reported(row) -> bool:
    """work_ast.reported, defaulting to reported when the column is absent."""
    try:
        keys = row.keys()
    except AttributeError:
        keys = row
    if "reported" not in keys:
        return True
    value = row["reported"]
    return value is None or int(value) == 1


# ---------------------------------------------------------------------- QC ---

WINDOW_DAYS = {"daily": 1, "each_run": 1, "weekly": 7, "monthly": 31}

# These two are tied to the material, not to the clock: the control answers for
# the lot it was run on and for no other, however recent it is.
PER_LOT_FREQUENCIES = {"each_lot", "each_shipment"}


def qc_cover(ref, work, target_type: str, target_id: str, lot_number: str = "",
             at: str = "") -> Decision:
    """Is there a control that covers THIS lot, now?

    A passing control on a different lot, or one older than the schedule's own
    interval, does not cover the work in front of you. That was the gap the
    review found, and it is the difference between a QC record and QC.
    """
    when = at or datetime.now().isoformat(timespec="seconds")
    schedules = db.rows(ref, """SELECT * FROM qc_schedule
                                WHERE target_type = ? AND target_id = ?""",
                        (target_type, target_id))
    if not schedules:
        return Decision(BLOCK, f"No control is scheduled for {target_type} {target_id}.", "")

    verdicts = []
    for sched in schedules:
        frequency = sched["frequency"]
        by_lot = frequency in PER_LOT_FREQUENCIES
        if by_lot and not lot_number:
            # 179 of 212 scheduled controls are per lot or per shipment, and a
            # control proves nothing about a lot nobody named.
            verdicts.append(Decision(BLOCK,
                            f"{target_type} {target_id} is controlled {frequency.replace('_', ' ')} "
                            f"and the lot in use was not recorded, so no control can be matched "
                            f"to it.", sched["qc_id"]))
            continue
        # Keyed on this scheduled control, not merely on the target. A medium
        # usually has more than one (81 of 131 targets do: a growth control and
        # an inhibition control), and until the December review a pass on any one
        # of them answered for all of them.
        params = [sched["qc_id"], target_type, target_id]
        sql = """SELECT * FROM work_qc_result
                 WHERE qc_id = ? AND target_type = ? AND target_id = ? AND outcome = 'pass'
                   AND trim(lot_number) != ''"""
        if by_lot:
            sql += " AND lot_number = ?"
            params.append(lot_number)
        sql += " ORDER BY run_at DESC LIMIT 1"
        last = db.one(work, sql, params)

        if not last:
            which = f"{sched['qc_id']} ({sched['qc_role']} control)"
            if by_lot:
                verdicts.append(Decision(BLOCK,
                                f"No passing {which} on record for lot {lot_number}. A control "
                                f"that passed on another lot does not cover this one.",
                                sched["qc_id"]))
            else:
                verdicts.append(Decision(BLOCK,
                                f"No passing {which} with a recorded lot number for "
                                f"{target_type} {target_id}.", sched["qc_id"]))
            continue

        window = WINDOW_DAYS.get(frequency)
        if window is not None:
            age = datetime.fromisoformat(when) - datetime.fromisoformat(last["run_at"])
            if age > timedelta(days=window):
                verdicts.append(Decision(BLOCK,
                                f"The last passing control is {age.days} days old and this "
                                f"target is controlled {frequency.replace('_', ' ')}.",
                                sched["qc_id"]))
        if last["expiry"].strip():
            try:
                if date.fromisoformat(last["expiry"]) < date.fromisoformat(when[:10]):
                    verdicts.append(Decision(BLOCK,
                                    f"The controlled lot expired on {last['expiry']}.",
                                    sched["qc_id"]))
            except ValueError:
                pass
        if sched["strain_available"] != "yes":
            verdicts.append(Decision(CONDITIONAL,
                            f"The control passed, but the laboratory has not recorded that it "
                            f"holds {sched['strain_designation'] or sched['control_organism_id']}.",
                            sched["qc_id"]))
    # Worst first. Until the December review the loop returned on the first
    # schedule it could judge, so a conditional on the growth control hid a
    # missing inhibition control behind it.
    for state in (BLOCK, CONDITIONAL):
        same = [v for v in verdicts if v.state == state]
        if same:
            if len(same) == 1:
                return same[0]
            return Decision(state, " | ".join(v.reason for v in same),
                            ", ".join(v.rule_ref for v in same))
    return Decision(ALLOW, f"Covered by a passing control on lot {lot_number or '(not stated)'}, "
                           f"for each of the {len(schedules)} control(s) scheduled.")


def results_affected_by(work, target_type: str, target_id: str, failed_at: str) -> list:
    """Which cases used this target since the last passing control before the failure.

    A failed control is not only about today's run: it reaches back to the last
    time the control passed, which is what qc_rule says and what nothing was
    computing.
    """
    last_pass = db.one(work, """SELECT run_at FROM work_qc_result
                                WHERE target_type = ? AND target_id = ? AND outcome = 'pass'
                                  AND run_at < ? ORDER BY run_at DESC LIMIT 1""",
                       (target_type, target_id, failed_at))
    since = last_pass["run_at"] if last_pass else "0000"
    if target_type == "medium":
        return db.rows(work, """SELECT DISTINCT case_id FROM work_plate
                                WHERE media_id = ? AND plated_at >= ? AND plated_at <= ?""",
                       (target_id, since, failed_at))
    return db.rows(work, """SELECT DISTINCT case_id FROM work_event
                            WHERE rule_ref = ? AND at >= ? AND at <= ?""",
                   (target_id, since, failed_at))


# ------------------------------------------------------- patient factors -----

def factor_conflicts(ref, factor_ids: list) -> list:
    """Two factors from the same mutually exclusive group cannot both be true."""
    if not factor_ids:
        return []
    marks = ",".join("?" * len(factor_ids))
    rows = db.rows(ref, f"""SELECT factor_id, name_en, mutually_exclusive_group
                            FROM patient_factor
                            WHERE factor_id IN ({marks})
                              AND mutually_exclusive_group != ''""", factor_ids)
    seen, clashes = {}, []
    for r in rows:
        group = r["mutually_exclusive_group"]
        if group in seen:
            clashes.append((group, seen[group], r["name_en"]))
        else:
            seen[group] = r["name_en"]
    return clashes


# --------------------------------------------- the patient, on the panel -----

SERIOUS_VERDICTS = {"contraindicated": "🔴", "avoid": "🟠",
                    "specialist_decision": "🟠", "adjust_dose": "🟡"}


def patient_flags(ref, agent_id: str, specimen_group: str, factor_ids: list) -> list:
    """What the patient's own dimensions say about this agent, on the panel.

    Pregnancy, renal and hepatic function, allergy, age and severity change
    which agents a microbiologist should be looking at before the first value is
    entered, not only when the report is written. This is shown beside the agent
    on the panel - and it never removes the agent, because this is a laboratory
    answer about an organism and the patient note sits next to it, never inside
    it.
    """
    if not factor_ids:
        return []
    marks = ",".join("?" * len(factor_ids))
    rows = db.rows(ref, f"""SELECT * FROM v_therapeutic_view
                            WHERE agent_id = ?
                              AND (site_scope_type = 'all' OR site_scope_value IN (?, '*'))
                              AND factor_id IN ({marks})
                            ORDER BY CASE verdict WHEN 'contraindicated' THEN 0
                                                  WHEN 'avoid' THEN 1
                                                  WHEN 'specialist_decision' THEN 2
                                                  WHEN 'adjust_dose' THEN 3 ELSE 4 END""",
                   [agent_id, specimen_group, *factor_ids])
    return [dict(r, icon=SERIOUS_VERDICTS.get(r["verdict"], "🟢")) for r in rows]


def worst_flag(flags: list) -> dict | None:
    return flags[0] if flags and flags[0]["verdict"] in SERIOUS_VERDICTS else None
