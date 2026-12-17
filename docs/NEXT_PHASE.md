> **Status: phase 2 is built.** This note is kept as the record of what phase 1
> promised phase 2. What phase 2 actually delivered, and what it left open for
> phase 3, is in `docs/PHASE3_HANDOVER.md`.

# What phase 2 needs from the specimen layer

Phase 2 is the Culture Workflow Engine: specimen × source × collection method ×
patient type → media, inoculation method, plate count and incubation conditions.
This note records what that engine can rely on from phase 1 and what phase 1
deliberately did not settle.

## Keys phase 2 should join on

| Key | Table | Use in phase 2 |
|---|---|---|
| `specimen_id` | `specimen_master` | The spine of the whole system. Every later table should hang off it. |
| `source_id` | `specimen_source_master` | Drives whether sterile-site interpretation rules apply. |
| `method_id` | `collection_methods` | Changes the media plan: an aspirate in anaerobic transport earns anaerobic plates, an open swab does not. |
| `specimen_group` | `specimen_master` | The level most media protocols are written at. |

## Fields phase 2 reads directly

- `site_sterility` and `normal_flora` decide whether the engine asks for selective
  media and whether mixed growth means contamination or polymicrobial infection.
  These two fields are what separate "any growth is significant" from "report
  only recognised pathogens".
- `anaerobic_suitable`, `afb_suitable`, `fungal_suitable` are the gate on offering
  those workflows at all. A specimen with `anaerobic_suitable = 0` must never be
  offered anaerobic plates, whatever the clinician requests.
- `stat_priority` drives bench order and the read schedule.
- `refrigeration` and the two transport limits feed the Specimen QC level of the
  QC engine.

## Tables phase 2 has to add

1. `culture_media_master` — each medium, what it selects for and inhibits,
   atmosphere, shelf life, and its own QC organisms.
2. `incubation_protocol` — temperature, atmosphere, duration, read points, and
   the extended-incubation exceptions (14 days for prosthetic joint infection,
   prolonged anaerobic for cutibacterium and actinomyces).
3. `culture_plan` — the join: `specimen_id` + `method_id` + patient factors →
   a set of media with inoculation method and plate count, versioned and approved
   the same way the phase 1 rows are.
4. `growth_interpretation_rule` — quantitative thresholds. Several phase 1 rows
   are flagged `needs_decision` precisely because the threshold belongs here and
   has to be decided before it can be stored: BAL, mini-BAL, endotracheal
   aspirate, protected specimen brush, catheter tip, urine by collection route,
   and conduit urine.

## Things phase 1 left open on purpose

- **Patient factors are not yet modelled.** `specimen_master` holds no age,
  pregnancy or immune-status fields. Those belong to the culture plan and the
  intake record, not to the specimen definition. Phase 2 needs a `patient_factor`
  table before the culture plan can branch on them, which the plan's own
  specimen-intelligence engine assumes.
- **Paediatric blood culture volume** is a weight band table that does not exist
  yet. `SPC-003` is flagged for it. The acceptance rule on under-filled bottles
  (`AR-023`) cannot evaluate a paediatric bottle until that table is built.
- **Quantitative thresholds are absent by design.** No count appears anywhere in
  phase 1. Storing a threshold before the scientific officer has chosen the
  standard would be exactly the silent decision the plan forbids.
- **Specimen-type-to-test-panel mapping is not here.** Which organisms a routine
  stool panel covers (`AR-040`, `SPC-092`) is a lab capability statement and
  should live beside the media tables, not in the specimen dictionary.
- **Organism names in phase 1 are prose, not keys.** `clinical_notes` mentions
  organisms in plain text for the human reader. Phase 3 introduces
  `organism_master`; at that point those mentions should be linked to real
  organism ids so the identification engine and the specimen layer share one
  vocabulary instead of two.

## Rule engine notes

`acceptance_rules` is already scoped three ways (`all`, `group`, `specimen`).
Evaluation order should be: all → group → specimen, with the most specific
decision winning, and any `blocking` severity stopping the workflow regardless of
what a broader rule allowed. `override_allowed` is the only route past a blocking
rule and every override must write to `rule_audit`.

The `v_pending_scientific_review` view is the hook the QC engine needs: the
workflow engine should refuse to use any row that view still returns, so
unapproved seed data cannot reach a patient report.
