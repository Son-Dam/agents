"""skill-gen compose subcommand."""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import typer

from skill_gen.cli.app import app
from skill_gen.utils.logging import get_logger

logger = get_logger(__name__)


@app.command("compose")
def compose(
    skills_dir: Path = typer.Argument(..., help="Directory containing validated SKILL.md files."),
    profile: Optional[Path] = typer.Option(None, "--profile", "-p", help="Path to workspace profile JSON."),
    output_dir: Optional[Path] = typer.Option(None, "--output-dir", "-o", help="Output directory for workflow skills."),
) -> None:
    """Generate multi-step workflow skill files from validated atomic skills."""
    from skill_gen.models.registry import AgentFormat, SkillRegistry
    from skill_gen.models.workspace_profile import InvestigationStatus, TechStack, WorkspaceProfile

    if not skills_dir.exists():
        typer.echo(f"Error: skills-dir {skills_dir} does not exist.", err=True)
        raise typer.Exit(2)

    # Load registry
    registry_path = skills_dir / ".github" / "skills" / "skill-registry.json"
    if not registry_path.exists():
        registry_path = skills_dir / ".claude" / "skills" / "skill-registry.json"

    if registry_path.exists():
        registry = SkillRegistry.model_validate_json(registry_path.read_text())
    else:
        registry = SkillRegistry(
            workspace_root=str(skills_dir),
            generated_at=datetime.now(timezone.utc),
            agent_format=AgentFormat.VSCODE,
            skill_count=0,
        )

    # Count valid (non-ERROR) skills
    valid_skills = [s for s in registry.skills if s.validation_status != "ERROR"]
    if len(valid_skills) < 2:
        typer.echo(
            f"Error: need ≥2 validated skills to compose workflows. Found {len(valid_skills)}.",
            err=True,
        )
        raise typer.Exit(5)

    # Load profile (optional)
    now = datetime.now(timezone.utc)
    if profile and profile.exists():
        workspace_profile = WorkspaceProfile.model_validate_json(profile.read_text())
    else:
        workspace_profile = WorkspaceProfile(
            generated_at=now,
            last_updated_at=now,
            workspace_root=str(skills_dir),
            tech_stack=TechStack(detection_confidence=0.0),
            investigation_status=InvestigationStatus.PARTIAL,
        )

    from skill_gen.agents.composer_agent import run_composer_agent

    result = asyncio.run(run_composer_agent(registry, workspace_profile))

    if not result.workflows:
        typer.echo("No workflow skills generated (stub agent).")
        raise typer.Exit(0)

    out_root = (output_dir or skills_dir).resolve()
    from skill_gen.core.generation.adapters.vscode import VSCodeAdapter

    adapter = VSCodeAdapter()
    for workflow in result.workflows:
        adapter.write_skill(workflow, out_root)
        typer.echo(str(adapter.get_output_path(workflow, out_root)))
