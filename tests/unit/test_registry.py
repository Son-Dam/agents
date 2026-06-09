"""Tests for registry builder."""
import pytest
from datetime import datetime, timezone
from pathlib import Path
from skill_gen.core.generation.registry import build_registry, write_registry
from skill_gen.models.skill import SkillFile, SkillType
from skill_gen.models.registry import AgentFormat, SkillRegistry


def _make_skill(name: str, skill_type: SkillType = SkillType.SCRIPT_WRAPPER) -> SkillFile:
    return SkillFile(
        skill_type=skill_type, name=name, description=f"Skill: {name}",
        commands=[f"echo {name}"],
        body=f"# {name}\n\nRuns: `echo {name}`",
        source_profile_ids=[f"src-{name}"],
    )


def test_build_registry_lists_all_skills():
    skills = [_make_skill("a"), _make_skill("b"), _make_skill("c")]
    registry = build_registry(skills, workspace_root="/tmp/repo",
                               agent_format=AgentFormat.VSCODE, output_root=Path("/tmp/skills"))
    assert registry.skill_count == 3
    assert len(registry.skills) == 3


def test_registry_entry_defaults_to_pass():
    skills = [_make_skill("test-skill")]
    registry = build_registry(skills, workspace_root="/tmp/repo",
                               agent_format=AgentFormat.VSCODE, output_root=Path("/tmp/skills"))
    entry = registry.skills[0]
    assert entry.validation_status == "PASS"


def test_registry_searchable_by_skill_type():
    skills = [_make_skill("s1", SkillType.LOG_EXTRACTION), _make_skill("s2", SkillType.DB_QUERY)]
    registry = build_registry(skills, workspace_root="/tmp/repo",
                               agent_format=AgentFormat.VSCODE, output_root=Path("/tmp/skills"))
    log_skills = [e for e in registry.skills if e.skill_type == SkillType.LOG_EXTRACTION]
    assert len(log_skills) == 1
    assert log_skills[0].name == "s1"


def test_write_registry_creates_json_and_md(tmp_path):
    skills = [_make_skill("test-skill")]
    from skill_gen.core.generation.adapters.vscode import VSCodeAdapter
    adapter = VSCodeAdapter()
    registry = build_registry(skills, workspace_root=str(tmp_path),
                               agent_format=AgentFormat.VSCODE, output_root=tmp_path)
    write_registry(registry, adapter, tmp_path)
    json_path = adapter.get_registry_path(tmp_path)
    assert json_path.exists()
    md_path = json_path.with_suffix(".md")
    assert md_path.exists()
