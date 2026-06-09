"""skill-gen generate subcommand."""
from __future__ import annotations
from pathlib import Path
from typing import Optional
import typer

from skill_gen.cli.app import app
from skill_gen.utils.logging import get_logger

logger = get_logger(__name__)


@app.command("generate")
def generate(
    profile: Path = typer.Argument(..., help="Path to workspace profile JSON."),
    output_dir: Optional[Path] = typer.Option(None, "--output-dir", "-o", help="Output root directory."),
    fmt: str = typer.Option("vscode", "--format", help="Output format: vscode or claude."),
    dry_run: bool = typer.Option(False, "--dry-run", help="Print skill names without writing files."),
    overwrite: bool = typer.Option(False, "--overwrite", help="Overwrite existing skill files."),
) -> None:
    """Generate workspace-specific skill files from a profile."""
    from skill_gen.models.workspace_profile import WorkspaceProfile
    from skill_gen.models.registry import AgentFormat
    from skill_gen.core.generation.generator import generate_skills_from_profile
    from skill_gen.core.generation.adapters.vscode import VSCodeAdapter
    from skill_gen.core.generation.adapters.claude import ClaudeAdapter
    from skill_gen.core.generation.registry import build_registry, write_registry

    if not profile.exists():
        typer.echo(f"Error: profile {profile} does not exist.", err=True)
        raise typer.Exit(2)

    workspace_profile = WorkspaceProfile.model_validate_json(profile.read_text())
    output_root = (output_dir or Path(".")).resolve()

    if fmt == "vscode":
        adapter = VSCodeAdapter()
        agent_format = AgentFormat.VSCODE
    elif fmt == "claude":
        adapter = ClaudeAdapter()
        agent_format = AgentFormat.CLAUDE
    else:
        typer.echo(f"Error: unknown format '{fmt}'. Use 'vscode' or 'claude'.", err=True)
        raise typer.Exit(2)

    skills = generate_skills_from_profile(workspace_profile)

    if not skills:
        typer.echo("No skills generated (profile has no capabilities).")
        raise typer.Exit(0)

    if dry_run:
        for skill in skills:
            out_path = adapter.get_output_path(skill, output_root)
            typer.echo(f"{skill.name}  →  {out_path}")
        raise typer.Exit(0)

    written: list[Path] = []
    for skill in skills:
        out_path = adapter.get_output_path(skill, output_root)
        if out_path.exists() and not overwrite:
            typer.echo(f"Skip (exists): {out_path}", err=True)
            continue
        adapter.write_skill(skill, output_root)
        typer.echo(str(out_path))
        written.append(out_path)

    registry = build_registry(skills, workspace_root=str(output_root),
                               agent_format=agent_format, output_root=output_root)
    write_registry(registry, adapter, output_root)

    typer.echo(f"Generated {len(written)} skill(s). Registry written.")
