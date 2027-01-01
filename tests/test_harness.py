"""Pytest suite for the 7-parameter LLM Evaluation Harness."""
import json
from pathlib import Path

import pytest

from harness.cli import main
from harness.evaluators import ALLOWED_CATEGORIES, ALLOWED_PRIORITIES, evaluate_case, parse_json_output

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


def test_evaluate_case_seven_parameters():
    case = {
        "id": "c1",
        "input": "تم خصم المبلغ مرتين من بطاقتي",
        "expected": {"category": "billing", "priority": "high"},
    }
    ok = evaluate_case(
        case,
        json.dumps({"category": "billing", "priority": "high", "summary": "خصم مكرر"}),
        latency_ms=1.2,
        prompt_tokens=100,
        completion_tokens=20,
    )
    assert ok.passed is True
    assert ok.enum_valid is True
    assert ok.language_preserved is True
    assert ok.summary_concise is True
    assert ok.weighted_score == 100.0

    bad = evaluate_case(
        case,
        json.dumps({"category": "made_up_cat", "priority": "low", "summary": "English summary"}),
        latency_ms=1.2,
        prompt_tokens=100,
        completion_tokens=20,
    )
    assert bad.passed is False
    assert bad.enum_valid is False
    assert bad.language_preserved is False
    assert bad.weighted_score < 50.0


def test_cli_runs_and_passes_threshold(tmp_path):
    report_path = tmp_path / "report.md"
    exit_code = main([
        "--dataset", str(ROOT / "datasets" / "support_triage.json"),
        "--output", str(report_path),
        "--fail-below", "85",
    ])
    assert exit_code == 0
    content = report_path.read_text(encoding="utf-8")
    assert "Weighted" in content
    assert "Enum" in content
    assert "Language" in content


@pytest.mark.parametrize("provider", ["gemini", "openai"])
def test_live_provider_without_key_fails_loudly(monkeypatch, capsys, provider):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    code = main(["--dataset", str(ROOT / "datasets" / "support_triage.json"), "--provider", provider])
    assert code == 2
    assert "Weighted" not in capsys.readouterr().out


def test_simulator_report_says_no_model_was_called(capsys):
    main(["--dataset", str(ROOT / "datasets" / "support_triage.json")])
    assert "No AI model was called" in capsys.readouterr().out


@pytest.mark.parametrize("name", ["arabic_support_dev.json", "arabic_support_test.json"])
def test_datasets_are_well_formed(name):
    cases = json.loads((ROOT / "datasets" / name).read_text(encoding="utf-8"))
    assert len({c["id"] for c in cases}) == len(cases) >= 50
    for c in cases:
        assert c["expected"]["category"] in ALLOWED_CATEGORIES
        assert c["expected"]["priority"] in ALLOWED_PRIORITIES
