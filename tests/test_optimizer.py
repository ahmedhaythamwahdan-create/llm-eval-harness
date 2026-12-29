"""Pytest suite for the platform-aware Prompt Optimizer."""
from harness.optimizer import PLATFORMS, main, optimize_prompt


def test_vague_prompt_scores_low_and_gets_optimized():
    res = optimize_prompt("please build an awesome web app with supabase database", platform="claude_code")
    assert res.platform == "claude_code"
    assert res.score < 70
    assert res.estimated_credit_savings_pct >= 20
    assert "database" in res.detected_domains
    assert "frontend" in res.detected_domains
    assert "Supabase MCP" in res.recommended_connectors
    assert "## Verification" in res.optimized_prompt


def test_all_platforms_supported():
    for key in PLATFORMS:
        res = optimize_prompt("Implement FastAPI endpoint in app/main.py with pytest checks.", platform=key)
        assert res.platform_label == PLATFORMS[key]["label"]
        assert len(res.optimized_prompt) > 40
        assert len(res.recommended_skills) >= 1
        assert len(res.recommended_connectors) >= 1


def test_cli_json_output(capsys):
    code = main(["--platform", "antigravity", "--prompt", "Build a React dashboard using Cloudflare Workers", "--json"])
    assert code == 0
    out = capsys.readouterr().out
    assert "Google Antigravity" in out
    assert "cloudflare" in out
