"""Run with:  python -m pytest"""
import re, sys
from pathlib import Path
import pandas as pd, pytest
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import harmonize as h

T, M = h.build()


def test_table_passes_all_checks():
    assert h.validate(T) == []

def test_saved_file_is_up_to_date():
    saved = pd.read_csv(h.ROOT / "output" / "harmonized_baseline.csv", dtype=str, keep_default_na=False)
    pd.testing.assert_frame_equal(saved, T.astype(saved.dtypes.to_dict()))

def test_no_outcome_data():
    words = re.compile(r"respon|remission|healing|outcome|week_?[1-9]|wk_?[1-9]", re.I)
    for f in list((h.ROOT / "source").glob("*.csv")) + [h.ROOT / "output" / "harmonized_baseline.csv"]:
        text = f.read_text(encoding="utf-8")
        assert not words.search(text), f.name
    assert set(T["visit"]) == {"baseline"}

def test_every_rule_is_used():
    for r in M.to_dict("records"):
        if r["source_column"].startswith("<") or r["source_value"].startswith("<"): continue
        assert r["source_value"] in set(h.load_source(r["cohort"])[r["source_column"]]), r

def test_codes_are_consistent_and_sourced():
    coded = M[M["standard_code"] != ""]
    assert (coded["code_source"] != "").all()
    assert (coded.groupby(["target_column", "harmonized_value"])["standard_code"].nunique() == 1).all()
    assert (M["reason"] != "").all()

def test_dictionary_matches_table():
    assert list(pd.read_csv(h.ROOT / "data_dictionary.csv")["column"]) == list(T.columns)

def test_every_unclear_case_is_documented():
    text = (h.ROOT / "ambiguities.md").read_text(encoding="utf-8")
    for a in set(M["ambiguity"]) - {""}: assert f"| {a} |" in text
    assert (M.loc[M["method"] == "judgment", "ambiguity"] != "").all()

# The next tests break the data on purpose and check that the workflow notices.
@pytest.mark.parametrize("column,value", [("treatment", "golimumab 100 mg"), ("visit", "Week 6"), ("sex_inferred", ""), ("mayo", "13"), ("age", "7")])
def test_unknown_or_impossible_value_stops_the_build(column, value):
    s = h.load_source("GSE92415"); s.loc[0, column] = value
    with pytest.raises(ValueError): h.harmonize("GSE92415", s, M)

@pytest.mark.parametrize("column,value", [("drug", "adalimumab"), ("drug_status", ""), ("age_years", ""), ("patient_key", T.loc[1, "patient_key"]), ("arm", "placebo")])
def test_bad_table_is_rejected(column, value):
    t = T.copy(); t.loc[0, column] = value
    assert h.validate(t) != []

def test_independent_check_agrees():
    sys.path.insert(0, str(h.ROOT / "validation"))
    import independent_check
    patients, _, wrong = independent_check.run()
    assert patients == 680 and wrong == []

def test_every_decision_is_approved():
    assert not M["approved_by"].isin(["", "pending"]).any()
