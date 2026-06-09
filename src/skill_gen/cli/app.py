"""Typer root app for skill-gen CLI."""
from __future__ import annotations
import typer
from importlib.metadata import version, PackageNotFoundError
from typing import Optional
from enum import Enum

app = typer.Typer(
    name="skill-gen",
    help="Analyze a Git repository and generate workspace-specific agent skill files.",
    no_args_is_help=True,
)


class LogFormat(str, Enum):
    json = "json"
    text = "text"


class LogLevel(str, Enum):
    debug = "debug"
    info = "info"
    warn = "warn"
    error = "error"


def version_callback(value: bool) -> None:
    if value:
        try:
            v = version("workspace-skill-gen")
        except PackageNotFoundError:
            v = "0.1.0-dev"
        print(f"skill-gen {v}")
        raise typer.Exit()


@app.callback()
def root_callback(
    version: Optional[bool] = typer.Option(
        None, "--version", callback=version_callback, is_eager=True,
        help="Print version and exit.",
    ),
    log_format: LogFormat = typer.Option(LogFormat.text, "--log-format", help="Log output format."),
    log_level: LogLevel = typer.Option(LogLevel.info, "--log-level", help="Minimum log level."),
) -> None:
    """Workspace Skill Generator — generate agent skill files from your codebase."""
    from skill_gen.utils.logging import configure_logging
    configure_logging(log_level=log_level.value, log_format=log_format.value)


# Register all subcommands — imports have side effects (they call @app.command)
import skill_gen.cli.auth  # noqa: F401, E402
import skill_gen.cli.investigate  # noqa: F401, E402
import skill_gen.cli.interview  # noqa: F401, E402
import skill_gen.cli.generate  # noqa: F401, E402
import skill_gen.cli.validate  # noqa: F401, E402
import skill_gen.cli.refine  # noqa: F401, E402
import skill_gen.cli.coverage  # noqa: F401, E402
import skill_gen.cli.compose  # noqa: F401, E402
import skill_gen.cli.apply  # noqa: F401, E402
import skill_gen.cli.run  # noqa: F401, E402
