"""The knowledge base itself, for when the bench wants to look something up
rather than work a case: specimens, media, organisms, agents and breakpoints."""

from __future__ import annotations

import streamlit as st

from ui import db, state, theme

theme.page("Reference", "📚")
ref = state.reference_connection()
state.actor_box()
theme.header("Reference", "The approved tables behind every screen in this program")

tab = st.selectbox("Table", [
    "Specimens", "Culture media", "Culture plans", "Organisms", "Identification tests",
    "Antimicrobials", "Breakpoints", "Intrinsic resistance", "Reporting rules",
    "Therapeutic appropriateness", "Guideline sources", "Audit trail",
])

QUERIES = {
    "Specimens": "SELECT specimen_code, name_en, name_ar, specimen_group, site_sterility, "
                 "container, min_volume, stat_priority FROM specimen_master ORDER BY name_en",
    "Culture media": "SELECT media_code, name_en, name_ar, media_class, selects_for, "
                     "atmosphere, lab_available FROM culture_media_master ORDER BY name_en",
    "Culture plans": "SELECT plan_id, scope_type, scope_value, workflow, plan_action, "
                     "indication_en FROM culture_plan ORDER BY plan_id",
    "Organisms": "SELECT organism_code, name_en, name_ar, gram_reaction, morphology, "
                 "clinical_role, biosafety_level, notifiable FROM organism_master ORDER BY name_en",
    "Identification tests": "SELECT test_code, name_en, name_ar, test_class, result_values, "
                            "read_after FROM identification_test ORDER BY name_en",
    "Antimicrobials": "SELECT agent_code, name_en, name_ar, drug_class, route, urinary_only, "
                      "tested_in_house FROM antimicrobial_master ORDER BY name_en",
    "Breakpoints": "SELECT b.breakpoint_id, b.group_id, b.organism_id, a.name_en AS agent, "
                   "b.method, b.mic_s_max, b.mic_r_min, b.zone_s_min, b.zone_r_max, "
                   "b.i_meaning, b.table_ref, b.reviewed_by FROM breakpoint b "
                   "LEFT JOIN antimicrobial_master a USING (agent_id) ORDER BY b.breakpoint_id",
    "Intrinsic resistance": "SELECT ir_id, organism_scope_type, organism_scope_value, "
                            "agent_scope_type, agent_scope_value, action, mechanism_en "
                            "FROM intrinsic_resistance ORDER BY ir_id",
    "Reporting rules": "SELECT ast_rule_id, scope_type, scope_value, condition_en, action, "
                       "action_target, rationale_en FROM ast_reporting_rule ORDER BY ast_rule_id",
    "Therapeutic appropriateness": "SELECT ta_id, agent_id, site_scope_value, factor_id, "
                                   "verdict, rationale_en FROM therapeutic_appropriateness "
                                   "ORDER BY ta_id",
    "Guideline sources": "SELECT * FROM guideline_source ORDER BY source_ref",
    "Audit trail": "SELECT * FROM rule_audit ORDER BY rowid DESC LIMIT 2000",
}

rows = db.rows(ref, QUERIES[tab])
term = st.text_input("Search", placeholder="type to filter")
if term:
    t = term.lower()
    rows = [r for r in rows if any(t in str(v).lower() for v in r.values())]
st.caption(f"{len(rows)} rows")
st.dataframe(rows, use_container_width=True, hide_index=True)
