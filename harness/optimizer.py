"""Platform-aware AI prompt evaluator, optimizer, and skill/connector recommender.

Supports:
- Coding agents: claude_code, antigravity, codex
- Chat platforms: claude, gemini, chatgpt
"""
from __future__ import annotations

import argparse
import json
import re
from dataclasses import asdict, dataclass
from typing import Any

PLATFORMS: dict[str, dict[str, str]] = {
    "claude_code": {"label": "Claude Code", "type": "coding_agent", "config_file": "CLAUDE.md"},
    "antigravity": {"label": "Google Antigravity", "type": "coding_agent", "config_file": "HANDOFF.md / Rules"},
    "codex": {"label": "OpenAI Codex", "type": "coding_agent", "config_file": "AGENTS.md"},
    "claude": {"label": "Claude", "type": "chat", "config_file": "Project Instructions"},
    "gemini": {"label": "Gemini", "type": "chat", "config_file": "Gem Instructions"},
    "chatgpt": {"label": "ChatGPT", "type": "chat", "config_file": "Custom Instructions"},
}

DOMAIN_SIGNALS: dict[str, dict[str, Any]] = {
    "database": {
        "keywords": ["sql", "postgres", "supabase", "mysql", "sqlite", "database", "db", "schema", "migration"],
        "skills": ["supabase-postgres-best-practices", "Schema design & migration review"],
        "connectors": {
            "claude_code": ["Supabase MCP", "Postgres MCP"],
            "antigravity": ["Supabase Plugin", "Postgres MCP"],
            "codex": ["Local SQLite/Postgres CLI tool"],
            "claude": ["Supabase connector", "Upload schema.sql"],
            "gemini": ["Attach schema.sql to context"],
            "chatgpt": ["Upload schema.sql", "Code Interpreter"],
        },
    },
    "frontend": {
        "keywords": ["ui", "frontend", "react", "next", "html", "css", "tailwind", "dashboard", "web app", "website"],
        "skills": ["a11y-debugging", "web-perf / Core Web Vitals", "Responsive RTL/LTR QA"],
        "connectors": {
            "claude_code": ["Playwright MCP", "Chrome DevTools MCP"],
            "antigravity": ["Chrome DevTools Plugin", "Browser Subagent"],
            "codex": ["Playwright headless check"],
            "claude": ["Artifacts preview"],
            "gemini": ["Canvas / live preview"],
            "chatgpt": ["Canvas preview"],
        },
    },
    "cloudflare": {
        "keywords": ["cloudflare", "worker", "wrangler", "r2", "d1", "kv", "durable object", "pages"],
        "skills": ["workers-best-practices", "wrangler", "cf-cli"],
        "connectors": {
            "claude_code": ["Cloudflare Docs MCP", "wrangler CLI"],
            "antigravity": ["Cloudflare Plugin", "wrangler CLI"],
            "codex": ["wrangler CLI in sandbox"],
            "claude": ["Cloudflare docs URL context"],
            "gemini": ["Cloudflare docs URL context"],
            "chatgpt": ["Web search / docs upload"],
        },
    },
    "github_ci": {
        "keywords": ["github", "git", "pr", "ci", "cd", "action", "deploy", "repo", "commit"],
        "skills": ["Automated PR review checklist", "CI test gating"],
        "connectors": {
            "claude_code": ["GitHub MCP", "gh CLI"],
            "antigravity": ["GitHub Plugin", "gh CLI"],
            "codex": ["GitHub integration / gh CLI"],
            "claude": ["GitHub connector"],
            "gemini": ["GitHub repo import"],
            "chatgpt": ["GitHub connector"],
        },
    },
    "api_backend": {
        "keywords": ["api", "fastapi", "backend", "endpoint", "rest", "webhook", "auth", "jwt", "python", "node"],
        "skills": ["pytest / unit testing", "Security & SSRF audit", "OpenAPI schema validation"],
        "connectors": {
            "claude_code": ["Context7 MCP (live docs)", "pytest / curl CLI"],
            "antigravity": ["Context7 Plugin", "run_command pytest"],
            "codex": ["pytest / httpx test runner"],
            "claude": ["Upload OpenAPI spec"],
            "gemini": ["Attach API spec"],
            "chatgpt": ["Code Interpreter"],
        },
    },
    "ai_llm": {
        "keywords": ["ai", "llm", "rag", "prompt", "agent", "chatbot", "eval", "embedding", "openai", "gemini", "claude"],
        "skills": ["Prompt regression evals", "Structured JSON (Pydantic)", "Guardrails & cost tracking"],
        "connectors": {
            "claude_code": ["Context7 MCP (SDK docs)", "Eval harness CLI"],
            "antigravity": ["Gemini API Plugin", "Eval harness CLI"],
            "codex": ["Eval harness CLI"],
            "claude": ["Upload golden dataset JSON"],
            "gemini": ["Gemini API docs"],
            "chatgpt": ["File upload (JSON dataset)"],
        },
    },
}

DEFAULT_PLATFORM_TIPS = {
    "claude_code": [
        "Keep a concise CLAUDE.md with stack, commands, and conventions so Claude doesn't re-explore files every turn.",
        "Ask for a minimal diff + single test command instead of broad refactors to save credits.",
        "Use /clear between unrelated tasks and /compact when context grows long.",
    ],
    "antigravity": [
        "Keep HANDOFF.md updated and batch independent file reads/edits into parallel tool calls.",
        "Use the browser subagent only for live UI checks; keep static logic verification in pytest/node.",
        "Reference exact file paths so the agent skips unnecessary directory scans.",
    ],
    "codex": [
        "Give a crisp spec with exact target files, invariants, and one runnable test command.",
        "Explicitly forbid unrelated formatting or dependency changes to minimize token churn.",
    ],
    "claude": [
        "Use concise XML/Markdown sections (<goal>, <constraints>, <output>) and attach only relevant files.",
        "Ask for no preamble/fluff to cut output tokens significantly.",
    ],
    "gemini": [
        "Put the task and strict output format at the end after providing clean structured context.",
        "Ask for step-by-step verification only where it prevents bugs; skip filler explanations.",
    ],
    "chatgpt": [
        "Specify exact output format (JSON/table/checklist) and hard length limits to save tokens.",
        "Provide concrete examples (1-2 shot) instead of long abstract rules.",
    ],
}


@dataclass
class ParamScore:
    name: str
    score: int
    max_score: int
    note: str


@dataclass
class OptimizationResult:
    platform: str
    platform_label: str
    score: int
    grade: str
    score_breakdown: list[ParamScore]
    issues: list[str]
    detected_domains: list[str]
    estimated_credit_savings_pct: int
    optimized_prompt: str
    recommended_skills: list[str]
    recommended_connectors: list[str]
    credit_saving_tips: list[str]


def detect_domains(text: str) -> list[str]:
    low = text.lower()
    matched = [
        name for name, cfg in DOMAIN_SIGNALS.items()
        if any(re.search(rf"\b{re.escape(kw)}\b", low) for kw in cfg["keywords"])
    ]
    return matched or ["api_backend"]


def evaluate_prompt_quality(raw_prompt: str) -> tuple[int, str, list[ParamScore], list[str]]:
    """Score a raw prompt across 6 weighted quality/efficiency parameters (0-100)."""
    text = raw_prompt.strip()
    low = text.lower()
    words = text.split()
    n_words = len(words)
    issues: list[str] = []

    # 1. Clarity & Goal (0-20)
    goal_verbs = r"\b(build|create|fix|refactor|add|implement|write|design|audit|optimize|debug|generate)\b"
    clarity = 10 if re.search(goal_verbs, low) else 4
    if n_words >= 8:
        clarity += 6
    if n_words >= 18:
        clarity += 4
    clarity = min(clarity, 20)
    if clarity < 14:
        issues.append("Goal or deliverable is too vague — forces extra clarifying round-trips.")

    # 2. Scope & Constraints (0-20)
    scope_hits = len(re.findall(r"\b(only|don't|do not|must|without|avoid|minimal|exact|no extra|limit|using|stack|framework)\b", low))
    scope = min(scope_hits * 6 + (4 if re.search(r"\b(python|fastapi|react|next|js|ts|sql|supabase|cloudflare|node)\b", low) else 0), 20)
    if scope < 12:
        issues.append("Missing constraints or tech stack — agent may over-engineer or pick wrong libraries.")

    # 3. Context & File Targets (0-15)
    has_file = bool(re.search(r"[\w/-]+\.(py|js|ts|tsx|jsx|html|css|sql|json|md|toml|yml)\b", text))
    has_context_words = bool(re.search(r"\b(file|repo|folder|endpoint|table|component|schema|existing|current)\b", low))
    context = (10 if has_file else 0) + (5 if has_context_words else 2)
    context = min(context, 15)
    if context < 10:
        issues.append("No target files/paths referenced — agent wastes credits scanning the repo.")

    # 4. Verification Plan (0-15)
    has_verify = bool(re.search(r"\b(test|pytest|verify|check|assert|acceptance|criteria|lint|build|run)\b", low))
    verify = 15 if has_verify else 3
    if not has_verify:
        issues.append("No verification step specified — higher chance of broken code and retry loops.")

    # 5. Credit Efficiency (0-15)
    fluff = len(re.findall(r"\b(please|maybe|kind of|sort of|really|very|amazing|awesome|super|everything|best possible)\b", low))
    if 12 <= n_words <= 140:
        eff = max(6, 15 - fluff * 3)
    elif n_words < 12:
        eff = 6
    else:
        eff = max(4, 13 - fluff * 2)
    if fluff > 1:
        issues.append("Vague filler words add noise without constraining output.")

    # 6. Output Format (0-15)
    has_fmt = bool(re.search(r"\b(json|markdown|table|bullet|diff|summary|list|format|concise|steps)\b", low))
    fmt = 15 if has_fmt else 4
    if not has_fmt:
        issues.append("No output format specified — encourages verbose responses that burn output tokens.")

    breakdown = [
        ParamScore("Goal Clarity", clarity, 20, "Action verb + clear deliverable"),
        ParamScore("Scope & Constraints", scope, 20, "Stack + non-goals / boundaries"),
        ParamScore("Context / Targets", context, 15, "Explicit files, endpoints, or schema"),
        ParamScore("Verification Plan", verify, 15, "Tests / build / acceptance checks"),
        ParamScore("Credit Efficiency", eff, 15, "Signal-to-noise ratio"),
        ParamScore("Output Format", fmt, 15, "Concise structured response format"),
    ]
    total = sum(p.score for p in breakdown)
    grade = "A" if total >= 85 else "B" if total >= 70 else "C" if total >= 50 else "D"
    return total, grade, breakdown, issues


def _build_optimized_prompt(raw_prompt: str, platform: str, domains: list[str]) -> str:
    clean_goal = raw_prompt.strip().rstrip(".")
    domain_line = ", ".join(d.replace("_", " ") for d in domains)

    if platform == "claude_code":
        return (
            f"## Goal\n{clean_goal}.\n\n"
            f"## Scope & Credit-Saving Rules\n"
            f"- Domain: {domain_line}.\n"
            f"- Inspect only relevant files (do not scan unrelated directories).\n"
            f"- Reuse existing project patterns and dependencies; avoid unrequested refactors or extra boilerplate.\n"
            f"- Plan briefly first if changing >3 files, then implement in minimal diffs.\n\n"
            f"## Verification\n"
            f"- Run the narrowest relevant test/build check once after edits and report exact pass/fail output.\n\n"
            f"## Final Response\n"
            f"- Concise bullets only: files changed, key decisions, test result, and any open follow-up."
        )

    if platform == "antigravity":
        return (
            f"## Objective\n{clean_goal}.\n\n"
            f"## Execution Rules (Low Credit Usage)\n"
            f"- Domain: {domain_line}.\n"
            f"- Check `HANDOFF.md` if present; batch independent file reads/edits in parallel.\n"
            f"- Keep changes strictly scoped to the objective — no unrelated rewrites.\n"
            f"- Use skills/MCPs only when directly needed for this task.\n\n"
            f"## Done When\n"
            f"- Relevant tests/syntax checks pass.\n"
            f"- Summary lists changed files, verification output, and next step (under 8 lines)."
        )

    if platform == "codex":
        return (
            f"Task: {clean_goal}.\n"
            f"Domain: {domain_line}.\n\n"
            f"Constraints:\n"
            f"- Minimal diff only; follow existing style and conventions.\n"
            f"- Do not modify unrelated files, lockfiles, or add unnecessary dependencies.\n"
            f"- Do not print long explanations or re-paste full files.\n\n"
            f"Verification:\n"
            f"- Run the project's targeted tests/lint and fix only errors introduced by this change.\n\n"
            f"Output:\n"
            f"- Short summary: files touched, command run, result."
        )

    # Chat platforms: claude, gemini, chatgpt
    return (
        f"Role: Senior engineer specializing in {domain_line}.\n"
        f"Task: {clean_goal}.\n\n"
        f"Constraints:\n"
        f"- Be concise and production-focused; skip introductory fluff.\n"
        f"- Ask at most 2 clarifying questions ONLY if a critical detail blocks implementation.\n"
        f"- Follow best practices for security, readability, and minimal complexity.\n\n"
        f"Output format:\n"
        f"1. Brief approach (3 bullets max)\n"
        f"2. Ready-to-use code or structured artifact\n"
        f"3. Quick verification checklist / edge cases to test"
    )


def optimize_prompt(raw_prompt: str, platform: str = "claude_code") -> OptimizationResult:
    """Evaluate a raw prompt, generate a platform-optimized version, and recommend skills/connectors."""
    key = platform.lower()
    if key not in PLATFORMS:
        raise ValueError(f"Unsupported platform '{platform}'. Choose one of: {', '.join(PLATFORMS)}")

    score, grade, breakdown, issues = evaluate_prompt_quality(raw_prompt)
    domains = detect_domains(raw_prompt)
    optimized = _build_optimized_prompt(raw_prompt, key, domains)

    skills: list[str] = []
    connectors: list[str] = []
    for d in domains:
        cfg = DOMAIN_SIGNALS[d]
        for s in cfg["skills"]:
            if s not in skills:
                skills.append(s)
        for c in cfg["connectors"].get(key, []):
            if c not in connectors:
                connectors.append(c)

    savings_pct = max(12, min(62, round((100 - score) * 0.65)))
    return OptimizationResult(
        platform=key,
        platform_label=PLATFORMS[key]["label"],
        score=score,
        grade=grade,
        score_breakdown=breakdown,
        issues=issues,
        detected_domains=domains,
        estimated_credit_savings_pct=savings_pct,
        optimized_prompt=optimized,
        recommended_skills=skills[:6],
        recommended_connectors=connectors[:6],
        credit_saving_tips=DEFAULT_PLATFORM_TIPS[key],
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evaluate and optimize a prompt for a target AI platform.")
    parser.add_argument("--platform", default="claude_code", choices=list(PLATFORMS.keys()))
    parser.add_argument("--prompt", required=True, help="Raw user prompt to evaluate and optimize")
    parser.add_argument("--json", action="store_true", help="Output structured JSON")
    args = parser.parse_args(argv)

    result = optimize_prompt(args.prompt, platform=args.platform)
    if args.json:
        print(json.dumps(asdict(result), indent=2, ensure_ascii=False))
        return 0

    print(f"# Prompt Optimization Report — {result.platform_label}")
    print(f"- Original Score: **{result.score}/100 (Grade {result.grade})**")
    print(f"- Estimated Credit Savings: **~{result.estimated_credit_savings_pct}%** fewer round-trip tokens")
    print(f"- Detected Domains: {', '.join(result.detected_domains)}")
    if result.issues:
        print("\n## Issues Found")
        for issue in result.issues:
            print(f"- {issue}")
    print("\n## Optimized Prompt")
    print("```markdown")
    print(result.optimized_prompt)
    print("```")
    print("\n## Recommended Skills")
    for s in result.recommended_skills:
        print(f"- {s}")
    print("\n## Recommended Connectors / MCPs")
    for c in result.recommended_connectors:
        print(f"- {c}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
