"""Phase 2 tests for the culture workflow layer.

Like the phase 1 tests these are structural and safety tests, not scientific
ones. They exist to make three kinds of mistake impossible:

  * offering a workflow on a specimen the specimen layer rules out,
  * incubating a medium in an atmosphere it cannot work in,
  * letting a quantitative threshold or an unapproved plan reach a patient
    report before the scientific officer has signed it off.

Run:  python3 -m pytest tests/ -q      (from the project root)
"""

import os
import sqlite3

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "db", "orange_micro.db")


@pytest.fixture(scope="module")
def conn():
    # The database is compiled from the CSV files, so a clone does not carry
    # one. Until the December review these tests skipped when it was missing:
    # 83 of them went quiet and the suite still reported success. Build it.
    if not os.path.exists(DB):
        import sys
        sys.path.insert(0, ROOT)
        from ui import db as _db
        _db.ensure_reference()
    assert os.path.exists(DB), "the reference database could not be built"
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    yield c
    c.close()


# ---------------------------------------------------------------------------
# Workflow safety: the specimen layer has the final word
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "flag,predicate,label",
    [
        ("anaerobic_suitable", "md.atmosphere = 'anaerobic'", "anaerobic medium"),
        ("afb_suitable", "md.media_class = 'mycobacterial'", "mycobacterial medium"),
        ("fungal_suitable", "md.media_class = 'fungal'", "fungal medium"),
    ],
)
def test_a_workflow_is_never_offered_on_a_specimen_that_rules_it_out(conn, flag, predicate, label):
    rows = conn.execute(
        f"""SELECT DISTINCT s.specimen_id, p.plan_id, md.media_id
            FROM specimen_master s
            JOIN culture_plan p
              ON (p.scope_type = 'group'    AND p.scope_value = s.specimen_group)
              OR (p.scope_type = 'specimen' AND p.scope_value = s.specimen_id)
            JOIN culture_plan_media m    ON m.plan_id = p.plan_id
            JOIN culture_media_master md ON md.media_id = m.media_id
            WHERE {predicate} AND s.{flag} = 0"""
    ).fetchall()
    assert rows == [], [f"{label} {r['media_id']} via {r['plan_id']} on {r['specimen_id']}" for r in rows]


def test_flag_scoped_plans_only_use_the_three_capability_flags(conn):
    rows = conn.execute(
        """SELECT plan_id, scope_value FROM culture_plan
           WHERE scope_type = 'flag'
             AND scope_value NOT IN ('anaerobic_suitable','afb_suitable','fungal_suitable')"""
    ).fetchall()
    assert rows == [], [dict(r) for r in rows]


def test_the_resolved_media_set_of_every_specimen_respects_its_own_flags(conn):
    """The view the workflow engine actually reads must be safe, not just the tables."""
    rows = conn.execute(
        """SELECT v.specimen_id, v.media_id, v.plan_id
           FROM v_specimen_culture_media v
           JOIN specimen_master s        ON s.specimen_id = v.specimen_id
           JOIN culture_media_master md  ON md.media_id = v.media_id
           WHERE (md.atmosphere = 'anaerobic'         AND s.anaerobic_suitable = 0)
              OR (md.media_class = 'mycobacterial'    AND s.afb_suitable = 0)
              OR (md.media_class = 'fungal'           AND s.fungal_suitable = 0)"""
    ).fetchall()
    assert rows == [], [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Media and incubation must agree
# ---------------------------------------------------------------------------

def test_every_medium_is_incubated_in_an_atmosphere_it_can_work_in(conn):
    rows = conn.execute(
        """SELECT m.plan_id, m.media_id, md.atmosphere AS media_atm,
                  ip.protocol_id, ip.atmosphere AS protocol_atm
           FROM culture_plan_media m
           JOIN culture_media_master md ON md.media_id = m.media_id
           JOIN incubation_protocol ip  ON ip.protocol_id = m.protocol_id
           WHERE md.atmosphere != 'any' AND md.atmosphere != ip.atmosphere"""
    ).fetchall()
    assert rows == [], [dict(r) for r in rows]


def test_anaerobic_plates_are_not_read_before_48_hours(conn):
    """Opening an anaerobic plate early is the commonest preventable anaerobic failure."""
    rows = conn.execute(
        """SELECT protocol_id, first_read_h FROM incubation_protocol
           WHERE atmosphere = 'anaerobic' AND first_read_h IS NOT NULL AND first_read_h < 48"""
    ).fetchall()
    # 72 h first read for the 14 day protocol is later, not earlier, so it passes.
    assert rows == [], [dict(r) for r in rows]


def test_no_incubation_protocol_invents_a_duration(conn):
    """A duration is either a real number or absent. It is never a guess dressed as data."""
    rows = conn.execute(
        """SELECT protocol_id FROM incubation_protocol
           WHERE (min_duration_h IS NOT NULL AND max_duration_h IS NOT NULL
                  AND min_duration_h > max_duration_h)
              OR (extended_max_h IS NOT NULL AND max_duration_h IS NOT NULL
                  AND extended_max_h < max_duration_h)
              OR trim(read_schedule) = ''"""
    ).fetchall()
    assert rows == [], [dict(r) for r in rows]


def test_every_selective_medium_declares_what_it_inhibits(conn):
    """A selective medium whose blind spot is not recorded cannot be interpreted."""
    rows = conn.execute(
        """SELECT media_id FROM culture_media_master
           WHERE media_class IN ('selective','selective_differential','chromogenic')
             AND trim(inhibits) = ''"""
    ).fetchall()
    assert rows == [], [r["media_id"] for r in rows]


def test_every_selective_medium_declares_an_inhibition_control(conn):
    """CLSI media QC needs a strain that must grow and one that must be inhibited."""
    rows = conn.execute(
        """SELECT media_id FROM culture_media_master
           WHERE media_class IN ('selective','selective_differential')
             AND (trim(qc_organism_growth) = '' OR trim(qc_organism_inhibited) = '')"""
    ).fetchall()
    assert rows == [], [r["media_id"] for r in rows]


def test_no_medium_asserts_a_shelf_life_the_manufacturer_has_not_confirmed(conn):
    """Shelf life is product specific. Storing a generic number would be a silent decision."""
    rows = conn.execute(
        "SELECT media_id FROM culture_media_master WHERE trim(shelf_life) != ''"
    ).fetchall()
    assert rows == [], [r["media_id"] for r in rows]


# ---------------------------------------------------------------------------
# Plans
# ---------------------------------------------------------------------------

def test_every_plan_ready_for_use_sets_up_at_least_one_mandatory_medium(conn):
    """A plan whose action is suppress or process_only changes handling or reporting
    rather than media, so it is the only kind allowed to name none."""
    rows = conn.execute(
        """SELECT p.plan_id FROM culture_plan p
           WHERE p.needs_decision = 0
             AND p.plan_action NOT IN ('suppress','process_only')
             AND NOT EXISTS (SELECT 1 FROM culture_plan_media m
                             WHERE m.plan_id = p.plan_id AND m.mandatory = 1)"""
    ).fetchall()
    assert rows == [], [r["plan_id"] for r in rows]


def test_a_plan_with_no_media_is_either_an_open_question_or_changes_no_media(conn):
    """An empty plan is allowed only as an explicit unanswered question, or when its
    action is to change processing or reporting rather than media."""
    rows = conn.execute(
        """SELECT p.plan_id FROM culture_plan p
           WHERE NOT EXISTS (SELECT 1 FROM culture_plan_media m WHERE m.plan_id = p.plan_id)
             AND p.needs_decision = 0
             AND p.plan_action NOT IN ('suppress','process_only')"""
    ).fetchall()
    assert rows == [], [r["plan_id"] for r in rows]


def test_plan_scopes_point_at_something_real(conn):
    groups = {r[0] for r in conn.execute("SELECT DISTINCT specimen_group FROM specimen_master")}
    specimens = {r[0] for r in conn.execute("SELECT specimen_id FROM specimen_master")}
    methods = {r[0] for r in conn.execute("SELECT method_id FROM collection_methods")}
    factors = {r[0] for r in conn.execute("SELECT factor_id FROM patient_factor")}
    flags = {"anaerobic_suitable", "afb_suitable", "fungal_suitable"}
    bad = []
    for r in conn.execute(
        "SELECT plan_id, scope_type, scope_value, method_scope, factor_scope FROM culture_plan"
    ):
        target = {"group": groups, "specimen": specimens, "flag": flags}[r["scope_type"]]
        if r["scope_value"] not in target:
            bad.append((r["plan_id"], "scope_value", r["scope_value"]))
        if r["method_scope"] != "*" and r["method_scope"] not in methods:
            bad.append((r["plan_id"], "method_scope", r["method_scope"]))
        if r["factor_scope"] != "*" and r["factor_scope"] not in factors:
            bad.append((r["plan_id"], "factor_scope", r["factor_scope"]))
    assert bad == []


def test_a_specimen_scoped_plan_does_not_assume_a_method_the_specimen_layer_denies(conn):
    rows = conn.execute(
        """SELECT p.plan_id, p.scope_value, p.method_scope FROM culture_plan p
           WHERE p.scope_type = 'specimen' AND p.method_scope != '*'
             AND NOT EXISTS (SELECT 1 FROM specimen_collection_method m
                             WHERE m.specimen_id = p.scope_value
                               AND m.method_id = p.method_scope)"""
    ).fetchall()
    assert rows == [], [dict(r) for r in rows]


def test_a_plan_does_not_build_on_a_method_the_specimen_layer_calls_unacceptable(conn):
    rows = conn.execute(
        """SELECT p.plan_id, m.specimen_id, m.method_id, m.acceptability
           FROM culture_plan p
           JOIN specimen_collection_method m
             ON m.specimen_id = p.scope_value AND m.method_id = p.method_scope
           WHERE p.scope_type = 'specimen' AND p.method_scope != '*'
             AND m.acceptability = 'unacceptable'"""
    ).fetchall()
    assert rows == [], [dict(r) for r in rows]


def test_no_specimen_is_left_without_either_a_medium_or_a_declared_open_question(conn):
    """A specimen may have no media yet, but only because a plan says out loud that
    the question is unanswered. Silence is what this test forbids."""
    rows = conn.execute(
        """SELECT s.specimen_id FROM specimen_master s
           WHERE NOT EXISTS (SELECT 1 FROM v_specimen_culture_media v
                             WHERE v.specimen_id = s.specimen_id)
             AND NOT EXISTS (SELECT 1 FROM culture_plan p
                             WHERE p.needs_decision = 1
                               AND ((p.scope_type = 'group'    AND p.scope_value = s.specimen_group)
                                 OR (p.scope_type = 'specimen' AND p.scope_value = s.specimen_id)))"""
    ).fetchall()
    assert rows == [], [r["specimen_id"] for r in rows]


def test_quantitative_plans_say_how_the_count_is_produced(conn):
    rows = conn.execute(
        """SELECT plan_id FROM culture_plan
           WHERE workflow = 'quantitative' AND trim(processing_en) = ''"""
    ).fetchall()
    assert rows == [], [r["plan_id"] for r in rows]


# ---------------------------------------------------------------------------
# Growth interpretation: no silent thresholds
# ---------------------------------------------------------------------------

def test_no_threshold_is_stored_while_it_is_still_undecided(conn):
    rows = conn.execute(
        """SELECT rule_id FROM growth_interpretation_rule
           WHERE trim(threshold_value) != ''
             AND (needs_decision = 1 OR significance = 'undecided'
                  OR source_ref = 'NEEDS-DECISION')"""
    ).fetchall()
    assert rows == [], [r["rule_id"] for r in rows]


def test_every_stored_threshold_carries_a_unit_a_source_and_a_signature(conn):
    """The thresholds were approved on 2026-12-17. A number without the unit it was
    measured in, without the guideline family behind it, or without the signature of
    whoever approved it is worse than no number at all."""
    rows = conn.execute(
        """SELECT rule_id FROM growth_interpretation_rule
           WHERE trim(threshold_value) != ''
             AND (trim(threshold_unit) = '' OR trim(reviewed_by) = ''
                  OR trim(rule_version) = '' OR source_ref = 'NEEDS-DECISION')"""
    ).fetchall()
    assert rows == [], [r["rule_id"] for r in rows]


def test_a_threshold_is_a_plain_number(conn):
    """A count is stored as digits only. A range or a word would make the comparison
    the engine performs ambiguous."""
    rows = conn.execute(
        "SELECT rule_id, threshold_value FROM growth_interpretation_rule WHERE trim(threshold_value) != ''"
    ).fetchall()
    bad = [dict(r) for r in rows if not r["threshold_value"].strip().isdigit()]
    assert bad == []


def test_every_quantitative_rule_either_holds_a_threshold_or_says_why_not(conn):
    rows = conn.execute(
        """SELECT rule_id FROM growth_interpretation_rule
           WHERE rule_type = 'quantitative' AND trim(threshold_value) = ''
             AND significance = 'undecided'"""
    ).fetchall()
    assert rows == [], [r["rule_id"] for r in rows]


def test_an_undecided_rule_never_releases_susceptibility_testing(conn):
    rows = conn.execute(
        """SELECT rule_id FROM growth_interpretation_rule
           WHERE significance = 'undecided' AND ast_allowed = 'yes'"""
    ).fetchall()
    assert rows == [], [r["rule_id"] for r in rows]


def test_an_undecided_rule_states_the_choices_it_is_waiting_on(conn):
    rows = conn.execute(
        """SELECT rule_id FROM growth_interpretation_rule
           WHERE significance = 'undecided' AND trim(decision_options_en) = ''"""
    ).fetchall()
    assert rows == [], [r["rule_id"] for r in rows]


def test_every_growth_rule_carries_an_interpretation_in_both_languages(conn):
    rows = conn.execute(
        """SELECT rule_id FROM growth_interpretation_rule
           WHERE trim(interpretation_en) = '' OR trim(interpretation_ar) = ''
              OR trim(action_en) = ''"""
    ).fetchall()
    assert rows == [], [r["rule_id"] for r in rows]


def test_a_contaminant_or_insignificant_result_never_releases_susceptibility_testing(conn):
    rows = conn.execute(
        """SELECT rule_id FROM growth_interpretation_rule
           WHERE significance IN ('contaminant','not_significant') AND ast_allowed != 'no'"""
    ).fetchall()
    assert rows == [], [r["rule_id"] for r in rows]


def test_every_specimen_flagged_for_a_threshold_in_phase_one_now_has_a_rule(conn):
    """Phase 1 flagged these specimens because their threshold belonged to this table.
    Each one must now be represented by a growth rule, even if the number is still open."""
    expected = ["SPC-036", "SPC-038", "SPC-039", "SPC-041", "SPC-019", "SPC-120"]
    missing = [
        s for s in expected
        if not conn.execute(
            """SELECT 1 FROM growth_interpretation_rule
               WHERE scope_type = 'specimen' AND scope_value = ?""", (s,)
        ).fetchone()
    ]
    assert missing == []


# ---------------------------------------------------------------------------
# Patient factors
# ---------------------------------------------------------------------------

def test_patient_factors_are_not_duplicated_in_the_specimen_definition(conn):
    """Age, pregnancy and immune status belong to the patient, not to the specimen."""
    cols = {r[1] for r in conn.execute("PRAGMA table_info(specimen_master)")}
    assert cols.isdisjoint({"age", "age_band", "pregnancy", "immune_status", "patient_factor"})


def test_every_patient_factor_says_how_it_is_decided_and_what_it_changes(conn):
    rows = conn.execute(
        """SELECT factor_id FROM patient_factor
           WHERE trim(definition_en) = '' OR trim(culture_effect_en) = ''"""
    ).fetchall()
    assert rows == [], [r["factor_id"] for r in rows]


def test_mutually_exclusive_factor_groups_are_declared_where_they_exist(conn):
    """Only one age band and one pregnancy state can apply to a patient at a time."""
    for ftype, group in (("age_band", "age"), ("pregnancy", "pregnancy")):
        rows = conn.execute(
            "SELECT factor_id FROM patient_factor WHERE factor_type = ? AND mutually_exclusive_group != ?",
            (ftype, group),
        ).fetchall()
        assert rows == [], [r["factor_id"] for r in rows]


# ---------------------------------------------------------------------------
# Governance
# ---------------------------------------------------------------------------

def test_an_approved_row_carries_a_signature_and_a_version(conn):
    """Approval happened on 2026-12-17. From then on the invariant is not that
    nothing is approved, but that nothing is approved anonymously."""
    for table, key in (
        ("culture_media_master", "media_id"),
        ("incubation_protocol", "protocol_id"),
        ("patient_factor", "factor_id"),
        ("culture_plan", "plan_id"),
        ("growth_interpretation_rule", "rule_id"),
    ):
        rows = conn.execute(
            f"""SELECT {key} FROM {table}
                WHERE trim(review_date) != ''
                  AND (trim(reviewed_by) = '' OR trim(rule_version) = '')"""
        ).fetchall()
        assert rows == [], f"{table}: {[r[0] for r in rows]}"


def test_no_row_is_approved_while_it_is_still_flagged_as_an_open_question(conn):
    for table, key in (
        ("culture_media_master", "media_id"),
        ("incubation_protocol", "protocol_id"),
        ("patient_factor", "factor_id"),
        ("culture_plan", "plan_id"),
        ("growth_interpretation_rule", "rule_id"),
    ):
        rows = conn.execute(
            f"SELECT {key} FROM {table} WHERE trim(review_date) != '' AND needs_decision = 1"
        ).fetchall()
        assert rows == [], f"{table}: {[r[0] for r in rows]}"


def test_the_approval_is_recorded_in_the_audit_trail(conn):
    """A scientific row that changed state must leave a trace. The approval of
    2026-12-17 is in rule_audit as data, not only in the git history."""
    approvals = conn.execute(
        "SELECT count(*) FROM rule_audit WHERE change_type = 'approve'"
    ).fetchone()[0]
    assert approvals > 0
    unsigned = conn.execute(
        "SELECT count(*) FROM rule_audit WHERE trim(changed_by) = '' OR trim(changed_at) = ''"
    ).fetchone()[0]
    assert unsigned == 0


def test_every_row_flagged_needs_decision_is_visible_in_the_pending_view(conn):
    for table, key in (
        ("culture_media_master", "media_id"),
        ("incubation_protocol", "protocol_id"),
        ("patient_factor", "factor_id"),
        ("culture_plan", "plan_id"),
        ("growth_interpretation_rule", "rule_id"),
    ):
        flagged = conn.execute(
            f"SELECT count(*) FROM {table} WHERE needs_decision = 1"
        ).fetchone()[0]
        in_view = conn.execute(
            "SELECT count(*) FROM v_pending_culture_review WHERE table_name = ? AND needs_decision = 1",
            (table,),
        ).fetchone()[0]
        assert flagged == in_view, table


def test_every_row_that_still_depends_on_an_unanswered_question_is_flagged(conn):
    """Every workflow is now performed in house, so LAB-CAPABILITY rows were moved to
    LAB-SOP on approval. A row left on LAB-CAPABILITY or NEEDS-DECISION is by
    definition still unsettled and must still be flagged."""
    for table, key in (
        ("culture_media_master", "media_id"),
        ("incubation_protocol", "protocol_id"),
        ("patient_factor", "factor_id"),
        ("culture_plan", "plan_id"),
        ("growth_interpretation_rule", "rule_id"),
    ):
        rows = conn.execute(
            f"""SELECT {key} FROM {table}
                WHERE source_ref IN ('LAB-CAPABILITY','NEEDS-DECISION') AND needs_decision = 0"""
        ).fetchall()
        assert rows == [], f"{table}: {[r[0] for r in rows]}"


def test_no_guideline_edition_was_added_by_phase_two_either(conn):
    rows = conn.execute(
        """SELECT source_ref FROM guideline_source
           WHERE trim(edition) != '' AND edition_verified = 0"""
    ).fetchall()
    assert rows == [], [r["source_ref"] for r in rows]


def test_the_mycobacterial_workflow_is_performed_in_house_and_is_complete(conn):
    """Orange Lab performs mycobacterial culture in house. A liquid culture alone
    loses colony morphology and mixed cultures, and a solid slope alone is slower
    than the clinical question allows, so the plan must carry both."""
    plan = conn.execute(
        """SELECT plan_id, needs_decision FROM culture_plan
           WHERE scope_type = 'flag' AND scope_value = 'afb_suitable'"""
    ).fetchone()
    assert plan is not None and plan["needs_decision"] == 0
    forms = {
        r["physical_form"] for r in conn.execute(
            """SELECT md.physical_form FROM culture_plan_media m
               JOIN culture_media_master md ON md.media_id = m.media_id
               WHERE m.plan_id = ?""", (plan["plan_id"],))
    }
    assert {"slope", "bottle"} <= forms, forms
