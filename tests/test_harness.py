"""Pytest suite for the LLM Evaluation Harness."""
import json
from pathlib import Path

from harness.cli import main
from harness.evaluators import evaluate_case, parse_json_output

ROOT = Path(__file__).resolve().parent.parent


def test_parse_json_output_strips_fences():
    raw = '```json\n{"category": "billing", "priority": "high", "summary": "x"}\n```'
    parsed, err = parse_json_output(raw)
    assert err == ""
    assert parsed["category"] == "billing"


def test_parse_json_output_rejects_prose():
    parsed, err = parse_json_output("Sure! Here is the answer: not json")
    assert parsed is None
    assert "Invalid JSON" in err


def test_evaluate_case_pass_and_fail():
    case = {"id": "c1", "expected": {"category": "billing", "priority": "high"}}
    ok = evaluate_case(
        case,
        json.dumps({"category": "billing", "priority": "high", "summary": "double charge"}),
        latency_ms=1.2,
        prompt_tokens=100,
        completion_tokens=20,
    )
    assert ok.passed is True

    bad = evaluate_case(
        case,
        json.dumps({"category": "shipping", "priority": "low", "summary": "wrong"}),
        latency_ms=1.2,
        prompt_tokens=100,
        completion_tokens=20,
    )
    assert bad.passed is False
    assert bad.json_valid is True


def test_cli_runs_and_passes_threshold(tmp_path):
    report_path = tmp_path / "report.md"
    exit_code = main([
        "--dataset", str(ROOT / "datasets" / "support_triage.json"),
        "--output", str(report_path),
        "--fail-below", "85",
    ])
    assert exit_code == 0
    assert report_path.exists()
    content = report_path.read_text(encoding="utf-8")
    assert "v1_naive" in content
    assert "v2_structured" in content
