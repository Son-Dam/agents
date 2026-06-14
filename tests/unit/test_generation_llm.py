"""Tests for LLM-supplemented skill generation wiring (D3)."""
from datetime import datetime, timezone
from unittest.mock import patch

import pytest

from skill_gen.core.generation.generator import generate_skills_with_llm
from skill_gen.models.agent_contracts import GenerationResult
from skill_gen.models.skill import SkillFile, SkillType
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
            ScriptEntry(id="s1", source="Makefile", name="build",
                        command="make build", purpose="Build it"),
        ],
    )


@pytest.mark.asyncio
async def test_generate_deterministic_only_without_llm():
    """Without credentials, only deterministic skills are produced (D3)."""
    with patch("skill_gen.utils.provider_factory.llm_available", return_value=False):
        skills = await generate_skills_with_llm(_profile(), None)
    # One script → one deterministic skill, no LLM additions.
    assert all(s.skill_type == SkillType.SCRIPT_WRAPPER for s in skills)
    assert len(skills) == 1


@pytest.mark.asyncio
async def test_generate_appends_llm_skills_deduped():
    """LLM skills are appended; duplicates (by name) are dropped (D3)."""
    extra = SkillFile(
        skill_type=SkillType.SCRIPT_WRAPPER, name="llm-extra-skill",
        description="An LLM-found capability", commands=["echo extra"],
        body="# extra\n```bash\necho extra\n```",
    )
    dup = SkillFile(
        skill_type=SkillType.SCRIPT_WRAPPER, name="script-build",
        description="Duplicate of deterministic", commands=["make build"],
        body="# dup\n```bash\nmake build\n```",
    )

    async def fake_agent(profile, provider=None):
        return GenerationResult(skills=[extra, dup])

    with patch("skill_gen.utils.provider_factory.llm_available", return_value=True):
        with patch(
            "skill_gen.agents.generation_agent.run_generation_agent", side_effect=fake_agent
        ):
            skills = await generate_skills_with_llm(_profile(), None)

    names = [s.name for s in skills]
    assert "llm-extra-skill" in names
    # The deterministic script skill is named "script-build"; the dup must not double it.
    assert names.count("script-build") == 1
