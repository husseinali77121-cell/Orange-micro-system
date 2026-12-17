"""The bugs found in the December review, each with the test that proves the fix.

Every test here failed before its fix. They are kept together so that a later
change that brings a bug back is caught by name, and so that the review itself
is auditable: the number in each test name is the number in BUG_REPORT.md.
"""

import ast
import os
import sqlite3
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from ui import db, engine, rules  # noqa: E402

PAGES = os.path.join(ROOT, "pages")


@pytest.fixture(scope="module")
def ref():
    return db.reference()  # builds the database if a clone does not carry it


@pytest.fixture()
def work(tmp_path):
    con = sqlite3.connect(tmp_path / "w.db")
    con.row_factory = sqlite3.Row
    with open(os.path.join(ROOT, "db", "work_schema.sql"), encoding="utf-8") as fh:
        con.executescript(fh.read())
    con.commit()
    return con


# ------------------------------------------------------------- B-01 --------
# pages/6_QC.py bound a query result to the name `rules`, which was the rule
# module itself. The QC-failure path then called rules.results_affected_by on a
# list. The test is written for every page, not only that one, because the
# mistake is easy to repeat and a page cannot be covered by an import test.

def _imported_names(tree):
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                names.add(alias.asname or alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                names.add(alias.asname or alias.name)
    return names


def _rebound_names(tree, watched):
    hit = set()
    for node in ast.walk(tree):
        targets = []
        if isinstance(node, (ast.Assign, ast.For, ast.AsyncFor)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        elif isinstance(node, (ast.AnnAssign, ast.AugAssign, ast.NamedExpr)):
            targets = [node.target]
        elif isinstance(node, (ast.With, ast.AsyncWith)):
            targets = [i.optional_vars for i in node.items if i.optional_vars]
        for target in targets:
            for sub in ast.walk(target):
                if isinstance(sub, ast.Name) and sub.id in watched:
                    hit.add(sub.id)
    return hit


@pytest.mark.parametrize("page", sorted(f for f in os.listdir(PAGES) if f.endswith(".py")))
def test_b01_no_page_rebinds_a_module_it_imported(page):
    source = open(os.path.join(PAGES, page), encoding="utf-8").read()
    tree = ast.parse(source)
    clashes = _rebound_names(tree, _imported_names(tree))
    assert not clashes, (f"{page} assigns to {sorted(clashes)}, which it imported; "
                         f"a later call on that name hits the new value, not the module")


def test_b01_the_rule_module_still_has_what_the_qc_page_calls():
    for attribute in ("results_affected_by", "qc_cover", "BLOCK", "CONDITIONAL", "ALLOW"):
        assert hasattr(rules, attribute), f"pages/6_QC.py calls rules.{attribute}"


# ------------------------------------------------------------- B-03 --------
# breakpoints_for compared organism_id to '' while 326 breakpoint rows carry
# NULL, so every breakpoint held at AST-group level was lost: 557 of 1185
# organism-and-agent pairs on the panels had no breakpoint at all.

def test_b03_a_group_level_breakpoint_is_found(ref):
    pair = db.one(ref, """SELECT m.organism_id, b.agent_id
                          FROM breakpoint b
                          JOIN ast_group_member m USING (group_id)
                          WHERE b.organism_id IS NULL OR b.organism_id = ''
                          LIMIT 1""")
    assert pair, "no group-level breakpoint in the reference data to test with"
    found = engine.breakpoints_for(ref, pair["organism_id"], pair["agent_id"])
    assert found, (f"{pair['organism_id']} + {pair['agent_id']} has a breakpoint at group "
                   f"level and the engine returned none")


def test_b03_group_level_breakpoints_are_not_lost_in_bulk(ref):
    """The count, not one pair: a regression here is silent and large."""
    pairs = db.rows(ref, """SELECT DISTINCT m.organism_id, b.agent_id
                            FROM breakpoint b
                            JOIN ast_group_member m USING (group_id)
                            WHERE (b.organism_id IS NULL OR b.organism_id = '')
                            LIMIT 40""")
    missing = [p for p in pairs
               if not engine.breakpoints_for(ref, p["organism_id"], p["agent_id"])]
    assert not missing, f"{len(missing)} of {len(pairs)} group-level pairs returned nothing"
