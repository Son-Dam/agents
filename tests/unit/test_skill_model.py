"""Tests for SkillFile and related output models."""
import pytest
from skill_gen.models.skill import (
    SkillFile, SkillInput, SkillOutput, CredentialRef, SkillType,
)


def test_valid_skill_construction():
    skill = SkillFile(
        skill_type=SkillType.LOG_EXTRACTION,
        name="extract-app-errors",
        description="Extracts ERROR lines from /var/log/app.log",
        commands=["grep -n 'ERROR' /var/log/app.log | tail -100"],
        body="## Extract App Errors\n\nRun to get last 100 errors.",
    )
    assert skill.name == "extract-app-errors"
    assert skill.inputs == []
    assert skill.credential_refs == []


def test_skill_commands_no_placeholder_validator_raises():
    """FR-025d: commands must NOT contain {{...}} placeholders."""
    with pytest.raises(ValueError, match=r"\{\{"):
        SkillFile(
            skill_type=SkillType.DB_QUERY,
            name="query-users",
            description="Query users table",
            commands=["psql -c 'SELECT * FROM users' {{DB_URL}}"],
            body="## Query",
        )


def test_credential_ref_placeholder():
    ref = CredentialRef(
        placeholder="DB_PASSWORD",
        source="env var DATABASE_URL",
    )
    assert ref.required is True
    assert ref.placeholder == "DB_PASSWORD"
