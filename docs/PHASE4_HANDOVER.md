> **Status: phase 4 is built (2026-12-17).** This note is kept as the brief it was.
> What it asked for exists: `antimicrobial_master`, `intrinsic_resistance`,
> `ast_organism_group` and `ast_group_member`, `ast_method`, `ast_panel` and
> `ast_panel_agent`, `resistance_phenotype`, `ast_reporting_rule`, `breakpoint`
> (structure only, and empty) and `therapeutic_appropriateness`. The two
> principles are enforced by tests rather than by intention. What this note said
> phase 3 left open is still open, and the full list is in `HANDOVER.md` and in
> `review/ast_open_questions.md`. The next brief is `docs/PHASE5_HANDOVER.md`.

# What phase 4 needs from the identification layer

Phase 4 is the AST Intelligence Engine. This note records what it can rely on
from phases 1 to 3 and what phase 3 deliberately did not settle.

## The two principles phase 4 exists to enforce

The project plan states them and nothing in phases 1 to 3 has implemented them,
because both are susceptibility questions:

1. **An agent that may be tested and reported in the laboratory is not the same
   thing as an agent that is appropriate for this patient.** Phase 4 needs two
   separate tables, not one: what the laboratory tests and reports for an
   organism and specimen type, and what is therapeutically appropriate given the
   site, age, pregnancy, allergy, renal and hepatic function and severity.
   Collapsing them into one table is the single commonest way a system of this
   kind causes harm.
2. **No agent is suggested from the organism name alone.** The site of infection
   is already in `specimen_master` and `specimen_source_master`, the patient
   factors are in `patient_factor`, and whether the isolate is even worth
   treating is in `organism_site_plausibility`. Phase 4 must read all four.

## Keys phase 4 should join on

| Key | Table | Use in phase 4 |
|---|---|---|
| `organism_id` | `organism_master` | The spine of every susceptibility rule. Intrinsic resistance is a property of the organism and belongs beside it. |
| `plausibility_id` | `organism_site_plausibility` | `ast_rule` already says yes, no or conditional for each organism and site. Phase 4 must honour it: an organism the reporting rule suppresses must not reach a susceptibility panel. |
| `specimen_id` and `source_id` | phase 1 | Site of infection, which decides breakpoints for some agents and the whole reporting set for others such as urinary agents. |
| `factor_id` | `patient_factor` | Pregnancy, age band, renal function and allergy are already modelled and must not be modelled again. |
| `rule_id` | `growth_interpretation_rule` | A result below a threshold or called a contaminant must not generate a susceptibility report at all. |

## Fields phase 3 wrote with phase 4 in mind

- `organism_master.notes` records intrinsic resistance in prose for several
  organisms: Serratia and colistin, Stenotrophomonas and carbapenems, Morganella,
  Erysipelothrix and vancomycin, Pichia kudriavzevii and fluconazole. Every one
  of those should become a row in an `intrinsic_resistance` table keyed on
  `organism_id`, not a sentence a human has to read.
- `organism_site_plausibility.report_comment_en` already carries the comments that
  must appear beside a susceptibility result, including the AmpC derepression
  warning on Enterobacter and the haemolytic uraemic syndrome warning on
  Escherichia coli O157.
- `high_risk_organism` names the organisms whose susceptibility testing must be
  referred rather than performed locally: Brucella is the clearest case.

## Tables phase 4 has to add

1. `antimicrobial_master` — each agent with its class, route, and whether it is a
   urinary only agent.
2. `intrinsic_resistance` — organism to agent, with the mechanism named. This is
   the table that lets the engine refuse to report a result that cannot be true.
3. `ast_panel` — which agents are tested for which organism and specimen group.
4. `ast_reporting_rule` — cascade reporting, suppression, and the comments that
   must accompany a result.
5. `breakpoint` — and here the project's own rule bites hardest: **no breakpoint
   may be stored until the standard and its edition are entered and verified in
   `guideline_source`.** `edition` is still empty and `edition_verified` is still
   0 for every source. A breakpoint table built on an unverified edition is worse
   than no breakpoint table.
6. `therapeutic_appropriateness` — the second of the two principles. Site, age,
   pregnancy, allergy, organ function and severity to a verdict, kept separate
   from what the laboratory reports.

## Things phase 3 left open on purpose

- **Nothing in phase 3 is approved.** The approval of 2026-12-17 covered the
  culture layer. The 408 identification rows are seed data and a test asserts
  that none of them carries a review date.
- **The QC strain inventory has not been reconciled.** `media_qc_organism` names
  the usual control strains but `strain_held_by_lab` is `unknown` for every row,
  and a test forbids any row from claiming the lab holds a strain. A medium whose
  control strain the lab cannot obtain cannot be quality controlled and therefore
  cannot be used, which makes this a phase 5 blocker as well as a phase 4 one.
- **Commercial panel and mass spectrometry database versions are unrecorded.**
  `IDT-045`, `IDT-046` and `IDT-048` are flagged because what they can identify
  depends on a library version that must be recorded with every result.
- **Trichophyton indotineae** is flagged on `ORG-109`: terbinafine resistance in
  that species is a reporting and treatment issue that phase 4 has to handle, and
  the lab must decide whether it can separate it from the mentagrophytes complex
  at all.
- **No tree reaches every organism.** 116 organisms exist and the trees name far
  fewer of them. That is deliberate: the trees cover the routine bench paths, and
  the rest of the vocabulary exists so that plausibility, safety and later
  susceptibility rules can refer to organisms the lab recognises without claiming
  a bench path to them. A test guarantees the reverse direction instead: every
  organism a tree can reach has a site rule behind it.
- **Phase 1 still has 336 unreviewed rows and 56 flagged specimens.** The
  approval of 2026-12-17 was given for the culture layer. The specimen layer has
  not been signed off and the fail-safe that stops unapproved specimen rows being
  used is still active.
