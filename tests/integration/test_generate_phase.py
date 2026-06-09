"""Integration test for generation phase."""
import json
import pytest
from pathlib import Path
from skill_gen.models.workspace_profile import WorkspaceProfile

FIXTURE_DIR = Path(__file__).parent.parent / "fixtures" / "profiles"


def test_generate_complete_profile_vscode(tmp_path):
    """Full generation on complete.json → SKILL.md files + valid registry."""
    from skill_gen.core.generation.generator import generate_skills_from_profile
    from skill_gen.core.generation.adapters.vscode import VSCodeAdapter
    from skill_gen.core.generation.registry import build_registry, write_registry
    from skill_gen.models.registry import AgentFormat

    profile = WorkspaceProfile.model_validate_json(
        (FIXTURE_DIR / "complete.json").read_text()
    )

    skills = generate_skills_from_profile(profile)
    assert len(skills) > 0, "Expected skills from complete profile"

    adapter = VSCodeAdapter()
    for skill in skills:
        adapter.write_skill(skill, tmp_path)
        out_path = adapter.get_output_path(skill, tmp_path)
        assert out_path.exists(), f"Expected {out_path}"

    registry = build_registry(skills, workspace_root=str(tmp_path),
                               agent_format=AgentFormat.VSCODE, output_root=tmp_path)
    write_registry(registry, adapter, tmp_path)

    registry_path = adapter.get_registry_path(tmp_path)
    assert registry_path.exists()

    registry_data = json.loads(registry_path.read_text())
    assert registry_data["skill_count"] == len(skills)
    assert len(registry_data["skills"]) == len(skills)


def test_no_placeholders_in_commands(tmp_path):
    """No {{...}} patterns in any generated skill commands."""
    from skill_gen.core.generation.generator import generate_skills_from_profile

    profile = WorkspaceProfile.model_validate_json(
        (FIXTURE_DIR / "complete.json").read_text()
    )
    skills = generate_skills_from_profile(profile)

    for skill in skills:
        for cmd in skill.commands:
            assert "{{" not in cmd, f"Found placeholder in skill '{skill.name}' command: {cmd!r}"


def test_empty_profile_generates_no_skills(tmp_path):
    """Empty profile produces no skills."""
    from skill_gen.core.generation.generator import generate_skills_from_profile

    profile = WorkspaceProfile.model_validate_json(
        (FIXTURE_DIR / "no-capabilities.json").read_text()
    )
    skills = generate_skills_from_profile(profile)
    assert skills == []
