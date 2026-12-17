"""The worklist, and the reading bench: what grew on each plate, and what the
growth interpretation rules make of it."""

from __future__ import annotations

import streamlit as st

from ui import cases, engine, state, theme

theme.page("Worklist", "📋")
ref = state.reference_connection()
work = state.work_connection()
state.actor_box()
theme.header("My worklist", "Open a case, read its plates, decide what grew")

rows = cases.cases(work)
if not rows:
    st.info("Nothing in the laboratory yet.")
    st.page_link("pages/1_New_culture.py", label="Register a specimen", icon="➕")
    st.stop()

filt = st.radio("Show", ["In progress", "All", "Reported"], horizontal=True)
view = {"In progress": [c for c in rows if c["status"] not in ("reported", "rejected")],
        "All": rows,
        "Reported": [c for c in rows if c["status"] == "reported"]}[filt]

for c in view:
    spec = engine.specimen(ref, c["specimen_id"]) or {}
    cols = st.columns([2, 2, 3, 2, 2])
    cols[0].write(f"**{c['accession']}**")
    cols[1].write(c["patient_ref"] or c["patient_name"] or "-")
    cols[2].write(spec.get("name_en", c["specimen_id"]))
    cols[3].write(c["status"].replace("_", " "))
    if cols[4].button("Open", key=f"open-{c['case_id']}"):
        state.open_case(c["case_id"])
        st.rerun()

st.divider()
case = state.require_case(work)
spec = engine.specimen(ref, case["specimen_id"])
theme.stepper(case["status"])

st.markdown(f"### {case['accession']} · {spec['name_en']}")
meta = st.columns(4)
meta[0].caption(f"Patient: {case['patient_ref'] or case['patient_name'] or '-'}")
meta[1].caption(f"Ward: {case['ward'] or '-'}")
meta[2].caption(f"Received: {case['received_at'][:16].replace('T', ' ')}")
meta[3].caption(f"Acceptance: {case['acceptance'].replace('_', ' ')}")
if case["acceptance_note"]:
    st.info(case["acceptance_note"])

plates = cases.plates(work, case["case_id"])
if not plates:
    st.warning("No plates are recorded for this case.")

rules = engine.growth_rules(ref, spec)
rule_labels = {f"{r['rule_id']} · {r['condition_en']} → {r['significance']}": r
               for r in rules}

st.markdown("#### Plates and reads")
for p in plates:
    media = engine.db.one(ref, "SELECT * FROM culture_media_master WHERE media_id = ?",
                          (p["media_id"],)) or {}
    protocol = engine.db.one(ref, "SELECT * FROM incubation_protocol WHERE protocol_id = ?",
                             (p["protocol_id"],)) if p["protocol_id"] else None
    with st.expander(f"{media.get('name_en', p['media_id'])} · {p['media_role']} · "
                     f"set up {p['plated_at'][:16].replace('T', ' ')}", expanded=True):
        if protocol:
            st.caption(f"{protocol['atmosphere']} at {protocol['temp_c']} °C · "
                       f"first read at {protocol['first_read_h']} h · "
                       f"{protocol['read_schedule']} · discard: {protocol['discard_rule']}")
        past = [r for r in cases.reads(work, case["case_id"]) if r["plate_id"] == p["plate_id"]]
        if past:
            st.dataframe([{"Read": r["read_at"][:16].replace("T", " "), "Growth": r["growth"],
                           "Count": f"{r['colony_count']} {r['count_unit']}".strip(),
                           "Rule": r["rule_id"], "Significance": r["significance"],
                           "AST allowed": r["ast_allowed"] or "-"}
                          for r in past], use_container_width=True, hide_index=True)
        g = st.selectbox("What do you see?", ["no_growth", "growth", "mixed", "overgrown"],
                         key=f"g-{p['plate_id']}")
        cc1, cc2, cc3 = st.columns(3)
        count = cc1.text_input("Colony count", key=f"c-{p['plate_id']}",
                               placeholder="e.g. 10^5")
        unit = cc2.text_input("Unit", key=f"u-{p['plate_id']}", placeholder="cfu/mL")
        morph = cc3.text_input("Colony morphology", key=f"m-{p['plate_id']}",
                               placeholder="lactose fermenting, grey, 2 mm")
        pick = st.selectbox("Which rule does this match?", ["(none yet)"] + list(rule_labels),
                            key=f"r-{p['plate_id']}")
        rule = rule_labels.get(pick)
        if rule:
            st.markdown(f'<div class="om-card"><b>{rule["significance"]}</b> · '
                        f'{rule["interpretation_en"]}<br><span style="color:#55606E">'
                        f'{rule["action_en"]}</span></div>', unsafe_allow_html=True)
            if rule["report_comment_en"]:
                st.caption(f"Report comment: {rule['report_comment_en']}")
            if rule["decision_options_en"]:
                st.warning(f"This rule leaves a decision to you: {rule['decision_options_en']}")
        if st.button("Record this read", key=f"b-{p['plate_id']}"):
            cases.add_read(work, case["case_id"], p["plate_id"], {
                "growth": g, "colony_count": count, "count_unit": unit, "morphology": morph,
                "rule_id": rule["rule_id"] if rule else "",
                "significance": rule["significance"] if rule else "",
                "ast_allowed": rule["ast_allowed"] if rule else "",
            }, state.actor())
            if case["status"] in ("received", "plated"):
                cases.set_status(work, case["case_id"], "reading", state.actor())
            st.rerun()

st.divider()
st.markdown("#### Isolates taken from this case")
for iso in cases.isolates(work, case["case_id"]):
    name = "-"
    if iso["organism_id"]:
        o = engine.organism(ref, iso["organism_id"]) or {}
        name = o.get("name_en", iso["organism_id"])
    st.write(f"**{iso['label']}** · {iso['id_status'].replace('_', ' ')} · {name}")
label = st.text_input("Label for a new isolate", placeholder="isolate 1, grey colony on blood agar")
plate_choice = st.selectbox("From which plate", [p["plate_id"] for p in plates] or ["-"],
                            format_func=lambda pid: next(
                                (engine.db.one(ref, "SELECT name_en FROM culture_media_master "
                                                    "WHERE media_id = ?", (p["media_id"],))["name_en"]
                                 for p in plates if p["plate_id"] == pid), pid))
if st.button("Open an isolate", disabled=not label or not plates):
    cases.add_isolate(work, case["case_id"], plate_choice, label, state.actor())
    cases.set_status(work, case["case_id"], "identification", state.actor())
    st.rerun()
