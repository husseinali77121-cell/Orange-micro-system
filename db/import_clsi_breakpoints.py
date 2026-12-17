#!/usr/bin/env python3
"""Import the CLSI breakpoints into data/breakpoint.csv.

Source: the CLSI Breakpoint Implementation Toolkit, Part B, which CLSI publishes
free and without a login at

    https://clsi.org/resources/breakpoint-implementation-toolkit/

Part B lists every disk diffusion and MIC breakpoint in CLSI M100 36th edition
and M45 3rd edition, with the FDA values beside them where the two differ. That
is the source of every number in data/breakpoint.csv. The M100 book itself is
still needed for method, QC ranges and the commentary, but not for the
breakpoints.

By default this script reads the parsed extracts in data/source/, which carry two
things the raw workbook leaves joined together: the parsed bounds of the
intermediate range, and whether that range is CLSI's susceptible-dose-dependent
category rather than intermediate. That difference changes a dose, so it is not
inferred here. Pass --file to parse the raw .xlsb workbook instead; the row
counts are identical (758 MIC and 410 disk diffusion).

Nothing here is invented. A drug or an organism group that this system's
vocabulary cannot resolve is not guessed at: it is counted, listed in the report
and left out, so the gap is visible instead of silently filled. Nothing here is
approved either: the rows load unsigned, and db/approve_breakpoints.py is the
single command that signs them.

Usage:
    python3 db/import_clsi_breakpoints.py                      # data/source/ extracts
    python3 db/import_clsi_breakpoints.py --file part_b.xlsb   # raw workbook

Reading the raw workbook requires: pip install pyxlsb
"""

from __future__ import annotations

import argparse
import csv
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")

PART_B_URL = ("https://clsi.org/media/kpsdjssj/"
              "bit-part-b-31626-_clsi_vs_fda_breakpoints.xlsb")
SOURCE_VERSION = "26 February 2026"
EDITION = "M100-Ed36"
# The importer never signs a row. Loading a breakpoint and approving it are two
# separate acts, and the second belongs to the scientific officer:
# db/approve_breakpoints.py is the one command that does it.

# ---------------------------------------------------------------------------
# Drug names. The toolkit spells some drugs more than one way and carries the
# site or the formulation inside the drug name. The qualifier is kept verbatim.
# ---------------------------------------------------------------------------
DRUG_SITE = {
    "meningitis": ("group", "csf_cns", "meningitis breakpoint"),
    "nonmeningitis": ("all", "*", "non-meningitis breakpoint"),
    "uncomplicated utis": ("group", "urine", "uncomplicated urinary tract infection"),
    "infections other than uncomplicated utis": ("all", "*", "other than uncomplicated urinary tract infection"),
}

DRUG_CODE = {
    "amikacin": "AMK", "amoxicillin": "AMX", "amoxicillin-clavulanate": "AMC",
    "ampicillin": "AMP", "ampicillin-sulbactam": "SAM", "azithromycin": "AZM",
    "aztreonam": "ATM", "aztreonam-avibactam": "ATA", "cefaclor": "CEC",
    "cefamandole": "MAN", "cefazolin": "CZO", "cefdinir": "CDR",
    "cefditoren pivoxil": "CDN", "cefepime": "FEP",
    "cefepime-enmetazobactam": "FPE", "cefetamet": "CAT", "cefiderocol": "FDC",
    "cefixime": "CFM", "cefmetazole": "CMZ", "cefonicid": "CID",
    "cefoperazone": "CFP", "cefotaxime": "CTX", "cefotetan": "CTT",
    "cefoxitin": "FOX", "cefpodoxime": "CPD", "cefprozil": "CPR",
    "ceftaroline": "CPT", "ceftazidime": "CAZ", "ceftazidime-avibactam": "CZA",
    "ceftibuten": "CTB", "ceftizoxime": "ZOX", "ceftobiprole": "BPR",
    "ceftolozane-tazobactam": "CZT", "ceftriaxone": "CRO", "cefuroxime": "CXM",
    "chloramphenicol": "CHL", "cinoxacin": "CIN", "ciprofloxacin": "CIP",
    "clarithromycin": "CLR", "clindamycin": "CLI", "colistin": "COL",
    "dalbavancin": "DAL", "daptomycin": "DAP", "delafloxacin": "DLX",
    "dirithromycin": "DTH", "doripenem": "DOR", "doxycycline": "DOX",
    "enoxacin": "ENX", "eravacycline": "ERV", "ertapenem": "ETP",
    "erythromycin": "ERY", "fleroxacin": "FLE", "fosfomycin": "FOS",
    "gatifloxacin": "GAT", "gemifloxacin": "GEM", "gentamicin": "GEN",
    "gepotidacin": "GPT", "grepafloxacin": "GRX", "imipenem": "IPM",
    "imipenem-relebactam": "IMR", "kanamycin": "KAN", "lefamulin": "LFM",
    "levofloxacin": "LVX", "linezolid": "LNZ", "lomefloxacin": "LOM",
    "loracarbef": "LOR", "mecillinam": "MEC", "meropenem": "MEM",
    "meropenem-vaborbactam": "MEV", "metronidazole": "MTZ",
    "minocycline": "MNO", "moxalactam": "MOX", "moxifloxacin": "MFX",
    "mupirocin high level": "MUP", "nalidixic acid": "NAL",
    "netilmicin": "NET", "nitrofurantoin": "NIT", "norfloxacin": "NOR",
    "ofloxacin": "OFX", "omadacycline": "OMC", "oritavancin": "ORI",
    "oxacillin": "OXA", "pefloxacin": "PEF", "penicillin": "PEN",
    "penicillin g": "PEN", "penicillin v": "PNV", "piperacillin": "PIP",
    "piperacillin-tazobactam": "TZP", "plazomicin": "PLZ",
    "polymyxin b": "PMB", "quinupristin-dalfopristin": "QDA",
    "rifampin": "RIF", "sparfloxacin": "SPX", "spectinomycin": "SPT",
    "streptomycin": "STR", "sulbactam etzadroxil and probenecid": "SEP",
    "sulbactam-durlobactam": "SUD", "sulfamethoxazole": "SMX",
    "sulfisoxazole": "SLF", "sulfonamides": "SUL", "tedizolid": "TZD",
    "teicoplanin": "TEC", "telavancin": "TLV", "tetracycline": "TCY",
    "ticarcillin-clavulanate": "TCC", "tigecycline": "TGC",
    "tobramycin": "TOB", "trimethoprim": "TMP",
    "trimethoprim-sulfamethoxazole": "SXT", "trovafloxacin": "TVA",
    "vancomycin": "VAN",
}

# ---------------------------------------------------------------------------
# Organism groups. The toolkit names reporting groups and subsets of them in
# prose. Each one resolves to organisms in organism_master, or to an AST group
# where the breakpoint really does apply to the whole group.
# ---------------------------------------------------------------------------
O = lambda *n: [f"ORG-{i:03d}" for i in n]

ORGANISM_MAP = {
 "Abiotrophia species and Granulicatella species (formerly known as Nutritionally Deficient or Nutritionally Variant Streptococci)": (O(17), ""),
 "Acinetobacter species": (O(52), ""),
 "Acinetobacter species: Acinetobacter baumannii complex only": (O(52), "Acinetobacter baumannii complex only"),
 "Acinetobacter species: Acinetobacter calcoaceticus-baumannii complex only": (O(52), "Acinetobacter calcoaceticus-baumannii complex only"),
 "Aerococcus species": (O(18), ""),
 "Aeromonas species (includes members of Aeromonas caviae complex, Aeromonas hydrophila complex, and Aeromonas veronii complex)": (O(78), ""),
 "Anaerobes": ("AG-16", "all anaerobes"),
 "Bacillus anthracis": (O(24), ""),
 "Bacillus species (not Bacillus anthracis)": (O(26), "not Bacillus anthracis"),
 "Bacteroides fragilis": (O(79), ""),
 "Beta-hemolytic Streptococcus": ("AG-13", ""),
 "Beta-hemolytic Streptococcus: Streptococcus agalactiae, Streptococcus dysgalactiae, Streptococcus pyogenes": (O(9, 13, 8), ""),
 "Beta-hemolytic Streptococcus: Streptococcus pyogenes": (O(8), ""),
 "Beta-hemolytic Streptococcus: Streptococcus pyogenes and S. agalactiae": (O(8, 9), ""),
 "Brucella species": (O(69), ""),
 "Burkholderia mallei and B. pseudomallei": (O(55), "the Burkholderia mallei breakpoint is not carried: that organism is not in this system's vocabulary"),
 "Burkholderia pseudomallei": (O(55), ""),
 "Campylobacter jejuni/coli": (O(72, 73), ""),
 "Corynebacterium species (including C. diphtheriae)": (O(21, 20, 22), ""),
 "Enterobacterales": ("AG-01", ""),
 "Enterobacterales except Salmonella species": ("AG-01", "not Salmonella; the Salmonella and Shigella group carries its own rows"),
 "Enterobacterales: Citrobacter freundii, Enterobacter cloacae, Escherichia coli, Klebsiella aerogenes, Klebsiella oxytoca, Klebsiella pneumoniae only": (O(39, 38, 33, 37, 36, 35), ""),
 "Enterobacterales: Citrobacter freundii, Enterobacter cloacae, Escherichia coli, Klebsiella oxytoca, Klebsiella pneumoniae only": (O(39, 38, 33, 36, 35), ""),
 "Enterobacterales: Escherichia coli only": (O(33), ""),
 "Enterobacterales: Escherichia coli, Klebsiella pneumoniae, Enterobacter cloacae only": (O(33, 35, 38), ""),
 "Enterobacterales: Escherichia coli, Klebsiella pneumoniae, Proteus mirabilis only": (O(33, 35, 42), ""),
 "Enterobacterales: Klebsiella pneumoniae and Enterobacter cloacae only": (O(35, 38), ""),
 "Enterobacterales: Klebsiella pneumoniae only": (O(35), ""),
 "Enterobacterales: Salmonella enterica ser. Typhi only": (O(46), ""),
 "Enterobacterales: Salmonella species only": (O(46, 47), ""),
 "Enterobacterales: Salmonella typhi only": (O(46), ""),
 "Enterobacterales: Shigella species only": (O(48), ""),
 "Enterococcus faecalis": (O(15), ""),
 "Enterococcus faecalis and Enterococcus faecium": (O(15, 16), ""),
 "Enterococcus species": ("AG-09", ""),
 "Enterococcus species other than E. faecium or E. faecalis": ("AG-09", "enterococci other than Enterococcus faecalis and Enterococcus faecium"),
 "Enterococcus species: E. faecalis only": (O(15), ""),
 "Enterococcus species: E. faecium only": (O(16), ""),
 "Enterococcus species: Enterococcus faecalis only": (O(15), ""),
 "Enterococcus species: Enterococcus faecalis urinary isolates only": (O(15), "urinary isolates only"),
 "Enterococcus species: Enterococcus faecium VRE only": (O(16), "vancomycin resistant Enterococcus faecium only"),
 "Enterococcus species: Vancomycin resistant Enterococcus faecium only": (O(16), "vancomycin resistant Enterococcus faecium only"),
 "Enterococcus species: Vancomycin susceptible Enterococcus faecalis only": (O(15), "vancomycin susceptible Enterococcus faecalis only"),
 "Erysipelothrix rhusiopathiae": (O(32), ""),
 "Francisella tularensis": (O(70), ""),
 "HACEK Group: Aggregatibacter species": (O(65), ""),
 "HACEK Group: Aggregatibacter species only": (O(65), ""),
 "HACEK Group: Aggregatibacter species, Cardiobacterium species, Eikenella corrodens, and Kingella species": (O(65, 64), "Cardiobacterium and Eikenella are not separately in this system's vocabulary"),
 "HACEK Group: Cardiobacterium species, Eikenella corrodens, and Kingella species": (O(64), "Cardiobacterium and Eikenella are not separately in this system's vocabulary"),
 "Haemophilus influenzae": (O(57), ""),
 "Haemophilus influenzae and H. parainfluenzae": (O(57, 58), ""),
 "Haemophilus influenzae and Haemophilus parainfluenzae": (O(57, 58), ""),
 "Helicobacter pylori": (O(74), ""),
 "Lactobacillus species": (O(27), ""),
 "Listeria monocytogenes": (O(19), ""),
 "Micrococcus species": (O(7), ""),
 "Moraxella catarrhalis": (O(63), ""),
 "Neisseria gonorrhoeae": (O(60), ""),
 "Neisseria meningitidis": (O(61), ""),
 "Other Non-Enterobacterales": ("AG-07", ""),
 "Pasteurella species": (O(66), ""),
 "Pseudomonas aeruginosa": (O(51), ""),
 "Staphylcoccus haemolyticus": (O(3), ""),
 "Staphyloccoccus species: S. epidermidis, S. pseudintermedius, S. coagulans, S. schleiferi only": (O(2), "Staphylococcus epidermidis; the veterinary species in this group are not in this system's vocabulary"),
 "Staphyloccous aureus (MSSA only)": (O(1), "methicillin susceptible Staphylococcus aureus only"),
 "Staphylococcus aureus": (O(1), ""),
 "Staphylococcus aureus (MSSA only)": (O(1), "methicillin susceptible Staphylococcus aureus only"),
 "Staphylococcus haemolyticus": (O(3), ""),
 "Staphylococcus lugdunensis": (O(5), ""),
 "Staphylococcus saprophyticus": (O(4), ""),
 "Staphylococcus species": ("AG-08", ""),
 "Staphylococcus species except S. aureus, S. lugdunensis, S. pseudintermedius, S. coagulans, and S. schleiferi": (O(6), "coagulase negative staphylococci other than Staphylococcus lugdunensis"),
 "Staphylococcus species except Staphylococcus aureus and S. lugdunensis": (O(6), "coagulase negative staphylococci other than Staphylococcus lugdunensis"),
 "Staphylococcus species other than Staphylococcus aureus (SOSA)": (O(6), "staphylococci other than Staphylococcus aureus"),
 "Staphylococcus species: Staphylococcus aureus and Staphylococcus lugdunensis": (O(1, 5), ""),
 "Staphylococcus species: Staphylococcus aureus complex and Staphylococcus lugdunensis": (O(1, 5), ""),
 "Staphylococcus species: Staphylococcus aureus complex and Staphylococcus lugdunensis only": (O(1, 5), ""),
 "Staphylococcus species: Staphylococcus aureus only": (O(1), ""),
 "Stenotrophomonas maltophilia": (O(53), ""),
 "Streptococcus agalactiae": (O(9), ""),
 "Streptococcus anginosus Group": (O(12), ""),
 "Streptococcus pneumoniae": (O(10), ""),
 "Streptococcus pyogenes": (O(8), ""),
 "Streptococcus species other than S. pneumoniae": ("AG-14", "streptococci other than Streptococcus pneumoniae"),
 "Streptococcus viridans Group": (O(11), ""),
 "Streptococcus viridans group": (O(11), ""),
 "Streptococcus viridans group: S. anginosus group": (O(12), ""),
 "Vibrio species (including V. cholerae)": (O(75, 76, 77), ""),
 "Yersinia pestis": (O(50), ""),
}

# Organism groups the toolkit names that this system's vocabulary does not hold.
# They are listed rather than mapped to something close.
UNMAPPED_ORGANISMS_EXPECTED = {
    "Gemella species", "Lactococcus species", "Leuconostoc species",
    "Pediococcus species", "Rothia mucilaginosa",
}

ORGANISM_SITE = {"urinary isolates only": ("group", "urine")}


def norm_drug(raw: str):
    """Return (agent_code, site_scope_type, site_scope_value, note) or None."""
    name = " ".join(str(raw).split())
    note = ""
    site = ("all", "*")
    # a parenthesised or dashed qualifier
    m = re.match(r"^(.*?)\s*\((.+)\)\s*$", name)
    if m:
        name, qual = m.group(1), m.group(2).strip().lower()
        if qual in DRUG_SITE:
            st, sv, note = DRUG_SITE[qual]
            site = (st, sv)
        else:
            note = qual
    elif " - " in name:
        name, qual = [p.strip() for p in name.split(" - ", 1)]
        q = qual.lower()
        if q in DRUG_SITE:
            st, sv, note = DRUG_SITE[q]
            site = (st, sv)
        else:
            note = qual
    key = name.strip().lower()
    if key not in DRUG_CODE:
        # 'Mupirocin High level' keeps its qualifier inside the name
        if key.endswith(" high level"):
            base = key[: -len(" high level")]
            if base in DRUG_CODE:
                return DRUG_CODE[base], site[0], site[1], (note + "; high level" if note else "high level")
        return None
    return DRUG_CODE[key], site[0], site[1], note


def clean(value) -> str:
    """Normalise a printed value. A zone diameter is whole millimetres and an MIC is
    printed the way the standard prints it, so 20.0 becomes 20 and 0.25 stays 0.25."""
    if value is None:
        return ""
    if isinstance(value, float) and value == int(value):
        return str(int(value))
    text = " ".join(str(value).split())
    if text in ("-", "–", "", "None"):
        return ""
    try:
        number = float(text)
    except ValueError:
        return text
    return str(int(number)) if number == int(number) else text


def read_source_rows(args):
    """Return (rows, where) where each row is a dict with the columns below."""
    if args.file:
        try:
            from pyxlsb import open_workbook
        except ImportError:
            print("pyxlsb is needed to read the raw workbook: pip install pyxlsb")
            sys.exit(1)
        wb = open_workbook(args.file)
        out = []
        for sheet, method in (("MIC BP Table", "MIC"), ("DD BP Table", "DD")):
            with wb.get_sheet(sheet) as sh:
                raw = [[c.v for c in r] for r in sh.rows()]
            for r in raw[1:]:
                r = (list(r) + [None] * 10)[:10]
                if not r[0] or not r[1]:
                    continue
                out.append({
                    "method": method, "drug": r[0], "organism": r[1],
                    "s": r[2], "i_raw": r[3], "i_low": "", "i_high": "",
                    "i_is_sdd": "", "r": r[4], "fda_match": r[8], "comment": r[9],
                })
        return out, f"the raw workbook {os.path.basename(args.file)}"

    out = []
    for name, method in (("clsi_m100_ed36_mic.csv", "MIC"),
                         ("clsi_m100_ed36_dd.csv", "DD")):
        path = os.path.join(DATA, "source", name)
        if not os.path.exists(path):
            print(f"not found: {path}\nPass --file to parse the raw workbook instead.")
            sys.exit(1)
        with open(path, newline="", encoding="utf-8-sig") as fh:
            for row in csv.DictReader(fh):
                row["method"] = method
                out.append(row)
    return out, "the parsed extracts in data/source/"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default="")
    args = ap.parse_args()

    agents = {r["agent_code"]: r["agent_id"] for r in csv.DictReader(
        open(os.path.join(DATA, "antimicrobial_master.csv"), newline="", encoding="utf-8"))}
    member_group = {r["organism_id"]: r["group_id"] for r in csv.DictReader(
        open(os.path.join(DATA, "ast_group_member.csv"), newline="", encoding="utf-8"))}

    source_rows, where = read_source_rows(args)
    print(f"reading {len(source_rows)} published breakpoints from {where}")

    out, skipped_drug, skipped_org = [], {}, {}
    for raw in source_rows:
        drug, organism = raw["drug"], raw["organism"]
        if not drug or not organism:
            continue
        drug_hit = norm_drug(drug)
        name = " ".join(str(drug).split())
        if drug_hit is None:
            skipped_drug[name] = skipped_drug.get(name, 0) + 1
            continue
        code, site_type, site_value, drug_note = drug_hit
        org_key = " ".join(str(organism).split())
        if org_key not in ORGANISM_MAP:
            skipped_org[org_key] = skipped_org.get(org_key, 0) + 1
            continue
        target, org_note = ORGANISM_MAP[org_key]
        targets = [(target, "")] if isinstance(target, str) else \
                  [(member_group[o], o) for o in target]
        if org_note in ORGANISM_SITE:
            site_type, site_value = ORGANISM_SITE[org_note]

        method = "broth_microdilution" if raw["method"] == "MIC" else "disk_diffusion"
        table = "MIC BP Table" if raw["method"] == "MIC" else "DD BP Table"
        s_val, i_val, r_val = clean(raw["s"]), clean(raw["i_raw"]), clean(raw["r"])
        if not s_val and not r_val:
            continue
        is_sdd = str(raw.get("i_is_sdd", "")).strip().lower() == "true"
        note = "; ".join(x for x in (drug_note, org_note) if x)
        fda_match = {"yes": "yes", "no": "no"}.get(
            str(raw.get("fda_match") or "").strip().lower(), "unknown")
        for group_id, organism_id in targets:
            out.append({
                "group_id": group_id,
                "organism_id": organism_id,
                "agent_id": agents[code],
                "site_scope_type": site_type,
                "site_scope_value": site_value,
                "method": method,
                "mic_s_max": s_val if method == "broth_microdilution" else "",
                "mic_r_min": r_val if method == "broth_microdilution" else "",
                "zone_s_min": s_val if method == "disk_diffusion" else "",
                "zone_r_max": r_val if method == "disk_diffusion" else "",
                "has_i_category": 1 if i_val else 0,
                "i_range": i_val,
                "i_low": clean(raw.get("i_low")),
                "i_high": clean(raw.get("i_high")),
                "i_meaning": ("" if not i_val else
                              "susceptible_dose_dependent" if is_sdd else
                              "intermediate" if args.file == "" else
                              "intermediate_or_sdd_not_distinguished_in_source"),
                "applies_to_note": note,
                "fda_match": fda_match,
                "fda_comment": clean(raw.get("comment")),
                "table_ref": (f"CLSI {EDITION} via Breakpoint Implementation Toolkit "
                              f"Part B, {SOURCE_VERSION} version, {table}"),
                "source_ref": "CLSI-M100",
                "rule_version": "1.0",
                "review_date": "",
                "reviewed_by": "",
                "needs_decision": 0,
            })

    # de-duplicate: the toolkit lists a pair once per reporting group and the
    # subsets overlap, so the same organism and agent can arrive twice.
    seen, rows_final = {}, []
    duplicates = 0
    for row in out:
        key = (row["group_id"], row["organism_id"], row["agent_id"],
               row["site_scope_type"], row["site_scope_value"], row["method"],
               row["applies_to_note"])
        if key in seen:
            duplicates += 1
            continue
        seen[key] = True
        rows_final.append(row)

    fields = ["breakpoint_id", "group_id", "organism_id", "agent_id", "site_scope_type",
              "site_scope_value", "method", "mic_s_max", "mic_r_min", "zone_s_min",
              "zone_r_max", "has_i_category", "i_range", "i_low", "i_high", "i_meaning",
              "applies_to_note", "fda_match", "fda_comment", "table_ref", "source_ref",
              "rule_version", "review_date", "reviewed_by", "needs_decision"]
    with open(os.path.join(DATA, "breakpoint.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for i, row in enumerate(rows_final, 1):
            row["breakpoint_id"] = f"BP-{i:04d}"
            w.writerow(row)

    sdd = sum(1 for r in rows_final if r["i_meaning"] == "susceptible_dose_dependent")
    print(f"breakpoint rows written: {len(rows_final)} ({duplicates} duplicates collapsed)")
    print(f"  of which susceptible-dose-dependent, not intermediate: {sdd}")
    print("  nothing is signed: run db/approve_breakpoints.py to approve them")
    if skipped_drug:
        print(f"\ndrugs with no agent in this system ({len(skipped_drug)}):")
        for name, n in sorted(skipped_drug.items(), key=lambda kv: -kv[1]):
            print(f"  {name} ({n} rows)")
    if skipped_org:
        print(f"\norganism groups with no organism in this system ({len(skipped_org)}):")
        for name, n in sorted(skipped_org.items(), key=lambda kv: -kv[1]):
            flag = "" if name in UNMAPPED_ORGANISMS_EXPECTED else "  <-- UNEXPECTED, map it"
            print(f"  {name} ({n} rows){flag}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
