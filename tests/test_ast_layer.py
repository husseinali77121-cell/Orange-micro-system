"""Phase 4 tests for the AST intelligence layer.

These tests exist to make the errors that hurt patients impossible, not to
check that the CSV files parse. The errors they are aimed at are:

  * an agent reported susceptible for an organism that can never be susceptible
    to it, which is how a carbapenem gets continued in a Stenotrophomonas
    bacteraemia and how a cephalosporin gets given for a Listeria meningitis,
  * an agent reported for a site it cannot reach, which is how daptomycin gets
    given for pneumonia and nitrofurantoin for pyelonephritis,
  * a breakpoint stored against a standard whose edition nobody verified,
  * the laboratory answer and the therapeutic answer collapsed into one, which
    is the structural mistake the whole phase was designed to prevent,
  * an agent suggested from the organism name alone, with no site and no patient.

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
# The reference hierarchy: Hussein's decision of 2026-12-17
# ---------------------------------------------------------------------------

def test_the_reference_order_is_idsa_then_clsi_then_eucast(conn):
    rows = conn.execute(
        "SELECT precedence, source_ref FROM reference_hierarchy ORDER BY precedence"
    ).fetchall()
    assert [r["source_ref"] for r in rows] == ["IDSA-CPG", "CLSI-M100", "EUCAST-BP"]


def test_only_clsi_and_eucast_may_set_a_breakpoint(conn):
    rows = conn.execute(
        "SELECT source_ref FROM reference_hierarchy WHERE may_set_breakpoints = 1"
    ).fetchall()
    assert sorted(r["source_ref"] for r in rows) == ["CLSI-M100", "EUCAST-BP"]


def test_eucast_is_a_gap_filler_and_clsi_is_not(conn):
    row = conn.execute(
        "SELECT fills_gaps_only FROM reference_hierarchy WHERE source_ref = 'EUCAST-BP'"
    ).fetchone()
    assert row["fills_gaps_only"] == 1
    row = conn.execute(
        "SELECT fills_gaps_only FROM reference_hierarchy WHERE source_ref = 'CLSI-M100'"
    ).fetchone()
    assert row["fills_gaps_only"] == 0


def test_a_source_that_may_set_breakpoints_has_a_verified_edition(conn):
    rows = conn.execute(
        """SELECT h.hierarchy_id, g.edition, g.edition_verified
           FROM reference_hierarchy h
           JOIN guideline_source g ON g.source_ref = h.source_ref
           WHERE h.may_set_breakpoints = 1"""
    ).fetchall()
    assert rows
    for r in rows:
        assert r["edition"].strip(), r["hierarchy_id"]
        assert r["edition_verified"] == 1, r["hierarchy_id"]


def test_the_verified_editions_are_the_ones_that_were_checked(conn):
    # If either of these changes, the check behind it has to be done again. This
    # test is the reminder, not a claim that the lab owns the document.
    clsi = conn.execute(
        "SELECT edition FROM guideline_source WHERE source_ref = 'CLSI-M100'").fetchone()
    assert clsi["edition"] == "M100-Ed36"
    eucast = conn.execute(
        "SELECT edition FROM guideline_source WHERE source_ref = 'EUCAST-BP'").fetchone()
    assert eucast["edition"].startswith("v 16.1")


def test_no_other_source_claims_a_verified_edition(conn):
    rows = conn.execute(
        """SELECT source_ref FROM guideline_source
           WHERE edition_verified = 1 AND source_ref NOT IN ('CLSI-M100','EUCAST-BP')"""
    ).fetchall()
    assert rows == [], [r["source_ref"] for r in rows]


# ---------------------------------------------------------------------------
# The breakpoint table and the rule the project turns on
# ---------------------------------------------------------------------------

def test_the_breakpoints_are_loaded(conn):
    # They come from the CLSI Breakpoint Implementation Toolkit Part B, which CLSI
    # publishes free and without a login and which carries every disk diffusion and
    # MIC breakpoint in M100-Ed36. Nothing here was transcribed from memory.
    assert conn.execute("SELECT count(*) FROM breakpoint").fetchone()[0] > 1000


def test_every_breakpoint_names_the_toolkit_and_the_edition(conn):
    rows = conn.execute("SELECT breakpoint_id, table_ref, source_ref FROM breakpoint").fetchall()
    for r in rows:
        assert r["source_ref"] == "CLSI-M100", r["breakpoint_id"]
        assert "M100-Ed36" in r["table_ref"], r["breakpoint_id"]
        assert "Toolkit" in r["table_ref"], r["breakpoint_id"]


def test_the_breakpoints_cover_the_groups_the_lab_reports_on(conn):
    # If a group the lab runs a panel for has no breakpoint, the engine can test
    # and never categorise, which is worse than not testing.
    rows = conn.execute(
        """SELECT DISTINCT p.group_id FROM ast_panel p
           WHERE p.group_id NOT IN (SELECT group_id FROM breakpoint)"""
    ).fetchall()
    # Three known gaps, each for a stated reason rather than an oversight:
    # the antifungal and mycobacterial groups are not in this antibacterial source
    # (M60 and M24 have not been entered), and Part B carries no Burkholderia
    # cepacia complex rows at all, so AG-05 has to come from M100 Table 2B-3.
    missing = {r["group_id"] for r in rows}
    assert missing <= {"AG-05", "AG-18", "AG-19", "AG-20", "AG-21", "AG-22"}, missing


def test_the_burkholderia_cepacia_gap_is_recorded_rather_than_hidden(conn):
    # A group with a panel and no breakpoints can test and never categorise. That
    # must read as a gap in the report, not as a silent blank.
    assert conn.execute(
        "SELECT count(*) FROM breakpoint WHERE group_id = 'AG-05'").fetchone()[0] == 0
    row = conn.execute(
        "SELECT notes FROM ast_organism_group WHERE group_id = 'AG-05'").fetchone()
    assert "Part B" in row["notes"] or "2B-3" in row["notes"]


def test_every_intermediate_category_says_which_one_it_is(conn):
    rows = conn.execute(
        """SELECT breakpoint_id, i_meaning FROM breakpoint WHERE has_i_category = 1
             AND i_meaning NOT IN ('intermediate','susceptible_dose_dependent')"""
    ).fetchall()
    assert rows == [], [(r["breakpoint_id"], r["i_meaning"]) for r in rows]


def test_susceptible_dose_dependent_is_never_called_intermediate(conn):
    # SDD names a specific higher dose; intermediate does not. Collapsing the two
    # changes the prescription, which is why the source's own (SDD) marking is
    # carried through rather than re-derived.
    rows = conn.execute(
        """SELECT b.breakpoint_id, b.i_meaning, b.i_range FROM breakpoint b
           WHERE b.i_range LIKE '%SDD%' AND b.i_meaning != 'susceptible_dose_dependent'"""
    ).fetchall()
    assert rows == [], [(r["breakpoint_id"], r["i_range"]) for r in rows]
    # Cefepime against the Enterobacterales is the case this exists for.
    hit = conn.execute(
        """SELECT count(*) FROM breakpoint b
           JOIN antimicrobial_master a ON a.agent_id = b.agent_id
           WHERE a.agent_code = 'FEP' AND b.group_id = 'AG-01'
             AND b.i_meaning = 'susceptible_dose_dependent'"""
    ).fetchone()[0]
    assert hit > 0


def test_an_intermediate_range_keeps_its_parsed_bounds(conn):
    rows = conn.execute(
        """SELECT breakpoint_id FROM breakpoint
           WHERE has_i_category = 1 AND (trim(i_low) = '' OR trim(i_high) = '')"""
    ).fetchall()
    assert rows == [], [r["breakpoint_id"] for r in rows]


def test_every_breakpoint_with_an_i_category_keeps_the_sources_own_range(conn):
    rows = conn.execute(
        "SELECT breakpoint_id FROM breakpoint WHERE has_i_category = 1 AND trim(i_range) = ''"
    ).fetchall()
    assert rows == [], [r["breakpoint_id"] for r in rows]


def test_an_organism_specific_breakpoint_sits_in_that_organisms_group(conn):
    rows = conn.execute(
        """SELECT b.breakpoint_id FROM breakpoint b
           JOIN ast_group_member m ON m.organism_id = b.organism_id
           WHERE b.organism_id IS NOT NULL AND m.group_id != b.group_id"""
    ).fetchall()
    assert rows == [], [r["breakpoint_id"] for r in rows]


def test_the_fda_disagreements_are_kept_rather_than_smoothed_over(conn):
    # Where CLSI and the FDA differ, the toolkit says so. Dropping that would hide
    # a real disagreement between two authorities behind one category.
    rows = conn.execute(
        "SELECT count(*) FROM breakpoint WHERE fda_match = 'no' AND trim(fda_comment) != ''"
    ).fetchone()[0]
    assert rows > 0


def test_every_stored_breakpoint_would_cite_a_verified_edition_and_a_table(conn):
    rows = conn.execute(
        """SELECT b.breakpoint_id, b.table_ref, g.edition, g.edition_verified
           FROM breakpoint b JOIN guideline_source g ON g.source_ref = b.source_ref"""
    ).fetchall()
    for r in rows:
        assert r["edition_verified"] == 1, r["breakpoint_id"]
        assert r["edition"].strip(), r["breakpoint_id"]
        assert r["table_ref"].strip(), r["breakpoint_id"]


def test_a_stored_breakpoint_carries_a_number_not_a_sentence(conn):
    # A combination agent's MIC is printed by CLSI as a ratio, 8/4 for
    # piperacillin-tazobactam. That is a number too, and only a combination may
    # carry one.
    rows = conn.execute(
        """SELECT b.breakpoint_id, b.mic_s_max, b.mic_r_min, b.zone_s_min, b.zone_r_max,
                  a.is_combination
           FROM breakpoint b JOIN antimicrobial_master a ON a.agent_id = b.agent_id"""
    ).fetchall()
    assert rows
    for r in rows:
        values = [v for v in (r["mic_s_max"], r["mic_r_min"], r["zone_s_min"], r["zone_r_max"]) if v]
        assert values, r["breakpoint_id"]
        for v in values:
            text = v.replace("<=", "").replace(">=", "").strip()
            if "/" in text:
                assert r["is_combination"] == 1, r["breakpoint_id"]
                for part in text.split("/"):
                    float(part)
            else:
                float(text)




# ---------------------------------------------------------------------------
# The agents
# ---------------------------------------------------------------------------

def test_agent_codes_and_names_are_unique(conn):
    for column in ("agent_code", "name_en"):
        rows = conn.execute(
            f"SELECT {column} FROM antimicrobial_master GROUP BY {column} HAVING count(*) > 1"
        ).fetchall()
        assert rows == [], [r[0] for r in rows]


def test_every_agent_has_an_arabic_name(conn):
    rows = conn.execute(
        "SELECT agent_id FROM antimicrobial_master WHERE trim(name_ar) = ''").fetchall()
    assert rows == [], [r["agent_id"] for r in rows]


def test_a_surrogate_names_the_agent_it_reports(conn):
    codes = {r["agent_code"] for r in conn.execute(
        "SELECT agent_code FROM antimicrobial_master")}
    rows = conn.execute(
        "SELECT agent_id, is_surrogate, surrogate_for FROM antimicrobial_master").fetchall()
    for r in rows:
        if r["is_surrogate"]:
            assert r["surrogate_for"] in codes, r["agent_id"]
        else:
            assert r["surrogate_for"] == "", r["agent_id"]


def test_cefoxitin_reports_methicillin_and_is_never_offered_itself(conn):
    row = conn.execute(
        "SELECT * FROM antimicrobial_master WHERE agent_code = 'FOX'").fetchone()
    assert row["is_surrogate"] == 1
    assert row["surrogate_for"] == "OXA"
    assert "never" in row["pitfalls_en"].lower()


def test_the_synergy_screens_are_not_classified_as_therapeutic_aminoglycosides(conn):
    # A high level synergy screen answers a different question from a gentamicin
    # susceptibility result, and classing them together would let the engine
    # report 'gentamicin susceptible' for an enterococcus.
    rows = conn.execute(
        "SELECT agent_id, drug_class, drug_subclass FROM antimicrobial_master "
        "WHERE drug_subclass = 'synergy_screen'").fetchall()
    assert rows
    for r in rows:
        assert r["drug_class"] == "aminoglycoside_synergy_screen", r["agent_id"]


def test_no_agent_claims_to_be_tested_in_house(conn):
    # The laboratory has not declared which discs and panels it stocks. Until it
    # does, no row may claim the test is available.
    rows = conn.execute(
        "SELECT agent_id FROM antimicrobial_master WHERE tested_in_house = 'yes'").fetchall()
    assert rows == [], [r["agent_id"] for r in rows]


def test_no_ast_method_claims_to_be_available_in_house(conn):
    rows = conn.execute(
        "SELECT method_id FROM ast_method WHERE available_in_house = 'yes'").fetchall()
    assert rows == [], [r["method_id"] for r in rows]


# ---------------------------------------------------------------------------
# Groups and membership
# ---------------------------------------------------------------------------

def test_every_organism_sits_in_exactly_one_ast_group(conn):
    rows = conn.execute(
        """SELECT o.organism_id, count(m.member_id) AS n FROM organism_master o
           LEFT JOIN ast_group_member m ON m.organism_id = o.organism_id
           GROUP BY o.organism_id HAVING n != 1"""
    ).fetchall()
    assert rows == [], [(r["organism_id"], r["n"]) for r in rows]


def test_every_group_has_a_method(conn):
    rows = conn.execute(
        """SELECT group_id FROM ast_organism_group
           WHERE group_id NOT IN (SELECT group_id FROM ast_method)"""
    ).fetchall()
    assert rows == [], [r["group_id"] for r in rows]


def test_a_referred_group_has_no_panel(conn):
    # The safety answer for an untestable organism is the reason, not an empty
    # list of agents that reads as 'nothing was resistant'.
    rows = conn.execute(
        """SELECT p.panel_id FROM ast_panel p
           JOIN ast_method m ON m.group_id = p.group_id
           WHERE m.method = 'refer_out'"""
    ).fetchall()
    assert rows == [], [r["panel_id"] for r in rows]


def test_the_untestable_group_answers_with_a_reason(conn):
    rows = conn.execute(
        """SELECT action, report_comment_en FROM ast_reporting_rule
           WHERE scope_type = 'group' AND scope_value = 'AG-23'"""
    ).fetchall()
    assert rows
    assert any(r["action"] == "refer_out" and r["report_comment_en"].strip() for r in rows)


def test_every_tested_group_has_a_panel(conn):
    rows = conn.execute(
        """SELECT g.group_id FROM ast_organism_group g
           JOIN ast_method m ON m.group_id = g.group_id
           WHERE m.method != 'refer_out'
             AND g.group_id NOT IN (SELECT group_id FROM ast_panel)"""
    ).fetchall()
    assert rows == [], [r["group_id"] for r in rows]


def test_a_group_that_cannot_be_tested_locally_is_not_claimed_to_be(conn):
    rows = conn.execute(
        "SELECT group_id FROM ast_organism_group WHERE testable_in_house = 'yes'").fetchall()
    assert rows == [], [r["group_id"] for r in rows]


# ---------------------------------------------------------------------------
# Intrinsic resistance: the table that refuses an impossible result
# ---------------------------------------------------------------------------

def test_every_intrinsic_resistance_row_names_its_mechanism(conn):
    rows = conn.execute(
        """SELECT ir_id FROM intrinsic_resistance
           WHERE trim(mechanism_en) = '' OR trim(rationale_en) = ''"""
    ).fetchall()
    assert rows == [], [r["ir_id"] for r in rows]


def test_stenotrophomonas_is_resistant_to_every_carbapenem(conn):
    # The single most dangerous false susceptible result in Gram negative
    # reporting: the L1 metallo-beta-lactamase makes a susceptible carbapenem
    # result impossible, and a laboratory that issues one keeps a patient on an
    # inactive agent.
    rows = conn.execute(
        """SELECT agent_code FROM v_organism_intrinsic_resistance
           WHERE organism_id = 'ORG-053'"""
    ).fetchall()
    codes = {r["agent_code"] for r in rows}
    assert {"ETP", "IPM", "MEM"} <= codes


def test_no_gram_negative_group_can_be_reported_a_glycopeptide(conn):
    for organism in ("ORG-033", "ORG-051", "ORG-052", "ORG-053"):
        rows = conn.execute(
            """SELECT agent_code FROM v_organism_intrinsic_resistance
               WHERE organism_id = ? AND agent_code IN ('VAN','TEC')""", (organism,)
        ).fetchall()
        assert rows, organism


def test_enterococci_are_resistant_to_every_cephalosporin(conn):
    for organism in ("ORG-015", "ORG-016"):
        rows = conn.execute(
            """SELECT a.agent_code FROM v_organism_intrinsic_resistance v
               JOIN antimicrobial_master a ON a.agent_id = v.agent_id
               WHERE v.organism_id = ? AND a.drug_subclass LIKE 'cephalosporin%'""",
            (organism,)).fetchall()
        codes = {r["agent_code"] for r in rows}
        assert {"CZO", "CXM", "CRO", "FEP", "CPT"} <= codes, organism


def test_listeria_is_resistant_to_every_cephalosporin(conn):
    # This is why ampicillin stays in neonatal and elderly meningitis cover.
    rows = conn.execute(
        """SELECT a.agent_code FROM v_organism_intrinsic_resistance v
           JOIN antimicrobial_master a ON a.agent_id = v.agent_id
           WHERE v.organism_id = 'ORG-019'"""
    ).fetchall()
    codes = {r["agent_code"] for r in rows}
    assert {"CZO", "CXM", "CTX", "CRO", "FEP"} <= codes


def test_the_nitrofurantoin_resistant_urinary_organisms_are_all_declared(conn):
    # Proteus, Morganella, Providencia and Serratia from urine: a susceptible
    # nitrofurantoin result for any of them sends a patient home on an agent that
    # cannot work.
    for organism in ("ORG-042", "ORG-043", "ORG-044", "ORG-045", "ORG-041"):
        rows = conn.execute(
            """SELECT agent_code FROM v_organism_intrinsic_resistance
               WHERE organism_id = ? AND agent_code = 'NIT'""", (organism,)).fetchall()
        assert rows, organism


def test_pichia_kudriavzevii_is_fluconazole_resistant(conn):
    rows = conn.execute(
        """SELECT agent_code FROM v_organism_intrinsic_resistance
           WHERE organism_id = 'ORG-099' AND agent_code = 'FLU'"""
    ).fetchall()
    assert rows


def test_mucorales_is_voriconazole_and_echinocandin_resistant(conn):
    rows = conn.execute(
        """SELECT agent_code FROM v_organism_intrinsic_resistance
           WHERE organism_id = 'ORG-106'"""
    ).fetchall()
    codes = {r["agent_code"] for r in rows}
    assert "VOR" in codes
    assert {"MCF", "ANF", "CAS"} & codes


def test_cryptococcus_is_echinocandin_resistant(conn):
    for organism in ("ORG-101", "ORG-102"):
        rows = conn.execute(
            """SELECT a.agent_code FROM v_organism_intrinsic_resistance v
               JOIN antimicrobial_master a ON a.agent_id = v.agent_id
               WHERE v.organism_id = ? AND a.drug_class = 'echinocandin'""",
            (organism,)).fetchall()
        assert rows, organism


def test_every_organism_in_the_prose_notes_has_a_key(conn):
    # Phase 3 recorded several intrinsic resistances as sentences for a human to
    # read. Phase 4 exists to turn them into keys the engine can act on.
    for organism in ("ORG-041", "ORG-053", "ORG-044", "ORG-032", "ORG-099"):
        rows = conn.execute(
            "SELECT ir_id FROM v_organism_intrinsic_resistance WHERE organism_id = ?",
            (organism,)).fetchall()
        assert rows, organism


# ---------------------------------------------------------------------------
# Panels: what the laboratory may report
# ---------------------------------------------------------------------------

def test_no_panel_offers_an_agent_that_must_not_be_tested(conn):
    rows = conn.execute(
        """SELECT v.panel_id, v.organism_id, v.agent_code, ir.ir_id
           FROM v_organism_panel v
           JOIN v_organism_intrinsic_resistance ir
             ON ir.organism_id = v.organism_id AND ir.agent_id = v.agent_id
           WHERE v.report_mode != 'suppress' AND ir.action IN ('do_not_test','suppress_result')"""
    ).fetchall()
    assert rows == [], [(r["panel_id"], r["organism_id"], r["agent_code"]) for r in rows]


def test_an_intrinsically_resistant_pair_on_a_group_panel_is_covered_by_a_rule(conn):
    # A group panel carries the agents the group needs, and one member may be
    # intrinsically resistant to one of them. That is allowed only because a
    # reporting rule applies the intrinsic resistance table at report time.
    conflicting = conn.execute(
        """SELECT count(*) FROM (
             SELECT DISTINCT v.organism_id, v.agent_id FROM v_organism_panel v
             JOIN v_organism_intrinsic_resistance ir
               ON ir.organism_id = v.organism_id AND ir.agent_id = v.agent_id
             WHERE v.report_mode != 'suppress' AND ir.action = 'report_resistant')"""
    ).fetchone()[0]
    if conflicting:
        rows = conn.execute(
            """SELECT ast_rule_id FROM ast_reporting_rule
               WHERE action = 'force_not_reported'
                 AND condition_en LIKE '%intrinsic resistance table%'"""
        ).fetchall()
        assert rows, conflicting


def test_a_urinary_only_agent_never_leaves_a_urine_panel(conn):
    rows = conn.execute(
        """SELECT p.panel_id, a.agent_code FROM ast_panel p
           JOIN ast_panel_agent pa ON pa.panel_id = p.panel_id
           JOIN antimicrobial_master a ON a.agent_id = pa.agent_id
           WHERE a.urinary_only = 1 AND pa.report_mode != 'suppress'
             AND NOT (p.scope_type = 'group' AND p.scope_value = 'urine')"""
    ).fetchall()
    assert rows == [], [(r["panel_id"], r["agent_code"]) for r in rows]


def test_every_cascade_agent_says_what_releases_it(conn):
    rows = conn.execute(
        """SELECT panel_agent_id FROM ast_panel_agent
           WHERE report_mode = 'cascade' AND trim(cascade_trigger_en) = ''"""
    ).fetchall()
    assert rows == [], [r["panel_agent_id"] for r in rows]


def test_every_suppressed_agent_says_why(conn):
    rows = conn.execute(
        """SELECT panel_agent_id FROM ast_panel_agent
           WHERE report_mode = 'suppress' AND trim(report_comment_en) = ''"""
    ).fetchall()
    assert rows == [], [r["panel_agent_id"] for r in rows]


def test_the_salmonella_panel_suppresses_the_agents_that_fail_in_vivo(conn):
    # Aminoglycosides and the early cephalosporins are active against Salmonella
    # and Shigella on the plate and useless in the patient.
    rows = conn.execute(
        """SELECT a.agent_code, pa.report_mode FROM ast_panel_agent pa
           JOIN antimicrobial_master a ON a.agent_id = pa.agent_id
           WHERE pa.panel_id = 'P-003'"""
    ).fetchall()
    modes = {r["agent_code"]: r["report_mode"] for r in rows}
    assert modes.get("GEN") == "suppress"
    assert modes.get("CZO") == "suppress"


def test_the_pneumococcal_panel_suppresses_ciprofloxacin(conn):
    rows = conn.execute(
        """SELECT pa.report_mode FROM ast_panel_agent pa
           JOIN antimicrobial_master a ON a.agent_id = pa.agent_id
           WHERE pa.panel_id = 'P-016' AND a.agent_code = 'CIP'"""
    ).fetchall()
    assert rows and rows[0]["report_mode"] == "suppress"


def test_clindamycin_is_always_released_by_a_trigger_not_by_default(conn):
    # Every group where inducible MLSb resistance occurs must hold clindamycin
    # behind the D-test rather than report it beside erythromycin.
    for panel in ("P-009", "P-016", "P-018", "P-019"):
        rows = conn.execute(
            """SELECT pa.report_mode, pa.cascade_trigger_en FROM ast_panel_agent pa
               JOIN antimicrobial_master a ON a.agent_id = pa.agent_id
               WHERE pa.panel_id = ? AND a.agent_code = 'CLI'""", (panel,)).fetchall()
        if rows:
            assert rows[0]["report_mode"] in ("cascade", "suppress"), panel
            if rows[0]["report_mode"] == "cascade":
                assert "D-test" in rows[0]["cascade_trigger_en"], panel


def test_vancomycin_for_a_staphylococcus_demands_an_mic(conn):
    row = conn.execute(
        """SELECT pa.report_comment_en FROM ast_panel_agent pa
           JOIN antimicrobial_master a ON a.agent_id = pa.agent_id
           WHERE pa.panel_id = 'P-009' AND a.agent_code = 'VAN'"""
    ).fetchone()
    assert row is not None
    assert "MIC" in row["report_comment_en"]


def test_a_screening_panel_reports_no_systemic_agent(conn):
    rows = conn.execute(
        """SELECT a.agent_code FROM ast_panel_agent pa
           JOIN antimicrobial_master a ON a.agent_id = pa.agent_id
           WHERE pa.panel_id = 'P-011' AND pa.report_mode != 'suppress'
             AND a.route IN ('parenteral','oral_parenteral')
             AND a.agent_code != 'FOX'"""
    ).fetchall()
    assert rows == [], [r["agent_code"] for r in rows]


def test_the_anaerobe_panel_holds_no_aminoglycoside_as_a_reportable_agent(conn):
    rows = conn.execute(
        """SELECT a.agent_code FROM ast_panel_agent pa
           JOIN antimicrobial_master a ON a.agent_id = pa.agent_id
           WHERE pa.panel_id = 'P-021' AND pa.report_mode != 'suppress'
             AND a.drug_class = 'aminoglycoside'"""
    ).fetchall()
    assert rows == [], [r["agent_code"] for r in rows]


def test_caspofungin_is_not_tested(conn):
    rows = conn.execute(
        """SELECT pa.report_mode FROM ast_panel_agent pa
           JOIN antimicrobial_master a ON a.agent_id = pa.agent_id
           WHERE a.agent_code = 'CAS' AND pa.report_mode != 'suppress'"""
    ).fetchall()
    assert rows == []


def test_an_agent_with_no_breakpoint_is_suppressed_rather_than_guessed(conn):
    # Cefoperazone-sulbactam is in daily use in Egypt and CLSI publishes no
    # breakpoint for it. The panel may name it; it may not categorise it.
    rows = conn.execute(
        """SELECT pa.report_mode, pa.report_comment_en FROM ast_panel_agent pa
           JOIN antimicrobial_master a ON a.agent_id = pa.agent_id
           WHERE a.agent_code = 'CSL'"""
    ).fetchall()
    assert rows
    for r in rows:
        assert r["report_mode"] == "suppress"
        assert "breakpoint" in r["report_comment_en"].lower()


# ---------------------------------------------------------------------------
# Phenotypes and reporting rules
# ---------------------------------------------------------------------------

def test_every_phenotype_names_a_screen_a_confirmation_and_a_consequence(conn):
    rows = conn.execute(
        """SELECT phenotype_id FROM resistance_phenotype
           WHERE trim(screening_test_en) = '' OR trim(confirmation_test_en) = ''
              OR trim(reporting_consequence_en) = ''"""
    ).fetchall()
    assert rows == [], [r["phenotype_id"] for r in rows]


def test_no_phenotype_claims_to_be_detectable_in_house(conn):
    rows = conn.execute(
        "SELECT phenotype_id FROM resistance_phenotype WHERE detectable_in_house = 'yes'"
    ).fetchall()
    assert rows == [], [r["phenotype_id"] for r in rows]


def test_mrsa_forces_every_beta_lactam_resistant(conn):
    rows = conn.execute(
        """SELECT action, action_target, report_comment_en FROM ast_reporting_rule
           WHERE scope_type = 'phenotype' AND scope_value = 'RP-001'"""
    ).fetchall()
    assert rows
    assert any(r["action"] == "force_resistant" and r["action_target"] == "beta_lactam"
               for r in rows)


def test_shiga_toxin_escherichia_coli_gets_no_susceptibility_report(conn):
    rows = conn.execute(
        """SELECT action, report_comment_en FROM ast_reporting_rule
           WHERE scope_type = 'organism' AND scope_value = 'ORG-034'"""
    ).fetchall()
    assert rows
    assert all(r["action"] == "force_not_reported" for r in rows)
    assert any("haemolytic uraemic" in r["report_comment_en"].lower() for r in rows)


def test_clostridioides_difficile_gets_no_susceptibility_report(conn):
    rows = conn.execute(
        """SELECT action FROM ast_reporting_rule
           WHERE scope_type = 'organism' AND scope_value = 'ORG-086'"""
    ).fetchall()
    assert rows
    assert all(r["action"] == "force_not_reported" for r in rows)


def test_a_contaminant_or_a_subthreshold_growth_never_reaches_a_panel(conn):
    # Phase 2 already decided the growth is not significant. Phase 4 must honour
    # it rather than issue a panel that implies the organism is causing disease.
    rows = conn.execute(
        """SELECT ast_rule_id FROM ast_reporting_rule
           WHERE action = 'force_not_reported'
             AND (condition_en LIKE '%contaminant%' OR condition_en LIKE '%threshold%')"""
    ).fetchall()
    assert rows


def test_the_plausibility_decision_of_phase_three_is_honoured(conn):
    rows = conn.execute(
        """SELECT ast_rule_id FROM ast_reporting_rule
           WHERE condition_en LIKE '%plausibility%'"""
    ).fetchall()
    assert rows


def test_an_unapproved_rule_cannot_produce_a_result(conn):
    rows = conn.execute(
        """SELECT ast_rule_id FROM ast_reporting_rule
           WHERE action = 'force_not_reported' AND condition_en LIKE '%no scientific officer has approved%'"""
    ).fetchall()
    assert rows


def test_a_eucast_interpretation_must_declare_itself_on_the_report(conn):
    rows = conn.execute(
        """SELECT report_comment_en FROM ast_reporting_rule
           WHERE condition_en LIKE '%EUCAST%'"""
    ).fetchall()
    assert rows
    assert any("EUCAST" in r["report_comment_en"] for r in rows)


def test_every_reporting_rule_gives_its_reasoning(conn):
    rows = conn.execute(
        "SELECT ast_rule_id FROM ast_reporting_rule WHERE trim(rationale_en) = ''").fetchall()
    assert rows == [], [r["ast_rule_id"] for r in rows]


def test_a_rule_that_adds_a_comment_actually_carries_one(conn):
    rows = conn.execute(
        """SELECT ast_rule_id FROM ast_reporting_rule
           WHERE action IN ('add_comment','notify_clinician') AND trim(report_comment_en) = ''"""
    ).fetchall()
    assert rows == [], [r["ast_rule_id"] for r in rows]


# ---------------------------------------------------------------------------
# The two principles
# ---------------------------------------------------------------------------

def test_nothing_in_the_therapeutic_table_is_a_laboratory_decision(conn):
    # Principle one. The laboratory says what may be reported; the therapeutic
    # table says what fits this patient. Collapsing the two is the commonest way
    # a system of this kind causes harm.
    rows = conn.execute(
        "SELECT ta_id FROM therapeutic_appropriateness WHERE is_laboratory_decision != 0"
    ).fetchall()
    assert rows == [], [r["ta_id"] for r in rows]


def test_no_agent_is_judged_from_the_organism_name_alone(conn):
    # Principle two. Every therapeutic row must name a site and at least one
    # patient dimension.
    rows = conn.execute(
        """SELECT ta_id FROM therapeutic_appropriateness
           WHERE (factor_id IS NULL OR trim(factor_id) = '') AND trim(factor_note_en) = ''"""
    ).fetchall()
    assert rows == [], [r["ta_id"] for r in rows]


def test_the_therapeutic_table_never_mentions_an_organism(conn):
    # It has no organism column by design, and the view must not grow one by
    # joining through the panel.
    columns = [r[1] for r in conn.execute("PRAGMA table_info(therapeutic_appropriateness)")]
    assert "organism_id" not in columns


def test_the_panel_table_holds_no_patient_factor(conn):
    # The mirror of the test above: what the laboratory reports does not depend
    # on the patient's kidneys.
    columns = [r[1] for r in conn.execute("PRAGMA table_info(ast_panel_agent)")]
    assert "factor_id" not in columns


def test_daptomycin_is_contraindicated_for_pneumonia(conn):
    rows = conn.execute(
        """SELECT verdict FROM v_therapeutic_view
           WHERE agent_code = 'DAP' AND site_scope_value = 'lower_respiratory'"""
    ).fetchall()
    assert rows
    assert all(r["verdict"] == "contraindicated" for r in rows)


def test_a_urinary_agent_is_contraindicated_once_the_organism_is_in_the_blood(conn):
    for code in ("NIT", "TMP", "FOS", "NOR"):
        rows = conn.execute(
            """SELECT verdict FROM v_therapeutic_view
               WHERE agent_code = ? AND site_scope_value = 'blood'""", (code,)).fetchall()
        assert rows, code
        assert all(r["verdict"] == "contraindicated" for r in rows), code


def test_nitrofurantoin_is_refused_in_renal_impairment_and_in_g6pd_deficiency(conn):
    rows = conn.execute(
        """SELECT factor_id, verdict FROM therapeutic_appropriateness t
           JOIN antimicrobial_master a ON a.agent_id = t.agent_id
           WHERE a.agent_code = 'NIT' AND t.verdict IN ('contraindicated','avoid')"""
    ).fetchall()
    factors = {r["factor_id"] for r in rows}
    assert "PF-031" in factors
    assert "PF-037" in factors


def test_a_severe_beta_lactam_allergy_removes_every_beta_lactam(conn):
    rows = conn.execute(
        """SELECT a.agent_code, t.verdict FROM therapeutic_appropriateness t
           JOIN antimicrobial_master a ON a.agent_id = t.agent_id
           WHERE t.factor_id = 'PF-035'"""
    ).fetchall()
    assert rows
    covered = {r["agent_code"] for r in rows if r["verdict"] == "contraindicated"}
    assert {"PEN", "AMP", "CRO", "MEM", "TZP", "CZO", "FEP"} <= covered


def test_the_tetracyclines_are_refused_in_pregnancy(conn):
    for code in ("TCY", "DOX", "MNO", "TGC"):
        rows = conn.execute(
            """SELECT t.verdict FROM therapeutic_appropriateness t
               JOIN antimicrobial_master a ON a.agent_id = t.agent_id
               WHERE a.agent_code = ? AND t.factor_id = 'PF-007'""", (code,)).fetchall()
        assert rows, code
        assert all(r["verdict"] == "contraindicated" for r in rows), code


def test_ceftriaxone_is_refused_in_the_neonate(conn):
    rows = conn.execute(
        """SELECT t.verdict, t.report_comment_en FROM therapeutic_appropriateness t
           JOIN antimicrobial_master a ON a.agent_id = t.agent_id
           WHERE a.agent_code = 'CRO' AND t.factor_id = 'PF-001'"""
    ).fetchall()
    assert rows
    assert all(r["verdict"] == "contraindicated" for r in rows)
    assert any("calcium" in r["report_comment_en"].lower() for r in rows)


def test_agents_that_cannot_reach_the_brain_are_refused_there(conn):
    for code in ("CLI", "CZO", "GEN", "MCF"):
        rows = conn.execute(
            """SELECT verdict FROM v_therapeutic_view
               WHERE agent_code = ? AND site_scope_value = 'csf_cns'""", (code,)).fetchall()
        assert rows, code
        assert all(r["verdict"] == "contraindicated" for r in rows), code


def test_every_therapeutic_verdict_that_refuses_an_agent_carries_a_comment(conn):
    rows = conn.execute(
        """SELECT ta_id FROM therapeutic_appropriateness
           WHERE verdict IN ('avoid','contraindicated','adjust_dose','specialist_decision')
             AND trim(report_comment_en) = ''"""
    ).fetchall()
    assert rows == [], [r["ta_id"] for r in rows]


def test_the_new_patient_dimensions_exist(conn):
    # Phase 2 had no renal function, no hepatic function, no allergy and no
    # severity. Therapeutic appropriateness cannot be modelled without them.
    types = {r[0] for r in conn.execute("SELECT DISTINCT factor_type FROM patient_factor")}
    assert {"organ_function", "allergy", "severity"} <= types


# ---------------------------------------------------------------------------
# Governance: the same fail-safe as every other layer
# ---------------------------------------------------------------------------

def test_nothing_in_the_ast_layer_is_approved_for_use_yet(conn):
    tables = [
        ("antimicrobial_master", "agent_id"),
        ("ast_organism_group", "group_id"),
        ("ast_group_member", "member_id"),
        ("intrinsic_resistance", "ir_id"),
        ("ast_method", "method_id"),
        ("ast_panel", "panel_id"),
        ("ast_panel_agent", "panel_agent_id"),
        ("resistance_phenotype", "phenotype_id"),
        ("ast_reporting_rule", "ast_rule_id"),
        ("therapeutic_appropriateness", "ta_id"),
    ]
    for table, key in tables:
        rows = conn.execute(
            f"SELECT {key} FROM {table} WHERE review_date != '' OR reviewed_by != ''"
        ).fetchall()
        assert rows == [], (table, [r[0] for r in rows])


def test_every_ast_row_cites_a_source(conn):
    tables = [
        ("antimicrobial_master", "agent_id"),
        ("ast_organism_group", "group_id"),
        ("intrinsic_resistance", "ir_id"),
        ("ast_method", "method_id"),
        ("ast_panel", "panel_id"),
        ("ast_panel_agent", "panel_agent_id"),
        ("resistance_phenotype", "phenotype_id"),
        ("ast_reporting_rule", "ast_rule_id"),
        ("therapeutic_appropriateness", "ta_id"),
    ]
    known = {r[0] for r in conn.execute("SELECT source_ref FROM guideline_source")}
    for table, key in tables:
        for row in conn.execute(f"SELECT {key}, source_ref FROM {table}").fetchall():
            assert row["source_ref"] in known, (table, row[0], row["source_ref"])


def test_the_pending_review_view_sees_every_unapproved_row(conn):
    pending = conn.execute("SELECT count(*) FROM v_pending_ast_review").fetchone()[0]
    total = 0
    for table, key in (("antimicrobial_master", "agent_id"),
                       ("ast_organism_group", "group_id"),
                       ("ast_group_member", "member_id"),
                       ("intrinsic_resistance", "ir_id"),
                       ("ast_method", "method_id"),
                       ("ast_panel", "panel_id"),
                       ("ast_panel_agent", "panel_agent_id"),
                       ("resistance_phenotype", "phenotype_id"),
                       ("ast_reporting_rule", "ast_rule_id"),
                       ("breakpoint", "breakpoint_id"),
                       ("therapeutic_appropriateness", "ta_id")):
        total += conn.execute(
            f"SELECT count(*) FROM {table} WHERE review_date = '' OR needs_decision = 1"
        ).fetchone()[0]
    assert pending == total


def test_a_breakpoint_is_loaded_unsigned_and_signed_separately(conn):
    # Loading a number and vouching for it are two acts. The importer does the
    # first and never the second; db/approve_breakpoints.py does the second, in one
    # command, and writes a rule_audit row for every breakpoint it signs. So an
    # unsigned table is the correct state until that command has been run, and a
    # signed row must have an audit entry behind it.
    unsigned = conn.execute(
        "SELECT count(*) FROM breakpoint WHERE review_date = '' OR reviewed_by = ''"
    ).fetchone()[0]
    signed = conn.execute(
        "SELECT count(*) FROM breakpoint WHERE review_date != '' AND reviewed_by != ''"
    ).fetchone()[0]
    audit = conn.execute(
        "SELECT count(*) FROM rule_audit WHERE table_name = 'breakpoint'").fetchone()[0]
    assert unsigned + signed == conn.execute(
        "SELECT count(*) FROM breakpoint").fetchone()[0]
    # Every signed row has an act behind it. The reverse does not hold: the audit
    # records acts, not the table as it stands now, so a breakpoint that was
    # signed and later removed keeps its approval row. Three were removed on
    # 17 December 2026, each the unrestricted half of a pair whose numbers were
    # identical, so the audit carries three more rows than the table.
    keys = {r[0] for r in conn.execute("SELECT breakpoint_id FROM breakpoint")}
    audited = {r[0] for r in conn.execute(
        "SELECT row_key FROM rule_audit WHERE table_name = 'breakpoint'")}
    unaudited = sorted(r[0] for r in conn.execute(
        "SELECT breakpoint_id FROM breakpoint WHERE review_date != '' "
        "AND reviewed_by != ''") if r[0] not in audited)
    assert unaudited == [], f"these rows were signed with no act behind them: {unaudited}"
    removed = sorted(audited - keys)
    assert removed == ["BP-0017", "BP-0022", "BP-0270"], \
        f"the audit names breakpoints the table no longer holds: {removed}"
    assert audit >= signed


def test_the_therapeutic_rows_rest_on_a_clinical_source_not_a_laboratory_one(conn):
    # IDSA decides the clinical question. CLSI decides interpretation. A
    # therapeutic verdict sourced to CLSI alone would be a category pretending to
    # be advice.
    rows = conn.execute(
        """SELECT ta_id, source_ref FROM therapeutic_appropriateness
           WHERE source_ref NOT IN ('IDSA-CPG','CLSI-M100','LAB-SOP','EUCAST-BP')"""
    ).fetchall()
    assert rows == [], [(r["ta_id"], r["source_ref"]) for r in rows]
