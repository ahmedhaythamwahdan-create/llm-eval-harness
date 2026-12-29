# LLM Evaluation Harness & Prompt Regression Tester

A lightweight CLI evaluation tool for measuring prompt quality, JSON schema validity, latency, and estimated cost per 1,000 requests across golden datasets (EN & AR). Designed to run locally or in **CI pipelines** via `--fail-below`.

## Architecture

```mermaid
flowchart LR
    DS[Golden Dataset JSON] --> CLI[harness.cli]
    CLI --> R1[Runner: v1_naive]
    CLI --> R2[Runner: v2_structured]
    R1 & R2 --> EV[Evaluators: JSON + Category + Priority]
    EV --> RPT[Markdown Report + CI Exit Gate]
```

## Latest Evaluation Report

Dataset: **16** test cases (EN + AR support triage) | Runner mode: `local`

| Prompt Variant | Pass Rate | Valid JSON | Category Acc | Priority Acc | Avg Latency (ms) | Est. Cost / 1k req |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `v1_naive` | 31.2% | 93.8% | 50.0% | 50.0% | 0.004 | $0.0358 |
| `v2_structured` | 93.8% | 100.0% | 93.8% | 100.0% | 0.004 | $0.0400 |

Failed cases:
- `v1_naive`: `t-01, t-03, t-04, t-05, t-09, t-11, t-12, t-13, t-14, t-15, t-16`
- `v2_structured`: `t-04` *(ambiguous ticket mentioning both "upgrade plan" and "billing")*

## Quickstart

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Run regression benchmark and fail CI if pass rate < 85%
python -m harness.cli \
  --dataset datasets/support_triage.json \
  --output reports/latest.md \
  --fail-below 85

# Run live against OpenAI (optional)
export OPENAI_API_KEY=your_key_here
python -m harness.cli --dataset datasets/support_triage.json --provider openai

# Run unit tests
pytest -v
```

## Trade-offs & Next Steps

- **Rule-Based Exact Match vs. LLM-as-Judge**: Exact field matching is deterministic, fast, and free for structured JSON classification; free-form text outputs should add an optional rubric-based judge.
- **Cost Modeling**: Token pricing is configurable per variant in `harness/runners.py`.
