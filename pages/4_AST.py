"""Susceptibility: which agents this organism's panel offers, what the measured
value means against the breakpoint table, and - kept separate on purpose - what
the patient's own dimensions say about the agent.

The two halves of this page never mix. The left half is a laboratory statement
about an organism; the right half is a therapeutic note about a patient. The
database enforces the same separation: the panel tables carry no patient column
and the therapeutic table carries no organism column."""

from __future__ import annotations

import streamlit as st

from ui import cases, db, engine, state, theme

theme.page("AST", "💊")
ref = state.reference_connection()
work = state.work_connection()
state.actor_box()
theme.header("Susceptibility testing", "The panel for the organism, read against CLSI")

case = state.require_case(work)
spec = engine.specimen(ref, case["specimen_id"])
theme.stepper("ast")

named = [i for i in cases.isolates(work, case["case_id"]) if i["organism_id"]]
if not named:
    st.warning("No identified isolate on this case yet.")
    st.page_link("pages/3_Identification.py", label="Go to identification", icon="🔬")
    st.stop()

iso = named[0] if len(named) == 1 else next(
    i for i in named if i["isolate_id"] == st.selectbox(
        "Isolate", [i["isolate_id"] for i in named],
        format_func=lambda x: next(i["label"] for i in named if i["isolate_id"] == x)))
organism = engine.organism(ref, iso["organism_id"])
st.markdown(f"### {organism['name_en']}  ·  {spec['name_en']}")

if iso["id_status"] == "needs_confirmation":
    st.warning("This identification is not confirmed. Susceptibility may be set up, but "
               "neither the organism nor its results are reported until it is.")

panel = engine.panel_for(ref, organism["organism_id"], spec["specimen_group"])
if not panel:
    st.error("No panel covers this organism at this site. Nothing is tested blind.")
    st.stop()
group_id = panel[0]["group_id"]

methods = engine.ast_methods(ref, group_id)
mcol1, mcol2 = st.columns([2, 3])
method_row = mcol1.selectbox("Method", methods,
                             format_func=lambda m: f"{m['method']} ({m['medium_en']})")
method = method_row["method"] if method_row else "disk_diffusion"
if method_row and method_row["available_in_house"] != 1:
    mcol2.warning(f"Availability of {method_row['method']} in this laboratory is recorded as "
                  f"'{method_row['available_in_house']}'. Confirm before reporting from it.")
if method_row:
    mcol2.caption(f"{method_row['inoculum_en']} · {method_row['atmosphere']} · "
                  f"{method_row['incubation_h']} h at {method_row['temperature_c']} °C · "
                  f"QC: {method_row['qc_strain_en']}")

intrinsic = {r["agent_id"]: r for r in engine.intrinsic_for(ref, organism["organism_id"])}
factors = cases.factors(work, case["case_id"])
saved = {r["agent_id"]: r for r in cases.ast_results(work, iso["isolate_id"])}

st.markdown("#### Panel")
st.caption("Tier and report mode come from the panel table. A cascade agent is only released "
           "when its trigger is met; a suppressed agent is tested and not reported.")

for agent in panel:
    aid = agent["agent_id"]
    bps = engine.breakpoints_for(ref, organism["organism_id"], aid, method,
                                 spec["specimen_group"])
    ir = intrinsic.get(aid)
    with st.container():
        c1, c2, c3, c4 = st.columns([3, 2, 2, 3])
        c1.markdown(f"**{agent['agent_name_en']}**  \n"
                    f"<span style='color:#55606E'>{agent['tier']} · {agent['report_mode']}</span>",
                    unsafe_allow_html=True)
        value = c2.text_input("Value", key=f"v-{aid}",
                              value=saved.get(aid, {}).get("raw_value", ""),
                              placeholder="mm" if method == "disk_diffusion" else "mg/L",
                              label_visibility="collapsed")
        if ir and ir["action"] == "report_resistant":
            result = {"category": "R", "why": f"intrinsic resistance ({ir['ir_id']}): "
                                              f"{ir['mechanism_en']}"}
            bp_id = ""
        elif not bps:
            result = {"category": "undetermined",
                      "why": f"no breakpoint for this agent with {method}"}
            bp_id = ""
        elif value.strip():
            result = engine.interpret(bps[0], value)
            bp_id = bps[0]["breakpoint_id"]
        else:
            result = {"category": "", "why": ""}
            bp_id = bps[0]["breakpoint_id"] if bps else ""
        if result["category"]:
            c3.markdown(theme.category_badge(result["category"]), unsafe_allow_html=True)
        c4.caption(result["why"])

        notes = []
        if agent["report_mode"] == "cascade" and agent["cascade_trigger_en"]:
            notes.append(f"Released only when: {agent['cascade_trigger_en']}")
        if agent["report_mode"] == "suppress":
            notes.append("Tested but not reported on this panel.")
        if agent["report_comment_en"]:
            notes.append(agent["report_comment_en"])
        if ir:
            notes.append(f"Intrinsic: {ir['mechanism_en']}")
        for t in engine.therapeutic(ref, aid, spec["specimen_group"], factors):
            notes.append(f"Patient factor · {t['factor_name_en']}: {t['verdict']} - "
                         f"{t['rationale_en']}")
        if notes:
            with c4.expander("notes"):
                for n in notes:
                    st.caption(n)

        if value.strip() and result["category"]:
            cases.save_ast(work, case["case_id"], iso["isolate_id"], agent["panel_id"], aid,
                           method, value, result["category"], bp_id, state.actor(),
                           0 if agent["report_mode"] == "suppress" else 1,
                           "; ".join(notes))

st.divider()
st.markdown("#### Reporting rules that apply")
for r in engine.reporting_rules(ref, organism["organism_id"], group_id,
                                spec["specimen_group"]):
    st.markdown(f'<div class="om-card"><b>{r["ast_rule_id"]}</b> · {r["condition_en"]}<br>'
                f'<span style="color:#55606E">{r["action"]} {r["action_target"]} - '
                f'{r["rationale_en"]}</span></div>', unsafe_allow_html=True)

st.markdown("#### Phenotypes to look for")
phen = db.rows(ref, "SELECT * FROM resistance_phenotype WHERE group_id = ?", (group_id,))
for p in phen:
    st.caption(f"**{p['name_en']}** · screen: {p['screening_test_en']} · "
               f"confirm: {p['confirmation_test_en']} · {p['reporting_consequence_en']}")

if st.button("Susceptibility finished, go to the report", type="primary"):
    cases.set_status(work, case["case_id"], "ast", state.actor())
    st.page_link("pages/5_Report.py", label="Open the report", icon="📄")
