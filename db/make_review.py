#!/usr/bin/env python3
"""Generate the review files Hussein goes through specimen by specimen.

Outputs into review/:
  specimen_review.csv    one row per specimen with empty decision columns to fill in
  specimen_review.md     the same content grouped and readable, one block per specimen
  pending_decisions.csv  every row in the database still flagged needs_decision
"""

from __future__ import annotations

import csv
import os
import sqlite3
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DB_PATH = os.path.join(HERE, "orange_micro.db")
REVIEW = os.path.join(ROOT, "review")

GROUP_TITLES = {
    "blood": "Blood and bone marrow",
    "csf_cns": "CSF and central nervous system",
    "urine": "Urine",
    "upper_respiratory": "Upper respiratory tract",
    "lower_respiratory": "Lower respiratory tract",
    "wound_skin": "Wound skin and soft tissue",
    "tissue_bone": "Tissue bone and sterile organ specimens",
    "genital_female": "Female genital tract",
    "genital_male": "Male genital tract",
    "genital_shared": "Genital specimens common to both sexes",
    "stool_gi": "Stool and gastrointestinal tract",
    "eye": "Eye",
    "ear": "Ear",
    "sterile_fluid": "Sterile body fluids",
    "device": "Catheters devices and implants",
    "screening": "Screening and surveillance",
    "non_clinical": "Non clinical quality control and environmental",
}

GROUP_ORDER = list(GROUP_TITLES)


def fmt_minutes(rt, cold, note):
    def one(v, label):
        if v is None:
            return None
        if v == 0:
            return f"{label}: immediate"
        if v % 60 == 0 and v >= 60:
            return f"{label}: {v // 60} h"
        return f"{label}: {v} min"
    parts = [p for p in (one(rt, "room temp"), one(cold, "2-8 C")) if p]
    if note:
        parts.append(f"as written: {note}")
    return " / ".join(parts) if parts else "not defined"


def main() -> int:
    os.makedirs(REVIEW, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    specimens = conn.execute(
        """SELECT s.*, src.source_name_en, src.source_name_ar, src.body_system,
                  src.flora_notes
           FROM specimen_master s
           JOIN specimen_source_master src ON src.source_id = s.source_id
           ORDER BY s.specimen_id"""
    ).fetchall()

    methods = {}
    for r in conn.execute(
        """SELECT m.specimen_id, m.method_id, m.is_default, m.acceptability,
                  m.notes, c.method_name_en
           FROM specimen_collection_method m
           JOIN collection_methods c ON c.method_id = m.method_id
           ORDER BY m.is_default DESC, m.method_id"""
    ):
        methods.setdefault(r["specimen_id"], []).append(r)

    rules_specimen = {}
    for r in conn.execute(
        "SELECT * FROM acceptance_rules WHERE scope_type = 'specimen' ORDER BY rule_id"
    ):
        rules_specimen.setdefault(r["scope_value"], []).append(r)

    rules_group = {}
    for r in conn.execute(
        "SELECT * FROM acceptance_rules WHERE scope_type = 'group' ORDER BY rule_id"
    ):
        rules_group.setdefault(r["scope_value"], []).append(r)

    rules_all = conn.execute(
        "SELECT * FROM acceptance_rules WHERE scope_type = 'all' ORDER BY rule_id"
    ).fetchall()

    # ---------------- CSV ----------------
    csv_path = os.path.join(REVIEW, "specimen_review.csv")
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow([
            "specimen_id", "code", "name_en", "name_ar", "group", "anatomical_source",
            "site_sterility", "normal_flora", "default_collection_method",
            "other_methods", "container", "transport_medium", "min_volume",
            "optimal_volume", "transport_limit", "transport_temp", "refrigeration",
            "anaerobic", "afb", "fungal", "priority", "special_handling",
            "clinical_notes", "specific_rules", "source_ref", "needs_decision",
            "HUSSEIN_DECISION", "HUSSEIN_NOTES", "APPROVED_VERSION", "REVIEW_DATE",
        ])
        for s in specimens:
            ms = methods.get(s["specimen_id"], [])
            default = next((m["method_name_en"] for m in ms if m["is_default"]), "")
            others = "; ".join(
                f"{m['method_name_en']} ({m['acceptability']})"
                for m in ms if not m["is_default"]
            )
            spec_rules = "; ".join(
                f"{r['rule_id']} {r['decision']}: {r['condition_en']}"
                for r in rules_specimen.get(s["specimen_id"], [])
            )
            w.writerow([
                s["specimen_id"], s["specimen_code"], s["name_en"], s["name_ar"],
                s["specimen_group"], s["source_name_en"], s["site_sterility"],
                s["normal_flora"], default, others, s["container"],
                s["transport_medium"], s["min_volume"], s["optimal_volume"],
                fmt_minutes(s["max_transport_rt_min"], s["max_transport_cold_min"],
                            s["transport_time_note"]),
                s["transport_temp"], s["refrigeration"],
                "yes" if s["anaerobic_suitable"] else "no",
                "yes" if s["afb_suitable"] else "no",
                "yes" if s["fungal_suitable"] else "no",
                s["stat_priority"], s["special_handling"], s["clinical_notes"],
                spec_rules, s["source_ref"],
                "YES" if s["needs_decision"] else "",
                "", "", "", "",
            ])

    # ---------------- Markdown ----------------
    md_path = os.path.join(REVIEW, "specimen_review.md")
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    with open(md_path, "w", encoding="utf-8") as fh:
        fh.write("# Specimen Master review sheet\n\n")
        fh.write("Orange Microbiology Intelligence System - phase 1\n\n")
        fh.write(f"Generated {stamp} from `db/orange_micro.db`. ")
        fh.write("Do not edit this file by hand: it is rebuilt from the CSV seed files.\n\n")
        fh.write(f"**{len(specimens)} specimen types** in "
                 f"{len({s['specimen_group'] for s in specimens})} groups. ")
        flagged = [s for s in specimens if s["needs_decision"]]
        fh.write(f"**{len(flagged)}** are marked `NEEDS DECISION` and wait on you.\n\n")
        fh.write("For each specimen check: is the container right for this lab, "
                 "is the transport limit one this lab can actually meet, "
                 "and is the acceptance decision the one you want reception to apply.\n\n")
        fh.write("---\n\n## Rules that apply to every specimen\n\n")
        for r in rules_all:
            flag = " **[NEEDS DECISION]**" if r["needs_decision"] else ""
            fh.write(f"- `{r['rule_id']}` **{r['decision'].upper()}** - "
                     f"{r['condition_en']}.{flag}  \n")
            fh.write(f"  Reason recorded: *{r['reason_en']}* / *{r['reason_ar']}*  \n")
            fh.write(f"  Action: {r['action_en']}  \n")
            fh.write(f"  Override: {r['override_allowed']} | severity: {r['severity']} "
                     f"| source: {r['source_ref']}\n\n")

        by_group = {}
        for s in specimens:
            by_group.setdefault(s["specimen_group"], []).append(s)

        for g in GROUP_ORDER:
            if g not in by_group:
                continue
            fh.write(f"\n---\n\n## {GROUP_TITLES[g]}\n\n")
            grules = rules_group.get(g, [])
            if grules:
                fh.write("**Group rules**\n\n")
                for r in grules:
                    flag = " **[NEEDS DECISION]**" if r["needs_decision"] else ""
                    fh.write(f"- `{r['rule_id']}` **{r['decision'].upper()}** - "
                             f"{r['condition_en']}.{flag}  \n")
                    fh.write(f"  Reason: *{r['reason_en']}* / *{r['reason_ar']}*  \n")
                    fh.write(f"  Action: {r['action_en']} | source: {r['source_ref']}\n\n")
            for s in by_group[g]:
                flag = "  **NEEDS DECISION**" if s["needs_decision"] else ""
                fh.write(f"### {s['specimen_id']} - {s['name_en']} / {s['name_ar']}"
                         f" `{s['specimen_code']}`{flag}\n\n")
                ms = methods.get(s["specimen_id"], [])
                default = next((m["method_name_en"] for m in ms if m["is_default"]), "not set")
                fh.write(f"| field | value |\n|---|---|\n")
                fh.write(f"| Anatomical source | {s['source_name_en']} / "
                         f"{s['source_name_ar']} ({s['body_system']}) |\n")
                fh.write(f"| Site | {s['site_sterility']} - normal flora "
                         f"{s['normal_flora']} |\n")
                fh.write(f"| Default collection | {default} |\n")
                for m in ms:
                    if not m["is_default"]:
                        fh.write(f"| Also | {m['method_name_en']} - "
                                 f"{m['acceptability']} ({m['notes']}) |\n")
                fh.write(f"| Container | {s['container']} |\n")
                if s["transport_medium"]:
                    fh.write(f"| Transport medium | {s['transport_medium']} |\n")
                fh.write(f"| Volume | min {s['min_volume']} - optimal "
                         f"{s['optimal_volume']} |\n")
                fh.write(f"| Transport limit | "
                         f"{fmt_minutes(s['max_transport_rt_min'], s['max_transport_cold_min'], s['transport_time_note'])} |\n")
                fh.write(f"| Temperature | {s['transport_temp']} "
                         f"(refrigeration {s['refrigeration']}) |\n")
                fh.write(f"| Supports | anaerobic "
                         f"{'yes' if s['anaerobic_suitable'] else 'no'} - AFB "
                         f"{'yes' if s['afb_suitable'] else 'no'} - fungal "
                         f"{'yes' if s['fungal_suitable'] else 'no'} |\n")
                fh.write(f"| Priority | {s['stat_priority']} |\n")
                fh.write(f"| Source | {s['source_ref']} |\n\n")
                if s["special_handling"]:
                    fh.write(f"*Handling:* {s['special_handling']}\n\n")
                if s["clinical_notes"]:
                    fh.write(f"*Interpretation:* {s['clinical_notes']}\n\n")
                srules = rules_specimen.get(s["specimen_id"], [])
                if srules:
                    fh.write("*Rules specific to this specimen:*\n\n")
                    for r in srules:
                        fh.write(f"- `{r['rule_id']}` **{r['decision'].upper()}** - "
                                 f"{r['condition_en']}. Reason: *{r['reason_en']}* / "
                                 f"*{r['reason_ar']}*\n")
                    fh.write("\n")
                fh.write("Decision: [ ] approved as written  [ ] change needed: "
                         "______________________\n\n")

    # ---------------- pending decisions ----------------
    pend_path = os.path.join(REVIEW, "pending_decisions.csv")
    with open(pend_path, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["table", "row_key", "label", "why_it_waits_on_you", "source_ref",
                    "HUSSEIN_DECISION"])
        for r in conn.execute(
            """SELECT 'specimen_master' t, specimen_id k, name_en l, clinical_notes why, source_ref
               FROM specimen_master WHERE needs_decision = 1
               UNION ALL
               SELECT 'specimen_source_master', source_id, source_name_en, flora_notes, source_ref
               FROM specimen_source_master WHERE needs_decision = 1
               UNION ALL
               SELECT 'collection_methods', method_id, method_name_en, quality_impact, source_ref
               FROM collection_methods WHERE needs_decision = 1
               UNION ALL
               SELECT 'acceptance_rules', rule_id, condition_en, report_comment_en, source_ref
               FROM acceptance_rules WHERE needs_decision = 1
               UNION ALL
               SELECT 'specimen_collection_method', specimen_id || ' + ' || method_id,
                      acceptability, notes, source_ref
               FROM specimen_collection_method WHERE needs_decision = 1"""
        ):
            w.writerow([r["t"], r["k"], r["l"], r["why"], r["source_ref"], ""])

    counts = {
        "specimens": len(specimens),
        "flagged": len(flagged),
    }
    conn.close()
    print(f"wrote {csv_path}")
    print(f"wrote {md_path}")
    print(f"wrote {pend_path}")
    print(f"{counts['specimens']} specimens, {counts['flagged']} flagged for decision")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
