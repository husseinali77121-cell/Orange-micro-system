# Integration with Microbiology CDSS / Orange Microbiology New

This program is built so that a later merge with the existing decision support
system is an addition, not a rewrite. Three decisions were taken now for that
reason, and they should not be undone without replacing them with something that
serves the same purpose.

## 1. Knowledge and bench records live in separate databases

| File | What it holds | Who writes it |
|---|---|---|
| `db/orange_micro.db` | the knowledge base, compiled from `data/*.csv` | `db/build_db.py` only |
| `work/orange_work.db` | what happened to each specimen | the bench pages |

The knowledge base can be rebuilt, re-approved or replaced wholesale - by this
project or by the CDSS - without touching a single patient record. `work/` is
excluded from git because it is patient data.

## 2. Every bench record carries the reference id it was decided from

`work_read.rule_id`, `work_plate.plan_id`, `work_id_step.node_id`,
`work_ast.breakpoint_id`. A case can therefore be replayed, and any result can be
traced to the rule that produced it. An external system receiving a case does not
have to trust this program's conclusion: it receives the input, the rule and the
conclusion, and can apply its own rules to the same input.

## 3. One handover format

The report page exports a case as JSON:

```json
{
  "accession": "C-20261217-001",
  "specimen_id": "SPC-045",
  "patient_factors": ["PF-031"],
  "reads":    [{ "growth": "...", "rule_id": "GR-012", "significance": "significant" }],
  "isolates": [{ "organism_id": "ORG-017", "id_status": "identified",
                 "ast": [{ "agent_id": "AB-002", "raw_value": "22",
                           "category": "S", "breakpoint_id": "BP-0001" }] }],
  "events":   [{ "at": "...", "step": "plated", "rule_ref": "CP-010" }]
}
```

That shape is the contract. When the merge happens, the first step is a reader
for this document on the CDSS side, and - if the CDSS is to drive the bench -
`ui/engine.py` is the single file whose functions would be pointed at the CDSS
instead of at `db/orange_micro.db`. No page calls the database directly for a
decision; they all go through that one module, which is why the swap is small.

## What is deliberately not here yet

* No user accounts. The name typed in the sidebar is written into the audit trail
  as the actor; a real deployment needs authentication, and it belongs with the
  CDSS login rather than beside it.
* No LIS link. Accessions are generated locally (`C-YYYYMMDD-NNN`); on merge they
  should come from whichever system owns the patient record.
* Phase 5 (QC and reporting engine) is built: `qc_schedule`, `qc_rule`,
  `report_template`, `release_rule` and `critical_result`, with the QC and
  Release screens and the gate in `ui/release.py`. What it still waits on is the
  control strain inventory, which is a laboratory fact and not code.
* The rule engine (`ui/rules.py`) is the single place that decides whether a
  specimen may be worked up, an agent tested and a result printed. An external
  system that drives the bench talks to it, not to the screens; and every rule it
  enforces can be passed by a named person, so the override rows in
  `work_override` and `work_ast_release` are part of the handover and not noise.
