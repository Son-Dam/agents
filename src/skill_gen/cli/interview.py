"""skill-gen interview subcommand — gap-filling developer interview."""
from __future__ import annotations
import asyncio
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
import typer

from skill_gen.cli.app import app
from skill_gen.utils.logging import get_logger

logger = get_logger(__name__)


def _build_question(gap, provider) -> tuple[str, list[str], str | None]:
    """Return (question_text, options, default) for a gap.

    Uses the LLM interview agent to craft a targeted question when provider
    credentials are available; otherwise falls back to the gap's own fields.
    """
    from skill_gen.utils.provider_factory import llm_available

    if provider is not None and llm_available(provider):
        from skill_gen.agents.interview_agent import run_interview_agent

        result = asyncio.run(run_interview_agent(gap, provider=provider))
        options = result.answer_options or gap.candidates
        default = result.default_answer or (options[0] if options else "")
        return result.question_text, options, default

    options = gap.candidates
    return gap.description, options, (options[0] if options else "")


@app.command("interview")
def interview(
    profile: Path = typer.Argument(..., help="Path to workspace profile JSON."),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Output path (defaults to --profile path)."),
    max_questions: int = typer.Option(10, "--max-questions", help="Maximum gaps to ask about."),
    non_interactive: bool = typer.Option(False, "--non-interactive", help="Skip all questions; mark gaps deferred."),
    provider: str = typer.Option(
        "github_models", "--provider", help="LLM provider: github_models|openai|anthropic|github_copilot."
    ),
    provider_base_url: Optional[str] = typer.Option(
        None, "--provider-base-url", help="Override the provider's base URL."
    ),
    config: Optional[Path] = typer.Option(
        None, "--config", help="Path to .skill-gen.yaml config file."
    ),
    model: Optional[str] = typer.Option(
        None, "--model", help="Model override for the interview agent (e.g. 'openai/gpt-4o', 'auto')."
    ),
) -> None:
    """Fill workspace profile gaps via interactive developer interview."""
    from skill_gen.models.workspace_profile import WorkspaceProfile, InterviewAnswer
    from skill_gen.core.interview.gap_detector import detect_gaps
    from skill_gen.core.interview.merger import apply_answers
    from skill_gen.utils.config import resolve_provider_config
    from skill_gen.utils.serialization import write_json

    if not profile.exists():
        typer.echo(f"Error: profile {profile} does not exist.", err=True)
        raise typer.Exit(2)

    provider_config = resolve_provider_config(
        provider_arg=provider,
        base_url_arg=provider_base_url,
        config_path=config,
        model_arg=model,
    )

    workspace_profile = WorkspaceProfile.model_validate_json(profile.read_text())

    # Detect gaps in the profile and append any new ones
    new_gaps = detect_gaps(workspace_profile)
    existing_gap_ids = {g.id for g in workspace_profile.gaps}
    for gap in new_gaps:
        if gap.id not in existing_gap_ids:
            workspace_profile.gaps.append(gap)

    open_gaps = [g for g in workspace_profile.gaps if not g.resolved and not g.deferred]

    if not open_gaps:
        typer.echo("NO_GAPS_FOUND: Profile has no open gaps.")
        raise typer.Exit(0)

    answers: list[InterviewAnswer] = []

    if non_interactive:
        typer.echo(f"Non-interactive mode: deferring {len(open_gaps)} gap(s).")
    else:
        gaps_to_ask = open_gaps[:max_questions]
        for i, gap in enumerate(gaps_to_ask, 1):
            question_text, options, default = _build_question(gap, provider_config)
            typer.echo(f"\n[{i}/{len(gaps_to_ask)}] {question_text}")
            typer.echo(f"  Context: {gap.context}")
            if options:
                typer.echo(f"  Suggestions: {', '.join(options)}")

            try:
                answer_text = typer.prompt("  Your answer", default=default)
            except (KeyboardInterrupt, EOFError):
                typer.echo("\nInterrupted — deferring remaining gaps.")
                break

            answers.append(InterviewAnswer(
                id=f"answer-{gap.id}",
                gap_id=gap.id,
                question=question_text,
                answer=answer_text,
                answered_at=datetime.now(timezone.utc),
            ))

    updated_profile = apply_answers(workspace_profile, answers, defer_unanswered=True)

    out_path = output or profile
    write_json(updated_profile, out_path)
    typer.echo(str(out_path))
