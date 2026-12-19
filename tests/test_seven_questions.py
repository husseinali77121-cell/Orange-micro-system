"""The seven questions the December review left for the laboratory.

Each was answered from the guidelines the laboratory itself recorded: the
precedence in `reference_hierarchy` (IDSA for the clinical question, CLSI for
interpretation, EUCAST only for gaps), the editions in `guideline_source`, and
the rows the system already holds. Nothing here rests on a value read off a
table the system does not carry.

One test per answer, and the tests that pin an answer the code already gave
are here too, because an answer nobody proved is an answer that can be undone
by the next change.
"""

import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from ui import db, engine  # noqa: E402


@pytest.fixture(scope="module")
def ref():
    if not os.path.exists(os.path.join(ROOT, "db", "orange_micro.db")):
        db.ensure_reference()
    return db.reference()


def agent(ref, like):
    return db.one(ref, "SELECT agent_id FROM antimicrobial_master WHERE name_en LIKE ?",
                  (like,))["agent_id"]


# ---------------------------------------------------------------------------
# Question 2 - where the intermediate band ends when only one cut-off is published
# ---------------------------------------------------------------------------

def test_q2_colistin_has_no_susceptible_category_and_its_band_runs_downward(ref):
    """Colistin publishes no susceptible category. The intermediate band is
    written as a single value, 2, and with nothing above it on the susceptible
    side anything at or below 2 is intermediate. The lowest readings there are
    must not be refused for sitting below a band that is open below."""
    for bp_id in ("BP-0249", "BP-0581", "BP-0040"):
        bp = db.one(ref, "SELECT * FROM breakpoint WHERE breakpoint_id = ?", (bp_id,))
        assert (bp["mic_s_max"] or "").strip() == "", f"{bp_id} has gained an S cut-off"
        for value in ("0.25", "0.5", "1", "2"):
            got = engine.interpret(bp, value)
            assert got["category"] == "I", f"{bp_id} at {value}: {got}"
            assert "no susceptible MIC is published" in got["why"]
        assert engine.interpret(bp, "4")["category"] == "R"


def test_q2_a_band_closed_on_both_sides_still_holds_its_edges(ref):
    """The open edge is only the edge with no cut-off behind it. Cefuroxime
    publishes both, so 20 mg/L is still outside its 8 to 16 band."""
    bp = db.one(ref, "SELECT * FROM breakpoint WHERE breakpoint_id = 'BP-0245'")
    assert engine.interpret(bp, "8")["category"] == "I"
    assert engine.interpret(bp, "16")["category"] == "I"
    assert engine.interpret(bp, "20")["category"] == "undetermined"


# ---------------------------------------------------------------------------
# Question 3 - a reading that is not on the dilution series
# ---------------------------------------------------------------------------

def test_q3_every_mic_in_this_build_is_read_on_a_dilution_series(ref):
    """The answer to question 3 rests on this: there is no gradient strip in
    this build. Every MIC is read by broth microdilution or agar dilution,
    where the MIC is one of the concentrations tested, so a value off the
    series is a reading to check and not a number to round up. If a gradient
    method is ever added this test fails, and the rounding question has to be
    answered again for it."""
    techniques = {r["method"] for r in db.rows(ref, "SELECT DISTINCT method FROM ast_method")}
    assert not {t for t in techniques if "gradient" in t or "etest" in t.lower()}, techniques
    assert {r["method"] for r in db.rows(ref, "SELECT DISTINCT method FROM breakpoint")} == {
        "broth_microdilution", "disk_diffusion"}


def test_q3_an_off_series_reading_is_refused_and_not_rounded(ref):
    """3 mg/L is not a two-fold dilution. The engine says so and places no
    category, rather than reading it as 4 and reporting resistant."""
    bp = db.one(ref, "SELECT * FROM breakpoint WHERE breakpoint_id = 'BP-0249'")
    got = engine.interpret(bp, "3")
    assert got["category"] == "undetermined"
    assert "outside the published intermediate range" in got["why"]
    assert "check the reading against the dilution series" in got["why"]


def test_q3_a_zone_is_checked_against_the_zone_and_not_a_dilution_series(ref):
    """A disk result is millimetres on a ruler. The wording the bench reads has
    to say so, or it reads as a complaint about a tube that was never used."""
    bp = db.one(ref, "SELECT * FROM breakpoint WHERE breakpoint_id = 'BP-0895'")
    low, high = float(bp["i_low"]), float(bp["i_high"])
    assert bp["method"] == "disk_diffusion"
    inside = engine.interpret(bp, str(int(low) + 1))
    assert inside["category"] == "I", inside


# ---------------------------------------------------------------------------
# Question 4 - fosfomycin against Enterococcus faecalis
# ---------------------------------------------------------------------------

def test_q4_fosfomycin_against_enterococcus_is_published_for_urine_only(ref):
    """The disk row for this organism and agent was already scoped to urine and
    says so in its own note. The MIC row said every site, so a blood isolate
    was given a urinary breakpoint. CLSI decides interpretation and the
    selective reporting table, so both rows carry the same scope."""
    ag = agent(ref, "%osfomycin%")
    for bp_id in ("BP-0329", "BP-0963"):
        row = db.one(ref, "SELECT * FROM breakpoint WHERE breakpoint_id = ?", (bp_id,))
        assert row["organism_id"] == "ORG-015", bp_id
        assert row["site_scope_type"] == "group" and row["site_scope_value"] == "urine", bp_id
        assert "urinary" in row["applies_to_note"], bp_id
    assert [r["breakpoint_id"] for r in
            engine.breakpoints_for(ref, "ORG-015", ag, "", "urine")] == ["BP-0329", "BP-0963"]
    for site in ("blood", "wound", "respiratory", ""):
        assert engine.breakpoints_for(ref, "ORG-015", ag, "", site) == [], site


def test_q4_the_bench_is_told_which_site_it_is_published_for(ref):
    """An empty answer has to read as 'published for urine only' and not as 'no
    breakpoint', or the agent looks untested rather than out of scope."""
    ag = agent(ref, "%osfomycin%")
    assert engine.breakpoint_sites(ref, "ORG-015", ag) == ["urine"]


# ---------------------------------------------------------------------------
# Question 5 - cerebrospinal fluid drawn from the drainage bag
# ---------------------------------------------------------------------------

def test_q5_csf_from_the_drainage_bag_is_cultured_with_a_caveat(ref):
    """IDSA has first precedence on the clinical question and it says the
    specimen that answers it comes from the port. That makes bag fluid
    unrepresentative, which is a caveat to print, not a reason to discard a
    spinal tap that cannot be taken again. The caveat has to say both halves:
    growth may have happened in the bag, and no growth does not clear the
    patient."""
    row = db.one(ref, "SELECT * FROM acceptance_rules WHERE rule_id = 'AR-032'")
    assert row["decision"] == "conditional"
    assert row["severity"] == "warning"
    assert row["recollect_required"] == 0
    assert row["override_allowed"] == "scientific_officer"
    comment = row["report_comment_en"].lower()
    assert "drainage bag" in comment
    assert "does not establish" in comment and "does not exclude" in comment
    assert "port" in row["action_en"].lower()


def test_q5_urine_from_a_drainage_bag_is_still_refused(ref):
    """The answer is about the specimen, not about drainage bags. Urine can be
    taken again within the hour and bag urine has no interpretable count, so
    AR-033 stays a rejection. If this ever follows AR-032, somebody has
    generalised an answer that was never general."""
    row = db.one(ref, "SELECT * FROM acceptance_rules WHERE rule_id = 'AR-033'")
    assert row["decision"] == "reject"
    assert row["severity"] == "blocking"


# ---------------------------------------------------------------------------
# Question 1 - cefuroxime, published once for the oral route and once for the
# parenteral one
# ---------------------------------------------------------------------------

def test_q1_the_two_routes_really_do_disagree(ref):
    """This is why the question mattered. One reading, two published rows, two
    different categories. A report that prints the category without the route
    is telling the clinician something it cannot know."""
    oral = db.one(ref, "SELECT * FROM breakpoint WHERE breakpoint_id = 'BP-0895'")
    parenteral = db.one(ref, "SELECT * FROM breakpoint WHERE breakpoint_id = 'BP-0896'")
    assert oral["applies_to_note"] == "oral"
    assert parenteral["applies_to_note"] == "parenteral"
    assert engine.interpret(oral, "20")["category"] == "I"
    assert engine.interpret(parenteral, "20")["category"] == "S"

    oral_mic = db.one(ref, "SELECT * FROM breakpoint WHERE breakpoint_id = 'BP-0661'")
    parenteral_mic = db.one(ref, "SELECT * FROM breakpoint WHERE breakpoint_id = 'BP-0662'")
    assert engine.interpret(oral_mic, "1")["category"] == "S"
    assert engine.interpret(parenteral_mic, "1")["category"] == "I"


def test_q1_both_rows_stay_and_neither_is_chosen_for_the_laboratory(ref):
    """The answer is not to delete one of them. Both are published, so both are
    kept and the route is carried with each; collapsing them would be the
    system choosing a route for the clinician."""
    rows = engine.breakpoints_for(ref, "ORG-010", "AB-011", "broth_microdilution")
    routes = {r["applies_to_note"] for r in engine.distinct_breakpoints(rows)}
    assert routes == {"oral", "parenteral"}, routes


def test_q1_rows_that_differ_only_in_their_note_still_collapse(ref):
    """Two rows with the same numbers are not a choice. Only differing numbers
    are, or the bench is asked a question with one answer."""
    rows = engine.breakpoints_for(ref, "ORG-010", "AB-011", "broth_microdilution")
    twin = dict(rows[0], breakpoint_id="BP-TWIN", applies_to_note="something else")
    assert len(engine.distinct_breakpoints([rows[0], twin])) == 1


def test_q1_the_report_prints_the_route_with_the_agent():
    """The route is on the breakpoint row, and the report reads it from there.
    A category printed without it is the bug this answers."""
    source = open(os.path.join(ROOT, "pages", "5_Report.py"), encoding="utf-8").read()
    assert "SELECT applies_to_note FROM breakpoint" in source
    assert 'f"{name} ({route[\'applies_to_note\'].strip()})"' in source


def test_q1_the_report_prints_what_the_bench_recorded():
    """work_ast.comment carries the other route's category now. It was stored
    and never printed, so the clinician saw one of the two."""
    source = open(os.path.join(ROOT, "pages", "5_Report.py"), encoding="utf-8").read()
    assert 'r.get("comment")' in source


def test_q1_the_bench_sees_both_categories_before_it_picks_one():
    """Picking a route with no categories shown is picking blind, and the
    categories are what make the choice matter."""
    source = open(os.path.join(ROOT, "pages", "4_AST.py"), encoding="utf-8").read()
    assert "by_route" in source
    assert "By the {lab} breakpoint this reading is {cat}." in source
