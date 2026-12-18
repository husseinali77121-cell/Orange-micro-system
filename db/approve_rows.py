#!/usr/bin/env python3
"""Sign reviewed rows, one layer at a time.

This is the generic twin of db/approve_breakpoints.py: the same two-step rule
(loading a row and vouching for it are different acts) applied to every
scientific table in the project, so the Streamlit review page and the command
line share one implementation instead of two.

Two rules it will not bend:

  * A row whose needs_decision flag is 1 is never signed in bulk. That flag means
    the row waits on a fact nobody in this project owns - a supplier's product, a
    local regulation, a missing table - and a blanket approval would bury the
    question instead of answering it.
  * Every signature writes one rule_audit row naming who signed, when, and what
    the row says.

Usage:
    python3 db/approve_rows.py --layer specimen --as "Hussein (scientific officer)"
    python3 db/approve_rows.py --layer all --as "..." --dry-run
    python3 db/approve_rows.py --layer identification --revoke \
            --as "Hussein (scientific officer)" --reason "CLSI table superseded"
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")

# table name -> (csv file, id column, label column)
TABLES = {
    "specimen_source_master": ("specimen_source_master.csv", "source_id", "source_name_en"),
    "collection_methods": ("collection_methods.csv", "method_id", "method_name_en"),
    "specimen_master": ("specimen_master.csv", "specimen_id", "name_en"),
    "acceptance_rules": ("acceptance_rules.csv", "rule_id", "condition_en"),
    "culture_media_master": ("culture_media_master.csv", "media_id", "name_en"),
    "incubation_protocol": ("incubation_protocol.csv", "protocol_id", "name_en"),
    "patient_factor": ("patient_factor.csv", "factor_id", "name_en"),
    "culture_plan": ("culture_plan.csv", "plan_id", "indication_en"),
    "growth_interpretation_rule": ("growth_interpretation_rule.csv", "rule_id", "condition_en"),
    "organism_master": ("organism_master.csv", "organism_id", "name_en"),
    "identification_test": ("identification_test.csv", "test_id", "name_en"),
    "identification_node": ("identification_node.csv", "node_id", "outcome_ref"),
    "organism_site_plausibility": ("organism_site_plausibility.csv", "plausibility_id", "organism_id"),
    "high_risk_organism": ("high_risk_organism.csv", "organism_id", "trigger_en"),
    "antimicrobial_master": ("antimicrobial_master.csv", "agent_id", "name_en"),
    "ast_organism_group": ("ast_organism_group.csv", "group_id", "name_en"),
    "ast_group_member": ("ast_group_member.csv", "member_id", "organism_id"),
    "intrinsic_resistance": ("intrinsic_resistance.csv", "ir_id", "organism_scope_value"),
    "ast_method": ("ast_method.csv", "method_id", "method"),
    "ast_panel": ("ast_panel.csv", "panel_id", "indication_en"),
    "ast_panel_agent": ("ast_panel_agent.csv", "panel_agent_id", "agent_id"),
    "resistance_phenotype": ("resistance_phenotype.csv", "phenotype_id", "name_en"),
    "ast_reporting_rule": ("ast_reporting_rule.csv", "ast_rule_id", "condition_en"),
    "breakpoint": ("breakpoint.csv", "breakpoint_id", "agent_id"),
    "therapeutic_appropriateness": ("therapeutic_appropriateness.csv", "ta_id", "agent_id"),
    "qc_schedule": ("qc_schedule.csv", "qc_id", "target_id"),
    "qc_rule": ("qc_rule.csv", "qc_rule_id", "condition_en"),
    "report_template": ("report_template.csv", "template_id", "scope_value"),
    "release_rule": ("release_rule.csv", "release_id", "gate"),
    "critical_result": ("critical_result.csv", "crit_id", "trigger_value"),

    # Six tables carried review_date and reviewed_by and were not in this list,
    # so 423 rows could be loaded and never vouched for, 276 of them unsigned.
    # Three are keyed on a pair of columns, which is why they were left out: an
    # id column of one name does not exist for them.
    "guideline_source": ("guideline_source.csv", "source_ref", "title"),
    "reference_hierarchy": ("reference_hierarchy.csv", "hierarchy_id", "role_en"),
    "specimen_collection_method": ("specimen_collection_method.csv",
                                   ("specimen_id", "method_id"), "acceptability"),
    "culture_plan_media": ("culture_plan_media.csv", ("plan_id", "media_id"), "media_role"),
    "identification_entry": ("identification_entry.csv", "entry_id", "root_node_id"),
    "media_qc_organism": ("media_qc_organism.csv", ("media_id", "organism_id"),
                          "expected_result_en"),
}

LAYERS = {
    "sources": ["guideline_source", "reference_hierarchy"],
    "specimen": ["specimen_source_master", "collection_methods", "specimen_master",
                 "specimen_collection_method", "acceptance_rules"],
    "culture": ["culture_media_master", "incubation_protocol", "patient_factor",
                "culture_plan", "culture_plan_media", "growth_interpretation_rule"],
    "identification": ["organism_master", "identification_test", "identification_node",
                       "identification_entry", "organism_site_plausibility",
                       "high_risk_organism"],
    "ast": ["antimicrobial_master", "ast_organism_group", "ast_group_member",
            "intrinsic_resistance", "ast_method", "ast_panel", "ast_panel_agent",
            "resistance_phenotype", "ast_reporting_rule", "breakpoint",
            "therapeutic_appropriateness"],
    "qc": ["qc_schedule", "qc_rule", "media_qc_organism", "report_template",
           "release_rule", "critical_result"],
}

JUSTIFICATION = (
    "Approved by the scientific officer subject to conformity with the current "
    "guidelines. The row was reviewed as authored; nothing was interpreted or inferred."
)


def _read(name):
    with open(os.path.join(DATA, name), newline="", encoding="utf-8") as fh:
        rows = list(csv.reader(fh))
    return rows[0], rows[1:]


def _write(name, header, body):
    with open(os.path.join(DATA, name), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(body)


def _row_id(row, col, id_col) -> str:
    """The row's identity. Three tables are keyed on a pair of columns, so the
    audit record names both, joined, rather than half of the key."""
    if isinstance(id_col, tuple):
        return "+".join(row[col[c]] for c in id_col)
    return row[col[id_col]]


def _waits_on_a_decision(row, col) -> bool:
    """guideline_source carries no needs_decision column; nothing in it waits."""
    return "needs_decision" in col and row[col["needs_decision"]] == "1"


def counts(table: str) -> dict:
    """How many rows of this table are signed, unsigned, or waiting on a decision."""
    csv_name, id_col, _ = TABLES[table]
    header, body = _read(csv_name)
    col = {n: i for i, n in enumerate(header)}
    signed = unsigned = decision = 0
    for row in body:
        if _waits_on_a_decision(row, col):
            decision += 1
        elif row[col["review_date"]].strip() and row[col["reviewed_by"]].strip():
            signed += 1
        else:
            unsigned += 1
    return {"table": table, "total": len(body), "signed": signed,
            "unsigned": unsigned, "needs_decision": decision}


def layer_counts(layer: str) -> list:
    return [counts(t) for t in LAYERS[layer]]


def approve_table(table: str, who: str, when: str, dry_run: bool = False,
                  expected: int = -1) -> int:
    """Sign every unsigned row of one table. Returns how many were signed.

    expected is how many rows the person signing says they are signing. When it
    is given and does not match, nothing is written. Until the December review
    one tick signed a whole layer, 889 rows in the AST layer, and the person
    signing never saw a number; a signature on a count one has not read is a
    signature in name only.
    """
    if not who.strip():
        raise ValueError('who is approving? pass a name, e.g. "Hussein (scientific officer)"')
    csv_name, id_col, label_col = TABLES[table]
    header, body = _read(csv_name)
    col = {n: i for i, n in enumerate(header)}
    waiting = counts(table)["unsigned"]
    if expected >= 0 and expected != waiting:
        raise ValueError(f"{table} has {waiting} rows waiting for a signature, "
                         f"not {expected}; read the rows again before signing")
    audit_header, audit_body = _read("rule_audit.csv")

    signed = 0
    for row in body:
        if _waits_on_a_decision(row, col):
            continue                      # a question, not a row waiting for a signature
        if row[col["review_date"]].strip() and row[col["reviewed_by"]].strip():
            continue
        row[col["review_date"]] = when
        row[col["reviewed_by"]] = who
        audit_body.append([
            table, _row_id(row, col, id_col), "approve", who, when,
            "review_date=", f"review_date={when}",
            JUSTIFICATION,
        ])
        signed += 1

    if not dry_run and signed:
        _write(csv_name, header, body)
        _write("rule_audit.csv", audit_header, audit_body)
    return signed


def revoke_table(table: str, who: str = "", when: str = "", reason: str = "") -> int:
    """Unsign every row of one table. Returns how many signatures were withdrawn.

    A revocation is an act, not an erasure. Until the December review this
    deleted the table's approve rows from rule_audit.csv, which meant a signature
    could be made to have never happened. The approval now stays on the record
    and the withdrawal is written beside it, with a name and a reason, exactly
    like the signature it reverses.
    """
    if not who.strip():
        raise ValueError('who is withdrawing the approval? pass a name, '
                         'e.g. "Hussein (scientific officer)"')
    if not reason.strip():
        raise ValueError("a withdrawal needs a reason: it is what the next person to "
                         "sign this layer will read")
    csv_name, id_col, _ = TABLES[table]
    when = when or date.today().isoformat()
    header, body = _read(csv_name)
    col = {n: i for i, n in enumerate(header)}
    audit_header, audit_body = _read("rule_audit.csv")
    cleared = 0
    for row in body:
        if row[col["review_date"]].strip() or row[col["reviewed_by"]].strip():
            audit_body.append([
                table, _row_id(row, col, id_col), "revoke", who, when,
                f"review_date={row[col['review_date']]}"
                f";reviewed_by={row[col['reviewed_by']]}",
                "review_date=;reviewed_by=",
                reason,
            ])
            row[col["review_date"]] = ""
            row[col["reviewed_by"]] = ""
            cleared += 1
    if cleared:
        _write(csv_name, header, body)
        _write("rule_audit.csv", audit_header, audit_body)
    return cleared


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--layer", choices=list(LAYERS) + ["all"], required=True)
    ap.add_argument("--as", dest="who", default="")
    ap.add_argument("--on", dest="when", default=date.today().isoformat())
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--revoke", action="store_true")
    ap.add_argument("--reason", default="",
                    help="required with --revoke: why the approval is being withdrawn")
    args = ap.parse_args()

    layers = list(LAYERS) if args.layer == "all" else [args.layer]
    total = 0
    for layer in layers:
        for table in LAYERS[layer]:
            if args.revoke:
                try:
                    n = revoke_table(table, args.who, args.when, args.reason)
                except ValueError as exc:
                    print(exc)
                    return 1
                verb = "unsigned"
            else:
                try:
                    n = approve_table(table, args.who, args.when, args.dry_run)
                except ValueError as exc:
                    print(exc)
                    return 1
                verb = "would approve" if args.dry_run else "approved"
            if n:
                print(f"{layer:15s} {table:30s} {verb} {n}")
            total += n
    waiting = sum(c["needs_decision"] for layer in layers for c in layer_counts(layer))
    print(f"\n{total} rows in total")
    if waiting and not args.revoke:
        print(f"{waiting} rows were left alone: they carry needs_decision = 1 and wait "
              f"on a fact, not on a signature")
    if not args.dry_run:
        print("\nrebuild and verify:  python3 db/build_db.py && python3 -m pytest tests/ -q")
    return 0


if __name__ == "__main__":
    sys.exit(main())
