#!/usr/bin/env python3
"""Write the phase 5 review files: what has to be controlled, what holds a
result back, and the questions the laboratory still has to answer."""

from __future__ import annotations

import csv
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REVIEW = os.path.join(ROOT, "review")
os.makedirs(REVIEW, exist_ok=True)
con = sqlite3.connect(os.path.join(HERE, "orange_micro.db"))
con.row_factory = sqlite3.Row
q = lambda s, p=(): [dict(r) for r in con.execute(s, p)]


def table(rows, cols):
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in rows:
        out.append("| " + " | ".join(str(r.get(c, "") or "").replace("|", "/")
                                     for c in cols) + " |")
    return "\n".join(out) + "\n"


lines = ["# QC and reporting layer, for review", "",
         "Phase 5 decides whether a result may be released at all. Everything here is seed "
         "data until it carries your signature.", ""]

lines += ["## The release gates", "",
          "Each row is a reason a result is held back. Three of them are the fail-safe the "
          "whole project rests on, and the build refuses to run without them: "
          "`rules_approved`, `qc_passed`, `breakpoint_present`.", ""]
lines.append(table(q("SELECT * FROM release_rule ORDER BY release_id"),
                   ["release_id", "gate", "severity", "blocks_release", "override_allowed",
                    "condition_en", "rationale_en"]))

lines += ["## What a failed control holds", ""]
lines.append(table(q("SELECT * FROM qc_rule ORDER BY qc_rule_id"),
                   ["qc_rule_id", "scope_type", "scope_value", "condition_en", "hold_scope",
                    "action_en"]))

lines += ["## The control schedule", "",
          f"{q('SELECT count(*) n FROM qc_schedule')[0]['n']} scheduled controls. "
          f"The full list is in `qc_schedule_review.csv`; the summary by type is here.", ""]
lines.append(table(q("""SELECT target_type, frequency, count(*) AS rows,
                               sum(CASE WHEN strain_available = 'yes' THEN 1 ELSE 0 END)
                                   AS strain_confirmed
                        FROM qc_schedule GROUP BY target_type, frequency
                        ORDER BY target_type, frequency"""),
                   ["target_type", "frequency", "rows", "strain_confirmed"]))

lines += ["## The report templates", ""]
lines.append(table(q("SELECT * FROM report_template ORDER BY template_id"),
                   ["template_id", "scope_type", "scope_value", "no_growth_en",
                    "quantity_shown", "show_therapeutic", "needs_decision"]))

lines += ["## What is telephoned rather than printed", ""]
lines.append(table(q("SELECT * FROM critical_result ORDER BY crit_id"),
                   ["crit_id", "trigger_type", "trigger_value", "condition_en",
                    "call_within_min", "needs_decision"]))

with open(os.path.join(REVIEW, "qc_review.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines))

rows = q("SELECT * FROM v_qc_plan ORDER BY target_type, target_id")
with open(os.path.join(REVIEW, "qc_schedule_review.csv"), "w", newline="",
          encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

pending = q("SELECT * FROM v_pending_qc_review ORDER BY table_name, row_key")
with open(os.path.join(REVIEW, "qc_pending.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(pending[0].keys()))
    w.writeheader()
    w.writerows(pending)

unknown = q("SELECT count(*) n FROM qc_schedule WHERE strain_available != 'yes'")[0]["n"]
questions = f"""# QC and reporting: what the laboratory still has to answer

## 1. The control strain inventory ({unknown} scheduled controls)

Every scheduled control names a strain, and `strain_available` is `unknown` for
{unknown} of them. Until the inventory is recorded, the `strain_inventory_known`
gate holds every result that depends on an uncontrolled medium, method or
reagent. This is not a formality: a medium whose control strain the laboratory
cannot obtain cannot be quality controlled, and a result from it cannot be
defended.

What is needed: for each strain in `review/qc_schedule_review.csv`, whether Orange
Lab holds it, can obtain it, or cannot. Anything in the third group is taken out
of the active set rather than left looking available.

## 2. How often susceptibility control is run

The schedule says `each_run`, which is the safe side of CLSI M100. Weekly control
is allowed only after 20 or 30 consecutive days are documented in range. Which
one applies here depends on records this project has not seen.

## 3. The call list and the time limit

`critical_result` says what must be telephoned and what must be recorded, and does
not say to whom or within how many minutes, because that is agreed between the
laboratory and the clinicians, not read from a standard. Every row carries an
empty `call_within_min` on purpose.

## 4. Five AST methods have no control strain recorded

ASM-005, ASM-006, ASM-007, ASM-017 and ASM-023 carry no QC strain from phase 4.
Their schedule rows are flagged `needs_decision = 1`. M100 Table 4 names the
strain; which one applies to each group has to be entered.

## 5. The notifiable organism route

{len(q("SELECT 1 FROM critical_result WHERE needs_decision = 1"))} critical rows are
flagged because the Egyptian notification route is not recorded: who is notified,
on what form, and how fast.

## 6. The equipment QC rules are laboratory policy

QCR-013 and QCR-014 are flagged: what happens to already released reports after a
late-discovered failure, and which equipment is in scope, are the laboratory's own
decisions.
"""
with open(os.path.join(REVIEW, "qc_open_questions.md"), "w", encoding="utf-8") as fh:
    fh.write(questions)

print("review/qc_review.md, qc_schedule_review.csv, qc_pending.csv, qc_open_questions.md")
