"""Tests for LLM-supplemented coverage wiring (D4)."""
from datetime import datetime, timezone
from unittest.mock import patch

import pytest

from skill_gen.core.coverage.assessor import assess_coverage_with_llm
from skill_gen.models.coverage import CoverageReport, CoverageGap, CoverageGapPriority
from skill_gen.models.registry import SkillRegistry, AgentFormat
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


def _empty_registry() -> SkillRegistry:
    return SkillRegistry(
        workspace_root="/tmp", generated_at=datetime.now(timezone.utc),
        agent_format=AgentFormat.VSCODE, skill_count=0,
    )


@pytest.mark.asyncio
async def test_coverage_deterministic_only_without_llm():
    """Without credentials, only deterministic gaps are reported (D4)."""
    with patch("skill_gen.utils.provider_factory.llm_available", return_value=False):
        report = await assess_coverage_with_llm(_profile(), _empty_registry(), None)
    # The one uncovered script → one deterministic HIGH gap.
    assert any(g.priority == CoverageGapPriority.HIGH for g in report.gaps)
    deterministic_count = len(report.gaps)
    assert deterministic_count >= 1


@pytest.mark.asyncio
async def test_coverage_merges_llm_gaps_deduped():
    """LLM gaps are merged; duplicates by suggested_skill_name are dropped (D4)."""
    llm_report = CoverageReport(
        run_at=datetime.now(timezone.utc),
        profile_capabilities_count=1, skills_count=0, coverage_ratio=0.0,
        gaps=[
            CoverageGap(id="llm-1", description="Missing incident workflow",
                        priority=CoverageGapPriority.MEDIUM,
                        suggested_skill_name="incident-workflow"),
            CoverageGap(id="llm-dup", description="dup",
                        priority=CoverageGapPriority.HIGH,
                        suggested_skill_name="script-build"),  # collides with deterministic
        ],
    )

    async def fake_agent(profile, registry, provider=None):
        return llm_report

    with patch("skill_gen.utils.provider_factory.llm_available", return_value=True):
        with patch(
            "skill_gen.agents.coverage_agent.run_coverage_agent", side_effect=fake_agent
        ):
            report = await assess_coverage_with_llm(_profile(), _empty_registry(), None)

    names = [g.suggested_skill_name for g in report.gaps]
    assert "incident-workflow" in names
    assert names.count("script-build") == 1  # dedupe collision with deterministic gap


@pytest.mark.asyncio
async def test_coverage_handles_none_llm_report():
    """A None LLM report (agent failure) leaves the deterministic report intact (D4)."""
    async def fake_agent(profile, registry, provider=None):
        return None

    with patch("skill_gen.utils.provider_factory.llm_available", return_value=True):
        with patch(
            "skill_gen.agents.coverage_agent.run_coverage_agent", side_effect=fake_agent
        ):
            report = await assess_coverage_with_llm(_profile(), _empty_registry(), None)

    assert report is not None
    assert len(report.gaps) >= 1
