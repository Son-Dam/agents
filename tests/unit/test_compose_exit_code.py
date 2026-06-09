"""Tests for skill-gen compose exit code 5 when < 2 valid skills."""
import json
import pytest
from typer.testing import CliRunner
from skill_gen.cli.app import app


runner = CliRunner()


def test_compose_exits_5_when_less_than_2_valid_skills(tmp_path):
    """Exit code 5 when registry has < 2 skills with validation_status != 'ERROR'."""
    # Create a profile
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

    # Create empty skills dir
    skills_dir = tmp_path / "skills"
    skills_dir.mkdir()

    result = runner.invoke(app, ["compose", str(skills_dir), "--profile", str(profile_path)])
    assert result.exit_code == 5
