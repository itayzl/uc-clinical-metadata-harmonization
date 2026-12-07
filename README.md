# Harmonizing clinical metadata from three ulcerative colitis trials

**Problem.** Public trial datasets describe the same things in different ways. One writes "Week 0", another "WEEK I-0". One names the drug but not the dose; another gives the dose but not the drug. They cannot be used together until every value has one agreed meaning.

**Result.** One clean baseline table of **680 patients** from PURSUIT-SC (golimumab, 87), UNIFI (ustekinumab, 550) and ACT 1 (infliximab, 43), with standard codes, a data dictionary and a reason for every missing value.

| File | What it is |
|---|---|
| [`output/harmonized_baseline.csv`](output/harmonized_baseline.csv) | The final table, one row per patient |
| [`mapping.csv`](mapping.csv) | All 74 decisions: original value, new value, code, link, reason, who approved |
| [`data_dictionary.csv`](data_dictionary.csv) | Meaning, type, unit and allowed values of every column |
| [`ambiguities.md`](ambiguities.md) | Eight unclear cases and how each was decided |
| [`endpoints.csv`](endpoints.csv) | What "response" means in each trial, and why the definitions are not merged |
| [`output/quality_report.md`](output/quality_report.md) | Completeness and warnings, generated on every run |

## Approach
1. **AI proposes, a person decides, a fixed script applies.** An AI assistant (Claude) drafted the mapping and wrote the code. Decisions are recorded in `mapping.csv`, and were approved by a person. No AI runs when the table is built, so the result is the same every time.
2. **Standard terms:** MONDO (disease), UBERON (tissue), RxNorm (drug). Every code was looked up in the official source, not taken from AI memory.
3. **Unknown values stop the build.** A new spelling or an impossible number raises an error instead of passing through.
4. **Every value has a status:** reported, taken from the study design, inferred, or missing with a reason.

## Three hard decisions
- **A dose without a drug (ACT 1).** The record says only "5mg/kg". Infliximab was the only active drug in the trial, so it was filled in, but marked `study_level` because it was not in the patient's record.
- **Two doses in one field (UNIFI).** "6 mg/kg (390 mg)" is one trial arm, given in three amounts by body weight. Both numbers are kept. Keeping only mg would have split one arm into three.
- **Two swapped patients (PURSUIT-SC).** Genetic markers showed that two patients' labels were exchanged at one visit. Arm and baseline severity are the same for both, so they stay. Their ages differ, so age is `uncertain`.

## Validation
- **Independent recheck:** a second script rebuilds the expected values without the mapping or the main script and compares them with all 680 patients: 10,200 values, 0 mismatches (`validation/independent_check.py`).
- **Automatic tests:** 19. Ten of them break the data on purpose and check that the workflow notices.
- **Human approval:** all 74 mapping decisions, including the eight unclear cases, were approved by me on 7 December 2026.

## Limitations
- No person has compared individual patient rows with the source. The recheck was also written by AI, so it finds coding errors, not a shared misunderstanding of a trial.
- The `source/` files are baseline extracts from my quality-control step (one ACT 1 sample was excluded there), not raw GEO downloads. The checks here cover the mapping, not that earlier step.
- Sex is inferred from gene expression. Age and Mayo score exist for one trial only.
- Three trials, one disease. Codes follow public ontologies; this is not a CDISC SDTM or OMOP dataset.
- No treatment outcomes are included, on purpose.

## Run it
```
pip install -r requirements.txt
python harmonize.py
python -m pytest
```

## Sources
- PURSUIT-SC: [GSE92415](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE92415), NCT00487539. Sandborn et al., *Gastroenterology* 2014 (PMID 23735746)
- UNIFI: [GSE206285](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE206285), NCT02407236. Pavlidis et al., *Nat Commun* 2022 (PMID 36192482)
- ACT 1: [GSE23597](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE23597), NCT00036439. Toedter et al., *Am J Gastroenterol* 2011 (PMID 21448149)

Itay Zalayat, December 2026. Part of a larger ongoing project on treatment response in immune disease.
