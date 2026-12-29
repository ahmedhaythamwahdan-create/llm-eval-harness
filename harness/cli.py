"""CLI entrypoint for running 7-parameter LLM prompt regression evaluations."""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

from harness.evaluators import CaseResult, evaluate_case
from harness.runners import PROMPT_VARIANTS, run_prompt


def _p95(values: list[float]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = max(0, math.ceil(0.95 * len(ordered)) - 1)
    return round(ordered[idx], 3)


def summarize_results(variant: str, results: list[CaseResult]) -> dict[str, Any]:
    total = max(len(results), 1)
    meta = PROMPT_VARIANTS[variant]
    avg_in = sum(r.prompt_tokens for r in results) / total
    avg_out = sum(r.completion_tokens for r in results) / total
    cost_per_1k = round(
        avg_in * meta["in_price_per_1k"] + avg_out * meta["out_price_per_1k"],
        4,
    )
    return {
        "variant": variant,
        "pass_rate": round(sum(1 for r in results if r.passed) / total * 100, 1),
        "weighted_score": round(sum(r.weighted_score for r in results) / total, 1),
        "json_valid": round(sum(1 for r in results if r.json_valid) / total * 100, 1),
        "schema_complete": round(sum(1 for r in results if r.schema_complete) / total * 100, 1),
        "category_acc": round(sum(1 for r in results if r.category_match) / total * 100, 1),
        "priority_acc": round(sum(1 for r in results if r.priority_match) / total * 100, 1),
        "enum_valid": round(sum(1 for r in results if r.enum_valid) / total * 100, 1),
        "lang_preserved": round(sum(1 for r in results if r.language_preserved) / total * 100, 1),
        "summary_concise": round(sum(1 for r in results if r.summary_concise) / total * 100, 1),
        "avg_latency_ms": round(sum(r.latency_ms for r in results) / total, 3),
        "p95_latency_ms": _p95([r.latency_ms for r in results]),
        "est_cost_per_1k": cost_per_1k,
        "failures": [r.case_id for r in results if not r.passed],
    }


def render_markdown(dataset_size: int, provider: str, summaries: list[dict[str, Any]]) -> str:
    lines = [
        "# LLM Prompt Regression Evaluation Report (7-Parameter Rubric)",
        "",
        f"- Dataset size: **{dataset_size}** test cases (EN + AR support triage)",
        f"- Runner mode: `{provider}`",
        "",
        "| Variant | Pass Rate | Weighted Score | Valid JSON | Schema OK | Cat Acc | Pri Acc | Enum Valid | Lang Match | Concise | p95 (ms) | Cost / 1k |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for s in summaries:
        lines.append(
            f"| `{s['variant']}` | {s['pass_rate']}% | {s['weighted_score']}% | "
            f"{s['json_valid']}% | {s['schema_complete']}% | {s['category_acc']}% | "
            f"{s['priority_acc']}% | {s['enum_valid']}% | {s['lang_preserved']}% | "
            f"{s['summary_concise']}% | {s['p95_latency_ms']} | ${s['est_cost_per_1k']:.4f} |"
        )

    lines.append("")
    lines.append("## Failed Cases")
    for s in summaries:
        fails = ", ".join(s["failures"]) if s["failures"] else "None"
        lines.append(f"- `{s['variant']}`: {fails}")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run 7-parameter LLM prompt regression evaluations.")
    parser.add_argument("--dataset", required=True, help="Path to golden JSON dataset")
    parser.add_argument("--variants", nargs="+", default=["v1_naive", "v2_structured"])
    parser.add_argument("--provider", default="local", choices=["local", "openai"])
    parser.add_argument("--output", default="", help="Optional path to write Markdown report")
    parser.add_argument("--fail-below", type=float, default=0.0, help="Exit 1 if final variant pass rate < threshold (0-100)")
    args = parser.parse_args(argv)

    dataset = json.loads(Path(args.dataset).read_text(encoding="utf-8"))
    summaries: list[dict[str, Any]] = []

    for variant in args.variants:
        if variant not in PROMPT_VARIANTS:
            raise ValueError(f"Unknown variant: {variant}")
        results: list[CaseResult] = []
        for case in dataset:
            raw, latency_ms, in_tok, out_tok = run_prompt(variant, case["input"], provider=args.provider)
            results.append(evaluate_case(case, raw, latency_ms, in_tok, out_tok))
        summaries.append(summarize_results(variant, results))

    report = render_markdown(len(dataset), args.provider, summaries)
    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(report, encoding="utf-8")
    print(report)

    final_pass_rate = summaries[-1]["pass_rate"]
    if final_pass_rate < args.fail_below:
        print(f"FAIL: {summaries[-1]['variant']} pass rate {final_pass_rate}% < {args.fail_below}%", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
