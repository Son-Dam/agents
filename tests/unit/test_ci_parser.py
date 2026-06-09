"""Tests for ci_parser — extracts commands from CI/CD pipelines and Makefiles."""
import pytest
from pathlib import Path
from skill_gen.core.investigation.parsers.ci_parser import (
    parse_github_actions, parse_makefile,
)
from skill_gen.models.workspace_profile import ScriptEntry

FIXTURES = Path(__file__).parent.parent / "fixtures" / "sample_repo"


def test_parse_github_actions_extracts_run_steps():
    scripts = parse_github_actions(FIXTURES / ".github" / "workflows" / "ci.yml")
    commands = [s.command for s in scripts]
    assert any("pytest" in cmd for cmd in commands)
    assert any("ruff" in cmd or "lint" in cmd.lower() for cmd in commands)


def test_parse_makefile_extracts_targets():
    scripts = parse_makefile(FIXTURES / "Makefile")
    names = [s.name for s in scripts]
    assert any("test" in n for n in names)
    assert any("deploy" in n for n in names)
    assert any("migrate" in n for n in names)


def test_parse_makefile_preserves_commands():
    scripts = parse_makefile(FIXTURES / "Makefile")
    deploy = next((s for s in scripts if "deploy" in s.name), None)
    assert deploy is not None
    assert "gcloud" in deploy.command


def test_parse_missing_ci_returns_empty():
    result = parse_github_actions(Path("/nonexistent/ci.yml"))
    assert result == []
