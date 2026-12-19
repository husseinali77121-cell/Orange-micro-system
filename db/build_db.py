#!/usr/bin/env python3
"""Build the Orange Microbiology Intelligence System specimen database.

Phase 1 loader. It is deliberately data driven: it reads the CSV seed files in
data/ and loads them into the tables declared in schema.sql. No specimen,
source, method or rule is written in this file - the dictionary lives in the
CSV files so it can be reviewed and version controlled as data.

Usage:
    python3 db/build_db.py                 # build db/orange_micro.db from data/
    python3 db/build_db.py --check-only    # validate the CSV files, build nothing
"""

from __future__ import annotations

import argparse
import csv
import os
import sqlite3
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
SCHEMA = os.path.join(HERE, "schema.sql")
DB_PATH = os.path.join(HERE, "orange_micro.db")

# Load order matters: parents before children.
LOAD_ORDER = [
    ("guideline_source", "guideline_source.csv"),
    ("specimen_source_master", "specimen_source_master.csv"),
    ("collection_methods", "collection_methods.csv"),
    ("specimen_master", "specimen_master.csv"),
    ("specimen_collection_method", "specimen_collection_method.csv"),
    ("acceptance_rules", "acceptance_rules.csv"),
    ("rule_audit", "rule_audit.csv"),
    # phase 2
    ("culture_media_master", "culture_media_master.csv"),
    ("incubation_protocol", "incubation_protocol.csv"),
    ("patient_factor", "patient_factor.csv"),
    ("culture_plan", "culture_plan.csv"),
    ("culture_plan_media", "culture_plan_media.csv"),
    ("growth_interpretation_rule", "growth_interpretation_rule.csv"),
    # phase 3
    ("organism_master", "organism_master.csv"),
    ("identification_test", "identification_test.csv"),
    ("identification_node", "identification_node.csv"),
    ("identification_entry", "identification_entry.csv"),
    ("organism_site_plausibility", "organism_site_plausibility.csv"),
    ("high_risk_organism", "high_risk_organism.csv"),
    ("media_qc_organism", "media_qc_organism.csv"),
    # phase 4
    ("reference_hierarchy", "reference_hierarchy.csv"),
    ("antimicrobial_master", "antimicrobial_master.csv"),
    ("ast_organism_group", "ast_organism_group.csv"),
    ("ast_group_member", "ast_group_member.csv"),
    ("intrinsic_resistance", "intrinsic_resistance.csv"),
    ("ast_method", "ast_method.csv"),
    ("ast_panel", "ast_panel.csv"),
    ("ast_panel_agent", "ast_panel_agent.csv"),
    ("resistance_phenotype", "resistance_phenotype.csv"),
    ("ast_reporting_rule", "ast_reporting_rule.csv"),
    ("breakpoint", "breakpoint.csv"),
    ("therapeutic_appropriateness", "therapeutic_appropriateness.csv"),
    # phase 5
    ("qc_schedule", "qc_schedule.csv"),
    ("qc_rule", "qc_rule.csv"),
    ("report_template", "report_template.csv"),
    ("release_rule", "release_rule.csv"),
    ("critical_result", "critical_result.csv"),
]

# Columns that are declared INTEGER in the schema but may legitimately carry a
# word in the CSV ("immediate", "no limit"). The word is preserved in a note
# column so nothing is lost.
TIME_COLUMNS = {
    "specimen_master": {
        "max_transport_rt_min": "transport_time_note",
        "max_transport_cold_min": None,
    }
}
WORD_TO_MINUTES = {"immediate": 0}

# Columns that are foreign keys but may legitimately be empty. An empty string is not
# NULL in SQLite, so without this an empty optional reference fails the constraint.
NULLABLE_FK = {
    "identification_node": {"test_id", "confirm_test_id"},
    "identification_test": {"qc_positive_organism", "qc_negative_organism"},
    "breakpoint": {"organism_id"},
    "therapeutic_appropriateness": {"factor_id"},
}
WORD_AS_NULL = {"no limit", "no time limit", ""}


def table_columns(conn: sqlite3.Connection, table: str) -> list[str]:
    return [r[1] for r in conn.execute(f"PRAGMA table_info({table})")]


def read_csv(path: str) -> tuple[list[str], list[dict]]:
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        header = reader.fieldnames or []
        rows = []
        for n, row in enumerate(reader, start=2):
            if None in row or any(v is None for v in row.values()):
                raise ValueError(f"{os.path.basename(path)} line {n}: wrong number of fields")
            rows.append(row)
    return header, rows


def coerce(table: str, column: str, value: str, row: dict, problems: list[str], where: str):
    """Turn a CSV string into the value the column expects."""
    if column in NULLABLE_FK.get(table, ()) and not (value or "").strip():
        return None
    time_map = TIME_COLUMNS.get(table, {})
    if column in time_map:
        raw = (value or "").strip()
        low = raw.lower()
        if low in WORD_AS_NULL:
            return None
        if low in WORD_TO_MINUTES:
            note_col = time_map[column]
            if note_col:
                row.setdefault("_notes", {})[note_col] = raw
            return WORD_TO_MINUTES[low]
        try:
            return int(raw)
        except ValueError:
            note_col = time_map[column]
            if note_col:
                row.setdefault("_notes", {})[note_col] = raw
            else:
                problems.append(f"{where}: {column} is not a number and has nowhere to be stored: {raw}")
            return None
    if column in ("min_duration_h", "max_duration_h", "first_read_h", "extended_max_h"):
        raw = (value or "").strip()
        if raw == "" or not raw.isdigit():
            # a word such as "Continuous" is kept in read_schedule, never guessed as a number
            return None
        return int(raw)
    if column == "plate_count":
        raw = (value or "1").strip()
        if not raw.isdigit() or int(raw) < 1:
            problems.append(f"{where}: plate_count must be a positive whole number but is {raw!r}")
            return 1
        return int(raw)
    if column in ("needs_decision", "is_default", "aseptic_required",
                  "recollect_required", "contact_requester", "edition_verified",
                  "adopted_by_lab", "anaerobic_suitable", "afb_suitable",
                  "fungal_suitable"):
        raw = (value or "0").strip()
        if raw not in ("0", "1"):
            problems.append(f"{where}: {column} must be 0 or 1 but is {raw!r}")
            return 0
        return int(raw)
    return (value or "").strip()


def build(check_only: bool = False) -> int:
    problems: list[str] = []
    summary: list[tuple[str, int]] = []

    # Built beside the real file and moved into place at the end. The old file
    # used to be deleted first, so a build that stopped part way (a malformed CSV
    # line raises before anything is written) left the application with no
    # database at all, and a build run from the review page while someone else
    # was reading the database pulled it out from under them.
    building = DB_PATH + ".building"
    if not check_only and os.path.exists(building):
        os.remove(building)

    conn = sqlite3.connect(":memory:" if check_only else building)
    with open(SCHEMA, encoding="utf-8") as fh:
        conn.executescript(fh.read())

    for table, filename in LOAD_ORDER:
        path = os.path.join(DATA, filename)
        if not os.path.exists(path):
            problems.append(f"missing seed file: {filename}")
            continue
        header, rows = read_csv(path)
        cols = table_columns(conn, table)
        extra = [c for c in header if c not in cols]
        if extra:
            problems.append(f"{filename}: columns not in table {table}: {extra}")
            continue

        for i, row in enumerate(rows, start=2):
            where = f"{filename} line {i}"
            payload = {}
            for col in header:
                payload[col] = coerce(table, col, row[col], row, problems, where)
            for note_col, note_val in row.pop("_notes", {}).items():
                payload[note_col] = note_val
            placeholders = ",".join("?" for _ in payload)
            try:
                conn.execute(
                    f"INSERT INTO {table} ({','.join(payload)}) VALUES ({placeholders})",
                    list(payload.values()),
                )
            except sqlite3.Error as exc:
                problems.append(f"{where}: {exc}")
        summary.append((table, conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]))

    # ---- integrity checks -------------------------------------------------
    fk = conn.execute("PRAGMA foreign_key_check").fetchall()
    for row in fk:
        problems.append(f"foreign key violation in {row[0]} row {row[1]} referencing {row[2]}")

    no_default = conn.execute(
        """SELECT s.specimen_id, s.name_en FROM specimen_master s
           WHERE NOT EXISTS (SELECT 1 FROM specimen_collection_method m
                             WHERE m.specimen_id = s.specimen_id AND m.is_default = 1)"""
    ).fetchall()
    for sid, name in no_default:
        problems.append(f"specimen {sid} ({name}) has no default collection method")

    bad_scope = conn.execute(
        """SELECT rule_id, scope_value FROM acceptance_rules
           WHERE scope_type = 'specimen'
             AND scope_value NOT IN (SELECT specimen_id FROM specimen_master)"""
    ).fetchall()
    for rid, scope in bad_scope:
        problems.append(f"rule {rid} points at unknown specimen {scope}")

    groups = {r[0] for r in conn.execute("SELECT DISTINCT specimen_group FROM specimen_master")}
    bad_group = conn.execute(
        "SELECT rule_id, scope_value FROM acceptance_rules WHERE scope_type = 'group'"
    ).fetchall()
    for rid, scope in bad_group:
        if scope not in groups:
            problems.append(f"rule {rid} points at unknown specimen group {scope}")

    # ---- phase 2 integrity checks ------------------------------------------
    # 1. A workflow may never be offered on a specimen the specimen layer rules out.
    flag_media = {
        "anaerobic_suitable": ("anaerobic atmosphere", "md.atmosphere = 'anaerobic'"),
        "afb_suitable": ("mycobacterial", "md.media_class = 'mycobacterial'"),
        "fungal_suitable": ("fungal", "md.media_class = 'fungal'"),
    }
    for flag, (label, predicate) in flag_media.items():
        rows = conn.execute(
            f"""SELECT DISTINCT s.specimen_id, p.plan_id, md.media_id
                FROM specimen_master s
                JOIN culture_plan p
                  ON (p.scope_type = 'group'    AND p.scope_value = s.specimen_group)
                  OR (p.scope_type = 'specimen' AND p.scope_value = s.specimen_id)
                JOIN culture_plan_media m    ON m.plan_id = p.plan_id
                JOIN culture_media_master md ON md.media_id = m.media_id
                WHERE {predicate} AND s.{flag} = 0"""
        ).fetchall()
        for sid, pid, mid in rows:
            problems.append(
                f"plan {pid} would give {label} medium {mid} to {sid} which the specimen layer marks {flag} = 0"
            )

    # 2. The medium and the protocol it is incubated under must agree on atmosphere.
    rows = conn.execute(
        """SELECT m.plan_id, m.media_id, md.atmosphere, ip.protocol_id, ip.atmosphere
           FROM culture_plan_media m
           JOIN culture_media_master md ON md.media_id = m.media_id
           JOIN incubation_protocol ip  ON ip.protocol_id = m.protocol_id
           WHERE md.atmosphere != 'any' AND md.atmosphere != ip.atmosphere"""
    ).fetchall()
    for pid, mid, matm, prot, patm in rows:
        problems.append(
            f"plan {pid}: medium {mid} needs a {matm} atmosphere but protocol {prot} provides {patm}"
        )

    # 3. A plan that is ready for use must actually set something up.
    rows = conn.execute(
        """SELECT p.plan_id FROM culture_plan p
           WHERE p.needs_decision = 0
             AND p.plan_action NOT IN ('suppress','process_only')
             AND NOT EXISTS (SELECT 1 FROM culture_plan_media m
                             WHERE m.plan_id = p.plan_id AND m.mandatory = 1)"""
    ).fetchall()
    for (pid,) in rows:
        problems.append(f"plan {pid} sets a culture up but names no mandatory medium")

    # 4. Scopes must point at something real.
    groups = {r[0] for r in conn.execute("SELECT DISTINCT specimen_group FROM specimen_master")}
    specimens = {r[0] for r in conn.execute("SELECT specimen_id FROM specimen_master")}
    methods = {r[0] for r in conn.execute("SELECT method_id FROM collection_methods")}
    factors = {r[0] for r in conn.execute("SELECT factor_id FROM patient_factor")}
    flags = set(flag_media)
    for pid, stype, sval, mscope, fscope in conn.execute(
        "SELECT plan_id, scope_type, scope_value, method_scope, factor_scope FROM culture_plan"
    ):
        target = {"group": groups, "specimen": specimens, "flag": flags}[stype]
        if sval not in target:
            problems.append(f"plan {pid} has scope_type {stype} but scope_value {sval} does not exist")
        if mscope != "*" and mscope not in methods:
            problems.append(f"plan {pid} points at unknown collection method {mscope}")
        if fscope != "*" and fscope not in factors:
            problems.append(f"plan {pid} points at unknown patient factor {fscope}")
        if stype == "specimen" and mscope != "*":
            linked = conn.execute(
                "SELECT 1 FROM specimen_collection_method WHERE specimen_id = ? AND method_id = ?",
                (sval, mscope),
            ).fetchone()
            if not linked:
                problems.append(
                    f"plan {pid} assumes method {mscope} for {sval} but the specimen layer does not link them"
                )

    for rid, stype, sval in conn.execute(
        "SELECT rule_id, scope_type, scope_value FROM growth_interpretation_rule"
    ):
        if stype == "group" and sval not in groups:
            problems.append(f"growth rule {rid} points at unknown specimen group {sval}")
        if stype == "specimen" and sval not in specimens:
            problems.append(f"growth rule {rid} points at unknown specimen {sval}")

    # 5. No quantitative threshold may be stored before it is decided.
    rows = conn.execute(
        """SELECT rule_id FROM growth_interpretation_rule
           WHERE trim(threshold_value) != ''
             AND (needs_decision = 1 OR significance = 'undecided' OR source_ref = 'NEEDS-DECISION')"""
    ).fetchall()
    for (rid,) in rows:
        problems.append(f"growth rule {rid} carries a threshold while it is still flagged as undecided")

    # ---- phase 3 integrity checks ------------------------------------------
    organisms = {r[0] for r in conn.execute("SELECT organism_id FROM organism_master")}
    tests = {r[0]: r[1] for r in conn.execute("SELECT test_id, result_values FROM identification_test")}
    node_cols = [c[1] for c in conn.execute("PRAGMA table_info(identification_node)")]
    nodes = {
        row[node_cols.index("node_id")]: dict(zip(node_cols, row))
        for row in conn.execute("SELECT * FROM identification_node")
    }

    for nid, n in nodes.items():
        parent = n["parent_node_id"]
        if parent:
            if parent not in nodes:
                problems.append(f"node {nid} has unknown parent {parent}")
            else:
                allowed = [v.strip() for v in (tests.get(nodes[parent]["test_id"] or "", "") or "").split("|")]
                if not n["entry_result"]:
                    problems.append(f"node {nid} does not say which result of its parent leads to it")
                elif allowed and n["entry_result"] not in allowed:
                    problems.append(
                        f"node {nid} is entered on result {n['entry_result']!r} which test "
                        f"{nodes[parent]['test_id']} cannot produce"
                    )
        else:
            if n["entry_result"]:
                problems.append(f"node {nid} is a root but carries an entry result")
        if n["outcome_type"] == "next_test":
            if not n["test_id"]:
                problems.append(f"node {nid} continues the tree but asks no test")
            elif not any(c["parent_node_id"] == nid for c in nodes.values()):
                problems.append(f"node {nid} asks a test but no node follows any of its results")
        if n["outcome_type"] in ("organism", "presumptive", "needs_confirmation", "stop_safety"):
            if n["outcome_ref"] not in organisms:
                problems.append(f"node {nid} names {n['outcome_ref']!r} which is not an organism id")
        if n["outcome_type"] == "needs_confirmation" and not n["confirm_test_id"]:
            problems.append(f"node {nid} says the identification needs confirmation but names no confirmatory test")

    for eid, tree, root in conn.execute(
        "SELECT entry_id, tree_id, root_node_id FROM identification_entry"
    ):
        if root not in nodes:
            problems.append(f"entry {eid} points at unknown root node {root}")
        elif nodes[root]["parent_node_id"]:
            problems.append(f"entry {eid} points at {root} which is not a root node")
        elif nodes[root]["tree_id"] != tree:
            problems.append(f"entry {eid} says tree {tree} but {root} belongs to {nodes[root]['tree_id']}")

    for pid, otype, scope, sval in conn.execute(
        """SELECT plausibility_id, organism_id, scope_type, scope_value
           FROM organism_site_plausibility"""
    ):
        if scope == "group" and sval not in groups:
            problems.append(f"plausibility {pid} points at unknown specimen group {sval}")
        if scope == "specimen" and sval not in specimens:
            problems.append(f"plausibility {pid} points at unknown specimen {sval}")

    # A BSL-3 organism must have a bench safety rule, or the safety alert is a promise
    # the system cannot keep.
    rows = conn.execute(
        """SELECT organism_id FROM organism_master
           WHERE biosafety_level = 'BSL-3'
             AND organism_id NOT IN (SELECT organism_id FROM high_risk_organism)"""
    ).fetchall()
    for (oid,) in rows:
        problems.append(f"organism {oid} is BSL-3 but has no high risk organism rule")

    # Every medium that names a QC organism in prose must have it as a key as well.
    rows = conn.execute(
        """SELECT media_id FROM culture_media_master
           WHERE trim(qc_organism_growth) != ''
             AND media_id NOT IN (SELECT media_id FROM media_qc_organism)"""
    ).fetchall()
    for (mid,) in rows:
        problems.append(f"medium {mid} names a QC organism in prose but has no media_qc_organism row")

    # ---- phase 4: the AST layer -------------------------------------------
    agents = {r[0]: {"code": r[1], "class": r[2], "subclass": r[3], "urinary": r[4],
                     "surrogate": r[5], "surrogate_for": r[6]}
              for r in conn.execute(
                  "SELECT agent_id, agent_code, drug_class, drug_subclass, urinary_only,"
                  " is_surrogate, surrogate_for FROM antimicrobial_master")}
    agent_codes = {a["code"] for a in agents.values()}
    classes = {a["class"] for a in agents.values()}
    subclasses = {a["subclass"] for a in agents.values() if a["subclass"]}
    specimen_groups = {r[0] for r in conn.execute("SELECT DISTINCT specimen_group FROM specimen_master")}
    specimen_ids = {r[0] for r in conn.execute("SELECT specimen_id FROM specimen_master")}
    groups = {r[0] for r in conn.execute("SELECT group_id FROM ast_organism_group")}
    organisms = {r[0] for r in conn.execute("SELECT organism_id FROM organism_master")}
    genera = {r[0] for r in conn.execute("SELECT DISTINCT genus FROM organism_master")}
    families = {r[0] for r in conn.execute("SELECT DISTINCT family_en FROM organism_master")}
    factor_ids = {r[0] for r in conn.execute("SELECT factor_id FROM patient_factor")}

    # A surrogate must name an agent that exists, or the report prints a result for nothing.
    for aid, a in agents.items():
        if a["surrogate"] and a["surrogate_for"] not in agent_codes:
            problems.append(
                f"agent {aid} is a surrogate but names {a['surrogate_for']!r}, which is not an agent code")
        if (not a["surrogate"]) and a["surrogate_for"]:
            problems.append(f"agent {aid} names a surrogate target but is not flagged as a surrogate")

    # Every organism must sit in exactly one AST group: two groups means two panels
    # and no group means the engine has nothing to say.
    rows = conn.execute(
        """SELECT o.organism_id, count(m.member_id) FROM organism_master o
           LEFT JOIN ast_group_member m ON m.organism_id = o.organism_id
           GROUP BY o.organism_id HAVING count(m.member_id) != 1"""
    ).fetchall()
    for oid, n in rows:
        problems.append(
            f"organism {oid} belongs to {n} AST groups; it must belong to exactly one")

    # Intrinsic resistance scopes must resolve on both sides.
    for ir_id, ost, osv, ast_t, asv in conn.execute(
        """SELECT ir_id, organism_scope_type, organism_scope_value,
                  agent_scope_type, agent_scope_value FROM intrinsic_resistance"""
    ).fetchall():
        known = {"organism": organisms, "genus": genera, "family": families, "group": groups}[ost]
        if osv not in known:
            problems.append(f"intrinsic resistance {ir_id} has {ost} scope {osv} which does not exist")
        known_a = {"agent": set(agents), "class": classes, "subclass": subclasses}[ast_t]
        if asv not in known_a:
            problems.append(f"intrinsic resistance {ir_id} names {ast_t} {asv} which does not exist")

    # The safety rule of the whole layer: an agent an organism can never be
    # susceptible to must not be offered as a routine or selective result.
    # A group panel legitimately carries agents that one member of the group can never
    # be susceptible to: CLSI handles those by reporting them resistant, and reporting
    # rule AR-028 does the same here. What must never happen is an agent the table says
    # is not to be tested at all reaching a report as a routine or selective result.
    rows = conn.execute(
        """SELECT DISTINCT v.organism_id, v.agent_id, v.panel_id, v.report_mode, ir.ir_id
           FROM v_organism_panel v
           JOIN v_organism_intrinsic_resistance ir
             ON ir.organism_id = v.organism_id AND ir.agent_id = v.agent_id
           WHERE v.report_mode != 'suppress'
             AND ir.action IN ('do_not_test','suppress_result')"""
    ).fetchall()
    for oid, aid, pid, mode, ir_id in rows:
        problems.append(
            f"panel {pid} offers {aid} for {oid} as {mode} but intrinsic resistance {ir_id} "
            f"says it must not be tested at all")

    # An agent that is on the panel only because the group needs it, and that this
    # organism is intrinsically resistant to, must be covered by a reporting rule.
    covered = conn.execute(
        """SELECT count(*) FROM ast_reporting_rule
           WHERE action = 'force_not_reported' AND condition_en LIKE '%intrinsic resistance table%'"""
    ).fetchone()[0]
    conflicting = conn.execute(
        """SELECT count(*) FROM (
             SELECT DISTINCT v.organism_id, v.agent_id FROM v_organism_panel v
             JOIN v_organism_intrinsic_resistance ir
               ON ir.organism_id = v.organism_id AND ir.agent_id = v.agent_id
             WHERE v.report_mode != 'suppress' AND ir.action = 'report_resistant')"""
    ).fetchone()[0]
    if conflicting and not covered:
        problems.append(
            f"{conflicting} organism and agent pairs are on a panel while the intrinsic "
            f"resistance table reports them resistant, and no reporting rule applies the table")

    # An agent that only works in urine must not reach a report for another site.
    rows = conn.execute(
        """SELECT p.panel_id, pa.agent_id FROM ast_panel p
           JOIN ast_panel_agent pa ON pa.panel_id = p.panel_id
           JOIN antimicrobial_master a ON a.agent_id = pa.agent_id
           WHERE a.urinary_only = 1 AND pa.report_mode != 'suppress'
             AND NOT (p.scope_type = 'group' AND p.scope_value = 'urine')"""
    ).fetchall()
    for pid, aid in rows:
        problems.append(f"panel {pid} offers the urinary only agent {aid} outside a urine panel")

    # A cascade agent with no trigger is an agent that is never released.
    rows = conn.execute(
        """SELECT panel_agent_id FROM ast_panel_agent
           WHERE report_mode = 'cascade' AND trim(cascade_trigger_en) = ''"""
    ).fetchall()
    for (paid,) in rows:
        problems.append(f"panel agent {paid} is a cascade agent but names no release trigger")

    # A suppressed agent must say why, or the suppression looks like an omission.
    rows = conn.execute(
        """SELECT panel_agent_id FROM ast_panel_agent
           WHERE report_mode = 'suppress' AND trim(report_comment_en) = ''"""
    ).fetchall()
    for (paid,) in rows:
        problems.append(f"panel agent {paid} is suppressed but gives no reason")

    # Panel site scopes must resolve against the specimen layer.
    for pid, stype, sval in conn.execute(
        "SELECT panel_id, scope_type, scope_value FROM ast_panel"
    ).fetchall():
        if stype == "group" and sval not in specimen_groups:
            problems.append(f"panel {pid} points at unknown specimen group {sval}")
        if stype == "specimen" and sval not in specimen_ids:
            problems.append(f"panel {pid} points at unknown specimen {sval}")
        if stype == "all" and sval != "*":
            problems.append(f"panel {pid} has scope_type all but a scope_value of {sval}")

    # Every group that is tested must have a method and a panel; a group that is
    # not tested must have neither, so that the engine answers with the reason.
    for gid, testable in conn.execute(
        "SELECT group_id, testable_in_house FROM ast_organism_group"
    ).fetchall():
        has_method = conn.execute(
            "SELECT count(*) FROM ast_method WHERE group_id = ?", (gid,)).fetchone()[0]
        has_panel = conn.execute(
            "SELECT count(*) FROM ast_panel WHERE group_id = ?", (gid,)).fetchone()[0]
        refer = conn.execute(
            "SELECT count(*) FROM ast_method WHERE group_id = ? AND method = 'refer_out'",
            (gid,)).fetchone()[0]
        if not has_method:
            problems.append(f"AST group {gid} has no method row")
        if refer and has_panel:
            problems.append(
                f"AST group {gid} is referred out but still carries a panel; a referred group "
                f"must answer with its reason, not with agents")
        if not refer and not has_panel:
            problems.append(f"AST group {gid} is tested locally but has no panel")

    # A reporting rule must point at something real.
    for rid, stype, sval, target in conn.execute(
        "SELECT ast_rule_id, scope_type, scope_value, action_target FROM ast_reporting_rule"
    ).fetchall():
        if stype == "group" and sval not in groups:
            problems.append(f"AST reporting rule {rid} points at unknown AST group {sval}")
        if stype == "organism" and sval not in organisms:
            problems.append(f"AST reporting rule {rid} points at unknown organism {sval}")
        if stype == "specimen_group" and sval not in specimen_groups:
            problems.append(f"AST reporting rule {rid} points at unknown specimen group {sval}")
        if stype == "specimen" and sval not in specimen_ids:
            problems.append(f"AST reporting rule {rid} points at unknown specimen {sval}")
        if stype == "phenotype":
            known = conn.execute(
                "SELECT count(*) FROM resistance_phenotype WHERE phenotype_id = ?",
                (sval,)).fetchone()[0]
            if not known:
                problems.append(f"AST reporting rule {rid} points at unknown phenotype {sval}")
        if target and target not in agents and target not in classes and target not in subclasses \
                and target not in {"urinary_only"}:
            problems.append(f"AST reporting rule {rid} acts on {target!r}, which is not an agent or a class")

    # The rule the whole project turns on: no breakpoint on an unverified edition.
    for bid, src, table_ref in conn.execute(
        "SELECT breakpoint_id, source_ref, table_ref FROM breakpoint"
    ).fetchall():
        verified = conn.execute(
            "SELECT edition, edition_verified FROM guideline_source WHERE source_ref = ?",
            (src,)).fetchone()
        if not verified or not verified[0].strip() or verified[1] != 1:
            problems.append(
                f"breakpoint {bid} cites {src}, whose edition is not entered and verified. "
                f"No breakpoint may be stored on an unverified edition.")
        if not table_ref.strip():
            problems.append(f"breakpoint {bid} names no table of the edition it came from")

    # Therapeutic appropriateness must never masquerade as a laboratory decision,
    # and must never be reachable from the organism name alone.
    for tid, sst, ssv, fid, fnote, lab in conn.execute(
        """SELECT ta_id, site_scope_type, site_scope_value, factor_id, factor_note_en,
                  is_laboratory_decision FROM therapeutic_appropriateness"""
    ).fetchall():
        if lab != 0:
            problems.append(f"therapeutic row {tid} claims to be a laboratory decision")
        if not fid and not fnote.strip():
            problems.append(
                f"therapeutic row {tid} names neither a patient factor nor a patient dimension; "
                f"no agent may be judged from the organism and site alone")
        if fid and fid not in factor_ids:
            problems.append(f"therapeutic row {tid} points at unknown patient factor {fid}")
        if sst == "group" and ssv not in specimen_groups:
            problems.append(f"therapeutic row {tid} points at unknown specimen group {ssv}")
        if sst == "specimen" and ssv not in specimen_ids:
            problems.append(f"therapeutic row {tid} points at unknown specimen {ssv}")
        if sst == "all" and ssv != "*":
            problems.append(f"therapeutic row {tid} has site scope all but a value of {ssv}")


    # ---- phase 5: QC and reporting ----------------------------------------
    media_ids = {r[0] for r in conn.execute("SELECT media_id FROM culture_media_master")}
    method_ids = {r[0] for r in conn.execute("SELECT method_id FROM ast_method")}
    test_ids = {r[0] for r in conn.execute("SELECT test_id FROM identification_test")}
    agent_ids_all = {r[0] for r in conn.execute("SELECT agent_id FROM antimicrobial_master")}
    organism_ids_all = {r[0] for r in conn.execute("SELECT organism_id FROM organism_master")}
    phenotype_ids = {r[0] for r in conn.execute("SELECT phenotype_id FROM resistance_phenotype")}

    for (qid, ttype, tid, org, strain, avail, acc) in conn.execute(
        """SELECT qc_id, target_type, target_id, control_organism_id, strain_designation,
                  strain_available, acceptance_en FROM qc_schedule"""):
        known = {"medium": media_ids, "ast_method": method_ids, "agent": agent_ids_all,
                 "stain": test_ids, "reagent": test_ids}.get(ttype)
        if known is not None and tid not in known:
            problems.append(f"QC schedule {qid} controls {ttype} {tid}, which does not exist")
        if org and org not in organism_ids_all:
            problems.append(f"QC schedule {qid} names control organism {org}, which does not exist")
        if not org and not strain.strip():
            problems.append(f"QC schedule {qid} names neither a control organism nor a strain")
        if not acc.strip():
            problems.append(f"QC schedule {qid} says what to run but not what counts as a pass")
        # The capability rule of the whole project, applied to QC: nothing claims
        # a strain the laboratory has not said it holds.
        if avail == "yes":
            held = conn.execute(
                "SELECT strain_held_by_lab FROM media_qc_organism WHERE media_id = ? "
                "AND organism_id = ?", (tid, org)).fetchone()
            if not held or held[0] != "yes":
                problems.append(
                    f"QC schedule {qid} says the control strain is available, which no "
                    f"inventory row supports")

    # Every target that can be controlled must be, or a result from it can never be released.
    scheduled = {r[0] for r in conn.execute(
        "SELECT target_id FROM qc_schedule WHERE target_type = 'medium'")}
    for mid, name, available in conn.execute(
        "SELECT media_id, name_en, lab_available FROM culture_media_master"):
        if mid not in scheduled:
            problems.append(f"medium {mid} ({name}) has no QC schedule, so nothing it grows "
                            f"could be released")
    for mid, in conn.execute("SELECT method_id FROM ast_method"):
        if not conn.execute("SELECT 1 FROM qc_schedule WHERE target_type = 'ast_method' "
                            "AND target_id = ?", (mid,)).fetchone():
            problems.append(f"AST method {mid} has no QC schedule")

    for (rid, scope_type, scope_value, hold, blocks, action) in conn.execute(
        """SELECT qc_rule_id, scope_type, scope_value, hold_scope, blocks_release, action_en
           FROM qc_rule"""):
        if not action.strip():
            problems.append(f"QC rule {rid} describes a failure and no action")
        if blocks and hold == "none":
            problems.append(f"QC rule {rid} blocks release but holds nothing; one of the two "
                            f"is wrong")
        if scope_type == "target_type" and scope_value not in (
                "medium", "ast_method", "agent", "stain", "reagent", "equipment"):
            problems.append(f"QC rule {rid} scopes to unknown target type {scope_value}")
        if scope_type == "all" and scope_value != "*":
            problems.append(f"QC rule {rid} has scope all but a value of {scope_value}")

    seen_scope = set()
    for (tid, stype, svalue, sections) in conn.execute(
        "SELECT template_id, scope_type, scope_value, section_order FROM report_template"):
        if stype == "group" and svalue not in specimen_groups:
            problems.append(f"report template {tid} points at unknown specimen group {svalue}")
        if stype == "specimen" and svalue not in specimen_ids:
            problems.append(f"report template {tid} points at unknown specimen {svalue}")
        if (stype, svalue) in seen_scope:
            problems.append(f"two report templates claim the same scope {stype} {svalue}")
        seen_scope.add((stype, svalue))
        if "organism" not in sections or "released_by" not in sections:
            problems.append(f"report template {tid} leaves out the organism or who released it")
    if not conn.execute("SELECT 1 FROM report_template WHERE scope_type = 'all'").fetchone():
        problems.append("no default report template; a specimen group without one would print "
                        "nothing")

    blocking = conn.execute(
        "SELECT count(*) FROM release_rule WHERE blocks_release = 1").fetchone()[0]
    if not blocking:
        problems.append("no release rule blocks anything; the release gate would be decoration")
    for (rid, gate, blocks, severity, override, by) in conn.execute(
        """SELECT release_id, gate, blocks_release, severity, override_allowed, override_by_en
           FROM release_rule"""):
        if blocks and severity != "block":
            problems.append(f"release rule {rid} blocks release but is marked {severity}")
        if override and not by.strip():
            problems.append(f"release rule {rid} may be overridden but names nobody who may "
                            f"do it")
    for gate in ("rules_approved", "qc_passed", "breakpoint_present"):
        row = conn.execute("SELECT blocks_release FROM release_rule WHERE gate = ?",
                           (gate,)).fetchone()
        if not row or not row[0]:
            problems.append(f"the {gate} gate is missing or does not block; this is the "
                            f"fail-safe the whole project rests on")

    for (cid, ttype, tvalue, whom, record) in conn.execute(
        """SELECT crit_id, trigger_type, trigger_value, call_whom_en, record_en
           FROM critical_result"""):
        if ttype == "organism" and tvalue not in organism_ids_all:
            problems.append(f"critical result {cid} names unknown organism {tvalue}")
        if ttype == "phenotype" and tvalue not in phenotype_ids:
            problems.append(f"critical result {cid} names unknown phenotype {tvalue}")
        # The data writes this trigger as 'growth' (the value is a specimen group);
        # the check only knew 'specimen_group', so a misspelt group on any of the
        # three growth rules was never caught.
        if ttype in ("specimen_group", "growth") and tvalue not in specimen_groups:
            problems.append(f"critical result {cid} names unknown specimen group {tvalue}")
        if ttype == "stain" and tvalue not in test_ids:
            problems.append(f"critical result {cid} names unknown test {tvalue}")
        if not whom.strip() or not record.strip():
            problems.append(f"critical result {cid} must say who is called and how the call "
                            f"is recorded")
    for org, in conn.execute("SELECT organism_id FROM high_risk_organism"):
        if not conn.execute("SELECT 1 FROM critical_result WHERE trigger_type = 'organism' "
                            "AND trigger_value = ?", (org,)).fetchone():
            problems.append(f"high risk organism {org} has no critical result rule, so nothing "
                            f"would be telephoned")

    # The reference hierarchy must be a strict order, or 'CLSI first' means nothing.
    prec = [r[0] for r in conn.execute(
        "SELECT precedence FROM reference_hierarchy ORDER BY precedence")]
    if len(prec) != len(set(prec)):
        problems.append("two reference sources share the same precedence; the order is not decided")
    for hid, src, may in conn.execute(
        "SELECT hierarchy_id, source_ref, may_set_breakpoints FROM reference_hierarchy"
    ).fetchall():
        if may:
            row = conn.execute(
                "SELECT edition, edition_verified FROM guideline_source WHERE source_ref = ?",
                (src,)).fetchone()
            if not row[0].strip() or row[1] != 1:
                problems.append(
                    f"reference hierarchy {hid} lets {src} set breakpoints but its edition is not verified")

    # ---- report -----------------------------------------------------------
    print("Orange Microbiology Intelligence System - build (specimen + culture + identification + AST + QC layers)")
    print(f"built at {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")
    print("-" * 62)
    for table, count in summary:
        print(f"  {table:<30} {count:>5} rows")
    pending = conn.execute("SELECT count(*) FROM v_pending_scientific_review").fetchone()[0]
    pending2 = conn.execute("SELECT count(*) FROM v_pending_culture_review").fetchone()[0]
    pending3 = conn.execute("SELECT count(*) FROM v_pending_identification_review").fetchone()[0]
    flagged = conn.execute(
        "SELECT count(*) FROM specimen_master WHERE needs_decision = 1"
    ).fetchone()[0]
    print("-" * 62)
    print(f"  specimen layer rows awaiting review   {pending}")
    print(f"  culture layer rows awaiting review    {pending2}")
    print(f"  identification layer rows awaiting review  {pending3}")
    pending4 = conn.execute("SELECT count(*) FROM v_pending_ast_review").fetchone()[0]
    print(f"  AST layer rows awaiting review         {pending4}")
    pending5 = conn.execute("SELECT count(*) FROM v_pending_qc_review").fetchone()[0]
    print(f"  QC and reporting rows awaiting review  {pending5}")
    print(f"  specimens flagged needs_decision  {flagged}")

    if problems:
        print("\nPROBLEMS")
        for p in problems:
            print(f"  - {p}")
    else:
        print("\nNo structural problems found.")

    if not check_only:
        conn.commit()
    conn.close()
    if not check_only:
        os.replace(building, DB_PATH)
        print(f"\nDatabase written to {DB_PATH}")
    return 1 if problems else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-only", action="store_true")
    sys.exit(build(check_only=ap.parse_args().check_only))
