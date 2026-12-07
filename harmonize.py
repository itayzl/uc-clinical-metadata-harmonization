"""Rebuild every output from source/ and mapping.csv:  python harmonize.py

All decisions live in mapping.csv. This script only applies them, and stops on any value it has no rule for.
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent
TRIALS = {"GSE92415": ("PURSUIT-SC", "NCT00487539"), "GSE206285": ("UNIFI", "NCT02407236"), "GSE23597": ("ACT 1", "NCT00036439")}
EXPECTED_ROWS = {"GSE92415": 87, "GSE206285": 550, "GSE23597": 43}        # patients after quality control
TARGETS = ["diagnosis", "tissue", "visit", "arm", "drug", "dose_regimen", "dose_mg", "dose_mg_per_kg", "age_years", "baseline_mayo", "sex"]
CODED = ["diagnosis", "tissue", "drug"]                                    # columns that carry a standard code
NUMERIC = {"dose_mg": (1, 1000), "dose_mg_per_kg": (1, 20), "age_years": (18, 100), "baseline_mayo": (0, 12)}
ALLOWED = {"diagnosis": {"ulcerative colitis"}, "tissue": {"colon", "colonic mucosa"}, "visit": {"baseline"}, "arm": {"active", "placebo"},
           "drug": {"golimumab", "ustekinumab", "infliximab", "placebo"}, "dose_regimen": {"fixed", "weight_tiered", "weight_based"}, "sex": {"male", "female"}}
HAS_VALUE = {"reported", "study_level", "inferred"}                        # where a value came from
NO_VALUE = {"not_deposited", "not_applicable", "uncertain", "indeterminate"}   # why a value is empty
SOURCE_COLUMNS = {"subject", "disease", "source", "tissue", "treatment", "visit", "age", "mayo", "sex_inferred", "source_sample_ids"}
NOT_MAPPED = {"source", "source_sample_ids"}                               # specimen wording; sample IDs are copied as they are
COLUMNS = ["cohort", "trial", "nct_id", "patient_key", "source_patient_id", "source_sample_ids"] + [
    c for t in TARGETS for c in ([t, t + "_code", t + "_status"] if t in CODED else [t, t + "_status"])]


def load_source(cohort):
    s = pd.read_csv(ROOT / "source" / f"{cohort}_baseline_source.csv", dtype=str, keep_default_na=False)
    extra = set(s.columns) - SOURCE_COLUMNS
    if extra:                                                              # also keeps outcome columns out
        raise ValueError(f"{cohort}: unexpected source columns {sorted(extra)}")
    return s


def load_mapping():
    return pd.read_csv(ROOT / "mapping.csv", dtype=str, keep_default_na=False)


def check_number(target, text):
    low, high = NUMERIC[target]
    x = float(text)
    if not low <= x <= high or x != int(x):
        raise ValueError(f"{target}: {text!r} is not a whole number from {low} to {high}")
    return str(int(x))


def harmonize(cohort, source, mapping):
    """Apply the mapping to one cohort. Raises an error for any value without a rule."""
    m = mapping[mapping["cohort"] == cohort]
    rules = {}
    for r in m.to_dict("records"):
        key = (r["source_column"], r["source_value"], r["target_column"])
        if key in rules:
            raise ValueError(f"{cohort}: two rules for {key}")
        rules[key] = r
    by_value = {}
    for (col, val, target), r in rules.items():
        by_value.setdefault((col, val), []).append(r)
    trial, nct = TRIALS[cohort]
    rows = []
    for p in source.to_dict("records"):
        out = {"cohort": cohort, "trial": trial, "nct_id": nct, "patient_key": f"{cohort}_{p['subject']}",
               "source_patient_id": p["subject"], "source_sample_ids": p["source_sample_ids"]}
        found = list(by_value.get(("<study>", "<none>"), []))
        for col in source.columns:
            if col in NOT_MAPPED or col == "subject":
                continue
            hit = by_value.get((col, p[col])) or by_value.get((col, "<number>"))
            if not hit:
                raise ValueError(f"{cohort}: no rule for {col} = {p[col]!r}")
            found += [dict(r, harmonized_value=check_number(r["target_column"], p[col])) if r["harmonized_value"] == "<copy>" else r for r in hit]
        found += by_value.get(("subject", p["subject"]), [])               # patient-specific decisions come last and win
        for r in found:
            t = r["target_column"]
            out[t], out[t + "_status"] = r["harmonized_value"], r["status"]
            if t in CODED:
                out[t + "_code"] = f"RxNorm:{r['standard_code']}" if r["standard"] == "RxNorm" else r["standard_code"]
        rows.append(out)
    return pd.DataFrame(rows).reindex(columns=COLUMNS)


def validate(t):
    """Return a list of problems. An empty list means the table can be loaded."""
    bad = []
    if t["patient_key"].duplicated().any(): bad.append("duplicate patients")
    samples = t["source_sample_ids"].str.split(";").explode()
    if samples.duplicated().any(): bad.append("a sample is used for two patients")
    for cohort, n in EXPECTED_ROWS.items():
        if (t["cohort"] == cohort).sum() != n: bad.append(f"{cohort}: {(t['cohort'] == cohort).sum()} rows, expected {n}")
    for c in TARGETS:
        value, status = t[c], t[c + "_status"]
        if not status.isin(HAS_VALUE | NO_VALUE).all(): bad.append(f"{c}: missing or unknown status")
        if (value.eq("") != status.isin(NO_VALUE)).any() or value.isna().any(): bad.append(f"{c}: value and status disagree")
        filled = value[value.ne("") & value.notna()]
        if c in ALLOWED and not filled.isin(ALLOWED[c]).all(): bad.append(f"{c}: value outside the allowed list")
        if c in NUMERIC and not pd.to_numeric(filled, errors="coerce").between(*NUMERIC[c]).all(): bad.append(f"{c}: number out of range")
    if (t["arm"].eq("placebo") != t["drug"].eq("placebo")).any(): bad.append("arm and drug disagree")
    if (t["arm"].eq("placebo") & (t["dose_mg"].ne("") | t["dose_mg_per_kg"].ne(""))).any(): bad.append("placebo patient with a dose")
    return bad


def quality_report(t, mapping):
    lines = ["# Quality report", "", "Generated by `harmonize.py`. Do not edit.", "", f"**Patients:** {len(t)}. **Blocking problems:** {len(validate(t))}.", "",
             "## Patients per arm", "", "| Trial | Active | Placebo | Total |", "|---|---|---|---|"]
    for c, (trial, _) in TRIALS.items():
        x = t[t["cohort"] == c]
        lines.append(f"| {trial} | {(x.arm == 'active').sum()} | {(x.arm == 'placebo').sum()} | {len(x)} |")
    lines += ["", "## Where each value comes from, or why it is missing (patients)", "", "| Column | " + " | ".join(v[0] for v in TRIALS.values()) + " |", "|---|---|---|---|"]
    for c in TARGETS:
        cells = ["; ".join(f"{k} {v}" for k, v in t.loc[t["cohort"] == g, c + "_status"].value_counts().items()) for g in TRIALS]
        lines.append(f"| {c} | " + " | ".join(cells) + " |")
    low = t[pd.to_numeric(t["baseline_mayo"], errors="coerce") < 6]
    lines += ["", "## Warnings (value kept, needs attention)", "",
              f"- Baseline Mayo below 6, the PURSUIT-SC entry limit: {len(low)} patient(s) ({', '.join(low.patient_key) or 'none'}). Kept as deposited, see A8 in `ambiguities.md`."]
    lines += ["", "## Mapping decisions", "", f"- {len(mapping)} decisions: {(mapping.method == 'rule').sum()} by simple rule, {(mapping.method == 'judgment').sum()} by judgment.",
              f"- Waiting for human approval: {(mapping.approved_by == 'pending').sum()}."]
    return "\n".join(lines) + "\n"


def build():
    mapping = load_mapping()
    t = pd.concat([harmonize(c, load_source(c), mapping) for c in TRIALS], ignore_index=True)
    return t, mapping


def main():
    t, mapping = build()
    problems = validate(t)
    if problems:
        raise SystemExit("NOT WRITTEN:\n- " + "\n- ".join(problems))
    (ROOT / "output").mkdir(exist_ok=True)
    t.to_csv(ROOT / "output" / "harmonized_baseline.csv", index=False, lineterminator="\n")
    (ROOT / "output" / "quality_report.md").write_text(quality_report(t, mapping), encoding="utf-8", newline="\n")
    print(f"OK: {len(t)} patients, {len(mapping)} mapping decisions")


if __name__ == "__main__":
    main()
