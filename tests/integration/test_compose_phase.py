"""Integration test for compose phase."""
import pytest
from pathlib import Path
from datetime import datetime, timezone
from skill_gen.models.skill import SkillType
from skill_gen.models.registry import SkillRegistry, SkillRegistryEntry, AgentFormat


def _make_registry_with_skills(n: int = 3) -> SkillRegistry:
    entries = [
        SkillRegistryEntry(
            name=f"skill-{i}",
            description=f"Skill {i}",
            skill_type=SkillType.SCRIPT_WRAPPER,
            file_path=f"/skills/skill-{i}/SKILL.md",
            validation_status="PASS",
        )
        for i in range(1, n + 1)
    ]
    return SkillRegistry(
        workspace_root="/tmp",
        generated_at=datetime.now(timezone.utc),
        agent_format=AgentFormat.VSCODE,
        skill_count=n,
        skills=entries,
    )


@pytest.mark.asyncio
async def test_compose_with_3_valid_skills():
    """compose with 3 validated skills → CompositionResult returned."""
    from skill_gen.agents.composer_agent import run_composer_agent
    from skill_gen.models.workspace_profile import WorkspaceProfile, TechStack, InvestigationStatus

    registry = _make_registry_with_skills(3)
    now = datetime.now(timezone.utc)
    profile = WorkspaceProfile(
        generated_at=now,
        last_updated_at=now,
        workspace_root="/tmp",
        tech_stack=TechStack(detection_confidence=0.9),
        investigation_status=InvestigationStatus.COMPLETE,
    )

    result = await run_composer_agent(registry, profile)
    # Stub: returns empty CompositionResult
    assert result is not None
    assert hasattr(result, "workflows")
