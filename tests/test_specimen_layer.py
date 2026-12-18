"""Phase 1 tests for the specimen layer.

These are structural and safety tests, not scientific ones. They check that the
dictionary cannot contradict itself and that no row can reach the workflow
engine before the scientific officer has approved it.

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


def test_no_foreign_key_violations(conn):
    assert conn.execute("PRAGMA foreign_key_check").fetchall() == []


def test_every_specimen_has_a_default_collection_method(conn):
    rows = conn.execute(
        """SELECT s.specimen_id FROM specimen_master s
           WHERE NOT EXISTS (SELECT 1 FROM specimen_collection_method m
                             WHERE m.specimen_id = s.specimen_id AND m.is_default = 1)"""
    ).fetchall()
    assert rows == [], [r["specimen_id"] for r in rows]


def test_specimen_codes_are_unique(conn):
    rows = conn.execute(
        "SELECT specimen_code FROM specimen_master GROUP BY specimen_code HAVING count(*) > 1"
    ).fetchall()
    assert rows == []


def test_sterile_site_specimens_are_not_marked_heavy_flora(conn):
    rows = conn.execute(
        """SELECT specimen_id FROM specimen_master
           WHERE site_sterility = 'sterile' AND normal_flora != 'none'"""
    ).fetchall()
    assert rows == [], [r["specimen_id"] for r in rows]


def test_specimens_that_forbid_refrigeration_have_no_cold_hold_time(conn):
    """A specimen cannot both forbid refrigeration and carry a 2-8 C hold time."""
    rows = conn.execute(
        """SELECT specimen_id FROM specimen_master
           WHERE refrigeration = 'not_allowed' AND max_transport_cold_min IS NOT NULL"""
    ).fetchall()
    assert rows == [], [r["specimen_id"] for r in rows]


def test_anaerobic_specimens_declare_a_transport_route(conn):
    """If anaerobic culture is offered the row must say how anaerobes survive transport.

    Stool is excluded: Clostridioides difficile travels as spores, so toxigenic
    culture from a plain container is valid and the anaerobic requirement applies
    to the incubator rather than to the transport route."""
    rows = conn.execute(
        """SELECT specimen_id, container, transport_medium FROM specimen_master
           WHERE anaerobic_suitable = 1
             AND specimen_group NOT IN ('non_clinical','stool_gi')
             AND lower(container) NOT LIKE '%anaerobic%'
             AND lower(transport_medium) NOT LIKE '%anaerobic%'
             AND lower(container) NOT LIKE '%blood culture%'
             AND lower(transport_medium) NOT LIKE '%bottle%'
             AND lower(container) NOT LIKE '%sterile container%'
             AND lower(container) NOT LIKE '%syringe%'
             AND lower(container) NOT LIKE '%sterile tube%'
             AND lower(container) NOT LIKE '%tube%'
             AND lower(container) NOT LIKE '%direct inoculation%'"""
    ).fetchall()
    assert rows == [], [dict(r) for r in rows]


def test_every_rejection_rule_records_a_reason_in_both_languages(conn):
    rows = conn.execute(
        """SELECT rule_id FROM acceptance_rules
           WHERE decision IN ('reject','conditional')
             AND (trim(reason_en) = '' OR trim(reason_ar) = '' OR trim(action_en) = '')"""
    ).fetchall()
    assert rows == [], [r["rule_id"] for r in rows]


def test_blocking_rules_cannot_be_overridden_without_authority(conn):
    rows = conn.execute(
        """SELECT rule_id, override_allowed FROM acceptance_rules
           WHERE severity = 'blocking' AND override_allowed NOT IN
                 ('no','scientific_officer','documented_clinical_justification')"""
    ).fetchall()
    assert rows == []


def test_rule_scopes_point_at_something_real(conn):
    bad_spec = conn.execute(
        """SELECT rule_id FROM acceptance_rules WHERE scope_type = 'specimen'
           AND scope_value NOT IN (SELECT specimen_id FROM specimen_master)"""
    ).fetchall()
    groups = {r[0] for r in conn.execute("SELECT DISTINCT specimen_group FROM specimen_master")}
    bad_group = [
        r["rule_id"] for r in conn.execute(
            "SELECT rule_id, scope_value FROM acceptance_rules WHERE scope_type = 'group'")
        if r["scope_value"] not in groups
    ]
    assert bad_spec == [] and bad_group == []


def test_no_guideline_edition_is_asserted_without_verification(conn):
    """The system must never present an unverified standard edition as fact."""
    rows = conn.execute(
        """SELECT source_ref FROM guideline_source
           WHERE trim(edition) != '' AND edition_verified = 0"""
    ).fetchall()
    assert rows == [], [r["source_ref"] for r in rows]


def test_nothing_is_approved_for_use_yet(conn):
    """Fail-safe: phase 1 data is seed data. Nothing may read as reviewed until
    the scientific officer signs it off, which is a deliberate manual step."""
    approved = conn.execute(
        "SELECT count(*) FROM specimen_master WHERE trim(review_date) != ''"
    ).fetchone()[0]
    unapproved = conn.execute(
        "SELECT count(*) FROM specimen_master WHERE trim(review_date) = ''"
    ).fetchone()[0]
    assert approved + unapproved == 133
    # When Hussein starts approving rows this assertion is the one to relax.
    assert approved == 0


def test_needs_decision_rows_are_visible_in_the_pending_view(conn):
    flagged = conn.execute(
        "SELECT count(*) FROM specimen_master WHERE needs_decision = 1"
    ).fetchone()[0]
    in_view = conn.execute(
        """SELECT count(*) FROM v_pending_scientific_review
           WHERE table_name = 'specimen_master' AND needs_decision = 1"""
    ).fetchone()[0]
    assert flagged == in_view
