#!/usr/bin/env python3
"""Write the phase 4 review files for the scientific officer.

The AST layer is too large to review as CSV. This script turns it into three
documents:

  review/ast_review.md            - every panel drawn as the report it produces
  review/ast_pending.csv          - one row per unapproved row, for sign-off
  review/ast_open_questions.md    - the questions nobody in the project can answer

Usage:  python3 db/make_ast_review.py
"""

from __future__ import annotations

import csv
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DB = os.path.join(HERE, "orange_micro.db")
REVIEW = os.path.join(ROOT, "review")

MODE_LABEL = {
    "routine": "reported routinely",
    "selective": "reported selectively",
    "cascade": "held back until released",
    "on_request": "on request only",
    "suppress": "never reported",
}
VERDICT_LABEL = {
    "appropriate": "appropriate",
    "avoid": "avoid",
    "contraindicated": "CONTRAINDICATED",
    "adjust_dose": "dose adjustment",
    "specialist_decision": "specialist decision",
}


def main() -> int:
    if not os.path.exists(DB):
        print("database not built; run python3 db/build_db.py first")
        return 1
    os.makedirs(REVIEW, exist_ok=True)
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row

    # ---- the panels, drawn as reports ------------------------------------
    out = []
    out.append("# AST layer review\n")
    out.append("Phase 4 of the Orange Microbiology Intelligence System.\n")
    out.append("Interpretation standard: CLSI M100-Ed36. EUCAST v 16.1 fills gaps only.\n")
    bp_total = conn.execute("SELECT count(*) FROM breakpoint").fetchone()[0]
    bp_signed = conn.execute(
        "SELECT count(*) FROM breakpoint WHERE reviewed_by != ''").fetchone()[0]
    out.append(f"\nBreakpoints: {bp_total} stored, taken from the CLSI Breakpoint "
               f"Implementation Toolkit Part B (26 February 2026 version), which carries every "
               f"disk diffusion and MIC breakpoint in M100-Ed36. {bp_signed} of them are "
               f"approved; approving them all is one command, "
               f"`python3 db/approve_breakpoints.py --as \"your name\"`.\n")

    for g in conn.execute(
        "SELECT * FROM ast_organism_group ORDER BY group_id"
    ).fetchall():
        out.append(f"\n## {g['group_id']} {g['name_en']} / {g['name_ar']}\n")
        if g["clsi_table_ref"]:
            out.append(f"CLSI reference: {g['clsi_table_ref']}\n")
        out.append(f"Method note: {g['method_note_en']}\n")
        members = conn.execute(
            """SELECT o.organism_id, o.name_en FROM ast_group_member m
               JOIN organism_master o ON o.organism_id = m.organism_id
               WHERE m.group_id = ? ORDER BY o.organism_id""", (g["group_id"],)
        ).fetchall()
        out.append("\nOrganisms: " + ", ".join(
            f"{m['name_en']} ({m['organism_id']})" for m in members) + "\n")

        for m in conn.execute(
            "SELECT * FROM ast_method WHERE group_id = ?", (g["group_id"],)
        ).fetchall():
            out.append(f"\n**Method** {m['method']} on {m['medium_en']}, "
                       f"{m['atmosphere']} atmosphere, {m['incubation_h']} hours at "
                       f"{m['temperature_c']} degrees.\n")
            if m["qc_strain_en"]:
                out.append(f"QC strain: {m['qc_strain_en']}\n")
            if m["pitfalls_en"]:
                out.append(f"Pitfall: {m['pitfalls_en']}\n")

        panels = conn.execute(
            "SELECT * FROM ast_panel WHERE group_id = ? ORDER BY panel_id", (g["group_id"],)
        ).fetchall()
        if not panels:
            out.append("\nNo panel: this group is not tested locally.\n")
        for p in panels:
            scope = "any site" if p["scope_type"] == "all" else f"{p['scope_type']} {p['scope_value']}"
            out.append(f"\n### {p['panel_id']} - {p['indication_en']} ({scope})\n")
            if p["notes"]:
                out.append(f"{p['notes']}\n")
            out.append("\n| Agent | Tier | On the report | Released by | Comment |\n")
            out.append("|---|---|---|---|---|\n")
            for a in conn.execute(
                """SELECT am.agent_code, am.name_en, pa.tier, pa.report_mode,
                          pa.cascade_trigger_en, pa.report_comment_en
                   FROM ast_panel_agent pa
                   JOIN antimicrobial_master am ON am.agent_id = pa.agent_id
                   WHERE pa.panel_id = ?
                   ORDER BY CASE pa.tier WHEN 'primary' THEN 1 WHEN 'secondary' THEN 2
                                         WHEN 'supplemental' THEN 3 ELSE 4 END,
                            am.agent_code""", (p["panel_id"],)
            ).fetchall():
                out.append("| {} {} | {} | {} | {} | {} |\n".format(
                    a["agent_code"], a["name_en"], a["tier"],
                    MODE_LABEL[a["report_mode"]],
                    a["cascade_trigger_en"] or "-",
                    a["report_comment_en"] or "-"))

        bps = conn.execute(
            """SELECT a.agent_code, a.name_en, b.method, b.organism_id,
                      b.site_scope_type, b.site_scope_value,
                      b.mic_s_max, b.mic_r_min, b.zone_s_min, b.zone_r_max,
                      b.i_range, b.i_meaning, b.applies_to_note, b.fda_match, b.fda_comment
               FROM breakpoint b
               JOIN antimicrobial_master a ON a.agent_id = b.agent_id
               WHERE b.group_id = ?
               ORDER BY a.agent_code, b.method, b.organism_id""", (g["group_id"],)
        ).fetchall()
        if bps:
            out.append(f"\n**Breakpoints for this group ({len(bps)})**\n")
            out.append("\n| Agent | Method | Applies to | S | I or SDD | R | FDA |\n")
            out.append("|---|---|---|---|---|---|---|\n")
            for b in bps:
                if b["method"] == "broth_microdilution":
                    s_v = f"<= {b['mic_s_max']}" if b["mic_s_max"] else "-"
                    r_v = f">= {b['mic_r_min']}" if b["mic_r_min"] else "-"
                    meth = "MIC mg/L"
                else:
                    s_v = f">= {b['zone_s_min']}" if b["zone_s_min"] else "-"
                    r_v = f"<= {b['zone_r_max']}" if b["zone_r_max"] else "-"
                    meth = "disk mm"
                applies = b["organism_id"] or "whole group"
                extra = [x for x in (b["applies_to_note"],
                                     "" if b["site_scope_type"] == "all"
                                     else f"{b['site_scope_type']} {b['site_scope_value']}") if x]
                if extra:
                    applies += " (" + "; ".join(extra) + ")"
                i_v = b["i_range"] or "-"
                if b["i_meaning"] == "susceptible_dose_dependent":
                    i_v += " [SDD, a higher dose, not intermediate]"
                fda = b["fda_match"]
                if b["fda_match"] == "no" and b["fda_comment"]:
                    fda = "differs: " + b["fda_comment"]
                out.append(f"| {b['agent_code']} {b['name_en']} | {meth} | {applies} | "
                           f"{s_v} | {i_v} | {r_v} | {fda} |\n")
        else:
            out.append("\n**No breakpoint is stored for this group.** A result for it cannot "
                       "be given a category.\n")

        ir = conn.execute(
            """SELECT DISTINCT a.agent_code, i.action, i.mechanism_en
               FROM intrinsic_resistance i
               JOIN v_organism_intrinsic_resistance v ON v.ir_id = i.ir_id
               JOIN antimicrobial_master a ON a.agent_id = v.agent_id
               WHERE v.organism_id IN
                 (SELECT organism_id FROM ast_group_member WHERE group_id = ?)
               ORDER BY a.agent_code""", (g["group_id"],)
        ).fetchall()
        if ir:
            out.append("\n**Intrinsic resistance in this group**\n\n")
            for r in ir:
                out.append(f"- {r['agent_code']}: {r['action']} - {r['mechanism_en']}\n")

    out.append("\n## Phenotypes that change a report\n")
    for p in conn.execute("SELECT * FROM resistance_phenotype ORDER BY phenotype_id").fetchall():
        out.append(f"\n### {p['phenotype_id']} {p['name_en']} / {p['name_ar']}\n")
        out.append(f"- Screen: {p['screening_test_en']}\n")
        out.append(f"- Confirm: {p['confirmation_test_en']}\n")
        out.append(f"- On the report: {p['reporting_consequence_en']}\n")
        if p["infection_control_en"]:
            out.append(f"- Infection control: {p['infection_control_en']}\n")

    out.append("\n## Therapeutic appropriateness, which is not a laboratory decision\n")
    out.append("\nThese rows say whether an agent fits the site and the patient. They never "
               "say whether the laboratory may report it. The engine reads both and prints "
               "the laboratory answer with the therapeutic answer beside it.\n")
    out.append("\n| Agent | Site | Patient dimension | Verdict | Comment |\n")
    out.append("|---|---|---|---|---|\n")
    for t in conn.execute(
        """SELECT v.agent_code, v.site_scope_type, v.site_scope_value,
                  v.factor_name_en, v.factor_note_en, v.verdict, v.report_comment_en
           FROM v_therapeutic_view v ORDER BY v.agent_code, v.site_scope_value"""
    ).fetchall():
        site = "any site" if v_site(t) == "*" else v_site(t)
        out.append("| {} | {} | {} | {} | {} |\n".format(
            t["agent_code"], site,
            t["factor_name_en"] or t["factor_note_en"],
            VERDICT_LABEL[t["verdict"]], t["report_comment_en"] or "-"))

    with open(os.path.join(REVIEW, "ast_review.md"), "w", encoding="utf-8") as fh:
        fh.write("".join(out))

    # ---- pending rows ----------------------------------------------------
    with open(os.path.join(REVIEW, "ast_pending.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["table_name", "row_key", "label", "source_ref", "needs_decision",
                    "approved_yes_no", "reviewer_note"])
        n = 0
        for r in conn.execute(
            "SELECT * FROM v_pending_ast_review ORDER BY table_name, row_key"
        ).fetchall():
            w.writerow([r["table_name"], r["row_key"], r["label"], r["source_ref"],
                        r["needs_decision"], "", ""])
            n += 1

    # ---- breakpoints as a spreadsheet ------------------------------------
    with open(os.path.join(REVIEW, "breakpoint_review.csv"), "w", newline="",
              encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["breakpoint_id", "group", "organism", "agent", "method", "applies_to",
                    "site", "S", "I_or_SDD", "I_meaning", "R", "fda_match", "fda_comment",
                    "table_ref", "approved_by", "approved_on"])
        bp_n = 0
        for b in conn.execute(
            """SELECT b.*, a.agent_code, a.name_en AS agent_name,
                      g.name_en AS group_name, o.name_en AS organism_name
               FROM breakpoint b
               JOIN antimicrobial_master a ON a.agent_id = b.agent_id
               JOIN ast_organism_group g ON g.group_id = b.group_id
               LEFT JOIN organism_master o ON o.organism_id = b.organism_id
               ORDER BY b.breakpoint_id"""
        ).fetchall():
            mic = b["method"] == "broth_microdilution"
            w.writerow([
                b["breakpoint_id"], b["group_name"], b["organism_name"] or "",
                f"{b['agent_code']} {b['agent_name']}",
                "MIC mg/L" if mic else "disk mm",
                b["applies_to_note"],
                "any site" if b["site_scope_type"] == "all"
                else f"{b['site_scope_type']} {b['site_scope_value']}",
                b["mic_s_max"] if mic else b["zone_s_min"],
                b["i_range"], b["i_meaning"],
                b["mic_r_min"] if mic else b["zone_r_max"],
                b["fda_match"], b["fda_comment"], b["table_ref"],
                b["reviewed_by"], b["review_date"]])
            bp_n += 1

    # ---- open questions --------------------------------------------------
    q = ["# Open questions in the AST layer\n",
         "\nEach of these depends on a fact that nobody in this project holds. "
         "None of them can be answered by reading a guideline.\n"]
    q.append("\n## 1. Approving the breakpoints\n")
    q.append("\nAll of CLSI M100-Ed36's disk diffusion and MIC breakpoints are loaded, from "
             "the Breakpoint Implementation Toolkit Part B, which CLSI publishes free and "
             "without a login. They are loaded unsigned, because loading a number and "
             "vouching for it are two acts. Approving them is one command, not a row by row "
             "review: `python3 db/approve_breakpoints.py --as \"Name (role)\"`, which signs "
             "every row and writes a rule_audit entry for each one naming the exact source.\n")
    q.append("\nThree gaps remain in the stored breakpoints, each for a stated reason:\n")
    q.append("\n- **Burkholderia cepacia complex** has a panel and no breakpoints: Part B "
             "carries no rows for it at all, so they have to be entered from M100 Table 2B-3.\n")
    q.append("- **The antifungals** (M60) and **the mycobacteria** (M24) are not in this "
             "source, which is antibacterial only.\n")
    q.append("- **Five organism groups** that Part B lists are not in this system's "
             "vocabulary at all: Gemella, Lactococcus, Leuconostoc, Pediococcus and Rothia "
             "mucilaginosa. Their 37 rows are left out rather than mapped to something "
             "close. Adding those organisms to `organism_master` would bring them in.\n")
    q.append("\n## 2. Which discs, panels and methods the laboratory actually stocks\n")
    q.append("\n`tested_in_house` is `unknown` for all 71 agents, `available_in_house` is "
             "`unknown` for all 23 methods, `testable_in_house` is `unknown` for all 23 "
             "groups, and `detectable_in_house` is `unknown` for all 21 phenotypes. Tests "
             "forbid any of them from claiming availability. Broth microdilution in "
             "particular is required for colistin, for Stenotrophomonas, for Acinetobacter "
             "and for every antifungal, and a laboratory that cannot run it cannot report "
             "those agents at all.\n")
    q.append("\n## 3. Agents in common use with no breakpoint\n")
    q.append("\nCefoperazone-sulbactam, fusidic acid and teicoplanin are used in Egypt and "
             "CLSI publishes no breakpoint for any of them. They are on the panels as "
             "suppressed rows with the reason attached. The laboratory has to decide whether "
             "it reports them at all, and if it does, which standard it names on the "
             "report.\n")
    q.append("\n## 4. The EUCAST validity window\n")
    q.append("\nEUCAST v 16.1 is valid to 31 December 2026. The source row must be "
             "re-verified in January 2027, and so must every breakpoint that cites it.\n")
    q.append("\n## 5. Carbapenemase class reporting\n")
    q.append("\nCeftazidime-avibactam is useless against a metallo-beta-lactamase and the "
             "category alone cannot say which enzyme is present. Whether the laboratory can "
             "name the carbapenemase class, by a phenotypic method or a molecular one, "
             "decides whether that comment can be issued.\n")
    q.append("\n## 6. Whether a transferable colistin resistance gene is notifiable\n")
    q.append("\nThe mcr genes are reportable to the national programme in several countries. "
             "Whether that applies in Egypt is a regulatory question, not a laboratory one.\n")
    q.append("\n## 7. Anaerobe and mycobacterial susceptibility testing\n")
    q.append("\nBoth are modelled in full and neither is claimed as available. Anaerobe "
             "testing needs an anaerobic agar dilution or broth setup; tuberculosis "
             "susceptibility needs a containment laboratory. If the laboratory cannot run "
             "them, the groups must be moved to the referral group rather than left with "
             "panels nobody can fill.\n")

    with open(os.path.join(REVIEW, "ast_open_questions.md"), "w", encoding="utf-8") as fh:
        fh.write("".join(q))

    print(f"review/ast_review.md written")
    print(f"review/breakpoint_review.csv written with {bp_n} breakpoints")
    print(f"review/ast_pending.csv written with {n} rows awaiting approval")
    print(f"review/ast_open_questions.md written")
    conn.close()
    return 0


def v_site(row) -> str:
    return row["site_scope_value"]


if __name__ == "__main__":
    raise SystemExit(main())
