# What phase 3 needs from the culture layer

Phase 3 is the Identification Engine. This note records what it can rely on from
phases 1 and 2, and what phase 2 deliberately did not settle.

## Keys phase 3 should join on

| Key | Table | Use in phase 3 |
|---|---|---|
| `media_id` | `culture_media_master` | Which medium a colony grew on is evidence in its own right. A colony from a selective medium has already passed a selection step and that narrows the identification tree before a single biochemical test is run. |
| `protocol_id` | `incubation_protocol` | Growth rate and atmosphere are identification characters, not just logistics. An organism that only grew anaerobically after five days is a different candidate set from one that grew in air overnight. |
| `plan_id` | `culture_plan` | Ties a colony back to the specimen and the clinical question, so the engine knows which identifications are plausible and which would be surprising. |
| `rule_id` | `growth_interpretation_rule` | Decides whether the colony is worth identifying at all. An organism the growth rule calls a contaminant should not consume identification reagents. |

## Fields phase 3 reads directly

- `selects_for` and `inhibits` on each medium. `inhibits` is the more important
  of the two: it states what the medium will have missed, which is what stops the
  identification engine from reading absence as evidence.
- `differential_basis` carries the colony appearance the bench reads. Phase 3
  should link those descriptions to real organism ids rather than keep a second
  vocabulary of its own.
- `atmosphere` and `temp_c` on the protocol, as growth characters.
- `biosafety_note` on the medium and `GR-110` in the growth rules. Both exist to
  stop an open bench work up of a high risk organism.

## Tables phase 3 has to add

1. `organism_master` — the vocabulary the whole system is currently missing.
   Phase 1 `clinical_notes` and phase 2 `selects_for` and `qc_organism_growth`
   mention organisms as prose for a human reader. Every one of those mentions
   should become a link to an organism id, so the specimen layer, the culture
   layer and the identification engine share one vocabulary instead of three.
2. `identification_test` — each biochemical, enzymatic and confirmatory test,
   with what it distinguishes and what it cannot.
3. `identification_tree` — the branching itself, versioned and approved the same
   way these rows are.
4. `organism_site_plausibility` — whether this organism at this site is a
   pathogen, a coloniser or a contaminant. Several phase 2 growth rules are
   written in terms of "a recognised pathogen" and "normal flora" and cannot be
   evaluated automatically until that table exists.
5. `high_risk_organism` — the list `GR-110` needs before it can fire. Until then
   the bench safety alert depends on a human recognising the organism.

## Things phase 2 left open on purpose

- **No quantitative threshold is stored anywhere.** Not one. Every threshold is
  present as a `growth_interpretation_rule` row with an empty `threshold_value`,
  `significance = 'undecided'` and the candidate options written out in
  `decision_options_en`. A test asserts that no threshold exists yet, so entering
  the first one is a visible change rather than a quiet edit.
- **Lab capability is unanswered.** 71 rows are sourced to `LAB-CAPABILITY`.
  The heaviest is whether Orange Lab performs mycobacterial culture or refers it:
  `CP-003`, the whole AFB panel, is flagged on that single question. Until it is
  answered the workflow engine must refuse to execute that plan.
- **Shelf life is empty everywhere.** It is a property of the product the lab
  buys, not of the medium in general. A test fails if any shelf life is filled in.
- **QC organism strain numbers follow the usual CLSI control strains but have
  not been checked against the strains Orange Lab actually holds.** Before the QC
  engine in phase 5 uses them, every strain in `culture_media_master` must be
  reconciled with the lab's own QC strain inventory, and any strain the lab
  cannot obtain means the medium cannot be QC'd and therefore cannot be used.
- **Paediatric blood culture volume is still missing.** `CP-030` and `MED-041`
  are flagged for the weight band table that phase 1 flagged on `SPC-003`. The
  acceptance rule on under-filled bottles (`AR-023`) still cannot evaluate a
  paediatric bottle.
- **No plan branches on more than one patient factor at a time.** `factor_scope`
  holds a single factor id. A patient who is both neutropenic and ventilated
  resolves to two plans, and nothing yet says how two `add_media` plans combine
  when they disagree. That is a real gap and phase 3 or the workflow engine has
  to settle it.
- **Three specimen groups have no media at all**: `genital_shared` and parts of
  `screening` are answered by molecular testing the lab has not described, and
  `non_clinical` waits on the standard the lab is accredited to. Those plans
  exist with zero media and `needs_decision = 1` on purpose. A test forbids a
  plan with no media that is not flagged, so the gap cannot become silent.

## Rule engine notes

`growth_interpretation_rule` is scoped the same three ways as `acceptance_rules`
(`all`, `group`, `specimen`) and should be evaluated in the same order, most
specific winning. A rule whose `significance` is `undecided` must stop
interpretation rather than fall through to a default, and a test already
guarantees such a rule never releases susceptibility testing.

`v_pending_culture_review` is the phase 2 twin of `v_pending_scientific_review`.
The workflow engine should refuse to execute any plan those views still return,
so no unapproved plan can reach a patient report.
