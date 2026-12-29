"""Prompt runners supporting zero-key local regression simulation and live LLM APIs."""
from __future__ import annotations

import json
import os
import re
import time
from typing import Any

import httpx

PROMPT_VARIANTS = {
    "v1_naive": {
        "description": "Unconstrained prompt without Arabic rules or explicit JSON schema",
        "model": "gpt-4o-mini",
        "in_price_per_1k": 0.00015,
        "out_price_per_1k": 0.0006,
    },
    "v2_structured": {
        "description": "Strict JSON schema + EN/AR keyword rules + priority rubric",
        "model": "gpt-4o-mini",
        "in_price_per_1k": 0.00015,
        "out_price_per_1k": 0.0006,
    },
}


def _est_tokens(text: str) -> int:
    return max(1, len(text) // 4)


def _classify_local(ticket: str, variant: str) -> str:
    """Deterministic local simulator illustrating real prompt v1 vs v2 regression gaps."""
    t = ticket.lower()

    if variant == "v1_naive":
        # Simulated naive prompt issues: occasionally wraps prose, misses Arabic & urgent cues
        if "!" in ticket and len(ticket) > 70:
            return f"Sure! Here is the classification: {json.dumps({'category': 'billing', 'priority': 'medium'})}"
        category = "general"
        if any(w in t for w in ["refund", "charge", "invoice", "billing", "card"]):
            category = "billing"
        elif any(w in t for w in ["crash", "error", "bug", "login", "outage", "down"]):
            category = "technical"
        elif any(w in t for w in ["shipping", "delivery", "order", "package"]):
            category = "shipping"
        priority = "high" if any(w in t for w in ["outage", "down", "urgent"]) else "medium"
        return json.dumps({"category": category, "priority": priority, "summary": ticket[:60]})

    # v2_structured: strict JSON, bilingual EN/AR coverage, calibrated priority rubric
    if any(w in t for w in ["refund", "charge", "invoice", "billing", "payment", "double", "استرداد", "خصم", "فاتورة", "دفع"]):
        category = "billing"
    elif any(w in t for w in ["crash", "error", "bug", "login", "outage", "down", "500", "2fa", "عطل", "خطأ", "تسجيل الدخول"]):
        category = "technical"
    elif any(w in t for w in ["shipping", "delivery", "order", "package", "damaged", "delay", "توصيل", "شحن", "طلب", "تالف"]):
        category = "shipping"
    elif any(w in t for w in ["cancel", "upgrade", "plan", "pricing", "enterprise", "إلغاء", "باقة", "ترقية"]):
        category = "account"
    else:
        category = "general"

    if any(w in t for w in ["outage", "down", "urgent", "twice", "double", "blocked", "damaged", "fraud", "عاجل", "مرتين", "تالف", "متوقف"]):
        priority = "high"
    elif any(w in t for w in ["question", "hours", "how do i", "curious", "مواعيد", "ساعات", "كيف"]):
        priority = "low"
    else:
        priority = "medium"

    return json.dumps({"category": category, "priority": priority, "summary": ticket[:70]}, ensure_ascii=False)


def run_prompt(variant: str, ticket: str, provider: str = "local") -> tuple[str, float, int, int]:
    """Execute one prompt variant on a single input and return (output, latency_ms, in_tok, out_tok)."""
    start = time.perf_counter()

    if provider == "openai" and os.getenv("OPENAI_API_KEY"):
        sys_msg = (
            "Classify the support ticket and respond with JSON keys: category "
            "(billing|technical|shipping|account|general), priority (high|medium|low), summary."
            if variant == "v2_structured"
            else "Classify this ticket into category and priority."
        )
        resp = httpx.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {os.getenv('OPENAI_API_KEY')}"},
            json={
                "model": "gpt-4o-mini",
                "temperature": 0.0,
                "messages": [
                    {"role": "system", "content": sys_msg},
                    {"role": "user", "content": ticket},
                ],
            },
            timeout=20.0,
        )
        resp.raise_for_status()
        data = resp.json()
        raw = data["choices"][0]["message"]["content"]
        usage = data.get("usage", {})
        in_tok = usage.get("prompt_tokens", _est_tokens(sys_msg + ticket))
        out_tok = usage.get("completion_tokens", _est_tokens(raw))
        return raw, (time.perf_counter() - start) * 1000, in_tok, out_tok

    raw = _classify_local(ticket, variant)
    base_prompt_overhead = 145 if variant == "v2_structured" else 65
    in_tok = base_prompt_overhead + _est_tokens(ticket)
    out_tok = _est_tokens(raw)
    return raw, (time.perf_counter() - start) * 1000, in_tok, out_tok
