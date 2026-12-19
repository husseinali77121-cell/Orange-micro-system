"""The decision layer: what the knowledge base says about the case in hand.

Every function here answers one bench question by reading the reference database
and nothing else. None of them decide anything on their own: where the tables
are silent, the function returns nothing and the microbiologist is asked, which
is the same rule the rest of the project follows.
"""

from __future__ import annotations

import re

from . import db


# ---------------------------------------------------------------- specimen ---

def specimen(con, specimen_id: str) -> dict | None:
    return db.one(con, "SELECT * FROM specimen_master WHERE specimen_id = ?", (specimen_id,))


def specimens(con) -> list:
    return db.rows(con, """SELECT specimen_id, specimen_code, name_en, name_ar,
                                  specimen_group, site_sterility, stat_priority
                           FROM specimen_master ORDER BY specimen_group, name_en""")


def collection_methods(con, specimen_id: str) -> list:
    return db.rows(con, """SELECT m.method_id, m.method_name_en, m.method_name_ar,
                                  scm.is_default, scm.acceptability
                           FROM specimen_collection_method scm
                           JOIN collection_methods m USING (method_id)
                           WHERE scm.specimen_id = ?
                           ORDER BY scm.is_default DESC, m.method_name_en""", (specimen_id,))


def patient_factors(con) -> list:
    return db.rows(con, """SELECT factor_id, factor_type, name_en, name_ar
                           FROM patient_factor ORDER BY factor_type, name_en""")


def acceptance_rules(con, spec: dict) -> list:
    """Every acceptance rule that applies to this specimen, widest scope first."""
    return db.rows(con, """
        SELECT * FROM acceptance_rules
        WHERE (scope_type = 'all')
           OR (scope_type = 'group'    AND scope_value = ?)
           OR (scope_type = 'specimen' AND scope_value = ?)
        ORDER BY CASE scope_type WHEN 'all' THEN 0 WHEN 'group' THEN 1 ELSE 2 END,
                 severity DESC, rule_id""",
        (spec["specimen_group"], spec["specimen_id"]))


# ----------------------------------------------------------------- culture ---

def culture_plans(con, spec: dict, method_id: str = "", factors: list | None = None) -> list:
    """The culture plans this specimen earns.

    Three scopes, as the schema defines them: a flag plan (anaerobic, AFB,
    fungal) only ever applies when the specimen itself carries that flag, which
    is the safety guarantee that stops an anaerobic or mycobacterial plate from
    being set up on a specimen that cannot support one.
    """
    factors = factors or []
    out = []
    for plan in db.rows(con, "SELECT * FROM culture_plan ORDER BY plan_id"):
        st, sv = plan["scope_type"], plan["scope_value"]
        if st == "specimen" and sv != spec["specimen_id"]:
            continue
        if st == "group" and sv != spec["specimen_group"]:
            continue
        if st == "flag" and str(spec.get(sv, 0)) != "1":
            continue
        if plan["method_scope"] not in ("*", "", method_id):
            continue
        if plan["factor_scope"] not in ("*", "") and plan["factor_scope"] not in factors:
            continue
        out.append(plan)
    rank = {"flag": 0, "group": 1, "specimen": 2}
    out.sort(key=lambda p: (rank.get(p["scope_type"], 3), p["plan_id"]))

    # plan_action was stored and never read, so a plan written to stand in place
    # of the general one was listed beside it: urine for mycobacterial culture
    # also set up the routine quantitative urine plates, and a nail clipping for
    # onychomycosis three bacterial plates. A replacing plan takes the place of
    # the set_up plans written at a broader scope. Plates a flag plan adds are
    # additions to whatever is set up, so they stay, and a process_only plan
    # carries handling instructions rather than plates and stays too.
    replacing = [p for p in out if p["plan_action"] == "replace"]
    if replacing:
        narrowest = max(rank.get(p["scope_type"], 3) for p in replacing)
        out = [p for p in out if p["plan_action"] != "set_up"
               or rank.get(p["scope_type"], 3) > narrowest]
    return out


def plan_media(con, plan_id: str) -> list:
    return db.rows(con, """
        SELECT cpm.*, m.media_code, m.name_en AS media_name_en, m.name_ar AS media_name_ar,
               m.media_class, m.atmosphere AS media_atmosphere, m.lab_available,
               p.name_en AS protocol_name, p.atmosphere, p.temp_c, p.first_read_h,
               p.read_schedule, p.max_duration_h, p.discard_rule
        FROM culture_plan_media cpm
        JOIN culture_media_master m USING (media_id)
        LEFT JOIN incubation_protocol p ON p.protocol_id = cpm.protocol_id
        WHERE cpm.plan_id = ?
        ORDER BY cpm.mandatory DESC, m.name_en""", (plan_id,))


def growth_rules(con, spec: dict) -> list:
    return db.rows(con, """
        SELECT * FROM growth_interpretation_rule
        WHERE (scope_type = 'all')
           OR (scope_type = 'group'    AND scope_value = ?)
           OR (scope_type = 'specimen' AND scope_value = ?)
        ORDER BY CASE scope_type WHEN 'specimen' THEN 0 WHEN 'group' THEN 1 ELSE 2 END,
                 rule_id""",
        (spec["specimen_group"], spec["specimen_id"]))


# ---------------------------------------------------------- identification ---

def entry_points(con) -> list:
    return db.rows(con, """SELECT e.*, t.name_en FROM identification_entry e
                           LEFT JOIN (SELECT DISTINCT tree_id, '' AS name_en
                                      FROM identification_node) t USING (tree_id)
                           ORDER BY e.gram_reaction, e.morphology""")


def entry_for(con, gram: str, morphology: str) -> list:
    return db.rows(con, """SELECT * FROM identification_entry
                           WHERE gram_reaction = ? AND morphology = ?""",
                   (gram, morphology))


def node(con, node_id: str) -> dict | None:
    return db.one(con, "SELECT * FROM v_identification_step WHERE node_id = ?", (node_id,))


def node_children(con, node_id: str) -> list:
    return db.rows(con, """SELECT * FROM v_identification_step
                           WHERE parent_node_id = ? ORDER BY entry_result""", (node_id,))


def test(con, test_id: str) -> dict | None:
    return db.one(con, "SELECT * FROM identification_test WHERE test_id = ?", (test_id,))


def high_risk(con, organism_id: str) -> dict | None:
    return db.one(con, "SELECT * FROM high_risk_organism WHERE organism_id = ?", (organism_id,))


def organism(con, organism_id: str) -> dict | None:
    return db.one(con, "SELECT * FROM organism_master WHERE organism_id = ?", (organism_id,))


def plausibility(con, organism_id: str, specimen_group: str) -> dict | None:
    return db.one(con, """SELECT * FROM organism_site_plausibility
                          WHERE organism_id = ? AND scope_value IN (?, '*')
                          ORDER BY scope_value DESC LIMIT 1""",
                  (organism_id, specimen_group))


# ------------------------------------------------------------------- AST -----

def panel_for(con, organism_id: str, specimen_group: str = "") -> list:
    """The agents this organism's panel offers, with the site scope applied."""
    agents = db.rows(con, """SELECT * FROM v_organism_panel WHERE organism_id = ?
                             ORDER BY CASE tier WHEN 'primary' THEN 0
                                                WHEN 'secondary' THEN 1
                                                WHEN 'supplemental' THEN 2 ELSE 3 END,
                                      agent_name_en""", (organism_id,))
    out = []
    for a in agents:
        if a["site_scope_type"] == "group" and specimen_group and \
                a["site_scope_value"] not in (specimen_group, "*"):
            continue
        if a["urinary_only"] == 1 and specimen_group and specimen_group != "urine":
            continue
        out.append(a)
    # An organism can sit under an "all sites" panel and a site-specific one
    # (urine) that both carry the same agent. The bench sees one agent once, and
    # the site-specific row wins because it is the more specific statement.
    best: dict = {}
    for a in out:
        seen = best.get(a["agent_id"])
        if seen is None or (seen["site_scope_type"] == "all" and a["site_scope_type"] != "all"):
            best[a["agent_id"]] = a
    return [a for a in out if best[a["agent_id"]] is a]


def intrinsic_for(con, organism_id: str) -> list:
    return db.rows(con, "SELECT * FROM v_organism_intrinsic_resistance WHERE organism_id = ?",
                   (organism_id,))


def ast_methods(con, group_id: str) -> list:
    return db.rows(con, "SELECT * FROM ast_method WHERE group_id = ?", (group_id,))


def breakpoints_for(con, organism_id: str, agent_id: str, method: str = "",
                    specimen_group: str = "") -> list:
    sql = """SELECT b.*, g.name_en AS group_name
             FROM breakpoint b LEFT JOIN ast_organism_group g USING (group_id)
             WHERE b.agent_id = ?
               AND (b.organism_id = ?
                    OR ((b.organism_id IS NULL OR b.organism_id = '') AND b.group_id IN
                        (SELECT group_id FROM ast_group_member WHERE organism_id = ?)))"""
    params = [agent_id, organism_id, organism_id]
    if method:
        sql += " AND b.method = ?"
        params.append(method)
    rows = db.rows(con, sql, params)

    # IDSA, then CLSI, then EUCAST: the order is data in reference_hierarchy and
    # it decides which row is used when two sources both publish a breakpoint.
    # It was stored and not obeyed until now.
    order = {r["source_ref"]: r["precedence"] for r in db.rows(
        con, "SELECT source_ref, precedence FROM reference_hierarchy")}
    rows.sort(key=lambda r: order.get(r["source_ref"], 99))

    general = [r for r in rows if _site_is_general(r)]
    if specimen_group:
        here = [r for r in rows if not _site_is_general(r)
                and r["site_scope_value"] == specimen_group]
        if here:
            return here
    # A row written for one site does not answer for another. Fosfomycin against
    # E. faecalis, for instance, is published for urinary isolates only, and the
    # earlier fallback handed that row to a blood isolate as well. Where nothing
    # general exists, the caller gets nothing and must leave the agent
    # uninterpreted: a missing breakpoint stops interpretation, it does not
    # borrow one.
    return general


def _site_is_general(row) -> bool:
    """True when the row is written for every site rather than for one of them."""
    return row["site_scope_type"] == "all" or row["site_scope_value"] in ("*", "", None)


def breakpoint_sites(con, organism_id: str, agent_id: str, method: str = "") -> list:
    """The sites this agent has a breakpoint for, when it has one for some sites only.

    Empty when the agent has a breakpoint for every site, or none at all. It is
    what the bench is told when breakpoints_for() comes back empty, so the
    reason reads 'published for urine only' and not 'no breakpoint'.
    """
    sql = """SELECT DISTINCT b.site_scope_value AS site
             FROM breakpoint b
             WHERE b.agent_id = ?
               AND (b.organism_id = ?
                    OR ((b.organism_id IS NULL OR b.organism_id = '') AND b.group_id IN
                        (SELECT group_id FROM ast_group_member WHERE organism_id = ?)))
               AND b.site_scope_type <> 'all'
               AND ifnull(b.site_scope_value, '') NOT IN ('', '*')"""
    params = [agent_id, organism_id, organism_id]
    if method:
        sql += " AND b.method = ?"
        params.append(method)
    return [r["site"] for r in db.rows(con, sql, params)]


def distinct_breakpoints(rows: list) -> list:
    """One row per distinct reading of the same agent, in the order given.

    Cefuroxime carries an oral and a parenteral breakpoint for the same
    organism and method, and a zone of 20 mm is resistant by the oral row and
    susceptible by the parenteral one. The page used to read rows[0] and the
    route was never asked, so half of those reports were wrong with nothing to
    show for it. Rows whose numbers are identical, and differ only in a note
    that narrows them, collapse to one: there is nothing to choose between.
    """
    seen, out = set(), []
    for r in rows:
        key = (r["method"], r["mic_s_max"], r["mic_r_min"], r["zone_s_min"],
               r["zone_r_max"], r["i_low"], r["i_high"], r["i_meaning"],
               bool(r["has_i_category"]))
        if key in seen:
            continue
        seen.add(key)
        out.append(r)
    return out


def _num(value: str):
    """A breakpoint number, or None. Combination ratios keep their first part."""
    if value is None:
        return None
    v = str(value).strip().replace("≤", "").replace("≥", "").replace("<", "").replace(">", "")
    if not v:
        return None
    if "/" in v:
        v = v.split("/")[0]
    try:
        return float(v)
    except ValueError:
        return None


_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩٫٬", "0123456789.,")
_ENTRY = re.compile(r"^(<=|>=|≤|≥|<|>|=)?\s*(\d*\.?\d+)\s*(?:/\s*\d*\.?\d+)?$")


def _entry(raw) -> tuple:
    """(operator, number) for a value as the bench types it, or ("", None).

    The operator is one of "", "<", "<=", ">", ">=". A value such as ">32" is a
    limit, not a measurement, and it used to lose its sign: the engine read it
    as 32, so ">0.25" came out susceptible against a susceptible breakpoint of
    0.25, and "<=0.25" and ">=8" were not read at all because only the single
    characters were stripped. A decimal comma and Arabic-Indic digits are read
    as what they are, since the bench types on an Arabic keyboard.
    """
    text = str(raw or "").strip().translate(_ARABIC_DIGITS).replace(",", ".")
    m = _ENTRY.match(text)
    if not m:
        return "", None
    op = {"≤": "<=", "≥": ">=", "=": "", None: ""}.get(m.group(1), m.group(1))
    return op, float(m.group(2))


def interpret(bp: dict, raw_value: str) -> dict:
    """S / I / SDD / R for one measured value against one breakpoint row.

    Nothing is guessed. If the row has no number for the method that produced
    this value, the answer is 'undetermined' and the bench is told why, rather
    than a category being invented.

    A value typed with a sign (">32", "<=0.25") is a limit. It settles the
    category only when every value on its side of the limit gives the same one;
    otherwise the answer is 'undetermined' and the bench is asked for the
    measured value.
    """
    op, value = _entry(raw_value)
    if value is None:
        return {"category": "undetermined", "why": "no numeric value entered"}
    result = _interpret_number(bp, value)
    if not op:
        return result
    disc = bp["method"] in ("disk_diffusion", "disk")
    upper = op in ("<", "<=")          # the true value lies at or below the number
    # A zone is larger for a more susceptible organism, an MIC smaller, so a
    # limit that points down is only sure of S for an MIC and of R for a zone.
    sure = "S" if upper != disc else "R"
    if result["category"] == sure:
        return dict(result, why=f"entered as a limit ({op}{value:g}); " + result["why"])
    if result["category"] == "undetermined":
        return result
    where = "at or below" if upper else "at or above"
    return {"category": "undetermined",
            "why": f"{op}{value:g} only says the true value is {where} {value:g}, which "
                   f"does not settle S, I or R for {bp['breakpoint_id']}; enter the "
                   f"measured value or the end-point of the dilution series"}


def _interpret_number(bp: dict, value: float) -> dict:
    """The category of one number against one breakpoint row."""
    disc = bp["method"] in ("disk_diffusion", "disk")
    note = ""
    if disc:
        s_min, r_max = _num(bp["zone_s_min"]), _num(bp["zone_r_max"])
        if s_min is None and r_max is None:
            return {"category": "undetermined",
                    "why": f"{bp['breakpoint_id']} carries no zone diameter"}
        if s_min is not None and value >= s_min:
            cat = "S"
        elif r_max is not None and value <= r_max:
            cat = "R"
        else:
            cat = "I"
        both_sides = s_min is not None and r_max is not None
        if s_min is None:
            note = "no susceptible zone is published for this agent"
        elif r_max is None:
            note = "no resistant zone is published for this agent"
    else:
        s_max, r_min = _num(bp["mic_s_max"]), _num(bp["mic_r_min"])
        if s_max is None and r_min is None:
            return {"category": "undetermined",
                    "why": f"{bp['breakpoint_id']} carries no MIC value"}
        if s_max is not None and value <= s_max:
            cat = "S"
        elif r_min is not None and value >= r_min:
            cat = "R"
        else:
            cat = "I"
        both_sides = s_max is not None and r_min is not None
        if s_max is None:
            note = "no susceptible MIC is published for this agent"
        elif r_min is None:
            note = "no resistant MIC is published for this agent"

    if cat == "I":
        if not bp["has_i_category"]:
            return {"category": "undetermined",
                    "why": f"the value falls between S and R but {bp['breakpoint_id']} "
                           f"publishes no intermediate category"}
        # The published range was stored in i_low/i_high and never read: the
        # category was reached by elimination, so anything that was not S and
        # not R became I even when the source puts it outside the intermediate
        # range. A value that sits outside it is a reading that is not on the
        # dilution series, and it is not this engine's to round: every MIC in
        # this build is read by broth microdilution or agar dilution, where the
        # MIC is by definition one of the concentrations tested, so a value off
        # the series is a reading or an entry to check and not a number to move
        # to the next tube.
        #
        # Where the row publishes only one cut-off the band is open on the other
        # side, and it was checked as though it were closed on both. Colistin
        # publishes no susceptible category at all: its band is "2" and anything
        # at or below 2 is intermediate, 0.5 included, so a closed check would
        # have refused the lowest and safest readings there are. The open side
        # is the side with no cut-off, and for a zone it is the other way round,
        # because a zone grows as the organism becomes more susceptible.
        low, high = _num(bp["i_low"]), _num(bp["i_high"])
        if low is None or high is None:
            if both_sides:
                return {"category": "undetermined",
                        "why": f"{bp['breakpoint_id']} states an intermediate category "
                               f"but no intermediate range, so the value between the "
                               f"susceptible and resistant cut-offs cannot be placed"}
        else:
            if disc:
                floor = low if s_min is not None or r_max is None else None
                ceiling = high if r_max is not None or s_min is None else None
            else:
                floor = low if s_max is not None else None
                ceiling = high if r_min is not None else None
            below = floor is not None and value < floor
            above = ceiling is not None and value > ceiling
            if below or above:
                band = bp["i_range"] or f"{low:g}-{high:g}"
                edge = ("the published intermediate range is open below it"
                        if floor is None else
                        "the published intermediate range is open above it"
                        if ceiling is None else "")
                reading = ("zone" if disc else "dilution series")
                why = (f"{value:g} falls between the susceptible and resistant cut-offs "
                       f"but outside the published intermediate range {band}")
                if edge:
                    why += f", and {edge}"
                return {"category": "undetermined",
                        "why": why + f"; check the reading against the {reading} before "
                                     f"it is interpreted"}
        meaning = bp["i_meaning"]
        if meaning == "susceptible_dose_dependent":
            cat = "SDD"
        elif meaning == "susceptible_increased_exposure":
            cat = "I (increased exposure)"
        elif meaning == "intermediate_or_sdd_not_distinguished_in_source":
            return {"category": "I?", "why": "the source does not say whether this is "
                                             "intermediate or dose dependent"}
    why = f"{bp['table_ref']} ({bp['breakpoint_id']})"
    if note and cat != "S":
        why = f"{note}; {why}"
    return {"category": cat, "why": why}


def reporting_rules(con, organism_id: str, group_id: str = "",
                    specimen_group: str = "") -> list:
    return db.rows(con, """SELECT * FROM ast_reporting_rule
                           WHERE (scope_type = 'all')
                              OR (scope_type = 'organism'       AND scope_value = ?)
                              OR (scope_type = 'group'          AND scope_value = ?)
                              OR (scope_type = 'specimen_group' AND scope_value = ?)
                           ORDER BY CASE scope_type WHEN 'organism' THEN 0
                                                    WHEN 'group' THEN 1
                                                    WHEN 'specimen_group' THEN 2
                                                    ELSE 3 END, ast_rule_id""",
                   (organism_id, group_id, specimen_group))


def therapeutic(con, agent_id: str, specimen_group: str, factors: list) -> list:
    """What the patient's own dimensions say about an agent. Never the organism."""
    if not factors:
        return []
    marks = ",".join("?" * len(factors))
    return db.rows(con, f"""SELECT * FROM v_therapeutic_view
                            WHERE agent_id = ?
                              AND (site_scope_value IN (?, '*') OR site_scope_type = 'all')
                              AND factor_id IN ({marks})""",
                   [agent_id, specimen_group, *factors])
