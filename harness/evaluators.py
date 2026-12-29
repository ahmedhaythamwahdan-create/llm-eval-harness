"""Scoring functions for structured JSON extraction and classification evals."""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any


@dataclass
class CaseResult:
    case_id: str
    passed: bool
    json_valid: bool
    category_match: bool
    priority_match: bool
    latency_ms: float
    prompt_tokens: int
    completion_tokens: int
    error: str = ""


def parse_json_output(raw: str) -> tuple[dict[str, Any] | None, str]:
    """Parse JSON safely, stripping optional markdown fences."""
    text = raw.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if len(lines) >= 3:
            text = "\n".join(lines[1:-1]).strip()
    try:
        parsed = json.loads(text)
        if not isinstance(parsed, dict):
            return None, "Output JSON is not an object"
        return parsed, ""
    except json.JSONDecodeError as exc:
        return None, f"Invalid JSON: {exc.msg}"


def evaluate_case(
    case: dict[str, Any],
    raw_output: str,
    latency_ms: float,
    prompt_tokens: int,
    completion_tokens: int,
) -> CaseResult:
    """Grade one model output against expected JSON fields."""
    expected = case["expected"]
    parsed, err = parse_json_output(raw_output)
    if parsed is None:
        return CaseResult(
            case_id=case["id"],
            passed=False,
            json_valid=False,
            category_match=False,
            priority_match=False,
            latency_ms=latency_ms,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            error=err,
        )

    cat_ok = str(parsed.get("category", "")).lower() == str(expected["category"]).lower()
    pri_ok = str(parsed.get("priority", "")).lower() == str(expected["priority"]).lower()
    required_keys_ok = all(k in parsed for k in ("category", "priority", "summary"))
    passed = required_keys_ok and cat_ok and pri_ok

    return CaseResult(
        case_id=case["id"],
        passed=passed,
        json_valid=True,
        category_match=cat_ok,
        priority_match=pri_ok,
        latency_ms=latency_ms,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
    )
