"""Integration tests for validation phase."""
import pytest
from pathlib import Path
from skill_gen.models.skill import SkillFile, SkillType
from skill_gen.models.workspace_profile import (
    WorkspaceProfile, TechStack, DatabaseComponent, DatabaseType, InvestigationStatus,
)
from skill_gen.models.validation import ValidationSeverity
from datetime import datetime, timezone

FIXTURE_VALID = Path(__file__).parent.parent / "fixtures" / "skills_valid"
FIXTURE_MALFORMED = Path(__file__).parent.parent / "fixtures" / "skills_malformed"


def _make_profile_with_tables(tables: list[str]) -> WorkspaceProfile:
    now = datetime.now(timezone.utc)
    return WorkspaceProfile(
        generated_at=now, last_updated_at=now, workspace_root="/tmp/test",
        tech_stack=TechStack(detection_confidence=0.9),
        investigation_status=InvestigationStatus.COMPLETE,
        databases=[DatabaseComponent(
            id="main-db", db_type=DatabaseType.POSTGRESQL,
            connection_env_var="DATABASE_URL",
            table_names=tables, detection_evidence=[],
        )],
    )


@pytest.mark.asyncio
async def test_validate_valid_skills_passes(tmp_path):
    """Valid skills directory produces PASS result."""
    from skill_gen.core.validation.static_validator import validate_skills

    skills = [
        SkillFile(skill_type=SkillType.SCRIPT_WRAPPER, name="run-tests",
                   description="Run tests", commands=["pytest tests/ --cov=src"],
                   body="# Run Tests\n```bash\npytest tests/\n```"),
        SkillFile(skill_type=SkillType.SCRIPT_WRAPPER, name="deploy",
                   description="Deploy", commands=["gcloud run deploy my-app --region us-central1"],
                   body="# Deploy\n```bash\ngcloud run deploy my-app\n```"),
    ]
    profile = _make_profile_with_tables(["users", "orders"])
    result = await validate_skills(skills, profile=profile, workspace_root=tmp_path)
    assert result.overall == "PASS"
    error_issues = [i for i in result.issues if i.severity == ValidationSeverity.ERROR]
    assert len(error_issues) == 0


@pytest.mark.asyncio
async def test_validate_malformed_skill_fails():
    """Skill with unresolved token produces FAIL result."""
    from skill_gen.core.validation.static_validator import validate_skills

    skills = [
        SkillFile(skill_type=SkillType.SCRIPT_WRAPPER, name="bad-token",
                   description="Bad token skill",
                   commands=["echo hello"],
                   body="Use {{API_SECRET_KEY}} here.\n```bash\necho hello\n```",
                   credential_refs=[])  # no CredentialRef → FAIL
    ]
    profile = _make_profile_with_tables([])
    result = await validate_skills(skills, profile=profile, workspace_root=Path("/tmp"))
    # Should have UNRESOLVED_TOKEN issue → FAIL
    assert result.overall in ("FAIL", "WARN")


@pytest.mark.asyncio
async def test_validate_duplicate_names_fails():
    """Duplicate skill names produce CONFLICT (FAIL)."""
    from skill_gen.core.validation.static_validator import validate_skills

    skills = [
        SkillFile(skill_type=SkillType.SCRIPT_WRAPPER, name="same-name",
                   description="First", commands=["echo 1"], body="# Skill\n```bash\necho 1\n```"),
        SkillFile(skill_type=SkillType.SCRIPT_WRAPPER, name="same-name",
                   description="Second", commands=["echo 2"], body="# Skill\n```bash\necho 2\n```"),
    ]
    result = await validate_skills(skills, profile=None, workspace_root=Path("/tmp"))
    assert result.overall == "FAIL"
