"""Receiving a specimen: who it belongs to, whether it is acceptable, and what
the plan says to set up. Nothing is plated before the acceptance rules have been
shown, because a specimen that should have been refused is the one error a
culture cannot recover from."""

from __future__ import annotations

import streamlit as st

from ui import cases, engine, state, theme

theme.page("New culture", "➕")
ref = state.reference_connection()
work = state.work_connection()
state.actor_box()
theme.header("New culture", "Register a specimen and set up its plates")

specimens = engine.specimens(ref)
labels = {f"{s['name_en']} · {s['specimen_code']}": s["specimen_id"] for s in specimens}

st.markdown("##### 1 · Patient and specimen")
with st.container():
    a, b = st.columns(2)
    with a:
        patient_ref = st.text_input("Patient ID", placeholder="P-2026-12456")
        patient_name = st.text_input("Name", placeholder="optional")
        age = st.text_input("Age (years)", placeholder="45")
        sex = st.selectbox("Sex", ["", "male", "female"])
    with b:
        ward = st.text_input("Ward or clinic", placeholder="ICU")
        requested_by = st.text_input("Requested by", placeholder="Dr ...")
        chosen = st.selectbox("Specimen type", list(labels))
        specimen_id = labels[chosen]
        methods = engine.collection_methods(ref, specimen_id)
        method_label = st.selectbox(
            "Collection method",
            ["(not stated)"] + [m["method_name_en"] for m in methods])
    clinical = st.text_area("Clinical details", placeholder="fever, cough, ? pneumonia",
                            height=70)

method_id = ""
for m in methods:
    if m["method_name_en"] == method_label:
        method_id = m["method_id"]

spec = engine.specimen(ref, specimen_id)
all_factors = engine.patient_factors(ref)
factor_labels = {f"{f['name_en']} ({f['factor_type']})": f["factor_id"] for f in all_factors}
picked = st.multiselect("Patient factors that change the work", list(factor_labels),
                        help="These drive the culture plan and, separately, the therapeutic "
                             "view on the AST page. They never change which organism is reported.")
factors = [factor_labels[p] for p in picked]

st.markdown("##### 2 · Acceptance")
rules = engine.acceptance_rules(ref, spec)
rejecting = [r for r in rules if r["decision"] == "reject"]
st.markdown('<div class="om-card">', unsafe_allow_html=True)
st.caption(f"{len(rules)} acceptance rules apply to {spec['name_en']}. "
           f"{len(rejecting)} of them can refuse the specimen.")
with st.expander("Show the rules that apply", expanded=False):
    st.dataframe([{"Rule": r["rule_id"], "Condition": r["condition_en"],
                   "Decision": r["decision"], "Action": r["action_en"],
                   "Severity": r["severity"]} for r in rules],
                 use_container_width=True, hide_index=True)
decision = st.radio("Decision on receipt",
                    ["accepted", "accepted_with_comment", "rejected"], horizontal=True)
note = st.text_input("Reason or comment on the report",
                     placeholder="which rule, in your words" if decision != "accepted" else "")
st.markdown("</div>", unsafe_allow_html=True)

st.markdown("##### 3 · What the plan says to set up")
plans = engine.culture_plans(ref, spec, method_id, factors)
if not plans:
    st.warning("No culture plan matches this specimen with the method and factors chosen. "
               "Nothing will be plated automatically.")
chosen_media = []
for plan in plans:
    media = engine.plan_media(ref, plan["plan_id"])
    with st.expander(f"{plan['plan_id']} · {plan['indication_en']} "
                     f"({plan['scope_type']} scope, {plan['plan_action']})",
                     expanded=plan["plan_action"] != "suppress"):
        if plan["direct_examination"]:
            st.info(f"Direct examination: {plan['direct_examination']}")
        if plan["processing_en"]:
            st.caption(plan["processing_en"])
        if not media:
            st.caption("This plan changes the processing or the reporting, not the media.")
        for m in media:
            key = f"{plan['plan_id']}|{m['media_id']}"
            default = bool(m["mandatory"])
            tick = st.checkbox(
                f"{m['media_name_en']} · {m['media_role']}"
                + (f" · {m['protocol_name']}" if m["protocol_name"] else "")
                + ("  **(mandatory)**" if m["mandatory"] else ""),
                value=default, key=key)
            if m["lab_available"] == 0:
                st.caption("⚠️ This medium is not marked as available in the laboratory.")
            if tick:
                chosen_media.append((plan["plan_id"], m))

st.divider()
if st.button("Receive the specimen and set up the plates", type="primary",
             disabled=not patient_ref and not patient_name):
    status = "rejected" if decision == "rejected" else ("plated" if chosen_media else "received")
    case_id = cases.create_case(work, {
        "accession": cases.next_accession(work),
        "patient_ref": patient_ref, "patient_name": patient_name, "age_years": age,
        "sex": sex, "ward": ward, "requested_by": requested_by,
        "clinical_details": clinical, "specimen_id": specimen_id, "method_id": method_id,
        "received_at": cases.now(), "status": status,
        "acceptance": decision, "acceptance_note": note,
    }, factors, state.actor())
    for plan_id, m in chosen_media:
        cases.add_plate(work, case_id, plan_id, m["media_id"], m["protocol_id"] or "",
                        m["media_role"], state.actor())
    state.open_case(case_id)
    case = cases.case(work, case_id)
    if decision == "rejected":
        st.error(f"{case['accession']} recorded as rejected. The requester must be told.")
    else:
        st.success(f"{case['accession']} received, {len(chosen_media)} plates set up. "
                   f"It is now the open case.")
    st.page_link("pages/2_Worklist.py", label="Go to the worklist", icon="📋")
