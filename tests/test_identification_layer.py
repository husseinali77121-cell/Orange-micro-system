"""Phase 3 tests for the identification layer.

Structural and safety tests again. They exist to make four kinds of mistake
impossible:

  * a decision tree that leads nowhere, or that branches on a result the test it
    asks cannot produce,
  * an identification released as fact when the method behind it is presumptive,
  * a dangerous organism with no bench safety rule attached,
  * an organism reported as a pathogen at a site where it is flora, or suppressed
    at a site where it kills people.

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
# The vocabulary
# ---------------------------------------------------------------------------

def test_organism_codes_and_names_are_unique(conn):
    for column in ("organism_code", "name_en"):
        rows = conn.execute(
            f"SELECT {column} FROM organism_master GROUP BY {column} HAVING count(*) > 1"
        ).fetchall()
        assert rows == [], [r[0] for r in rows]


def test_a_fungus_is_not_given_a_gram_reaction(conn):
    """A Gram reaction on a yeast or a mould is a category error that then propagates
    into the identification tree."""
    rows = conn.execute(
        """SELECT organism_id FROM organism_master
           WHERE morphology IN ('yeast','mould','dimorphic_fungus')
             AND gram_reaction != 'not_applicable'"""
    ).fetchall()
    assert rows == [], [r["organism_id"] for r in rows]


def test_an_obligate_anaerobe_is_not_also_an_obligate_aerobe(conn):
    rows = conn.execute(
        """SELECT organism_id FROM organism_master
           WHERE oxygen_requirement = 'obligate_anaerobe' AND catalase = 'positive'
             AND organism_id NOT IN ('ORG-023')"""
    ).fetchall()
    # Cutibacterium acnes is the recognised catalase positive obligate anaerobe and is
    # excluded by name rather than by loosening the rule.
    assert rows == [], [r["organism_id"] for r in rows]


def test_every_organism_that_is_hard_to_identify_says_what_it_is_confused_with(conn):
    rows = conn.execute(
        """SELECT organism_id FROM organism_master
           WHERE id_difficulty IN ('difficult','reference_only') AND trim(confusable_with) = ''"""
    ).fetchall()
    assert rows == [], [r["organism_id"] for r in rows]


def test_every_organism_needing_referral_is_marked_as_such(conn):
    """An organism the lab cannot finish identifying must say so, or the bench will
    keep working on it on the open plate."""
    rows = conn.execute(
        """SELECT organism_id FROM organism_master
           WHERE id_difficulty = 'reference_only' AND referral_required = 0"""
    ).fetchall()
    assert rows == [], [r["organism_id"] for r in rows]


# ---------------------------------------------------------------------------
# The tests themselves
# ---------------------------------------------------------------------------

def test_every_identification_test_declares_what_it_cannot_do(conn):
    """A test without its pitfalls recorded is a test that will be over trusted."""
    rows = conn.execute(
        """SELECT test_id FROM identification_test
           WHERE trim(pitfalls_en) = '' OR trim(principle_en) = '' OR trim(applies_to_en) = ''"""
    ).fetchall()
    assert rows == [], [r["test_id"] for r in rows]


def test_every_identification_test_lists_its_allowed_results(conn):
    rows = conn.execute(
        "SELECT test_id, result_values FROM identification_test WHERE trim(result_values) = ''"
    ).fetchall()
    assert rows == [], [r["test_id"] for r in rows]


def test_every_identification_test_names_a_control_that_exists(conn):
    rows = conn.execute(
        """SELECT test_id FROM identification_test
           WHERE (qc_positive_organism IS NOT NULL
                  AND qc_positive_organism NOT IN (SELECT organism_id FROM organism_master))
              OR (qc_negative_organism IS NOT NULL
                  AND qc_negative_organism NOT IN (SELECT organism_id FROM organism_master))"""
    ).fetchall()
    assert rows == [], [r["test_id"] for r in rows]


# ---------------------------------------------------------------------------
# The tree
# ---------------------------------------------------------------------------

def test_every_node_branches_on_a_result_its_parent_test_can_produce(conn):
    tests = {r["test_id"]: r["result_values"] for r in conn.execute(
        "SELECT test_id, result_values FROM identification_test")}
    nodes = {r["node_id"]: r for r in conn.execute("SELECT * FROM identification_node")}
    bad = []
    for nid, n in nodes.items():
        parent = n["parent_node_id"]
        if not parent:
            continue
        allowed = [v.strip() for v in (tests.get(nodes[parent]["test_id"] or "", "") or "").split("|")]
        if allowed and n["entry_result"] not in allowed:
            bad.append((nid, n["entry_result"], nodes[parent]["test_id"]))
    assert bad == []


def test_no_node_is_orphaned(conn):
    rows = conn.execute(
        """SELECT node_id FROM identification_node
           WHERE parent_node_id != ''
             AND parent_node_id NOT IN (SELECT node_id FROM identification_node)"""
    ).fetchall()
    assert rows == [], [r["node_id"] for r in rows]


def test_a_node_that_asks_a_test_has_somewhere_to_go(conn):
    """A tree that asks a question and then stops wastes the bench's time and, worse,
    leaves the colony unidentified with no instruction."""
    rows = conn.execute(
        """SELECT n.node_id FROM identification_node n
           WHERE n.outcome_type = 'next_test'
             AND NOT EXISTS (SELECT 1 FROM identification_node c
                             WHERE c.parent_node_id = n.node_id)"""
    ).fetchall()
    assert rows == [], [r["node_id"] for r in rows]


def test_every_leaf_names_an_organism_that_exists(conn):
    rows = conn.execute(
        """SELECT node_id, outcome_ref FROM identification_node
           WHERE outcome_type IN ('organism','presumptive','needs_confirmation','stop_safety')
             AND outcome_ref NOT IN (SELECT organism_id FROM organism_master)"""
    ).fetchall()
    assert rows == [], [dict(r) for r in rows]


def test_an_identification_that_needs_confirmation_names_the_confirmatory_test(conn):
    rows = conn.execute(
        """SELECT node_id FROM identification_node
           WHERE outcome_type = 'needs_confirmation'
             AND (confirm_test_id IS NULL OR trim(confirm_test_id) = '')"""
    ).fetchall()
    assert rows == [], [r["node_id"] for r in rows]


def test_a_presumptive_outcome_is_never_declared_definitive(conn):
    """The confidence field is what the report wording hangs on. A presumptive leaf
    that claims definitive confidence would release a guess as a fact."""
    rows = conn.execute(
        """SELECT node_id FROM identification_node
           WHERE outcome_type IN ('presumptive','needs_confirmation','refer','stop_safety')
             AND confidence = 'definitive'"""
    ).fetchall()
    assert rows == [], [r["node_id"] for r in rows]


def test_every_tree_has_exactly_one_root(conn):
    roots = {}
    for r in conn.execute(
        "SELECT tree_id, node_id, parent_node_id FROM identification_node"
    ):
        if r["parent_node_id"] == "":
            roots.setdefault(r["tree_id"], []).append(r["node_id"])
    assert all(len(v) == 1 for v in roots.values()), roots


def test_every_entry_point_leads_to_a_real_root(conn):
    rows = conn.execute(
        """SELECT e.entry_id FROM identification_entry e
           LEFT JOIN identification_node n ON n.node_id = e.root_node_id
           WHERE n.node_id IS NULL OR n.parent_node_id != '' OR n.tree_id != e.tree_id"""
    ).fetchall()
    assert rows == [], [r["entry_id"] for r in rows]


def test_every_tree_is_reachable_from_an_entry_point(conn):
    """A tree nobody can enter is dead code with scientific content in it."""
    trees = {r[0] for r in conn.execute("SELECT DISTINCT tree_id FROM identification_node")}
    entered = {r[0] for r in conn.execute("SELECT DISTINCT tree_id FROM identification_entry")}
    assert trees == entered, trees ^ entered


def test_the_entry_morphology_is_one_the_organism_table_uses(conn):
    valid = {r[0] for r in conn.execute("SELECT DISTINCT morphology FROM organism_master")}
    rows = conn.execute("SELECT entry_id, morphology FROM identification_entry").fetchall()
    bad = [dict(r) for r in rows if r["morphology"] not in valid]
    assert bad == []


def test_a_safety_stop_in_the_tree_points_at_a_high_risk_organism(conn):
    """A stop_safety leaf must be backed by a rule that says what to do, otherwise the
    bench is told to stop with no instruction on what happens next."""
    rows = conn.execute(
        """SELECT node_id, outcome_ref FROM identification_node
           WHERE outcome_type = 'stop_safety'
             AND outcome_ref NOT IN (SELECT organism_id FROM high_risk_organism)"""
    ).fetchall()
    assert rows == [], [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Safety
# ---------------------------------------------------------------------------

def test_every_bsl3_organism_has_a_bench_safety_rule(conn):
    rows = conn.execute(
        """SELECT organism_id FROM organism_master
           WHERE biosafety_level = 'BSL-3'
             AND organism_id NOT IN (SELECT organism_id FROM high_risk_organism)"""
    ).fetchall()
    assert rows == [], [r["organism_id"] for r in rows]


def test_every_high_risk_rule_says_what_to_do_and_what_raised_the_suspicion(conn):
    rows = conn.execute(
        """SELECT organism_id FROM high_risk_organism
           WHERE trim(trigger_en) = '' OR trim(immediate_action_en) = '' OR trim(containment) = ''"""
    ).fetchall()
    assert rows == [], [r["organism_id"] for r in rows]


def test_a_laboratory_acquired_risk_stops_bench_work(conn):
    """For the organisms that infect laboratory staff the rule is not a comment on a
    report. It stops work at the bench."""
    rows = conn.execute(
        """SELECT organism_id FROM high_risk_organism
           WHERE risk_type IN ('laboratory_acquired','both') AND stop_bench_work = 0"""
    ).fetchall()
    assert rows == [], [r["organism_id"] for r in rows]


def test_the_growth_rule_that_waited_on_this_list_can_now_be_evaluated(conn):
    """GR-110 was written in phase 2 and flagged because the high risk organism list
    did not exist. The list exists now, so the rule must no longer be flagged."""
    row = conn.execute(
        "SELECT needs_decision, source_ref FROM growth_interpretation_rule WHERE rule_id = 'GR-110'"
    ).fetchone()
    assert row is not None
    assert conn.execute("SELECT count(*) FROM high_risk_organism").fetchone()[0] > 0
    assert row["needs_decision"] == 0, "GR-110 is still flagged although the list now exists"


# ---------------------------------------------------------------------------
# What an organism means at a site
# ---------------------------------------------------------------------------

def test_flora_and_contaminants_never_release_susceptibility_testing_by_default(conn):
    rows = conn.execute(
        """SELECT plausibility_id FROM organism_site_plausibility
           WHERE role IN ('flora','contaminant') AND ast_rule = 'yes'"""
    ).fetchall()
    assert rows == [], [r["plausibility_id"] for r in rows]


def test_a_suppressed_organism_is_never_telephoned(conn):
    rows = conn.execute(
        """SELECT plausibility_id FROM organism_site_plausibility
           WHERE report_rule = 'suppress' AND ast_rule != 'no'"""
    ).fetchall()
    assert rows == [], [r["plausibility_id"] for r in rows]


def test_a_pathogen_is_never_silently_suppressed(conn):
    rows = conn.execute(
        """SELECT plausibility_id FROM organism_site_plausibility
           WHERE role = 'pathogen' AND report_rule = 'suppress'"""
    ).fetchall()
    assert rows == [], [r["plausibility_id"] for r in rows]


def test_every_plausibility_row_gives_its_reasoning(conn):
    rows = conn.execute(
        "SELECT plausibility_id FROM organism_site_plausibility WHERE trim(rationale_en) = ''"
    ).fetchall()
    assert rows == [], [r["plausibility_id"] for r in rows]


def test_a_site_dependent_default_is_flagged_rather_than_guessed(conn):
    """Where an organism's role genuinely depends on the site, the default row says so
    and stays flagged instead of picking one answer for every site."""
    rows = conn.execute(
        """SELECT plausibility_id FROM organism_site_plausibility
           WHERE role = 'site_dependent' AND needs_decision = 0"""
    ).fetchall()
    assert rows == [], [r["plausibility_id"] for r in rows]


def test_every_organism_named_in_a_plausibility_rule_exists(conn):
    rows = conn.execute(
        """SELECT plausibility_id FROM organism_site_plausibility
           WHERE organism_id NOT IN (SELECT organism_id FROM organism_master)"""
    ).fetchall()
    assert rows == [], [r["plausibility_id"] for r in rows]


def test_the_organisms_the_trees_can_reach_all_have_a_site_rule(conn):
    """If the identification engine can name an organism, the reporting engine must know
    what that organism means somewhere. Otherwise a result reaches a report with no rule
    behind it."""
    rows = conn.execute(
        """SELECT DISTINCT n.outcome_ref FROM identification_node n
           WHERE n.outcome_type IN ('organism','presumptive','needs_confirmation')
             AND n.outcome_ref NOT IN (SELECT organism_id FROM organism_site_plausibility)"""
    ).fetchall()
    assert rows == [], [r["outcome_ref"] for r in rows]


# ---------------------------------------------------------------------------
# The handover from phase 2
# ---------------------------------------------------------------------------

def test_every_medium_that_names_a_qc_organism_has_it_as_a_key(conn):
    rows = conn.execute(
        """SELECT media_id FROM culture_media_master
           WHERE trim(qc_organism_growth) != ''
             AND media_id NOT IN (SELECT media_id FROM media_qc_organism)"""
    ).fetchall()
    assert rows == [], [r["media_id"] for r in rows]


def test_a_qc_strain_the_lab_does_not_hold_is_not_recorded_as_held(conn):
    """The QC strain inventory has not been reconciled yet. Until it is, no row may
    claim the lab holds a strain."""
    rows = conn.execute(
        "SELECT media_id, organism_id FROM media_qc_organism WHERE strain_held_by_lab = 'yes'"
    ).fetchall()
    assert rows == [], [dict(r) for r in rows]


def test_every_qc_link_names_a_strain_or_says_it_is_undecided(conn):
    rows = conn.execute(
        """SELECT media_id FROM media_qc_organism
           WHERE trim(strain_designation) = ''
              OR (strain_designation NOT LIKE '%ATCC%' AND needs_decision = 0)"""
    ).fetchall()
    assert rows == [], [r["media_id"] for r in rows]


# ---------------------------------------------------------------------------
# Governance
# ---------------------------------------------------------------------------

def test_the_identification_layer_is_not_approved_for_use_yet(conn):
    """Phase 3 is new seed data. The approval of 2026-12-17 covered the culture layer
    and does not extend to these rows. This is the assertion to relax when they are
    signed off."""
    for table, key in (
        ("organism_master", "organism_id"),
        ("identification_test", "test_id"),
        ("identification_node", "node_id"),
        ("organism_site_plausibility", "plausibility_id"),
        ("high_risk_organism", "organism_id"),
    ):
        approved = conn.execute(
            f"SELECT count(*) FROM {table} WHERE trim(review_date) != ''"
        ).fetchone()[0]
        assert approved == 0, f"{table} already has approved rows"


def test_every_identification_row_flagged_for_decision_is_in_the_pending_view(conn):
    for table in ("organism_master", "identification_test", "identification_node",
                  "organism_site_plausibility", "high_risk_organism"):
        flagged = conn.execute(
            f"SELECT count(*) FROM {table} WHERE needs_decision = 1"
        ).fetchone()[0]
        in_view = conn.execute(
            "SELECT count(*) FROM v_pending_identification_review WHERE table_name = ? AND needs_decision = 1",
            (table,),
        ).fetchone()[0]
        assert flagged == in_view, table
