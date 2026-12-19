"""Quality control: what has to be run, what was run, and what a failure holds.

A control that was not run is not a control that passed. This page shows the
difference, and the laboratory's unanswered question - which control strains it
actually holds - is shown as a number rather than hidden."""

from __future__ import annotations

import streamlit as st

from datetime import date

from ui import cases, db, rules, state, theme

theme.page("QC", "🛡️")
ref = state.reference_connection()
work = state.work_connection()
state.actor_box()
theme.header("Quality control", "Nothing is released on a control that was never run")

schedule = db.rows(ref, "SELECT * FROM v_qc_plan ORDER BY target_type, target_id")
held = [s for s in schedule if s["strain_available"] == "yes"]
unknown = [s for s in schedule if s["strain_available"] == "unknown"]

recorded = cases.qc_results(work)
passed = [r for r in recorded if r["outcome"] == "pass"]
failed = [r for r in recorded if r["outcome"] == "fail"]

c1, c2, c3, c4 = st.columns(4)
theme.kpi(c1, "Controls scheduled", len(schedule), "#E3EDFB")
theme.kpi(c2, "Control strains confirmed held", len(held), "#DEF5E9")
theme.kpi(c3, "Strain not yet confirmed", len(unknown), "#FFF0E2")
theme.kpi(c4, "Failed controls on record", len(failed), "#FDE4E1")

if unknown:
    st.warning(f"{len(unknown)} scheduled controls name a strain the laboratory has not said "
               f"it holds. Until that inventory is recorded, the release gate "
               f"`strain_inventory_known` holds every result that depends on them. This is "
               f"the question that has been open since phase 2, not a bug.")

tab_run, tab_sched, tab_log = st.tabs(["Record a control", "The schedule", "What was run"])

with tab_run:
    kinds = sorted({s["target_type"] for s in schedule})
    kind = st.selectbox("What is being controlled", kinds)
    options = [s for s in schedule if s["target_type"] == kind]
    chosen = st.selectbox("Target", options,
                          format_func=lambda s: f"{s['target_name_en']} · {s['qc_role']} · "
                                                f"{s['control_organism_en'] or s['strain_designation'][:60]}")
    if chosen:
        st.markdown(f'<div class="om-card"><b>Pass means</b><br>{chosen["acceptance_en"]}'
                    f'<br><span style="color:#55606E">{chosen["frequency"].replace("_", " ")} · '
                    f'source {chosen["source_ref"]}</span></div>', unsafe_allow_html=True)
        a, b, c = st.columns(3)
        outcome = a.radio("Outcome", ["pass", "fail", "not_run"], horizontal=True)
        lot = b.text_input("Lot number", placeholder="required: a control with no lot "
                                                     "number proves nothing")
        expiry = c.text_input("Expiry", placeholder="YYYY-MM-DD")
        # An expiry that is not a date was stored as typed and then ignored by the
        # cover check (it skips a value it cannot read), so a control on an expired
        # lot looked as good as one in date. It is checked here, where it is typed.
        expiry_ok = True
        if expiry.strip():
            try:
                date.fromisoformat(expiry.strip())
            except ValueError:
                expiry_ok = False
                c.error("Write the expiry as YYYY-MM-DD, for example 2027-03-31.")
        observed = st.text_input("What was observed")
        rule = None
        if outcome == "fail":
            qc_rules = db.rows(ref, """SELECT * FROM qc_rule WHERE scope_type = 'all'
                                        OR (scope_type = 'target_type' AND scope_value = ?)
                                        ORDER BY qc_rule_id""", (kind,))
            pick = st.selectbox("Which failure is this?",
                                [r["qc_rule_id"] + " · " + r["condition_en"] for r in qc_rules])
            rule = next((r for r in qc_rules if pick and pick.startswith(r["qc_rule_id"] + " ")),
                        None)
            if rule is None:
                st.error("No quality control rule describes a failure for this kind of "
                         "target, so the failure cannot be recorded against one.")
                st.stop()
            st.error(f"{rule['action_en']}  \n\nHolds: {rule['hold_scope'].replace('_', ' ')}"
                     f"  \nRepeat: {rule['repeat_en']}")
            if rule["escalate_en"]:
                st.warning(rule["escalate_en"])
        action = st.text_input("Action taken", value=rule["action_en"] if rule else "")
        if outcome == "fail":
            affected = rules.results_affected_by(work, kind, chosen["target_id"],
                                                 cases.now())
            if affected:
                st.error(f"{len(affected)} case(s) used this target since the last passing "
                         f"control and have to be reviewed: "
                         f"{', '.join(a['case_id'][:12] for a in affected[:8])}")
            else:
                st.caption("No case used this target since the last passing control.")
        if st.button("Record this control", type="primary",
                     disabled=(outcome == "pass" and not lot.strip()) or not expiry_ok):
            cases.record_qc(work, chosen["qc_id"], kind, chosen["target_id"], outcome,
                            lot, expiry, observed, action,
                            rule["qc_rule_id"] if rule else "", state.actor())
            st.success("Recorded.")
            st.rerun()

        st.divider()
        st.caption("Is this target covered right now?")
        check_lot = st.text_input("Lot to check", value=lot, key="cover-lot")
        cover = rules.qc_cover(ref, work, kind, chosen["target_id"], check_lot)
        if cover.state == rules.BLOCK:
            st.error(cover.reason)
        elif cover.state == rules.CONDITIONAL:
            st.warning(cover.reason)
        else:
            st.success(cover.reason)

with tab_sched:
    term = st.text_input("Search the schedule", placeholder="medium, method, organism")
    rows = [s for s in schedule if not term or
            any(term.lower() in str(v).lower() for v in s.values())]
    st.caption(f"{len(rows)} of {len(schedule)} rows")
    theme.table([{"QC": s["qc_id"], "Type": s["target_type"], "Target": s["target_name_en"],
                   "Control": s["control_organism_en"] or s["strain_designation"][:60],
                   "Role": s["qc_role"], "Frequency": s["frequency"].replace("_", " "),
                   "Strain held": s["strain_available"],
                   "Question open": "yes" if s["needs_decision"] else ""}
                  for s in rows])

with tab_log:
    if not recorded:
        st.info("No control has been recorded yet, so nothing can be released.")
    else:
        theme.table([{"Run": r["run_at"][:16].replace("T", " "), "Type": r["target_type"],
                       "Target": r["target_id"], "Lot": r["lot_number"],
                       "Outcome": r["outcome"], "Observed": r["observed_en"],
                       "Rule": r["qc_rule_id"], "By": r["run_by"]}
                      for r in recorded])
