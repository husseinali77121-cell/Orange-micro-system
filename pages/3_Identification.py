"""Identification, one test at a time.

The screen never names an organism on its own. It shows the node the isolate has
reached, the test that node calls for, and the branches that node publishes; the
microbiologist records the result and the tree moves. Where a node says the
organism must be confirmed, referred, or that bench work stops, the screen says
so and does not offer a name to report."""

from __future__ import annotations

import streamlit as st

from ui import cases, db, engine, state, theme

theme.page("Identification", "🔬")
ref = state.reference_connection()
work = state.work_connection()
state.actor_box()
theme.header("Identification", "The biochemical tests this isolate calls for, in order")

case = state.require_case(work)
spec = engine.specimen(ref, case["specimen_id"])
theme.stepper("identification")

isolates = cases.isolates(work, case["case_id"])
if not isolates:
    st.warning("This case has no isolate yet. Open one on the worklist page.")
    st.page_link("pages/2_Worklist.py", label="Back to the worklist", icon="📋")
    st.stop()

choice = st.selectbox("Isolate", [i["isolate_id"] for i in isolates],
                      format_func=lambda i: next(x["label"] or i for x in isolates
                                                 if x["isolate_id"] == i))
iso = cases.isolate(work, choice)

# ------------------------------------------------------------------ entry ---
if not iso["node_id"]:
    st.markdown("##### Where does this isolate enter?")
    st.caption("The Gram stain and the colony morphology decide the tree. Nothing else does.")
    entries = db.rows(ref, "SELECT * FROM identification_entry ORDER BY gram_reaction, morphology")
    a, b = st.columns(2)
    gram = a.selectbox("Gram reaction", sorted({e["gram_reaction"] for e in entries}))
    morph = b.selectbox("Morphology", sorted({e["morphology"] for e in entries
                                              if e["gram_reaction"] == gram}))
    matches = [e for e in entries if e["gram_reaction"] == gram and e["morphology"] == morph]
    for e in matches:
        st.markdown(f'<div class="om-card"><b>{e["tree_id"]}</b><br>{e["notes"] or ""}'
                    f'{"<br><i>" + e["extra_condition_en"] + "</i>" if e["extra_condition_en"] else ""}'
                    f'</div>', unsafe_allow_html=True)
    if matches:
        pick = st.selectbox("Tree", [e["entry_id"] for e in matches],
                            format_func=lambda eid: next(
                                f"{e['tree_id']} · {e['extra_condition_en'] or 'no extra condition'}"
                                for e in matches if e["entry_id"] == eid))
        entry = next(e for e in matches if e["entry_id"] == pick)
        if st.button("Start here", type="primary"):
            cases.update_isolate(work, iso["isolate_id"], tree_id=entry["tree_id"],
                                 node_id=entry["root_node_id"])
            cases.log(work, case["case_id"], "identification",
                      f"{iso['label']} entered {entry['tree_id']}", entry["entry_id"],
                      state.actor())
            st.rerun()
    else:
        st.warning("No tree covers this combination. The isolate is not worked up blind.")
    st.stop()

# ------------------------------------------------------------- the walk -----
steps = cases.id_steps(work, iso["isolate_id"])
if steps:
    st.markdown("##### Tests done so far")
    theme.table([{"Node": s["node_id"],
                   "Test": (engine.test(ref, s["test_id"]) or {}).get("name_en", s["test_id"]),
                   "Result": s["result"],
                   "At": s["recorded_at"][:16].replace("T", " ")} for s in steps])

node = engine.node(ref, iso["node_id"])
if not node:
    st.error(f"Node {iso['node_id']} is not in the tree.")
    st.stop()

st.markdown("##### This step")
outcome = node["outcome_type"]

if outcome in ("next_test", "") and node["test_id"]:
    t = engine.test(ref, node["test_id"])
    st.markdown(f'<div class="om-card"><b>{t["name_en"]}</b> · {t["name_ar"] or ""}<br>'
                f'{t["principle_en"]}<br><span style="color:#55606E">Read after '
                f'{t["read_after"] or "-"} · expected values: {t["result_values"]}</span></div>',
                unsafe_allow_html=True)
    if t["pitfalls_en"]:
        st.warning(f"Pitfall: {t['pitfalls_en']}")
    if t["qc_positive_organism"] or t["qc_negative_organism"]:
        st.caption(f"QC: positive {t['qc_positive_organism'] or '-'}, "
                   f"negative {t['qc_negative_organism'] or '-'} ({t['qc_frequency'] or '-'})")
    if t["biosafety_note"]:
        st.error(f"Biosafety: {t['biosafety_note']}")

    children = engine.node_children(ref, node["node_id"])
    if not children:
        st.warning("This node has no branches recorded. The tree stops here.")
    else:
        result = st.radio("Result", [c["entry_result"] for c in children], horizontal=True)
        child = next(c for c in children if c["entry_result"] == result)
        st.caption(f"Next: {child['node_id']} · {child['outcome_type']}")
        if st.button("Record the result and move on", type="primary"):
            cases.add_id_step(work, iso["isolate_id"], node["node_id"], node["test_id"],
                              result, child["node_id"], state.actor())
            cases.update_isolate(work, iso["isolate_id"], node_id=child["node_id"])
            st.rerun()
else:
    organism_id = node["outcome_ref"]
    o = engine.organism(ref, organism_id) if organism_id else None
    status = {"organism": "identified", "presumptive": "presumptive",
              "needs_confirmation": "needs_confirmation", "refer": "referred",
              "stop_safety": "stopped"}.get(outcome, "in_progress")

    if o:
        st.markdown(f'<div class="om-card"><h3 style="margin:0">{o["name_en"]}</h3>'
                    f'<div style="color:#55606E">{o["name_ar"] or ""} · {o["gram_reaction"]} '
                    f'{o["morphology"]} · {o["clinical_role"]}</div></div>',
                    unsafe_allow_html=True)
        risk = engine.high_risk(ref, organism_id)
        if risk:
            st.error(f"High risk organism. {risk['immediate_action_en']}")
            if risk["stop_bench_work"]:
                st.error("Bench work stops here. Do not open the plate further.")
            if risk["notification_en"]:
                st.warning(f"Notification: {risk['notification_en']}")
        plaus = engine.plausibility(ref, organism_id, spec["specimen_group"])
        if plaus:
            st.info(f"At this site it is a **{plaus['role']}** · report: "
                    f"{plaus['report_rule']} · AST: {plaus['ast_rule']}\n\n"
                    f"{plaus['rationale_en']}")
    if outcome == "needs_confirmation":
        confirm = engine.test(ref, node["confirm_test_id"]) if node["confirm_test_id"] else None
        st.warning("This is not reported until the confirmatory test is done"
                   + (f": **{confirm['name_en']}**" if confirm else "."))
    if outcome == "refer":
        st.warning("Identification beyond this point is not safe or not reliable in house. "
                   "The isolate is referred.")
    if node["report_comment_en"]:
        st.caption(f"Report comment: {node['report_comment_en']}")

    if st.button("Accept this identification", type="primary"):
        cases.update_isolate(work, iso["isolate_id"], organism_id=organism_id or "",
                             outcome_type=outcome, id_status=status,
                             id_comment=node["report_comment_en"] or "")
        cases.log(work, case["case_id"], "identification",
                  f"{iso['label']} = {organism_id or outcome}", node["node_id"], state.actor())
        if organism_id and status in ("identified", "presumptive"):
            cases.set_status(work, case["case_id"], "ast", state.actor())
        st.success("Recorded.")
        st.page_link("pages/4_AST.py", label="Go to AST", icon="💊")

    if steps:
        with st.expander("Go back one step"):
            last = steps[-1]
            st.caption(f"The last step recorded: {last['test_id'] or last['node_id']} read as "
                       f"{last['result'] or '-'}. The step is kept and marked withdrawn, "
                       f"because a test that was done on this isolate is part of its record.")
            why = st.text_input("Why is it being taken back",
                                placeholder="misread, wrong tube, wrong isolate")
            if st.button("Take this step back",
                         disabled=not (why.strip() and state.actor())):
                try:
                    cases.withdraw_id_step(work, case["case_id"], last["step_id"], why,
                                           state.actor())
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    # Taking a test back moves the isolate to the node that asked
                    # for it. If the identification had already been accepted, the
                    # organism and its status have to go back with it: they used
                    # to stay, so an isolate whose deciding test was withdrawn kept
                    # its name, went on to AST and was reported under it.
                    had_organism = bool(iso["organism_id"])
                    cases.update_isolate(work, iso["isolate_id"], node_id=last["node_id"],
                                         organism_id="", outcome_type="",
                                         id_status="in_progress", id_comment="")
                    if had_organism:
                        cases.log(work, case["case_id"], "identification",
                                  f"{iso['label']}: the accepted identification was reopened "
                                  f"because a step was withdrawn", last["node_id"],
                                  state.actor())
                        if case["status"] == "ast":
                            cases.set_status(work, case["case_id"], "identification",
                                             state.actor())
                    st.rerun()
            if not state.actor():
                st.caption("Put your name in the sidebar first: the signature is the record.")
    taken_back = cases.withdrawn_id_steps(work, iso["isolate_id"])
    if taken_back:
        st.caption("Taken back: " + "; ".join(
            f"{t['test_id'] or t['node_id']} read as {t['result'] or '-'} "
            f"({t['withdrawn_by']}: {t['withdrawn_why']})" for t in taken_back[-4:]))
