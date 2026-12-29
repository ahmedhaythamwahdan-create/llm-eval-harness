# LLM Evaluation Harness & Prompt Regression Tester

A flagship CLI evaluation harness for grading LLM prompts across a **7-parameter weighted rubric**, estimating cost per 1,000 requests, measuring `p95` latency, and blocking bad prompt changes in CI via `--fail-below`.

## 7-Parameter Grading Rubric (Weighted 100%)

| Parameter | Weight | What It Checks |
| :--- | :---: | :--- |
| **Category Accuracy** | 25% | Exact match against golden category label |
| **Priority Accuracy** | 20% | Exact match against golden urgency level |
| **Valid JSON** | 15% | Strict JSON object parsing (no prose wrappers) |
| **Schema Complete** | 15% | Required keys present (`category`, `priority`, `summary`) |
| **Enum Valid (Hallucination Gate)** | 10% | Values strictly within allowed category/priority enums |
| **Language Preserved** | 10% | Arabic input produces Arabic summary; English produces English |
| **Summary Concise** | 5% | Non-empty summary under 80 characters |

## Latest Evaluation Report (16 EN/AR Tickets)

| Variant | Pass Rate | Weighted Score | Valid JSON | Schema OK | Cat Acc | Pri Acc | Enum Valid | Lang Match | Concise | p95 (ms) | Cost / 1k |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `v1_naive` | 31.2% | 74.1% | 93.8% | 93.8% | 50.0% | 50.0% | 93.8% | 93.8% | 93.8% | 0.009 | $0.0358 |
| `v2_structured` | 93.8% | 98.4% | 100.0% | 100.0% | 93.8% | 100.0% | 100.0% | 100.0% | 100.0% | 0.005 | $0.0400 |

Failed cases:
- `v1_naive`: `t-01, t-03, t-04, t-05, t-09, t-11, t-12, t-13, t-14, t-15, t-16`
- `v2_structured`: `t-04` *(ambiguous ticket mentioning both "upgrade plan" and "billing")*

## Platform-Aware Prompt Optimizer (`harness/optimizer.py`)

Evaluates any raw prompt across **6 quality/efficiency parameters (0–100 + Grade A–D)**, estimates token/credit savings, rewrites it for **Claude Code**, **Google Antigravity**, **OpenAI Codex**, **Claude**, **Gemini**, or **ChatGPT**, and recommends domain-matched **skills, MCPs, and connectors**.

```bash
python -m harness.optimizer \
  --platform claude_code \
  --prompt "build a SaaS dashboard with Supabase auth and pytest tests"
```

## Quickstart

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python -m harness.cli \
  --dataset datasets/support_triage.json \
  --output reports/latest.md \
  --fail-below 85

pytest -v
```
