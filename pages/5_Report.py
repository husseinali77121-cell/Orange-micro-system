"""The final report, built from what was recorded and nothing else."""

from __future__ import annotations

import json

import streamlit as st

from ui import cases, db, engine, release, rules, state, theme

theme.page("Report", "📄")
ref = state.reference_connection()
work = state.work_connection()
state.actor_box()
theme.header("Final report", "Everything on this page came from a recorded step")

case = state.require_case(work)
spec = engine.specimen(ref, case["specimen_id"])
theme.stepper("reported" if case["status"] == "reported" else "ast")

template = db.one(ref, """SELECT * FROM report_template
                          WHERE scope_type = 'specimen' AND scope_value = ?""",
                  (case["specimen_id"],)) or db.one(ref, """
                  SELECT * FROM report_template WHERE scope_type = 'group'
                  AND scope_value = ?""", (spec["specimen_group"],)) or db.one(ref, """
                  SELECT * FROM report_template WHERE scope_type = 'all'""")

lines = [f"Accession: {case['accession']}",
         f"Patient: {case['patient_ref']} {case['patient_name']}".strip(),
         f"Age/Sex: {case['age_years']} {case['sex']}".strip(),
         f"Ward: {case['ward']}   Requested by: {case['requested_by']}",
         f"Specimen: {spec['name_en']} ({spec['specimen_code']})",
         f"Received: {case['received_at'][:16].replace('T', ' ')}",
         ""]

if case["acceptance"] != "accepted":
    lines += [f"Specimen acceptance: {case['acceptance'].replace('_', ' ')}",
              case["acceptance_note"], ""]

if template is None:
    st.error("No report template covers this specimen, and there is no default one. "
             "Nothing is built from a template that does not exist.")
    st.stop()

reads = cases.reads(work, case["case_id"])
if reads and all(r["growth"] == "no_growth" for r in reads):
    lines += [template["no_growth_en"], template["no_growth_ar"], ""]
elif reads:
    lines.append(template["growth_header_en"] or "Culture:")
    for r in reads:
        bit = f"  - {r['growth'].replace('_', ' ')}"
        if r["colony_count"] and template["quantity_shown"]:
            bit += f", {r['colony_count']} {r['count_unit']}".rstrip()
        if r["significance"]:
            bit += f" - {r['significance']} ({r['rule_id']})"
        lines.append(bit)
    lines.append("")

for iso in cases.isolates(work, case["case_id"]):
    if iso["organism_id"]:
        o = engine.organism(ref, iso["organism_id"])
        name = o["name_en"]
        if iso["id_status"] == "presumptive":
            name = f"{name} (presumptive)"
        if iso["id_status"] == "needs_confirmation":
            name = f"{name} - NOT REPORTED, confirmatory test outstanding"
        lines.append(f"Organism: {name}")
        if iso["id_comment"]:
            lines.append(f"  {iso['id_comment']}")
        panel_by_agent = {a["agent_id"]: a for a in
                          engine.panel_for(ref, iso["organism_id"], spec["specimen_group"])}
        # The engine decides what is printed, not the screen: suppressed agents
        # never appear, and cascade, selective and on-request agents appear only
        # once somebody released them by name.
        ast_rows = cases.ast_results(work, iso["isolate_id"])
        # The engine decides, and it is given the identification state too: an
        # isolate that is not confirmed carries no susceptibility block, because a
        # table printed under "NOT REPORTED" is still read as a result.
        # The organism's AST group and the specimen group are given too, because
        # the reporting rules are written against those scopes and a report built
        # without them silently skips every one of them.
        group = engine.db.one(ref, "SELECT group_id FROM ast_group_member WHERE organism_id = ?",
                              (iso["organism_id"],)) or {}
        group_id = group.get("group_id", "")
        results = rules.reportable(ref, work, case["case_id"], iso["isolate_id"],
                                   ast_rows, panel_by_agent, iso["id_status"],
                                   iso["organism_id"], group_id, spec["specimen_group"])
        held = rules.withheld(ref, work, iso["isolate_id"], ast_rows, panel_by_agent,
                              iso["id_status"], iso["organism_id"], group_id,
                              spec["specimen_group"])
        if held:
            st.caption(f"Isolate {iso['label']}, not printed: " + "; ".join(
                f"{h['agent_id']} - {h['withheld_reason']}" for h in held[:8]))
        if results:
            lines.append("  Susceptibility:")
            for r in results:
                agent = engine.db.one(ref, "SELECT name_en FROM antimicrobial_master "
                                           "WHERE agent_id = ?", (r["agent_id"],)) or {}
                shown = r["category"]
                if r.get("forced_by"):
                    shown = f"{r['category']} (rule {r['forced_by']})"
                # Cefuroxime is published once for the oral route and once for
                # the parenteral one, and the categories differ: the same MIC
                # can be susceptible by one and intermediate by the other. The
                # report printed the category with no route on it, so the
                # clinician could not tell which of the two they were reading.
                # The route is on the breakpoint row the reading was placed
                # against, and it is printed with the agent.
                name = agent.get("name_en", r["agent_id"])
                route = engine.db.one(ref, "SELECT applies_to_note FROM breakpoint "
                                           "WHERE breakpoint_id = ?", (r["breakpoint_id"],))
                if route and (route["applies_to_note"] or "").strip():
                    name = f"{name} ({route['applies_to_note'].strip()})"
                lines.append(f"    {name:<32} "
                             f"{r['raw_value']:>8}  {shown}"
                             + (f"   [{r['report_note']}]" if r.get("report_note") else ""))
                # work_ast.comment is where the bench records what it saw, the
                # other route's category among it. It was stored and never
                # printed.
                if (r.get("comment") or "").strip():
                    lines.append(f"      {r['comment'].strip()}")
                # Susceptible dose dependent is not susceptible. The category
                # holds only if the prescriber uses the regimen the standard
                # ties it to, and "SDD" printed on its own is read as "S" by
                # anybody who has not met the term. The laboratory holds no
                # dosing table, so the report says what the category depends on
                # and names no dose.
                if r["category"] == "SDD":
                    lines.append("      Susceptible dose dependent: this category holds "
                                 "only with the dosing regimen the breakpoint is set "
                                 "for. It is not the same as susceptible. Confirm the "
                                 "regimen against the standard before relying on it.")
            lines.append(f"  Method: {results[0]['method']}; interpreted against the "
                         f"approved breakpoint table.")
        lines.append("")
    elif iso["outcome_type"] == "refer":
        lines.append(f"Isolate {iso['label']}: referred for identification.")
    elif iso["outcome_type"] == "stop_safety":
        lines.append(f"Isolate {iso['label']}: bench work stopped on safety grounds.")

if template["footer_en"]:
    lines += ["", template["footer_en"], template["footer_ar"]]

body = "\n".join(lines)
edited = st.text_area(
    "Report", value=body, height=420,
    help="Built from what was recorded. An edit here is kept beside the generated text "
         "and written into the audit trail against your name.")
if edited.strip() != body.strip():
    st.warning("This text is not the report the engines built. The difference is recorded "
               "with your name when the report is issued, and a named person is required.")

verdicts = release.evaluate(ref, work, case)
open_gates = release.open_gates(verdicts, cases.events(work, case["case_id"]))
if open_gates:
    st.error(f"{len(open_gates)} release gate(s) are open: "
             f"{', '.join(v['gate'].replace('_', ' ') for v in open_gates)}. "
             f"The report cannot be issued until each one is passed or settled by name.")
    st.page_link("pages/7_Release.py", label="Open the release gate", icon="🚦")

acknowledged = False
if open_gates:
    acknowledged = st.checkbox("I have read the open gates above and I am issuing the report "
                               "anyway, on my own responsibility")

c1, c2, c3 = st.columns(3)
if c1.button("Issue this report", type="primary",
             disabled=bool(open_gates) and not (acknowledged and state.actor())):
    try:
        cases.save_report(work, case["case_id"], edited, state.actor(), ref=ref,
                          acknowledged=acknowledged, generated_body=body)
    except cases.ReleaseRefused as exc:
        st.error(str(exc))
    else:
        cases.set_status(work, case["case_id"], "reported", state.actor())
        st.success("Report issued.")
        st.rerun()

payload = {
    "accession": case["accession"],
    "specimen_id": case["specimen_id"],
    "patient_factors": cases.factors(work, case["case_id"]),
    "reads": cases.reads(work, case["case_id"]),
    "isolates": [dict(i, ast=cases.ast_results(work, i["isolate_id"]))
                 for i in cases.isolates(work, case["case_id"])],
    "events": cases.events(work, case["case_id"]),
}

# The exports are the report. They carry the same gate, because a downloaded
# file leaves the laboratory exactly as a printed one does.
if open_gates and not (acknowledged and state.actor()):
    c2.caption("Download is held while a gate is open.")
    c3.caption("Export is held while a gate is open.")
else:
    if c2.download_button("Download as text", edited, file_name=f"{case['accession']}.txt"):
        cases.log(work, case["case_id"], "export",
                  "the report text was downloaded"
                  + (" with open gates" if open_gates else ""),
                  "report_export", state.actor())

    if c3.download_button("Export the case as JSON",
                          json.dumps(payload, indent=2, ensure_ascii=False),
                          file_name=f"{case['accession']}.json", mime="application/json",
                          help="The handover format for an external system. Every entry "
                               "carries the reference id it was decided from."):
        cases.log(work, case["case_id"], "export",
                  "the whole case was exported as JSON"
                  + (" with open gates" if open_gates else ""),
                  "case_export", state.actor())

st.divider()
st.markdown("#### Audit trail")
theme.table([{"At": e["at"][:16].replace("T", " "), "Who": e["actor"], "Step": e["step"],
               "Detail": e["detail"], "Rule": e["rule_ref"]}
              for e in cases.events(work, case["case_id"])])

for r in cases.reports(work, case["case_id"]):
    st.caption(f"Issued {r['issued_at'][:16].replace('T', ' ')} by {r['issued_by'] or '-'}")
