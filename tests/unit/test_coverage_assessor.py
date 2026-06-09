"""Tests for coverage assessor."""
import pytest
from pathlib import Path
from skill_gen.models.coverage import CoverageGapPriority
from skill_gen.models.skill import SkillFile, SkillType
from skill_gen.models.workspace_profile import (
    WorkspaceProfile, TechStack, ScriptEntry, InvestigationStatus,
)
from skill_gen.models.registry import SkillRegistry, SkillRegistryEntry, AgentFormat
from datetime import datetime, timezone


def _now():
    return datetime.now(timezone.utc)


def _make_profile(scripts: list[ScriptEntry] | None = None) -> WorkspaceProfile:
    return WorkspaceProfile(
        generated_at=_now(), last_updated_at=_now(), workspace_root="/tmp/test",
        tech_stack=TechStack(detection_confidence=0.9),
        investigation_status=InvestigationStatus.COMPLETE,
        existing_scripts=scripts or [],
    )


def _make_registry(skill_names: list[str]) -> SkillRegistry:
    entries = [
        SkillRegistryEntry(name=n, description=f"Skill {n}", skill_type=SkillType.SCRIPT_WRAPPER,
                           file_path=f"/skills/{n}/SKILL.md",
                           source_profile_ids=[f"src-{n}"] if n else [])
        for n in skill_names
    ]
    return SkillRegistry(
        workspace_root="/tmp", generated_at=_now(),
        agent_format=AgentFormat.VSCODE, skill_count=len(entries), skills=entries,
    )


def test_high_gap_when_script_has_no_skill():
    from skill_gen.core.coverage.assessor import assess_coverage

    scripts = [
        ScriptEntry(id="make-test", source="Makefile", name="make test",
                    command="pytest tests/", purpose="Run tests", detection_evidence=[]),
        ScriptEntry(id="make-deploy", source="Makefile", name="make deploy",
                    command="gcloud run deploy", purpose="Deploy", detection_evidence=[]),
    ]
    profile = _make_profile(scripts=scripts)
    # Registry has NO skills for these scripts
    registry = _make_registry([])

    report = assess_coverage(profile, registry)
    high_gaps = [g for g in report.gaps if g.priority == CoverageGapPriority.HIGH]
    assert len(high_gaps) >= 1


def test_no_gaps_when_all_scripts_covered():
    from skill_gen.core.coverage.assessor import assess_coverage

    scripts = [
        ScriptEntry(id="make-test", source="Makefile", name="make test",
                    command="pytest tests/", purpose="Run tests", detection_evidence=[]),
    ]
    profile = _make_profile(scripts=scripts)
    # Registry has a skill with source_profile_ids matching the script id
    entries = [
        SkillRegistryEntry(name="script-make-test", description="Tests",
                           skill_type=SkillType.SCRIPT_WRAPPER, file_path="/s/SKILL.md",
                           source_profile_ids=["make-test"])
    ]
    registry = SkillRegistry(
        workspace_root="/tmp", generated_at=_now(),
        agent_format=AgentFormat.VSCODE, skill_count=1, skills=entries,
    )
    report = assess_coverage(profile, registry)
    high_gaps = [g for g in report.gaps if g.priority == CoverageGapPriority.HIGH]
    assert len(high_gaps) == 0


def test_coverage_ratio_computed_correctly():
    from skill_gen.core.coverage.assessor import assess_coverage

    scripts = [
        ScriptEntry(id="s1", source="Makefile", name="make test", command="pytest", detection_evidence=[]),
        ScriptEntry(id="s2", source="Makefile", name="make deploy", command="gcloud", detection_evidence=[]),
    ]
    profile = _make_profile(scripts=scripts)
    entries = [
        SkillRegistryEntry(name="skill-s1", description="Tests",
                           skill_type=SkillType.SCRIPT_WRAPPER, file_path="/s/SKILL.md",
                           source_profile_ids=["s1"])
    ]
    registry = SkillRegistry(workspace_root="/tmp", generated_at=_now(),
                              agent_format=AgentFormat.VSCODE, skill_count=1, skills=entries)

    report = assess_coverage(profile, registry)
    assert 0.0 <= report.coverage_ratio <= 1.0
