# Open questions in the AST layer

Each of these depends on a fact that nobody in this project holds. None of them can be answered by reading a guideline.

## 1. Approving the breakpoints

All of CLSI M100-Ed36's disk diffusion and MIC breakpoints are loaded, from the Breakpoint Implementation Toolkit Part B, which CLSI publishes free and without a login. They are loaded unsigned, because loading a number and vouching for it are two acts. Approving them is one command, not a row by row review: `python3 db/approve_breakpoints.py --as "Name (role)"`, which signs every row and writes a rule_audit entry for each one naming the exact source.

Three gaps remain in the stored breakpoints, each for a stated reason:

- **Burkholderia cepacia complex** has a panel and no breakpoints: Part B carries no rows for it at all, so they have to be entered from M100 Table 2B-3.
- **The antifungals** (M60) and **the mycobacteria** (M24) are not in this source, which is antibacterial only.
- **Five organism groups** that Part B lists are not in this system's vocabulary at all: Gemella, Lactococcus, Leuconostoc, Pediococcus and Rothia mucilaginosa. Their 37 rows are left out rather than mapped to something close. Adding those organisms to `organism_master` would bring them in.

## 2. Which discs, panels and methods the laboratory actually stocks

`tested_in_house` is `unknown` for all 71 agents, `available_in_house` is `unknown` for all 23 methods, `testable_in_house` is `unknown` for all 23 groups, and `detectable_in_house` is `unknown` for all 21 phenotypes. Tests forbid any of them from claiming availability. Broth microdilution in particular is required for colistin, for Stenotrophomonas, for Acinetobacter and for every antifungal, and a laboratory that cannot run it cannot report those agents at all.

## 3. Agents in common use with no breakpoint

Cefoperazone-sulbactam, fusidic acid and teicoplanin are used in Egypt and CLSI publishes no breakpoint for any of them. They are on the panels as suppressed rows with the reason attached. The laboratory has to decide whether it reports them at all, and if it does, which standard it names on the report.

## 4. The EUCAST validity window

EUCAST v 16.1 is valid to 31 December 2026. The source row must be re-verified in January 2027, and so must every breakpoint that cites it.

## 5. Carbapenemase class reporting

Ceftazidime-avibactam is useless against a metallo-beta-lactamase and the category alone cannot say which enzyme is present. Whether the laboratory can name the carbapenemase class, by a phenotypic method or a molecular one, decides whether that comment can be issued.

## 6. Whether a transferable colistin resistance gene is notifiable

The mcr genes are reportable to the national programme in several countries. Whether that applies in Egypt is a regulatory question, not a laboratory one.

## 7. Anaerobe and mycobacterial susceptibility testing

Both are modelled in full and neither is claimed as available. Anaerobe testing needs an anaerobic agar dilution or broth setup; tuberculosis susceptibility needs a containment laboratory. If the laboratory cannot run them, the groups must be moved to the referral group rather than left with panels nobody can fill.
