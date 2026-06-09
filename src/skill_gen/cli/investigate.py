"""skill-gen investigate subcommand."""
from __future__ import annotations
import asyncio
from pathlib import Path
import typer

from skill_gen.cli.app import app
from skill_gen.utils.logging import get_logger

logger = get_logger(__name__)


@app.command("investigate")
def investigate(
    path: Path = typer.Argument(Path("."), help="Root of the Git repository to investigate."),
    output: Path = typer.Option(Path("./workspace-profile.json"), "--output", "-o", help="Output path for workspace profile."),
    merge: bool = typer.Option(False, "--merge", help="Merge into existing profile (merge & diff mode)."),
    timeout: int = typer.Option(60, "--timeout", help="Maximum seconds before streaming partial results."),
    fmt: str = typer.Option("json", "--format", help="Output format: json or yaml."),
) -> None:
    """Analyze a Git repository and produce a workspace profile."""
    from skill_gen.core.investigation.analyzer import analyze_workspace
    from skill_gen.utils.serialization import write_json

    workspace_root = path.resolve()
    if not workspace_root.exists():
        typer.echo(f"Error: path {workspace_root} does not exist.", err=True)
        raise typer.Exit(2)

    typer.echo(f"Investigating: {workspace_root}")

    try:
        profile = asyncio.run(analyze_workspace(workspace_root, timeout_seconds=timeout))
    except Exception as e:
        logger.error("investigation_failed", error=str(e))
        typer.echo(f"Investigation failed: {e}", err=True)
        raise typer.Exit(1)

    write_json(profile, output)
    typer.echo(str(output))
