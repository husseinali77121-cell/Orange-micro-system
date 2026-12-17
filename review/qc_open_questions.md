# QC and reporting: what the laboratory still has to answer

## 1. The control strain inventory (212 scheduled controls)

Every scheduled control names a strain, and `strain_available` is `unknown` for
212 of them. Until the inventory is recorded, the `strain_inventory_known`
gate holds every result that depends on an uncontrolled medium, method or
reagent. This is not a formality: a medium whose control strain the laboratory
cannot obtain cannot be quality controlled, and a result from it cannot be
defended.

What is needed: for each strain in `review/qc_schedule_review.csv`, whether Orange
Lab holds it, can obtain it, or cannot. Anything in the third group is taken out
of the active set rather than left looking available.

## 2. How often susceptibility control is run

The schedule says `each_run`, which is the safe side of CLSI M100. Weekly control
is allowed only after 20 or 30 consecutive days are documented in range. Which
one applies here depends on records this project has not seen.

## 3. The call list and the time limit

`critical_result` says what must be telephoned and what must be recorded, and does
not say to whom or within how many minutes, because that is agreed between the
laboratory and the clinicians, not read from a standard. Every row carries an
empty `call_within_min` on purpose.

## 4. Five AST methods have no control strain recorded

ASM-005, ASM-006, ASM-007, ASM-017 and ASM-023 carry no QC strain from phase 4.
Their schedule rows are flagged `needs_decision = 1`. M100 Table 4 names the
strain; which one applies to each group has to be entered.

## 5. The notifiable organism route

10 critical rows are
flagged because the Egyptian notification route is not recorded: who is notified,
on what form, and how fast.

## 6. The equipment QC rules are laboratory policy

QCR-013 and QCR-014 are flagged: what happens to already released reports after a
late-discovered failure, and which equipment is in scope, are the laboratory's own
decisions.
