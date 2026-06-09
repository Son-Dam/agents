"""skill-gen apply subcommand — non-LLM credential injection."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer

from skill_gen.cli.app import app
from skill_gen.utils.logging import get_logger

logger = get_logger(__name__)


@app.command("apply")
def apply(
    input: Path = typer.Argument(..., help="Input SKILL.md file."),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Output path (default: overwrite input)."),
    env_file: Optional[Path] = typer.Option(None, "--env-file", help=".env file path."),
    fail_on_missing: bool = typer.Option(False, "--fail-on-missing", help="Exit 1 if any token unresolved."),
    list_tokens_flag: bool = typer.Option(False, "--list-tokens", help="Print token names and exit."),
) -> None:
    """Inject credentials into a skill file. NO LLM calls."""
    from skill_gen.core.injection.injector import inject_credentials, list_tokens

    if not input.exists():
        typer.echo(f"Error: {input} does not exist.", err=True)
        raise typer.Exit(2)

    content = input.read_text(encoding="utf-8")

    if list_tokens_flag:
        tokens = list_tokens(content)
        for t in tokens:
            typer.echo(f"{{{{{t}}}}}")
        raise typer.Exit(0)

    try:
        result = inject_credentials(content, env_file=env_file, fail_on_missing=fail_on_missing)
    except ValueError as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(1)

    out_path = output or input
    out_path.write_text(result, encoding="utf-8")
    typer.echo(str(out_path))
