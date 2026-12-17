# QC and reporting layer, for review

Phase 5 decides whether a result may be released at all. Everything here is seed data until it carries your signature.

## The release gates

Each row is a reason a result is held back. Three of them are the fail-safe the whole project rests on, and the build refuses to run without them: `rules_approved`, `qc_passed`, `breakpoint_present`.

| release_id | gate | severity | blocks_release | override_allowed | condition_en | rationale_en |
|---|---|---|---|---|---|---|
| REL-001 | rules_approved | block | 1 |  | Every rule the result was produced by carries a review date and a reviewer | An unapproved row is seed data. A result produced by one is a draft, whatever it looks like. |
| REL-002 | qc_passed | block | 1 |  | The controls for every medium, method and reagent the result depended on passed, and their lot numbers are recorded | A control that was not run, or was run without its lot number, proves nothing. |
| REL-003 | strain_inventory_known | block | 1 | 1 | The laboratory has recorded which control strains it holds | Until the strain inventory is recorded, no target can be said to be controlled. This is the one gate that is open on a fact the project does not have. |
| REL-004 | source_in_date | block | 1 |  | The guideline edition the result was interpreted from is current | EUCAST v 16.1 expires on 31 December 2026. An expired source is a blocker, not a warning. |
| REL-005 | identification_confirmed | block | 1 |  | An identification marked as needing confirmation has had its confirmatory test done | The identification tree marks these outcomes itself. Releasing one early reports a name the laboratory has not earned. |
| REL-006 | breakpoint_present | block | 1 |  | Every reported agent has a breakpoint for the organism, the method and the site | A blank cell reads as susceptible. Burkholderia cepacia complex, the antifungals and the mycobacteria currently have panels and no stored breakpoints. |
| REL-007 | phenotype_workup_complete | block | 1 |  | A phenotype that was screened positive has had its confirmation done or its report consequence applied | A positive screen that is reported without its confirmation changes treatment on a result the laboratory has not finished. |
| REL-008 | no_holding_report_rule | block | 1 |  | No reporting rule in force holds, suppresses or cascades this result | The reporting rules are the laboratory's own policy on what may be said. Release does not re-decide them. |
| REL-009 | critical_result_called | block | 1 |  | A result on the critical list has been telephoned and the call recorded | Printing a critical result is not telling anyone. The call is part of the result. |
| REL-010 | specimen_accepted | warn |  | 1 | The specimen was accepted, or was accepted with the comment printed on the report | A result from a compromised specimen may still be useful, but never without the comment that says what was wrong with it. |

## What a failed control holds

| qc_rule_id | scope_type | scope_value | condition_en | hold_scope | action_en |
|---|---|---|---|---|---|
| QCR-001 | all | * | A scheduled control was not run at all | since_last_pass | Results are held. A control that was not run is not a control that passed. |
| QCR-002 | target_type | medium | A growth control fails to grow on a new lot of medium | all_using_lot | The whole lot is quarantined and no culture set up on it is reported. |
| QCR-003 | target_type | medium | A selective medium grows the organism it is meant to inhibit | all_using_lot | The lot is quarantined. A selective medium that has lost its selectivity reports contaminants as pathogens. |
| QCR-004 | target_type | medium | The differential reaction is absent or the wrong colour | all_using_lot | The lot is quarantined and any identification read off that reaction is repeated. |
| QCR-005 | target_type | ast_method | One control zone or MIC falls outside its published range | since_last_pass | Susceptibility results for that agent are held back to the last passing control. |
| QCR-006 | target_type | ast_method | The control is out of range on three consecutive days or in a trend in one direction | all_on_target | The method is suspended for that agent, not just repeated. |
| QCR-007 | target_type | reagent | The positive control gives no reaction | since_last_pass | Every identification read from that reagent since the last passing control is repeated. |
| QCR-008 | target_type | reagent | The negative control gives a reaction | since_last_pass | The reagent is discarded rather than repeated, and the identifications are repeated. |
| QCR-009 | target_type | stain | The stain control reads the wrong Gram reaction | since_last_pass | Every Gram report since the last passing control is held and re-read. |
| QCR-010 | all | * | The control passed but the lot number was not recorded | current_run | The record does not prove anything and the control counts as not run. |
| QCR-011 | all | * | The control strain the schedule names is not held by the laboratory | all_on_target | The target cannot be controlled and therefore cannot be used for reporting. |
| QCR-012 | frequency | each_run | The run finished before its control was read | current_run | Nothing from that run is released until the control is read. |
| QCR-013 | all | * | A control failed and the result was released before anyone noticed | since_last_pass | The released reports are corrected, and the correction says what changed. |
| QCR-014 | target_type | equipment | An incubator, a safety cabinet or a reader is out of specification | since_last_pass | Work that depended on it is held until the equipment is back in specification. |

## The control schedule

212 scheduled controls. The full list is in `qc_schedule_review.csv`; the summary by type is here.

| target_type | frequency | rows | strain_confirmed |
|---|---|---|---|
| ast_method | each_run | 23 |  |
| medium | each_lot | 60 |  |
| medium | each_shipment | 25 |  |
| reagent | daily | 4 |  |
| reagent | each_lot | 76 |  |
| reagent | each_run | 4 |  |
| stain | daily | 2 |  |
| stain | each_lot | 18 |  |

## The report templates

| template_id | scope_type | scope_value | no_growth_en | quantity_shown | show_therapeutic | needs_decision |
|---|---|---|---|---|---|---|
| RT-000 | all | * | No growth after the full incubation period. |  | 1 |  |
| RT-001 | group | blood | No growth after 5 days of incubation. |  | 1 |  |
| RT-002 | group | csf_cns | No growth. The Gram stain and the cell count are reported with it. |  | 1 |  |
| RT-003 | group | device | No significant growth. | 1 | 1 |  |
| RT-004 | group | ear | No pathogen isolated. |  | 1 |  |
| RT-005 | group | eye | No growth. |  | 1 |  |
| RT-006 | group | genital_female | No pathogen isolated. |  | 1 |  |
| RT-007 | group | genital_male | No pathogen isolated. |  | 1 |  |
| RT-008 | group | genital_shared | No pathogen isolated. |  | 1 |  |
| RT-009 | group | lower_respiratory | No pathogen isolated. Normal respiratory flora only. | 1 | 1 |  |
| RT-010 | group | non_clinical | Within the acceptance criteria. | 1 |  | 1 |
| RT-011 | group | screening | Not detected. |  |  |  |
| RT-012 | group | sterile_fluid | No growth. |  | 1 |  |
| RT-013 | group | stool_gi | No Salmonella, Shigella or Campylobacter isolated. |  | 1 |  |
| RT-014 | group | tissue_bone | No growth after the full incubation period, including the extended anaerobic incubation. |  | 1 |  |
| RT-015 | group | upper_respiratory | No beta haemolytic streptococcus isolated. |  | 1 |  |
| RT-016 | group | urine | No significant growth. | 1 | 1 |  |
| RT-017 | group | wound_skin | No growth. | 1 | 1 |  |

## What is telephoned rather than printed

| crit_id | trigger_type | trigger_value | condition_en | call_within_min | needs_decision |
|---|---|---|---|---|---|
| CRT-001 | organism | ORG-020 | Corynebacterium diphtheriae suspected or identified |  |  |
| CRT-002 | organism | ORG-024 | Bacillus anthracis suspected or identified |  |  |
| CRT-003 | organism | ORG-034 | Escherichia coli O157 suspected or identified |  |  |
| CRT-004 | organism | ORG-046 | Salmonella enterica serovar Typhi suspected or identified |  |  |
| CRT-005 | organism | ORG-050 | Yersinia pestis suspected or identified |  |  |
| CRT-006 | organism | ORG-055 | Burkholderia pseudomallei suspected or identified |  |  |
| CRT-007 | organism | ORG-059 | Haemophilus ducreyi suspected or identified |  |  |
| CRT-008 | organism | ORG-061 | Neisseria meningitidis suspected or identified |  |  |
| CRT-009 | organism | ORG-069 | Brucella species suspected or identified |  |  |
| CRT-010 | organism | ORG-070 | Francisella tularensis suspected or identified |  |  |
| CRT-011 | organism | ORG-075 | Vibrio cholerae suspected or identified |  |  |
| CRT-012 | organism | ORG-089 | Mycobacterium tuberculosis complex suspected or identified |  |  |
| CRT-013 | organism | ORG-100 | Candidozyma auris (Candida auris) suspected or identified |  |  |
| CRT-014 | organism | ORG-106 | Mucorales suspected or identified |  |  |
| CRT-015 | organism | ORG-113 | Histoplasma capsulatum suspected or identified |  |  |
| CRT-016 | organism | ORG-008 | Streptococcus pyogenes isolated and confirmed |  | 1 |
| CRT-017 | organism | ORG-019 | Listeria monocytogenes isolated and confirmed |  | 1 |
| CRT-018 | organism | ORG-047 | Non typhoidal Salmonella isolated and confirmed |  | 1 |
| CRT-019 | organism | ORG-048 | Shigella species isolated and confirmed |  | 1 |
| CRT-020 | organism | ORG-060 | Neisseria gonorrhoeae isolated and confirmed |  | 1 |
| CRT-021 | organism | ORG-068 | Bordetella pertussis isolated and confirmed |  | 1 |
| CRT-022 | organism | ORG-071 | Legionella pneumophila isolated and confirmed |  | 1 |
| CRT-023 | organism | ORG-072 | Campylobacter jejuni isolated and confirmed |  | 1 |
| CRT-024 | organism | ORG-073 | Campylobacter coli isolated and confirmed |  | 1 |
| CRT-025 | organism | ORG-085 | Clostridium tetani isolated and confirmed |  | 1 |
| CRT-026 | phenotype | RP-001 | Methicillin resistant Staphylococcus aureus confirmed |  |  |
| CRT-027 | phenotype | RP-004 | Reduced vancomycin susceptibility in Staphylococcus aureus confirmed |  |  |
| CRT-028 | phenotype | RP-005 | Vancomycin resistant enterococcus confirmed |  |  |
| CRT-029 | phenotype | RP-007 | Extended spectrum beta-lactamase confirmed |  |  |
| CRT-030 | phenotype | RP-009 | Carbapenemase producing Enterobacterales confirmed |  |  |
| CRT-031 | phenotype | RP-010 | Carbapenem resistant Pseudomonas aeruginosa confirmed |  |  |
| CRT-032 | phenotype | RP-011 | Carbapenem resistant Acinetobacter baumannii confirmed |  |  |
| CRT-033 | phenotype | RP-012 | Colistin resistance confirmed |  |  |
| CRT-034 | phenotype | RP-017 | Rifampicin resistant and multidrug resistant tuberculosis confirmed |  |  |
| CRT-035 | phenotype | RP-020 | Candidozyma auris confirmed |  |  |
| CRT-036 | growth | blood | Any growth in a blood culture bottle, at the moment the bottle signals |  |  |
| CRT-037 | growth | csf_cns | Any growth, or any organism seen on the CSF Gram stain |  |  |
| CRT-038 | growth | sterile_fluid | Any growth from a normally sterile fluid |  |  |
| CRT-039 | stain | IDT-001 | Gram stain of a sterile site specimen shows organisms |  |  |
| CRT-040 | stain | IDT-037 | A positive acid fast stain |  |  |
