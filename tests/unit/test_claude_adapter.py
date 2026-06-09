"""Tests for Claude output adapter."""
import pytest
from pathlib import Path
from skill_gen.core.generation.adapters.claude import ClaudeAdapter
from skill_gen.models.skill import SkillFile, SkillType


def _make_skill(name: str = "test-log", service: str | None = "api") -> SkillFile:
    return SkillFile(
        skill_type=SkillType.LOG_EXTRACTION, name=name, description="Test skill",
        service_name=service, commands=["grep -n ERROR /var/log/app.log"],
        body="# Test Skill\n\nRuns: `grep -n ERROR /var/log/app.log`",
        source_profile_ids=["log-file"],
    )


def test_claude_output_path_with_service(tmp_path):
    adapter = ClaudeAdapter()
    skill = _make_skill(name="test-log", service="api")
    out_path = adapter.get_output_path(skill, tmp_path)
    assert str(out_path).replace("\\", "/").endswith(".claude/skills/api/test-log/SKILL.md")


def test_claude_output_path_no_service(tmp_path):
    adapter = ClaudeAdapter()
    skill = _make_skill(name="test-log", service=None)
    out_path = adapter.get_output_path(skill, tmp_path)
    assert str(out_path).replace("\\", "/").endswith(".claude/skills/test-log/SKILL.md")


def test_claude_write_creates_file(tmp_path):
    adapter = ClaudeAdapter()
    skill = _make_skill()
    adapter.write_skill(skill, tmp_path)
    out_path = adapter.get_output_path(skill, tmp_path)
    assert out_path.exists()


def test_claude_registry_path(tmp_path):
    adapter = ClaudeAdapter()
    registry_path = adapter.get_registry_path(tmp_path)
    assert str(registry_path).replace("\\", "/").endswith(".claude/skills/skill-registry.json")
