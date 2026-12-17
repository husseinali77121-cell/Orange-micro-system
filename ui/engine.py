"""The decision layer: what the knowledge base says about the case in hand.

Every function here answers one bench question by reading the reference database
and nothing else. None of them decide anything on their own: where the tables
are silent, the function returns nothing and the microbiologist is asked, which
is the same rule the rest of the project follows.
"""

from __future__ import annotations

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
    return out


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

    if specimen_group:
        site = [r for r in rows if r["site_scope_value"] in (specimen_group,)]
        if site:
            return site
    return [r for r in rows if r["site_scope_type"] == "all" or
            r["site_scope_value"] in ("*", specimen_group)] or rows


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


def interpret(bp: dict, raw_value: str) -> dict:
    """S / I / SDD / R for one measured value against one breakpoint row.

    Nothing is guessed. If the row has no number for the method that produced
    this value, the answer is 'undetermined' and the bench is told why, rather
    than a category being invented.
    """
    value = _num(raw_value)
    if value is None:
        return {"category": "undetermined", "why": "no numeric value entered"}

    disc = bp["method"] in ("disk_diffusion", "disk")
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

    if cat == "I":
        if not bp["has_i_category"]:
            return {"category": "undetermined",
                    "why": f"the value falls between S and R but {bp['breakpoint_id']} "
                           f"publishes no intermediate category"}
        meaning = bp["i_meaning"]
        if meaning == "susceptible_dose_dependent":
            cat = "SDD"
        elif meaning == "susceptible_increased_exposure":
            cat = "I (increased exposure)"
        elif meaning == "intermediate_or_sdd_not_distinguished_in_source":
            return {"category": "I?", "why": "the source does not say whether this is "
                                             "intermediate or dose dependent"}
    return {"category": cat, "why": f"{bp['table_ref']} ({bp['breakpoint_id']})"}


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
