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
        help="LLM provider: github_models|openai|anthropic",
    ),
) -> None:
    """Run the full skill generation pipeline: investigate → interview → generate → validate → refine → coverage → compose."""
    asyncio.run(
        _run_pipeline(path, fmt, non_interactive, merge, skip_compose, max_refine_iterations, from_phase, provider)
    )


async def _run_pipeline(
    path: Path,
    fmt: str,
    non_interactive: bool,
    merge: bool,
    skip_compose: bool,
    max_refine_iterations: int,
    from_phase: Optional[str],
    provider: str,
) -> None:
    from skill_gen.core.coverage.assessor import assess_coverage
    from skill_gen.core.generation.registry import build_registry, write_registry
    from skill_gen.core.interview.gap_detector import detect_gaps
    from skill_gen.core.interview.merger import apply_answers
    from skill_gen.core.investigation.analyzer import analyze_workspace
    from skill_gen.core.refinement.critique_loop import run_critique_loop
    from skill_gen.core.refinement.registry_updater import update_registry_from_history
    from skill_gen.core.validation.gate import partition_by_gate
    from skill_gen.core.validation.static_validator import validate_skills
    from skill_gen.models.registry import AgentFormat

    workspace_root = path.resolve()
    if not workspace_root.exists():
        typer.echo(f"Error: path {workspace_root} does not exist.", err=True)
        raise typer.Exit(2)

    phases = ["investigate", "interview", "generate", "validate", "refine", "coverage", "compose"]
    start_idx = phases.index(from_phase) if from_phase in phases else 0

    agent_format = AgentFormat.VSCODE if fmt == "vscode" else AgentFormat.CLAUDE
    profile_path = workspace_root / "workspace-profile.json"

    # Phase 1: Investigate
    if start_idx <= 0:
        typer.echo("[1/7] Investigating workspace...")
        try:
            profile = await analyze_workspace(workspace_root, timeout_seconds=60)
            profile_path.write_text(profile.model_dump_json(indent=2))
        except Exception as e:
            logger.error("investigate_failed", error=str(e))
            typer.echo(f"Error in investigate phase: {e}", err=True)
            raise typer.Exit(1)
    else:
        from skill_gen.models.workspace_profile import WorkspaceProfile

        profile = WorkspaceProfile.model_validate_json(profile_path.read_text())

    # Phase 2: Interview
    if start_idx <= 1:
        typer.echo("[2/7] Filling profile gaps...")
        try:
            new_gaps = detect_gaps(profile)
            for gap in new_gaps:
                if not any(g.id == gap.id for g in profile.gaps):
                    profile.gaps.append(gap)
            profile = apply_answers(profile, [], defer_unanswered=True)
            profile_path.write_text(profile.model_dump_json(indent=2))
        except Exception as e:
            logger.error("interview_failed", error=str(e))
            typer.echo(f"Error in interview phase: {e}", err=True)
            raise typer.Exit(1)

    # Phase 3: Generate
    if start_idx <= 2:
        typer.echo("[3/7] Generating skills...")
        try:
            from skill_gen.core.generation.generator import generate_skills_from_profile

            skills = generate_skills_from_profile(profile)
            if agent_format == AgentFormat.VSCODE:
                from skill_gen.core.generation.adapters.vscode import VSCodeAdapter

                adapter = VSCodeAdapter()
            else:
                from skill_gen.core.generation.adapters.claude import ClaudeAdapter

                adapter = ClaudeAdapter()
            for skill in skills:
                adapter.write_skill(skill, workspace_root)
            registry = build_registry(
                skills,
                workspace_root=str(workspace_root),
                agent_format=agent_format,
                output_root=workspace_root,
            )
            write_registry(registry, adapter, workspace_root)
            typer.echo(f"  Generated {len(skills)} skill(s)")
        except Exception as e:
            logger.error("generate_failed", error=str(e))
            typer.echo(f"Error in generate phase: {e}", err=True)
            raise typer.Exit(1)

    # Phase 4: Validate
    if start_idx <= 3:
        typer.echo("[4/7] Validating skills...")
        try:
            validation_result = await validate_skills(skills, profile=profile, workspace_root=workspace_root)
            allowed, blocked = partition_by_gate(skills, validation_result)
            if blocked:
                typer.echo(f"  {len(blocked)} skill(s) blocked by validation errors")
            typer.echo(f"  Validation: {validation_result.overall}")
        except Exception as e:
            logger.error("validate_failed", error=str(e))
            typer.echo(f"Error in validate phase: {e}", err=True)
            raise typer.Exit(1)

    # Phase 5: Refine
    if start_idx <= 4:
        typer.echo("[5/7] Refining skills...")
        try:
            histories, refined_skills = await run_critique_loop(allowed, max_iterations=max_refine_iterations)
            registry = update_registry_from_history(registry, histories)
            typer.echo(f"  Refined {len(refined_skills)} skill(s)")
        except Exception as e:
            logger.error("refine_failed", error=str(e))
            typer.echo(f"Error in refine phase: {e}", err=True)
            raise typer.Exit(1)

    # Phase 6: Coverage
    if start_idx <= 5:
        typer.echo("[6/7] Analyzing coverage...")
        try:
            coverage_report = assess_coverage(profile, registry)
            typer.echo(f"  Coverage: {coverage_report.coverage_ratio:.0%}, {len(coverage_report.gaps)} gap(s)")
        except Exception as e:
            logger.error("coverage_failed", error=str(e))
            typer.echo(f"Error in coverage phase: {e}", err=True)
            raise typer.Exit(1)

    # Phase 7: Compose
    if not skip_compose and start_idx <= 6:
        valid_count = sum(1 for s in registry.skills if s.validation_status != "ERROR")
        if valid_count >= 2:
            typer.echo("[7/7] Composing workflows...")
            try:
                from skill_gen.agents.composer_agent import run_composer_agent

                composition = await run_composer_agent(registry, profile)
                typer.echo(f"  Workflows: {len(composition.workflows)}")
            except Exception as e:
                logger.error("compose_failed", error=str(e))
                typer.echo(f"Error in compose phase: {e}", err=True)
                raise typer.Exit(1)
        else:
            typer.echo("[7/7] Skipping compose (need ≥2 validated skills)")

    typer.echo("\n✓ Pipeline complete.")
    registry_path = adapter.get_registry_path(workspace_root)
    typer.echo(f"  Registry: {registry_path}")
