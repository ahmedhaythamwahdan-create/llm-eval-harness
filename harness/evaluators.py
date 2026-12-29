"""7-parameter grading evaluators for structured JSON classification and extraction evals."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

ALLOWED_CATEGORIES = {"billing", "technical", "shipping", "account", "general"}
ALLOWED_PRIORITIES = {"high", "medium", "low"}
MAX_SUMMARY_CHARS = 80

# Weighted rubric summing to 100
WEIGHTS = {
    "json_valid": 15,
    "schema_complete": 15,
    "category_match": 25,
    "priority_match": 20,
    "enum_valid": 10,
    "language_preserved": 10,
    "summary_concise": 5,
}


def detect_language(text: str) -> str:
    ar = len(re.findall(r"[\u0600-\u06FF]", text))
    en = len(re.findall(r"[A-Za-z]", text))
    return "ar" if ar > en else "en"


@dataclass
class CaseResult:
    case_id: str
    passed: bool
    json_valid: bool
    schema_complete: bool
    category_match: bool
    priority_match: bool
    enum_valid: bool
    language_preserved: bool
    summary_concise: bool
    weighted_score: float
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
    """Grade one model output across 7 weighted quality parameters."""
    expected = case["expected"]
    input_lang = detect_language(case.get("input", ""))
    parsed, err = parse_json_output(raw_output)
    if parsed is None:
        return CaseResult(
            case_id=case["id"],
            passed=False,
            json_valid=False,
            schema_complete=False,
            category_match=False,
            priority_match=False,
            enum_valid=False,
            language_preserved=False,
            summary_concise=False,
            weighted_score=0.0,
            latency_ms=latency_ms,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            error=err,
        )

    cat = str(parsed.get("category", "")).lower()
    pri = str(parsed.get("priority", "")).lower()
    summary = str(parsed.get("summary", "")).strip()

    schema_complete = all(k in parsed for k in ("category", "priority", "summary"))
    cat_ok = cat == str(expected["category"]).lower()
    pri_ok = pri == str(expected["priority"]).lower()
    enum_valid = cat in ALLOWED_CATEGORIES and pri in ALLOWED_PRIORITIES
    lang_preserved = bool(summary) and detect_language(summary) == input_lang
    summary_concise = 0 < len(summary) <= MAX_SUMMARY_CHARS

    weighted = (
        WEIGHTS["json_valid"]
        + (WEIGHTS["schema_complete"] if schema_complete else 0)
        + (WEIGHTS["category_match"] if cat_ok else 0)
        + (WEIGHTS["priority_match"] if pri_ok else 0)
        + (WEIGHTS["enum_valid"] if enum_valid else 0)
        + (WEIGHTS["language_preserved"] if lang_preserved else 0)
        + (WEIGHTS["summary_concise"] if summary_concise else 0)
    )
    passed = schema_complete and cat_ok and pri_ok and enum_valid

    return CaseResult(
        case_id=case["id"],
        passed=passed,
        json_valid=True,
        schema_complete=schema_complete,
        category_match=cat_ok,
        priority_match=pri_ok,
        enum_valid=enum_valid,
        language_preserved=lang_preserved,
        summary_concise=summary_concise,
        weighted_score=round(float(weighted), 1),
        latency_ms=latency_ms,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
    )
