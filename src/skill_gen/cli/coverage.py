"""skill-gen coverage subcommand."""
from __future__ import annotations
import asyncio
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
        None, "--model", help="Model override for the coverage agent."
    ),
) -> None:
    """Analyze coverage of workspace capabilities by generated skills."""
    asyncio.run(_coverage_async(profile, skills_dir, auto_generate, output, provider, provider_base_url, config, model))


async def _coverage_async(
    profile: Path,
    skills_dir: Path,
    auto_generate: bool,
    output: Optional[Path],
    provider: str,
    provider_base_url: Optional[str] = None,
    config: Optional[Path] = None,
    model: Optional[str] = None,
) -> None:
    from skill_gen.models.workspace_profile import WorkspaceProfile
    from skill_gen.models.registry import SkillRegistry, AgentFormat
    from skill_gen.core.coverage.assessor import assess_coverage_with_llm
    from skill_gen.utils.config import resolve_provider_config
    from skill_gen.utils.serialization import write_json
    from datetime import datetime, timezone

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

    # Try to load registry from skills_dir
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

    report = await assess_coverage_with_llm(workspace_profile, registry, provider_config)

    if auto_generate:
        report = await _auto_generate_high_gaps(
            report, workspace_profile, registry, skills_dir, provider_config
        )

    if output:
        write_json(report, output)

    typer.echo(f"Coverage: {report.coverage_ratio:.0%} "
               f"({report.skills_count} skills / {report.profile_capabilities_count} capabilities)")
    typer.echo(f"Gaps: {len(report.gaps)} ({sum(1 for g in report.gaps if g.priority.value == 'high')} HIGH)")

    for gap in report.gaps:
        marker = " [GENERATED]" if gap.auto_generated else ""
        typer.echo(f"  [{gap.priority.value.upper()}] {gap.description}{marker}")


async def _auto_generate_high_gaps(report, profile, registry, skills_dir, provider_config):
    """Generate skills for HIGH-priority gaps and update the registry in-place."""
    from skill_gen.core.generation.adapters.vscode import VSCodeAdapter
    from skill_gen.core.generation.registry import build_registry, write_registry
    from skill_gen.utils.provider_factory import llm_available

    high_gaps = [g for g in report.gaps if g.priority.value == "high"]
    if not high_gaps:
        return report

    if not llm_available(provider_config):
        typer.echo("  --auto-generate: LLM not available; skipping skill generation.", err=True)
        return report

    from skill_gen.agents.generation_agent import run_generation_agent

    new_skills = (await run_generation_agent(profile, provider=provider_config)).skills
    if not new_skills:
        return report

    adapter = VSCodeAdapter()
    existing_names = {e.name for e in registry.skills}
    added = 0
    for skill in new_skills:
        if skill.name in existing_names:
            continue
        adapter.write_skill(skill, skills_dir)
        existing_names.add(skill.name)
        added += 1
        # Mark the gap as auto-generated.
        for gap in report.gaps:
            if gap.suggested_skill_name and skill.name == gap.suggested_skill_name:
                gap.auto_generated = True
                gap.generated_skill_name = skill.name

    if added:
        updated_reg = build_registry(
            [s for s in new_skills if s.name in existing_names],
            workspace_root=str(skills_dir),
            agent_format=registry.agent_format,
            output_root=skills_dir,
        )
        registry.skills.extend(updated_reg.skills)
        registry.skill_count = len(registry.skills)
        write_registry(registry, adapter, skills_dir)
        report.auto_generated_count = added
        typer.echo(f"  Generated {added} new skill(s) for HIGH gaps.")

    return report
