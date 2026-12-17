# AST layer review
Phase 4 of the Orange Microbiology Intelligence System.
Interpretation standard: CLSI M100-Ed36. EUCAST v 16.1 fills gaps only.

Breakpoints: 1249 stored, taken from the CLSI Breakpoint Implementation Toolkit Part B (26 February 2026 version), which carries every disk diffusion and MIC breakpoint in M100-Ed36. 1249 of them are approved; approving them all is one command, `python3 db/approve_breakpoints.py --as "your name"`.

## AG-01 Enterobacterales / البكتيريا المعوية
CLSI reference: Table 2A
Method note: Disk diffusion on Mueller-Hinton agar, or broth microdilution. Carbapenem results drive carbapenemase work-up.

Organisms: Escherichia coli (ORG-033), Escherichia coli O157 (ORG-034), Klebsiella pneumoniae (ORG-035), Klebsiella oxytoca (ORG-036), Klebsiella aerogenes (ORG-037), Enterobacter cloacae complex (ORG-038), Citrobacter freundii complex (ORG-039), Citrobacter koseri (ORG-040), Serratia marcescens (ORG-041), Proteus mirabilis (ORG-042), Proteus vulgaris (ORG-043), Morganella morganii (ORG-044), Providencia species (ORG-045), Yersinia enterocolitica (ORG-049)

**Method** disk_diffusion on Mueller-Hinton agar, ambient atmosphere, 16-18 hours at 35 degrees.
QC strain: Escherichia coli ATCC 25922 and Pseudomonas aeruginosa ATCC 27853
Pitfall: Reading before 16 hours hides resistance; reading after 18 hours widens zones falsely. A heavy inoculum turns a susceptible isolate resistant.

### P-001 - Systemic Enterobacterales isolate from any site other than urine (any site)
The urinary agents are deliberately absent: they belong to the urine panel only.

| Agent | Tier | On the report | Released by | Comment |
|---|---|---|---|---|
| AMP Ampicillin | primary | reported routinely | - | Reported as amoxicillin for oral therapy. |
| CRO Ceftriaxone | primary | reported routinely | - | Cefotaxime may be substituted; the two are interchangeable for the Enterobacterales. |
| GEN Gentamicin | primary | reported routinely | - | - |
| SXT Trimethoprim-sulfamethoxazole | primary | reported routinely | - | - |
| AMC Amoxicillin-clavulanate | secondary | reported routinely | - | - |
| AMK Amikacin | secondary | reported selectively | - | Reported when gentamicin is resistant. |
| CAZ Ceftazidime | secondary | reported selectively | - | - |
| CIP Ciprofloxacin | secondary | reported selectively | - | - |
| CXM Cefuroxime | secondary | reported selectively | - | - |
| ETP Ertapenem | secondary | held back until released | Reported when the isolate is resistant to a third generation cephalosporin, or on request | An ertapenem resistant result triggers carbapenemase work-up. |
| FEP Cefepime | secondary | reported routinely | - | A susceptible-dose-dependent result must be reported with the dose it depends on. |
| LVX Levofloxacin | secondary | reported selectively | - | - |
| MEM Meropenem | secondary | held back until released | Reported when the isolate is resistant to a third generation cephalosporin, or on request | A meropenem resistant result triggers carbapenemase work-up and an infection control notification. |
| SAM Ampicillin-sulbactam | secondary | reported selectively | - | - |
| TZP Piperacillin-tazobactam | secondary | reported routinely | - | - |
| ATM Aztreonam | supplemental | held back until released | Reported when a metallo-beta-lactamase is suspected | - |
| CHL Chloramphenicol | supplemental | on request only | - | - |
| COL Colistin | supplemental | on request only | - | Broth microdilution only. No susceptible category exists. |
| CSL Cefoperazone-sulbactam | supplemental | never reported | - | Suppressed because CLSI M100 publishes no breakpoint for cefoperazone-sulbactam. It cannot be given a category and must not appear on the report. |
| CZA Ceftazidime-avibactam | supplemental | held back until released | Reported only when the isolate is carbapenem resistant | Inactive against metallo-beta-lactamase producers; the carbapenemase class must be considered. |
| CZT Ceftolozane-tazobactam | supplemental | held back until released | Reported only when the isolate is carbapenem resistant | - |
| DOX Doxycycline | supplemental | on request only | - | - |
| IPM Imipenem | supplemental | held back until released | Reported with meropenem when a carbapenem is needed | Not the agent of choice for Proteus, Morganella or Providencia. |
| TGC Tigecycline | supplemental | on request only | - | Not for bacteraemia or urinary infection. |

### P-002 - Enterobacterales isolate from urine (group urine)
Adds the urinary agents and the urinary cefazolin result. The systemic agents still come from the systemic panel for a patient with pyelonephritis or bacteraemia.

| Agent | Tier | On the report | Released by | Comment |
|---|---|---|---|---|
| AMP Ampicillin | primary | reported routinely | - | - |
| CZO Cefazolin | primary | reported routinely | - | The urinary cefazolin breakpoint. It predicts the oral cephalosporins for uncomplicated cystitis and must not be read as a systemic result. |
| NIT Nitrofurantoin | primary | reported routinely | - | Cystitis only. Never for pyelonephritis or bacteraemia. |
| SXT Trimethoprim-sulfamethoxazole | primary | reported routinely | - | - |
| TMP Trimethoprim | primary | reported routinely | - | - |
| AMC Amoxicillin-clavulanate | secondary | reported routinely | - | - |
| CIP Ciprofloxacin | secondary | reported selectively | - | - |
| FOS Fosfomycin | secondary | reported selectively | Reported for Escherichia coli only | The CLSI breakpoint covers Escherichia coli from urine by agar dilution. No other organism may carry a fosfomycin result. |
| NOR Norfloxacin | secondary | on request only | - | - |

**Breakpoints for this group (158)**

| Agent | Method | Applies to | S | I or SDD | R | FDA |
|---|---|---|---|---|---|---|
| AMC Amoxicillin-clavulanate | MIC mg/L | whole group | <= 8/4 | 16/8 | >= 32/16 | yes |
| AMC Amoxicillin-clavulanate | disk mm | whole group | >= 18 | 14-17 | <= 13 | yes |
| AMK Amikacin | MIC mg/L | whole group | <= 4 | 8 | >= 16 | yes |
| AMK Amikacin | disk mm | whole group | >= 20 | 17-19 | <= 16 | yes |
| AMP Ampicillin | MIC mg/L | whole group | <= 8 | 16 | >= 32 | yes |
| AMP Ampicillin | disk mm | whole group | >= 17 | 14-16 | <= 13 | yes |
| ATA Aztreonam-avibactam | MIC mg/L | whole group | <= 4/4 | 8/4 | >= 16/4 | yes |
| ATA Aztreonam-avibactam | disk mm | whole group | >= 25 | 22-24 | <= 21 | yes |
| ATM Aztreonam | MIC mg/L | whole group | <= 4 | 8 | >= 16 | yes |
| ATM Aztreonam | disk mm | whole group | >= 21 | 18-20 | <= 17 | yes |
| CAT Cefetamet | MIC mg/L | whole group | <= 4 | 8 | >= 16 | differs: Cefetamet not listed on FDA STIC website. |
| CAT Cefetamet | disk mm | whole group | >= 18 | 15-17 | <= 14 | differs: Cefetamet not listed on FDA STIC website |
| CAZ Ceftazidime | MIC mg/L | whole group | <= 4 | 8 | >= 16 | yes |
| CAZ Ceftazidime | disk mm | whole group | >= 21 | 18-20 | <= 17 | yes |
| CDR Cefdinir | MIC mg/L | whole group | <= 1 | 2 | >= 4 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| CDR Cefdinir | disk mm | whole group | >= 20 | 17-19 | <= 16 | differs: FDA STIC website does not recognize BPs |
| CEC Cefaclor | MIC mg/L | whole group | <= 8 | 16 | >= 32 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| CEC Cefaclor | disk mm | whole group | >= 18 | 15-17 | <= 14 | differs: FDA STIC website does not recognize BPs |
| CFM Cefixime | MIC mg/L | whole group | <= 1 | 2 | >= 4 | yes |
| CFM Cefixime | disk mm | whole group | >= 19 | 16-18 | <= 15 | yes |
| CFP Cefoperazone | MIC mg/L | whole group | <= 16 | 32 | >= 64 | no |
| CFP Cefoperazone | disk mm | whole group | >= 21 | 16-20 | <= 15 | differs: FDA STIC website does not recognize BPs |
| CHL Chloramphenicol | MIC mg/L | whole group | <= 8 | 16 | >= 32 | yes |
| CHL Chloramphenicol | disk mm | whole group | >= 18 | 13-17 | <= 12 | yes |
| CID Cefonicid | MIC mg/L | whole group | <= 8 | 16 | >= 32 | differs: Cefonicid not listed on FDA STIC website |
| CID Cefonicid | disk mm | whole group | >= 18 | 15-17 | <= 14 | differs: Cefonicid not listed on FDA STIC website |
| CIN Cinoxacin | MIC mg/L | whole group | <= 16 | 32 | >= 64 | differs: Cinoxacin is not listed on FDA STIC website |
| CIN Cinoxacin | disk mm | whole group | >= 19 | 15-18 | <= 14 | differs: Cinoxacin is not listed on FDA STIC website |
| CIP Ciprofloxacin | MIC mg/L | whole group (not Salmonella; the Salmonella and Shigella group carries its own rows) | <= 0.25 | 0.5 | >= 1 | yes |
| CIP Ciprofloxacin | disk mm | whole group | >= 26 | 22-25 | <= 21 | yes |
| CMZ Cefmetazole | MIC mg/L | whole group | <= 16 | 32 | >= 64 | differs: Cefmetazole not listed on FDA STIC website |
| CMZ Cefmetazole | disk mm | whole group | >= 16 | 13-15 | <= 12 | differs: Cefmetazole not listed on FDA STIC website |
| COL Colistin | MIC mg/L | whole group | - | 2 | >= 4 | yes |
| CPD Cefpodoxime | MIC mg/L | whole group | <= 2 | 4 | >= 8 | yes |
| CPD Cefpodoxime | disk mm | whole group | >= 21 | 18-20 | <= 17 | yes |
| CPR Cefprozil | MIC mg/L | whole group | <= 8 | 16 | >= 32 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| CPR Cefprozil | disk mm | whole group | >= 18 | 15-17 | <= 14 | differs: FDA STIC website does not recognize BPs |
| CPT Ceftaroline | MIC mg/L | whole group | <= 0.5 | 1 | >= 2 | yes |
| CPT Ceftaroline | disk mm | whole group | >= 23 | 20-22 | <= 19 | yes |
| CRO Ceftriaxone | MIC mg/L | whole group | <= 1 | 2 | >= 4 | yes |
| CRO Ceftriaxone | disk mm | whole group | >= 23 | 20-22 | <= 19 | yes |
| CTB Ceftibuten | MIC mg/L | whole group | <= 8 | 16 | >= 32 | yes |
| CTB Ceftibuten | disk mm | whole group | >= 21 | 18-20 | <= 17 | yes |
| CTT Cefotetan | MIC mg/L | whole group | <= 16 | 32 | >= 64 | no |
| CTT Cefotetan | disk mm | whole group | >= 16 | 13-15 | <= 12 | differs: FDA STIC website does not recognize BPs |
| CTX Cefotaxime | MIC mg/L | whole group | <= 1 | 2 | >= 4 | yes |
| CTX Cefotaxime | disk mm | whole group | >= 26 | 23-25 | <= 22 | yes |
| CXM Cefuroxime | MIC mg/L | whole group (oral) | <= 4 | 8-16 | >= 32 | yes |
| CXM Cefuroxime | MIC mg/L | whole group (parenteral) | <= 8 | 16 | >= 32 | no |
| CXM Cefuroxime | disk mm | whole group (oral) | >= 23 | 15-22 | <= 14 | yes |
| CXM Cefuroxime | disk mm | whole group (parenteral) | >= 18 | 15-17 | <= 14 | no |
| CZA Ceftazidime-avibactam | MIC mg/L | whole group | <= 8/4 | - | >= 16/4 | yes |
| CZA Ceftazidime-avibactam | disk mm | whole group | >= 21 | - | <= 20 | yes |
| CZO Cefazolin | MIC mg/L | ORG-033 (other than uncomplicated urinary tract infection) | <= 2 | 4 | >= 8 | yes |
| CZO Cefazolin | MIC mg/L | ORG-033 (uncomplicated urinary tract infection; group urine) | <= 16 | - | >= 32 | differs: FDA STIC does not recognize BPs for uUTIs |
| CZO Cefazolin | MIC mg/L | ORG-035 (other than uncomplicated urinary tract infection) | <= 2 | 4 | >= 8 | yes |
| CZO Cefazolin | MIC mg/L | ORG-035 (uncomplicated urinary tract infection; group urine) | <= 16 | - | >= 32 | differs: FDA STIC does not recognize BPs for uUTIs |
| CZO Cefazolin | MIC mg/L | ORG-042 (other than uncomplicated urinary tract infection) | <= 2 | 4 | >= 8 | yes |
| CZO Cefazolin | MIC mg/L | ORG-042 (uncomplicated urinary tract infection; group urine) | <= 16 | - | >= 32 | differs: FDA STIC does not recognize BPs for uUTIs |
| CZO Cefazolin | disk mm | ORG-033 (other than uncomplicated urinary tract infection) | >= 23 | 20-22 | <= 19 | yes |
| CZO Cefazolin | disk mm | ORG-033 (uncomplicated urinary tract infection; group urine) | >= 15 | - | <= 14 | differs: FDA STIC website does not recognize BPs for uncomplicated urinary tract infections |
| CZO Cefazolin | disk mm | ORG-035 (other than uncomplicated urinary tract infection) | >= 23 | 20-22 | <= 19 | yes |
| CZO Cefazolin | disk mm | ORG-035 (uncomplicated urinary tract infection; group urine) | >= 15 | - | <= 14 | differs: FDA STIC website does not recognize BPs for uncomplicated urinary tract infections |
| CZO Cefazolin | disk mm | ORG-042 (other than uncomplicated urinary tract infection) | >= 23 | 20-22 | <= 19 | yes |
| CZO Cefazolin | disk mm | ORG-042 (uncomplicated urinary tract infection; group urine) | >= 15 | - | <= 14 | differs: FDA STIC website does not recognize BPs for uncomplicated urinary tract infections |
| CZT Ceftolozane-tazobactam | MIC mg/L | whole group | <= 2 | 4 | >= 8 | yes |
| CZT Ceftolozane-tazobactam | disk mm | whole group | >= 22 | 19-21 | <= 18 | yes |
| DOR Doripenem | MIC mg/L | whole group | <= 1 | 2 | >= 4 | yes |
| DOR Doripenem | disk mm | whole group | >= 23 | 20-22 | <= 19 | yes |
| DOX Doxycycline | MIC mg/L | whole group | <= 4 | 8 | >= 16 | yes |
| DOX Doxycycline | disk mm | whole group | >= 14 | 11-13 | <= 10 | yes |
| ENX Enoxacin | MIC mg/L | whole group | <= 2 | 4 | >= 8 | differs: Enoxacin not listed on FDA STIC website |
| ENX Enoxacin | disk mm | whole group | >= 18 | 15-17 | <= 14 | differs: Enoxacin not listed on FDA STIC website |
| ETP Ertapenem | MIC mg/L | whole group | <= 0.5 | 1 | >= 2 | yes |
| ETP Ertapenem | disk mm | whole group | >= 22 | 19-21 | <= 18 | yes |
| FDC Cefiderocol | MIC mg/L | whole group | <= 4 | 8 | >= 16 | yes |
| FDC Cefiderocol | disk mm | whole group | >= 16 | 9-15 | <= 8 | yes |
| FEP Cefepime | MIC mg/L | whole group | <= 2 | 4-8 (SDD) [SDD, a higher dose, not intermediate] | >= 16 | yes |
| FEP Cefepime | disk mm | whole group | >= 25 | 19-24 (SDD) [SDD, a higher dose, not intermediate] | <= 18 | yes |
| FLE Fleroxacin | MIC mg/L | whole group | <= 2 | 4 | >= 8 | differs: Fleroxacin not listed on FDA STIC website. |
| FLE Fleroxacin | disk mm | whole group | >= 19 | 16-18 | <= 15 | differs: Fleroxacin not listed on FDA STIC website |
| FOS Fosfomycin | MIC mg/L | ORG-033 | <= 64 | 128 | >= 256 | yes |
| FOS Fosfomycin | disk mm | whole group | >= 16 | 13-15 | <= 12 | yes |
| FOX Cefoxitin screen | MIC mg/L | whole group | <= 8 | 16 | >= 32 | no |
| FOX Cefoxitin screen | disk mm | whole group | >= 18 | 15-17 | <= 14 | differs: FDA STIC website does not recognize BPs |
| GAT Gatifloxacin | MIC mg/L | whole group | <= 2 | 4 | >= 8 | differs: Gatifloxacin not listed on FDA STIC website |
| GAT Gatifloxacin | disk mm | whole group | >= 18 | 15-17 | <= 14 | differs: Gatifloxacin not listed on FDA STIC website |
| GEM Gemifloxacin | MIC mg/L | ORG-035 | <= 0.25 | 0.5 | >= 1 | yes |
| GEM Gemifloxacin | disk mm | ORG-035 | >= 20 | 16-19 | <= 15 | yes |
| GEN Gentamicin | MIC mg/L | whole group | <= 2 | - | >= 8 | yes |
| GEN Gentamicin | disk mm | whole group | >= 18 | 15-17 | <= 14 | yes |
| GRX Grepafloxacin | MIC mg/L | whole group | <= 1 | 2 | >= 4 | differs: Grepafloxacin not listed on FDA STIC website. |
| GRX Grepafloxacin | disk mm | whole group | >= 18 | 15-17 | <= 14 | differs: Grepafloxacin not listed on FDA STIC website |
| IMR Imipenem-relebactam | MIC mg/L | ORG-033 | <= 1/4 | 2/4 | >= 4/4 | yes |
| IMR Imipenem-relebactam | MIC mg/L | ORG-035 | <= 1/4 | 2/4 | >= 4/4 | yes |
| IMR Imipenem-relebactam | MIC mg/L | ORG-036 | <= 1/4 | 2/4 | >= 4/4 | yes |
| IMR Imipenem-relebactam | MIC mg/L | ORG-037 | <= 1/4 | 2/4 | >= 4/4 | yes |
| IMR Imipenem-relebactam | MIC mg/L | ORG-038 | <= 1/4 | 2/4 | >= 4/4 | yes |
| IMR Imipenem-relebactam | MIC mg/L | ORG-039 | <= 1/4 | 2/4 | >= 4/4 | yes |
| IMR Imipenem-relebactam | disk mm | whole group | >= 25 | 21-24 | <= 20 | yes |
| IPM Imipenem | MIC mg/L | whole group | <= 1 | 2 | >= 4 | yes |
| IPM Imipenem | disk mm | whole group | >= 23 | 20-22 | <= 19 | yes |
| KAN Kanamycin | MIC mg/L | whole group | <= 16 | 32 | >= 64 | yes |
| KAN Kanamycin | disk mm | whole group | >= 18 | 14-17 | <= 13 | yes |
| LOM Lomefloxacin | MIC mg/L | whole group | <= 2 | 4 | >= 8 | differs: Lomefloxacin not listed on FDA STIC website |
| LOM Lomefloxacin | disk mm | whole group | >= 22 | 19-21 | <= 18 | differs: Lomefloxacin not listed on FDA STIC website |
| LOR Loracarbef | MIC mg/L | whole group | <= 8 | 16 | >= 32 | differs: FDA does not recognize any susceptibility criteria at this time. |
| LOR Loracarbef | disk mm | whole group | >= 18 | 15-17 | <= 14 | differs: FDA does not recognize any susceptibility criteria at this time. |
| LVX Levofloxacin | MIC mg/L | whole group (not Salmonella; the Salmonella and Shigella group carries its own rows) | <= 0.5 | 1 | >= 2 | yes |
| LVX Levofloxacin | disk mm | whole group | >= 21 | 17-20 | <= 16 | yes |
| MAN Cefamandole | MIC mg/L | whole group | <= 8 | 16 | >= 32 | differs: Cefamandole not listed on FDA STIC website |
| MAN Cefamandole | disk mm | whole group | >= 18 | 15-17 | <= 14 | differs: Cefamandole not listed on FDA STIC website |
| MEC Mecillinam | MIC mg/L | ORG-033 | <= 8 | 16 | >= 32 | yes |
| MEC Mecillinam | disk mm | ORG-033 | >= 15 | 12-14 | <= 11 | yes |
| MEM Meropenem | MIC mg/L | whole group | <= 1 | 2 | >= 4 | yes |
| MEM Meropenem | disk mm | whole group | >= 23 | 20-22 | <= 19 | yes |
| MEV Meropenem-vaborbactam | MIC mg/L | whole group | <= 4/8 | 8/8 | >= 16/8 | yes |
| MEV Meropenem-vaborbactam | disk mm | whole group | >= 18 | 15-17 | <= 14 | yes |
| MNO Minocycline | MIC mg/L | whole group | <= 4 | 8 | >= 16 | yes |
| MNO Minocycline | disk mm | whole group | >= 16 | 13-15 | <= 12 | yes |
| MOX Moxalactam | MIC mg/L | whole group | <= 8 | 16-32 | >= 64 | differs: Moxalactam not listed on FDA STIC website |
| MOX Moxalactam | disk mm | whole group | >= 23 | 15-22 | <= 14 | differs: Moxalactam not listed on FDA STIC website |
| NAL Nalidixic acid | MIC mg/L | whole group | <= 16 | - | >= 32 | differs: Nalidixic acid is not listed on FDA STIC website |
| NAL Nalidixic acid | disk mm | whole group | >= 19 | 14-18 | <= 13 | differs: Nalidixic acid not listed on FDA STIC website |
| NET Netilmicin | MIC mg/L | whole group | <= 8 | 16 | >= 32 | differs: Netilmicin not listed on FDA STIC website |
| NET Netilmicin | disk mm | whole group | >= 15 | 13-14 | <= 12 | differs: Netilmicin not listed on FDA STIC website |
| NIT Nitrofurantoin | MIC mg/L | whole group | <= 32 | 64 | >= 128 | yes |
| NIT Nitrofurantoin | disk mm | whole group | >= 17 | 15-16 | <= 14 | yes |
| NOR Norfloxacin | MIC mg/L | whole group | <= 4 | 8 | >= 16 | differs: Norfloxacin not listed on FDA STIC website. |
| NOR Norfloxacin | disk mm | whole group | >= 17 | 13-16 | <= 12 | differs: Norfloxacin not listed on FDA STIC website |
| OFX Ofloxacin | MIC mg/L | whole group | <= 2 | 4 | >= 8 | yes |
| OFX Ofloxacin | MIC mg/L | whole group (not Salmonella; the Salmonella and Shigella group carries its own rows) | <= 2 | 4 | >= 8 | yes |
| OFX Ofloxacin | disk mm | whole group | >= 16 | 13-15 | <= 12 | yes |
| PIP Piperacillin | MIC mg/L | whole group | <= 8 | 16 (SDD) [SDD, a higher dose, not intermediate] | >= 32 | yes |
| PLZ Plazomicin | MIC mg/L | whole group | <= 2 | 4 | >= 8 | yes |
| PLZ Plazomicin | disk mm | whole group | >= 18 | 15-17 | <= 14 | yes |
| PMB Polymyxin B | MIC mg/L | whole group | - | 2 | >= 4 | yes |
| SAM Ampicillin-sulbactam | MIC mg/L | whole group | <= 8/4 | 16/8 | >= 32/16 | yes |
| SAM Ampicillin-sulbactam | disk mm | whole group | >= 15 | 12-14 | <= 11 | yes |
| SLF Sulfisoxazole | MIC mg/L | whole group | <= 256 | - | >= 512 | differs: Sulfisoxazole not listed on FDA STIC website |
| SMX Sulfamethoxazole | MIC mg/L | whole group | <= 256 | - | >= 512 | differs: Sulfamethoxazole not listed on FDA STIC website |
| STR Streptomycin | disk mm | whole group | >= 15 | 12-14 | <= 11 | yes |
| SUL Sulfonamides | MIC mg/L | whole group | <= 256 | - | >= 512 | differs: Triple Sulfa not listed on FDA STIC website |
| SUL Sulfonamides | disk mm | whole group | >= 17 | 13-16 | <= 12 | differs: Triple Sulfa not listed on FDA STIC website |
| SXT Trimethoprim-sulfamethoxazole | MIC mg/L | whole group | <= 2/38 | - | >= 4/76 | yes |
| SXT Trimethoprim-sulfamethoxazole | disk mm | whole group | >= 16 | 11-15 | <= 10 | yes |
| TCC Ticarcillin-clavulanate | MIC mg/L | whole group | <= 16/2 | 32/2-64/2 | >= 128/2 | yes |
| TCC Ticarcillin-clavulanate | disk mm | whole group | >= 20 | 15-19 | <= 14 | yes |
| TCY Tetracycline | MIC mg/L | whole group | <= 4 | 8 | >= 16 | yes |
| TCY Tetracycline | disk mm | whole group | >= 15 | 12-14 | <= 11 | yes |
| TMP Trimethoprim | MIC mg/L | whole group | <= 8 | - | >= 16 | yes |
| TMP Trimethoprim | disk mm | whole group | >= 16 | 11-15 | <= 10 | yes |
| TOB Tobramycin | MIC mg/L | whole group | <= 2 | - | >= 8 | yes |
| TOB Tobramycin | disk mm | whole group | >= 17 | 13-16 | <= 12 | yes |
| TZP Piperacillin-tazobactam | MIC mg/L | whole group | <= 8/4 | 16/4 (SDD) [SDD, a higher dose, not intermediate] | >= 32/4 | differs: FDA accepts breakpoints with the following footnote: Clinical efficacy was shown for E. coli and K. pneumoniae. CLSI and FDA breakpoints are the same with the exception of SDD/I breakpoints. |
| TZP Piperacillin-tazobactam | disk mm | whole group | >= 25 | 21-24 (SDD) [SDD, a higher dose, not intermediate] | <= 20 | differs: FDA accepts CLSI breakpoints with the following footnote: Clinical efficacy was shown for E. coli and K. pneumoniae. CLSI and FDA breakpoints are the same with the exception of SDD/I breakpoints. |
| ZOX Ceftizoxime | MIC mg/L | whole group | <= 1 | 2 | >= 4 | differs: Ceftizoxime not listed on FDA STIC website |
| ZOX Ceftizoxime | disk mm | whole group | >= 25 | 22-24 | <= 21 | differs: Ceftizoxime not listed on FDA STIC website |

**Intrinsic resistance in this group**

- AMC: report_resistant - Inducible chromosomal AmpC cephalosporinase, which clavulanate does not inhibit
- AMP: report_resistant - Chromosomal SHV-1 class A penicillinase present in every wild type strain
- AMP: report_resistant - Inducible chromosomal AmpC cephalosporinase
- AMP: report_resistant - Chromosomal class A beta-lactamase in Proteus vulgaris
- AMP: report_resistant - Chromosomal beta-lactamase in Yersinia enterocolitica
- AMX: report_resistant - Chromosomal SHV-1 class A penicillinase present in every wild type strain
- AMX: report_resistant - Inducible chromosomal AmpC cephalosporinase
- AMX: report_resistant - Chromosomal class A beta-lactamase in Proteus vulgaris
- AMX: report_resistant - Chromosomal beta-lactamase in Yersinia enterocolitica
- AZM: do_not_test - Macrolide uptake is blocked by the outer membrane and efflux
- CLI: do_not_test - Clindamycin does not cross the Gram negative aerobic outer membrane
- CLR: do_not_test - Macrolide uptake is blocked by the outer membrane and efflux
- CMZ: report_resistant - Inducible chromosomal AmpC cephalosporinase
- COL: report_resistant - Modified lipid A target: the polymyxins cannot bind
- CTT: report_resistant - Inducible chromosomal AmpC cephalosporinase
- CZO: report_resistant - Inducible chromosomal AmpC cephalosporinase
- CZO: report_resistant - Chromosomal class A beta-lactamase in Proteus vulgaris
- CZO: report_resistant - Chromosomal AmpC
- CZO: report_resistant - Chromosomal beta-lactamase in Yersinia enterocolitica
- DAL: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane
- DAP: do_not_test - Daptomycin does not cross the Gram negative outer membrane
- DOX: report_resistant - Intrinsic tetracycline efflux
- DTH: do_not_test - Macrolide uptake is blocked by the outer membrane and efflux
- ERV: report_resistant - Intrinsic tetracycline efflux
- ERY: do_not_test - Macrolide uptake is blocked by the outer membrane and efflux
- FOX: report_resistant - Inducible chromosomal AmpC cephalosporinase
- FUS: do_not_test - Fusidic acid has no Gram negative activity
- LNZ: do_not_test - Linezolid has no useful Gram negative activity
- MNO: report_resistant - Intrinsic tetracycline efflux
- NIT: report_resistant - Intrinsic nitrofurantoin resistance
- OMC: report_resistant - Intrinsic tetracycline efflux
- ORI: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane
- PMB: report_resistant - Modified lipid A target: the polymyxins cannot bind
- TCY: report_resistant - Intrinsic tetracycline efflux
- TEC: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane
- TGC: report_resistant - Intrinsic tetracycline efflux
- TLV: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane
- TZD: do_not_test - Linezolid has no useful Gram negative activity
- VAN: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane

## AG-02 Salmonella and Shigella / السالمونيلا والشيجيلا
CLSI reference: Table 2A
Method note: As for Enterobacterales, but the reported set is deliberately short and aminoglycosides and first and second generation cephalosporins are never reported.

Organisms: Salmonella enterica serovar Typhi (ORG-046), Non typhoidal Salmonella (ORG-047), Shigella species (ORG-048)

**Method** disk_diffusion on Mueller-Hinton agar, ambient atmosphere, 16-18 hours at 35 degrees.
QC strain: Escherichia coli ATCC 25922
Pitfall: Method is the same as for the other Enterobacterales; the difference is entirely in what may be reported.

### P-003 - Salmonella or Shigella isolate (any site)
A deliberately short panel. Aminoglycosides and first and second generation cephalosporins are active in vitro and fail in the patient, so they are never reported.

| Agent | Tier | On the report | Released by | Comment |
|---|---|---|---|---|
| AMP Ampicillin | primary | reported routinely | - | - |
| CIP Ciprofloxacin | primary | reported routinely | - | A ciprofloxacin susceptible result must be confirmed by a pefloxacin or levofloxacin screen: low level quinolone resistance in Salmonella causes treatment failure with a susceptible zone. |
| CRO Ceftriaxone | primary | reported routinely | - | - |
| CZO Cefazolin | primary | never reported | - | Suppressed for the same reason: first and second generation cephalosporins and the cephamycins are active in vitro and clinically ineffective. |
| GEN Gentamicin | primary | never reported | - | Suppressed deliberately. Aminoglycosides are active against Salmonella and Shigella in vitro and fail in the patient, because the organism is intracellular. Reporting gentamicin here would be a direct cause of treatment failure. |
| SXT Trimethoprim-sulfamethoxazole | primary | reported routinely | - | - |
| AZM Azithromycin | secondary | reported selectively | Reported for Salmonella Typhi, Salmonella Paratyphi and Shigella | The only macrolide with a breakpoint in the Enterobacterales. |
| CXM Cefuroxime | secondary | never reported | - | Suppressed with the other early generation cephalosporins. |
| NIT Nitrofurantoin | secondary | never reported | - | A Salmonella or Shigella isolate is not a urinary pathogen; nitrofurantoin has no place on its report. |
| CHL Chloramphenicol | supplemental | on request only | - | - |

**Breakpoints for this group (14)**

| Agent | Method | Applies to | S | I or SDD | R | FDA |
|---|---|---|---|---|---|---|
| AZM Azithromycin | MIC mg/L | ORG-046 | <= 16 | - | >= 32 | yes |
| AZM Azithromycin | MIC mg/L | ORG-048 | <= 8 | 16 | >= 32 | yes |
| AZM Azithromycin | disk mm | ORG-046 | >= 13 | - | <= 12 | yes |
| AZM Azithromycin | disk mm | ORG-048 | >= 16 | 11-15 | <= 10 | yes |
| CIP Ciprofloxacin | MIC mg/L | ORG-046 | <= 0.0625 | 0.12-0.5 | >= 1 | yes |
| CIP Ciprofloxacin | MIC mg/L | ORG-047 | <= 0.0625 | 0.12-0.5 | >= 1 | yes |
| CIP Ciprofloxacin | disk mm | ORG-046 | >= 31 | 21-30 | <= 20 | yes |
| CIP Ciprofloxacin | disk mm | ORG-047 | >= 31 | 21-30 | <= 20 | yes |
| LVX Levofloxacin | MIC mg/L | ORG-046 | <= 0.125 | 0.25-1 | >= 2 | yes |
| LVX Levofloxacin | MIC mg/L | ORG-047 | <= 0.125 | 0.25-1 | >= 2 | yes |
| OFX Ofloxacin | MIC mg/L | ORG-046 | <= 0.125 | 0.25-1 | >= 2 | yes |
| OFX Ofloxacin | MIC mg/L | ORG-047 | <= 0.125 | 0.25-1 | >= 2 | yes |
| PEF Pefloxacin | disk mm | ORG-046 | >= 24 | - | <= 23 | differs: Pefloxacin not listed on FDA STIC website |
| PEF Pefloxacin | disk mm | ORG-047 | >= 24 | - | <= 23 | differs: Pefloxacin not listed on FDA STIC website |

**Intrinsic resistance in this group**

- CLI: do_not_test - Clindamycin does not cross the Gram negative aerobic outer membrane
- DAL: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane
- DAP: do_not_test - Daptomycin does not cross the Gram negative outer membrane
- FUS: do_not_test - Fusidic acid has no Gram negative activity
- LNZ: do_not_test - Linezolid has no useful Gram negative activity
- ORI: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane
- TEC: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane
- TLV: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane
- TZD: do_not_test - Linezolid has no useful Gram negative activity
- VAN: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane

## AG-03 Pseudomonas aeruginosa / الزائفة الزنجارية
CLSI reference: Table 2B-1
Method note: Disk diffusion or broth microdilution. Colistin by broth microdilution only.

Organisms: Pseudomonas aeruginosa (ORG-051)

**Method** broth_microdilution on Cation adjusted Mueller-Hinton broth, ambient atmosphere, 16-20 hours at 35 degrees.
QC strain: Pseudomonas aeruginosa ATCC 27853
Pitfall: Colistin must be tested by broth microdilution with no surfactant added. Disk and gradient results for colistin are invalid.

### P-004 - Pseudomonas aeruginosa from any site (any site)

| Agent | Tier | On the report | Released by | Comment |
|---|---|---|---|---|
| CAZ Ceftazidime | primary | reported routinely | - | - |
| CIP Ciprofloxacin | primary | reported routinely | - | - |
| FEP Cefepime | primary | reported routinely | - | - |
| MEM Meropenem | primary | reported routinely | - | - |
| TZP Piperacillin-tazobactam | primary | reported routinely | - | - |
| AMK Amikacin | secondary | reported selectively | - | - |
| GEN Gentamicin | secondary | reported selectively | - | Never as monotherapy for a Pseudomonas infection. |
| IPM Imipenem | secondary | reported routinely | - | - |
| LVX Levofloxacin | secondary | reported selectively | - | - |
| TOB Tobramycin | secondary | reported selectively | - | - |
| ATM Aztreonam | supplemental | on request only | - | - |
| COL Colistin | supplemental | held back until released | Reported only when the isolate is resistant to all primary agents | Broth microdilution only. Only intermediate and resistant categories exist. |
| CZA Ceftazidime-avibactam | supplemental | held back until released | Reported only when the isolate is carbapenem resistant | - |
| CZT Ceftolozane-tazobactam | supplemental | held back until released | Reported only when the isolate is carbapenem resistant | - |

**Breakpoints for this group (46)**

| Agent | Method | Applies to | S | I or SDD | R | FDA |
|---|---|---|---|---|---|---|
| AMK Amikacin | MIC mg/L | ORG-051 | <= 16 | 32 | >= 64 | yes |
| AMK Amikacin | disk mm | ORG-051 | >= 17 | 15-16 | <= 14 | yes |
| ATM Aztreonam | MIC mg/L | ORG-051 | <= 8 | 16 | >= 32 | yes |
| ATM Aztreonam | disk mm | ORG-051 | >= 22 | 16-21 | <= 15 | yes |
| CAZ Ceftazidime | MIC mg/L | ORG-051 | <= 8 | 16 | >= 32 | yes |
| CAZ Ceftazidime | disk mm | ORG-051 | >= 18 | 15-17 | <= 14 | yes |
| CIP Ciprofloxacin | MIC mg/L | ORG-051 | <= 0.5 | 1 | >= 2 | yes |
| CIP Ciprofloxacin | disk mm | ORG-051 | >= 25 | 19-24 | <= 18 | yes |
| COL Colistin | MIC mg/L | ORG-051 | - | 2 | >= 4 | yes |
| CZA Ceftazidime-avibactam | MIC mg/L | ORG-051 | <= 8/4 | - | >= 16/4 | yes |
| CZA Ceftazidime-avibactam | disk mm | ORG-051 | >= 21 | - | <= 20 | yes |
| CZT Ceftolozane-tazobactam | MIC mg/L | ORG-051 | <= 4/4 | 8/4 | >= 16/4 | yes |
| CZT Ceftolozane-tazobactam | disk mm | ORG-051 | >= 21 | 17-20 | <= 16 | yes |
| DOR Doripenem | MIC mg/L | ORG-051 | <= 2 | 4 | >= 8 | yes |
| DOR Doripenem | disk mm | ORG-051 | >= 19 | 16-18 | <= 15 | yes |
| FDC Cefiderocol | MIC mg/L | ORG-051 | <= 4 | 8 | >= 16 | no |
| FDC Cefiderocol | disk mm | ORG-051 | >= 18 | 13-17 | <= 12 | no |
| FEP Cefepime | MIC mg/L | ORG-051 | <= 8 | 16 | >= 32 | yes |
| FEP Cefepime | disk mm | ORG-051 | >= 18 | 15-17 | <= 14 | yes |
| GAT Gatifloxacin | MIC mg/L | ORG-051 | <= 2 | 4 | >= 8 | differs: Gatifloxacin not listed on FDA STIC website |
| GAT Gatifloxacin | disk mm | ORG-051 | >= 18 | 15-17 | <= 14 | differs: Gatifloxacin not listed on FDA STIC website |
| IMR Imipenem-relebactam | MIC mg/L | ORG-051 | <= 2/4 | 4/4 | >= 8/4 | yes |
| IMR Imipenem-relebactam | disk mm | ORG-051 | >= 23 | 20-22 | <= 19 | yes |
| IPM Imipenem | MIC mg/L | ORG-051 | <= 2 | 4 | >= 8 | yes |
| IPM Imipenem | disk mm | ORG-051 | >= 19 | 16-18 | <= 15 | yes |
| LOM Lomefloxacin | MIC mg/L | ORG-051 | <= 2 | 4 | >= 8 | differs: Lomefloxacin not listed on FDA STIC website |
| LOM Lomefloxacin | disk mm | ORG-051 | >= 22 | 19-21 | <= 18 | differs: Lomefloxacin not listed on FDA STIC website |
| LVX Levofloxacin | MIC mg/L | ORG-051 | <= 1 | 2 | >= 4 | yes |
| LVX Levofloxacin | disk mm | ORG-051 | >= 22 | 15-21 | <= 14 | yes |
| MEM Meropenem | MIC mg/L | ORG-051 | <= 2 | 4 | >= 8 | yes |
| MEM Meropenem | disk mm | ORG-051 | >= 19 | 16-18 | <= 15 | yes |
| NET Netilmicin | MIC mg/L | ORG-051 | <= 8 | 16 | >= 32 | differs: Netilmicin not listed on FDA STIC website |
| NET Netilmicin | disk mm | ORG-051 | >= 15 | 13-14 | <= 12 | differs: Netilmicin not listed on FDA STIC website |
| NOR Norfloxacin | MIC mg/L | ORG-051 | <= 4 | 8 | >= 16 | differs: Norfloxacin not listed on FDA STIC website; CLSI BPs removed in 2019, reinstated in 2020 |
| NOR Norfloxacin | disk mm | ORG-051 | >= 17 | 13-16 | <= 12 | differs: Norfloxacin not listed on FDA STIC website |
| OFX Ofloxacin | MIC mg/L | ORG-051 | <= 2 | 4 | >= 8 | yes |
| OFX Ofloxacin | disk mm | ORG-051 | >= 16 | 13-15 | <= 12 | yes |
| PIP Piperacillin | MIC mg/L | ORG-051 | <= 16 | 32 | >= 64 | yes |
| PIP Piperacillin | disk mm | ORG-051 | >= 22 | 18-21 | <= 17 | yes |
| PMB Polymyxin B | MIC mg/L | ORG-051 | - | 2 | >= 8 | yes |
| TCC Ticarcillin-clavulanate | MIC mg/L | ORG-051 | <= 16/2 | 32/2-64/2 | >= 128/2 | yes |
| TCC Ticarcillin-clavulanate | disk mm | ORG-051 | >= 24 | 16-23 | <= 15 | yes |
| TOB Tobramycin | MIC mg/L | ORG-051 | <= 1 | 2 | >= 4 | yes |
| TOB Tobramycin | disk mm | ORG-051 | >= 19 | 13-18 | <= 12 | yes |
| TZP Piperacillin-tazobactam | MIC mg/L | ORG-051 | <= 16/4 | 32/4 | >= 64/4 | yes |
| TZP Piperacillin-tazobactam | disk mm | ORG-051 | >= 22 | 18-21 | <= 17 | yes |

**Intrinsic resistance in this group**

- AMP: do_not_test - Chromosomal AmpC with low outer membrane permeability and active efflux
- AMX: do_not_test - Chromosomal AmpC with low outer membrane permeability and active efflux
- CEC: do_not_test - Chromosomal AmpC with low outer membrane permeability and active efflux
- CHL: do_not_test - Active efflux and low outer membrane permeability
- CID: do_not_test - Chromosomal AmpC with low outer membrane permeability and active efflux
- CMZ: do_not_test - Chromosomal AmpC with low outer membrane permeability and active efflux
- CPR: do_not_test - Chromosomal AmpC with low outer membrane permeability and active efflux
- CRO: do_not_test - Ceftriaxone has no antipseudomonal activity
- CTT: do_not_test - Chromosomal AmpC with low outer membrane permeability and active efflux
- CTX: do_not_test - Cefotaxime has no antipseudomonal activity
- CXM: do_not_test - Chromosomal AmpC with low outer membrane permeability and active efflux
- CZO: do_not_test - Chromosomal AmpC with low outer membrane permeability and active efflux
- DAL: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane
- DAP: do_not_test - Daptomycin does not cross the Gram negative outer membrane
- DOX: do_not_test - Active efflux and low outer membrane permeability
- ERV: do_not_test - Active efflux and low outer membrane permeability
- ETP: do_not_test - Ertapenem is not a substrate for the porins Pseudomonas uses and is lost to efflux
- FOX: do_not_test - Chromosomal AmpC with low outer membrane permeability and active efflux
- FUS: do_not_test - Fusidic acid has no Gram negative activity
- LNZ: do_not_test - Linezolid has no useful Gram negative activity
- MAN: do_not_test - Chromosomal AmpC with low outer membrane permeability and active efflux
- MNO: do_not_test - Active efflux and low outer membrane permeability
- NIT: do_not_test - Active efflux and low outer membrane permeability
- OMC: do_not_test - Active efflux and low outer membrane permeability
- ORI: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane
- SLF: do_not_test - Active efflux and low outer membrane permeability
- SMX: do_not_test - Active efflux and low outer membrane permeability
- SUL: do_not_test - Active efflux and low outer membrane permeability
- SXT: do_not_test - Active efflux and low outer membrane permeability
- TCY: do_not_test - Active efflux and low outer membrane permeability
- TEC: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane
- TGC: do_not_test - Active efflux and low outer membrane permeability
- TLV: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane
- TMP: do_not_test - Active efflux and low outer membrane permeability
- TZD: do_not_test - Linezolid has no useful Gram negative activity
- VAN: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane

## AG-04 Acinetobacter species / الأسينيتوباكتر
CLSI reference: Table 2B-2
Method note: Broth microdilution preferred. Disk diffusion is unreliable for the polymyxins and for ampicillin-sulbactam.

Organisms: Acinetobacter baumannii complex (ORG-052)

**Method** broth_microdilution on Cation adjusted Mueller-Hinton broth, ambient atmosphere, 20-24 hours at 35 degrees.
QC strain: Escherichia coli ATCC 25922
Pitfall: Disk diffusion underestimates ampicillin-sulbactam and the polymyxins in Acinetobacter.

### P-005 - Acinetobacter from any site (any site)

| Agent | Tier | On the report | Released by | Comment |
|---|---|---|---|---|
| IPM Imipenem | primary | reported routinely | - | - |
| MEM Meropenem | primary | reported routinely | - | - |
| SAM Ampicillin-sulbactam | primary | reported routinely | - | Sulbactam carries the activity, not the ampicillin. |
| AMK Amikacin | secondary | reported selectively | - | - |
| CIP Ciprofloxacin | secondary | reported selectively | - | - |
| GEN Gentamicin | secondary | reported selectively | - | - |
| LVX Levofloxacin | secondary | reported selectively | - | - |
| SXT Trimethoprim-sulfamethoxazole | secondary | reported selectively | - | - |
| TOB Tobramycin | secondary | reported selectively | - | - |
| COL Colistin | supplemental | held back until released | Reported when the isolate is carbapenem resistant | Broth microdilution only. |
| MNO Minocycline | supplemental | on request only | - | - |
| TGC Tigecycline | supplemental | on request only | - | No CLSI breakpoint for Acinetobacter; the basis of any category must be named. |

**Breakpoints for this group (48)**

| Agent | Method | Applies to | S | I or SDD | R | FDA |
|---|---|---|---|---|---|---|
| AMK Amikacin | MIC mg/L | ORG-052 | <= 8 | 16 | >= 32 | yes |
| AMK Amikacin | disk mm | ORG-052 | >= 20 | 17-19 | <= 16 | yes |
| CAZ Ceftazidime | MIC mg/L | ORG-052 | <= 8 | 16 | >= 32 | yes |
| CAZ Ceftazidime | disk mm | ORG-052 | >= 18 | 15-17 | <= 14 | differs: FDA STIC website does not recognize BPs |
| CIP Ciprofloxacin | MIC mg/L | ORG-052 | <= 1 | 2 | >= 4 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| CIP Ciprofloxacin | disk mm | ORG-052 | >= 21 | 16-20 | <= 15 | differs: FDA STIC website does not recognize BPs |
| COL Colistin | MIC mg/L | ORG-052 | - | 2 | >= 4 | yes |
| COL Colistin | MIC mg/L | ORG-052 (Acinetobacter baumannii complex only) | - | 2 | >= 4 | yes |
| CRO Ceftriaxone | MIC mg/L | ORG-052 | <= 8 | 16-32 | >= 64 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| CRO Ceftriaxone | disk mm | ORG-052 | >= 21 | 14-20 | <= 13 | differs: FDA STIC website does not recognize BPs |
| CTX Cefotaxime | MIC mg/L | ORG-052 | <= 8 | 16-32 | >= 64 | no |
| CTX Cefotaxime | disk mm | ORG-052 | >= 23 | 15-22 | <= 14 | differs: FDA STIC website does not recognize BPs |
| DOR Doripenem | MIC mg/L | ORG-052 | <= 2 | 4 | >= 8 | yes |
| DOR Doripenem | disk mm | ORG-052 | >= 18 | 15-17 | <= 14 | yes |
| FDC Cefiderocol | MIC mg/L | ORG-052 | <= 4 | 8 | >= 16 | differs: FDA BPs are for Acinetobacter baumanii complex only |
| FDC Cefiderocol | MIC mg/L | ORG-052 (Acinetobacter baumannii complex only) | <= 4 | 8 | >= 16 | no |
| FDC Cefiderocol | disk mm | ORG-052 | >= 15 | - | - | differs: FDA BPs are for Acinetobacter baumanii complex only |
| FEP Cefepime | MIC mg/L | ORG-052 | <= 8 | 16 | >= 32 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| FEP Cefepime | disk mm | ORG-052 | >= 18 | 15-17 | <= 14 | differs: FDA STIC website does not recognize BPs |
| GAT Gatifloxacin | MIC mg/L | ORG-052 | <= 2 | 4 | >= 8 | differs: Gatifloxacin not listed on FDA STIC website |
| GAT Gatifloxacin | disk mm | ORG-052 | >= 18 | 15-17 | <= 14 | differs: Gatifloxacin not listed on FDA STIC website |
| GEN Gentamicin | MIC mg/L | ORG-052 | <= 2 | 4 | >= 8 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| GEN Gentamicin | disk mm | ORG-052 | >= 19 | 14-18 | <= 13 | differs: FDA STIC website does not recognize BPs |
| IPM Imipenem | MIC mg/L | ORG-052 | <= 2 | 4 | >= 8 | yes |
| IPM Imipenem | disk mm | ORG-052 | >= 22 | 19-21 | <= 18 | yes |
| LVX Levofloxacin | MIC mg/L | ORG-052 | <= 2 | 4 | >= 8 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| LVX Levofloxacin | disk mm | ORG-052 | >= 17 | 14-16 | <= 13 | differs: FDA STIC website does not recognize BPs |
| MEM Meropenem | MIC mg/L | ORG-052 | <= 2 | 4 | >= 8 | yes |
| MEM Meropenem | disk mm | ORG-052 | >= 18 | 15-17 | <= 14 | yes |
| MNO Minocycline | MIC mg/L | ORG-052 | <= 1 | 2 | >= 4 | yes |
| MNO Minocycline | disk mm | ORG-052 | >= 22 | 18-21 | <= 17 | yes |
| NET Netilmicin | MIC mg/L | ORG-052 | <= 8 | 16 | >= 32 | differs: Netilmicin not listed on FDA STIC website |
| PIP Piperacillin | MIC mg/L | ORG-052 | <= 16 | 32-64 | >= 128 | yes |
| PIP Piperacillin | disk mm | ORG-052 | >= 21 | 18-20 | <= 17 | yes |
| PMB Polymyxin B | MIC mg/L | ORG-052 | - | 2 | >= 4 | yes |
| SAM Ampicillin-sulbactam | MIC mg/L | ORG-052 | <= 8/4 | 16/8 | >= 32/16 | yes |
| SAM Ampicillin-sulbactam | disk mm | ORG-052 | >= 22 | 17-21 | <= 16 | yes |
| SUD Sulbactam-durlobactam | MIC mg/L | ORG-052 | <= 4/4 | 8/4 | >= 16/4 | yes |
| SUD Sulbactam-durlobactam | disk mm | ORG-052 | >= 17 | 14-16 | <= 13 | yes |
| SXT Trimethoprim-sulfamethoxazole | MIC mg/L | ORG-052 | <= 2/38 | - | >= 4/76 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| SXT Trimethoprim-sulfamethoxazole | disk mm | ORG-052 | >= 16 | 11-15 | <= 10 | differs: FDA STIC website does not recognize BPs |
| TCC Ticarcillin-clavulanate | MIC mg/L | ORG-052 | <= 16/2 | 32/2-64/2 | >= 128/2 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| TCC Ticarcillin-clavulanate | disk mm | ORG-052 | >= 20 | 15-19 | <= 14 | differs: FDA STIC website does not recognize BPs |
| TCY Tetracycline | MIC mg/L | ORG-052 | <= 4 | 8 | >= 16 | yes |
| TOB Tobramycin | MIC mg/L | ORG-052 | <= 2 | 4 | >= 8 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| TOB Tobramycin | disk mm | ORG-052 | >= 17 | 13-16 | <= 12 | differs: FDA STIC website does not recognize BPs |
| TZP Piperacillin-tazobactam | MIC mg/L | ORG-052 | <= 16/4 | 32/4-64/4 | >= 128/4 | yes |
| TZP Piperacillin-tazobactam | disk mm | ORG-052 | >= 21 | 18-20 | <= 17 | yes |

**Intrinsic resistance in this group**

- AMP: do_not_test - Chromosomal OXA and ADC beta-lactamases
- AMX: do_not_test - Chromosomal OXA and ADC beta-lactamases
- ATM: do_not_test - Chromosomal cephalosporinase hydrolyses aztreonam
- CEC: do_not_test - Chromosomal OXA and ADC beta-lactamases
- CID: do_not_test - Chromosomal OXA and ADC beta-lactamases
- CMZ: do_not_test - Chromosomal OXA and ADC beta-lactamases
- CPR: do_not_test - Chromosomal OXA and ADC beta-lactamases
- CTT: do_not_test - Chromosomal OXA and ADC beta-lactamases
- CXM: do_not_test - Chromosomal OXA and ADC beta-lactamases
- CZO: do_not_test - Chromosomal OXA and ADC beta-lactamases
- DAL: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane
- DAP: do_not_test - Daptomycin does not cross the Gram negative outer membrane
- ETP: do_not_test - Ertapenem has no reliable activity against Acinetobacter
- FOX: do_not_test - Chromosomal OXA and ADC beta-lactamases
- FUS: do_not_test - Fusidic acid has no Gram negative activity
- LNZ: do_not_test - Linezolid has no useful Gram negative activity
- MAN: do_not_test - Chromosomal OXA and ADC beta-lactamases
- ORI: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane
- TEC: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane
- TLV: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane
- TMP: do_not_test - Trimethoprim alone has no reliable activity; the combination is tested instead
- TZD: do_not_test - Linezolid has no useful Gram negative activity
- VAN: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane

## AG-05 Burkholderia cepacia complex / مركب بوركهولديريا سيباسيا
CLSI reference: Table 2B-3
Method note: Broth microdilution. A very short agent list is interpretable.

Organisms: Burkholderia cepacia complex (ORG-054)

**Method** broth_microdilution on Cation adjusted Mueller-Hinton broth, ambient atmosphere, 20-24 hours at 35 degrees.
Pitfall: Few agents have breakpoints; reporting an agent without one is the commonest error here.

### P-006 - Burkholderia cepacia complex (any site)

| Agent | Tier | On the report | Released by | Comment |
|---|---|---|---|---|
| MEM Meropenem | primary | reported routinely | - | - |
| SXT Trimethoprim-sulfamethoxazole | primary | reported routinely | - | - |
| CAZ Ceftazidime | secondary | reported selectively | - | - |
| MNO Minocycline | secondary | reported selectively | - | - |
| CHL Chloramphenicol | supplemental | on request only | - | - |
| LVX Levofloxacin | supplemental | on request only | - | - |

**No breakpoint is stored for this group.** A result for it cannot be given a category.

**Intrinsic resistance in this group**

- AMK: report_resistant - Intrinsic aminoglycoside resistance
- AMP: report_resistant - Chromosomal PenA beta-lactamase
- AMX: report_resistant - Chromosomal PenA beta-lactamase
- COL: report_resistant - Modified lipid A: the polymyxins cannot bind
- CZO: report_resistant - Chromosomal PenA beta-lactamase
- DAL: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane
- DAP: do_not_test - Daptomycin does not cross the Gram negative outer membrane
- FUS: do_not_test - Fusidic acid has no Gram negative activity
- GEN: report_resistant - Intrinsic aminoglycoside resistance
- KAN: report_resistant - Intrinsic aminoglycoside resistance
- LNZ: do_not_test - Linezolid has no useful Gram negative activity
- NET: report_resistant - Intrinsic aminoglycoside resistance
- ORI: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane
- PLZ: report_resistant - Intrinsic aminoglycoside resistance
- PMB: report_resistant - Modified lipid A: the polymyxins cannot bind
- STR: report_resistant - Intrinsic aminoglycoside resistance
- TEC: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane
- TLV: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane
- TOB: report_resistant - Intrinsic aminoglycoside resistance
- TZD: do_not_test - Linezolid has no useful Gram negative activity
- VAN: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane

## AG-06 Stenotrophomonas maltophilia / ستينوتروفوموناس مالتوفيليا
CLSI reference: Table 2B-4
Method note: Broth microdilution. Only a handful of agents have breakpoints.

Organisms: Stenotrophomonas maltophilia (ORG-053)

**Method** broth_microdilution on Cation adjusted Mueller-Hinton broth, ambient atmosphere, 20-24 hours at 35 degrees.
Pitfall: Carbapenems must never be reported, however wide the zone.

### P-007 - Stenotrophomonas maltophilia (any site)
Trimethoprim-sulfamethoxazole is the agent of record and the only one with a firm breakpoint.

| Agent | Tier | On the report | Released by | Comment |
|---|---|---|---|---|
| MEM Meropenem | primary | never reported | - | Suppressed and reported resistant from the intrinsic resistance table. The L1 metallo-beta-lactamase makes every carbapenem inactive, whatever the zone. |
| MNO Minocycline | primary | reported routinely | - | - |
| SXT Trimethoprim-sulfamethoxazole | primary | reported routinely | - | The agent of record for Stenotrophomonas maltophilia. |
| LVX Levofloxacin | secondary | reported selectively | - | Resistance emerges on therapy; a susceptible result does not guarantee it will hold. |
| CZT Ceftolozane-tazobactam | supplemental | on request only | - | - |
| TGC Tigecycline | supplemental | on request only | - | - |

**Breakpoints for this group (10)**

| Agent | Method | Applies to | S | I or SDD | R | FDA |
|---|---|---|---|---|---|---|
| CHL Chloramphenicol | MIC mg/L | ORG-053 | <= 8 | 16 | >= 32 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| FDC Cefiderocol | MIC mg/L | ORG-053 | <= 1 | - | - | yes |
| FDC Cefiderocol | disk mm | ORG-053 | >= 17 | - | - | yes |
| LVX Levofloxacin | MIC mg/L | ORG-053 | <= 2 | 4 | >= 8 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| LVX Levofloxacin | disk mm | ORG-053 | >= 17 | 14-16 | <= 13 | differs: FDA STIC website does not recognize BPs |
| MNO Minocycline | MIC mg/L | ORG-053 | <= 1 | 2 | >= 4 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| MNO Minocycline | disk mm | ORG-053 | >= 26 | 21-25 | <= 20 | differs: FDA STIC website does not recognize BPs |
| SXT Trimethoprim-sulfamethoxazole | MIC mg/L | ORG-053 | <= 2/38 | - | >= 4/76 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| SXT Trimethoprim-sulfamethoxazole | disk mm | ORG-053 | >= 16 | 11-15 | <= 10 | differs: FDA STIC website does not recognize BPs |
| TCC Ticarcillin-clavulanate | MIC mg/L | ORG-053 | <= 16/2 | 32/2-64/2 | >= 128/2 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |

**Intrinsic resistance in this group**

- AMK: do_not_test - Aminoglycoside modifying enzymes and efflux
- AMP: do_not_test - Chromosomal L1 and L2 beta-lactamases
- AMX: do_not_test - Chromosomal L1 and L2 beta-lactamases
- CAT: do_not_test - Chromosomal L1 and L2 beta-lactamases
- CAZ: do_not_test - Chromosomal L1 and L2 beta-lactamases
- CDN: do_not_test - Chromosomal L1 and L2 beta-lactamases
- CDR: do_not_test - Chromosomal L1 and L2 beta-lactamases
- CEC: do_not_test - Chromosomal L1 and L2 beta-lactamases
- CFM: do_not_test - Chromosomal L1 and L2 beta-lactamases
- CFP: do_not_test - Chromosomal L1 and L2 beta-lactamases
- CID: do_not_test - Chromosomal L1 and L2 beta-lactamases
- CMZ: do_not_test - Chromosomal L1 and L2 beta-lactamases
- CPD: do_not_test - Chromosomal L1 and L2 beta-lactamases
- CPR: do_not_test - Chromosomal L1 and L2 beta-lactamases
- CRO: do_not_test - Chromosomal L1 and L2 beta-lactamases
- CTB: do_not_test - Chromosomal L1 and L2 beta-lactamases
- CTT: do_not_test - Chromosomal L1 and L2 beta-lactamases
- CTX: do_not_test - Chromosomal L1 and L2 beta-lactamases
- CXM: do_not_test - Chromosomal L1 and L2 beta-lactamases
- CZO: do_not_test - Chromosomal L1 and L2 beta-lactamases
- DAL: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane
- DAP: do_not_test - Daptomycin does not cross the Gram negative outer membrane
- DOR: report_resistant - Chromosomal L1 metallo-beta-lactamase hydrolyses every carbapenem
- ETP: report_resistant - Chromosomal L1 metallo-beta-lactamase hydrolyses every carbapenem
- FOX: do_not_test - Chromosomal L1 and L2 beta-lactamases
- FUS: do_not_test - Fusidic acid has no Gram negative activity
- GEN: do_not_test - Aminoglycoside modifying enzymes and efflux
- IPM: report_resistant - Chromosomal L1 metallo-beta-lactamase hydrolyses every carbapenem
- KAN: do_not_test - Aminoglycoside modifying enzymes and efflux
- LNZ: do_not_test - Linezolid has no useful Gram negative activity
- MAN: do_not_test - Chromosomal L1 and L2 beta-lactamases
- MEM: report_resistant - Chromosomal L1 metallo-beta-lactamase hydrolyses every carbapenem
- NET: do_not_test - Aminoglycoside modifying enzymes and efflux
- ORI: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane
- PLZ: do_not_test - Aminoglycoside modifying enzymes and efflux
- STR: do_not_test - Aminoglycoside modifying enzymes and efflux
- TEC: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane
- TLV: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane
- TOB: do_not_test - Aminoglycoside modifying enzymes and efflux
- TZD: do_not_test - Linezolid has no useful Gram negative activity
- VAN: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane
- ZOX: do_not_test - Chromosomal L1 and L2 beta-lactamases

## AG-07 Other non-Enterobacterales Gram negative bacilli / عصيات سالبة الجرام أخرى غير معوية
CLSI reference: Table 2B-5
Method note: Broth microdilution, because disk breakpoints do not exist for most of these organisms.

Organisms: Achromobacter species (ORG-056), Aeromonas species (ORG-078)

**Method** broth_microdilution on Cation adjusted Mueller-Hinton broth, ambient atmosphere, 20-24 hours at 35 degrees.
Pitfall: Disk breakpoints do not exist for most of this group.

### P-008 - Other non-Enterobacterales Gram negative bacilli (any site)

| Agent | Tier | On the report | Released by | Comment |
|---|---|---|---|---|
| CIP Ciprofloxacin | primary | reported routinely | - | - |
| MEM Meropenem | primary | reported routinely | - | - |
| SXT Trimethoprim-sulfamethoxazole | primary | reported routinely | - | - |
| CAZ Ceftazidime | secondary | reported selectively | - | - |
| FEP Cefepime | secondary | reported selectively | - | - |
| GEN Gentamicin | secondary | reported selectively | - | - |
| TZP Piperacillin-tazobactam | secondary | reported selectively | - | - |
| DOX Doxycycline | supplemental | on request only | - | - |

**Breakpoints for this group (67)**

| Agent | Method | Applies to | S | I or SDD | R | FDA |
|---|---|---|---|---|---|---|
| AMK Amikacin | MIC mg/L | whole group | <= 16 | 32 | >= 64 | yes |
| AMK Amikacin | MIC mg/L | ORG-078 | <= 16 | 32 | >= 64 | yes |
| AMK Amikacin | disk mm | ORG-078 | >= 17 | 15-16 | <= 14 | yes |
| ATM Aztreonam | MIC mg/L | whole group | <= 8 | 16 | >= 32 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| ATM Aztreonam | MIC mg/L | ORG-078 | <= 4 | 8 | >= 16 | yes |
| ATM Aztreonam | disk mm | ORG-078 | >= 21 | 18-20 | <= 17 | yes |
| CAZ Ceftazidime | MIC mg/L | whole group | <= 8 | 16 | >= 32 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| CAZ Ceftazidime | MIC mg/L | ORG-078 | <= 4 | 8 | >= 16 | yes |
| CAZ Ceftazidime | disk mm | ORG-078 | >= 21 | 18-20 | <= 17 | yes |
| CFP Cefoperazone | MIC mg/L | whole group | <= 16 | 32 | >= 64 | no |
| CHL Chloramphenicol | MIC mg/L | whole group | <= 8 | 16 | >= 32 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| CHL Chloramphenicol | MIC mg/L | ORG-078 | <= 8 | 16 | >= 32 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| CHL Chloramphenicol | disk mm | ORG-078 | >= 18 | 13-17 | <= 12 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| CIP Ciprofloxacin | MIC mg/L | whole group | <= 1 | 2 | >= 4 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| CIP Ciprofloxacin | MIC mg/L | ORG-078 | <= 1 | 2 | >= 4 | yes |
| CIP Ciprofloxacin | disk mm | ORG-078 | >= 21 | 16-20 | <= 15 | yes |
| CRO Ceftriaxone | MIC mg/L | whole group | <= 8 | 16-32 | >= 64 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| CRO Ceftriaxone | MIC mg/L | ORG-078 | <= 1 | 2 | >= 4 | yes |
| CRO Ceftriaxone | disk mm | ORG-078 | >= 23 | 20-22 | <= 19 | yes |
| CTX Cefotaxime | MIC mg/L | whole group | <= 8 | 16-32 | >= 64 | no |
| CTX Cefotaxime | MIC mg/L | ORG-078 | <= 1 | 2 | >= 4 | yes |
| CTX Cefotaxime | disk mm | ORG-078 | >= 26 | 23-25 | <= 22 | yes |
| CXM Cefuroxime | MIC mg/L | ORG-078 (parenteral) | <= 8 | 16 | >= 32 | yes |
| CXM Cefuroxime | disk mm | ORG-078 (parenteral) | >= 18 | 15-17 | <= 14 | yes |
| DOR Doripenem | MIC mg/L | ORG-078 | <= 1 | 2 | >= 4 | yes |
| DOR Doripenem | disk mm | ORG-078 | >= 23 | 20-22 | <= 19 | yes |
| DOX Doxycycline | MIC mg/L | whole group | <= 4 | 8 | >= 16 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| ETP Ertapenem | MIC mg/L | ORG-078 | <= 0.5 | 1 | >= 2 | yes |
| ETP Ertapenem | disk mm | ORG-078 | >= 22 | 19-21 | <= 18 | yes |
| FEP Cefepime | MIC mg/L | whole group | <= 8 | 16 | >= 32 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| FEP Cefepime | MIC mg/L | ORG-078 | <= 2 | 4-8 | >= 16 | yes |
| FEP Cefepime | disk mm | ORG-078 | >= 25 | 19-24 | <= 18 | yes |
| FOX Cefoxitin screen | MIC mg/L | ORG-078 | <= 8 | 16 | >= 32 | yes |
| FOX Cefoxitin screen | disk mm | ORG-078 | >= 18 | 15-17 | <= 14 | yes |
| GAT Gatifloxacin | MIC mg/L | whole group | <= 2 | 4 | >= 8 | differs: Gatifloxacin not listed on FDA STIC website |
| GEN Gentamicin | MIC mg/L | whole group | <= 4 | 8 | >= 16 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| GEN Gentamicin | MIC mg/L | ORG-078 | <= 4 | 8 | >= 16 | yes |
| GEN Gentamicin | disk mm | ORG-078 | >= 15 | 13-14 | <= 12 | yes |
| IPM Imipenem | MIC mg/L | whole group | <= 4 | 8 | >= 16 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| IPM Imipenem | MIC mg/L | ORG-078 | <= 1 | 2 | >= 4 | yes |
| IPM Imipenem | disk mm | ORG-078 | >= 23 | 20-22 | <= 19 | yes |
| LOM Lomefloxacin | MIC mg/L | whole group | <= 2 | 4 | >= 8 | differs: Lomefloxacin not listed on FDA STIC website |
| LVX Levofloxacin | MIC mg/L | whole group | <= 2 | 4 | >= 8 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| LVX Levofloxacin | MIC mg/L | ORG-078 | <= 2 | 4 | >= 8 | yes |
| LVX Levofloxacin | disk mm | ORG-078 | >= 17 | 14-16 | <= 13 | yes |
| MEM Meropenem | MIC mg/L | whole group | <= 4 | 8 | >= 16 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| MEM Meropenem | MIC mg/L | ORG-078 | <= 1 | 2 | >= 4 | yes |
| MEM Meropenem | disk mm | ORG-078 | >= 23 | 20-22 | <= 19 | yes |
| MNO Minocycline | MIC mg/L | whole group | <= 4 | 8 | >= 16 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| MOX Moxalactam | MIC mg/L | whole group | <= 8 | 16-32 | >= 64 | differs: Moxalactam not listed on FDA STIC website |
| NET Netilmicin | MIC mg/L | whole group | <= 8 | 16 | >= 32 | differs: Netilmicin not listed on FDA STIC website |
| NOR Norfloxacin | MIC mg/L | whole group | <= 4 | 8 | >= 16 | differs: Norfloxacin not listed on FDA STIC website. |
| OFX Ofloxacin | MIC mg/L | whole group | <= 2 | 4 | >= 8 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| PIP Piperacillin | MIC mg/L | whole group | <= 16 | 32-64 | >= 128 | differs: Piperacillin not listed on FDA STIC website |
| SUL Sulfonamides | MIC mg/L | whole group | <= 256 | - | >= 512 | differs: Sulfamethoxazole and sulfisoxazole are not listed on FDA STIC website |
| SXT Trimethoprim-sulfamethoxazole | MIC mg/L | whole group | <= 2/38 | - | >= 4/76 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| SXT Trimethoprim-sulfamethoxazole | MIC mg/L | ORG-078 | <= 2/38 | - | >= 4/76 | yes |
| SXT Trimethoprim-sulfamethoxazole | disk mm | ORG-078 | >= 16 | 11-15 | <= 10 | yes |
| TCC Ticarcillin-clavulanate | MIC mg/L | whole group | <= 16/2 | 32/2-64/2 | >= 128/2 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| TCY Tetracycline | MIC mg/L | whole group | <= 4 | 8 | >= 16 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| TCY Tetracycline | MIC mg/L | ORG-078 | <= 4 | 8 | >= 16 | yes |
| TCY Tetracycline | disk mm | ORG-078 | >= 15 | 12-14 | <= 11 | yes |
| TOB Tobramycin | MIC mg/L | whole group | <= 4 | 8 | >= 16 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| TZP Piperacillin-tazobactam | MIC mg/L | whole group | <= 16/4 | 32/4-64/4 | >= 128/4 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| TZP Piperacillin-tazobactam | MIC mg/L | ORG-078 | <= 16/4 | 32/4-64/4 | >= 128/4 | yes |
| TZP Piperacillin-tazobactam | disk mm | ORG-078 | >= 21 | 18-20 | <= 17 | yes |
| ZOX Ceftizoxime | MIC mg/L | whole group | <= 8 | 16-32 | >= 64 | differs: Ceftizoxime not listed on FDA STIC website |

**Intrinsic resistance in this group**

- DAL: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane
- DAP: do_not_test - Daptomycin does not cross the Gram negative outer membrane
- FUS: do_not_test - Fusidic acid has no Gram negative activity
- LNZ: do_not_test - Linezolid has no useful Gram negative activity
- ORI: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane
- TEC: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane
- TLV: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane
- TZD: do_not_test - Linezolid has no useful Gram negative activity
- VAN: do_not_test - The glycopeptide molecule is too large to cross the Gram negative outer membrane

## AG-08 Staphylococcus species / المكورات العنقودية
CLSI reference: Table 2C
Method note: Cefoxitin disk or MIC decides methicillin. Vancomycin needs an MIC, never a disk.

Organisms: Staphylococcus aureus (ORG-001), Staphylococcus epidermidis (ORG-002), Staphylococcus haemolyticus (ORG-003), Staphylococcus saprophyticus (ORG-004), Staphylococcus lugdunensis (ORG-005), Coagulase negative staphylococci (ORG-006)

**Method** disk_diffusion on Mueller-Hinton agar, ambient atmosphere, 16-18 for most agents, a full 24 for cefoxitin and vancomycin hours at 35 degrees.
QC strain: Staphylococcus aureus ATCC 25923 and ATCC 29213
Pitfall: Cefoxitin and vancomycin must be read at 24 hours. Incubation above 35 degrees suppresses the methicillin resistant subpopulation and produces a false susceptible result.

### P-009 - Staphylococcus from any site other than urine or a screening swab (any site)

| Agent | Tier | On the report | Released by | Comment |
|---|---|---|---|---|
| CLI Clindamycin | primary | held back until released | Released only when erythromycin is susceptible, or when the D-test is negative | A positive D-test is reported as clindamycin resistant with the reason stated. |
| ERY Erythromycin | primary | reported routinely | - | An erythromycin resistant isolate must have a D-test before clindamycin is released. |
| FOX Cefoxitin screen | primary | reported routinely | - | Reported as the methicillin result. Cefoxitin itself is never offered as therapy. |
| PEN Penicillin G | primary | reported routinely | - | Reportable only with a penicillinase test; a zone alone is not enough. |
| SXT Trimethoprim-sulfamethoxazole | primary | reported routinely | - | - |
| VAN Vancomycin | primary | reported routinely | - | MIC only. A vancomycin disk cannot detect reduced susceptibility in Staphylococcus aureus. |
| CIP Ciprofloxacin | secondary | reported selectively | - | - |
| DAP Daptomycin | secondary | reported selectively | - | Never for pneumonia: pulmonary surfactant inactivates it. |
| DOX Doxycycline | secondary | reported selectively | - | - |
| GEN Gentamicin | secondary | reported selectively | - | Never as monotherapy for a staphylococcal infection. |
| LNZ Linezolid | secondary | reported selectively | - | - |
| LVX Levofloxacin | secondary | reported selectively | - | - |
| RIF Rifampicin | secondary | held back until released | Released only for prosthetic or device infection, and only beside a second active agent | Never reported as a single agent: resistance appears during therapy. |
| TCY Tetracycline | secondary | reported selectively | - | - |
| CPT Ceftaroline | supplemental | on request only | - | The only beta-lactam reportable for a methicillin resistant isolate. |
| FUS Fusidic acid | supplemental | never reported | - | No CLSI breakpoint. Suppressed unless the lab names the standard it uses. |
| TGC Tigecycline | supplemental | on request only | - | - |

### P-010 - Staphylococcus from urine (group urine)
Staphylococcus saprophyticus in a young woman with cystitis is treated on the syndrome, not on the panel.

| Agent | Tier | On the report | Released by | Comment |
|---|---|---|---|---|
| FOX Cefoxitin screen | primary | reported routinely | - | The methicillin result still governs every beta-lactam. |
| NIT Nitrofurantoin | primary | reported routinely | - | - |
| SXT Trimethoprim-sulfamethoxazole | primary | reported routinely | - | - |
| CIP Ciprofloxacin | secondary | reported selectively | - | - |
| TMP Trimethoprim | secondary | on request only | - | - |

### P-011 - Staphylococcus aureus from a colonisation screen (group screening)
A screening isolate is not an infection. Only the decolonisation agents are reported and the report says the isolate is a coloniser.

| Agent | Tier | On the report | Released by | Comment |
|---|---|---|---|---|
| CLI Clindamycin | primary | never reported | - | Suppressed for the same reason. |
| FOX Cefoxitin screen | primary | reported routinely | - | Declares whether the coloniser is MRSA, which is the point of the screen. |
| MUP Mupirocin | primary | reported routinely | - | Decolonisation only. A mupirocin result must never be read as treatment for an infection. |
| VAN Vancomycin | primary | never reported | - | Suppressed. A screening isolate is not an infection and a systemic agent on a screening report invites treatment of a coloniser. |

**Breakpoints for this group (80)**

| Agent | Method | Applies to | S | I or SDD | R | FDA |
|---|---|---|---|---|---|---|
| AZM Azithromycin | MIC mg/L | whole group | <= 2 | 4 | >= 8 | yes |
| AZM Azithromycin | disk mm | whole group | >= 18 | 14-17 | <= 13 | yes |
| CHL Chloramphenicol | MIC mg/L | whole group | <= 8 | 16 | >= 32 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| CHL Chloramphenicol | disk mm | whole group | >= 18 | 13-17 | <= 12 | differs: FDA STIC website does not recognize BPs |
| CIP Ciprofloxacin | MIC mg/L | whole group | <= 1 | 2 | >= 4 | yes |
| CIP Ciprofloxacin | disk mm | whole group | >= 21 | 16-20 | <= 15 | yes |
| CLI Clindamycin | MIC mg/L | whole group | <= 0.5 | 1-2 | >= 4 | yes |
| CLI Clindamycin | disk mm | whole group | >= 21 | 15-20 | <= 14 | yes |
| CLR Clarithromycin | MIC mg/L | whole group | <= 2 | 4 | >= 8 | yes |
| CLR Clarithromycin | disk mm | whole group | >= 18 | 14-17 | <= 13 | yes |
| CPT Ceftaroline | MIC mg/L | ORG-001 | <= 1 | 2-4 (SDD) [SDD, a higher dose, not intermediate] | >= 8 | yes |
| CPT Ceftaroline | disk mm | ORG-001 | >= 25 | 20-24 | <= 19 | yes |
| DAL Dalbavancin | MIC mg/L | ORG-001 | <= 0.25 | - | - | yes |
| DAP Daptomycin | MIC mg/L | whole group | <= 1 | - | - | yes |
| DOX Doxycycline | MIC mg/L | whole group | <= 4 | 8 | >= 16 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| DOX Doxycycline | disk mm | whole group | >= 16 | 13-15 | <= 12 | differs: FDA STIC website does not recognize BPs |
| DTH Dirithromycin | MIC mg/L | whole group | <= 2 | 4 | >= 8 | differs: Dirithromycin not listed on FDA STIC website |
| DTH Dirithromycin | disk mm | whole group | >= 19 | 16-18 | <= 15 | differs: Dirithromycin not listed on FDA STIC website |
| ENX Enoxacin | MIC mg/L | whole group | <= 2 | 4 | >= 8 | differs: for UTI only; Enoxacin not listed on FDA STIC website |
| ENX Enoxacin | disk mm | whole group | >= 18 | 15-17 | <= 14 | differs: Enoxacin not listed on FDA STIC website |
| ERY Erythromycin | MIC mg/L | whole group | <= 0.5 | 1-4 | >= 8 | yes |
| ERY Erythromycin | disk mm | whole group | >= 23 | 14-22 | <= 13 | yes |
| FLE Fleroxacin | MIC mg/L | whole group | <= 2 | 4 | >= 8 | differs: Fleroxacin not listed on FDA STIC website. |
| FLE Fleroxacin | disk mm | whole group | >= 19 | 16-18 | <= 15 | differs: Fleroxacin not listed on FDA STIC website |
| FOX Cefoxitin screen | MIC mg/L | ORG-001 | <= 4 | - | >= 8 | yes |
| FOX Cefoxitin screen | MIC mg/L | ORG-005 | <= 4 | - | >= 8 | yes |
| FOX Cefoxitin screen | disk mm | ORG-001 | >= 22 | - | <= 21 | yes |
| FOX Cefoxitin screen | disk mm | ORG-005 | >= 22 | - | <= 21 | yes |
| FOX Cefoxitin screen | disk mm | ORG-006 (coagulase negative staphylococci other than Staphylococcus lugdunensis) | >= 25 | - | <= 24 | yes |
| GAT Gatifloxacin | MIC mg/L | whole group | <= 0.5 | 1 | >= 2 | differs: Gatifloxacin not listed on FDA STIC website |
| GAT Gatifloxacin | disk mm | whole group | >= 23 | 20-22 | <= 19 | differs: Gatifloxacin not listed on FDA STIC website |
| GEN Gentamicin | MIC mg/L | whole group | <= 4 | 8 | >= 16 | yes |
| GEN Gentamicin | disk mm | whole group | >= 15 | 13-14 | <= 12 | yes |
| GRX Grepafloxacin | MIC mg/L | whole group | <= 1 | 2 | >= 4 | differs: Grepafloxacin not listed on FDA STIC website. |
| GRX Grepafloxacin | disk mm | whole group | >= 18 | 15-17 | <= 14 | differs: Grepafloxacin not listed on FDA STIC website |
| LFM Lefamulin | MIC mg/L | ORG-001 | <= 0.25 | - | - | yes |
| LFM Lefamulin | disk mm | ORG-001 | >= 23 | - | - | yes |
| LNZ Linezolid | MIC mg/L | whole group | <= 4 | - | >= 8 | yes |
| LNZ Linezolid | disk mm | whole group | >= 26 | 23-25 | <= 22 | yes |
| LOM Lomefloxacin | MIC mg/L | whole group | <= 2 | 4 | >= 8 | differs: Lomefloxacin not listed on FDA STIC website |
| LOM Lomefloxacin | disk mm | whole group | >= 22 | 19-21 | <= 18 | differs: Lomefloxacin not listed on FDA STIC website |
| LVX Levofloxacin | MIC mg/L | whole group | <= 1 | 2 | >= 4 | differs: FDA STIC website lists BPs for MSSA only |
| LVX Levofloxacin | disk mm | whole group | >= 19 | 16-18 | <= 15 | differs: FDA BPs are for MRSA only |
| MFX Moxifloxacin | MIC mg/L | whole group | <= 0.5 | 1 | >= 2 | yes |
| MFX Moxifloxacin | disk mm | whole group | >= 24 | 21-23 | <= 20 | yes |
| MNO Minocycline | MIC mg/L | whole group | <= 4 | 8 | >= 16 | yes |
| MNO Minocycline | disk mm | whole group | >= 19 | 15-18 | <= 14 | yes |
| NIT Nitrofurantoin | MIC mg/L | whole group | <= 32 | 64 | >= 128 | yes |
| NIT Nitrofurantoin | disk mm | whole group | >= 17 | 15-16 | <= 14 | yes |
| NOR Norfloxacin | MIC mg/L | whole group | <= 4 | 8 | >= 16 | differs: Norfloxacin not listed on FDA STIC website; CLSI BPs removed in 2019, reinstated in 2020 |
| NOR Norfloxacin | disk mm | whole group | >= 17 | 13-16 | <= 12 | differs: Norfloxacin not listed on FDA STIC website |
| OFX Ofloxacin | MIC mg/L | whole group | <= 1 | 2 | >= 4 | differs: *FDA STIC website lists BPs as 2/4/8 for MSSA only |
| OFX Ofloxacin | disk mm | whole group | >= 18 | 15-17 | <= 14 | differs: FDA BPs are for MSSA only |
| ORI Oritavancin | MIC mg/L | ORG-001 | <= 0.125 | - | - | yes |
| OXA Oxacillin | MIC mg/L | ORG-001 | <= 2 | - | >= 4 | yes |
| OXA Oxacillin | MIC mg/L | ORG-005 | <= 2 | - | >= 4 | yes |
| OXA Oxacillin | MIC mg/L | ORG-006 (coagulase negative staphylococci other than Staphylococcus lugdunensis) | <= 0.5 | - | >= 1 | yes |
| OXA Oxacillin | disk mm | ORG-002 (Staphylococcus epidermidis; the veterinary species in this group are not in this system's vocabulary) | >= 18 | - | <= 17 | yes |
| PEN Penicillin G | MIC mg/L | whole group | <= 0.125 | - | >= 0.25 | yes |
| PEN Penicillin G | disk mm | whole group | >= 29 | - | <= 28 | yes |
| QDA Quinupristin-dalfopristin | MIC mg/L | ORG-001 | <= 1 | 2 | >= 4 | yes |
| QDA Quinupristin-dalfopristin | disk mm | ORG-001 | >= 19 | 16-18 | <= 15 | yes |
| RIF Rifampicin | MIC mg/L | whole group | <= 1 | 2 | >= 4 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| RIF Rifampicin | disk mm | whole group | >= 20 | 17-19 | <= 16 | differs: FDA STIC website does not recognize BPs |
| SPX Sparfloxacin | MIC mg/L | whole group | <= 0.5 | 1 | >= 2 | differs: Sparfloxacin not listed on FDA STIC website |
| SPX Sparfloxacin | disk mm | whole group | >= 19 | 16-18 | <= 15 | differs: Sparfloxacin not listed on FDA STIC website |
| SUL Sulfonamides | MIC mg/L | whole group | <= 256 | - | >= 512 | differs: Sulfamethoxazole and sulfisoxazole not listed on FDA STIC website |
| SUL Sulfonamides | disk mm | whole group | >= 17 | 13-16 | <= 12 | differs: Triple Sulfa not listed on FDA STIC website |
| SXT Trimethoprim-sulfamethoxazole | MIC mg/L | whole group | <= 2/38 | - | >= 4/76 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| SXT Trimethoprim-sulfamethoxazole | disk mm | whole group | >= 16 | 11-15 | <= 10 | differs: FDA STIC website does not recognize BPs |
| TCY Tetracycline | MIC mg/L | whole group | <= 4 | 8 | >= 16 | yes |
| TCY Tetracycline | disk mm | whole group | >= 19 | 15-18 | <= 14 | yes |
| TEC Teicoplanin | MIC mg/L | whole group | <= 8 | 16 | >= 32 | differs: Teicoplanin not listed on FDA STIC website |
| TLV Telavancin | MIC mg/L | ORG-001 | <= 0.125 | - | - | yes |
| TMP Trimethoprim | MIC mg/L | whole group | <= 8 | - | >= 16 | yes |
| TMP Trimethoprim | disk mm | whole group | >= 16 | 11-15 | <= 10 | yes |
| TZD Tedizolid | MIC mg/L | ORG-001 | <= 0.5 | 1 | >= 2 | yes |
| TZD Tedizolid | disk mm | ORG-001 | >= 19 | 16-18 | <= 15 | yes |
| VAN Vancomycin | MIC mg/L | ORG-001 | <= 2 | 4-8 | >= 16 | yes |
| VAN Vancomycin | MIC mg/L | ORG-006 (staphylococci other than Staphylococcus aureus) | <= 4 | 8-16 | >= 32 | yes |

## AG-09 Enterococcus species / المكورات المعوية
CLSI reference: Table 2D
Method note: Disk diffusion or MIC. High level aminoglycoside screens are separate tests, not susceptibility results.

Organisms: Enterococcus faecalis (ORG-015), Enterococcus faecium (ORG-016)

**Method** disk_diffusion on Mueller-Hinton agar, ambient atmosphere, 16-18, and a full 24 for vancomycin hours at 35 degrees.
QC strain: Enterococcus faecalis ATCC 29212
Pitfall: Vancomycin zones are read at 24 hours with transmitted light: any haze inside the zone is resistance.

### P-012 - Enterococcus from any site other than urine (any site)

| Agent | Tier | On the report | Released by | Comment |
|---|---|---|---|---|
| AMP Ampicillin | primary | reported routinely | - | The first line agent. Enterococcus faecium is usually resistant; Enterococcus faecalis usually is not. |
| CRO Ceftriaxone | primary | never reported | - | Suppressed and reported resistant from the intrinsic resistance table. No cephalosporin treats an enterococcus. |
| GEH Gentamicin high-level synergy screen | primary | reported routinely | - | A synergy screen, not a susceptibility result. It answers whether a cell wall agent plus gentamicin will work together. |
| SXT Trimethoprim-sulfamethoxazole | primary | never reported | - | Suppressed. It appears active in vitro and fails in the patient because the organism uses exogenous folate. |
| VAN Vancomycin | primary | reported routinely | - | Read at a full 24 hours. Any haze within the zone is resistance. |
| DAP Daptomycin | secondary | held back until released | Released when the isolate is vancomycin resistant | Never for pneumonia. |
| LNZ Linezolid | secondary | held back until released | Released when the isolate is vancomycin resistant, or ampicillin resistant in a serious infection | - |
| STH Streptomycin high-level synergy screen | secondary | reported selectively | - | Reported when the gentamicin screen is positive. |
| TEC Teicoplanin | supplemental | on request only | - | No CLSI breakpoint; EUCAST has one and the report must name which standard was used. |
| TGC Tigecycline | supplemental | on request only | - | - |

### P-013 - Enterococcus from urine (group urine)
Urinary enterococci need fewer agents, not more: nitrofurantoin and fosfomycin cover Enterococcus faecalis cystitis.

| Agent | Tier | On the report | Released by | Comment |
|---|---|---|---|---|
| AMP Ampicillin | primary | reported routinely | - | - |
| GEH Gentamicin high-level synergy screen | primary | never reported | - | Suppressed for an uncomplicated urinary isolate: a synergy screen answers a question about endocarditis therapy, not about cystitis. |
| NIT Nitrofurantoin | primary | reported routinely | - | Covers Enterococcus faecalis cystitis. |
| VAN Vancomycin | primary | reported routinely | - | - |
| FOS Fosfomycin | secondary | reported selectively | Reported for Enterococcus faecalis only | The CLSI breakpoint covers Enterococcus faecalis from urine only. |

**Breakpoints for this group (43)**

| Agent | Method | Applies to | S | I or SDD | R | FDA |
|---|---|---|---|---|---|---|
| AMP Ampicillin | MIC mg/L | whole group | <= 8 | - | >= 16 | yes |
| AMP Ampicillin | disk mm | whole group | >= 17 | - | <= 16 | yes |
| CHL Chloramphenicol | MIC mg/L | whole group | <= 8 | 16 | >= 32 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| CHL Chloramphenicol | disk mm | whole group | >= 18 | 13-17 | <= 12 | differs: FDA STIC website does not recognize BPs |
| CIP Ciprofloxacin | MIC mg/L | whole group | <= 1 | 2 | >= 4 | yes |
| CIP Ciprofloxacin | disk mm | whole group | >= 21 | 16-20 | <= 15 | yes |
| DAL Dalbavancin | MIC mg/L | ORG-015 | <= 0.25 | - | - | yes |
| DAP Daptomycin | MIC mg/L | whole group (enterococci other than Enterococcus faecalis and Enterococcus faecium) | <= 2 | 4 | >= 8 | yes |
| DAP Daptomycin | MIC mg/L | ORG-015 | <= 2 | 4 | >= 8 | yes |
| DAP Daptomycin | MIC mg/L | ORG-016 | - | <=4 (SDD) [SDD, a higher dose, not intermediate] | >= 8 | yes |
| DOX Doxycycline | MIC mg/L | whole group | <= 4 | 8 | >= 16 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| DOX Doxycycline | disk mm | whole group | >= 16 | 13-15 | <= 12 | differs: FDA STIC website does not recognize BPs |
| ERY Erythromycin | MIC mg/L | whole group | <= 0.5 | 1-4 | >= 8 | yes |
| ERY Erythromycin | disk mm | whole group | >= 23 | 14-22 | <= 13 | yes |
| FOS Fosfomycin | MIC mg/L | ORG-015 | <= 64 | 128 | >= 256 | yes |
| FOS Fosfomycin | disk mm | ORG-015 (urinary isolates only; group urine) | >= 16 | 13-15 | <= 12 | yes |
| GAT Gatifloxacin | MIC mg/L | whole group | <= 2 | 4 | >= 8 | differs: Gatifloxacin not listed on FDA STIC website |
| GAT Gatifloxacin | disk mm | whole group | >= 18 | 15-17 | <= 14 | differs: Gatifloxacin not listed on FDA STIC website |
| LNZ Linezolid | MIC mg/L | whole group | <= 2 | 4 | >= 8 | yes |
| LNZ Linezolid | disk mm | whole group | >= 23 | 21-22 | <= 20 | yes |
| LVX Levofloxacin | MIC mg/L | whole group | <= 2 | 4 | >= 8 | yes |
| LVX Levofloxacin | disk mm | whole group | >= 17 | 14-16 | <= 13 | yes |
| MNO Minocycline | MIC mg/L | whole group | <= 4 | 8 | >= 16 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| MNO Minocycline | disk mm | whole group | >= 19 | 15-18 | <= 14 | differs: FDA STIC website does not recognize BPs |
| NIT Nitrofurantoin | MIC mg/L | whole group | <= 32 | 64 | >= 128 | yes |
| NIT Nitrofurantoin | disk mm | whole group | >= 17 | 15-16 | <= 14 | yes |
| NOR Norfloxacin | MIC mg/L | whole group | <= 4 | 8 | >= 16 | differs: Norfloxacin not listed on FDA STIC website. |
| NOR Norfloxacin | disk mm | whole group | >= 17 | 13-16 | <= 12 | differs: Norfloxacin not listed on FDA STIC website |
| ORI Oritavancin | MIC mg/L | ORG-015 | <= 0.125 | - | - | yes |
| PEN Penicillin G | MIC mg/L | whole group | <= 8 | - | >= 16 | yes |
| PEN Penicillin G | disk mm | whole group | >= 15 | - | <= 14 | yes |
| QDA Quinupristin-dalfopristin | MIC mg/L | ORG-016 (vancomycin resistant Enterococcus faecium only) | <= 1 | 2 | >= 4 | differs: E. faecium (VRE) only; FDA STIC website does not recognize BPs |
| QDA Quinupristin-dalfopristin | disk mm | ORG-016 (vancomycin resistant Enterococcus faecium only) | >= 19 | 16-18 | <= 15 | differs: FDA STIC website does not recognize BPs |
| RIF Rifampicin | MIC mg/L | whole group | <= 1 | 2 | >= 4 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| RIF Rifampicin | disk mm | whole group | >= 20 | 17-19 | <= 16 | differs: FDA STIC website does not recognize BPs |
| TCY Tetracycline | MIC mg/L | whole group | <= 4 | 8 | >= 16 | yes |
| TCY Tetracycline | disk mm | whole group | >= 19 | 15-18 | <= 14 | yes |
| TEC Teicoplanin | MIC mg/L | whole group | <= 8 | 16 | >= 32 | differs: Teicoplanin not listed on FDA STIC website |
| TEC Teicoplanin | disk mm | whole group | >= 14 | 11-13 | <= 10 | differs: Teicoplanin not listed on FDA STIC website |
| TLV Telavancin | MIC mg/L | ORG-015 | <= 0.25 | - | - | yes |
| TZD Tedizolid | MIC mg/L | ORG-015 | <= 0.5 | - | - | yes |
| VAN Vancomycin | MIC mg/L | whole group | <= 4 | 8-16 | >= 32 | yes |
| VAN Vancomycin | disk mm | whole group | >= 17 | 15-16 | <= 14 | yes |

**Intrinsic resistance in this group**

- AMK: do_not_test - Low level intrinsic aminoglycoside resistance from poor cell wall uptake
- BPR: report_resistant - Low affinity penicillin binding protein 5
- CAT: report_resistant - Low affinity penicillin binding protein 5
- CAZ: report_resistant - Low affinity penicillin binding protein 5
- CDN: report_resistant - Low affinity penicillin binding protein 5
- CDR: report_resistant - Low affinity penicillin binding protein 5
- CEC: report_resistant - Low affinity penicillin binding protein 5
- CFM: report_resistant - Low affinity penicillin binding protein 5
- CFP: report_resistant - Low affinity penicillin binding protein 5
- CID: report_resistant - Low affinity penicillin binding protein 5
- CLI: report_resistant - Intrinsic clindamycin resistance
- CPD: report_resistant - Low affinity penicillin binding protein 5
- CPR: report_resistant - Low affinity penicillin binding protein 5
- CPT: report_resistant - Low affinity penicillin binding protein 5
- CRO: report_resistant - Low affinity penicillin binding protein 5
- CTB: report_resistant - Low affinity penicillin binding protein 5
- CTX: report_resistant - Low affinity penicillin binding protein 5
- CXM: report_resistant - Low affinity penicillin binding protein 5
- CZO: report_resistant - Low affinity penicillin binding protein 5
- FEP: report_resistant - Low affinity penicillin binding protein 5
- GEN: do_not_test - Low level intrinsic aminoglycoside resistance from poor cell wall uptake
- KAN: do_not_test - Low level intrinsic aminoglycoside resistance from poor cell wall uptake
- MAN: report_resistant - Low affinity penicillin binding protein 5
- NET: do_not_test - Low level intrinsic aminoglycoside resistance from poor cell wall uptake
- PLZ: do_not_test - Low level intrinsic aminoglycoside resistance from poor cell wall uptake
- SLF: do_not_test - Enterococci take up exogenous folate, which the laboratory medium supplies
- SMX: do_not_test - Enterococci take up exogenous folate, which the laboratory medium supplies
- STR: do_not_test - Low level intrinsic aminoglycoside resistance from poor cell wall uptake
- SUL: do_not_test - Enterococci take up exogenous folate, which the laboratory medium supplies
- SXT: do_not_test - Enterococci take up exogenous folate, which the laboratory medium supplies
- TMP: do_not_test - Enterococci take up exogenous folate, which the laboratory medium supplies
- TOB: do_not_test - Low level intrinsic aminoglycoside resistance from poor cell wall uptake
- ZOX: report_resistant - Low affinity penicillin binding protein 5

## AG-10 Haemophilus influenzae and Haemophilus parainfluenzae / المستدمية النزلية والنظيرة
CLSI reference: Table 2E
Method note: Haemophilus test medium, 5 percent carbon dioxide, 20 to 24 hours.

Organisms: Haemophilus influenzae (ORG-057), Haemophilus parainfluenzae (ORG-058)

**Method** disk_diffusion on Haemophilus test medium, co2 atmosphere, 16-18 hours at 35 degrees.
QC strain: Haemophilus influenzae ATCC 49247
Pitfall: Haemophilus test medium is mandatory; Mueller-Hinton gives no growth and a false reading.

### P-014 - Haemophilus influenzae or parainfluenzae (any site)

| Agent | Tier | On the report | Released by | Comment |
|---|---|---|---|---|
| AMC Amoxicillin-clavulanate | primary | reported routinely | - | - |
| AMP Ampicillin | primary | reported routinely | - | Reported with a beta-lactamase test: a beta-lactamase positive isolate is ampicillin resistant whatever the zone. |
| AZM Azithromycin | primary | reported routinely | - | - |
| CRO Ceftriaxone | primary | reported routinely | - | - |
| SXT Trimethoprim-sulfamethoxazole | primary | reported routinely | - | - |
| CIP Ciprofloxacin | secondary | reported selectively | - | - |
| CXM Cefuroxime | secondary | reported selectively | - | - |
| MEM Meropenem | secondary | reported selectively | - | - |
| CHL Chloramphenicol | supplemental | on request only | - | - |

**Breakpoints for this group (171)**

| Agent | Method | Applies to | S | I or SDD | R | FDA |
|---|---|---|---|---|---|---|
| AMC Amoxicillin-clavulanate | MIC mg/L | ORG-057 | <= 2/1 | 4/2 | >= 8/4 | yes |
| AMC Amoxicillin-clavulanate | MIC mg/L | ORG-058 | <= 2/1 | 4/2 | >= 8/4 | yes |
| AMP Ampicillin | MIC mg/L | ORG-057 | <= 1 | 2 | >= 4 | yes |
| AMP Ampicillin | MIC mg/L | ORG-058 | <= 1 | 2 | >= 4 | yes |
| AMP Ampicillin | disk mm | ORG-057 | >= 22 | 19-21 | <= 18 | yes |
| AMP Ampicillin | disk mm | ORG-058 | >= 22 | 19-21 | <= 18 | yes |
| ATM Aztreonam | MIC mg/L | ORG-057 | <= 2 | - | - | yes |
| ATM Aztreonam | MIC mg/L | ORG-058 | <= 2 | - | - | yes |
| ATM Aztreonam | disk mm | ORG-057 | >= 26 | - | - | yes |
| ATM Aztreonam | disk mm | ORG-058 | >= 26 | - | - | yes |
| AZM Azithromycin | MIC mg/L | ORG-057 | <= 4 | - | - | yes |
| AZM Azithromycin | MIC mg/L | ORG-058 | <= 4 | - | - | yes |
| AZM Azithromycin | disk mm | ORG-057 | >= 12 | - | - | yes |
| AZM Azithromycin | disk mm | ORG-058 | >= 12 | - | - | yes |
| CAT Cefetamet | MIC mg/L | ORG-057 | <= 4 | 8 | >= 16 | differs: Cefetamet not listed on FDA STIC website. |
| CAT Cefetamet | MIC mg/L | ORG-058 | <= 4 | 8 | >= 16 | differs: Cefetamet not listed on FDA STIC website. |
| CAT Cefetamet | disk mm | ORG-057 | >= 18 | 15-17 | <= 14 | differs: Cefetamet not listed on FDA STIC website |
| CAT Cefetamet | disk mm | ORG-058 | >= 18 | 15-17 | <= 14 | differs: Cefetamet not listed on FDA STIC website |
| CAZ Ceftazidime | MIC mg/L | ORG-057 | <= 2 | - | - | yes |
| CAZ Ceftazidime | MIC mg/L | ORG-058 | <= 2 | - | - | yes |
| CAZ Ceftazidime | disk mm | ORG-057 | >= 26 | - | - | yes |
| CAZ Ceftazidime | disk mm | ORG-058 | >= 26 | - | - | yes |
| CDR Cefdinir | MIC mg/L | ORG-057 | <= 1 | - | - | yes |
| CDR Cefdinir | MIC mg/L | ORG-058 | <= 1 | - | - | yes |
| CDR Cefdinir | disk mm | ORG-057 | >= 20 | - | - | yes |
| CDR Cefdinir | disk mm | ORG-058 | >= 20 | - | - | yes |
| CEC Cefaclor | MIC mg/L | ORG-057 | <= 8 | 16 | >= 32 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| CEC Cefaclor | MIC mg/L | ORG-058 | <= 8 | 16 | >= 32 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| CEC Cefaclor | disk mm | ORG-057 | >= 20 | 17-19 | <= 16 | differs: FDA STIC website does not recognize BPs |
| CEC Cefaclor | disk mm | ORG-058 | >= 20 | 17-19 | <= 16 | differs: FDA STIC website does not recognize BPs |
| CFM Cefixime | MIC mg/L | ORG-057 | <= 1 | - | - | yes |
| CFM Cefixime | MIC mg/L | ORG-058 | <= 1 | - | - | yes |
| CFM Cefixime | disk mm | ORG-057 | >= 21 | - | - | yes |
| CFM Cefixime | disk mm | ORG-058 | >= 21 | - | - | yes |
| CHL Chloramphenicol | MIC mg/L | ORG-057 | <= 2 | 4 | >= 8 | yes |
| CHL Chloramphenicol | MIC mg/L | ORG-058 | <= 2 | 4 | >= 8 | yes |
| CHL Chloramphenicol | disk mm | ORG-057 | >= 29 | 26-28 | <= 25 | yes |
| CHL Chloramphenicol | disk mm | ORG-058 | >= 29 | 26-28 | <= 25 | yes |
| CID Cefonicid | MIC mg/L | ORG-057 | <= 4 | 8 | >= 16 | differs: Cefonicid not listed on FDA STIC website |
| CID Cefonicid | MIC mg/L | ORG-058 | <= 4 | 8 | >= 16 | differs: Cefonicid not listed on FDA STIC website |
| CID Cefonicid | disk mm | ORG-057 | >= 20 | 17-19 | <= 16 | differs: Cefonicid not listed on FDA STIC website |
| CID Cefonicid | disk mm | ORG-058 | >= 20 | 17-19 | <= 16 | differs: Cefonicid not listed on FDA STIC website |
| CIP Ciprofloxacin | MIC mg/L | ORG-057 | <= 1 | - | - | yes |
| CIP Ciprofloxacin | MIC mg/L | ORG-058 | <= 1 | - | - | yes |
| CIP Ciprofloxacin | disk mm | ORG-057 | >= 21 | - | - | yes |
| CIP Ciprofloxacin | disk mm | ORG-058 | >= 21 | - | - | yes |
| CLR Clarithromycin | MIC mg/L | ORG-057 | <= 8 | 16 | >= 32 | yes |
| CLR Clarithromycin | MIC mg/L | ORG-058 | <= 8 | 16 | >= 32 | yes |
| CLR Clarithromycin | disk mm | ORG-057 | >= 13 | 11-12 | <= 10 | yes |
| CLR Clarithromycin | disk mm | ORG-058 | >= 13 | 11-12 | <= 10 | yes |
| CPD Cefpodoxime | MIC mg/L | ORG-057 | <= 2 | - | - | yes |
| CPD Cefpodoxime | MIC mg/L | ORG-058 | <= 2 | - | - | yes |
| CPD Cefpodoxime | disk mm | ORG-057 | >= 21 | - | - | yes |
| CPD Cefpodoxime | disk mm | ORG-058 | >= 21 | - | - | yes |
| CPR Cefprozil | MIC mg/L | ORG-057 | <= 8 | 16 | >= 32 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| CPR Cefprozil | MIC mg/L | ORG-058 | <= 8 | 16 | >= 32 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| CPR Cefprozil | disk mm | ORG-057 | >= 18 | 15-17 | <= 14 | differs: FDA STIC website does not recognize BPs |
| CPR Cefprozil | disk mm | ORG-058 | >= 18 | 15-17 | <= 14 | differs: FDA STIC website does not recognize BPs |
| CPT Ceftaroline | MIC mg/L | ORG-057 | <= 0.5 | - | - | yes |
| CPT Ceftaroline | MIC mg/L | ORG-058 | <= 0.5 | - | - | yes |
| CPT Ceftaroline | disk mm | ORG-057 | >= 30 | - | - | yes |
| CPT Ceftaroline | disk mm | ORG-058 | >= 30 | - | - | yes |
| CRO Ceftriaxone | MIC mg/L | ORG-057 | <= 2 | - | - | yes |
| CRO Ceftriaxone | MIC mg/L | ORG-058 | <= 2 | - | - | yes |
| CRO Ceftriaxone | disk mm | ORG-057 | >= 26 | - | - | yes |
| CRO Ceftriaxone | disk mm | ORG-058 | >= 26 | - | - | yes |
| CTB Ceftibuten | MIC mg/L | ORG-057 | <= 2 | - | - | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| CTB Ceftibuten | MIC mg/L | ORG-058 | <= 2 | - | - | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| CTB Ceftibuten | disk mm | ORG-057 | >= 28 | - | - | differs: FDA STIC website does not recognize BPs |
| CTB Ceftibuten | disk mm | ORG-058 | >= 28 | - | - | differs: FDA STIC website does not recognize BPs |
| CTX Cefotaxime | MIC mg/L | ORG-057 | <= 2 | - | - | no |
| CTX Cefotaxime | MIC mg/L | ORG-058 | <= 2 | - | - | no |
| CTX Cefotaxime | disk mm | ORG-057 | >= 26 | - | - | differs: FDA STIC website does not recognize BPs |
| CTX Cefotaxime | disk mm | ORG-058 | >= 26 | - | - | differs: FDA STIC website does not recognize BPs |
| CXM Cefuroxime | MIC mg/L | ORG-057 | <= 4 | 8 | >= 16 | yes |
| CXM Cefuroxime | MIC mg/L | ORG-058 | <= 4 | 8 | >= 16 | yes |
| CXM Cefuroxime | disk mm | ORG-057 | >= 20 | 17-19 | <= 16 | yes |
| CXM Cefuroxime | disk mm | ORG-058 | >= 20 | 17-19 | <= 16 | yes |
| CZT Ceftolozane-tazobactam | MIC mg/L | ORG-057 | <= 0.5/4 | - | - | yes |
| DOR Doripenem | MIC mg/L | ORG-057 | <= 1 | - | - | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| DOR Doripenem | MIC mg/L | ORG-058 | <= 1 | - | - | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| DOR Doripenem | disk mm | ORG-057 | >= 16 | - | - | differs: FDA STIC website does not recognize BPs |
| DOR Doripenem | disk mm | ORG-058 | >= 16 | - | - | differs: FDA STIC website does not recognize BPs |
| ETP Ertapenem | MIC mg/L | ORG-057 | <= 0.5 | - | - | yes |
| ETP Ertapenem | MIC mg/L | ORG-058 | <= 0.5 | - | - | yes |
| ETP Ertapenem | disk mm | ORG-057 | >= 19 | - | - | yes |
| ETP Ertapenem | disk mm | ORG-058 | >= 19 | - | - | yes |
| FEP Cefepime | MIC mg/L | ORG-057 | <= 2 | - | - | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| FEP Cefepime | MIC mg/L | ORG-058 | <= 2 | - | - | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| FEP Cefepime | disk mm | ORG-057 | >= 26 | - | - | differs: FDA STIC website does not recognize BPs |
| FEP Cefepime | disk mm | ORG-058 | >= 26 | - | - | differs: FDA STIC website does not recognize BPs |
| FLE Fleroxacin | MIC mg/L | ORG-057 | <= 2 | - | - | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| FLE Fleroxacin | MIC mg/L | ORG-058 | <= 2 | - | - | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| FLE Fleroxacin | disk mm | ORG-057 | >= 19 | - | - | differs: Fleroxacin not listed on FDA STIC website |
| FLE Fleroxacin | disk mm | ORG-058 | >= 19 | - | - | differs: Fleroxacin not listed on FDA STIC website |
| GAT Gatifloxacin | MIC mg/L | ORG-057 | <= 1 | - | - | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| GAT Gatifloxacin | MIC mg/L | ORG-058 | <= 1 | - | - | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| GAT Gatifloxacin | disk mm | ORG-057 | >= 18 | - | - | differs: Gatifloxacin not listed on FDA STIC website |
| GAT Gatifloxacin | disk mm | ORG-058 | >= 18 | - | - | differs: Gatifloxacin not listed on FDA STIC website |
| GEM Gemifloxacin | MIC mg/L | ORG-057 | <= 0.12 | - | - | yes |
| GEM Gemifloxacin | MIC mg/L | ORG-058 | <= 0.12 | - | - | yes |
| GEM Gemifloxacin | disk mm | ORG-057 | >= 18 | - | - | yes |
| GEM Gemifloxacin | disk mm | ORG-058 | >= 18 | - | - | yes |
| GRX Grepafloxacin | MIC mg/L | ORG-057 | <= 0.5 | - | - | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| GRX Grepafloxacin | MIC mg/L | ORG-058 | <= 0.5 | - | - | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| GRX Grepafloxacin | disk mm | ORG-057 | >= 24 | - | - | differs: Grepafloxacin not listed on FDA STIC website |
| GRX Grepafloxacin | disk mm | ORG-058 | >= 24 | - | - | differs: Grepafloxacin not listed on FDA STIC website |
| IPM Imipenem | MIC mg/L | ORG-057 | <= 4 | - | - | yes |
| IPM Imipenem | MIC mg/L | ORG-058 | <= 4 | - | - | yes |
| IPM Imipenem | disk mm | ORG-057 | >= 16 | - | - | yes |
| IPM Imipenem | disk mm | ORG-058 | >= 16 | - | - | yes |
| LFM Lefamulin | MIC mg/L | ORG-057 | <= 2 | - | - | yes |
| LFM Lefamulin | MIC mg/L | ORG-058 | <= 2 | - | - | yes |
| LFM Lefamulin | disk mm | ORG-057 | >= 18 | - | - | yes |
| LFM Lefamulin | disk mm | ORG-058 | >= 18 | - | - | yes |
| LOM Lomefloxacin | MIC mg/L | ORG-057 | <= 2 | - | - | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| LOM Lomefloxacin | MIC mg/L | ORG-058 | <= 2 | - | - | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| LOM Lomefloxacin | disk mm | ORG-057 | >= 22 | - | - | differs: Lomefloxacin not listed on FDA STIC website |
| LOM Lomefloxacin | disk mm | ORG-058 | >= 22 | - | - | differs: Lomefloxacin not listed on FDA STIC website |
| LOR Loracarbef | MIC mg/L | ORG-057 | <= 8 | 16 | >= 32 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| LOR Loracarbef | MIC mg/L | ORG-058 | <= 8 | 16 | >= 32 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| LOR Loracarbef | disk mm | ORG-057 | >= 19 | 16-18 | <= 15 | differs: FDA STIC website does not recognize BPs |
| LOR Loracarbef | disk mm | ORG-058 | >= 19 | 16-18 | <= 15 | differs: FDA STIC website does not recognize BPs |
| LVX Levofloxacin | MIC mg/L | ORG-057 | <= 2 | - | - | yes |
| LVX Levofloxacin | MIC mg/L | ORG-058 | <= 2 | - | - | yes |
| LVX Levofloxacin | disk mm | ORG-057 | >= 17 | - | - | yes |
| LVX Levofloxacin | disk mm | ORG-058 | >= 17 | - | - | yes |
| MAN Cefamandole | MIC mg/L | ORG-057 | <= 4 | 8 | >= 16 | differs: Cefamandole not listed on FDA STIC website |
| MAN Cefamandole | MIC mg/L | ORG-058 | <= 4 | 8 | >= 16 | differs: Cefamandole not listed on FDA STIC website |
| MEM Meropenem | MIC mg/L | ORG-057 | <= 0.5 | - | - | yes |
| MEM Meropenem | MIC mg/L | ORG-058 | <= 0.5 | - | - | yes |
| MEM Meropenem | disk mm | ORG-057 | >= 20 | - | - | yes |
| MEM Meropenem | disk mm | ORG-058 | >= 20 | - | - | yes |
| MFX Moxifloxacin | MIC mg/L | ORG-057 | <= 1 | - | - | yes |
| MFX Moxifloxacin | MIC mg/L | ORG-058 | <= 1 | - | - | yes |
| MFX Moxifloxacin | disk mm | ORG-057 | >= 18 | - | - | yes |
| MFX Moxifloxacin | disk mm | ORG-058 | >= 18 | - | - | yes |
| OFX Ofloxacin | MIC mg/L | ORG-057 | <= 2 | - | - | yes |
| OFX Ofloxacin | MIC mg/L | ORG-058 | <= 2 | - | - | yes |
| OFX Ofloxacin | disk mm | ORG-057 | >= 16 | - | - | yes |
| OFX Ofloxacin | disk mm | ORG-058 | >= 16 | - | - | yes |
| RIF Rifampicin | MIC mg/L | ORG-057 | <= 1 | 2 | >= 4 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| RIF Rifampicin | MIC mg/L | ORG-058 | <= 1 | 2 | >= 4 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| RIF Rifampicin | disk mm | ORG-057 | >= 20 | 17-19 | <= 16 | differs: FDA STIC website does not recognize BPs |
| RIF Rifampicin | disk mm | ORG-058 | >= 20 | 17-19 | <= 16 | differs: FDA STIC website does not recognize BPs |
| SAM Ampicillin-sulbactam | MIC mg/L | ORG-057 | <= 2/1 | - | >= 4/2 | yes |
| SAM Ampicillin-sulbactam | MIC mg/L | ORG-058 | <= 2/1 | - | >= 4/2 | yes |
| SAM Ampicillin-sulbactam | disk mm | ORG-057 | >= 20 | - | <= 19 | yes |
| SAM Ampicillin-sulbactam | disk mm | ORG-058 | >= 20 | - | <= 19 | yes |
| SPX Sparfloxacin | MIC mg/L | ORG-057 | <= 0.25 | - | - | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| SPX Sparfloxacin | MIC mg/L | ORG-058 | <= 0.25 | - | - | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| SXT Trimethoprim-sulfamethoxazole | MIC mg/L | ORG-057 | <= 0.5/9.5 | 1/19-2/38 | >= 4/76 | yes |
| SXT Trimethoprim-sulfamethoxazole | MIC mg/L | ORG-058 | <= 0.5/9.5 | 1/19-2/38 | >= 4/76 | yes |
| SXT Trimethoprim-sulfamethoxazole | disk mm | ORG-057 | >= 16 | 11-15 | <= 10 | yes |
| SXT Trimethoprim-sulfamethoxazole | disk mm | ORG-058 | >= 16 | 11-15 | <= 10 | yes |
| TCY Tetracycline | MIC mg/L | ORG-057 | <= 2 | 4 | >= 8 | yes |
| TCY Tetracycline | MIC mg/L | ORG-058 | <= 2 | 4 | >= 8 | yes |
| TCY Tetracycline | disk mm | ORG-057 | >= 29 | 26-28 | <= 25 | yes |
| TCY Tetracycline | disk mm | ORG-058 | >= 29 | 26-28 | <= 25 | yes |
| TVA Trovafloxacin | MIC mg/L | ORG-057 | <= 1 | - | - | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| TVA Trovafloxacin | MIC mg/L | ORG-058 | <= 1 | - | - | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| TVA Trovafloxacin | disk mm | ORG-057 | >= 22 | - | - | differs: Trovafloxacin not listed on FDA STIC website |
| TVA Trovafloxacin | disk mm | ORG-058 | >= 22 | - | - | differs: Trovafloxacin not listed on FDA STIC website |
| TZP Piperacillin-tazobactam | MIC mg/L | ORG-057 | <= 1/4 | - | >= 2/4 | yes |
| TZP Piperacillin-tazobactam | MIC mg/L | ORG-058 | <= 1/4 | - | >= 2/4 | yes |
| TZP Piperacillin-tazobactam | disk mm | ORG-057 | >= 21 | - | - | yes |
| TZP Piperacillin-tazobactam | disk mm | ORG-058 | >= 21 | - | - | yes |
| ZOX Ceftizoxime | MIC mg/L | ORG-057 | <= 2 | - | - | differs: Ceftizoxime not listed on FDA STIC website |
| ZOX Ceftizoxime | MIC mg/L | ORG-058 | <= 2 | - | - | differs: Ceftizoxime not listed on FDA STIC website |
| ZOX Ceftizoxime | disk mm | ORG-057 | >= 26 | - | - | differs: Ceftizoxime not listed on FDA STIC website |
| ZOX Ceftizoxime | disk mm | ORG-058 | >= 26 | - | - | differs: Ceftizoxime not listed on FDA STIC website |

## AG-11 Neisseria gonorrhoeae / النيسرية البنية
CLSI reference: Table 2F
Method note: GC agar base with growth supplement, 5 percent carbon dioxide. Disk diffusion is acceptable for a limited agent set.

Organisms: Neisseria gonorrhoeae (ORG-060)

**Method** disk_diffusion on GC agar base with 1 percent defined growth supplement, co2 atmosphere, 20-24 hours at 36 degrees.
QC strain: Neisseria gonorrhoeae ATCC 49226
Pitfall: Supplement must be the defined one: a cysteine containing supplement inhibits the carbapenems.

### P-015 - Neisseria gonorrhoeae (any site)
Therapy is governed by the national treatment guideline, not by the panel. The panel exists for surveillance and for treatment failure.

| Agent | Tier | On the report | Released by | Comment |
|---|---|---|---|---|
| AZM Azithromycin | primary | reported routinely | - | - |
| CRO Ceftriaxone | primary | reported routinely | - | The national treatment guideline governs therapy; this result is surveillance. |
| CFM Cefixime | secondary | reported selectively | - | - |
| CIP Ciprofloxacin | secondary | reported selectively | - | Quinolone resistance is widespread; a susceptible result must be confirmed before it changes therapy. |
| PEN Penicillin G | supplemental | on request only | - | With a penicillinase test. |

**Breakpoints for this group (24)**

| Agent | Method | Applies to | S | I or SDD | R | FDA |
|---|---|---|---|---|---|---|
| AZM Azithromycin | MIC mg/L | ORG-060 | <= 1 | - | - | no |
| AZM Azithromycin | disk mm | ORG-060 | >= 30 | - | - | yes |
| CFM Cefixime | MIC mg/L | ORG-060 | <= 0.006 | 0.12 | >= 0.25 | yes |
| CIP Ciprofloxacin | MIC mg/L | ORG-060 | <= 0.06 | 0.12-0.5 | >= 1 | yes |
| CIP Ciprofloxacin | disk mm | ORG-060 | >= 41 | 28-40 | <= 27 | yes |
| CPD Cefpodoxime | MIC mg/L | ORG-060 | <= 0.5 | - | - | yes |
| CPD Cefpodoxime | disk mm | ORG-060 | >= 29 | - | - | yes |
| CRO Ceftriaxone | MIC mg/L | ORG-060 | <= 0.12 | 0.25 | >= 0.5 | yes |
| CTT Cefotetan | MIC mg/L | ORG-060 | <= 2 | 4 | >= 8 | no |
| CTT Cefotetan | disk mm | ORG-060 | >= 26 | 20-25 | <= 19 | differs: FDA STIC website does not recognize BPs |
| CTX Cefotaxime | MIC mg/L | ORG-060 | <= 0.5 | - | - | yes |
| CTX Cefotaxime | disk mm | ORG-060 | >= 31 | - | - | yes |
| FEP Cefepime | MIC mg/L | ORG-060 | <= 0.5 | - | - | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| FEP Cefepime | disk mm | ORG-060 | >= 31 | - | - | differs: FDA STIC website does not recognize BPs |
| FOX Cefoxitin screen | MIC mg/L | ORG-060 | <= 2 | 4 | >= 8 | yes |
| FOX Cefoxitin screen | disk mm | ORG-060 | >= 28 | 24-27 | <= 23 | yes |
| PEN Penicillin G | MIC mg/L | ORG-060 | <= 0.06 | 0.12-1 | >= 2 | yes |
| PEN Penicillin G | disk mm | ORG-060 | >= 47 | 27-46 | <= 26 | yes |
| SPT Spectinomycin | MIC mg/L | ORG-060 | <= 32 | 64 | >= 128 | yes |
| SPT Spectinomycin | disk mm | ORG-060 | >= 18 | 15-17 | <= 14 | yes |
| TCY Tetracycline | MIC mg/L | ORG-060 | <= 0.25 | 0.5-1 | >= 2 | yes |
| TCY Tetracycline | disk mm | ORG-060 | >= 38 | 31-37 | <= 30 | yes |
| ZOX Ceftizoxime | MIC mg/L | ORG-060 | <= 0.5 | - | - | differs: Ceftizoxime not listed on FDA STIC website |
| ZOX Ceftizoxime | disk mm | ORG-060 | >= 38 | - | - | differs: Ceftizoxime not listed on FDA STIC website |

## AG-12 Streptococcus pneumoniae / المكورة الرئوية
CLSI reference: Table 2G
Method note: Mueller-Hinton with 5 percent sheep blood, 5 percent carbon dioxide. Oxacillin disk screens penicillin; an MIC is required when the screen is positive.

Organisms: Streptococcus pneumoniae (ORG-010)

**Method** disk_diffusion on Mueller-Hinton with 5 percent sheep blood, co2 atmosphere, 20-24 hours at 35 degrees.
QC strain: Streptococcus pneumoniae ATCC 49619
Pitfall: An oxacillin screen zone of 20 mm or more means penicillin susceptible. Anything smaller requires a penicillin MIC and the result must not be guessed from the screen.

### P-016 - Streptococcus pneumoniae from a non-meningeal site (any site)

| Agent | Tier | On the report | Released by | Comment |
|---|---|---|---|---|
| CLI Clindamycin | primary | held back until released | Released when erythromycin is susceptible, or when the D-test is negative | - |
| ERY Erythromycin | primary | reported routinely | - | - |
| OXA Oxacillin | primary | reported routinely | - | The oxacillin screen. 20 mm or more means penicillin susceptible; anything less needs a penicillin MIC. |
| PEN Penicillin G | primary | held back until released | Released as an MIC when the oxacillin screen is 19 mm or less | The non-meningeal breakpoint applies here. A CSF isolate is interpreted against the meningitis breakpoint instead. |
| SXT Trimethoprim-sulfamethoxazole | primary | reported routinely | - | - |
| CIP Ciprofloxacin | secondary | never reported | - | Suppressed. Ciprofloxacin has inadequate pneumococcal activity and has caused treatment failure in pneumonia; the respiratory quinolones are reported instead. |
| CRO Ceftriaxone | secondary | reported routinely | - | - |
| LVX Levofloxacin | secondary | reported selectively | - | - |
| TCY Tetracycline | secondary | reported selectively | - | - |

### P-017 - Streptococcus pneumoniae from cerebrospinal fluid (group csf_cns)
The meningitis breakpoints apply and vancomycin is added. The non-meningeal penicillin result must never be issued for a CSF isolate.

| Agent | Tier | On the report | Released by | Comment |
|---|---|---|---|---|
| CRO Ceftriaxone | primary | reported routinely | - | Meningitis breakpoint. |
| CTX Cefotaxime | primary | reported routinely | - | Meningitis breakpoint. |
| PEN Penicillin G | primary | reported routinely | - | Interpreted against the meningitis breakpoint, which is far lower than the non-meningeal one. |
| VAN Vancomycin | primary | reported routinely | - | Added for meningitis until the cephalosporin result is known. |
| MEM Meropenem | secondary | reported selectively | - | Meningitis breakpoint. |
| RIF Rifampicin | secondary | reported selectively | - | Only beside a second active agent. |
| CHL Chloramphenicol | supplemental | on request only | - | - |

**Breakpoints for this group (65)**

| Agent | Method | Applies to | S | I or SDD | R | FDA |
|---|---|---|---|---|---|---|
| AMC Amoxicillin-clavulanate | MIC mg/L | ORG-010 | <= 2/1 | 4/2 | >= 8/4 | yes |
| AMX Amoxicillin | MIC mg/L | ORG-010 | <= 2 | 4 | >= 8 | yes |
| AZM Azithromycin | MIC mg/L | ORG-010 | <= 0.5 | 1 | >= 2 | yes |
| AZM Azithromycin | disk mm | ORG-010 | >= 18 | 14-17 | <= 13 | yes |
| CDR Cefdinir | MIC mg/L | ORG-010 | <= 0.5 | 1 | >= 2 | yes |
| CEC Cefaclor | MIC mg/L | ORG-010 | <= 1 | 2 | >= 4 | yes |
| CHL Chloramphenicol | MIC mg/L | ORG-010 | <= 4 | - | >= 8 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| CHL Chloramphenicol | disk mm | ORG-010 | >= 21 | - | <= 20 | differs: FDA STIC website does not recognize BPs |
| CLI Clindamycin | MIC mg/L | ORG-010 | <= 0.25 | 0.5 | >= 1 | yes |
| CLI Clindamycin | disk mm | ORG-010 | >= 19 | 16-18 | <= 15 | yes |
| CLR Clarithromycin | MIC mg/L | ORG-010 | <= 0.25 | 0.5 | >= 1 | yes |
| CLR Clarithromycin | disk mm | ORG-010 | >= 21 | 17-20 | <= 16 | yes |
| CPD Cefpodoxime | MIC mg/L | ORG-010 | <= 0.5 | 1 | >= 2 | yes |
| CPR Cefprozil | MIC mg/L | ORG-010 | <= 2 | 4 | >= 8 | no |
| CPT Ceftaroline | MIC mg/L | ORG-010 | <= 0.5 | - | - | yes |
| CPT Ceftaroline | disk mm | ORG-010 | >= 26 | - | - | yes |
| CRO Ceftriaxone | MIC mg/L | ORG-010 (meningitis breakpoint; group csf_cns) | <= 0.5 | 1 | >= 2 | yes |
| CRO Ceftriaxone | MIC mg/L | ORG-010 (non-meningitis breakpoint) | <= 1 | 2 | >= 4 | yes |
| CTX Cefotaxime | MIC mg/L | ORG-010 (meningitis breakpoint; group csf_cns) | <= 0.5 | 1 | >= 2 | yes |
| CTX Cefotaxime | MIC mg/L | ORG-010 (non-meningitis breakpoint) | <= 1 | 2 | >= 4 | yes |
| CXM Cefuroxime | MIC mg/L | ORG-010 (oral) | <= 1 | 2 | >= 4 | yes |
| CXM Cefuroxime | MIC mg/L | ORG-010 (parenteral) | <= 0.5 | 1 | >= 2 | yes |
| DOR Doripenem | MIC mg/L | ORG-010 | <= 1 | - | - | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| DOX Doxycycline | MIC mg/L | ORG-010 | <= 0.25 | 0.5 | >= 1 | yes |
| DOX Doxycycline | disk mm | ORG-010 | >= 28 | 25-27 | <= 24 | yes |
| DTH Dirithromycin | MIC mg/L | ORG-010 | <= 0.5 | 1 | >= 2 | differs: Dirithromycin not listed on FDA STIC website |
| DTH Dirithromycin | disk mm | ORG-010 | >= 18 | 14-17 | <= 13 | differs: Dirithromycin not listed on FDA STIC website |
| ERY Erythromycin | MIC mg/L | ORG-010 | <= 0.25 | 0.5 | >= 1 | yes |
| ERY Erythromycin | disk mm | ORG-010 | >= 21 | 16-20 | <= 15 | yes |
| ETP Ertapenem | MIC mg/L | ORG-010 | <= 1 | 2 | >= 4 | yes |
| FEP Cefepime | MIC mg/L | ORG-010 (meningitis breakpoint; group csf_cns) | <= 0.5 | 1 | >= 2 | yes |
| FEP Cefepime | MIC mg/L | ORG-010 (non-meningitis breakpoint) | <= 1 | 2 | >= 4 | yes |
| GAT Gatifloxacin | MIC mg/L | ORG-010 | <= 1 | 2 | >= 4 | differs: Gatifloxacin not listed on FDA STIC website |
| GAT Gatifloxacin | disk mm | ORG-010 | >= 21 | 18-20 | <= 17 | differs: Gatifloxacin not listed on FDA STIC website |
| GEM Gemifloxacin | MIC mg/L | ORG-010 | <= 0.125 | 0.25 | >= 0.5 | yes |
| GEM Gemifloxacin | disk mm | ORG-010 | >= 23 | 20-22 | <= 19 | yes |
| IPM Imipenem | MIC mg/L | ORG-010 | <= 0.125 | 0.25-0.5 | >= 1 | yes |
| LFM Lefamulin | MIC mg/L | ORG-010 | <= 0.5 | - | - | yes |
| LFM Lefamulin | disk mm | ORG-010 | >= 19 | - | - | yes |
| LNZ Linezolid | MIC mg/L | ORG-010 | <= 2 | - | - | yes |
| LNZ Linezolid | disk mm | ORG-010 | >= 21 | - | - | yes |
| LOR Loracarbef | MIC mg/L | ORG-010 | <= 2 | 4 | >= 8 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| LVX Levofloxacin | MIC mg/L | ORG-010 | <= 2 | 4 | >= 8 | yes |
| LVX Levofloxacin | disk mm | ORG-010 | >= 17 | 14-16 | <= 13 | yes |
| MEM Meropenem | MIC mg/L | ORG-010 | <= 0.25 | 0.5 | >= 1 | yes |
| MFX Moxifloxacin | MIC mg/L | ORG-010 | <= 1 | 2 | >= 4 | yes |
| MFX Moxifloxacin | disk mm | ORG-010 | >= 18 | 15-17 | <= 14 | yes |
| OFX Ofloxacin | MIC mg/L | ORG-010 | <= 2 | 4 | >= 8 | yes |
| OFX Ofloxacin | disk mm | ORG-010 | >= 16 | 13-15 | <= 12 | yes |
| OXA Oxacillin | disk mm | ORG-010 | >= 20 | - | - | yes |
| PEN Penicillin G | MIC mg/L | ORG-010 (meningitis breakpoint; group csf_cns) | <= 0.06 | - | >= 0.12 | yes |
| PEN Penicillin G | MIC mg/L | ORG-010 (non-meningitis breakpoint) | <= 2 | 4 | >= 8 | yes |
| PNV Penicillin V | MIC mg/L | ORG-010 (oral) | <= 0.06 | 0.12-1 | >= 2 | yes |
| QDA Quinupristin-dalfopristin | MIC mg/L | ORG-010 | <= 1 | 2 | >= 4 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| QDA Quinupristin-dalfopristin | disk mm | ORG-010 | >= 19 | 16-18 | <= 15 | differs: FDA STIC website does not recognize BPs |
| RIF Rifampicin | MIC mg/L | ORG-010 | <= 1 | 2 | >= 4 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| RIF Rifampicin | disk mm | ORG-010 | >= 19 | 17-18 | <= 16 | differs: FDA STIC website does not recognize BPs |
| SPX Sparfloxacin | MIC mg/L | ORG-010 | <= 0.5 | 1 | >= 2 | differs: Sparfloxacin not listed on FDA STIC website |
| SPX Sparfloxacin | disk mm | ORG-010 | >= 19 | 16-18 | <= 15 | differs: Sparfloxacin not listed on FDA STIC website |
| SXT Trimethoprim-sulfamethoxazole | MIC mg/L | ORG-010 | <= 0.5/9.5 | 1/19-2/38 | >= 4/76 | yes |
| SXT Trimethoprim-sulfamethoxazole | disk mm | ORG-010 | >= 19 | 16-18 | <= 15 | yes |
| TCY Tetracycline | MIC mg/L | ORG-010 | <= 1 | 2 | >= 4 | yes |
| TCY Tetracycline | disk mm | ORG-010 | >= 28 | 25-27 | <= 24 | yes |
| VAN Vancomycin | MIC mg/L | ORG-010 | <= 1 | - | - | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| VAN Vancomycin | disk mm | ORG-010 | >= 17 | - | - | differs: FDA STIC does not recognize BPs for Streptococcus pneumoniae |

## AG-13 Beta-haemolytic streptococci / المكورات السبحية الحالة للدم من النوع بيتا
CLSI reference: Table 2H-1
Method note: Mueller-Hinton with 5 percent sheep blood. Penicillin is never tested: no resistance has been described and the result is assumed susceptible.

Organisms: Streptococcus pyogenes (ORG-008), Streptococcus agalactiae (ORG-009), Streptococcus dysgalactiae subspecies equisimilis (ORG-013)

**Method** disk_diffusion on Mueller-Hinton with 5 percent sheep blood, co2 atmosphere, 20-24 hours at 35 degrees.
QC strain: Streptococcus pneumoniae ATCC 49619
Pitfall: Penicillin is not tested: beta-haemolytic streptococci remain universally susceptible and a spurious resistant result would change therapy for the worse.

### P-018 - Beta-haemolytic streptococcus (any site)
Penicillin is reported susceptible without testing. Macrolide and clindamycin results are the reason the panel exists.

| Agent | Tier | On the report | Released by | Comment |
|---|---|---|---|---|
| CLI Clindamycin | primary | held back until released | Released when erythromycin is susceptible, or when the D-test is negative | Clindamycin matters here beyond therapy: it is the agent that switches off toxin production in necrotising infection. |
| ERY Erythromycin | primary | reported routinely | - | - |
| PEN Penicillin G | primary | reported routinely | - | Reported susceptible without testing: no penicillin resistant beta-haemolytic streptococcus has been described. |
| SXT Trimethoprim-sulfamethoxazole | primary | never reported | - | Suppressed for a throat isolate of Streptococcus pyogenes: the in vitro result does not predict eradication and the agent does not prevent rheumatic fever. |
| VAN Vancomycin | secondary | reported selectively | - | For the penicillin allergic patient. |
| LVX Levofloxacin | supplemental | on request only | - | - |
| TCY Tetracycline | supplemental | on request only | - | - |

**Breakpoints for this group (56)**

| Agent | Method | Applies to | S | I or SDD | R | FDA |
|---|---|---|---|---|---|---|
| AMP Ampicillin | MIC mg/L | whole group | <= 0.25 | - | - | yes |
| AMP Ampicillin | disk mm | whole group | >= 24 | - | - | yes |
| AZM Azithromycin | MIC mg/L | whole group | <= 0.5 | 1 | >= 2 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| AZM Azithromycin | disk mm | whole group | >= 18 | 14-17 | <= 13 | differs: FDA STIC website does not recognize BPs |
| CHL Chloramphenicol | MIC mg/L | whole group | <= 4 | 8 | >= 16 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| CHL Chloramphenicol | disk mm | whole group | >= 21 | 18-20 | <= 17 | differs: FDA STIC website does not recognize BPs |
| CLI Clindamycin | MIC mg/L | whole group | <= 0.25 | 0.5 | >= 1 | yes |
| CLI Clindamycin | disk mm | whole group | >= 19 | 16-18 | <= 15 | yes |
| CLR Clarithromycin | MIC mg/L | whole group | <= 0.25 | 0.5 | >= 1 | yes |
| CLR Clarithromycin | disk mm | whole group | >= 21 | 17-20 | <= 16 | yes |
| CPT Ceftaroline | MIC mg/L | whole group | <= 0.5 | - | - | yes |
| CPT Ceftaroline | disk mm | whole group | >= 26 | - | - | yes |
| CRO Ceftriaxone | MIC mg/L | whole group | <= 0.5 | - | - | yes |
| CRO Ceftriaxone | disk mm | whole group | >= 24 | - | - | yes |
| CTX Cefotaxime | MIC mg/L | whole group | <= 0.5 | - | - | yes |
| CTX Cefotaxime | disk mm | whole group | >= 24 | - | - | yes |
| DAL Dalbavancin | MIC mg/L | ORG-008 | <= 0.25 | - | - | yes |
| DAL Dalbavancin | MIC mg/L | ORG-009 | <= 0.25 | - | - | yes |
| DAL Dalbavancin | MIC mg/L | ORG-013 | <= 0.25 | - | - | yes |
| DAP Daptomycin | MIC mg/L | whole group | <= 1 | - | - | yes |
| DOR Doripenem | MIC mg/L | whole group | <= 0.125 | - | - | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| DTH Dirithromycin | MIC mg/L | whole group | <= 0.5 | 1 | >= 2 | differs: Dirithromycin not listed on FDA STIC website |
| DTH Dirithromycin | disk mm | whole group | >= 18 | 14-17 | <= 13 | differs: Dirithromycin not listed on FDA STIC website |
| ERY Erythromycin | MIC mg/L | whole group | <= 0.25 | 0.5 | >= 1 | yes |
| ERY Erythromycin | disk mm | whole group | >= 21 | 16-20 | <= 15 | yes |
| ETP Ertapenem | MIC mg/L | whole group | <= 1 | - | - | yes |
| FEP Cefepime | MIC mg/L | whole group | <= 0.5 | - | - | yes |
| FEP Cefepime | disk mm | whole group | >= 24 | - | - | yes |
| GAT Gatifloxacin | MIC mg/L | whole group | <= 1 | 2 | >= 4 | differs: Gatifloxacin not listed on FDA STIC website |
| GAT Gatifloxacin | disk mm | whole group | >= 21 | 18-20 | <= 17 | differs: Gatifloxacin not listed on FDA STIC website |
| GRX Grepafloxacin | MIC mg/L | whole group | <= 0.5 | 1 | >= 2 | differs: Grepafloxacin not listed on FDA STIC website. |
| GRX Grepafloxacin | disk mm | whole group | >= 19 | 16-18 | <= 15 | differs: Grepafloxacin not listed on FDA STIC website |
| LNZ Linezolid | MIC mg/L | whole group | <= 2 | - | - | yes |
| LNZ Linezolid | disk mm | whole group | >= 21 | - | - | yes |
| LVX Levofloxacin | MIC mg/L | whole group | <= 2 | 4 | >= 8 | yes |
| LVX Levofloxacin | disk mm | whole group | >= 17 | 14-16 | <= 13 | yes |
| MEM Meropenem | MIC mg/L | whole group | <= 0.5 | - | - | yes |
| OFX Ofloxacin | MIC mg/L | whole group | <= 2 | 4 | >= 8 | yes |
| OFX Ofloxacin | disk mm | whole group | >= 16 | 13-15 | <= 12 | yes |
| ORI Oritavancin | MIC mg/L | whole group | <= 0.25 | - | - | yes |
| PEN Penicillin G | MIC mg/L | whole group | <= 0.125 | - | - | yes |
| PEN Penicillin G | disk mm | whole group | >= 24 | - | - | yes |
| QDA Quinupristin-dalfopristin | MIC mg/L | ORG-008 | <= 1 | 2 | >= 4 | yes |
| QDA Quinupristin-dalfopristin | disk mm | whole group | >= 19 | 16-18 | <= 15 | yes |
| SXT Trimethoprim-sulfamethoxazole | MIC mg/L | whole group | <= 0.5 | 1 | >= 2 | yes |
| TCY Tetracycline | MIC mg/L | whole group | <= 2 | 4 | >= 8 | yes |
| TCY Tetracycline | disk mm | whole group | >= 23 | 19-22 | <= 18 | yes |
| TLV Telavancin | MIC mg/L | whole group | <= 0.125 | - | - | yes |
| TVA Trovafloxacin | MIC mg/L | whole group | <= 1 | 2 | >= 4 | differs: Trovafloxacin not listed on FDA STIC website |
| TVA Trovafloxacin | disk mm | whole group | >= 19 | 16-18 | <= 15 | differs: Trovafloxacin not listed on FDA STIC website |
| TZD Tedizolid | MIC mg/L | ORG-008 | <= 0.5 | - | - | yes |
| TZD Tedizolid | MIC mg/L | ORG-009 | <= 0.5 | - | - | yes |
| TZD Tedizolid | disk mm | ORG-008 | >= 15 | - | - | yes |
| TZD Tedizolid | disk mm | ORG-009 | >= 15 | - | - | yes |
| VAN Vancomycin | MIC mg/L | whole group | <= 1 | - | - | yes |
| VAN Vancomycin | disk mm | whole group | >= 17 | - | - | yes |

## AG-14 Viridans group streptococci / المكورات السبحية الفيريدانس
CLSI reference: Table 2H-2
Method note: Mueller-Hinton with 5 percent sheep blood. Penicillin must be tested by MIC for sterile site isolates.

Organisms: Viridans group streptococci (ORG-011), Streptococcus anginosus group (ORG-012), Streptococcus gallolyticus (ORG-014)

**Method** broth_microdilution on Cation adjusted Mueller-Hinton broth with lysed horse blood, co2 atmosphere, 20-24 hours at 35 degrees.
QC strain: Streptococcus pneumoniae ATCC 49619
Pitfall: A sterile site viridans isolate needs a penicillin MIC, because endocarditis therapy depends on the exact value and not on a category.

### P-019 - Viridans group streptococcus from a sterile site (any site)

| Agent | Tier | On the report | Released by | Comment |
|---|---|---|---|---|
| CRO Ceftriaxone | primary | reported routinely | - | - |
| PEN Penicillin G | primary | reported routinely | - | MIC, not a disk, for a sterile site isolate: endocarditis therapy is chosen on the exact value. |
| VAN Vancomycin | primary | reported routinely | - | - |
| CLI Clindamycin | secondary | held back until released | Released when erythromycin is susceptible, or when the D-test is negative | - |
| ERY Erythromycin | secondary | reported selectively | - | - |
| LVX Levofloxacin | supplemental | on request only | - | - |

**Breakpoints for this group (48)**

| Agent | Method | Applies to | S | I or SDD | R | FDA |
|---|---|---|---|---|---|---|
| AMP Ampicillin | MIC mg/L | ORG-011 | <= 0.25 | 0.5-4 | >= 8 | yes |
| AZM Azithromycin | MIC mg/L | ORG-011 | <= 0.5 | 1 | >= 2 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| AZM Azithromycin | disk mm | ORG-011 | >= 18 | 14-17 | <= 13 | differs: FDA STIC website does not recognize BPs |
| CHL Chloramphenicol | MIC mg/L | ORG-011 | <= 4 | 8 | >= 16 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| CHL Chloramphenicol | disk mm | ORG-011 | >= 21 | 18-20 | <= 17 | differs: FDA STIC website does not recognize BPs |
| CLI Clindamycin | MIC mg/L | ORG-011 | <= 0.25 | 0.5 | >= 1 | yes |
| CLI Clindamycin | disk mm | ORG-011 | >= 19 | 16-18 | <= 15 | yes |
| CLR Clarithromycin | MIC mg/L | ORG-011 | <= 0.25 | 0.5 | >= 1 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| CLR Clarithromycin | disk mm | ORG-011 | >= 21 | 17-20 | <= 16 | differs: FDA STIC website does not recognize BPs |
| CRO Ceftriaxone | MIC mg/L | ORG-011 | <= 1 | 2 | >= 4 | yes |
| CRO Ceftriaxone | disk mm | ORG-011 | >= 27 | 25-26 | <= 24 | yes |
| CTX Cefotaxime | MIC mg/L | ORG-011 | <= 1 | 2 | >= 4 | yes |
| CTX Cefotaxime | disk mm | ORG-011 | >= 28 | 26-27 | <= 25 | yes |
| CZT Ceftolozane-tazobactam | MIC mg/L | ORG-011 | <= 8/4 | 16/4 | >= 32/4 | yes |
| DAL Dalbavancin | MIC mg/L | ORG-012 | <= 0.25 | - | - | yes |
| DAP Daptomycin | MIC mg/L | ORG-011 | <= 1 | - | - | yes |
| DOR Doripenem | MIC mg/L | ORG-011 | <= 1 | - | - | yes |
| DTH Dirithromycin | MIC mg/L | ORG-011 | <= 0.5 | 1 | >= 2 | differs: Dirithromycin not listed on FDA STIC website |
| DTH Dirithromycin | disk mm | ORG-011 | >= 18 | 14-17 | <= 13 | differs: Dirithromycin not listed on FDA STIC website |
| ERY Erythromycin | MIC mg/L | ORG-011 | <= 0.25 | 0.5 | >= 1 | yes |
| ERY Erythromycin | disk mm | ORG-011 | >= 21 | 16-20 | <= 15 | yes |
| ETP Ertapenem | MIC mg/L | ORG-011 | <= 1 | - | - | yes |
| FEP Cefepime | MIC mg/L | ORG-011 | <= 1 | 2 | >= 4 | yes |
| FEP Cefepime | disk mm | ORG-011 | >= 24 | 22-23 | <= 21 | yes |
| GAT Gatifloxacin | MIC mg/L | ORG-011 | <= 1 | 2 | >= 4 | differs: Gatifloxacin not listed on FDA STIC website |
| GAT Gatifloxacin | disk mm | ORG-011 | >= 21 | 18-20 | <= 17 | differs: Gatifloxacin not listed on FDA STIC website |
| GRX Grepafloxacin | MIC mg/L | ORG-011 | <= 0.5 | 1 | >= 2 | differs: Grepafloxacin not listed on FDA STIC website. |
| GRX Grepafloxacin | disk mm | ORG-011 | >= 19 | 16-18 | <= 15 | differs: Grepafloxacin not listed on FDA STIC website |
| LNZ Linezolid | MIC mg/L | ORG-011 | <= 2 | - | - | yes |
| LNZ Linezolid | disk mm | ORG-011 | >= 21 | - | - | yes |
| LVX Levofloxacin | MIC mg/L | ORG-011 | <= 2 | 4 | >= 8 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| LVX Levofloxacin | disk mm | ORG-011 | >= 17 | 14-16 | <= 13 | differs: FDA STIC website does not recognize BPs |
| MEM Meropenem | MIC mg/L | ORG-011 | <= 0.5 | - | - | yes |
| OFX Ofloxacin | MIC mg/L | ORG-011 | <= 2 | 4 | >= 8 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| OFX Ofloxacin | disk mm | ORG-011 | >= 16 | 13-15 | <= 12 | differs: FDA STIC website does not recognize BPs |
| ORI Oritavancin | MIC mg/L | ORG-011 | <= 0.25 | - | - | yes |
| PEN Penicillin G | MIC mg/L | ORG-011 | <= 0.125 | 0.25-2 | >= 4 | yes |
| QDA Quinupristin-dalfopristin | MIC mg/L | ORG-011 | <= 1 | 2 | >= 4 | yes |
| QDA Quinupristin-dalfopristin | disk mm | ORG-011 | >= 19 | 16-18 | <= 15 | yes |
| TCY Tetracycline | MIC mg/L | ORG-011 | <= 2 | 4 | >= 8 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| TCY Tetracycline | disk mm | ORG-011 | >= 23 | 19-22 | <= 18 | differs: FDA STIC website does not recognize BPs |
| TLV Telavancin | MIC mg/L | ORG-011 | <= 0.0625 | - | - | yes |
| TVA Trovafloxacin | MIC mg/L | ORG-011 | <= 1 | 2 | >= 4 | differs: Trovafloxacin not listed on FDA STIC website |
| TVA Trovafloxacin | disk mm | ORG-011 | >= 19 | 16-18 | <= 15 | differs: Trovafloxacin not listed on FDA STIC website |
| TZD Tedizolid | MIC mg/L | ORG-012 | <= 0.25 | - | - | yes |
| TZD Tedizolid | disk mm | ORG-012 | >= 18 | - | - | yes |
| VAN Vancomycin | MIC mg/L | ORG-011 | <= 1 | - | - | yes |
| VAN Vancomycin | disk mm | ORG-011 | >= 17 | - | - | yes |

## AG-15 Neisseria meningitidis / النيسرية السحائية
CLSI reference: Table 2I
Method note: Testing is performed in a biological safety cabinet. Disk diffusion is not recommended; MIC only.

Organisms: Neisseria meningitidis (ORG-061)

**Method** broth_microdilution on Cation adjusted Mueller-Hinton broth with lysed horse blood, co2 atmosphere, 20-24 hours at 35 degrees.
QC strain: Streptococcus pneumoniae ATCC 49619
Pitfall: All manipulation is performed in a biological safety cabinet: laboratory acquired meningococcal disease has occurred from bench work on open plates.

### P-020 - Neisseria meningitidis (any site)
Reported for surveillance and for prophylaxis decisions. Therapy never waits for it.

| Agent | Tier | On the report | Released by | Comment |
|---|---|---|---|---|
| CRO Ceftriaxone | primary | reported routinely | - | - |
| PEN Penicillin G | primary | reported routinely | - | MIC. Reported for surveillance and for the treatment of an established case. |
| CIP Ciprofloxacin | secondary | reported selectively | - | Relevant to prophylaxis of close contacts, not to treatment. |
| RIF Rifampicin | secondary | reported selectively | - | Prophylaxis agent. |
| CHL Chloramphenicol | supplemental | on request only | - | - |

**Breakpoints for this group (22)**

| Agent | Method | Applies to | S | I or SDD | R | FDA |
|---|---|---|---|---|---|---|
| AMP Ampicillin | MIC mg/L | ORG-061 | <= 0.12 | 0.25-1 | >= 2 | yes |
| AZM Azithromycin | MIC mg/L | ORG-061 | <= 2 | - | - | yes |
| AZM Azithromycin | disk mm | ORG-061 | >= 20 | - | - | yes |
| CHL Chloramphenicol | MIC mg/L | ORG-061 | <= 2 | 4 | >= 8 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| CHL Chloramphenicol | disk mm | ORG-061 | >= 26 | 20-25 | <= 19 | differs: FDA STIC website does not recognize BPs |
| CIP Ciprofloxacin | MIC mg/L | ORG-061 | <= 0.03 | 0.06 | >= 0.12 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| CIP Ciprofloxacin | disk mm | ORG-061 | >= 35 | 33-34 | <= 32 | differs: FDA STIC website does not recognize BPs |
| CRO Ceftriaxone | MIC mg/L | ORG-061 | <= 0.12 | - | - | yes |
| CRO Ceftriaxone | disk mm | ORG-061 | >= 34 | - | - | yes |
| CTX Cefotaxime | MIC mg/L | ORG-061 | <= 0.12 | - | - | yes |
| CTX Cefotaxime | disk mm | ORG-061 | >= 34 | - | - | yes |
| LVX Levofloxacin | MIC mg/L | ORG-061 | <= 0.03 | 0.06 | >= 0.12 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| MEM Meropenem | MIC mg/L | ORG-061 | <= 0.25 | - | - | yes |
| MEM Meropenem | disk mm | ORG-061 | >= 30 | - | - | yes |
| MNO Minocycline | MIC mg/L | ORG-061 | <= 2 | - | - | yes |
| MNO Minocycline | disk mm | ORG-061 | >= 26 | - | - | yes |
| PEN Penicillin G | MIC mg/L | ORG-061 | <= 0.06 | 0.12-0.25 | >= 0.5 | yes |
| RIF Rifampicin | MIC mg/L | ORG-061 | <= 0.5 | 1 | >= 2 | yes |
| RIF Rifampicin | disk mm | ORG-061 | >= 25 | 20-24 | <= 19 | yes |
| SLF Sulfisoxazole | MIC mg/L | ORG-061 | <= 2 | 4 | >= 8 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| SXT Trimethoprim-sulfamethoxazole | MIC mg/L | ORG-061 | <= 0.12/2.4 | 0.25/4.75 | >= 0.5/9.5 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| SXT Trimethoprim-sulfamethoxazole | disk mm | ORG-061 | >= 30 | 26-29 | <= 25 | differs: FDA STIC website does not recognize BPs |

## AG-16 Anaerobic bacteria / البكتيريا اللاهوائية
CLSI reference: CLSI M11 tables
Method note: Agar dilution or broth microdilution under anaerobic conditions. Disk diffusion is not valid for anaerobes.

Organisms: Cutibacterium acnes (ORG-023), Actinomyces israelii (ORG-029), Bacteroides fragilis group (ORG-079), Prevotella species (ORG-080), Porphyromonas species (ORG-081), Fusobacterium necrophorum (ORG-082), Fusobacterium nucleatum (ORG-083), Clostridium perfringens (ORG-084), Clostridioides difficile (ORG-086), Peptostreptococcus and other anaerobic cocci (ORG-087)

**Method** broth_microdilution on Brucella broth supplemented with haemin and vitamin K1, anaerobic atmosphere, 46-48 hours at 35 degrees.
QC strain: Bacteroides fragilis ATCC 25285
Pitfall: Disk diffusion is not valid for anaerobes at all. The anaerobic atmosphere must be verified for the whole incubation.

### P-021 - Anaerobe from a sterile site or a serious infection (any site)
Released only for sterile site isolates, brain abscess, endocarditis, osteomyelitis, prosthetic infection and treatment failure. Routine anaerobe testing is not performed.

| Agent | Tier | On the report | Released by | Comment |
|---|---|---|---|---|
| AMC Amoxicillin-clavulanate | primary | reported routinely | - | - |
| GEN Gentamicin | primary | never reported | - | Suppressed and reported as not applicable. Aminoglycoside uptake needs oxygen dependent transport that no anaerobe has. |
| MEM Meropenem | primary | reported routinely | - | - |
| MTZ Metronidazole | primary | reported routinely | - | No activity against Actinomyces or Cutibacterium, which are reported resistant from the intrinsic resistance table. |
| TZP Piperacillin-tazobactam | primary | reported routinely | - | - |
| CLI Clindamycin | secondary | reported selectively | - | Resistance in the Bacteroides fragilis group is common enough that an empirical choice needs the result. |
| MFX Moxifloxacin | secondary | reported selectively | - | - |
| PEN Penicillin G | secondary | reported selectively | - | For the Gram positive anaerobes and the non-fragilis Gram negatives. |

**Breakpoints for this group (23)**

| Agent | Method | Applies to | S | I or SDD | R | FDA |
|---|---|---|---|---|---|---|
| AMC Amoxicillin-clavulanate | MIC mg/L | whole group (all anaerobes) | <= 4/2 | 8/4 | >= 16/8 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| AMP Ampicillin | MIC mg/L | whole group (all anaerobes) | <= 0.5 | 1 | >= 2 | yes |
| CFP Cefoperazone | MIC mg/L | whole group (all anaerobes) | <= 16 | 32 | >= 64 | no |
| CHL Chloramphenicol | MIC mg/L | whole group (all anaerobes) | <= 8 | 16 | >= 32 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| CLI Clindamycin | MIC mg/L | whole group (all anaerobes) | <= 2 | 4 | >= 8 | yes |
| CMZ Cefmetazole | MIC mg/L | whole group (all anaerobes) | <= 16 | 32 | >= 64 | differs: Cefmetazole not listed on FDA STIC website |
| CRO Ceftriaxone | MIC mg/L | whole group (all anaerobes) | <= 16 | 32 | >= 64 | no |
| CTT Cefotetan | MIC mg/L | whole group (all anaerobes) | <= 16 | 32 | >= 64 | no |
| CTX Cefotaxime | MIC mg/L | whole group (all anaerobes) | <= 16 | 32 | >= 64 | no |
| DOR Doripenem | MIC mg/L | whole group (all anaerobes) | <= 2 | 4 | >= 8 | no |
| ETP Ertapenem | MIC mg/L | whole group (all anaerobes) | <= 4 | 8 | >= 16 | yes |
| FOX Cefoxitin screen | MIC mg/L | whole group (all anaerobes) | <= 16 | 32 | >= 64 | no |
| IMR Imipenem-relebactam | MIC mg/L | whole group (all anaerobes) | <= 4/4 | 8/4 | >= 16/4 | yes |
| IPM Imipenem | MIC mg/L | whole group (all anaerobes) | <= 4 | 8 | >= 16 | yes |
| MEM Meropenem | MIC mg/L | whole group (all anaerobes) | <= 4 | 8 | >= 16 | yes |
| MFX Moxifloxacin | MIC mg/L | whole group (all anaerobes) | <= 2 | 4 | >= 8 | yes |
| MTZ Metronidazole | MIC mg/L | whole group (all anaerobes) | <= 8 | 16 | >= 32 | yes |
| PEN Penicillin G | MIC mg/L | whole group (all anaerobes) | <= 0.5 | 1 | >= 2 | yes |
| SAM Ampicillin-sulbactam | MIC mg/L | whole group (all anaerobes) | <= 8/4 | 16/8 | >= 32/16 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| TCC Ticarcillin-clavulanate | MIC mg/L | whole group (all anaerobes) | <= 32/2 | 64/2 | >= 128/2 | yes |
| TCY Tetracycline | MIC mg/L | whole group (all anaerobes) | <= 4 | 8 | >= 16 | yes |
| TZP Piperacillin-tazobactam | MIC mg/L | whole group (all anaerobes) | <= 16/4 | 32/4-64/4 | >= 128/4 | yes |
| ZOX Ceftizoxime | MIC mg/L | whole group (all anaerobes) | <= 32 | 64 | >= 128 | differs: Ceftizoxime not listed on FDA STIC website |

**Intrinsic resistance in this group**

- AMK: do_not_test - Aminoglycoside uptake requires oxygen dependent transport, which anaerobes do not have
- AMP: report_resistant - Chromosomal cepA beta-lactamase
- AMX: report_resistant - Chromosomal cepA beta-lactamase
- GEN: do_not_test - Aminoglycoside uptake requires oxygen dependent transport, which anaerobes do not have
- KAN: do_not_test - Aminoglycoside uptake requires oxygen dependent transport, which anaerobes do not have
- MTZ: report_resistant - No nitroreductase activity: metronidazole is not activated
- NET: do_not_test - Aminoglycoside uptake requires oxygen dependent transport, which anaerobes do not have
- PEN: report_resistant - Chromosomal cepA beta-lactamase in the Bacteroides fragilis group
- PLZ: do_not_test - Aminoglycoside uptake requires oxygen dependent transport, which anaerobes do not have
- PNV: report_resistant - Chromosomal cepA beta-lactamase in the Bacteroides fragilis group
- STR: do_not_test - Aminoglycoside uptake requires oxygen dependent transport, which anaerobes do not have
- TOB: do_not_test - Aminoglycoside uptake requires oxygen dependent transport, which anaerobes do not have

## AG-17 Fastidious and infrequently isolated bacteria / بكتيريا صعبة النمو أو نادرة العزل
CLSI reference: CLSI M45 tables
Method note: Broth microdilution with the medium named per organism in M45. Disk diffusion is not valid for most of this group.

Organisms: Abiotrophia and Granulicatella species (ORG-017), Aerococcus urinae (ORG-018), Listeria monocytogenes (ORG-019), Corynebacterium species (ORG-021), Corynebacterium urealyticum (ORG-022), Bacillus cereus (ORG-025), Bacillus species (ORG-026), Lactobacillus species (ORG-027), Rhodococcus equi (ORG-031), Erysipelothrix rhusiopathiae (ORG-032), Moraxella catarrhalis (ORG-063), Kingella kingae (ORG-064), HACEK group organisms (ORG-065), Pasteurella multocida (ORG-066), Capnocytophaga species (ORG-067), Campylobacter jejuni (ORG-072), Campylobacter coli (ORG-073), Vibrio cholerae (ORG-075), Vibrio parahaemolyticus (ORG-076), Vibrio vulnificus (ORG-077)

**Method** broth_microdilution on As named per organism in CLSI M45, any atmosphere, 24-48 hours at 35 degrees.
Pitfall: The medium and atmosphere change with the organism; using the Enterobacterales method for a fastidious organism gives an uninterpretable result.

### P-022 - Fastidious or infrequently isolated organism (any site)

| Agent | Tier | On the report | Released by | Comment |
|---|---|---|---|---|
| AMP Ampicillin | primary | reported routinely | - | - |
| CRO Ceftriaxone | primary | reported routinely | - | - |
| PEN Penicillin G | primary | reported routinely | - | - |
| AZM Azithromycin | secondary | reported selectively | - | The reported agent for Campylobacter. |
| CIP Ciprofloxacin | secondary | reported selectively | - | - |
| DOX Doxycycline | secondary | reported selectively | - | - |
| ERY Erythromycin | secondary | reported selectively | - | - |
| SXT Trimethoprim-sulfamethoxazole | secondary | reported selectively | - | - |
| TCY Tetracycline | secondary | reported selectively | - | - |
| MEM Meropenem | supplemental | on request only | - | - |
| VAN Vancomycin | supplemental | on request only | - | Not reportable for Lactobacillus or Erysipelothrix, which are intrinsically resistant. |

**Breakpoints for this group (321)**

| Agent | Method | Applies to | S | I or SDD | R | FDA |
|---|---|---|---|---|---|---|
| AMC Amoxicillin-clavulanate | MIC mg/L | ORG-063 | <= 4/2 | - | >= 8/4 | yes |
| AMC Amoxicillin-clavulanate | MIC mg/L | ORG-064 (Cardiobacterium and Eikenella are not separately in this system's vocabulary) | <= 4/2 | - | >= 8/4 | yes |
| AMC Amoxicillin-clavulanate | MIC mg/L | ORG-065 (Cardiobacterium and Eikenella are not separately in this system's vocabulary) | <= 4/2 | - | >= 8/4 | yes |
| AMC Amoxicillin-clavulanate | MIC mg/L | ORG-066 | <= 0.5/0.25 | - | - | yes |
| AMC Amoxicillin-clavulanate | MIC mg/L | ORG-075 | <= 8/4 | 16/8 | >= 32/16 | yes |
| AMC Amoxicillin-clavulanate | MIC mg/L | ORG-076 | <= 8/4 | 16/8 | >= 32/16 | yes |
| AMC Amoxicillin-clavulanate | MIC mg/L | ORG-077 | <= 8/4 | 16/8 | >= 32/16 | yes |
| AMC Amoxicillin-clavulanate | disk mm | ORG-063 | >= 24 | - | <= 23 | yes |
| AMC Amoxicillin-clavulanate | disk mm | ORG-066 | >= 27 | - | - | yes |
| AMC Amoxicillin-clavulanate | disk mm | ORG-075 | >= 18 | 14-17 | <= 13 | yes |
| AMC Amoxicillin-clavulanate | disk mm | ORG-076 | >= 18 | 14-17 | <= 13 | yes |
| AMC Amoxicillin-clavulanate | disk mm | ORG-077 | >= 18 | 14-17 | <= 13 | yes |
| AMK Amikacin | MIC mg/L | ORG-026 (not Bacillus anthracis) | <= 16 | 32 | >= 64 | yes |
| AMK Amikacin | MIC mg/L | ORG-075 | <= 16 | 32 | >= 64 | yes |
| AMK Amikacin | MIC mg/L | ORG-076 | <= 16 | 32 | >= 64 | yes |
| AMK Amikacin | MIC mg/L | ORG-077 | <= 16 | 32 | >= 64 | yes |
| AMK Amikacin | disk mm | ORG-075 | >= 17 | 15-16 | <= 14 | yes |
| AMK Amikacin | disk mm | ORG-076 | >= 17 | 15-16 | <= 14 | yes |
| AMK Amikacin | disk mm | ORG-077 | >= 17 | 15-16 | <= 14 | yes |
| AMP Ampicillin | MIC mg/L | ORG-017 | <= 0.25 | 0.5-4 | >= 8 | yes |
| AMP Ampicillin | MIC mg/L | ORG-019 | <= 2 | - | - | yes |
| AMP Ampicillin | MIC mg/L | ORG-026 (not Bacillus anthracis) | <= 0.25 | - | >= 0.5 | yes |
| AMP Ampicillin | MIC mg/L | ORG-027 | <= 8 | - | - | yes |
| AMP Ampicillin | MIC mg/L | ORG-032 | <= 0.25 | - | - | yes |
| AMP Ampicillin | MIC mg/L | ORG-064 (Cardiobacterium and Eikenella are not separately in this system's vocabulary) | <= 1 | 2 | >= 4 | yes |
| AMP Ampicillin | MIC mg/L | ORG-065 (Cardiobacterium and Eikenella are not separately in this system's vocabulary) | <= 1 | 2 | >= 4 | yes |
| AMP Ampicillin | MIC mg/L | ORG-066 | <= 0.5 | - | - | yes |
| AMP Ampicillin | MIC mg/L | ORG-075 | <= 8 | 16 | >= 32 | yes |
| AMP Ampicillin | MIC mg/L | ORG-076 | <= 8 | 16 | >= 32 | yes |
| AMP Ampicillin | MIC mg/L | ORG-077 | <= 8 | 16 | >= 32 | yes |
| AMP Ampicillin | disk mm | ORG-066 | >= 27 | - | - | yes |
| AMP Ampicillin | disk mm | ORG-075 | >= 17 | 14-16 | <= 13 | yes |
| AMP Ampicillin | disk mm | ORG-076 | >= 17 | 14-16 | <= 13 | yes |
| AMP Ampicillin | disk mm | ORG-077 | >= 17 | 14-16 | <= 13 | yes |
| AZM Azithromycin | MIC mg/L | ORG-063 | <= 0.25 | - | - | yes |
| AZM Azithromycin | MIC mg/L | ORG-064 (Cardiobacterium and Eikenella are not separately in this system's vocabulary) | <= 4 | - | - | yes |
| AZM Azithromycin | MIC mg/L | ORG-065 (Cardiobacterium and Eikenella are not separately in this system's vocabulary) | <= 4 | - | - | yes |
| AZM Azithromycin | MIC mg/L | ORG-066 | <= 1 | - | - | yes |
| AZM Azithromycin | MIC mg/L | ORG-075 | <= 2 | - | - | yes |
| AZM Azithromycin | MIC mg/L | ORG-076 | <= 2 | - | - | yes |
| AZM Azithromycin | MIC mg/L | ORG-077 | <= 2 | - | - | yes |
| AZM Azithromycin | disk mm | ORG-063 | >= 26 | - | - | yes |
| AZM Azithromycin | disk mm | ORG-066 | >= 20 | - | - | yes |
| CAZ Ceftazidime | MIC mg/L | ORG-063 | <= 2 | - | - | yes |
| CAZ Ceftazidime | MIC mg/L | ORG-075 | <= 4 | 8 | >= 16 | yes |
| CAZ Ceftazidime | MIC mg/L | ORG-076 | <= 4 | 8 | >= 16 | yes |
| CAZ Ceftazidime | MIC mg/L | ORG-077 | <= 4 | 8 | >= 16 | yes |
| CAZ Ceftazidime | disk mm | ORG-075 | >= 21 | 18-20 | <= 17 | yes |
| CAZ Ceftazidime | disk mm | ORG-076 | >= 21 | 18-20 | <= 17 | yes |
| CAZ Ceftazidime | disk mm | ORG-077 | >= 21 | 18-20 | <= 17 | yes |
| CHL Chloramphenicol | MIC mg/L | ORG-017 | <= 4 | - | >= 8 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| CHL Chloramphenicol | MIC mg/L | ORG-026 (not Bacillus anthracis) | <= 8 | 16 | >= 32 | yes |
| CHL Chloramphenicol | MIC mg/L | ORG-063 | <= 2 | 4 | >= 8 | yes |
| CHL Chloramphenicol | MIC mg/L | ORG-064 (Cardiobacterium and Eikenella are not separately in this system's vocabulary) | <= 4 | 8 | >= 16 | yes |
| CHL Chloramphenicol | MIC mg/L | ORG-065 (Cardiobacterium and Eikenella are not separately in this system's vocabulary) | <= 4 | 8 | >= 16 | yes |
| CHL Chloramphenicol | MIC mg/L | ORG-066 | <= 2 | - | - | yes |
| CHL Chloramphenicol | MIC mg/L | ORG-075 | <= 8 | 16 | >= 32 | yes |
| CHL Chloramphenicol | MIC mg/L | ORG-076 | <= 8 | 16 | >= 32 | yes |
| CHL Chloramphenicol | MIC mg/L | ORG-077 | <= 8 | 16 | >= 32 | yes |
| CHL Chloramphenicol | disk mm | ORG-066 | >= 28 | - | - | yes |
| CHL Chloramphenicol | disk mm | ORG-075 | >= 18 | 13-17 | <= 12 | yes |
| CHL Chloramphenicol | disk mm | ORG-076 | >= 18 | 13-17 | <= 12 | yes |
| CHL Chloramphenicol | disk mm | ORG-077 | >= 18 | 13-17 | <= 12 | yes |
| CIP Ciprofloxacin | MIC mg/L | ORG-017 | <= 0.25 | 0.5 | >= 1 | yes |
| CIP Ciprofloxacin | MIC mg/L | ORG-018 | <= 1 | 2 | >= 4 | yes |
| CIP Ciprofloxacin | MIC mg/L | ORG-021 | <= 1 | 2 | >= 4 | yes |
| CIP Ciprofloxacin | MIC mg/L | ORG-022 | <= 1 | 2 | >= 4 | yes |
| CIP Ciprofloxacin | MIC mg/L | ORG-026 (not Bacillus anthracis) | <= 1 | 2 | >= 4 | yes |
| CIP Ciprofloxacin | MIC mg/L | ORG-032 | <= 1 | - | - | yes |
| CIP Ciprofloxacin | MIC mg/L | ORG-063 | <= 1 | - | - | yes |
| CIP Ciprofloxacin | MIC mg/L | ORG-064 (Cardiobacterium and Eikenella are not separately in this system's vocabulary) | <= 1 | 2 | >= 4 | yes |
| CIP Ciprofloxacin | MIC mg/L | ORG-065 (Cardiobacterium and Eikenella are not separately in this system's vocabulary) | <= 1 | 2 | >= 4 | yes |
| CIP Ciprofloxacin | MIC mg/L | ORG-072 | <= 1 | 2 | >= 4 | yes |
| CIP Ciprofloxacin | MIC mg/L | ORG-073 | <= 1 | 2 | >= 4 | yes |
| CIP Ciprofloxacin | MIC mg/L | ORG-075 | <= 1 | 2 | >= 4 | yes |
| CIP Ciprofloxacin | MIC mg/L | ORG-076 | <= 1 | 2 | >= 4 | yes |
| CIP Ciprofloxacin | MIC mg/L | ORG-077 | <= 1 | 2 | >= 4 | yes |
| CIP Ciprofloxacin | disk mm | ORG-072 | >= 24 | 21-23 | <= 20 | yes |
| CIP Ciprofloxacin | disk mm | ORG-073 | >= 24 | 21-23 | <= 20 | yes |
| CIP Ciprofloxacin | disk mm | ORG-075 | >= 21 | 16-20 | <= 15 | yes |
| CIP Ciprofloxacin | disk mm | ORG-076 | >= 21 | 16-20 | <= 15 | yes |
| CIP Ciprofloxacin | disk mm | ORG-077 | >= 21 | 16-20 | <= 15 | yes |
| CLI Clindamycin | MIC mg/L | ORG-017 | <= 0.25 | 0.5 | >= 1 | yes |
| CLI Clindamycin | MIC mg/L | ORG-021 | <= 0.5 | 1-2 | >= 4 | yes |
| CLI Clindamycin | MIC mg/L | ORG-022 | <= 0.5 | 1-2 | >= 4 | yes |
| CLI Clindamycin | MIC mg/L | ORG-026 (not Bacillus anthracis) | <= 0.5 | 1-2 | >= 4 | yes |
| CLI Clindamycin | MIC mg/L | ORG-027 | <= 0.5 | 1 | >= 2 | yes |
| CLI Clindamycin | MIC mg/L | ORG-032 | <= 0.25 | 0.5 | >= 1 | yes |
| CLI Clindamycin | MIC mg/L | ORG-063 | <= 0.5 | 1-2 | >= 4 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| CLR Clarithromycin | MIC mg/L | ORG-063 | <= 1 | - | - | yes |
| CLR Clarithromycin | MIC mg/L | ORG-064 (Cardiobacterium and Eikenella are not separately in this system's vocabulary) | <= 8 | 16 | >= 32 | yes |
| CLR Clarithromycin | MIC mg/L | ORG-065 (Cardiobacterium and Eikenella are not separately in this system's vocabulary) | <= 8 | 16 | >= 32 | yes |
| CLR Clarithromycin | disk mm | ORG-063 | >= 24 | - | - | yes |
| CRO Ceftriaxone | MIC mg/L | ORG-017 | <= 1 | 2 | >= 4 | yes |
| CRO Ceftriaxone | MIC mg/L | ORG-018 | <= 1 | 2 | >= 4 | yes |
| CRO Ceftriaxone | MIC mg/L | ORG-021 | <= 1 | 2 | >= 4 | yes |
| CRO Ceftriaxone | MIC mg/L | ORG-022 | <= 1 | 2 | >= 4 | yes |
| CRO Ceftriaxone | MIC mg/L | ORG-032 | <= 1 | - | - | yes |
| CRO Ceftriaxone | MIC mg/L | ORG-063 | <= 2 | - | - | yes |
| CRO Ceftriaxone | MIC mg/L | ORG-064 (Cardiobacterium and Eikenella are not separately in this system's vocabulary) | <= 2 | - | - | yes |
| CRO Ceftriaxone | MIC mg/L | ORG-065 (Cardiobacterium and Eikenella are not separately in this system's vocabulary) | <= 2 | - | - | yes |
| CRO Ceftriaxone | MIC mg/L | ORG-066 | <= 0.12 | - | - | yes |
| CRO Ceftriaxone | disk mm | ORG-066 | >= 34 | - | - | yes |
| CTX Cefotaxime | MIC mg/L | ORG-017 | <= 1 | 2 | >= 4 | yes |
| CTX Cefotaxime | MIC mg/L | ORG-018 | <= 1 | 2 | >= 4 | yes |
| CTX Cefotaxime | MIC mg/L | ORG-021 | <= 1 | 2 | >= 4 | yes |
| CTX Cefotaxime | MIC mg/L | ORG-022 | <= 1 | 2 | >= 4 | yes |
| CTX Cefotaxime | MIC mg/L | ORG-032 | <= 1 | - | - | yes |
| CTX Cefotaxime | MIC mg/L | ORG-063 | <= 2 | - | - | yes |
| CTX Cefotaxime | MIC mg/L | ORG-064 (Cardiobacterium and Eikenella are not separately in this system's vocabulary) | <= 2 | - | - | yes |
| CTX Cefotaxime | MIC mg/L | ORG-065 (Cardiobacterium and Eikenella are not separately in this system's vocabulary) | <= 2 | - | - | yes |
| CTX Cefotaxime | MIC mg/L | ORG-075 | <= 1 | 2 | >= 4 | yes |
| CTX Cefotaxime | MIC mg/L | ORG-076 | <= 1 | 2 | >= 4 | yes |
| CTX Cefotaxime | MIC mg/L | ORG-077 | <= 1 | 2 | >= 4 | yes |
| CTX Cefotaxime | disk mm | ORG-075 | >= 26 | 23-25 | <= 22 | yes |
| CTX Cefotaxime | disk mm | ORG-076 | >= 26 | 23-25 | <= 22 | yes |
| CTX Cefotaxime | disk mm | ORG-077 | >= 26 | 23-25 | <= 22 | yes |
| CXM Cefuroxime | MIC mg/L | ORG-063 (oral) | <= 4 | 8 | >= 16 | yes |
| CXM Cefuroxime | MIC mg/L | ORG-075 (parenteral) | <= 8 | 16 | >= 32 | yes |
| CXM Cefuroxime | MIC mg/L | ORG-076 (parenteral) | <= 8 | 16 | >= 32 | yes |
| CXM Cefuroxime | MIC mg/L | ORG-077 (parenteral) | <= 8 | 16 | >= 32 | yes |
| CXM Cefuroxime | disk mm | ORG-075 (parenteral) | >= 18 | 15-17 | <= 14 | yes |
| CXM Cefuroxime | disk mm | ORG-076 (parenteral) | >= 18 | 15-17 | <= 14 | yes |
| CXM Cefuroxime | disk mm | ORG-077 (parenteral) | >= 18 | 15-17 | <= 14 | yes |
| CZO Cefazolin | MIC mg/L | ORG-075 | <= 2 | 4 | >= 8 | yes |
| CZO Cefazolin | MIC mg/L | ORG-076 | <= 2 | 4 | >= 8 | yes |
| CZO Cefazolin | MIC mg/L | ORG-077 | <= 2 | 4 | >= 8 | yes |
| DAP Daptomycin | MIC mg/L | ORG-021 | <= 1 | - | - | yes |
| DAP Daptomycin | MIC mg/L | ORG-022 | <= 1 | - | - | yes |
| DAP Daptomycin | MIC mg/L | ORG-027 | <= 4 | - | - | yes |
| DOX Doxycycline | MIC mg/L | ORG-021 | <= 4 | 8 | >= 16 | yes |
| DOX Doxycycline | MIC mg/L | ORG-022 | <= 4 | 8 | >= 16 | yes |
| DOX Doxycycline | MIC mg/L | ORG-066 | <= 0.5 | - | - | yes |
| DOX Doxycycline | MIC mg/L | ORG-072 | <= 2 | 4 | >= 8 | yes |
| DOX Doxycycline | MIC mg/L | ORG-073 | <= 2 | 4 | >= 8 | yes |
| DOX Doxycycline | MIC mg/L | ORG-075 | <= 4 | 8 | >= 16 | yes |
| DOX Doxycycline | MIC mg/L | ORG-076 | <= 4 | 8 | >= 16 | yes |
| DOX Doxycycline | MIC mg/L | ORG-077 | <= 4 | 8 | >= 16 | yes |
| DOX Doxycycline | disk mm | ORG-066 | >= 23 | - | - | yes |
| ERY Erythromycin | MIC mg/L | ORG-017 | <= 0.25 | 0.5 | >= 1 | yes |
| ERY Erythromycin | MIC mg/L | ORG-021 | <= 0.5 | 1 | >= 2 | yes |
| ERY Erythromycin | MIC mg/L | ORG-022 | <= 0.5 | 1 | >= 2 | yes |
| ERY Erythromycin | MIC mg/L | ORG-026 (not Bacillus anthracis) | <= 0.5 | 1-4 | >= 8 | yes |
| ERY Erythromycin | MIC mg/L | ORG-027 | <= 0.5 | 1-4 | >= 8 | yes |
| ERY Erythromycin | MIC mg/L | ORG-032 | <= 0.25 | 0.5 | >= 1 | yes |
| ERY Erythromycin | MIC mg/L | ORG-063 | <= 2 | - | - | yes |
| ERY Erythromycin | MIC mg/L | ORG-066 | <= 0.5 | 1 | >= 2 | yes |
| ERY Erythromycin | MIC mg/L | ORG-072 | <= 8 | 16 | >= 32 | yes |
| ERY Erythromycin | MIC mg/L | ORG-073 | <= 8 | 16 | >= 32 | yes |
| ERY Erythromycin | disk mm | ORG-063 | >= 21 | - | - | yes |
| ERY Erythromycin | disk mm | ORG-066 | >= 27 | 25-26 | <= 24 | yes |
| ERY Erythromycin | disk mm | ORG-072 | >= 16 | 13-15 | <= 12 | yes |
| ERY Erythromycin | disk mm | ORG-073 | >= 16 | 13-15 | <= 12 | yes |
| FEP Cefepime | MIC mg/L | ORG-017 | <= 1 | 2 | >= 4 | yes |
| FEP Cefepime | MIC mg/L | ORG-021 | <= 1 | 2 | >= 4 | yes |
| FEP Cefepime | MIC mg/L | ORG-022 | <= 1 | 2 | >= 4 | yes |
| FEP Cefepime | MIC mg/L | ORG-032 | <= 1 | - | - | yes |
| FEP Cefepime | MIC mg/L | ORG-075 | <= 2 | 4-8 | >= 16 | yes |
| FEP Cefepime | MIC mg/L | ORG-076 | <= 2 | 4-8 | >= 16 | yes |
| FEP Cefepime | MIC mg/L | ORG-077 | <= 2 | 4-8 | >= 16 | yes |
| FEP Cefepime | disk mm | ORG-075 | >= 25 | 19-24 | <= 18 | yes |
| FEP Cefepime | disk mm | ORG-076 | >= 25 | 19-24 | <= 18 | yes |
| FEP Cefepime | disk mm | ORG-077 | >= 25 | 19-24 | <= 18 | yes |
| FOX Cefoxitin screen | MIC mg/L | ORG-075 | <= 8 | 16 | >= 32 | yes |
| FOX Cefoxitin screen | MIC mg/L | ORG-076 | <= 8 | 16 | >= 32 | yes |
| FOX Cefoxitin screen | MIC mg/L | ORG-077 | <= 8 | 16 | >= 32 | yes |
| FOX Cefoxitin screen | disk mm | ORG-075 | >= 18 | 15-17 | <= 14 | yes |
| FOX Cefoxitin screen | disk mm | ORG-076 | >= 18 | 15-17 | <= 14 | yes |
| FOX Cefoxitin screen | disk mm | ORG-077 | >= 18 | 15-17 | <= 14 | yes |
| GAT Gatifloxacin | MIC mg/L | ORG-032 | <= 1 | - | - | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| GEN Gentamicin | MIC mg/L | ORG-021 | <= 4 | 8 | >= 16 | yes |
| GEN Gentamicin | MIC mg/L | ORG-022 | <= 4 | 8 | >= 16 | yes |
| GEN Gentamicin | MIC mg/L | ORG-026 (not Bacillus anthracis) | <= 4 | 8 | >= 16 | yes |
| GEN Gentamicin | MIC mg/L | ORG-075 | <= 4 | 8 | >= 16 | yes |
| GEN Gentamicin | MIC mg/L | ORG-076 | <= 4 | 8 | >= 16 | yes |
| GEN Gentamicin | MIC mg/L | ORG-077 | <= 4 | 8 | >= 16 | yes |
| GEN Gentamicin | disk mm | ORG-075 | >= 15 | 13-14 | <= 12 | yes |
| GEN Gentamicin | disk mm | ORG-076 | >= 15 | 13-14 | <= 12 | yes |
| GEN Gentamicin | disk mm | ORG-077 | >= 15 | 13-14 | <= 12 | yes |
| IPM Imipenem | MIC mg/L | ORG-017 | <= 0.5 | 1 | >= 2 | yes |
| IPM Imipenem | MIC mg/L | ORG-026 (not Bacillus anthracis) | <= 4 | 8 | >= 16 | yes |
| IPM Imipenem | MIC mg/L | ORG-027 | <= 0.5 | 1 | >= 2 | yes |
| IPM Imipenem | MIC mg/L | ORG-032 | <= 0.5 | - | - | yes |
| IPM Imipenem | MIC mg/L | ORG-064 (Cardiobacterium and Eikenella are not separately in this system's vocabulary) | <= 0.5 | 1 | >= 2 | yes |
| IPM Imipenem | MIC mg/L | ORG-065 | <= 4 | 8 | >= 16 | yes |
| IPM Imipenem | MIC mg/L | ORG-075 | <= 1 | 2 | >= 4 | yes |
| IPM Imipenem | MIC mg/L | ORG-076 | <= 1 | 2 | >= 4 | yes |
| IPM Imipenem | MIC mg/L | ORG-077 | <= 1 | 2 | >= 4 | yes |
| IPM Imipenem | disk mm | ORG-075 | >= 23 | 20-22 | <= 19 | yes |
| IPM Imipenem | disk mm | ORG-076 | >= 23 | 20-22 | <= 19 | yes |
| IPM Imipenem | disk mm | ORG-077 | >= 23 | 20-22 | <= 19 | yes |
| LNZ Linezolid | MIC mg/L | ORG-018 | <= 2 | - | - | yes |
| LNZ Linezolid | MIC mg/L | ORG-021 | <= 2 | - | - | yes |
| LNZ Linezolid | MIC mg/L | ORG-022 | <= 2 | - | - | yes |
| LNZ Linezolid | MIC mg/L | ORG-027 | <= 4 | - | - | yes |
| LVX Levofloxacin | MIC mg/L | ORG-017 | <= 2 | 4 | >= 8 | yes |
| LVX Levofloxacin | MIC mg/L | ORG-018 | <= 2 | 4 | >= 8 | yes |
| LVX Levofloxacin | MIC mg/L | ORG-026 (not Bacillus anthracis) | <= 2 | 4 | >= 8 | yes |
| LVX Levofloxacin | MIC mg/L | ORG-032 | <= 2 | - | - | yes |
| LVX Levofloxacin | MIC mg/L | ORG-063 | <= 2 | - | - | yes |
| LVX Levofloxacin | MIC mg/L | ORG-064 (Cardiobacterium and Eikenella are not separately in this system's vocabulary) | <= 2 | 4 | >= 8 | yes |
| LVX Levofloxacin | MIC mg/L | ORG-065 (Cardiobacterium and Eikenella are not separately in this system's vocabulary) | <= 2 | 4 | >= 8 | yes |
| LVX Levofloxacin | MIC mg/L | ORG-066 | <= 0.06 | - | - | yes |
| LVX Levofloxacin | MIC mg/L | ORG-075 | <= 2 | 4 | >= 8 | yes |
| LVX Levofloxacin | MIC mg/L | ORG-076 | <= 2 | 4 | >= 8 | yes |
| LVX Levofloxacin | MIC mg/L | ORG-077 | <= 2 | 4 | >= 8 | yes |
| LVX Levofloxacin | disk mm | ORG-066 | >= 28 | - | - | yes |
| LVX Levofloxacin | disk mm | ORG-075 | >= 17 | 14-16 | <= 13 | yes |
| LVX Levofloxacin | disk mm | ORG-076 | >= 17 | 14-16 | <= 13 | yes |
| LVX Levofloxacin | disk mm | ORG-077 | >= 17 | 14-16 | <= 13 | yes |
| MEM Meropenem | MIC mg/L | ORG-017 | <= 0.5 | 1 | >= 2 | yes |
| MEM Meropenem | MIC mg/L | ORG-018 | <= 0.5 | - | - | yes |
| MEM Meropenem | MIC mg/L | ORG-019 | <= 0.25 | - | - | yes |
| MEM Meropenem | MIC mg/L | ORG-021 | <= 0.25 | 0.5 | >= 1 | yes |
| MEM Meropenem | MIC mg/L | ORG-022 | <= 0.25 | 0.5 | >= 1 | yes |
| MEM Meropenem | MIC mg/L | ORG-026 (not Bacillus anthracis) | <= 4 | 8 | >= 16 | yes |
| MEM Meropenem | MIC mg/L | ORG-027 | <= 1 | 2 | >= 4 | yes |
| MEM Meropenem | MIC mg/L | ORG-032 | <= 0.5 | - | - | yes |
| MEM Meropenem | MIC mg/L | ORG-064 (Cardiobacterium and Eikenella are not separately in this system's vocabulary) | <= 0.5 | 1 | >= 2 | yes |
| MEM Meropenem | MIC mg/L | ORG-065 | <= 4 | 8 | >= 16 | yes |
| MEM Meropenem | MIC mg/L | ORG-075 | <= 1 | 2 | >= 4 | yes |
| MEM Meropenem | MIC mg/L | ORG-076 | <= 1 | 2 | >= 4 | yes |
| MEM Meropenem | MIC mg/L | ORG-077 | <= 1 | 2 | >= 4 | yes |
| MEM Meropenem | disk mm | ORG-075 | >= 23 | 20-22 | <= 19 | yes |
| MEM Meropenem | disk mm | ORG-076 | >= 23 | 20-22 | <= 19 | yes |
| MEM Meropenem | disk mm | ORG-077 | >= 23 | 20-22 | <= 19 | yes |
| OFX Ofloxacin | MIC mg/L | ORG-075 | <= 2 | 4 | >= 8 | yes |
| OFX Ofloxacin | MIC mg/L | ORG-076 | <= 2 | 4 | >= 8 | yes |
| OFX Ofloxacin | MIC mg/L | ORG-077 | <= 2 | 4 | >= 8 | yes |
| OFX Ofloxacin | disk mm | ORG-075 | >= 16 | 13-15 | <= 12 | yes |
| OFX Ofloxacin | disk mm | ORG-076 | >= 16 | 13-15 | <= 12 | yes |
| OFX Ofloxacin | disk mm | ORG-077 | >= 16 | 13-15 | <= 12 | yes |
| PEN Penicillin G | MIC mg/L | ORG-017 | <= 0.12 | 0.25-2 | >= 4 | yes |
| PEN Penicillin G | MIC mg/L | ORG-018 | <= 0.12 | 0.25-2 | >= 4 | yes |
| PEN Penicillin G | MIC mg/L | ORG-019 | <= 2 | - | - | yes |
| PEN Penicillin G | MIC mg/L | ORG-021 | <= 0.12 | 0.25-2 | >= 4 | yes |
| PEN Penicillin G | MIC mg/L | ORG-022 | <= 0.12 | 0.25-2 | >= 4 | yes |
| PEN Penicillin G | MIC mg/L | ORG-026 (not Bacillus anthracis) | <= 0.12 | - | >= 0.25 | yes |
| PEN Penicillin G | MIC mg/L | ORG-027 | <= 8 | - | - | yes |
| PEN Penicillin G | MIC mg/L | ORG-032 | <= 0.12 | - | - | yes |
| PEN Penicillin G | MIC mg/L | ORG-064 (Cardiobacterium and Eikenella are not separately in this system's vocabulary) | <= 1 | 2 | >= 4 | yes |
| PEN Penicillin G | MIC mg/L | ORG-065 (Cardiobacterium and Eikenella are not separately in this system's vocabulary) | <= 1 | 2 | >= 4 | yes |
| PEN Penicillin G | MIC mg/L | ORG-066 | <= 0.5 | - | - | yes |
| PEN Penicillin G | disk mm | ORG-066 | >= 25 | - | - | yes |
| PIP Piperacillin | MIC mg/L | ORG-075 | <= 16 | 32-64 | >= 128 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| PIP Piperacillin | MIC mg/L | ORG-076 | <= 16 | 32-64 | >= 128 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| PIP Piperacillin | MIC mg/L | ORG-077 | <= 16 | 32-64 | >= 128 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| PIP Piperacillin | disk mm | ORG-075 | >= 21 | 18-20 | <= 17 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| PIP Piperacillin | disk mm | ORG-076 | >= 21 | 18-20 | <= 17 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| PIP Piperacillin | disk mm | ORG-077 | >= 21 | 18-20 | <= 17 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| QDA Quinupristin-dalfopristin | MIC mg/L | ORG-021 | <= 1 | 2 | >= 4 | yes |
| QDA Quinupristin-dalfopristin | MIC mg/L | ORG-022 | <= 1 | 2 | >= 4 | yes |
| RIF Rifampicin | MIC mg/L | ORG-021 | <= 1 | 2 | >= 4 | yes |
| RIF Rifampicin | MIC mg/L | ORG-022 | <= 1 | 2 | >= 4 | yes |
| RIF Rifampicin | MIC mg/L | ORG-026 (not Bacillus anthracis) | <= 1 | 2 | >= 4 | yes |
| RIF Rifampicin | MIC mg/L | ORG-063 | <= 1 | 2 | >= 4 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| RIF Rifampicin | MIC mg/L | ORG-064 (Cardiobacterium and Eikenella are not separately in this system's vocabulary) | <= 1 | 2 | >= 4 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| RIF Rifampicin | MIC mg/L | ORG-065 (Cardiobacterium and Eikenella are not separately in this system's vocabulary) | <= 1 | 2 | >= 4 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| SAM Ampicillin-sulbactam | MIC mg/L | ORG-064 (Cardiobacterium and Eikenella are not separately in this system's vocabulary) | <= 2/1 | - | >= 4/2 | yes |
| SAM Ampicillin-sulbactam | MIC mg/L | ORG-065 (Cardiobacterium and Eikenella are not separately in this system's vocabulary) | <= 2/1 | - | >= 4/2 | yes |
| SAM Ampicillin-sulbactam | MIC mg/L | ORG-075 | <= 8/4 | 16/8 | >= 32/16 | yes |
| SAM Ampicillin-sulbactam | MIC mg/L | ORG-076 | <= 8/4 | 16/8 | >= 32/16 | yes |
| SAM Ampicillin-sulbactam | MIC mg/L | ORG-077 | <= 8/4 | 16/8 | >= 32/16 | yes |
| SAM Ampicillin-sulbactam | disk mm | ORG-075 | >= 15 | 12-14 | <= 11 | yes |
| SAM Ampicillin-sulbactam | disk mm | ORG-076 | >= 15 | 12-14 | <= 11 | yes |
| SAM Ampicillin-sulbactam | disk mm | ORG-077 | >= 15 | 12-14 | <= 11 | yes |
| SUL Sulfonamides | MIC mg/L | ORG-075 | <= 256 | - | >= 512 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| SUL Sulfonamides | MIC mg/L | ORG-076 | <= 256 | - | >= 512 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| SUL Sulfonamides | MIC mg/L | ORG-077 | <= 256 | - | >= 512 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| SUL Sulfonamides | disk mm | ORG-075 | >= 17 | 13-16 | <= 12 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| SUL Sulfonamides | disk mm | ORG-076 | >= 17 | 13-16 | <= 12 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| SUL Sulfonamides | disk mm | ORG-077 | >= 17 | 13-16 | <= 12 | differs: FDA STIC website does not recognize BPs for this drug/bug combination. |
| SXT Trimethoprim-sulfamethoxazole | MIC mg/L | ORG-018 | <= 2/38 | - | >= 4/76 | yes |
| SXT Trimethoprim-sulfamethoxazole | MIC mg/L | ORG-019 | <= 0.5/9.5 | - | - | yes |
| SXT Trimethoprim-sulfamethoxazole | MIC mg/L | ORG-021 | <= 2/38 | - | >= 4/76 | yes |
| SXT Trimethoprim-sulfamethoxazole | MIC mg/L | ORG-022 | <= 2/38 | - | >= 4/76 | yes |
| SXT Trimethoprim-sulfamethoxazole | MIC mg/L | ORG-026 (not Bacillus anthracis) | <= 2/38 | - | >= 4/76 | yes |
| SXT Trimethoprim-sulfamethoxazole | MIC mg/L | ORG-063 | <= 0.5/9.5 | 1/19-2/38 | >= 4/76 | yes |
| SXT Trimethoprim-sulfamethoxazole | MIC mg/L | ORG-064 (Cardiobacterium and Eikenella are not separately in this system's vocabulary) | <= 0.5/9.5 | 1/19-2/38 | >= 4/76 | yes |
| SXT Trimethoprim-sulfamethoxazole | MIC mg/L | ORG-065 (Cardiobacterium and Eikenella are not separately in this system's vocabulary) | <= 0.5/9.5 | 1/19-2/38 | >= 4/76 | yes |
| SXT Trimethoprim-sulfamethoxazole | MIC mg/L | ORG-066 | <= 0.5/9.5 | - | - | yes |
| SXT Trimethoprim-sulfamethoxazole | MIC mg/L | ORG-075 | <= 2/38 | - | >= 4/76 | yes |
| SXT Trimethoprim-sulfamethoxazole | MIC mg/L | ORG-076 | <= 2/38 | - | >= 4/76 | yes |
| SXT Trimethoprim-sulfamethoxazole | MIC mg/L | ORG-077 | <= 2/38 | - | >= 4/76 | yes |
| SXT Trimethoprim-sulfamethoxazole | disk mm | ORG-063 | >= 13 | 11-12 | <= 10 | yes |
| SXT Trimethoprim-sulfamethoxazole | disk mm | ORG-066 | >= 24 | - | - | yes |
| SXT Trimethoprim-sulfamethoxazole | disk mm | ORG-075 | >= 16 | 11-15 | <= 10 | yes |
| SXT Trimethoprim-sulfamethoxazole | disk mm | ORG-076 | >= 16 | 11-15 | <= 10 | yes |
| SXT Trimethoprim-sulfamethoxazole | disk mm | ORG-077 | >= 16 | 11-15 | <= 10 | yes |
| TCY Tetracycline | MIC mg/L | ORG-018 | <= 2 | 4 | >= 8 | yes |
| TCY Tetracycline | MIC mg/L | ORG-021 | <= 4 | 8 | >= 16 | yes |
| TCY Tetracycline | MIC mg/L | ORG-022 | <= 4 | 8 | >= 16 | yes |
| TCY Tetracycline | MIC mg/L | ORG-026 (not Bacillus anthracis) | <= 4 | 8 | >= 16 | yes |
| TCY Tetracycline | MIC mg/L | ORG-063 | <= 2 | 4 | >= 8 | yes |
| TCY Tetracycline | MIC mg/L | ORG-064 (Cardiobacterium and Eikenella are not separately in this system's vocabulary) | <= 2 | 4 | >= 8 | yes |
| TCY Tetracycline | MIC mg/L | ORG-065 (Cardiobacterium and Eikenella are not separately in this system's vocabulary) | <= 2 | 4 | >= 8 | yes |
| TCY Tetracycline | MIC mg/L | ORG-066 | <= 1 | - | - | yes |
| TCY Tetracycline | MIC mg/L | ORG-072 | <= 4 | 8 | >= 16 | yes |
| TCY Tetracycline | MIC mg/L | ORG-073 | <= 4 | 8 | >= 16 | yes |
| TCY Tetracycline | MIC mg/L | ORG-075 | <= 4 | 8 | >= 16 | yes |
| TCY Tetracycline | MIC mg/L | ORG-076 | <= 4 | 8 | >= 16 | yes |
| TCY Tetracycline | MIC mg/L | ORG-077 | <= 4 | 8 | >= 16 | yes |
| TCY Tetracycline | disk mm | ORG-063 | >= 29 | 25-28 | <= 24 | yes |
| TCY Tetracycline | disk mm | ORG-066 | >= 23 | - | - | yes |
| TCY Tetracycline | disk mm | ORG-072 | >= 26 | 23-25 | <= 22 | yes |
| TCY Tetracycline | disk mm | ORG-073 | >= 26 | 23-25 | <= 22 | yes |
| TCY Tetracycline | disk mm | ORG-075 | >= 15 | 12-14 | <= 11 | yes |
| TCY Tetracycline | disk mm | ORG-076 | >= 15 | 12-14 | <= 11 | yes |
| TCY Tetracycline | disk mm | ORG-077 | >= 15 | 12-14 | <= 11 | yes |
| TZP Piperacillin-tazobactam | MIC mg/L | ORG-075 | <= 16/4 | 32/4-64/4 | >= 128/4 | yes |
| TZP Piperacillin-tazobactam | MIC mg/L | ORG-076 | <= 16/4 | 32/4-64/4 | >= 128/4 | yes |
| TZP Piperacillin-tazobactam | MIC mg/L | ORG-077 | <= 16/4 | 32/4-64/4 | >= 128/4 | yes |
| TZP Piperacillin-tazobactam | disk mm | ORG-075 | >= 21 | 18-20 | <= 17 | yes |
| TZP Piperacillin-tazobactam | disk mm | ORG-076 | >= 21 | 18-20 | <= 17 | yes |
| TZP Piperacillin-tazobactam | disk mm | ORG-077 | >= 21 | 18-20 | <= 17 | yes |
| VAN Vancomycin | MIC mg/L | ORG-017 | <= 1 | - | - | yes |
| VAN Vancomycin | MIC mg/L | ORG-018 | <= 1 | - | - | yes |
| VAN Vancomycin | MIC mg/L | ORG-021 | <= 2 | - | - | yes |
| VAN Vancomycin | MIC mg/L | ORG-022 | <= 2 | - | - | yes |
| VAN Vancomycin | MIC mg/L | ORG-026 (not Bacillus anthracis) | <= 4 | - | - | yes |
| VAN Vancomycin | MIC mg/L | ORG-027 | <= 2 | 4-8 | >= 16 | yes |

**Intrinsic resistance in this group**

- BPR: report_resistant - Low affinity penicillin binding protein 3
- CAT: report_resistant - Low affinity penicillin binding protein 3
- CAZ: report_resistant - Low affinity penicillin binding protein 3
- CDN: report_resistant - Low affinity penicillin binding protein 3
- CDR: report_resistant - Low affinity penicillin binding protein 3
- CEC: report_resistant - Low affinity penicillin binding protein 3
- CFM: report_resistant - Low affinity penicillin binding protein 3
- CFP: report_resistant - Low affinity penicillin binding protein 3
- CID: report_resistant - Low affinity penicillin binding protein 3
- CPD: report_resistant - Low affinity penicillin binding protein 3
- CPR: report_resistant - Low affinity penicillin binding protein 3
- CPT: report_resistant - Low affinity penicillin binding protein 3
- CRO: report_resistant - Low affinity penicillin binding protein 3
- CTB: report_resistant - Low affinity penicillin binding protein 3
- CTX: report_resistant - Low affinity penicillin binding protein 3
- CXM: report_resistant - Low affinity penicillin binding protein 3
- CZO: report_resistant - Low affinity penicillin binding protein 3
- DAL: report_resistant - D-alanine-D-lactate cell wall precursor: vancomycin cannot bind
- DAL: report_resistant - Intrinsic vancomycin resistance in Erysipelothrix rhusiopathiae
- FEP: report_resistant - Low affinity penicillin binding protein 3
- MAN: report_resistant - Low affinity penicillin binding protein 3
- ORI: report_resistant - D-alanine-D-lactate cell wall precursor: vancomycin cannot bind
- ORI: report_resistant - Intrinsic vancomycin resistance in Erysipelothrix rhusiopathiae
- SLF: report_resistant - Intrinsic trimethoprim resistance
- SMX: report_resistant - Intrinsic trimethoprim resistance
- SUL: report_resistant - Intrinsic trimethoprim resistance
- SXT: report_resistant - Intrinsic trimethoprim resistance
- TEC: report_resistant - D-alanine-D-lactate cell wall precursor: vancomycin cannot bind
- TEC: report_resistant - Intrinsic vancomycin resistance in Erysipelothrix rhusiopathiae
- TLV: report_resistant - D-alanine-D-lactate cell wall precursor: vancomycin cannot bind
- TLV: report_resistant - Intrinsic vancomycin resistance in Erysipelothrix rhusiopathiae
- TMP: report_resistant - Intrinsic trimethoprim resistance
- VAN: report_resistant - D-alanine-D-lactate cell wall precursor: vancomycin cannot bind
- VAN: report_resistant - Intrinsic vancomycin resistance in Erysipelothrix rhusiopathiae
- ZOX: report_resistant - Low affinity penicillin binding protein 3

## AG-18 Mycobacterium tuberculosis complex / مركب المتفطرة السلية
CLSI reference: CLSI M24 tables
Method note: Agar proportion or automated broth method in a containment laboratory.

Organisms: Mycobacterium tuberculosis complex (ORG-089)

**Method** agar_dilution on Middlebrook 7H10 agar proportion method, or a validated automated broth system, co2 atmosphere, 21 days, read at 21 hours at 37 degrees.
QC strain: Mycobacterium tuberculosis H37Rv ATCC 27294
Pitfall: Testing is performed only in a containment laboratory. Pyrazinamide needs an acid medium and is the least reproducible of the first line agents.

### P-023 - Mycobacterium tuberculosis complex, first line agents (any site)

| Agent | Tier | On the report | Released by | Comment |
|---|---|---|---|---|
| EMB Ethambutol | primary | reported routinely | - | - |
| INH Isoniazid | primary | reported routinely | - | - |
| PZA Pyrazinamide | primary | reported routinely | - | Requires an acid medium; the least reproducible of the four. |
| RIF Rifampicin | primary | reported routinely | - | Here rifampicin is a first line antituberculous agent, not an adjunct, and resistance to it defines multidrug resistant tuberculosis. |
| AMK Amikacin | secondary | held back until released | Released when rifampicin or isoniazid resistance is found | - |
| LVX Levofloxacin | secondary | held back until released | Released when rifampicin or isoniazid resistance is found | - |
| STR Streptomycin | secondary | on request only | - | - |

**No breakpoint is stored for this group.** A result for it cannot be given a category.

## AG-19 Non-tuberculous mycobacteria / المتفطرات غير السلية
CLSI reference: CLSI M24 tables
Method note: Broth microdilution with extended incubation. Macrolide results need 14 day reading for inducible resistance in Mycobacterium abscessus.

Organisms: Mycobacterium avium complex (ORG-090), Mycobacterium abscessus complex (ORG-091), Mycobacterium fortuitum group (ORG-092), Mycobacterium kansasii (ORG-093), Mycobacterium marinum (ORG-094)

**Method** broth_microdilution on Cation adjusted Mueller-Hinton broth, ambient atmosphere, 3-5 days for rapid growers, 7-14 for slow growers hours at 30 for rapid growers degrees.
QC strain: Mycobacterium peregrinum ATCC 700686
Pitfall: Clarithromycin must be re-read at 14 days for Mycobacterium abscessus: an inducible erm gene turns a susceptible result resistant and treating on the day 3 result fails.

### P-024 - Non-tuberculous mycobacterium (any site)

| Agent | Tier | On the report | Released by | Comment |
|---|---|---|---|---|
| AMK Amikacin | primary | reported routinely | - | - |
| CLR Clarithromycin | primary | reported routinely | - | Re-read at 14 days for Mycobacterium abscessus: inducible erm resistance appears late and treating on the early result fails. |
| DOX Doxycycline | secondary | reported selectively | - | - |
| IPM Imipenem | secondary | reported selectively | - | Relevant to Mycobacterium abscessus and the rapid growers. |
| LNZ Linezolid | secondary | reported selectively | - | - |
| LVX Levofloxacin | secondary | reported selectively | - | - |
| MFX Moxifloxacin | secondary | reported selectively | - | - |
| SXT Trimethoprim-sulfamethoxazole | secondary | reported selectively | - | - |

**No breakpoint is stored for this group.** A result for it cannot be given a category.

**Intrinsic resistance in this group**

- EMB: do_not_test - The first line antituberculous agents have no reliable activity against non-tuberculous mycobacteria
- INH: do_not_test - The first line antituberculous agents have no reliable activity against non-tuberculous mycobacteria
- PZA: do_not_test - The first line antituberculous agents have no reliable activity against non-tuberculous mycobacteria

## AG-20 Yeasts / الخمائر
CLSI reference: CLSI M27 and M60 tables
Method note: Broth microdilution, or a gradient method where it is validated. Caspofungin is not tested.

Organisms: Candida albicans (ORG-095), Nakaseomyces glabratus (Candida glabrata) (ORG-096), Candida parapsilosis (ORG-097), Candida tropicalis (ORG-098), Pichia kudriavzevii (Candida krusei) (ORG-099), Candidozyma auris (Candida auris) (ORG-100), Cryptococcus neoformans (ORG-101), Cryptococcus gattii (ORG-102)

**Method** broth_microdilution on RPMI 1640 with MOPS buffer, ambient atmosphere, 24, with 48 for some agents hours at 35 degrees.
QC strain: Candida parapsilosis ATCC 22019 and Candida krusei ATCC 6258
Pitfall: Trailing growth is read as the first well with a 50 percent reduction for the azoles and echinocandins, not as complete inhibition. Reading trailing growth as resistance is the commonest antifungal error.

### P-025 - Yeast from a sterile site or an invasive infection (any site)
A yeast from a non-sterile site is usually colonisation and the panel is not released for it.

| Agent | Tier | On the report | Released by | Comment |
|---|---|---|---|---|
| CAS Caspofungin | primary | never reported | - | Suppressed. CLSI advises against caspofungin susceptibility testing because results vary too much between laboratories; micafungin or anidulafungin is tested instead and the class result is inferred. |
| FLU Fluconazole | primary | reported routinely | - | Nakaseomyces glabratus is interpreted only as susceptible-dose-dependent or resistant, never plain susceptible. Pichia kudriavzevii is reported resistant from the intrinsic resistance table. |
| MCF Micafungin | primary | reported routinely | - | Tested as the echinocandin class representative. |
| VOR Voriconazole | primary | reported routinely | - | - |
| AMB Amphotericin B | secondary | reported selectively | - | - |
| ANF Anidulafungin | secondary | reported selectively | - | - |
| ISA Isavuconazole | secondary | on request only | - | - |
| POS Posaconazole | secondary | on request only | - | - |
| FCY Flucytosine | supplemental | on request only | - | Only beside a second agent: resistance appears on monotherapy. |

**No breakpoint is stored for this group.** A result for it cannot be given a category.

**Intrinsic resistance in this group**

- ANF: report_resistant - Cryptococcal cell wall glucan synthase is not inhibited by the echinocandins
- CAS: report_resistant - Cryptococcal cell wall glucan synthase is not inhibited by the echinocandins
- FLU: report_resistant - Intrinsically reduced affinity of the Erg11 target for fluconazole
- MCF: report_resistant - Cryptococcal cell wall glucan synthase is not inhibited by the echinocandins

## AG-21 Moulds / الفطريات الخيطية
CLSI reference: CLSI M38 and M61 tables
Method note: Broth microdilution. Clinical breakpoints barely exist; most results are epidemiological cut-off values.

Organisms: Aspergillus fumigatus (ORG-103), Aspergillus flavus (ORG-104), Aspergillus niger (ORG-105), Mucorales (ORG-106), Fusarium species (ORG-107)

**Method** broth_microdilution on RPMI 1640 with MOPS buffer, ambient atmosphere, 46-50 hours at 35 degrees.
QC strain: Aspergillus flavus ATCC 204304
Pitfall: Most results are epidemiological cut-off values, not clinical breakpoints, and the report must say so.

### P-026 - Mould from an invasive infection (any site)

| Agent | Tier | On the report | Released by | Comment |
|---|---|---|---|---|
| AMB Amphotericin B | primary | reported routinely | - | - |
| FLU Fluconazole | primary | never reported | - | Suppressed: fluconazole has no mould activity at all. |
| POS Posaconazole | primary | reported routinely | - | - |
| VOR Voriconazole | primary | reported routinely | - | Mucorales are reported resistant from the intrinsic resistance table. |
| ISA Isavuconazole | secondary | reported selectively | - | - |
| ITR Itraconazole | secondary | on request only | - | - |
| MCF Micafungin | supplemental | on request only | - | No activity against Mucorales or Fusarium. |

**No breakpoint is stored for this group.** A result for it cannot be given a category.

**Intrinsic resistance in this group**

- ANF: report_resistant - Mucorales are not inhibited by echinocandins
- ANF: report_resistant - Fusarium is not inhibited by echinocandins
- CAS: report_resistant - Mucorales are not inhibited by echinocandins
- CAS: report_resistant - Fusarium is not inhibited by echinocandins
- FLU: do_not_test - No fluconazole activity against moulds
- FLU: report_resistant - No fluconazole activity against Mucorales
- FLU: report_resistant - No fluconazole activity against Fusarium
- MCF: report_resistant - Mucorales are not inhibited by echinocandins
- MCF: report_resistant - Fusarium is not inhibited by echinocandins
- VOR: report_resistant - Mucorales lack the voriconazole target affinity

## AG-22 Dermatophytes / الفطريات الجلدية
CLSI reference: CLSI M38 dermatophyte method
Method note: Broth microdilution with a dermatophyte specific method and extended incubation.

Organisms: Trichophyton rubrum (ORG-108), Trichophyton mentagrophytes complex (ORG-109), Microsporum canis (ORG-110), Epidermophyton floccosum (ORG-111)

**Method** broth_microdilution on RPMI 1640 with MOPS buffer, dermatophyte protocol, ambient atmosphere, 4-5 days hours at 28 degrees.
QC strain: Trichophyton rubrum ATCC MYA-4438
Pitfall: Only worth doing where Trichophyton indotineae can be separated from the mentagrophytes complex; otherwise a terbinafine result cannot be attributed to a species.

### P-027 - Dermatophyte with suspected terbinafine resistance (any site)

| Agent | Tier | On the report | Released by | Comment |
|---|---|---|---|---|
| TRB Terbinafine | primary | reported routinely | - | The reason this panel exists. A resistant result must name the species, because the clinical question is Trichophyton indotineae. |
| ITR Itraconazole | secondary | reported selectively | - | - |
| FLU Fluconazole | supplemental | on request only | - | - |
| VOR Voriconazole | supplemental | on request only | - | - |

**No breakpoint is stored for this group.** A result for it cannot be given a category.

## AG-23 Organisms whose susceptibility is not tested locally / كائنات لا يُجرى لها اختبار حساسية داخل المعمل
Method note: No local susceptibility testing: either no standardised method exists, or the organism is a containment risk, or therapy does not depend on a result.

Organisms: Micrococcus species (ORG-007), Corynebacterium diphtheriae (ORG-020), Bacillus anthracis (ORG-024), Gardnerella vaginalis (ORG-028), Nocardia species (ORG-030), Yersinia pestis (ORG-050), Burkholderia pseudomallei (ORG-055), Haemophilus ducreyi (ORG-059), Commensal Neisseria species (ORG-062), Bordetella pertussis (ORG-068), Brucella species (ORG-069), Francisella tularensis (ORG-070), Legionella pneumophila (ORG-071), Helicobacter pylori (ORG-074), Clostridium tetani (ORG-085), Veillonella species (ORG-088), Malassezia species (ORG-112), Histoplasma capsulatum (ORG-113), Sporothrix schenckii complex (ORG-114), Pneumocystis jirovecii (ORG-115), Aspergillus brasiliensis (ORG-116)

**Method** refer_out on Not applicable, any atmosphere, Not applicable hours at 35 degrees.
Pitfall: Nothing in this group is tested locally. The engine must return the reason, not an empty panel.

No panel: this group is not tested locally.

**Breakpoints for this group (53)**

| Agent | Method | Applies to | S | I or SDD | R | FDA |
|---|---|---|---|---|---|---|
| AMC Amoxicillin-clavulanate | MIC mg/L | ORG-055 | <= 8/4 | 16/8 | >= 32/16 | yes |
| AMX Amoxicillin | MIC mg/L | ORG-024 | <= 0.12 | - | >= 0.25 | yes |
| CAZ Ceftazidime | MIC mg/L | ORG-055 (the Burkholderia mallei breakpoint is not carried: that organism is not in this system's vocabulary) | <= 8 | 16 | >= 32 | yes |
| CHL Chloramphenicol | MIC mg/L | ORG-050 | <= 8 | 16 | >= 32 | yes |
| CHL Chloramphenicol | MIC mg/L | ORG-070 | <= 8 | - | - | yes |
| CIP Ciprofloxacin | MIC mg/L | ORG-020 | <= 1 | 2 | >= 4 | yes |
| CIP Ciprofloxacin | MIC mg/L | ORG-024 | <= 0.25 | - | - | yes |
| CIP Ciprofloxacin | MIC mg/L | ORG-050 | <= 0.25 | - | - | yes |
| CIP Ciprofloxacin | MIC mg/L | ORG-070 | <= 0.5 | - | - | yes |
| CLI Clindamycin | MIC mg/L | ORG-007 | <= 0.5 | 1-2 | >= 4 | yes |
| CLI Clindamycin | MIC mg/L | ORG-020 | <= 0.5 | 1-2 | >= 4 | yes |
| CLR Clarithromycin | MIC mg/L | ORG-074 | <= 0.25 | 0.5 | >= 1 | yes |
| CRO Ceftriaxone | MIC mg/L | ORG-020 | <= 1 | 2 | >= 4 | yes |
| CTX Cefotaxime | MIC mg/L | ORG-020 | <= 1 | 2 | >= 4 | yes |
| DAP Daptomycin | MIC mg/L | ORG-020 | <= 1 | - | - | yes |
| DOX Doxycycline | MIC mg/L | ORG-020 | <= 4 | 8 | >= 16 | yes |
| DOX Doxycycline | MIC mg/L | ORG-024 | <= 1 | - | - | yes |
| DOX Doxycycline | MIC mg/L | ORG-050 | <= 4 | 8 | >= 16 | yes |
| DOX Doxycycline | MIC mg/L | ORG-055 (the Burkholderia mallei breakpoint is not carried: that organism is not in this system's vocabulary) | <= 4 | 8 | >= 16 | yes |
| DOX Doxycycline | MIC mg/L | ORG-069 | <= 1 | - | - | yes |
| DOX Doxycycline | MIC mg/L | ORG-070 | <= 4 | - | - | yes |
| ERY Erythromycin | MIC mg/L | ORG-007 | <= 0.5 | 1-4 | >= 8 | yes |
| ERY Erythromycin | MIC mg/L | ORG-020 | <= 0.5 | 1 | >= 2 | yes |
| FEP Cefepime | MIC mg/L | ORG-020 | <= 1 | 2 | >= 4 | yes |
| GEN Gentamicin | MIC mg/L | ORG-020 | <= 4 | 8 | >= 16 | yes |
| GEN Gentamicin | MIC mg/L | ORG-050 | <= 4 | 8 | >= 16 | yes |
| GEN Gentamicin | MIC mg/L | ORG-069 | <= 4 | - | - | yes |
| GEN Gentamicin | MIC mg/L | ORG-070 | <= 4 | 8 | >= 16 | yes |
| IPM Imipenem | MIC mg/L | ORG-055 (the Burkholderia mallei breakpoint is not carried: that organism is not in this system's vocabulary) | <= 4 | 8 | >= 16 | yes |
| LNZ Linezolid | MIC mg/L | ORG-020 | <= 2 | - | - | yes |
| LVX Levofloxacin | MIC mg/L | ORG-024 | <= 0.25 | - | - | yes |
| LVX Levofloxacin | MIC mg/L | ORG-050 | <= 0.25 | - | - | yes |
| LVX Levofloxacin | MIC mg/L | ORG-070 | <= 0.5 | - | - | yes |
| MEM Meropenem | MIC mg/L | ORG-020 | <= 0.25 | 0.5 | >= 1 | yes |
| PEN Penicillin G | MIC mg/L | ORG-007 | <= 0.12 | - | >= 0.25 | yes |
| PEN Penicillin G | MIC mg/L | ORG-020 | <= 0.12 | 0.25-2 | >= 4 | yes |
| PEN Penicillin G | MIC mg/L | ORG-024 | <= 0.5 | - | >= 1 | yes |
| QDA Quinupristin-dalfopristin | MIC mg/L | ORG-020 | <= 1 | 2 | >= 4 | yes |
| RIF Rifampicin | MIC mg/L | ORG-020 | <= 1 | 2 | >= 4 | yes |
| STR Streptomycin | MIC mg/L | ORG-069 | <= 8 | - | - | yes |
| STR Streptomycin | MIC mg/L | ORG-070 | <= 8 | - | - | yes |
| SXT Trimethoprim-sulfamethoxazole | MIC mg/L | ORG-020 | <= 2/38 | - | >= 4/76 | yes |
| SXT Trimethoprim-sulfamethoxazole | MIC mg/L | ORG-050 | <= 2/38 | - | >= 4/76 | yes |
| SXT Trimethoprim-sulfamethoxazole | MIC mg/L | ORG-055 | <= 2/38 | - | >= 4/76 | yes |
| SXT Trimethoprim-sulfamethoxazole | MIC mg/L | ORG-069 | <= 2/38 | - | - | yes |
| TCY Tetracycline | MIC mg/L | ORG-020 | <= 4 | 8 | >= 16 | yes |
| TCY Tetracycline | MIC mg/L | ORG-024 | <= 1 | - | - | yes |
| TCY Tetracycline | MIC mg/L | ORG-050 | <= 4 | 8 | >= 16 | yes |
| TCY Tetracycline | MIC mg/L | ORG-055 (the Burkholderia mallei breakpoint is not carried: that organism is not in this system's vocabulary) | <= 4 | 8 | >= 16 | yes |
| TCY Tetracycline | MIC mg/L | ORG-069 | <= 1 | - | - | yes |
| TCY Tetracycline | MIC mg/L | ORG-070 | <= 4 | - | - | yes |
| VAN Vancomycin | MIC mg/L | ORG-007 | <= 2 | - | - | yes |
| VAN Vancomycin | MIC mg/L | ORG-020 | <= 2 | - | - | yes |

**Intrinsic resistance in this group**

- FLU: do_not_test - No fluconazole activity against moulds

## Phenotypes that change a report

### RP-001 Methicillin resistant Staphylococcus aureus / المكورة العنقودية الذهبية المقاومة للميثيسيلين
- Screen: Cefoxitin disk read at a full 24 hours, or a cefoxitin MIC
- Confirm: A positive cefoxitin screen is itself the confirmation; mecA or PBP2a testing is used where the phenotype is equivocal
- On the report: Every beta-lactam except ceftaroline is reported resistant, whatever the individual zones show. This is the rule that stops a laboratory reporting a cephalosporin as susceptible for an MRSA isolate.
- Infection control: Contact precautions and a report to the infection control team.

### RP-002 Penicillinase producing staphylococcus / مكورة عنقودية منتجة للبنسليناز
- Screen: Zone edge test on the penicillin disk, or a nitrocefin test
- Confirm: A sharp zone edge or a positive nitrocefin result confirms penicillinase
- On the report: Penicillin is reported resistant even when the zone diameter is susceptible. A penicillin result must never be issued without this test.

### RP-003 Inducible clindamycin resistance (MLSb) / مقاومة مستحثة للكليندامايسين
- Screen: D-test: erythromycin and clindamycin disks placed 15 to 26 mm apart
- Confirm: Flattening of the clindamycin zone on the side facing erythromycin is a positive D-test
- On the report: Clindamycin is reported resistant with the reason stated. Reporting it susceptible invites a treatment failure that appears during therapy.

### RP-004 Reduced vancomycin susceptibility in Staphylococcus aureus / حساسية منخفضة للفانكومايسين
- Screen: Vancomycin MIC by broth microdilution or a gradient method; a disk cannot detect it
- Confirm: Repeat MIC on a fresh subculture and a population analysis where available
- On the report: A vancomycin MIC of 2 mg/L or above in Staphylococcus aureus is reported with a comment that vancomycin may fail and an alternative should be considered.
- Infection control: Notify the treating team directly.

### RP-005 Vancomycin resistant enterococcus / مكورة معوية مقاومة للفانكومايسين
- Screen: Vancomycin disk read at 24 hours with transmitted light, or an MIC
- Confirm: Repeat MIC and confirm the identification: Lactobacillus, Leuconostoc and Pediococcus are intrinsically resistant and are often mistaken for VRE
- On the report: Vancomycin and teicoplanin are reported resistant and linezolid and daptomycin are released.
- Infection control: Contact precautions and immediate notification of infection control.

### RP-006 High level aminoglycoside resistance in enterococci / مقاومة عالية للأمينوغليكوزيد
- Screen: High level gentamicin and streptomycin synergy screens
- Confirm: A positive screen is repeated before it is reported
- On the report: A positive screen is reported as no aminoglycoside synergy available, never as gentamicin resistant. It removes combination therapy from the options for enterococcal endocarditis.

### RP-007 Extended spectrum beta-lactamase / بيتالاكتاميز واسع الطيف
- Screen: Reduced susceptibility to ceftriaxone, cefotaxime or ceftazidime
- Confirm: Combination disk test with clavulanate, where the laboratory still performs confirmation
- On the report: CLSI breakpoints no longer require the category to be edited: the agents are reported as tested. The phenotype is still reported as a comment, because it changes empirical therapy for the next patient and drives infection control.
- Infection control: Contact precautions in an outbreak setting.

### RP-008 AmpC derepression during therapy / تحرر إنزيم AmpC أثناء العلاج
- Screen: An Enterobacter, Klebsiella aerogenes, Citrobacter freundii, Serratia, Morganella or Providencia isolate that is susceptible to a third generation cephalosporin
- Confirm: A repeat isolate taken during therapy showing new cephalosporin resistance
- On the report: A third generation cephalosporin susceptible result for these organisms carries a mandatory comment that resistance can emerge during therapy and that cefepime or a carbapenem should be considered for a serious infection.

### RP-009 Carbapenemase producing Enterobacterales / بكتيريا معوية منتجة للكاربابينيماز
- Screen: Any carbapenem non-susceptible result, ertapenem being the most sensitive trigger
- Confirm: Modified carbapenem inactivation method, or a molecular test naming the carbapenemase class
- On the report: The carbapenem is reported as tested. The report must name the carbapenemase class where it is known, because ceftazidime-avibactam is useless against a metallo-beta-lactamase and that decision cannot be made from the category alone.
- Infection control: Immediate infection control notification and contact precautions.

### RP-010 Carbapenem resistant Pseudomonas aeruginosa / زائفة زنجارية مقاومة للكاربابينيم
- Screen: Meropenem or imipenem non-susceptible
- Confirm: Confirm by MIC; carbapenem resistance in Pseudomonas is often porin loss rather than a carbapenemase
- On the report: Reported as tested with a comment distinguishing porin loss from carbapenemase, because the newer beta-lactam combinations work against the first and not always against the second.
- Infection control: Infection control notification.

### RP-011 Carbapenem resistant Acinetobacter baumannii / أسينيتوباكتر مقاوم للكاربابينيم
- Screen: Meropenem or imipenem non-susceptible
- Confirm: MIC confirmation
- On the report: Reported as tested. Colistin is released and must be tested by broth microdilution.
- Infection control: Contact precautions: this organism survives on surfaces for weeks.

### RP-012 Colistin resistance / مقاومة للكوليستين
- Screen: Colistin broth microdilution MIC above the intermediate breakpoint
- Confirm: Repeat broth microdilution; disk and gradient results are not acceptable as either a screen or a confirmation
- On the report: Reported resistant. A transferable mcr gene is a notifiable finding in many national programmes and the lab must decide whether it reports it.
- Infection control: Infection control notification.

### RP-013 Penicillin non-susceptible Streptococcus pneumoniae / مكورة رئوية غير حساسة للبنسلين
- Screen: Oxacillin disk screen of 19 mm or less
- Confirm: Penicillin MIC, interpreted against the meningitis breakpoint for a CSF isolate and the non-meningeal breakpoint otherwise
- On the report: The screen alone must never be reported as a penicillin result. The same MIC is susceptible for pneumonia and resistant for meningitis, so the specimen type decides the category.

### RP-014 Beta-lactamase positive Haemophilus influenzae / مستدمية نزلية منتجة للبيتالاكتاميز
- Screen: Nitrocefin test on the isolate
- Confirm: A positive nitrocefin test is the confirmation
- On the report: Ampicillin and amoxicillin are reported resistant whatever the zone shows. A beta-lactamase negative ampicillin resistant isolate is a separate phenotype and amoxicillin-clavulanate does not cover it either.

### RP-015 Low level fluoroquinolone resistance in Salmonella / مقاومة منخفضة المستوى للكينولون في السالمونيلا
- Screen: Pefloxacin disk screen, or a ciprofloxacin MIC
- Confirm: A ciprofloxacin MIC: the ciprofloxacin disk alone misses this phenotype
- On the report: A ciprofloxacin susceptible zone with a positive screen is reported as resistant. This phenotype caused documented treatment failures in enteric fever before the screen was introduced.

### RP-016 Inducible macrolide resistance in Mycobacterium abscessus / مقاومة مستحثة للماكروليد في المتفطرة الخراجية
- Screen: Clarithromycin MIC read at day 3 and again at day 14
- Confirm: A functional erm(41) gene, or the day 14 reversal of a susceptible result
- On the report: Only the day 14 result may be reported. A day 3 susceptible result reported as final leads to macrolide monotherapy that fails.

### RP-017 Rifampicin resistant and multidrug resistant tuberculosis / سل مقاوم للريفامبيسين ومتعدد المقاومة
- Screen: Rapid molecular test for rifampicin resistance on the primary specimen, with phenotypic confirmation
- Confirm: Phenotypic susceptibility testing of the first line agents, and second line testing where rifampicin resistance is found
- On the report: A rifampicin resistant result is released immediately and never held for the full phenotypic panel, because the treatment regimen changes the same day.
- Infection control: National tuberculosis programme notification.

### RP-018 Azole resistant Aspergillus fumigatus / رشاشيات دخناء مقاومة للأزول
- Screen: Itraconazole, voriconazole or posaconazole MIC, or an azole containing agar screen
- Confirm: Broth microdilution MIC and, where available, a cyp51A sequence
- On the report: An azole resistant Aspergillus fumigatus changes first line therapy from voriconazole to liposomal amphotericin B, so the result must be telephoned rather than filed.

### RP-019 Echinocandin resistance in Candida / مقاومة للإيكينوكاندين في الكانديدا
- Screen: Micafungin or anidulafungin MIC above the breakpoint
- Confirm: Repeat MIC on a fresh isolate and, where available, an FKS hot spot sequence
- On the report: Echinocandin resistance is uncommon enough that a resistant result must be confirmed before it is released, because it removes the first line agent for candidaemia.

### RP-020 Candidozyma auris / كانديدوزيما أوريس
- Screen: Any isolate identified as Candidozyma auris, or a yeast the identification system cannot name
- Confirm: Reference identification: several commercial systems misidentify this species
- On the report: Fluconazole is usually resistant, amphotericin B often reduced, and echinocandin resistance occurs. No result is assumed from the species name and every agent is tested.
- Infection control: Immediate infection control notification, contact precautions and environmental decontamination. This organism persists on surfaces and has closed units.

### RP-021 Terbinafine resistant Trichophyton indotineae / ترايكوفيتون إندوتينيا المقاوم للتيربينافين
- Screen: Terbinafine MIC by the dermatophyte broth method, prompted by treatment failure
- Confirm: Species identification by sequencing: the phenotype cannot be attributed without separating Trichophyton indotineae from the mentagrophytes complex
- On the report: A terbinafine resistant result must name the species. Without species identification the result cannot be acted on and must not be released as if it could.

## Therapeutic appropriateness, which is not a laboratory decision

These rows say whether an agent fits the site and the patient. They never say whether the laboratory may report it. The engine reads both and prints the laboratory answer with the therapeutic answer beside it.

| Agent | Site | Patient dimension | Verdict | Comment |
|---|---|---|---|---|
| AMB | any site | Renal impairment | specialist decision | Renal impairment: the lipid formulation should be used, and renal function monitored. |
| AMC | any site | Severe beta-lactam allergy | CONTRAINDICATED | Severe beta-lactam allergy documented: this agent is contraindicated for this patient regardless of the laboratory result. The non-beta-lactam options on this report should be read first. |
| AMC | any site | Non-severe beta-lactam allergy | specialist decision | Non-severe beta-lactam allergy documented. A penicillin may still be the best agent; the decision belongs to the treating team, and a cephalosporin with a different side chain is usually safe. |
| AMK | any site | Pregnant | avoid | Avoided in pregnancy unless the infection is life threatening. |
| AMK | any site | Renal impairment | dose adjustment | Dose and interval require adjustment in renal impairment, with therapeutic drug monitoring where it is available. |
| AMK | any site | Kidney failure on renal replacement therapy | dose adjustment | Dosing on renal replacement therapy requires a specialist regimen tied to the dialysis schedule. |
| AMK | csf_cns | Any patient with a central nervous system infection | CONTRAINDICATED | Does not reach the cerebrospinal fluid: not an option for a central nervous system infection whatever the in vitro result. |
| AMP | any site | Severe beta-lactam allergy | CONTRAINDICATED | Severe beta-lactam allergy documented: this agent is contraindicated for this patient regardless of the laboratory result. The non-beta-lactam options on this report should be read first. |
| AMP | any site | Non-severe beta-lactam allergy | specialist decision | Non-severe beta-lactam allergy documented. A penicillin may still be the best agent; the decision belongs to the treating team, and a cephalosporin with a different side chain is usually safe. |
| AMP | any site | Neonate | appropriate | Ampicillin is retained in neonatal empirical therapy precisely because Listeria is intrinsically cephalosporin resistant. |
| AMP | any site | Uncomplicated infection managed as an outpatient | appropriate | Appropriate for an uncomplicated infection managed as an outpatient. |
| AMX | any site | Severe beta-lactam allergy | CONTRAINDICATED | Severe beta-lactam allergy documented: this agent is contraindicated for this patient regardless of the laboratory result. The non-beta-lactam options on this report should be read first. |
| AMX | any site | Non-severe beta-lactam allergy | specialist decision | Non-severe beta-lactam allergy documented. A penicillin may still be the best agent; the decision belongs to the treating team, and a cephalosporin with a different side chain is usually safe. |
| AMX | any site | Sepsis or septic shock | avoid | Sepsis or septic shock: the opening therapy is parenteral. An oral agent may follow once the patient has stabilised. |
| ANF | csf_cns | Any patient with a central nervous system infection | CONTRAINDICATED | Does not reach the cerebrospinal fluid: not an option for a central nervous system infection whatever the in vitro result. |
| ANF | eye | Any patient with endophthalmitis | CONTRAINDICATED | Not an option for endophthalmitis: fluconazole or voriconazole reach the eye and the echinocandins do not. |
| ANF | urine | Any patient with candiduria | CONTRAINDICATED | Not an option for candiduria; fluconazole is. |
| ATM | any site | Severe beta-lactam allergy | appropriate | Aztreonam is usually tolerated in severe penicillin allergy, with the exception of a documented ceftazidime reaction, which shares its side chain. |
| AZM | any site | Sepsis or septic shock | avoid | Sepsis or septic shock: the opening therapy is parenteral. An oral agent may follow once the patient has stabilised. |
| CAS | csf_cns | Any patient with a central nervous system infection | CONTRAINDICATED | Does not reach the cerebrospinal fluid: not an option for a central nervous system infection whatever the in vitro result. |
| CAS | eye | Any patient with endophthalmitis | CONTRAINDICATED | Not an option for endophthalmitis: fluconazole or voriconazole reach the eye and the echinocandins do not. |
| CAS | urine | Any patient with candiduria | CONTRAINDICATED | Not an option for candiduria; fluconazole is. |
| CAZ | any site | Severe beta-lactam allergy | CONTRAINDICATED | Severe beta-lactam allergy documented: this agent is contraindicated for this patient regardless of the laboratory result. The non-beta-lactam options on this report should be read first. |
| CFM | any site | Severe beta-lactam allergy | CONTRAINDICATED | Severe beta-lactam allergy documented: this agent is contraindicated for this patient regardless of the laboratory result. The non-beta-lactam options on this report should be read first. |
| CFM | any site | Sepsis or septic shock | avoid | Sepsis or septic shock: the opening therapy is parenteral. An oral agent may follow once the patient has stabilised. |
| CHL | any site | Neonate | CONTRAINDICATED | Contraindicated in the neonate. |
| CHL | csf_cns | Any patient with a central nervous system infection | appropriate | Reaches the cerebrospinal fluid. The meningitis breakpoint applies where the standard publishes one. |
| CIP | any site | Pregnant | avoid | Avoided in pregnancy unless no alternative exists. |
| CIP | any site | Child | specialist decision | A paediatric fluoroquinolone decision belongs to the treating team. |
| CIP | lower_respiratory | Cystic fibrosis | appropriate | Cystic fibrosis: appropriate as oral antipseudomonal therapy, and resistance should be expected to rise with repeated courses. |
| CLI | csf_cns | Any patient with a central nervous system infection | CONTRAINDICATED | Does not reach the cerebrospinal fluid: not an option for a central nervous system infection whatever the in vitro result. |
| CLR | any site | Sepsis or septic shock | avoid | Sepsis or septic shock: the opening therapy is parenteral. An oral agent may follow once the patient has stabilised. |
| COL | any site | Renal impairment | dose adjustment | Dose and interval require adjustment in renal impairment, with therapeutic drug monitoring where it is available. |
| COL | any site | Uncomplicated infection managed as an outpatient | avoid | Uncomplicated infection: a narrow spectrum agent should be chosen in preference, and this result is released on request only. |
| CPT | any site | Severe beta-lactam allergy | CONTRAINDICATED | Severe beta-lactam allergy documented: this agent is contraindicated for this patient regardless of the laboratory result. The non-beta-lactam options on this report should be read first. |
| CRO | any site | Severe beta-lactam allergy | CONTRAINDICATED | Severe beta-lactam allergy documented: this agent is contraindicated for this patient regardless of the laboratory result. The non-beta-lactam options on this report should be read first. |
| CRO | any site | Neonate | CONTRAINDICATED | Contraindicated in the neonate, particularly with jaundice or calcium containing fluids. Cefotaxime is the substitute. |
| CRO | csf_cns | Any patient with a central nervous system infection | appropriate | Reaches the cerebrospinal fluid. The meningitis breakpoint applies where the standard publishes one. |
| CSL | any site | Severe beta-lactam allergy | CONTRAINDICATED | Severe beta-lactam allergy documented: this agent is contraindicated for this patient regardless of the laboratory result. The non-beta-lactam options on this report should be read first. |
| CTX | any site | Severe beta-lactam allergy | CONTRAINDICATED | Severe beta-lactam allergy documented: this agent is contraindicated for this patient regardless of the laboratory result. The non-beta-lactam options on this report should be read first. |
| CTX | csf_cns | Any patient with a central nervous system infection | appropriate | Reaches the cerebrospinal fluid. The meningitis breakpoint applies where the standard publishes one. |
| CXM | any site | Severe beta-lactam allergy | CONTRAINDICATED | Severe beta-lactam allergy documented: this agent is contraindicated for this patient regardless of the laboratory result. The non-beta-lactam options on this report should be read first. |
| CXM | any site | Sepsis or septic shock | avoid | Sepsis or septic shock: the opening therapy is parenteral. An oral agent may follow once the patient has stabilised. |
| CXM | csf_cns | Any patient with a central nervous system infection | CONTRAINDICATED | Does not reach the cerebrospinal fluid: not an option for a central nervous system infection whatever the in vitro result. |
| CZA | any site | Severe beta-lactam allergy | CONTRAINDICATED | Severe beta-lactam allergy documented: this agent is contraindicated for this patient regardless of the laboratory result. The non-beta-lactam options on this report should be read first. |
| CZA | any site | Uncomplicated infection managed as an outpatient | avoid | Uncomplicated infection: a narrow spectrum agent should be chosen in preference, and this result is released on request only. |
| CZO | any site | Severe beta-lactam allergy | CONTRAINDICATED | Severe beta-lactam allergy documented: this agent is contraindicated for this patient regardless of the laboratory result. The non-beta-lactam options on this report should be read first. |
| CZO | any site | Uncomplicated infection managed as an outpatient | appropriate | Appropriate for an uncomplicated infection managed as an outpatient. |
| CZO | csf_cns | Any patient with a central nervous system infection | CONTRAINDICATED | Does not reach the cerebrospinal fluid: not an option for a central nervous system infection whatever the in vitro result. |
| CZT | any site | Severe beta-lactam allergy | CONTRAINDICATED | Severe beta-lactam allergy documented: this agent is contraindicated for this patient regardless of the laboratory result. The non-beta-lactam options on this report should be read first. |
| CZT | any site | Uncomplicated infection managed as an outpatient | avoid | Uncomplicated infection: a narrow spectrum agent should be chosen in preference, and this result is released on request only. |
| DAP | any site | Uncomplicated infection managed as an outpatient | avoid | Uncomplicated infection: a narrow spectrum agent should be chosen in preference, and this result is released on request only. |
| DAP | lower_respiratory | Any patient with a respiratory source | CONTRAINDICATED | Daptomycin must not be used for pneumonia whatever the susceptibility result shows. |
| DOX | any site | Pregnant | CONTRAINDICATED | Contraindicated in pregnancy. |
| DOX | any site | Child | avoid | Avoided under eight years, except for a short course in rickettsial or tick-borne disease, where it is the agent of choice. |
| DOX | any site | Uncomplicated infection managed as an outpatient | appropriate | Appropriate for an uncomplicated infection managed as an outpatient. |
| DOX | csf_cns | Any patient with a central nervous system infection | CONTRAINDICATED | Does not reach the cerebrospinal fluid: not an option for a central nervous system infection whatever the in vitro result. |
| ETP | any site | Severe beta-lactam allergy | CONTRAINDICATED | Severe beta-lactam allergy documented: this agent is contraindicated for this patient regardless of the laboratory result. The non-beta-lactam options on this report should be read first. |
| FCY | csf_cns | Any patient with a central nervous system infection | appropriate | Reaches the cerebrospinal fluid. The meningitis breakpoint applies where the standard publishes one. |
| FEP | any site | Severe beta-lactam allergy | CONTRAINDICATED | Severe beta-lactam allergy documented: this agent is contraindicated for this patient regardless of the laboratory result. The non-beta-lactam options on this report should be read first. |
| FLU | any site | Pregnant | avoid | High dose or prolonged fluconazole is avoided in pregnancy. |
| FLU | csf_cns | Any patient with a central nervous system infection | appropriate | Reaches the cerebrospinal fluid. The meningitis breakpoint applies where the standard publishes one. |
| FOS | any site | Sepsis or septic shock | avoid | Sepsis or septic shock: the opening therapy is parenteral. An oral agent may follow once the patient has stabilised. |
| FOS | blood | Any patient with a bloodstream isolate of urinary origin | CONTRAINDICATED | Urinary agents are not an option once the organism is in the blood, even when the urinary isolate is the same organism. |
| FOS | urine | Any patient with an uncomplicated lower urinary tract infection | appropriate | For cystitis only. None of them is an option for pyelonephritis or for a bloodstream infection arising from the urinary tract. |
| GEN | any site | Pregnant | avoid | Avoided in pregnancy unless the infection is life threatening. |
| GEN | any site | Renal impairment | dose adjustment | Dose and interval require adjustment in renal impairment, with therapeutic drug monitoring where it is available. |
| GEN | any site | Kidney failure on renal replacement therapy | dose adjustment | Dosing on renal replacement therapy requires a specialist regimen tied to the dialysis schedule. |
| GEN | csf_cns | Any patient with a central nervous system infection | CONTRAINDICATED | Does not reach the cerebrospinal fluid: not an option for a central nervous system infection whatever the in vitro result. |
| IPM | any site | Severe beta-lactam allergy | CONTRAINDICATED | Severe beta-lactam allergy documented: this agent is contraindicated for this patient regardless of the laboratory result. The non-beta-lactam options on this report should be read first. |
| ISA | any site | Pregnant | CONTRAINDICATED | Contraindicated in pregnancy. |
| ITR | any site | Pregnant | CONTRAINDICATED | Contraindicated in pregnancy. |
| ITR | any site | Hepatic impairment | dose adjustment | Dose reduction and interaction review are required in hepatic impairment. |
| ITR | any site | Sepsis or septic shock | avoid | Sepsis or septic shock: the opening therapy is parenteral. An oral agent may follow once the patient has stabilised. |
| LNZ | any site | Uncomplicated infection managed as an outpatient | avoid | Uncomplicated infection: a narrow spectrum agent should be chosen in preference, and this result is released on request only. |
| LNZ | csf_cns | Any patient with a central nervous system infection | appropriate | Reaches the cerebrospinal fluid. The meningitis breakpoint applies where the standard publishes one. |
| LVX | any site | Pregnant | avoid | Avoided in pregnancy unless no alternative exists. |
| LVX | any site | Child | specialist decision | A paediatric fluoroquinolone decision belongs to the treating team. |
| MCF | csf_cns | Any patient with a central nervous system infection | CONTRAINDICATED | Does not reach the cerebrospinal fluid: not an option for a central nervous system infection whatever the in vitro result. |
| MCF | eye | Any patient with endophthalmitis | CONTRAINDICATED | Not an option for endophthalmitis: fluconazole or voriconazole reach the eye and the echinocandins do not. |
| MCF | urine | Any patient with candiduria | CONTRAINDICATED | Not an option for candiduria; fluconazole is. |
| MEM | any site | Severe beta-lactam allergy | CONTRAINDICATED | Severe beta-lactam allergy documented: this agent is contraindicated for this patient regardless of the laboratory result. The non-beta-lactam options on this report should be read first. |
| MEM | any site | Uncomplicated infection managed as an outpatient | avoid | Uncomplicated infection: a narrow spectrum agent should be chosen in preference, and this result is released on request only. |
| MEM | any site | Intensive care | appropriate | Intensive care: appropriate as empirical therapy, with de-escalation expected once this result is read. |
| MEM | csf_cns | Any patient with a central nervous system infection | appropriate | Reaches the cerebrospinal fluid. The meningitis breakpoint applies where the standard publishes one. |
| MFX | any site | Pregnant | avoid | Avoided in pregnancy unless no alternative exists. |
| MFX | urine | Any patient with a urinary isolate | CONTRAINDICATED | Moxifloxacin must never be chosen for a urinary infection, although the other fluoroquinolones can be. |
| MNO | any site | Pregnant | CONTRAINDICATED | Contraindicated in pregnancy. |
| NIT | any site | Sepsis or septic shock | avoid | Sepsis or septic shock: the opening therapy is parenteral. An oral agent may follow once the patient has stabilised. |
| NIT | any site | Uncomplicated infection managed as an outpatient | appropriate | Appropriate for an uncomplicated infection managed as an outpatient. |
| NIT | blood | Any patient with a bloodstream isolate of urinary origin | CONTRAINDICATED | Urinary agents are not an option once the organism is in the blood, even when the urinary isolate is the same organism. |
| NIT | urine | Third trimester 35 to 37 weeks | avoid | Avoided from 36 weeks and at delivery. It remains a good agent earlier in pregnancy. |
| NIT | urine | Renal impairment | CONTRAINDICATED | Ineffective in renal impairment: the agent cannot reach the urine in a therapeutic concentration. |
| NIT | urine | Glucose-6-phosphate dehydrogenase deficiency | CONTRAINDICATED | Contraindicated in G6PD deficiency. |
| NIT | urine | Any patient with an uncomplicated lower urinary tract infection | appropriate | For cystitis only. None of them is an option for pyelonephritis or for a bloodstream infection arising from the urinary tract. |
| NOR | any site | Pregnant | avoid | Avoided in pregnancy unless no alternative exists. |
| NOR | any site | Sepsis or septic shock | avoid | Sepsis or septic shock: the opening therapy is parenteral. An oral agent may follow once the patient has stabilised. |
| NOR | blood | Any patient with a bloodstream isolate of urinary origin | CONTRAINDICATED | Urinary agents are not an option once the organism is in the blood, even when the urinary isolate is the same organism. |
| NOR | urine | Any patient with an uncomplicated lower urinary tract infection | appropriate | For cystitis only. None of them is an option for pyelonephritis or for a bloodstream infection arising from the urinary tract. |
| OXA | any site | Severe beta-lactam allergy | CONTRAINDICATED | Severe beta-lactam allergy documented: this agent is contraindicated for this patient regardless of the laboratory result. The non-beta-lactam options on this report should be read first. |
| OXA | any site | Non-severe beta-lactam allergy | specialist decision | Non-severe beta-lactam allergy documented. A penicillin may still be the best agent; the decision belongs to the treating team, and a cephalosporin with a different side chain is usually safe. |
| PEN | any site | Severe beta-lactam allergy | CONTRAINDICATED | Severe beta-lactam allergy documented: this agent is contraindicated for this patient regardless of the laboratory result. The non-beta-lactam options on this report should be read first. |
| PEN | any site | Non-severe beta-lactam allergy | specialist decision | Non-severe beta-lactam allergy documented. A penicillin may still be the best agent; the decision belongs to the treating team, and a cephalosporin with a different side chain is usually safe. |
| PEN | any site | Uncomplicated infection managed as an outpatient | appropriate | Appropriate for an uncomplicated infection managed as an outpatient. |
| PMB | any site | Renal impairment | dose adjustment | Dose and interval require adjustment in renal impairment, with therapeutic drug monitoring where it is available. |
| POS | any site | Pregnant | CONTRAINDICATED | Contraindicated in pregnancy. |
| POS | any site | Hepatic impairment | dose adjustment | Dose reduction and interaction review are required in hepatic impairment. |
| RIF | any site | Hepatic impairment | specialist decision | Hepatic impairment: rifampicin needs a specialist decision and monitoring. |
| RIF | any site | Antibiotic therapy at or before collection | specialist decision | Prior antimicrobial therapy: rifampicin should be started only with a second active agent and after the isolate has been confirmed. |
| RIF | csf_cns | Any patient with a central nervous system infection | appropriate | Reaches the cerebrospinal fluid. The meningitis breakpoint applies where the standard publishes one. |
| RIF | device | Prosthetic joint or orthopaedic implant | appropriate | Appropriate for a prosthetic or device infection, and only ever beside a second active agent. |
| SAM | any site | Severe beta-lactam allergy | CONTRAINDICATED | Severe beta-lactam allergy documented: this agent is contraindicated for this patient regardless of the laboratory result. The non-beta-lactam options on this report should be read first. |
| SAM | any site | Non-severe beta-lactam allergy | specialist decision | Non-severe beta-lactam allergy documented. A penicillin may still be the best agent; the decision belongs to the treating team, and a cephalosporin with a different side chain is usually safe. |
| SXT | any site | Sulfonamide allergy | CONTRAINDICATED | Sulfonamide allergy documented. |
| SXT | any site | Third trimester 35 to 37 weeks | avoid | Avoided at term and in the first trimester. |
| SXT | any site | Neonate | CONTRAINDICATED | Contraindicated under two months of age. |
| SXT | any site | Glucose-6-phosphate dehydrogenase deficiency | avoid | Avoided in G6PD deficiency. |
| SXT | any site | Uncomplicated infection managed as an outpatient | appropriate | Appropriate for an uncomplicated infection managed as an outpatient. |
| SXT | any site | Advanced HIV disease | appropriate | Advanced HIV disease: appropriate, and the prophylactic indication is separate from this isolate. |
| TCY | any site | Pregnant | CONTRAINDICATED | Contraindicated in pregnancy. |
| TCY | any site | Child | avoid | Avoided under eight years, except for a short course in rickettsial or tick-borne disease, where it is the agent of choice. |
| TGC | any site | Pregnant | CONTRAINDICATED | Contraindicated in pregnancy. |
| TGC | any site | Uncomplicated infection managed as an outpatient | avoid | Uncomplicated infection: a narrow spectrum agent should be chosen in preference, and this result is released on request only. |
| TGC | blood | Any patient with a bloodstream isolate | avoid | Not an option for bacteraemia. |
| TGC | urine | Any patient with a urinary isolate | avoid | Not an option for urinary infection. |
| TMP | any site | Sepsis or septic shock | avoid | Sepsis or septic shock: the opening therapy is parenteral. An oral agent may follow once the patient has stabilised. |
| TMP | blood | Any patient with a bloodstream isolate of urinary origin | CONTRAINDICATED | Urinary agents are not an option once the organism is in the blood, even when the urinary isolate is the same organism. |
| TMP | urine | Neonate | CONTRAINDICATED | Contraindicated under two months of age. |
| TMP | urine | Any patient with an uncomplicated lower urinary tract infection | appropriate | For cystitis only. None of them is an option for pyelonephritis or for a bloodstream infection arising from the urinary tract. |
| TOB | any site | Renal impairment | dose adjustment | Dose and interval require adjustment in renal impairment, with therapeutic drug monitoring where it is available. |
| TOB | any site | Kidney failure on renal replacement therapy | dose adjustment | Dosing on renal replacement therapy requires a specialist regimen tied to the dialysis schedule. |
| TOB | csf_cns | Any patient with a central nervous system infection | CONTRAINDICATED | Does not reach the cerebrospinal fluid: not an option for a central nervous system infection whatever the in vitro result. |
| TOB | lower_respiratory | Cystic fibrosis | appropriate | Cystic fibrosis: the inhaled route changes the concentration at the site, and a parenteral breakpoint does not describe it. |
| TZP | any site | Severe beta-lactam allergy | CONTRAINDICATED | Severe beta-lactam allergy documented: this agent is contraindicated for this patient regardless of the laboratory result. The non-beta-lactam options on this report should be read first. |
| TZP | any site | Non-severe beta-lactam allergy | specialist decision | Non-severe beta-lactam allergy documented. A penicillin may still be the best agent; the decision belongs to the treating team, and a cephalosporin with a different side chain is usually safe. |
| TZP | any site | Uncomplicated infection managed as an outpatient | avoid | Uncomplicated infection: a narrow spectrum agent should be chosen in preference, and this result is released on request only. |
| TZP | csf_cns | Any patient with a central nervous system infection | avoid | Meropenem is the carbapenem of record for a central nervous system infection. |
| VAN | any site | Renal impairment | dose adjustment | Dose and interval require adjustment in renal impairment, with therapeutic drug monitoring where it is available. |
| VAN | any site | Kidney failure on renal replacement therapy | dose adjustment | Dosing on renal replacement therapy requires a specialist regimen tied to the dialysis schedule. |
| VAN | any site | Neutropenia | appropriate | Neutropenia: appropriate as part of empirical cover, to be stopped when a resistant Gram positive organism has been excluded. |
| VAN | csf_cns | Any patient with a central nervous system infection | appropriate | Reaches the cerebrospinal fluid. The meningitis breakpoint applies where the standard publishes one. |
| VOR | any site | Pregnant | CONTRAINDICATED | Contraindicated in pregnancy. |
| VOR | any site | Hepatic impairment | dose adjustment | Dose reduction and interaction review are required in hepatic impairment. |
| VOR | csf_cns | Any patient with a central nervous system infection | appropriate | Reaches the cerebrospinal fluid. The meningitis breakpoint applies where the standard publishes one. |
