"""Receiving a specimen: who it belongs to, whether it is acceptable, and what
the plan says to set up. Nothing is plated before the acceptance rules have been
shown, because a specimen that should have been refused is the one error a
culture cannot recover from."""

from __future__ import annotations

import streamlit as st

from ui import cases, engine, rules, state, theme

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
conflicts = rules.factor_conflicts(ref, factors)
for group, first, second in conflicts:
    st.error(f"**{first}** and **{second}** are both ticked, and a patient cannot be both "
             f"({group}). Untick one, or say below why both apply.")
conflict_note = ""
if conflicts:
    conflict_note = st.text_input("Why both apply, for the record",
                                  placeholder="your reason, which is saved with your name")

st.markdown("##### 2 · Acceptance")
st.caption("Tick the conditions that are true of the specimen in front of you. The engine "
           "decides what follows; you are not asked to decide and then justify it.")
questions = rules.acceptance_questions(ref, spec)
all_rules = engine.acceptance_rules(ref, spec)
st.markdown('<div class="om-card">', unsafe_allow_html=True)
met = []
for r in questions:
    mark = "🔴" if r["decision"] == "reject" else "🟠"
    if st.checkbox(f"{mark} {r['condition_en']}  ·  *{r['rule_id']}*", key=f"acc-{r['rule_id']}"):
        met.append(r["rule_id"])
with st.expander(f"All {len(all_rules)} acceptance rules for {spec['name_en']}"):
    theme.table([{"Rule": r["rule_id"], "Condition": r["condition_en"],
                   "Decision": r["decision"], "Action": r["action_en"],
                   "Severity": r["severity"]} for r in all_rules])
st.markdown("</div>", unsafe_allow_html=True)

verdict = rules.acceptance(ref, spec, met)
acknowledge, note = False, ""
if verdict.blocked:
    st.error(f"**The rules say this specimen is rejected.**\n\n{verdict.reason}\n\n"
             f"Rule {verdict.rule_ref}")
    acknowledge = st.checkbox("I have read this and I am processing the specimen anyway, "
                              "on my own responsibility")
    note = st.text_input("Why you are processing it", key="acc-why",
                         placeholder="your reason, saved with your name against "
                                     + verdict.rule_ref)
    decision = "accepted_with_comment" if acknowledge else "rejected"
elif verdict.state == rules.CONDITIONAL:
    st.warning(f"Accepted with a comment on the report: {verdict.reason}")
    decision = "accepted_with_comment"
    note = st.text_input("The comment that will be printed", value=verdict.reason)
else:
    st.success("No acceptance rule is met. The specimen is accepted.")
    decision = "accepted"

st.markdown("##### 3 · What the plan says to set up")
plans = engine.culture_plans(ref, spec, method_id, factors)
if not plans:
    st.warning("No culture plan matches this specimen with the method and factors chosen. "
               "Nothing will be plated automatically.")
chosen_media = []
for plan in plans:
    media = engine.plan_media(ref, plan["plan_id"])
    said = {"set_up": "the plan for this specimen",
            "add_media": "adds plates to whatever else is set up",
            "replace": "stands in place of the general plan",
            "process_only": "handling only, no plates of its own"}
    with st.expander(f"{plan['plan_id']} · {plan['indication_en']} "
                     f"({plan['scope_type']} scope · "
                     f"{said.get(plan['plan_action'], plan['plan_action'])})",
                     expanded=True):
        if plan["plan_action"] == "replace":
            st.info("This plan takes the place of the general plan for this specimen, "
                    "so the general plates are not listed.")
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
                st.text_input("Lot number of this medium",
                              key=f"lot-{plan['plan_id']}-{m['media_id']}",
                              placeholder="the control that covers this plate is matched "
                                          "to this lot",
                              label_visibility="collapsed")
                chosen_media.append((plan["plan_id"], m))

st.divider()
# Only going ahead over a rejecting rule needs a signature. The button used to be
# disabled whenever a rejecting rule was met and had not been signed past, which
# is exactly the case of a specimen that is simply being rejected, so a rejection
# could never be recorded: the "rejected" branch below was unreachable and the
# dashboard's "Rejected on receipt" count could only ever be zero.
blocked_unsigned = verdict.blocked and acknowledge and not (note.strip() and state.actor())
# Two ticked factors that exclude each other need the reason written down. The
# message above says so, but nothing enforced it: the case could be received with
# the conflict and no note at all.
conflict_unexplained = bool(conflicts) and not conflict_note.strip()
if conflict_unexplained:
    st.info("Give the reason both factors apply, or untick one, before the specimen is "
            "received.")
if verdict.blocked and not acknowledge:
    st.info("Leave the box unticked to record the rejection. To process the specimen "
            "anyway, tick it, give your reason, and put your name in the sidebar. "
            "Nothing is hidden from you; it is recorded.")
elif blocked_unsigned:
    st.info("To process it anyway, give your reason and put your name in the sidebar. "
            "Nothing is hidden from you; it is recorded.")
if st.button("Record the rejection" if decision == "rejected"
             else "Receive the specimen and set up the plates", type="primary", key="receive",
             disabled=(not patient_ref and not patient_name) or blocked_unsigned
             or conflict_unexplained):
    status = "rejected" if decision == "rejected" else ("plated" if chosen_media else "received")
    case_id = cases.create_case(work, {
        "accession": cases.next_accession(work),
        "patient_ref": patient_ref, "patient_name": patient_name, "age_years": age,
        "sex": sex, "ward": ward, "requested_by": requested_by,
        "clinical_details": clinical, "specimen_id": specimen_id, "method_id": method_id,
        "received_at": cases.now(), "status": status,
        "acceptance": decision,
        "acceptance_note": (f"{verdict.rule_ref}: {verdict.reason}"
                            if decision == "rejected" else note),
    }, factors, state.actor())
    if verdict.blocked and acknowledge:
        rules.override(work, case_id, "acceptance", verdict.rule_ref, note, state.actor())
    if conflicts and conflict_note.strip():
        rules.override(work, case_id, "patient_factors", "mutually_exclusive",
                       conflict_note, state.actor() or "unnamed")
    # A specimen recorded as rejected is not plated. The plates ticked on this
    # page were set up anyway, so a rejected case carried plates and went on
    # appearing to need reading.
    if decision == "rejected":
        chosen_media = []
    for plan_id, m in chosen_media:
        lot = st.session_state.get(f"lot-{plan_id}-{m['media_id']}", "")
        cases.add_plate(work, case_id, plan_id, m["media_id"], m["protocol_id"] or "",
                        m["media_role"], state.actor(), lot)
    state.open_case(case_id)
    case = cases.case(work, case_id)
    if decision == "rejected":
        st.error(f"{case['accession']} recorded as rejected. The requester must be told.")
    else:
        st.success(f"{case['accession']} received, {len(chosen_media)} plates set up. "
                   f"It is now the open case.")
    st.page_link("pages/2_Worklist.py", label="Go to the worklist", icon="📋")
