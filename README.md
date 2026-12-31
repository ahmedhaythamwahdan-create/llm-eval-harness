# LLM Evaluation Harness

A command-line tool that runs a prompt over a set of support tickets, grades each reply, and fails the build when quality drops. Tickets are in English, standard Arabic, Egyptian Arabic, Gulf Arabic and Franco-Arabic.

## Status

**No real model results are published here yet.** The tool calls Gemini or OpenAI when you give it a key. Without a key it can only run an offline *simulator* made of keyword rules, which exists so tests and CI can run. Simulator scores say nothing about any model or prompt.

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Real model (the key is read from the environment)
export GEMINI_API_KEY=...
python -m harness.cli --dataset datasets/arabic_support_dev.json --provider gemini --output reports/gemini.md

# Offline smoke test of the harness
python -m harness.cli --dataset datasets/support_triage.json --fail-below 85
pytest -q
```

A live provider with no key exits with an error. It never falls back to the simulator.

## Datasets

| File | Tickets | Use |
| :--- | :---: | :--- |
| `datasets/arabic_support_dev.json` | 100 | Improve prompts against this |
| `datasets/arabic_support_test.json` | 50 | Keep for final scores only |
| `datasets/support_triage.json` | 16 | Offline smoke test |

The tickets are written for this project, not collected from customers. Edit them in `tools/build_dataset.py`, where the labelling rule is stated. The dialect wording still needs review by native speakers.

## Grading

| Check | Weight |
| :--- | :---: |
| Category matches | 25 |
| Priority matches | 20 |
| Reply is valid JSON | 15 |
| Required keys present | 15 |
| Values are in the allowed lists | 10 |
| Summary is in the ticket's language (Arabic or Latin script) | 10 |
| Summary is under 80 characters | 5 |

A ticket passes when the schema, category, priority and allowed values are all correct.

## Prompt checker

`python -m harness.optimizer --platform claude_code --prompt "..."` checks a prompt against a rule-based checklist and rewrites it with a template. It does not call a model.
