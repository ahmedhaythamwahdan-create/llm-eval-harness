"""Prompt runners: real model APIs, plus an offline simulator for testing the harness itself."""
from __future__ import annotations

import json
import os
import time
from typing import Callable

import httpx

CATEGORIES = "billing|technical|shipping|account|general"

PROMPTS = {
    "v1_naive": "Classify this support ticket into a category and a priority. Reply in JSON.",
    "v2_structured": (
        "You triage customer support tickets written in English, Arabic (standard or any dialect) "
        "or Franco-Arabic (Arabic typed in Latin letters and digits).\n"
        "Reply with ONE JSON object and nothing else, with keys:\n"
        f'  "category": one of {CATEGORIES}\n'
        '  "priority": one of high|medium|low\n'
        '  "summary": under 80 characters, in the same language and script as the ticket\n'
        "Categories: billing = charges, refunds, invoices. technical = bugs, errors, outages. "
        "shipping = delivery and parcels. account = profile, access, plan changes. general = anything else.\n"
        "Priority: high = money wrongly taken, service unusable, account compromised or goods damaged. "
        "low = a question for information only. medium = everything else."
    ),
}

DEFAULT_MODELS = {"gemini": "gemini-3.5-flash-lite", "openai": "gpt-4o-mini"}
KEY_VARS = {"gemini": "GEMINI_API_KEY", "openai": "OPENAI_API_KEY"}
# USD per 1K tokens (input, output). Models not listed show cost as n/a.
PRICES = {"gpt-4o-mini": (0.00015, 0.0006)}

RunOutput = tuple[str, float, int, int]  # text, latency_ms, input_tokens, output_tokens


class ConfigError(RuntimeError):
    """Raised when a live run cannot start. Never fall back to the simulator silently."""


def require_key(provider: str) -> str:
    key = os.getenv(KEY_VARS[provider], "").strip()
    if not key:
        raise ConfigError(f"--provider {provider} needs {KEY_VARS[provider]} to be set.")
    return key


def _post(url: str, headers: dict, payload: dict, retries: int = 4) -> dict:
    for attempt in range(retries + 1):
        resp = httpx.post(url, headers=headers, json=payload, timeout=60.0)
        if resp.status_code in (429, 500, 503) and attempt < retries:
            time.sleep(2 ** attempt * 3)
            continue
        resp.raise_for_status()
        return resp.json()
    raise AssertionError("unreachable")


def _gemini(system: str, ticket: str, model: str) -> tuple[str, int, int]:
    data = _post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        {"x-goog-api-key": require_key("gemini")},
        {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"parts": [{"text": ticket}]}],
            "generationConfig": {"temperature": 0},
        },
    )
    parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
    usage = data.get("usageMetadata", {})
    return (
        "".join(p.get("text", "") for p in parts),
        usage.get("promptTokenCount", 0),
        usage.get("candidatesTokenCount", 0),
    )


def _openai(system: str, ticket: str, model: str) -> tuple[str, int, int]:
    data = _post(
        "https://api.openai.com/v1/chat/completions",
        {"Authorization": f"Bearer {require_key('openai')}"},
        {
            "model": model,
            "temperature": 0,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": ticket}],
        },
    )
    usage = data.get("usage", {})
    return (
        data["choices"][0]["message"]["content"] or "",
        usage.get("prompt_tokens", 0),
        usage.get("completion_tokens", 0),
    )


def _simulate(variant: str, ticket: str) -> str:
    """Keyword rules standing in for a model so tests and CI run offline.

    This is NOT a language model and its scores say nothing about any prompt's quality.
    """
    t = ticket.lower()
    if variant == "v1_naive":
        if "!" in ticket and len(ticket) > 70:
            return "Sure! Here is the classification: {}"
        category = "general"
        if any(w in t for w in ["refund", "charge", "invoice", "billing", "card"]):
            category = "billing"
        elif any(w in t for w in ["crash", "error", "bug", "login", "outage", "down"]):
            category = "technical"
        elif any(w in t for w in ["shipping", "delivery", "order", "package"]):
            category = "shipping"
        priority = "high" if any(w in t for w in ["outage", "down", "urgent"]) else "medium"
        return json.dumps({"category": category, "priority": priority, "summary": ticket[:60]})

    rules = [
        ("billing", ["refund", "charge", "invoice", "billing", "payment", "double", "استرداد", "خصم", "فاتورة", "دفع"]),
        ("technical", ["crash", "error", "bug", "login", "outage", "down", "500", "2fa", "عطل", "خطأ", "تسجيل الدخول"]),
        ("shipping", ["shipping", "delivery", "order", "package", "damaged", "delay", "توصيل", "شحن", "طلب", "تالف"]),
        ("account", ["cancel", "upgrade", "plan", "pricing", "enterprise", "إلغاء", "باقة", "ترقية"]),
    ]
    category = next((c for c, words in rules if any(w in t for w in words)), "general")
    if any(w in t for w in ["outage", "down", "urgent", "twice", "double", "blocked", "damaged", "fraud", "عاجل", "مرتين", "تالف", "متوقف"]):
        priority = "high"
    elif any(w in t for w in ["question", "hours", "how do i", "curious", "مواعيد", "ساعات", "كيف"]):
        priority = "low"
    else:
        priority = "medium"
    return json.dumps({"category": category, "priority": priority, "summary": ticket[:70]}, ensure_ascii=False)


LIVE: dict[str, Callable[[str, str, str], tuple[str, int, int]]] = {"gemini": _gemini, "openai": _openai}


def run_prompt(variant: str, ticket: str, provider: str = "simulator", model: str = "") -> RunOutput:
    """Run one prompt on one ticket."""
    start = time.perf_counter()
    if provider == "simulator":
        raw = _simulate(variant, ticket)
        in_tok, out_tok = (len(PROMPTS[variant]) + len(ticket)) // 4, len(raw) // 4
    else:
        raw, in_tok, out_tok = LIVE[provider](PROMPTS[variant], ticket, model or DEFAULT_MODELS[provider])
    return raw, (time.perf_counter() - start) * 1000, in_tok, out_tok
