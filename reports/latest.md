# LLM Prompt Regression Evaluation Report (7-Parameter Rubric)

- Dataset size: **16** test cases (EN + AR support triage)
- Runner mode: `local`

| Variant | Pass Rate | Weighted Score | Valid JSON | Schema OK | Cat Acc | Pri Acc | Enum Valid | Lang Match | Concise | p95 (ms) | Cost / 1k |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `v1_naive` | 31.2% | 74.1% | 93.8% | 93.8% | 50.0% | 50.0% | 93.8% | 93.8% | 93.8% | 0.009 | $0.0358 |
| `v2_structured` | 93.8% | 98.4% | 100.0% | 100.0% | 93.8% | 100.0% | 100.0% | 100.0% | 100.0% | 0.005 | $0.0400 |

## Failed Cases
- `v1_naive`: t-01, t-03, t-04, t-05, t-09, t-11, t-12, t-13, t-14, t-15, t-16
- `v2_structured`: t-04
