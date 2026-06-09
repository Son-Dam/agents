"""skill-gen validate subcommand."""
from __future__ import annotations
import asyncio
from pathlib import Path
from typing import Optional
import typer

from skill_gen.cli.app import app
from skill_gen.utils.logging import get_logger

logger = get_logger(__name__)


@app.command("validate")
def validate(
    skills_dir: Path = typer.Argument(..., help="Directory containing skill SKILL.md files."),
    profile: Optional[Path] = typer.Option(
        None, "--profile", "-p", help="Path to workspace profile JSON for schema validation."
    ),
    fix: bool = typer.Option(False, "--fix", help="Auto-fix deterministic issues where possible."),
    output: Optional[Path] = typer.Option(
        None, "--output", "-o", help="Write validation report JSON to path."
    ),
) -> None:
    """Run static validation over generated skill files."""
    from skill_gen.models.skill import SkillFile, SkillType
    from skill_gen.models.workspace_profile import WorkspaceProfile
    from skill_gen.core.validation.static_validator import validate_skills
    from skill_gen.utils.serialization import write_json

    if not skills_dir.exists():
        typer.echo(f"Error: skills-dir {skills_dir} does not exist.", err=True)
        raise typer.Exit(2)

    workspace_profile: WorkspaceProfile | None = None
    if profile and profile.exists():
        workspace_profile = WorkspaceProfile.model_validate_json(profile.read_text())

    skills: list[SkillFile] = []
    for md_file in skills_dir.rglob("SKILL.md"):
        content = md_file.read_text(encoding="utf-8")
        skill_name = md_file.parent.name
        skills.append(SkillFile(
            skill_type=SkillType.SCRIPT_WRAPPER,
            name=skill_name,
            description=f"Skill from {md_file}",
            commands=[],
            body=content,
        ))

    if not skills:
        typer.echo("No SKILL.md files found.")
        raise typer.Exit(0)

    result = asyncio.run(
        validate_skills(skills, profile=workspace_profile, workspace_root=skills_dir)
    )

    if output:
        write_json(result, output)

    typer.echo(f"Validated {result.skills_checked} skill(s). Overall: {result.overall}")
    for issue in result.issues:
        prefix = "ERROR" if issue.severity.value == "error" else "WARN"
        typer.echo(f"  [{prefix}] {issue.skill_name}: {issue.message}")

    if result.overall == "FAIL":
        raise typer.Exit(1)
