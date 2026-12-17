"""Orange Microbiology Intelligence System - the bench application.

Run it with:  streamlit run app.py

This file is the entry point. Everything the microbiologist does to a specimen,
from the moment it is received until the final report, happens on the pages in
pages/, and every decision those pages offer is read from the knowledge base in
data/ rather than written into the screens.
"""

from __future__ import annotations

from datetime import date

import streamlit as st

from ui import cases, db, engine, state, theme

theme.page("Dashboard", "🧫")
ref = state.reference_connection()
work = state.work_connection()
state.actor_box()

who = state.actor() or "colleague"
theme.header(f"Welcome {who}",
             f"Today is {date.today().strftime('%A, %d %B %Y')}")

all_cases = cases.cases(work)
open_cases = [c for c in all_cases if c["status"] not in ("reported", "rejected")]
reported = [c for c in all_cases if c["status"] == "reported"]
rejected = [c for c in all_cases if c["status"] == "rejected"]

c1, c2, c3, c4 = st.columns(4)
theme.kpi(c1, "Cases in the laboratory", len(all_cases), "#E3EDFB")
theme.kpi(c2, "In progress", len(open_cases), "#FFF0E2")
theme.kpi(c3, "Reported", len(reported), "#DEF5E9")
theme.kpi(c4, "Rejected on receipt", len(rejected), "#FDE4E1")

st.markdown("#### Where the work stands")
current = state.current_case(work)
theme.stepper(current["status"] if current else "received")

left, right = st.columns([3, 2])

with left:
    st.markdown("#### Recent cases")
    if not all_cases:
        st.info("Nothing received yet. Register the first specimen from **New culture**.")
        st.page_link("pages/1_New_culture.py", label="Register a specimen", icon="➕")
    else:
        table = []
        for c in all_cases[:12]:
            spec = engine.specimen(ref, c["specimen_id"]) or {}
            isolates = cases.isolates(work, c["case_id"])
            named = [i for i in isolates if i["organism_id"]]
            organism = ""
            if named:
                o = engine.organism(ref, named[0]["organism_id"]) or {}
                organism = o.get("name_en", "")
            table.append({
                "Accession": c["accession"],
                "Patient": c["patient_ref"] or c["patient_name"],
                "Specimen": spec.get("name_en", c["specimen_id"]),
                "Organism": organism or "-",
                "Status": c["status"].replace("_", " "),
            })
        st.dataframe(table, use_container_width=True, hide_index=True)

with right:
    st.markdown("#### What needs attention")
    alerts = []
    for c in open_cases:
        isolates = cases.isolates(work, c["case_id"])
        for iso in isolates:
            if iso["organism_id"]:
                risk = engine.high_risk(ref, iso["organism_id"])
                if risk:
                    o = engine.organism(ref, iso["organism_id"]) or {}
                    alerts.append(("🔴", f"{c['accession']}: {o.get('name_en','')} - "
                                         f"{risk['immediate_action_en'][:90]}"))
            if iso["id_status"] == "needs_confirmation":
                alerts.append(("🟠", f"{c['accession']}: {iso['label']} is presumptive and "
                                     f"waits on a confirmatory test before it is reported"))
        if c["acceptance"] == "accepted_with_comment":
            alerts.append(("🟡", f"{c['accession']}: accepted with a comment on the report"))
    if not alerts:
        st.success("Nothing flagged on the open cases.")
    for icon, text in alerts[:10]:
        st.markdown(f"{icon} {text}")

    st.markdown("#### Knowledge base")
    counts = {
        "Specimens": db.scalar(ref, "SELECT COUNT(*) FROM specimen_master"),
        "Culture plans": db.scalar(ref, "SELECT COUNT(*) FROM culture_plan"),
        "Organisms": db.scalar(ref, "SELECT COUNT(*) FROM organism_master"),
        "Antimicrobials": db.scalar(ref, "SELECT COUNT(*) FROM antimicrobial_master"),
        "Breakpoints": db.scalar(ref, "SELECT COUNT(*) FROM breakpoint"),
        "QC schedules": db.scalar(ref, "SELECT COUNT(*) FROM qc_schedule"),
    }
    st.dataframe([{"Table": k, "Rows": v} for k, v in counts.items()],
                 use_container_width=True, hide_index=True)
    pending = (db.scalar(ref, "SELECT COUNT(*) FROM v_pending_scientific_review") +
               db.scalar(ref, "SELECT COUNT(*) FROM v_pending_culture_review") +
               db.scalar(ref, "SELECT COUNT(*) FROM v_pending_identification_review") +
               db.scalar(ref, "SELECT COUNT(*) FROM v_pending_ast_review") +
               db.scalar(ref, "SELECT COUNT(*) FROM v_pending_qc_review"))
    if pending:
        st.warning(f"{pending} rows still wait on scientific review.")
        st.page_link("pages/9_Review_and_approval.py", label="Review and approve", icon="✅")
