"""Tests for FR-039 ERROR-blocked re-generation (E1)."""
from datetime import datetime, timezone
from unittest.mock import patch

import pytest

from skill_gen.core.coverage import assessor
from skill_gen.models.registry import SkillRegistry, SkillRegistryEntry, AgentFormat, SkillType
from skill_gen.models.validation import (
    ValidationResult, ValidationIssue, ValidationSeverity, ValidationIssueType,
)
from skill_gen.models.workspace_profile import (
    WorkspaceProfile, TechStack, InvestigationStatus, ScriptEntry,
)


def _profile() -> WorkspaceProfile:
    now = datetime.now(timezone.utc)
    return WorkspaceProfile(
        generated_at=now, last_updated_at=now, workspace_root="/tmp/test",
        tech_stack=TechStack(detection_confidence=0.9),
        investigation_status=InvestigationStatus.COMPLETE,
        existing_scripts=[
            ScriptEntry(id="s1", source="Makefile", name="build", command="make build"),
        ],
    )


def _registry_with_error(skill_name: str) -> SkillRegistry:
    return SkillRegistry(
        workspace_root="/tmp", generated_at=datetime.now(timezone.utc),
        agent_format=AgentFormat.VSCODE, skill_count=1,
        skills=[
            SkillRegistryEntry(
                name=skill_name, description="x", skill_type=SkillType.SCRIPT_WRAPPER,
                file_path=f"/skills/{skill_name}/SKILL.md", validation_status="ERROR",
            )
        ],
    )


@pytest.mark.asyncio
async def test_still_failing_marks_generation_failed(tmp_path):
    """A re-generated skill that still ERRORs is marked generation_status=FAILED (E1)."""
    # The deterministic generator names the script skill "script-build".
    registry = _registry_with_error("script-build")

    fail_result = ValidationResult(
        overall="FAIL",
        issues=[ValidationIssue(
            issue_type=ValidationIssueType.PATH_NOT_FOUND,
            severity=ValidationSeverity.ERROR, skill_name="script-build",
            field="commands", message="still bad",
        )],
        skills_checked=1,
    )

    async def fake_validate(skills, profile=None, workspace_root=None):
        return fail_result

    with patch("skill_gen.utils.provider_factory.llm_available", return_value=False):
        with patch("skill_gen.core.validation.static_validator.validate_skills", side_effect=fake_validate):
            updated = await assessor.regenerate_blocked_skills(registry, _profile(), tmp_path)

    entry = updated.skills[0]
    assert entry.generation_status == "FAILED"


@pytest.mark.asyncio
async def test_recovered_skill_upgraded_to_pass(tmp_path):
    """A re-generated skill that now passes is upgraded to PASS (E1)."""
    registry = _registry_with_error("script-build")

    pass_result = ValidationResult(overall="PASS", issues=[], skills_checked=1)

    async def fake_validate(skills, profile=None, workspace_root=None):
        return pass_result

    with patch("skill_gen.utils.provider_factory.llm_available", return_value=False):
        with patch("skill_gen.core.validation.static_validator.validate_skills", side_effect=fake_validate):
            updated = await assessor.regenerate_blocked_skills(registry, _profile(), tmp_path)

    entry = updated.skills[0]
    assert entry.validation_status == "PASS"
    assert entry.generation_status == "ok"


@pytest.mark.asyncio
async def test_unregeneratable_skill_marked_failed(tmp_path):
    """An ERROR entry with no matching regenerated skill is marked FAILED (E1)."""
    registry = _registry_with_error("orphan-skill")  # no profile entity produces this

    with patch("skill_gen.utils.provider_factory.llm_available", return_value=False):
        updated = await assessor.regenerate_blocked_skills(registry, _profile(), tmp_path)

    entry = updated.skills[0]
    assert entry.generation_status == "FAILED"


@pytest.mark.asyncio
async def test_no_error_entries_returns_unchanged(tmp_path):
    """When nothing is ERROR-blocked, the registry is returned unchanged (E1)."""
    registry = SkillRegistry(
        workspace_root="/tmp", generated_at=datetime.now(timezone.utc),
        agent_format=AgentFormat.VSCODE, skill_count=1,
        skills=[SkillRegistryEntry(
            name="script-build", description="x", skill_type=SkillType.SCRIPT_WRAPPER,
            file_path="/skills/script-build/SKILL.md", validation_status="PASS",
        )],
    )
    updated = await assessor.regenerate_blocked_skills(registry, _profile(), tmp_path)
    assert updated.skills[0].generation_status == "ok"
