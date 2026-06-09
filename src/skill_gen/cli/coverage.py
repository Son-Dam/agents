"""skill-gen coverage subcommand."""
from __future__ import annotations
from pathlib import Path
from typing import Optional
import typer

from skill_gen.cli.app import app
from skill_gen.utils.logging import get_logger

logger = get_logger(__name__)


@app.command("coverage")
def coverage(
    profile: Path = typer.Argument(..., help="Path to workspace profile JSON."),
    skills_dir: Path = typer.Option(..., "--skills-dir", "-s", help="Directory containing SKILL.md files."),
    auto_generate: bool = typer.Option(False, "--auto-generate", help="Auto-generate skills for HIGH gaps."),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Write coverage report JSON."),
) -> None:
    """Analyze coverage of workspace capabilities by generated skills."""
    from skill_gen.models.workspace_profile import WorkspaceProfile
    from skill_gen.models.registry import SkillRegistry, AgentFormat
    from skill_gen.core.coverage.assessor import assess_coverage
    from skill_gen.utils.serialization import write_json
    from datetime import datetime, timezone

    if not profile.exists():
        typer.echo(f"Error: profile {profile} does not exist.", err=True)
        raise typer.Exit(2)

    workspace_profile = WorkspaceProfile.model_validate_json(profile.read_text())

    # Try to load registry from skills_dir
    registry_path = skills_dir / ".github" / "skills" / "skill-registry.json"
    if not registry_path.exists():
        registry_path = skills_dir / ".claude" / "skills" / "skill-registry.json"

    if registry_path.exists():
        registry = SkillRegistry.model_validate_json(registry_path.read_text())
    else:
        # Empty registry
        registry = SkillRegistry(
            workspace_root=str(skills_dir),
            generated_at=datetime.now(timezone.utc),
            agent_format=AgentFormat.VSCODE,
            skill_count=0,
        )

    report = assess_coverage(workspace_profile, registry)

    if output:
        write_json(report, output)

    typer.echo(f"Coverage: {report.coverage_ratio:.0%} "
               f"({report.skills_count} skills / {report.profile_capabilities_count} capabilities)")
    typer.echo(f"Gaps: {len(report.gaps)} ({sum(1 for g in report.gaps if g.priority.value == 'high')} HIGH)")

    for gap in report.gaps:
        typer.echo(f"  [{gap.priority.value.upper()}] {gap.description}")
