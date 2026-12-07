# Unclear cases

Each case was found and proposed by the AI assistant, and approved by Itay Zalayat on 7 December 2026.

| # | Trial | Problem | Options | Decision | Why |
|---|---|---|---|---|---|
| A1 | ACT 1 | The treatment field gives only a dose ("5mg/kg"), no drug name | Leave empty / fill from the trial | Fill with infliximab, status `study_level` | It was the only active drug in the trial. The status shows the name was not in the sample record |
| A2 | UNIFI | "6 mg/kg (390 mg)" holds two doses in one field | Keep mg / keep mg/kg / keep both | Keep both, regimen `weight_tiered` | One trial arm was given as 260, 390 or 520 mg by body weight. Keeping only mg would split it into three arms. 6 mg/kg is a target, not an exact dose |
| A3 | ACT 1 | No diagnosis or tissue field per sample | Leave empty / fill from the publication | Fill, status `study_level` | Every patient in the trial had ulcerative colitis, and the paper describes mucosal colonic biopsies |
| A4 | UNIFI | The record says "colon"; the paper says sigmoid colon; PURSUIT-SC says "colon mucosa" | Use one shared term / keep the deposited detail | Keep "colon" | A code should not say more than its source. Both terms can be grouped under colon later |
| A5 | PURSUIT-SC | Drug is given but dose is not, and the trial used several doses | Assume the approved dose / leave empty | Leave empty, `not_deposited` | Any value would be a guess |
| A6 | PURSUIT-SC | Genetic markers show that the labels of patients 7460-00004 and 7460-00006 were swapped at one visit, and we cannot tell which | Drop both / keep the recorded age / keep the patients without age | Keep both, age `uncertain` (40 or 45) | Arm and baseline Mayo are the same for both, so only age is affected. Their patient IDs may also be exchanged |
| A7 | All | Sex was not deposited | Leave empty / infer from sex-linked genes | Infer, status `inferred` | Useful for quality control, but it is not a reported clinical value. One UNIFI patient gives no clear result: `indeterminate` |
| A8 | PURSUIT-SC | One patient (7734-00011) has a baseline Mayo of 5; the trial required 6 to 12 | Delete / correct / keep and warn | Keep and warn | It may be an error or a protocol deviation. Only the sponsor could say |
