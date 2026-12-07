"""Second, independent check:  python validation/independent_check.py

Rebuilds the expected values straight from the source files WITHOUT harmonize.py or mapping.csv, then compares them
with every patient in the final table. An error in the mapping or the main script shows up here as a mismatch.
Written by the AI assistant, like the main script, so a shared misunderstanding of a trial would not be caught.
"""
import csv, re
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
DRUG = {"GSE92415": ("golimumab", "RxNorm:819300"), "GSE206285": ("ustekinumab", "RxNorm:847083"), "GSE23597": ("infliximab", "RxNorm:191831")}
TISSUE = {"GSE92415": ("colonic mucosa", "UBERON:0000317"), "GSE206285": ("colon", "UBERON:0001155"), "GSE23597": ("colonic mucosa", "UBERON:0000317")}
AGE_UNCERTAIN = {"7460-00004", "7460-00006"}


def expected(cohort, s):
    text = s["treatment"].lower(); placebo = "placebo" in text
    mg, kg = re.search(r"(\d+) mg(?!/)", text), re.search(r"(\d+) ?mg/kg", text)
    number = lambda x: str(int(float(x))) if x else ""
    return {"arm": "placebo" if placebo else "active", "drug": "placebo" if placebo else DRUG[cohort][0], "drug_code": "" if placebo else DRUG[cohort][1],
            "dose_mg": mg.group(1) if mg else "", "dose_mg_per_kg": kg.group(1) if kg else "",
            "dose_regimen": "weight_tiered" if mg and kg else "fixed" if mg else "weight_based" if kg else "",
            "diagnosis": "ulcerative colitis", "diagnosis_code": "MONDO:0005101", "tissue": TISSUE[cohort][0], "tissue_code": TISSUE[cohort][1],
            "visit": "baseline" if re.fullmatch(r"(week |w|week i-)0", s["visit"].lower()) else "?",
            "age_years": "" if s["subject"] in AGE_UNCERTAIN else number(s.get("age", "")), "baseline_mayo": number(s.get("mayo", "")),
            "sex": {"M": "male", "F": "female"}.get(s["sex_inferred"], ""), "source_sample_ids": s["source_sample_ids"]}


def run():
    table = {(r["cohort"], r["source_patient_id"]): r for r in csv.DictReader(open(ROOT / "output" / "harmonized_baseline.csv", encoding="utf-8"))}
    patients = values = 0; wrong = []
    for cohort in DRUG:
        for s in csv.DictReader(open(ROOT / "source" / f"{cohort}_baseline_source.csv", encoding="utf-8")):
            row = table.pop((cohort, s["subject"])); patients += 1
            for column, value in expected(cohort, s).items():
                values += 1
                if row[column] != value: wrong.append((cohort, s["subject"], column, row[column], value))
    wrong += [("extra patient", k) for k in table]
    return patients, values, wrong


if __name__ == "__main__":
    patients, values, wrong = run()
    print(f"{patients} patients, {values} values compared, {len(wrong)} mismatches"); [print(w) for w in wrong]
