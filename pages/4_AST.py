"""Susceptibility: the panel, the measured value read against the breakpoint, and
every rule that bears on the agent applied rather than displayed.

Three things changed here after the review. The organism's role at the site and
any rule that forbids a susceptibility report now stop the work instead of
sitting in an expander. Intrinsic resistance decides whether a value may be
entered at all. And the panel's report mode decides what reaches the report, so
cascade, selective and on-request agents are held until someone releases them by
name.

None of it is a dead end. Every rule can be passed by the microbiologist saying
so in writing, with their name on it: the rule is shown in full, and carrying on
is a signature, not a click."""

from __future__ import annotations

import streamlit as st

from ui import cases, db, engine, rules, state, theme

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


def acknowledge(scope: str, decision, key: str) -> bool:
    """Show a rule in full and let the microbiologist carry on by signing for it."""
    if rules.lifted(work, case["case_id"], decision.rule_ref):
        signed = rules.overrides(work, case["case_id"])[decision.rule_ref]
        st.caption(f"Carried on by {signed['authorised_by']}: {signed['reason_en']}")
        return True
    st.error(f"**{decision.reason}**\n\nRule {decision.rule_ref}")
    agree = st.checkbox("I have read this rule and I am continuing anyway, on my own "
                        "responsibility", key=f"ack-{key}")
    why = st.text_input("Why", key=f"why-{key}",
                        placeholder="your reason, recorded against " + decision.rule_ref)
    if st.button("Continue and sign for it", key=f"btn-{key}",
                 disabled=not (agree and why.strip() and state.actor())):
        rules.override(work, case["case_id"], scope, decision.rule_ref, why, state.actor())
        st.rerun()
    if not state.actor():
        st.caption("Put your name in the sidebar first: the signature is the record.")
    return False


if iso["id_status"] == "needs_confirmation":
    st.warning("This identification is not confirmed. Susceptibility may be set up, but "
               "neither the organism nor its results are reported until it is.")

panel = engine.panel_for(ref, organism["organism_id"], spec["specimen_group"])
if not panel:
    st.error("No panel covers this organism at this site. Nothing is tested blind.")
    st.stop()
group_id = panel[0]["group_id"]

# ---- may this isolate be tested at all ------------------------------------
# Asked once the AST group is known, because a reporting rule that forbids a
# susceptibility report can be written against the group and not only against
# the organism.
isolate_decision = rules.ast_for_isolate(ref, organism["organism_id"],
                                         spec["specimen_group"], group_id)
if isolate_decision.blocked:
    st.markdown("#### This organism, from this site")
    if not acknowledge("ast_for_isolate", isolate_decision, "isolate"):
        st.stop()
elif isolate_decision.state == rules.CONDITIONAL:
    st.warning(f"{isolate_decision.reason}  \n*{isolate_decision.rule_ref}*")

saved = {r["agent_id"]: r for r in cases.ast_results(work, iso["isolate_id"])}
released = rules.released_agents(work, iso["isolate_id"])

# Widgets lose their state when the page is left, and this page saves whatever it
# renders. The method and the lot used to come back as the first method and an
# empty lot, so opening the page again re-read every saved value against the
# wrong method and wrote the result over the one that had been recorded. They
# start from what was last saved.
measured = [r for r in saved.values() if r["raw_value"]]
prior = measured[0] if measured else None

methods = engine.ast_methods(ref, group_id)
mcol1, mcol2 = st.columns([2, 3])
method_ix = next((i for i, m in enumerate(methods)
                  if prior and m["method"] == prior["method"]), 0)
method_row = mcol1.selectbox("Method", methods, index=method_ix,
                             format_func=lambda m: f"{m['method']} ({m['medium_en']})")
method = method_row["method"] if method_row else "disk_diffusion"
lot = mcol1.text_input("Disc or panel lot number",
                       value=prior["lot_number"] if prior else "",
                       placeholder="the control that covers these results is matched to it")
if method_row:
    mcol2.caption(f"{method_row['inoculum_en']} · {method_row['atmosphere']} · "
                  f"{method_row['incubation_h']} h at {method_row['temperature_c']} °C · "
                  f"QC: {method_row['qc_strain_en']}")
    if method_row["available_in_house"] != "yes":
        mcol2.warning(f"The laboratory has not recorded that it can run "
                      f"{method_row['method']} (availability: "
                      f"{method_row['available_in_house']}). Scientific possibility is not "
                      f"laboratory capability.")
    cover = rules.qc_cover(ref, work, "ast_method", method_row["method_id"], lot)
    if cover.state == rules.BLOCK:
        mcol2.error(f"QC: {cover.reason}")

factors = cases.factors(work, case["case_id"])
if factors:
    names = db.rows(ref, "SELECT name_en FROM patient_factor WHERE factor_id IN (%s)"
                    % ",".join("?" * len(factors)), factors)
    st.info("Patient factors on this case: " + ", ".join(n["name_en"] for n in names) +
            ". Agents these factors bear on are marked on the panel below. The mark is a "
            "note about the patient; it never changes the laboratory's answer about the "
            "organism.")

st.markdown("#### Panel")
for agent in panel:
    aid = agent["agent_id"]
    kid = f'{agent["panel_id"]}-{aid}'   # unique per panel row, so no two widgets share a key
    policy = rules.agent_policy(ref, organism["organism_id"], aid, agent, method_row)
    report = rules.report_policy(ref, agent)
    flags = rules.patient_flags(ref, aid, spec["specimen_group"], factors)
    worst = rules.worst_flag(flags)
    bps = engine.breakpoints_for(ref, organism["organism_id"], aid, method,
                                 spec["specimen_group"])

    signed_off = rules.lifted(work, case["case_id"], policy.rule_ref)
    with st.container():
        c1, c2, c3, c4 = st.columns([3, 2, 2, 3])
        title = f"**{agent['agent_name_en']}**"
        if worst:
            title = f"{worst['icon']} {title}"
        c1.markdown(f"{title}  \n<span style='color:#55606E'>{agent['tier']} · "
                    f"{agent['report_mode']}</span>", unsafe_allow_html=True)

        if policy.blocked and not signed_off:
            c2.caption("not offered")
            c3.markdown(theme.category_badge("do not test"), unsafe_allow_html=True)
            with c4.expander("why, and how to continue anyway"):
                st.error(f"{policy.reason}\n\nRule {policy.rule_ref}")
                agree = st.checkbox("Test it anyway, on my responsibility", key=f"a-{kid}")
                why = st.text_input("Why", key=f"w-{kid}")
                if st.button("Sign and open this agent", key=f"b-{kid}",
                             disabled=not (agree and why.strip() and state.actor())):
                    rules.override(work, case["case_id"], f"agent:{aid}", policy.rule_ref,
                                   why, state.actor())
                    st.rerun()
            continue

        if policy.auto == "R":
            c2.caption("not measured")
            c3.markdown(theme.category_badge("R"), unsafe_allow_html=True)
            c4.caption(policy.reason)
            cases.save_ast(work, case["case_id"], iso["isolate_id"], agent["panel_id"], aid,
                           method, "", "R", "", state.actor(),
                           0 if report.state == rules.BLOCK else 1,
                           policy.reason, lot)
            continue

        value = c2.text_input("Value", key=f"v-{kid}",
                              value=saved.get(aid, {}).get("raw_value", ""),
                              placeholder="mm" if method == "disk_diffusion" else "mg/L",
                              label_visibility="collapsed")

        # Where the agent carries more than one reading for this organism and
        # method, such as cefuroxime oral against cefuroxime parenteral, the
        # bench says which one the report is for. Nothing is read until it does.
        choices = engine.distinct_breakpoints(bps)
        if len(choices) > 1:
            # Two readings can carry the same note; keyed on the note alone the
            # second one overwrote the first and the bench was offered one choice
            # out of two without being told.
            labels = {}
            for c in choices:
                label = c["applies_to_note"] or c["breakpoint_id"]
                if label in labels:
                    label = f"{label} ({c['breakpoint_id']})"
                labels[label] = c
            # Back to the breakpoint that was saved, not to "(choose)": leaving
            # the page resets the box, and "(choose)" saved the reading as
            # undetermined over the one that had been placed.
            saved_bp = saved.get(aid, {}).get("breakpoint_id", "")
            bp_ix = next((i for i, c in enumerate(labels.values(), start=1)
                          if saved_bp and c["breakpoint_id"] == saved_bp), 0)
            chosen = c2.selectbox(
                "Which breakpoint", ["(choose)"] + list(labels), index=bp_ix,
                key=f"bp-{kid}",
                help="This agent is published more than once for this organism and "
                     "method. The categories differ, so the reading cannot be placed "
                     "until the right one is named.")
            bps = [labels[chosen]] if chosen in labels else []
            unnamed = ", ".join(labels) if not bps else ""
            # What the value typed would come out as on each of them. The bench
            # was asked to pick a route with nothing to pick on, and the other
            # route's category never reached the report at all, so a clinician
            # reading "Cefuroxime S" could not tell that the parenteral
            # breakpoint made the same MIC intermediate.
            if value.strip():
                by_route = {lab: engine.interpret(c, value)["category"] or "undetermined"
                            for lab, c in labels.items()}
            else:
                by_route = {}
        else:
            unnamed = ""
            by_route = {}

        if unnamed:
            spread = ("; ".join(f"{lab}: {cat}" for lab, cat in by_route.items())
                      if by_route else unnamed)
            result = {"category": "undetermined",
                      "why": f"this agent is published {len(choices)} ways for this "
                             f"organism and method ({spread}); the reading cannot be "
                             f"placed until the one this report is for is named"}
            bp_id = ""
        elif not bps:
            elsewhere = engine.breakpoint_sites(ref, organism["organism_id"], aid, method)
            if elsewhere:
                why = (f"a breakpoint is published for {', '.join(sorted(elsewhere))} only, "
                       f"and this specimen is {spec['specimen_group']}, so the reading "
                       f"cannot be interpreted")
            else:
                why = f"no breakpoint for this agent with {method}"
            result = {"category": "undetermined", "why": why}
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
        # The route that was not chosen goes on the report beside the one that
        # was, because the same reading means different things on the two and
        # the clinician is the one choosing the route.
        for lab, cat in by_route.items():
            if bps and labels.get(lab, {}).get("breakpoint_id") == bps[0]["breakpoint_id"]:
                continue
            notes.append(f"By the {lab} breakpoint this reading is {cat}.")
        if policy.state == rules.CONDITIONAL:
            notes.append(policy.reason)
        if signed_off:
            notes.append(f"Tested against {policy.rule_ref} by explicit acknowledgement.")
        for f in flags:
            notes.append(f"{f['icon']} {f['factor_name_en']}: {f['verdict'].replace('_', ' ')} "
                         f"— {f['rationale_en']}")
        if report.state != rules.ALLOW:
            notes.append(report.reason)
        if agent["report_comment_en"]:
            notes.append(agent["report_comment_en"])

        on_report = report.state == rules.ALLOW or aid in released
        with c4.expander(("on the report" if on_report else "held back") +
                         (f" · {len(notes)} notes" if notes else "")):
            for n in notes:
                st.caption(n)
            if report.state == rules.CONDITIONAL and aid not in released:
                st.caption("This agent does not reach the report until it is released, with "
                           "a reason.")
                why = st.text_input("Reason for releasing it", key=f"rel-{kid}")
                if st.button("Release it to the report", key=f"relb-{kid}",
                             disabled=not (why.strip() and state.actor())):
                    rules.release_agent(work, case["case_id"], iso["isolate_id"], aid, why,
                                        state.actor())
                    st.rerun()
            elif aid in released:
                st.caption(f"Released by {released[aid]['released_by']}: "
                           f"{released[aid]['reason_en']}")
            elif report.state == rules.BLOCK:
                st.caption("Recorded for the laboratory and never printed.")

        if not value.strip() and aid in saved:
            # The value was cleared. Nothing used to be written for an empty
            # value, so the earlier reading went on standing and printing on the
            # report while the box on screen was empty.
            if cases.retract_ast(work, case["case_id"], iso["isolate_id"], aid,
                                 state.actor()):
                st.caption("The earlier reading was taken back because the value was "
                           "cleared; it stays in the history.")
        if value.strip() and result["category"]:
            # save_ast supersedes rather than replaces, and returns early when
            # nothing changed, so this does not rewrite the row on every rerun.
            cases.save_ast(work, case["case_id"], iso["isolate_id"], agent["panel_id"], aid,
                           method, value, result["category"], bp_id, state.actor(),
                           1 if on_report else 0, "; ".join(notes), lot)
        earlier = [h for h in cases.ast_history(work, iso["isolate_id"], aid)
                   if h["superseded_at"]]
        if earlier:
            st.caption("Earlier readings: " + "; ".join(
                f"{h['raw_value']} {h['category']} "
                f"(replaced by {h['superseded_by'] or 'nobody named'} "
                f"{h['superseded_at'][:16].replace('T', ' ')})" for h in earlier[:3]))

st.divider()
st.markdown("#### Phenotypes looked for on this isolate")
st.caption("A rule that depends on a phenotype is in force only once the confirmation is "
           "recorded here. A positive screen on its own holds the result; it does not "
           "change it.")
recorded = {r["phenotype_id"]: r for r in cases.phenotypes(work, iso["isolate_id"])}
SCREENS = ["not_done", "positive", "negative", "equivocal"]
CONFIRMS = ["not_done", "pending", "confirmed", "excluded"]
for pheno in db.rows(ref, "SELECT * FROM resistance_phenotype WHERE group_id = ?", (group_id,)):
    have = recorded.get(pheno["phenotype_id"], {})
    with st.expander(f"{pheno['name_en']}"
                     + (f" — screen {have['screen']}, confirmation {have['confirmation']}"
                        if have else "")):
        st.caption(f"Screen: {pheno['screening_test_en']}")
        st.caption(f"Confirm: {pheno['confirmation_test_en']}")
        st.caption(f"On the report: {pheno['reporting_consequence_en']}")
        if pheno["detectable_in_house"] != "yes":
            st.caption(f"The laboratory has not recorded that it can detect this in house "
                       f"({pheno['detectable_in_house']}).")
        pc1, pc2 = st.columns(2)
        screen = pc1.selectbox("Screen", SCREENS, key=f"scr-{pheno['phenotype_id']}",
                               index=SCREENS.index(have.get("screen", "not_done")))
        confirm = pc2.selectbox("Confirmation", CONFIRMS, key=f"cnf-{pheno['phenotype_id']}",
                                index=CONFIRMS.index(have.get("confirmation", "not_done")))
        pnote = st.text_input("What was seen", value=have.get("note_en", ""),
                              key=f"pn-{pheno['phenotype_id']}")
        if st.button("Record this phenotype", key=f"pb-{pheno['phenotype_id']}",
                     disabled=not state.actor()):
            cases.record_phenotype(work, case["case_id"], iso["isolate_id"],
                                   pheno["phenotype_id"], screen, confirm, pnote,
                                   state.actor())
            st.rerun()
        if not state.actor():
            st.caption("Put your name in the sidebar first: the signature is the record.")

st.markdown("#### Reporting rules in force on this isolate")
st.caption("In force means the rule's scope matches this isolate. What each one does to the "
           "result is stated, and a rule the engine does not carry out says so.")
in_force = {item["rule"]["ast_rule_id"]: item for item in
            rules.reporting_actions(ref, work, iso["isolate_id"], organism["organism_id"],
                                    group_id, spec["specimen_group"])}
for r in engine.reporting_rules(ref, organism["organism_id"], group_id,
                                spec["specimen_group"]):
    item = in_force.get(r["ast_rule_id"])
    if item:
        does = rules.ENFORCED_ACTIONS.get(r["action"]) or \
            rules.UNENFORCED_ACTIONS.get(r["action"], "")
        where = "in force now" if r["action"] in rules.ENFORCED_ACTIONS else "not carried out here"
        agents = ", ".join(sorted(item["agents"])) if item["agents"] else "the whole isolate"
        tail = f"{where} — {does} ({agents})"
    elif r["scope_type"] == "phenotype":
        tail = "waits on the phenotype being confirmed above"
    elif r["scope_type"] == "all":
        tail = ("states a condition the engine checks elsewhere "
                "(intrinsic resistance, growth, breakpoint, approval)")
    else:
        tail = "listed for the laboratory; its scope does not match this isolate"
    st.markdown(f'<div class="om-card"><b>{r["ast_rule_id"]}</b> · {r["condition_en"]}<br>'
                f'<span style="color:#55606E">{r["action"]} {r["action_target"]} — '
                f'{tail}</span></div>', unsafe_allow_html=True)

if st.button("Susceptibility finished, go to the release gate", type="primary"):
    cases.set_status(work, case["case_id"], "ast", state.actor())
    st.page_link("pages/7_Release.py", label="Open the release gate", icon="🚦")
