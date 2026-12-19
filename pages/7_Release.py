"""The release gate: every reason this result is not out yet, in one place.

A gate the record cannot answer is not passed quietly. It is put to the person
releasing the report, and whatever they decide is written into the audit trail
with their name on it."""

from __future__ import annotations

import streamlit as st

from ui import cases, release, state, theme

theme.page("Release", "🚦")
ref = state.reference_connection()
work = state.work_connection()
state.actor_box()
theme.header("Release", "What stands between this result and the report")

case = state.require_case(work)
theme.stepper("reported" if case["status"] == "reported" else "ast")
st.markdown(f"### {case['accession']}")

verdicts = release.evaluate(ref, work, case)
blocks = [v for v in verdicts if v["state"] == "block"]
asks = [v for v in verdicts if v["state"] == "ask"]
passes = [v for v in verdicts if v["state"] == "pass"]

c1, c2, c3 = st.columns(3)
theme.kpi(c1, "Gates passed", len(passes), "#DEF5E9")
theme.kpi(c2, "Waiting on you", len(asks), "#FFF0E2")
theme.kpi(c3, "Blocking", len(blocks), "#FDE4E1")

ICON = {"pass": "🟢", "ask": "🟠", "block": "🔴"}
for v in verdicts:
    with st.expander(f"{ICON[v['state']]} {v['gate'].replace('_', ' ')} — {v['detail']}",
                     expanded=v["state"] != "pass"):
        st.caption(v["rule"]["condition_en"])
        st.caption(f"Why: {v['rule']['rationale_en']}")
        if v["state"] == "block" and not v["override_allowed"]:
            st.error(v["rule"]["action_en"])
            st.caption("This gate cannot be passed by a signature. The reference table "
                       "marks it as blocking without override, so the condition itself has "
                       "to be met before the report can be issued.")
        elif v["state"] == "block":
            st.error(v["rule"]["action_en"])
            st.caption(f"This gate can be passed, by: {v['override_by']}. It is never passed "
                       f"silently: your name and your reason are written beside the result.")
            note = st.text_input("Reason for passing it", key=f"o-{v['gate']}")
            if st.button("Pass this gate and sign for it", key=f"ob-{v['gate']}",
                         disabled=not note.strip() or not state.actor()):
                cases.record_release(work, case["case_id"], v["gate"], "passed by hand",
                                     note, state.actor())
                st.rerun()
            if not state.actor():
                st.caption("Put your name in the sidebar first.")
        elif v["state"] == "ask":
            # An answer is the gate. Confirming with an empty box settled gates
            # like phenotype_workup_complete on one click until the review.
            note = st.text_input("Your answer, which goes in the audit trail",
                                 key=f"a-{v['gate']}")
            if st.button("Confirm this gate", key=f"ab-{v['gate']}",
                         disabled=not (note.strip() and state.actor())):
                cases.record_release(work, case["case_id"], v["gate"], "confirmed",
                                     note, state.actor())
                st.rerun()
            if not note.strip():
                st.caption("Write the answer before you confirm it: an empty confirmation "
                           "records nothing that can be read later.")

st.divider()
st.markdown("#### Critical results to telephone")
due = release.critical_due(ref, work, case)
called = {c["crit_id"] for c in cases.calls(work, case["case_id"]) if c["reached"]}
if not due:
    st.success("Nothing on this case is on the critical list.")
for rule in due:
    done = rule["crit_id"] in called
    with st.expander(f"{'✅' if done else '📞'} {rule['crit_id']} · {rule['condition_en']}",
                     expanded=not done):
        st.markdown(f"**Message:** {rule['message_en']}")
        st.caption(f"Who: {rule['call_whom_en']}")
        st.caption(f"Record: {rule['record_en']}")
        if rule["also_notify_en"]:
            st.warning(f"Also: {rule['also_notify_en']}")
        if not done:
            whom = st.text_input("Who was called", key=f"w-{rule['crit_id']}")
            said = st.text_input("What was said", key=f"s-{rule['crit_id']}")
            reached = st.checkbox("They were reached", value=True, key=f"r-{rule['crit_id']}")
            if st.button("Record the call", key=f"c-{rule['crit_id']}",
                         disabled=not whom.strip()):
                cases.record_call(work, case["case_id"], rule["crit_id"], whom, said,
                                  int(reached), state.actor())
                st.rerun()
            if not reached:
                st.caption(rule["unreachable_en"])

st.divider()
# The same definition the report page and the issuing service use, so the three
# can never disagree about whether a gate is open.
still_open = release.open_gates(verdicts, cases.events(work, case["case_id"]))
if still_open:
    st.error(f"{len(still_open)} gate(s) still open. The report is not released.")
else:
    st.success("Every gate is passed or settled by name.")
st.page_link("pages/5_Report.py", label="Go to the report", icon="📄")
