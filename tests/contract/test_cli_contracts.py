"""Contract tests for CLI subcommands — exit codes and output structure."""
import json
import pytest
from pathlib import Path
from typer.testing import CliRunner
from skill_gen.cli.app import app


runner = CliRunner()


def test_investigate_exits_2_on_nonexistent_path():
    result = runner.invoke(app, ["investigate", "/absolutely/nonexistent/path/that/does/not/exist"])
    assert result.exit_code == 2


def test_interview_exits_2_on_nonexistent_profile():
    result = runner.invoke(app, ["interview", "/nonexistent/profile.json"])
    assert result.exit_code == 2


def test_generate_exits_2_on_nonexistent_profile():
    result = runner.invoke(app, ["generate", "/nonexistent/profile.json"])
    assert result.exit_code == 2


def test_validate_exits_2_on_nonexistent_dir():
    result = runner.invoke(app, ["validate", "/nonexistent/skills/"])
    assert result.exit_code == 2


def test_coverage_exits_2_on_nonexistent_profile():
    result = runner.invoke(app, ["coverage", "/nonexistent/profile.json", "--skills-dir", "/tmp"])
    assert result.exit_code == 2


def test_apply_exits_2_on_nonexistent_input():
    result = runner.invoke(app, ["apply", "/nonexistent/SKILL.md"])
    assert result.exit_code == 2


def test_compose_exits_5_when_no_registry(tmp_path):
    profile_path = tmp_path / "profile.json"
    profile_data = {
        "schema_version": "1.0",
        "generated_at": "2024-01-15T10:00:00Z",
        "last_updated_at": "2024-01-15T10:00:00Z",
        "workspace_root": str(tmp_path),
        "tech_stack": {
            "languages": [],
            "frameworks": [],
            "runtimes": [],
            "package_managers": [],
            "detection_confidence": 0.0,
        },
        "gaps": [],
        "interview_answers": [],
        "services": [],
        "databases": [],
        "log_sources": [],
        "cloud_providers": [],
        "existing_scripts": [],
        "investigation_status": "complete",
        "notes": [],
    }
    profile_path.write_text(json.dumps(profile_data))
    skills_dir = tmp_path / "skills"
    skills_dir.mkdir()
    result = runner.invoke(app, ["compose", str(skills_dir), "--profile", str(profile_path)])
    assert result.exit_code == 5
