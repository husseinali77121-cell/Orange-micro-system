"""The data fixes from the scientific review of 17 December 2026.

Each test here proves one fix was applied and does not come back. The rows that
were added carry no signature: signing them is the scientific officer's act, not
this program's, so they appear in the review page as waiting for one.

The last few tests are not about a single row. They pin a gap that is still open
and fail if it widens, so that a number nobody has decided yet cannot drift.
"""

import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from ui import db, engine  # noqa: E402


@pytest.fixture(scope="module")
def ref():
    return db.reference()


# ---------------------------------------------------------------------------
# F-01 — gentamicin against Pseudomonas aeruginosa
# ---------------------------------------------------------------------------

def test_f01_gentamicin_is_suppressed_on_the_pseudomonas_panel(ref):
    row = db.one(ref, "SELECT * FROM ast_panel_agent WHERE panel_agent_id = 'PA-051'")
    assert (row["panel_id"], row["agent_id"]) == ("P-004", "AB-024")
    assert row["report_mode"] == "suppress"
    assert "withdrew" in row["report_comment_en"]


def test_f01_no_breakpoint_is_substituted_from_another_group(ref):
    """CLSI withdrew these breakpoints, so the correct answer is no category at
    all. The engine must not reach for the group's rows instead."""
    assert engine.breakpoints_for(ref, "ORG-051", "AB-024") == []
    assert engine.breakpoints_for(ref, "ORG-051", "AB-024",
                                  method="broth_microdilution") == []


def test_f01_an_explicit_rule_holds_the_agent_off_the_report(ref):
    rule = db.one(ref, "SELECT * FROM ast_reporting_rule WHERE ast_rule_id = 'AR-038'")
    assert rule is not None, "AR-038 was not added"
    assert rule["action"] == "force_not_reported"
    assert rule["action_target"] == "AB-024"
    assert rule["scope_value"] == "ORG-051"


# ---------------------------------------------------------------------------
# F-03 / F-04 — two specimens that cannot be taken again
# ---------------------------------------------------------------------------

def test_f03_a_refrigerated_blood_culture_is_processed(ref):
    row = db.one(ref, "SELECT * FROM acceptance_rules WHERE rule_id = 'AR-026'")
    assert row["decision"] == "conditional"
    assert row["severity"] != "blocking"
    assert row["recollect_required"] == 0 or str(row["recollect_required"]) == "0"
    assert "refrigerated" in row["report_comment_en"].lower()
    assert "does not exclude bacteraemia" in row["report_comment_en"]


def test_f04_a_specimen_kept_is_not_also_stopped_for_its_handling(ref):
    """A rule that says to process the specimen and add a comment must not also
    carry a severity that stops the report. Safety is the one exception: there
    the bench carries on under containment while release genuinely waits for the
    scientific officer, so those rules are listed by id in the test below."""
    bad = [r["rule_id"] for r in db.rows(ref, "SELECT * FROM acceptance_rules")
           if r["decision"] == "conditional" and r["severity"] == "blocking"
           and r["rule_category"] != "safety"]
    assert bad == [], f"a rule says process with a comment and stop at once: {bad}"


def test_f04_the_safety_rule_that_still_stops_the_report_is_the_known_one(ref):
    """AR-021 is the only rule left that both keeps the specimen and stops the
    report. It is deliberate, and it is still flagged as waiting for a decision.
    If another one appears, somebody has to say whether it was meant."""
    both = sorted(r["rule_id"] for r in db.rows(ref, "SELECT * FROM acceptance_rules")
                  if r["decision"] == "conditional" and r["severity"] == "blocking")
    assert both == ["AR-021"], both
    assert db.one(ref, "SELECT * FROM acceptance_rules WHERE rule_id='AR-021'")["needs_decision"] == 1


def test_f04_a_refrigerated_specimen_is_processed_rather_than_refused(ref):
    """F-03 and F-04 together: cooling spoils recovery, it does not make the
    specimen the wrong specimen, so a cooled blood set or CSF is cultured with a
    comment on it."""
    for rule_id in ("AR-026", "AR-029"):
        row = db.one(ref, "SELECT * FROM acceptance_rules WHERE rule_id=?", (rule_id,))
        assert row["decision"] == "conditional", rule_id
        assert row["severity"] == "warning", rule_id
        assert row["recollect_required"] == 0, rule_id
        assert row["report_comment_en"].strip(), rule_id


def test_f04_no_csf_rule_refuses_the_specimen(ref):
    """This pinned AR-032 while the laboratory had not decided it. It has since:
    bag fluid is cultured with a caveat on the report, because a spinal tap
    cannot be taken again. So no rule on this specimen refuses it now, and the
    caveat itself is tested in tests/test_seven_questions.py."""
    refuse = sorted(r["rule_id"] for r in
                    db.rows(ref, "SELECT * FROM acceptance_rules WHERE scope_value='csf_cns'")
                    if r["decision"] == "reject")
    assert refuse == [], refuse


# ---------------------------------------------------------------------------
# F-06 / F-07 — the control strains a screen cannot do without
# ---------------------------------------------------------------------------

def test_f06_the_inhibitor_control_strain_is_scheduled(ref):
    row = db.one(ref, "SELECT * FROM qc_schedule WHERE qc_id = 'QC-0213'")
    assert row is not None, "QC-0213 was not added"
    assert "ATCC 35218" in row["strain_designation"]
    assert row["target_id"] == "ASM-001"
    assert row["frequency"] == "each_run"


def test_f07_the_resistant_enterococcus_control_is_scheduled(ref):
    row = db.one(ref, "SELECT * FROM qc_schedule WHERE qc_id = 'QC-0214'")
    assert row is not None, "QC-0214 was not added"
    assert "ATCC 51299" in row["strain_designation"]
    assert row["target_id"] == "ASM-009"


def test_nothing_added_today_was_signed_in_anybody_s_name(ref):
    """A signature is the scientific officer's act. These rows wait for one."""
    for table, column, key in (("ast_reporting_rule", "ast_rule_id", "AR-038"),
                               ("qc_schedule", "qc_id", "QC-0213"),
                               ("qc_schedule", "qc_id", "QC-0214")):
        row = db.one(ref, f"SELECT * FROM {table} WHERE {column} = ?", (key,))
        assert row["review_date"].strip() == "" and row["reviewed_by"].strip() == "", \
            f"{key} was signed by this program rather than by a person"


# ---------------------------------------------------------------------------
# F-09 / F-10 / F-11 / F-12 / F-13
# ---------------------------------------------------------------------------

def test_f09_intrinsic_resistance_has_no_duplicate_scope(ref):
    seen, dup = {}, []
    for r in db.rows(ref, "SELECT * FROM intrinsic_resistance"):
        key = (r["organism_scope_type"], r["organism_scope_value"],
               r["agent_scope_type"], r["agent_scope_value"])
        if key in seen:
            dup.append(f"{r['ir_id']} duplicates {seen[key]}")
        seen[key] = r["ir_id"]
    assert dup == [], str(dup)


def test_f10_a_rationale_does_not_make_the_organism_the_agent(ref):
    for ir in ("IR-077", "IR-078"):
        text = db.one(ref, "SELECT rationale_en FROM intrinsic_resistance WHERE ir_id = ?",
                      (ir,))["rationale_en"]
        assert "has no activity against Pseudomonas" not in text, ir
        assert "has no antipseudomonal activity" not in text, ir
    serratia = db.one(ref, "SELECT rationale_en FROM intrinsic_resistance "
                           "WHERE ir_id = 'IR-071'")["rationale_en"]
    assert "Proteus" not in serratia, "the Serratia row still speaks about other organisms"


def test_f11_the_only_repeated_breakpoint_keys_are_the_cefuroxime_routes(ref):
    """Three pairs that differed only by a note were removed. What is left is
    cefuroxime, where the two rows really do differ - oral against parenteral -
    and the difference is written in free text that no engine can read. That is
    F-14, and it waits on the laboratory deciding which route it reports."""
    seen, dup = {}, []
    for r in db.rows(ref, "SELECT * FROM breakpoint"):
        key = (r["group_id"], r["organism_id"], r["agent_id"], r["method"],
               r["site_scope_type"], r["site_scope_value"])
        if key in seen:
            dup.append(r["breakpoint_id"])
        seen[key] = r["breakpoint_id"]
    assert sorted(dup) == ["BP-0246", "BP-0662", "BP-0896"], \
        f"the repeated breakpoint keys have changed: {sorted(dup)}"


def test_f12_the_penicillin_comment_claims_only_what_is_published(ref):
    text = db.one(ref, "SELECT report_comment_en FROM ast_reporting_rule "
                       "WHERE ast_rule_id = 'AR-034'")["report_comment_en"]
    assert "never been described" not in text
    assert "Streptococcus pyogenes" in text


def test_f13_the_urinary_agents_carry_the_site_caveat(ref):
    text = db.one(ref, "SELECT report_comment_en FROM ast_reporting_rule "
                       "WHERE ast_rule_id = 'AR-019'")["report_comment_en"]
    assert "pyelonephritis" in text


# ---------------------------------------------------------------------------
# The gaps that are still open. These pin a number nobody has decided yet.
# ---------------------------------------------------------------------------

def test_a_breakpoint_published_for_one_site_answers_for_no_other(ref):
    """Where every row for an organism, agent and method names a site, a
    specimen from another site has no breakpoint at all, and the reading is not
    interpreted. Fosfomycin read by disc against E. faecalis is the one in the
    data: it is published for urinary isolates only."""
    rows = db.rows(ref, """SELECT organism_id, agent_id, method FROM breakpoint
                           WHERE site_scope_type <> 'all'
                             AND ifnull(site_scope_value, '') NOT IN ('', '*')
                           GROUP BY organism_id, agent_id, method""")
    assert rows, "the data no longer carries a site restricted breakpoint"
    for r in rows:
        here = engine.breakpoints_for(ref, r["organism_id"], r["agent_id"], r["method"],
                                      specimen_group="blood")
        for bp in here:
            assert bp["site_scope_type"] == "all" or (bp["site_scope_value"] or "") in ("", "*"), \
                f"{bp['breakpoint_id']} is written for {bp['site_scope_value']} and was " \
                f"handed to a blood isolate"


def test_the_methods_without_a_named_control_strain_are_the_known_five(ref):
    """Four of these carry a placeholder instead of a strain and need the table
    in M100 opened; the fifth is referred out, so the control is the referral
    laboratory's. If a sixth appears, a method lost its control."""
    bad = []
    for m in db.rows(ref, "SELECT method_id FROM ast_method"):
        rows = db.rows(ref, "SELECT * FROM qc_schedule WHERE target_type = 'ast_method' "
                            "AND target_id = ?", (m["method_id"],))
        if not any("ATCC" in r["strain_designation"] for r in rows):
            bad.append(m["method_id"])
    assert sorted(bad) == ["ASM-005", "ASM-006", "ASM-007", "ASM-017", "ASM-023"], \
        f"the methods without a named control strain have changed: {sorted(bad)}"


def test_the_number_of_agents_offered_without_a_breakpoint_does_not_grow(ref):
    """An agent on a panel for an organism with no breakpoint should be
    suppressed or held off the report by a rule. 360 organism and agent pairs
    are neither, across 78 panel agents. Which of them to suppress, and which
    need a breakpoint entered, is the laboratory's decision; until it is made
    this number must not grow."""
    panels = {p["panel_id"]: p["group_id"] for p in db.rows(ref, "SELECT * FROM ast_panel")}
    forced = {(r["scope_value"], r["action_target"]) for r in db.rows(
        ref, "SELECT * FROM ast_reporting_rule WHERE action = 'force_not_reported'")}
    members = {}
    for group in set(panels.values()):
        members[group] = [m["organism_id"] for m in db.rows(
            ref, "SELECT organism_id FROM ast_group_member WHERE group_id = ?", (group,))]
    loose = 0
    for pa in db.rows(ref, "SELECT * FROM ast_panel_agent"):
        for organism in members.get(panels.get(pa["panel_id"], ""), []):
            if engine.breakpoints_for(ref, organism, pa["agent_id"]):
                continue
            if pa["report_mode"] == "suppress" or (organism, pa["agent_id"]) in forced:
                continue
            loose += 1
    # 361 since fosfomycin against Enterococcus faecalis was scoped to urine,
    # which is where it is published: the one pair that moved was being given a
    # urinary breakpoint on a panel for another site, so uninterpretable is the
    # true state of it and not a loss.
    assert loose <= 361, f"{loose} pairs are offered with no breakpoint, up from 361"


@pytest.mark.xfail(strict=True, reason="D-01 and D-02 wait on the laboratory: no call "
                                       "window and no contact are recorded on any of the "
                                       "40 critical result rules. When they are filled "
                                       "this test passes - delete this marker then.")
def test_every_critical_result_has_a_call_window_and_somebody_to_call(ref):
    """Without a time and a person there is no critical value layer at all,
    however correct every other rule is."""
    for c in db.rows(ref, "SELECT * FROM critical_result"):
        assert c["call_within_min"].strip() != "", c["crit_id"]
        assert "placeholder" not in c["call_whom_en"].lower(), c["crit_id"]


# ---------------------------------------------------------------------------
# What was deliberately not applied on 17 December 2026
# ---------------------------------------------------------------------------
#
# Each of these needs either a published table in front of the person making the
# change, or a decision that belongs to the laboratory. None of them is a
# programming question, so none was guessed at here.
#
#   F-02  Amikacin against Pseudomonas is not restricted to urine isolates. The
#         mechanism for the restriction already works in seven other rows, so
#         this is one field in two rows - but which isolates it covers has to be
#         read off the table, not inferred.
#   F-05  The premise does not hold in this build. QC-0093 already names both
#         ATCC 25923 and ATCC 29213 for ASM-008. The real gap is the five AST
#         methods with no named control strain, pinned by the test above.
#   F-08  The control strains for the modified carbapenem inactivation method.
#   F-14  Cefuroxime is published separately for the oral and the parenteral
#         route, and the breakpoint table has no column for the route, so three
#         pairs of rows share a key. Until the column exists the engine asks
#         which of the two applies rather than choosing one.
#   D-01 to D-08  The call-back window, who is called, the behaviour of SDD, the
#         EUCAST import, and which release gates may never be overridden. These
#         are written up in the scientific review and wait on the laboratory.
