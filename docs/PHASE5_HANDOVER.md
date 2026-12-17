# What phase 5 needs from the AST layer

Phase 5 is the QC and Reporting Engine: the layer that decides whether a result
may be released at all, and what the released report actually looks like. This
note records what it can rely on from phases 1 to 4 and what phase 4 deliberately
did not settle.

## What phase 4 hands over

| Key | Table | Use in phase 5 |
|---|---|---|
| `agent_id` | `antimicrobial_master` | The printed report's agent list, in the order the panel tiers give. |
| `panel_id` and `report_mode` | `ast_panel_agent` | What appears on the report, what is held back, and what is suppressed with a reason. Phase 5 renders this; it must not re-decide it. |
| `phenotype_id` | `resistance_phenotype` | The comments, the telephone calls and the infection control notifications. |
| `ast_rule_id` | `ast_reporting_rule` | Eight actions that phase 5 has to implement, including `notify_clinician`, which is the only one that leaves the laboratory information system. |
| `ta_id` | `therapeutic_appropriateness` | Printed beside the laboratory answer, never instead of it, and never merged into the category column. |
| `method_id` | `ast_method` | The QC schedule: every method names its control strain and its reading window. |
| `media_id` and `organism_id` | `media_qc_organism` | The media QC side of the same engine, waiting since phase 2. |

## The QC blocker that has been waiting since phase 2

`media_qc_organism` has 85 rows and `strain_held_by_lab` is `unknown` in every
one. A test forbids any row from claiming the lab holds a strain. `ast_method`
now adds 23 more control strains in the same state, and `antimicrobial_master`
adds 71 agents whose `tested_in_house` is `unknown`.

This is not a documentation gap. A medium or a method whose control strain the
laboratory cannot obtain cannot be quality controlled, and therefore cannot be
used. Phase 5 cannot declare a result releasable without knowing which controls
pass. The first task of phase 5 is to reconcile the strain inventory with what
Orange Lab actually holds, and to move every medium, method and agent it cannot
control out of the active set rather than leave it looking available.

## What phase 5 has to add

1. `qc_schedule` — which control is run, how often, and on what event (new lot,
   new shipment, weekly, every run). CLSI M22 for media and M100 for
   susceptibility both drive this.
2. `qc_result` — the recorded control results, with the lot number and the
   operator. Without a lot number a QC record proves nothing.
3. `qc_rule` — what happens when a control fails: which results are held, how far
   back, and what must be repeated. This is the table that stops a failed control
   from quietly releasing a day's reports.
4. `report_template` — the shape of the released report per specimen group, in
   Arabic and English, with the comment slots the earlier phases fill.
5. `release_rule` — the final gate. A result is releasable only when its rule
   rows are approved, its controls passed, its phenotype work-up is complete and
   nothing in the reporting rules holds it.
6. `critical_result` — what must be telephoned, to whom, within how long, and how
   the call is recorded. Phase 3's `high_risk_organism` and phase 4's
   `notify_clinician` rules both feed it.

## Things phase 4 left open on purpose

- **The breakpoints are loaded and, since 17 December 2026, signed** - all 1249
  of them. The paragraph below was written while they were unsigned; the rule it
  states still holds for any breakpoint that is added later.
- **The breakpoints are loaded but unsigned.** All 1249 of CLSI M100-Ed36's disk
  diffusion and MIC breakpoints are in `breakpoint`, taken from the Breakpoint
  Implementation Toolkit Part B, and none of them carries a signature until
  `db/approve_breakpoints.py` is run. Phase 5 must treat an unsigned breakpoint the
  same way it treats any unapproved rule: it cannot release a category from it.
- **Where a breakpoint is missing, the report has to say so.** Burkholderia cepacia
  complex, the antifungals and the mycobacteria have panels and no stored
  breakpoints. A result with no breakpoint has no category, and a blank cell reads
  as susceptible.
- **Susceptible-dose-dependent is not intermediate.** Seven rows carry SDD, and the
  printed report must name the dose it depends on rather than the letter I.
- **Nothing in phase 4 is approved.** All 831 rows are seed data and a test
  asserts that none of them carries a review date.
- **No capability is claimed anywhere.** Agents, methods, groups and phenotypes
  all say `unknown`, and tests forbid them from saying `yes`.
- **Commercial system versions are still unrecorded.** `IDT-045`, `IDT-046` and
  `IDT-048` from phase 3 depend on a library version, and an automated
  susceptibility system would add another. Every result from such a system has to
  carry the version that produced it.
- **The EUCAST source expires on 31 December 2026.** Phase 5 should treat an
  expired source as a release blocker, not a warning.
- **Phase 1 still has 336 unreviewed rows and 56 flagged specimens**, and phase 3
  has 408. The fail-safe that stops an unapproved row producing a result is
  active in every layer and will block release until those are signed off.
