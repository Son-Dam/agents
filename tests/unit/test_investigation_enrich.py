"""Tests for LLM enrichment wiring of the investigation agent (D1)."""
from datetime import datetime, timezone
from unittest.mock import patch

import pytest

from skill_gen.core.investigation import analyzer
from skill_gen.models.agent_contracts import InvestigationResult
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


@pytest.mark.asyncio
async def test_enrich_noop_when_llm_unavailable():
    """Without credentials, the profile is returned unchanged and the agent is not called."""
    with patch.object(analyzer, "_run_analysis"):
        with patch("skill_gen.utils.provider_factory.llm_available", return_value=False):
            result = await analyzer.enrich_profile_with_llm(_profile(), None)
    assert result.existing_scripts[0].purpose is None
    assert result.notes == []


@pytest.mark.asyncio
async def test_enrich_merges_agent_output():
    """LLM-inferred purposes + notes are merged into the profile (D1)."""
    agent_result = InvestigationResult(
        inferred_script_purposes={"s1": "Builds the project"},
        tech_stack_notes=["monorepo with shared libs"],
        inferred_service_boundaries=["payments"],
    )

    async def fake_agent(profile, provider=None):
        return agent_result

    with patch("skill_gen.utils.provider_factory.llm_available", return_value=True):
        with patch(
            "skill_gen.agents.investigation_agent.run_investigation_agent",
            side_effect=fake_agent,
        ):
            result = await analyzer.enrich_profile_with_llm(_profile(), None)

    assert result.existing_scripts[0].purpose == "Builds the project"
    assert "monorepo with shared libs" in result.notes
    assert any("payments" in n for n in result.notes)


@pytest.mark.asyncio
async def test_enrich_does_not_overwrite_existing_purpose():
    """A script that already has a purpose is not overwritten by the LLM."""
    profile = _profile()
    profile.existing_scripts[0].purpose = "Original purpose"
    agent_result = InvestigationResult(inferred_script_purposes={"s1": "LLM purpose"})

    async def fake_agent(p, provider=None):
        return agent_result

    with patch("skill_gen.utils.provider_factory.llm_available", return_value=True):
        with patch(
            "skill_gen.agents.investigation_agent.run_investigation_agent",
            side_effect=fake_agent,
        ):
            result = await analyzer.enrich_profile_with_llm(profile, None)

    assert result.existing_scripts[0].purpose == "Original purpose"
