"""skill-gen run — full pipeline orchestrator."""
from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Optional

import typer

from skill_gen.cli.app import app
from skill_gen.utils.logging import get_logger

logger = get_logger(__name__)


@app.command("run")
def run(
    path: Path = typer.Argument(Path("."), help="Root of the Git repository to analyze."),
    fmt: str = typer.Option("vscode", "--format", help="Output format: vscode or claude."),
    non_interactive: bool = typer.Option(False, "--non-interactive", help="Skip interview questions."),
    merge: bool = typer.Option(False, "--merge", help="Merge into existing profile."),
    skip_compose: bool = typer.Option(False, "--skip-compose", help="Skip workflow composition phase."),
    max_refine_iterations: int = typer.Option(2, "--max-refine-iterations"),
    from_phase: Optional[str] = typer.Option(
        None,
        "--from-phase",
        help="Start from: investigate|interview|generate|validate|refine|coverage|compose",
    ),
    provider: str = typer.Option(
        "github_models",
        "--provider",
        help="LLM provider: github_models|openai|anthropic|github_copilot",
    ),
    provider_base_url: Optional[str] = typer.Option(
        None,
        "--provider-base-url",
        help="Override the provider's base URL (e.g. a local proxy).",
    ),
    config: Optional[Path] = typer.Option(
        None,
        "--config",
        help="Path to .skill-gen.yaml config file (default: auto-discover from cwd).",
    ),
    model: Optional[str] = typer.Option(
        None,
        "--model",
        help="Global model override for all agents (e.g. 'openai/gpt-4.1', 'auto').",
    ),
    model_investigation: Optional[str] = typer.Option(None, "--model-investigation", hidden=True),
    model_interview: Optional[str] = typer.Option(None, "--model-interview", hidden=True),
    model_generation: Optional[str] = typer.Option(None, "--model-generation", hidden=True),
    model_critic: Optional[str] = typer.Option(None, "--model-critic", hidden=True),
    model_refiner: Optional[str] = typer.Option(None, "--model-refiner", hidden=True),
    model_coverage: Optional[str] = typer.Option(None, "--model-coverage", hidden=True),
    model_composer: Optional[str] = typer.Option(None, "--model-composer", hidden=True),
) -> None:
    """Run the full skill generation pipeline: investigate → interview → generate → validate → refine → coverage → compose."""
    from skill_gen.utils.config import resolve_provider_config

    per_agent_overrides = {
        k: v for k, v in {
            "investigation": model_investigation,
            "interview": model_interview,
            "generation": model_generation,
            "critic": model_critic,
            "refiner": model_refiner,
            "coverage": model_coverage,
            "composer": model_composer,
        }.items() if v is not None
    }

    provider_config = resolve_provider_config(
        provider_arg=provider,
        base_url_arg=provider_base_url,
        config_path=config,
        model_arg=model,
        model_overrides=per_agent_overrides,
    )

    asyncio.run(
        _run_pipeline(path, fmt, non_interactive, merge, skip_compose, max_refine_iterations, from_phase, provider_config)
    )


async def _run_pipeline(
    path: Path,
    fmt: str,
    non_interactive: bool,
    merge: bool,
    skip_compose: bool,
    max_refine_iterations: int,
    from_phase: Optional[str],
    provider_config,
) -> None:
    from skill_gen.core.workflow.pipeline import PipelineOptions, run_pipeline
    from skill_gen.models.workflow import PhaseStatus

    workspace_root = path.resolve()
    if not workspace_root.exists():
        typer.echo(f"Error: path {workspace_root} does not exist.", err=True)
        raise typer.Exit(2)

    opts = PipelineOptions(
        workspace_root=workspace_root,
        provider_config=provider_config,
        fmt=fmt,
        non_interactive=non_interactive,
        merge=merge,
        skip_compose=skip_compose,
        max_refine_iterations=max_refine_iterations,
        from_phase=from_phase,
    )

    _PHASE_LABELS = {
        "investigate": "[1/7] Investigating workspace...",
        "interview": "[2/7] Filling profile gaps...",
        "generate": "[3/7] Generating skills...",
        "validate": "[4/7] Validating skills...",
        "refine": "[5/7] Refining skills...",
        "coverage": "[6/7] Analyzing coverage...",
        "compose": "[7/7] Composing workflows...",
    }

    try:
        state = await run_pipeline(opts)
    except Exception as exc:
        typer.echo(f"Pipeline failed: {exc}", err=True)
        raise typer.Exit(1)

    # Print per-phase progress using the metrics stored in state
    for phase_name, label in _PHASE_LABELS.items():
        from skill_gen.models.workflow import PhaseName
        phase = PhaseName(phase_name)
        result = state.phases.get(phase)
        if result is None or result.status == PhaseStatus.PENDING:
            continue
        if result.status == PhaseStatus.SKIPPED:
            typer.echo(f"{label} (skipped)")
            continue
        typer.echo(label)
        for key, val in result.metrics.items():
            if isinstance(val, float):
                typer.echo(f"  {key}: {val:.0%}")
            else:
                typer.echo(f"  {key}: {val}")

    typer.echo("\n✓ Pipeline complete.")
    if state.registry is not None:
        from skill_gen.models.registry import AgentFormat
        agent_format = AgentFormat.VSCODE if fmt == "vscode" else AgentFormat.CLAUDE
        if agent_format == AgentFormat.VSCODE:
            from skill_gen.core.generation.adapters.vscode import VSCodeAdapter
            registry_path = VSCodeAdapter().get_registry_path(workspace_root)
        else:
            from skill_gen.core.generation.adapters.claude import ClaudeAdapter
            registry_path = ClaudeAdapter().get_registry_path(workspace_root)
        typer.echo(f"  Registry: {registry_path}")
