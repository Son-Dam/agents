"""Tests for SkillRegistry and SkillRegistryEntry."""
import pytest
from datetime import datetime, timezone
from skill_gen.models.registry import SkillRegistry, SkillRegistryEntry, AgentFormat
from skill_gen.models.skill import SkillType


def test_skill_registry_construction():
    registry = SkillRegistry(
        workspace_root="/tmp/repo",
        generated_at=datetime.now(timezone.utc),
        agent_format=AgentFormat.VSCODE,
        skill_count=0,
        skills=[],
    )
    assert registry.schema_version == "1.0"
    assert registry.skills == []


def test_skill_registry_entry_defaults():
    entry = SkillRegistryEntry(
        name="extract-errors",
        description="Extracts errors",
        skill_type=SkillType.LOG_EXTRACTION,
        file_path=".github/skills/extract-errors/SKILL.md",
        inputs=[],
        outputs=[],
        triggers=["extract errors", "show errors"],
        has_credentials=False,
    )
    assert entry.validation_status == "PASS"
    assert entry.validation_warnings == []
    assert entry.refinement_iterations == 0


def test_agent_format_enum():
    assert AgentFormat.VSCODE == "vscode"
    assert AgentFormat.CLAUDE == "claude"
