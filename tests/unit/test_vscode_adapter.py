"""Tests for VS Code output adapter."""
import pytest
from pathlib import Path
from skill_gen.core.generation.adapters.vscode import VSCodeAdapter
from skill_gen.models.skill import SkillFile, SkillType


def _make_skill(name: str = "test-log", service: str | None = "api",
                skill_type: SkillType = SkillType.LOG_EXTRACTION) -> SkillFile:
    return SkillFile(
        skill_type=skill_type, name=name, description="Test skill",
        service_name=service, commands=["grep -n ERROR /var/log/app.log"],
        body="# Test Skill\n\nRuns: `grep -n ERROR /var/log/app.log`",
        source_profile_ids=["log-file"],
    )


def test_vscode_output_path_with_service(tmp_path):
    adapter = VSCodeAdapter()
    skill = _make_skill(name="test-log", service="api")
    out_path = adapter.get_output_path(skill, tmp_path)
    assert str(out_path).replace("\\", "/").endswith(".github/skills/api/test-log/SKILL.md")


def test_vscode_output_path_no_service(tmp_path):
    adapter = VSCodeAdapter()
    skill = _make_skill(name="test-log", service=None)
    out_path = adapter.get_output_path(skill, tmp_path)
    assert str(out_path).replace("\\", "/").endswith(".github/skills/test-log/SKILL.md")


def test_vscode_write_creates_file(tmp_path):
    adapter = VSCodeAdapter()
    skill = _make_skill()
    adapter.write_skill(skill, tmp_path)
    out_path = adapter.get_output_path(skill, tmp_path)
    assert out_path.exists()


def test_vscode_frontmatter_fields(tmp_path):
    adapter = VSCodeAdapter()
    skill = _make_skill(name="my-log-skill")
    adapter.write_skill(skill, tmp_path)
    content = adapter.get_output_path(skill, tmp_path).read_text()
    assert "name:" in content
    assert "description:" in content


def test_vscode_registry_path(tmp_path):
    adapter = VSCodeAdapter()
    registry_path = adapter.get_registry_path(tmp_path)
    assert str(registry_path).replace("\\", "/").endswith(".github/skills/skill-registry.json")
