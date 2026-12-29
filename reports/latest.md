# LLM Prompt Regression Evaluation Report

- Dataset size: **16** test cases (EN + AR support triage)
- Runner mode: `local`

| Prompt Variant | Pass Rate | Valid JSON | Category Acc | Priority Acc | Avg Latency (ms) | Est. Cost / 1k req |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `v1_naive` | 31.2% | 93.8% | 50.0% | 50.0% | 0.003 | $0.0358 |
| `v2_structured` | 93.8% | 100.0% | 93.8% | 100.0% | 0.004 | $0.0400 |

## Failed Cases
- `v1_naive`: t-01, t-03, t-04, t-05, t-09, t-11, t-12, t-13, t-14, t-15, t-16
- `v2_structured`: t-04
