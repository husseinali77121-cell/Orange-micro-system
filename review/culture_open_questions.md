# Phase 2 open questions

Generated 2026-12-17 08:13 UTC. 18 rows are waiting on a decision. They are grouped by the kind of answer they need, because one answer usually settles several rows.

## Scientific decision (12 rows)

A number, a threshold or a scheme the scientific officer has to choose. The system stores nothing here until the choice is made.

- **MED-041** (culture_media_master): Blood culture bottle paediatric
  - Fill volume by weight band is the missing table flagged on SPC-003 and acceptance rule AR-023
- **MED-047** (culture_media_master): R2A agar
  - Dialysis water limits and sampling frequency follow the national regulation that applies in Egypt; that reference is not yet entered
- **INC-023** (incubation_protocol): Water plate count 7 days at 20 to 25 degrees
  - Dialysis water testing follows the national regulation applicable in Egypt; that reference is not yet entered
- **INC-025** (incubation_protocol): Sterility test 14 days dual temperature
  - Applies to product and blood component sterility testing; the exact scheme follows the standard the lab is accredited to and is not stored here
- **CP-026** (culture_plan): Environmental product or water testing
  - Limits and sampling frequency follow the standard the lab is accredited to; nothing is stored until that standard is named
- **CP-030** (culture_plan): Blood culture from a neonate infant or child
  - The weight band fill volume table does not exist yet; until it does the bottle cannot be judged under filled
- **CP-063** (culture_plan): Blood product or transfusion bag under investigation
  - A transfusion reaction investigation is a notifiable event with its own chain of custody; the protocol is not yet written
- **CP-065** (culture_plan): Dialysis water or dialysate
  - The volume filtered and the action limit both come from the national regulation that applies in Egypt; neither is entered
- **CP-026 + MED-049** (culture_plan_media): primary
  - Dual temperature incubation; the scheme follows the standard the lab names
- **CP-030 + MED-041** (culture_plan_media): primary
  - The weight band volume table does not exist yet
- **CP-063 + MED-049** (culture_plan_media): primary
- **CP-065 + MED-047** (culture_plan_media): primary

## Product specific (4 rows)

Depends on the exact product the lab buys. It is answered by naming the supplier and product.

- **MED-009** (culture_media_master): Chromogenic urinary agar
  - Chromogenic colour is presumptive and never a final identification
- **MED-012** (culture_media_master): Chromogenic Candida agar
  - Presumptive separation only; species level identification needs the identification engine
- **MED-055** (culture_media_master): Chromogenic Staphylococcus aureus agar
  - Presumptive only; a confirmatory test still stands between the plate and the report
- **CP-053 + MED-055** (culture_plan_media): primary
  - A chromogenic plate shortens the read; it does not replace confirmation

## Scientific review of a sourced row (2 rows)

These rows have a guideline family behind them but still need your signature before the engine may use them.

- **CP-066** (culture_plan, CLSI-M22): Culture medium or product under sterility testing
  - Media QC follows CLSI M22; product sterility testing follows a pharmacopoeial standard the lab must name
- **CP-066 + MED-049** (culture_plan_media, CLSI-M22): primary

