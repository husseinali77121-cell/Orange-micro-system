# Orange Microbiology Intelligence System

## Where this actually stands, 17 December 2026

Phases 1 to 5 are built: the specimen dictionary, the culture workflow engine,
the identification engine, the AST engine, and the QC, reporting and release
pages. `python3 -m pytest tests/ -q` collects 405 tests: 403 pass, one skips
because no agent is recorded as not tested in house, and one is an expected
failure that pins an open gap (no critical result carries a call-back window).
The database has to be built first and the GitHub Actions workflow in
`.github/workflows/tests.yml` builds it.

The December bug review is in `BUG_REPORT.md`. The fail-open paths it found are
closed, but two things in it are not code and are not done: there is no sign-in,
so the name typed in the sidebar is a label and nothing checks who typed it, and
of the 3830 scientific rows 1604 are signed, 2020 are still waiting for a
signature, and 206 are held back for a scientific decision nobody has made yet.
**The system is not to be used to issue patient reports until those are
settled.**

The data fixes of 17 December 2026 are in `tests/test_data_fixes.py`, one test
per fix, with the fixes that were deliberately not applied listed at the end of
that file: each of those needs a published table read or a decision that belongs
to the laboratory.

## The seven questions, answered 19 December 2026

The December review left seven questions that only the laboratory could answer.
They were answered from the guidelines the laboratory had already recorded: the
precedence in `reference_hierarchy` (IDSA first on the clinical question, CLSI
on interpretation, EUCAST for gaps only) and the editions in `guideline_source`.
No value was taken from a table the system does not carry. One test per answer
is in `tests/test_seven_questions.py`.

1. **Cefuroxime, oral against parenteral.** Both are published and both are
   kept. The route is printed beside the category, and the category the other
   route would give is recorded with the result and printed under it. The
   laboratory does not choose a route on the clinician's behalf.
2. **The intermediate band with one cut-off.** It is open on the side that has
   no cut-off behind it. Colistin publishes no susceptible category, so anything
   at or below its band is intermediate, 0.25 included.
3. **A reading off the dilution series.** Refused, not rounded. Every MIC here
   is read by broth microdilution or agar dilution, where the MIC is one of the
   concentrations tested. A test fails if a gradient method is ever added,
   because the question would then need answering again.
4. **Fosfomycin against *Enterococcus faecalis*.** Urinary isolates only, on
   both the disk and the MIC row. The MIC row used to answer for every site.
5. **CSF from the drainage bag.** Cultured with a caveat, not refused: growth in
   a bag does not establish ventriculitis and no growth does not exclude it, and
   a spinal tap cannot be taken again. Urine from a drainage bag is still
   refused, because urine can.
6. **Unsigned rows.** The engines do not refuse them at the bench, which would
   stop the laboratory over 2020 rows today. The release gate holds the report
   instead, and that gate cannot be overridden. Every row marked as a pending
   decision is also unsigned, so nothing built on one can be released.
7. **SDD, EUCAST, and the absolute gates.** SDD is its own category and the
   report says what it depends on, naming no dose. EUCAST is a gap filler: a
   row may be stored only where CLSI has none, and its edition expires on 31
   December 2026, which the `source_in_date` gate treats as a blocker. The eight
   gates that may never be overridden are the eight the `release_rule` table
   marks that way.

The sections below describe each phase as it was built. Where one of them
disagrees with this section, this section is the newer statement.


Orange Lab performs every workflow in house, including mycobacterial culture, so
no plan in this system assumes a specimen is referred elsewhere. The only
referrals that remain are for the organisms where local identification would be
unsafe or unreliable: toxigenicity testing, the containment level 3 organisms,
and species level identification of moulds and mycobacteria.

## Phase 1 — Specimen Master layer

The foundation layer: the specimen dictionary, its anatomical sources, its
collection methods, and the acceptance rules reception applies on receipt.

### What is in the box

| Table | Rows | What it holds |
|---|---|---|
| `guideline_source` | 24 | Which guideline family a row comes from. Only `CLSI-M100` and `EUCAST-BP` carry a verified edition; the rest are deliberately blank. |
| `specimen_source_master` | 72 | Anatomical sources: body system, sterile or not, expected normal flora. |
| `collection_methods` | 51 | How each specimen is taken, who takes it, the common errors and what each error does to the interpretation. |
| `specimen_master` | 133 | Every specimen type, with container, transport medium, volume, transport time and temperature limits. |
| `specimen_collection_method` | 150 | Which method is preferred, acceptable, discouraged or unacceptable for each specimen. |
| `acceptance_rules` | 80 | Accept, conditional accept or reject, each with the reason text the lab records in both languages. |
| `rule_audit` | — | Audit trail for every later change to a scientific row. |

## Phase 2 — Culture Workflow Engine

The matrix the plan asks for: specimen x source x collection method x patient
factor to media, inoculation method, plate count and incubation conditions.

| Table | Rows | What it holds |
|---|---|---|
| `culture_media_master` | 56 | Every medium: what it selects for, what it inhibits and therefore misses, atmosphere, storage, and its own QC organisms. |
| `incubation_protocol` | 26 | Temperature, atmosphere, humidity, duration, read points, extension rules and when a negative may be reported. |
| `patient_factor` | 30 | Age band, pregnancy, immune status, comorbidity, device, exposure and care setting, each with how it is decided and what it changes. |
| `culture_plan` | 63 | The join itself, scoped by capability flag, specimen group or single specimen, optionally narrowed to a collection method or a patient factor. |
| `culture_plan_media` | 134 | Which media a plan sets up, with role, inoculation method, plate count and incubation protocol. |
| `growth_interpretation_rule` | 46 | What growth means. Every quantitative threshold is present as a question with its options and no number. |

## Phase 3 — Identification Engine

| Table | Rows | What it holds |
|---|---|---|
| `organism_master` | 116 | The vocabulary the first two phases were missing: phenotype, clinical role, biosafety level, how hard it is to identify and what it is actually confused with. |
| `identification_test` | 52 | Each test with its principle, the organisms it is valid for, its allowed results, its controls and — the field that matters most — what it cannot distinguish. |
| `identification_node` | 109 | The decision trees. Each node asks one test; its children carry the result that leads to them, so the path is the evidence trail. |
| `identification_entry` | 13 | Which tree a colony enters, decided by the Gram stain and the primary plates. This is where phase 2 hands over to phase 3. |
| `organism_site_plausibility` | 116 | What an organism means at a site: pathogen, coloniser, flora or contaminant, and whether it is reported and tested. |
| `high_risk_organism` | 15 | The bench safety rules: what raises the suspicion, what containment is needed, and whether work stops. |
| `media_qc_organism` | 85 | The QC strains of phase 2 as keys instead of prose, ready for the QC engine. |

A leaf of a tree is not simply an organism. `outcome_type` says what the bench
may do with it: `organism` is an identification, `presumptive` may be reported
only with a comment, `needs_confirmation` may not be reported at all until the
named confirmatory test agrees, `refer` is beyond what the lab identifies, and
`stop_safety` stops bench work and points at a `high_risk_organism` rule.

## Phase 4 — AST Intelligence Engine

Interpretation standard adopted by Orange Lab on 2026-12-17: **CLSI M100-Ed36**,
with **EUCAST v 16.1** used only to fill what CLSI leaves unanswered. The order
of reference is IDSA for the clinical question, then CLSI for interpretation,
then EUCAST. That order is stored as data in `reference_hierarchy`, not as a
comment, so the engine can act on it.

| Table | Rows | What it holds |
|---|---|---|
| `reference_hierarchy` | 3 | Which source decides what, and which of them may set a breakpoint at all. |
| `antimicrobial_master` | 129 | Each agent with its class, route, whether it is urinary only, the sites it fails to reach, whether it is a surrogate for another agent, and what goes wrong when it is reported carelessly. |
| `ast_organism_group` | 23 | The axis CLSI organises its tables on, from the Enterobacterales to the dermatophytes, plus the group for organisms the lab does not test at all. |
| `ast_group_member` | 116 | Every organism in exactly one group. A test enforces the "exactly one". |
| `intrinsic_resistance` | 137 | Organism to agent, with the mechanism named. This is the table that lets the engine refuse a result that cannot be true. |
| `ast_method` | 23 | How the test is physically performed per group: medium, inoculum, atmosphere, incubation, QC strain and the pitfall that ruins it. |
| `ast_panel` | 27 | What may be reported, scoped by group and by site. Urine has its own panels; a screening swab has its own. |
| `ast_panel_agent` | 232 | Each agent on a panel with its tier and whether it is routine, selective, cascaded, on request or suppressed. |
| `resistance_phenotype` | 21 | MRSA, inducible clindamycin resistance, VRE, ESBL, AmpC derepression, carbapenemase, azole resistant Aspergillus and the rest, each with its screen, its confirmation and what it changes on the report. |
| `ast_reporting_rule` | 37 | Suppression, cascade release, forced categories, mandatory comments and the calls that must be telephoned. |
| `breakpoint` | 1249 | Every disk diffusion and MIC breakpoint CLSI publishes for M100-Ed36, carried in with its intermediate range, its susceptible-dose-dependent marking and the FDA value where the two authorities differ. |
| `therapeutic_appropriateness` | 144 | Whether an agent fits this site and this patient. Never whether the laboratory may report it. |

### The two principles, as structure

**What the laboratory may report is not what is appropriate for this patient.**
They are two tables and two views. `ast_panel_agent` has no patient factor
column and `therapeutic_appropriateness` has no organism column, and a test
asserts both. The engine reads the two and prints the laboratory answer with the
therapeutic answer beside it, never instead of it.

**No agent is suggested from the organism name alone.** Every therapeutic row
must name a site and at least one patient dimension; a test fails the build
otherwise. Phase 2 had no renal function, no hepatic function, no allergy and no
severity, so phase 4 added nine patient factors and three factor types
(`organ_function`, `allergy`, `severity`) to carry them.

### Where the breakpoints come from

CLSI publishes the **Breakpoint Implementation Toolkit** free and without a login
at <https://clsi.org/resources/breakpoint-implementation-toolkit/>. Its Part B
carries every disk diffusion and MIC breakpoint in M100 36th edition and M45 3rd
edition, with the FDA values beside them where the two differ. That is the source
of all 1249 rows in `data/breakpoint.csv`, loaded by
`db/import_clsi_breakpoints.py`. The M100 book itself is still needed for method,
QC ranges and commentary; it is not needed for the breakpoints.

Nothing in the import is inferred:

- **Susceptible-dose-dependent is kept apart from intermediate.** SDD names a
  specific higher dose and intermediate does not, so the source's own marking is
  carried through and a test fails if an SDD row is ever labelled intermediate.
  Cefepime against the Enterobacterales is the case that matters most.
- **A combination agent keeps CLSI's ratio**, 8/4 for piperacillin-tazobactam,
  and only an agent flagged as a combination may carry one.
- **The FDA disagreements are kept**, not smoothed into one category.
- **A drug or organism group this system cannot resolve is left out and counted**,
  not mapped to something close. Five organism groups Part B lists are not in
  `organism_master` at all — Gemella, Lactococcus, Leuconostoc, Pediococcus and
  Rothia mucilaginosa — so their 37 rows are reported as a gap.
- **Burkholderia cepacia complex has a panel and no breakpoints**, because Part B
  carries no rows for it. The group says so in its own notes and a test asserts it.

An agent with no breakpoint in either standard is still suppressed with the reason
attached rather than given a category, which is why cefoperazone-sulbactam,
fusidic acid and teicoplanin appear on the panels as suppressed rows.

### Loading and approving are two commands

The importer never signs a row. Approving the breakpoints is one command, not a
review of 1249 rows:

```bash
python3 db/import_clsi_breakpoints.py                    # load them, unsigned
python3 db/approve_breakpoints.py --as "Name (role)"     # sign them all, with an audit trail
python3 db/approve_breakpoints.py --revoke               # unsign them again
```

They were approved on 2026-12-17:

```bash
python3 db/approve_breakpoints.py --as "Hussein (scientific officer)" --on 2026-12-17
```

`approve_breakpoints.py` refuses to sign anything if the source's edition is not
entered and verified, or if a row names no table. It writes one `rule_audit` row
per breakpoint naming who approved it, when, and the exact source the value came
from, and it touches no other table: the panels, the intrinsic resistance rules
and the therapeutic rows are this project's own authorship and are reviewed row by
row.

### What the layer refuses to do

- Report a carbapenem as susceptible for *Stenotrophomonas maltophilia*.
- Report any cephalosporin for an enterococcus or for *Listeria monocytogenes*.
- Report nitrofurantoin as susceptible for Proteus, Morganella, Providencia or Serratia.
- Report a beta-lactam other than ceftaroline once cefoxitin says MRSA.
- Report clindamycin beside a resistant erythromycin without a D-test.
- Report gentamicin or an early cephalosporin for Salmonella or Shigella.
- Report daptomycin for a respiratory isolate or tigecycline for a bloodstream one.
- Report a urinary agent for anything but urine.
- Issue any susceptibility result for Shiga toxin producing *Escherichia coli*.
- Issue a panel for an isolate phase 2 called a contaminant or phase 3 called flora.

### How a plan is resolved

A plan is scoped three ways and the engine applies them in this order:

1. `flag` — every specimen whose capability flag is set (`anaerobic_suitable`,
   `afb_suitable`, `fungal_suitable`). This is how the anaerobic, fungal and
   mycobacterial panels are attached.
2. `group` — a whole specimen group.
3. `specimen` — one specimen, and it wins over the broader plans.

`plan_action` says whether a plan sets the culture up, adds media to it,
suppresses media, or replaces the plan entirely.

**The flag scope exists for safety.** An anaerobic, fungal or mycobacterial panel
attached by flag can never reach a specimen the specimen layer rules out, because
the flag is read from `specimen_master`. The loader and the test suite check the
group and specimen scoped plans for the same thing, and one plan was already
caught and corrected by that check during the build: a cystic fibrosis plan at
group level would have put a fungal plate on two sputum specimens marked
`fungal_suitable = 0`.

### Layout

```
orange-micro/
  data/        CSV seed files — the dictionary lives here, as data, not in code
    source/    the published breakpoint extracts the import reads
  db/
    schema.sql       table definitions and governance columns
    build_db.py      loads data/ into db/orange_micro.db and validates it
    make_review.py   regenerates the phase 1 review files
    make_culture_review.py  regenerates the phase 2 review files
    make_identification_review.py  regenerates the phase 3 review files
    make_ast_review.py      regenerates the phase 4 review files
    import_clsi_breakpoints.py  loads the CLSI breakpoints into data/breakpoint.csv
    approve_breakpoints.py      signs them in one command, with an audit trail
    orange_micro.db  built database (regenerate it; do not edit by hand)
  review/
    specimen_review.md      one block per specimen, for going through them one by one
    specimen_review.csv     the same as a spreadsheet, with empty decision columns
    pending_decisions.csv   only the phase 1 rows that wait on your decision
    culture_review.md       the culture plans group by group, with a decision line each
    culture_pending_decisions.csv  the phase 2 rows that wait on your decision
    culture_open_questions.md      the same questions grouped by the kind of answer they need
    identification_review.md       every decision tree drawn as the bench walks it
    organism_review.csv            one row per organism with empty decision columns
    identification_pending.csv     the phase 3 rows that wait on your decision
    ast_review.md           every panel drawn as the report it produces
    ast_pending.csv         the phase 4 rows that wait on your decision
    ast_open_questions.md   the phase 4 questions no guideline can answer
    breakpoint_review.csv   all 1249 breakpoints as a spreadsheet
  tests/       structural and fail-safe tests
  docs/        notes for the next phase
```

### Rebuilding

```bash
python3 db/build_db.py              # rebuild the database from data/
python3 db/build_db.py --check-only # validate the CSV files without writing
python3 db/make_review.py           # regenerate the phase 1 review files
python3 db/make_culture_review.py   # regenerate the phase 2 review files
python3 db/make_identification_review.py  # regenerate the phase 3 review files
python3 db/make_ast_review.py       # regenerate the phase 4 review files
python3 -m pytest tests/ -q         # 167 structural tests
```

`build_db.py` fails loudly on a bad row: wrong field count, a value outside the
allowed set, a broken foreign key, a specimen with no default collection method,
or a rule pointing at a specimen or group that does not exist. From phase 2 it
also fails on a workflow offered to a specimen that rules it out, a medium
incubated in an atmosphere it cannot work in, a plan that claims to be ready but
names no medium, a plan built on a collection method the specimen layer does not
link, and any quantitative threshold stored while it is still flagged undecided. From
phase 3 it also fails on a tree that branches on a result its test cannot
produce, a node that asks a test and then leads nowhere, an identification that
needs confirmation but names no confirmatory test, a containment level 3 organism
with no bench safety rule, and a medium that names a QC organism in prose but not
as a key. From phase 4 it also fails on an organism that is in two AST groups or
none, an agent offered on a panel that its intrinsic resistance forbids testing,
a urinary only agent on a panel for another site, a cascade agent with no release
trigger, a suppressed agent with no reason, a referred group that still carries a
panel, a breakpoint on an unverified edition, and a therapeutic row that names no
patient dimension.

### Governance

Every scientific row carries five columns:

- `source_ref` — the guideline family the content comes from, or `NEEDS-DECISION`
- `rule_version` — set on approval
- `review_date` and `reviewed_by` — empty until you sign the row off
- `needs_decision` — 1 where sources differ or the choice is lab-dependent

**All 1249 CLSI breakpoints are loaded and approved.** Hussein approved them on
2026-12-17 with `db/approve_breakpoints.py`, and `rule_audit` carries one row per
breakpoint naming the signature and the exact source behind it. Loading a number
and vouching for it stay two separate commands, so a re-import does not re-approve.

**Two editions are entered and verified; every other source is still blank.**
`CLSI-M100` carries `M100-Ed36` and `EUCAST-BP` carries `v 16.1`, both verified on
2026-12-17 against the publishers' own listings and both marked
`edition_verified = 1`. Verification covers the edition number, not possession of
the document; the breakpoint values themselves came from the freely published
CLSI Breakpoint Implementation Toolkit Part B, not from the book. Every other
source still has an empty `edition`
and `edition_verified = 0`, and a test asserts that no third source claims
otherwise.

One test (`test_nothing_is_approved_for_use_yet`) asserts that no specimen row
carries a review date, and `test_nothing_in_the_ast_layer_is_approved_for_use_yet`
does the same for every phase 4 table. That is on purpose: it is the fail-safe
that stops seed data being treated as approved data. The phase 2 tables are the
one layer where it has been relaxed, because you approved them on 2026-12-17, and
the approval is recorded row by row in `rule_audit`.

The same discipline applies to capability. `tested_in_house` is `unknown` for all
71 agents, `available_in_house` is `unknown` for all 23 methods and
`detectable_in_house` is `unknown` for all 21 phenotypes, and tests forbid any of
them from claiming availability until the laboratory says so.

### What waits on you

| Layer | Rows awaiting review | Where the list is |
|---|---|---|
| Phase 1, specimens | 336, with 56 specimens flagged | `review/pending_decisions.csv` |
| Phase 2, culture | 21 (12 externally dependent rows plus the 9 new patient factors) | `review/culture_open_questions.md` |
| Phase 3, identification | 408 | `review/identification_pending.csv` |
| Phase 4, AST | 889 (the 1249 breakpoints were approved on 2026-12-17) | `review/ast_pending.csv` |

The phase 1 flags fall into three kinds:

1. **Lab-dependent choices** — boric acid or not for urine, whether the lab
   accepts drain fluid at all, which dialysis water standard applies.
2. **Sources genuinely differ** — endoscopic middle meatus sampling, blind
   mini-BAL thresholds, semen culture count criteria, repeat C. difficile
   windows.
3. **Capability questions** — whether the lab can sonicate implants, run
   selective enrichment for group B streptococcus, or neutralise gastric
   aspirates. Where it cannot, the row should say so rather than promise it.

What phase 4 cannot answer without you is listed in
`review/ast_open_questions.md`:

1. **The breakpoint gaps.** The 1249 loaded breakpoints are approved. What is
   still missing is Burkholderia cepacia complex (Part B carries no rows for it;
   M100 Table 2B-3 is needed), the antifungals (M60), the mycobacteria (M24), and
   five organism groups this system does not name at all.
2. **Which discs, panels and methods the lab stocks.** Broth microdilution is
   mandatory for colistin, for Stenotrophomonas, for Acinetobacter and for every
   antifungal. A lab that cannot run it cannot report those agents at all.
3. **Agents in daily use with no breakpoint** — cefoperazone-sulbactam, fusidic
   acid, teicoplanin.
4. **The EUCAST validity window**, which ends on 31 December 2026 and forces a
   re-verification in January.
5. **Whether the lab can name a carbapenemase class**, without which the
   ceftazidime-avibactam comment cannot be issued.
6. **Whether a transferable colistin resistance gene is notifiable in Egypt.**
7. **Whether anaerobe and tuberculosis susceptibility testing happen here at
   all.** Both are modelled and neither is claimed.

## The bench application (Streamlit)

```bash
pip install -r requirements.txt
python3 db/build_db.py        # compile the knowledge base from data/
streamlit run app.py          # the entry point
```

`app.py` is the file to point Streamlit at - locally, or as the main file on
Streamlit Cloud. The database is not committed (it is generated from `data/`),
and `app.py` builds it on first run if it is missing.

The program follows one specimen from receipt to report:

| Page | What the microbiologist does |
|---|---|
| Dashboard (`app.py`) | what is in the laboratory, what needs attention |
| New culture | patient and specimen, the acceptance rules, the media the plan calls for |
| Worklist | open a case, read each plate, match the growth to an interpretation rule |
| Identification | enter the tree by Gram and morphology, one biochemical test at a time |
| AST | the panel for that organism, the measured value read against the breakpoint |
| Report | the final report, built only from recorded steps, with the audit trail |
| QC | what must be controlled, what was run, and what a failed control holds |
| Release | every gate between a finished result and a released report |
| Reference | the approved tables themselves |
| Review and approval | what still waits on a signature, and the button that signs a layer |

Two rules the screens keep. The program never names an organism, chooses a
medium or calls a result susceptible on its own: every option shown is a row in
`data/`, and where the tables are silent the screen says so and asks. And the
laboratory statement about an organism is kept apart from the therapeutic note
about a patient, on the AST page as in the schema.

Bench records are written to `work/orange_work.db`, which is patient data and is
not committed. See `docs/INTEGRATION.md` for the boundary that a later merge with
Microbiology CDSS / Orange Microbiology New is meant to use.

## Phase 5: QC and Reporting Engine

The layer that decides whether a result may leave the laboratory at all.

| Table | Rows | What it settles |
|---|---|---|
| `qc_schedule` | 212 | what is controlled, with which strain, how often, and what counts as a pass |
| `qc_rule` | 14 | what a failed control holds, how far back, and what is repeated |
| `report_template` | 18 | the shape of the released report per specimen group, in Arabic and English |
| `release_rule` | 10 | the gates; `rules_approved`, `qc_passed` and `breakpoint_present` are the fail-safe and the build refuses to run without them |
| `critical_result` | 40 | what is telephoned rather than printed, and how the call is recorded |

The recorded control results are not here: they are bench records and live in
`work/orange_work.db` beside the patient data, with the lot number and the
operator, because a control with no lot number proves nothing.

`ui/release.py` answers one question per gate and has three answers, not two:
pass, block, and **ask**. A gate the record cannot settle is never passed
quietly - it is put to the person releasing the report and their answer is
written into the audit trail with their name on it. A missing QC record counts
as block, not ask.

`guideline_source` gained a `valid_until` column so that an expired edition is a
blocker rather than a note: EUCAST v 16.1 expires on 31 December 2026.

What phase 5 asks the laboratory, in `review/qc_open_questions.md`: which control
strains it holds (212 scheduled controls name one and none is confirmed), how
often susceptibility control is run, the call list and the time limit for a
critical result, the control strains for five AST methods, and the Egyptian
notification route.

## The rule engine

`ui/rules.py` is the difference between a program that shows a rule and one that
applies it. Before it, the acceptance rules, the organism's role at the site,
intrinsic resistance and the panel's report modes were all displayed and left to
the microbiologist. Now they decide, and the screens ask the engine rather than
the other way round.

What it enforces:

| Rule | What used to happen | What happens now |
|---|---|---|
| acceptance rules | a free radio button: accepted / rejected | the conditions are ticked, the engine decides |
| `force_not_reported` (e.g. E. coli O157) | the panel still offered 24 agents | susceptibility stops before the first value |
| `organism_site_plausibility` with `ast_rule = no` | shown as a note | the susceptibility stops |
| `do_not_test` intrinsic resistance | the agent stayed on the panel | no value can be entered |
| `report_resistant` | a comment | the category is filled in by the table |
| `cascade`, `selective`, `on_request` | all reported alike | held until released by name, with a reason |
| `suppress` | not reported | not reported, and the engine, not the screen, decides it |
| lot numbers | not recorded | recorded per plate and per AST run, and the QC gate matches them |
| patient factors | checked at reporting time | marked on the panel itself, pregnancy included |
| reference hierarchy | stored, not used | orders the breakpoints that come back |

**No rule is a dead end.** This is Hussein's own rule for the engine: the
program never simply refuses. It shows the rule in full, says what it means, and
then lets the microbiologist carry on by signing for it - a tick, a reason and a
name, written into `work_override` and into the audit trail beside the result.
The same holds at the release gate and at the report itself. What is no longer
possible is breaking a rule without anyone knowing who did it and why.

The checks live in the service layer, not in the buttons: `cases.save_report`
refuses a report with open gates whatever called it, and the text and JSON
exports are held by the same gate, because a downloaded file leaves the
laboratory exactly as a printed one does.
