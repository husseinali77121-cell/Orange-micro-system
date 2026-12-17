#!/usr/bin/env python3
"""Approve the imported CLSI breakpoints. One command, not 1249 rows by hand.

This is the only place in the project that signs breakpoint rows. It is a
separate command from the import on purpose: loading a number and vouching for it
are two different acts, and the second one belongs to the scientific officer.

What it does:
  * stamps review_date and reviewed_by on every unsigned row in data/breakpoint.csv
  * writes one rule_audit row per breakpoint, naming who approved it, when, and
    the exact source the value came from

What it refuses to do:
  * approve anything if the source's edition is not entered and verified in
    data/guideline_source.csv
  * approve a row that carries no table reference
  * touch any other table: the panels, the intrinsic resistance rules and the
    therapeutic rows are this project's own authorship and are reviewed row by row

Usage:
    python3 db/approve_breakpoints.py --as "Hussein (scientific officer)"
    python3 db/approve_breakpoints.py --as "..." --on 2026-12-17
    python3 db/approve_breakpoints.py --revoke        # unsign them again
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


def read(name):
    with open(os.path.join(DATA, name), newline="", encoding="utf-8") as fh:
        rows = list(csv.reader(fh))
    return rows[0], rows[1:]


def write(name, header, body):
    with open(os.path.join(DATA, name), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(body)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--as", dest="who", default="")
    ap.add_argument("--on", dest="when", default=date.today().isoformat())
    ap.add_argument("--revoke", action="store_true")
    args = ap.parse_args()

    bp_header, bp_body = read("breakpoint.csv")
    col = {name: i for i, name in enumerate(bp_header)}
    audit_header, audit_body = read("rule_audit.csv")

    if args.revoke:
        for row in bp_body:
            row[col["review_date"]] = ""
            row[col["reviewed_by"]] = ""
        audit_body = [r for r in audit_body if r[0] != "breakpoint"]
        write("breakpoint.csv", bp_header, bp_body)
        write("rule_audit.csv", audit_header, audit_body)
        print(f"{len(bp_body)} breakpoints unsigned; audit entries removed")
        return 0

    if not args.who.strip():
        print("who is approving? pass --as \"Name (role)\"")
        return 1

    # The rule the whole project turns on, checked here too rather than trusted.
    sources = {r[0]: r for r in read("guideline_source.csv")[1]}
    src_col = {name: i for i, name in enumerate(read("guideline_source.csv")[0])}
    problems = []
    for row in bp_body:
        src = row[col["source_ref"]]
        s = sources.get(src)
        if not s:
            problems.append(f"{row[col['breakpoint_id']]} cites unknown source {src}")
            continue
        if not s[src_col["edition"]].strip() or s[src_col["edition_verified"]] != "1":
            problems.append(
                f"{row[col['breakpoint_id']]} cites {src}, whose edition is not entered "
                f"and verified")
        if not row[col["table_ref"]].strip():
            problems.append(f"{row[col['breakpoint_id']]} names no table")
    if problems:
        print("nothing approved. Fix these first:")
        for p in problems[:20]:
            print(f"  - {p}")
        if len(problems) > 20:
            print(f"  ... and {len(problems) - 20} more")
        return 1

    audit_body = [r for r in audit_body if r[0] != "breakpoint"]
    signed = 0
    for row in bp_body:
        if row[col["review_date"]].strip() and row[col["reviewed_by"]].strip():
            continue
        row[col["review_date"]] = args.when
        row[col["reviewed_by"]] = args.who
        audit_body.append([
            "breakpoint", row[col["breakpoint_id"]], "approve", args.who, args.when, "",
            f"{row[col['agent_id']]} for "
            f"{row[col['organism_id']] or row[col['group_id']]} by {row[col['method']]}",
            f"Transcribed verbatim from {row[col['table_ref']]}. Approved as a value that "
            f"matches the current guideline; nothing was interpreted or inferred.",
        ])
        signed += 1

    write("breakpoint.csv", bp_header, bp_body)
    write("rule_audit.csv", audit_header, audit_body)
    print(f"{signed} breakpoints approved by {args.who} on {args.when}")
    print(f"rule_audit now holds {len(audit_body)} rows")
    print("\nrebuild and verify:  python3 db/build_db.py && python3 -m pytest tests/ -q")
    return 0


if __name__ == "__main__":
    sys.exit(main())
