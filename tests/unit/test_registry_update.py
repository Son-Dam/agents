"""Tests for post-refinement registry updater (FR-030)."""
import pytest
from skill_gen.models.critique import RefinementHistory, CritiqueIssue, CritiqueIssueType
from skill_gen.models.registry import SkillRegistry, SkillRegistryEntry, AgentFormat, SkillType
from skill_gen.core.refinement.registry_updater import update_registry_from_history
from datetime import datetime, timezone


def _make_registry(*names: str) -> SkillRegistry:
    entries = [
        SkillRegistryEntry(name=n, description=f"Skill {n}", skill_type=SkillType.SCRIPT_WRAPPER,
                           file_path=f"/skills/{n}/SKILL.md")
        for n in names
    ]
    return SkillRegistry(
        workspace_root="/tmp", generated_at=datetime.now(timezone.utc),
        agent_format=AgentFormat.VSCODE, skill_count=len(entries), skills=entries,
    )


def test_updates_refinement_iterations():
    registry = _make_registry("skill-a", "skill-b")
    history = [RefinementHistory(skill_name="skill-a", total_iterations=2)]
    updated = update_registry_from_history(registry, history)
    entry = next(e for e in updated.skills if e.name == "skill-a")
    assert entry.refinement_iterations == 2


def test_updates_validation_warnings_from_remaining_issues():
    registry = _make_registry("skill-a")
    remaining = [CritiqueIssue(skill_name="skill-a", issue_type=CritiqueIssueType.DESCRIPTION_VAGUE,
                                description="Still vague", suggested_fix="Fix it", severity="should_fix")]
    history = [RefinementHistory(skill_name="skill-a", total_iterations=1, remaining_issues=remaining)]
    updated = update_registry_from_history(registry, history)
    entry = next(e for e in updated.skills if e.name == "skill-a")
    assert len(entry.validation_warnings) >= 1


def test_unaffected_skills_unchanged():
    registry = _make_registry("skill-a", "skill-b")
    history = [RefinementHistory(skill_name="skill-a", total_iterations=1)]
    updated = update_registry_from_history(registry, history)
    entry_b = next(e for e in updated.skills if e.name == "skill-b")
    assert entry_b.refinement_iterations == 0
