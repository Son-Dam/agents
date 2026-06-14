"""Integration tests for the `run` pipeline orchestrator (C3 workflow
persistence + C4 --from-phase resumption)."""
import json
from pathlib import Path

import pytest

from skill_gen.cli.run import _run_pipeline
from skill_gen.core.generation.adapters.vscode import VSCodeAdapter
from skill_gen.core.generation.generator import generate_skills_from_profile
from skill_gen.core.generation.registry import build_registry, write_registry
from skill_gen.models.registry import AgentFormat
from skill_gen.models.workspace_profile import WorkspaceProfile

FIXTURE_DIR = Path(__file__).parent.parent / "fixtures" / "profiles"


def _seed_workspace(tmp_path: Path) -> WorkspaceProfile:
    """Generate skills + registry on disk so later phases can resume."""
    profile = WorkspaceProfile.model_validate_json(
        (FIXTURE_DIR / "complete.json").read_text()
    )
    (tmp_path / "workspace-profile.json").write_text(profile.model_dump_json(indent=2))

    adapter = VSCodeAdapter()
    skills = generate_skills_from_profile(profile)
    for skill in skills:
        adapter.write_skill(skill, tmp_path)
    registry = build_registry(
        skills, workspace_root=str(tmp_path),
        agent_format=AgentFormat.VSCODE, output_root=tmp_path,
    )
    write_registry(registry, adapter, tmp_path)
    return profile


@pytest.mark.asyncio
async def test_resume_from_coverage_does_not_crash(tmp_path):
    """--from-phase coverage reconstructs skills/registry/adapter (C4)."""
    _seed_workspace(tmp_path)

    # Previously raised NameError/UnboundLocalError on `registry`/`skills`/`adapter`.
    await _run_pipeline(
        path=tmp_path, fmt="vscode", non_interactive=True, merge=False,
        skip_compose=True, max_refine_iterations=1,
        from_phase="coverage", provider="github_models",
    )

    # Registry remains intact on disk.
    registry_path = VSCodeAdapter().get_registry_path(tmp_path)
    assert registry_path.exists()


@pytest.mark.asyncio
async def test_resume_from_refine_does_not_crash(tmp_path):
    """--from-phase refine derives `allowed` from the loaded registry (C4)."""
    _seed_workspace(tmp_path)

    await _run_pipeline(
        path=tmp_path, fmt="vscode", non_interactive=True, merge=False,
        skip_compose=True, max_refine_iterations=1,
        from_phase="refine", provider="github_models",
    )

    assert VSCodeAdapter().get_registry_path(tmp_path).exists()


@pytest.mark.asyncio
async def test_compose_persists_workflows(tmp_path, monkeypatch):
    """Composed workflows are written to disk AND added to the registry (C3)."""
    _seed_workspace(tmp_path)

    from skill_gen.models.agent_contracts import CompositionResult
    from skill_gen.models.skill import SkillFile, SkillType

    workflow = SkillFile(
        skill_type=SkillType.WORKFLOW,
        name="workflow-deploy-and-verify",
        description="Deploy then verify health",
        commands=["echo deploy", "echo verify"],
        body="# Deploy & verify\n```bash\necho deploy\necho verify\n```",
    )

    async def fake_composer(registry, profile, provider=None):
        return CompositionResult(workflows=[workflow])

    monkeypatch.setattr(
        "skill_gen.agents.composer_agent.run_composer_agent", fake_composer
    )

    await _run_pipeline(
        path=tmp_path, fmt="vscode", non_interactive=True, merge=False,
        skip_compose=False, max_refine_iterations=1,
        from_phase="compose", provider="github_models",
    )

    adapter = VSCodeAdapter()
    # Workflow SKILL.md file written.
    workflow_path = adapter.get_output_path(workflow, tmp_path)
    assert workflow_path.exists(), f"Expected workflow file at {workflow_path}"

    # Workflow entry added to the persisted registry.
    registry_data = json.loads(adapter.get_registry_path(tmp_path).read_text())
    names = [e["name"] for e in registry_data["skills"]]
    assert "workflow-deploy-and-verify" in names
