"""Workflow pipeline service — encapsulates the 7-phase skill-gen pipeline.

Extracted from ``cli/run.py`` so the pipeline logic is testable without Typer
and re-usable from non-CLI callers (e.g. future MAF orchestration nodes).

Usage::

    from skill_gen.core.workflow.pipeline import run_pipeline, PipelineOptions
    from skill_gen.models.workflow import PipelineState
    from skill_gen.models.provider import ProviderConfig

    state = await run_pipeline(
        PipelineOptions(
            workspace_root=Path("."),
            provider_config=ProviderConfig(),
        )
    )
    print(state.registry)
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from skill_gen.models.provider import ProviderConfig
from skill_gen.models.workflow import PhaseName, PipelineState
from skill_gen.utils.logging import get_logger

logger = get_logger(__name__)

_PHASES_IN_ORDER = list(PhaseName)


@dataclass
class PipelineOptions:
    """Declarative options forwarded to ``run_pipeline``."""
    workspace_root: Path
    provider_config: ProviderConfig = field(default_factory=ProviderConfig)
    fmt: str = "vscode"
    non_interactive: bool = False
    merge: bool = False
    skip_compose: bool = False
    max_refine_iterations: int = 2
    from_phase: str | None = None


async def run_pipeline(opts: PipelineOptions) -> PipelineState:
    """Execute the full 7-phase pipeline and return the final ``PipelineState``.

    Each phase is executed in order.  When ``opts.from_phase`` is set the
    earlier phases are skipped and their outputs are re-hydrated from disk.
    """
    workspace_root = opts.workspace_root.resolve()
    state = PipelineState(
        workspace_root=workspace_root,
        run_id=str(uuid.uuid4())[:8],
    )

    from skill_gen.models.registry import AgentFormat

    agent_format = AgentFormat.VSCODE if opts.fmt == "vscode" else AgentFormat.CLAUDE

    if agent_format == AgentFormat.VSCODE:
        from skill_gen.core.generation.adapters.vscode import VSCodeAdapter
        adapter: Any = VSCodeAdapter()
    else:
        from skill_gen.core.generation.adapters.claude import ClaudeAdapter
        adapter = ClaudeAdapter()

    phases_to_run = _PHASES_IN_ORDER
    if opts.from_phase and opts.from_phase in [p.value for p in PhaseName]:
        start_idx = [p.value for p in PhaseName].index(opts.from_phase)
        phases_to_run = _PHASES_IN_ORDER[start_idx:]
        # Hydrate state from disk for skipped phases
        state = await _hydrate_skipped_phases(state, _PHASES_IN_ORDER[:start_idx], workspace_root, adapter)

    for phase in phases_to_run:
        handler = _PHASE_HANDLERS.get(phase)
        if handler is None:
            state.mark_skipped(phase)
            continue
        try:
            state.mark_running(phase)
            state = await handler(state, opts, adapter, agent_format)
            if state.phases[phase].status.value != "failed":
                state.mark_succeeded(phase)
        except Exception as exc:
            state.mark_failed(phase, str(exc))
            logger.error("phase_failed", phase=phase.value, error=str(exc))
            raise

    return state


# ---------------------------------------------------------------------------
# Phase handler implementations
# ---------------------------------------------------------------------------

async def _phase_investigate(state: PipelineState, opts: PipelineOptions, adapter: Any, fmt: Any) -> PipelineState:
    from skill_gen.core.investigation.analyzer import analyze_workspace

    profile = await analyze_workspace(
        state.workspace_root, timeout_seconds=60, provider=opts.provider_config
    )
    profile_path = state.workspace_root / "workspace-profile.json"
    profile_path.write_text(profile.model_dump_json(indent=2))
    state.profile = profile
    state.phases[PhaseName.INVESTIGATE].metrics["profile_path"] = str(profile_path)
    return state


async def _phase_interview(state: PipelineState, opts: PipelineOptions, adapter: Any, fmt: Any) -> PipelineState:
    from skill_gen.core.interview.gap_detector import detect_gaps
    from skill_gen.core.interview.merger import apply_answers

    profile = state.profile
    new_gaps = detect_gaps(profile)
    for gap in new_gaps:
        if not any(g.id == gap.id for g in profile.gaps):
            profile.gaps.append(gap)
    profile = apply_answers(profile, [], defer_unanswered=True)
    profile_path = state.workspace_root / "workspace-profile.json"
    profile_path.write_text(profile.model_dump_json(indent=2))
    state.profile = profile
    state.phases[PhaseName.INTERVIEW].metrics["gaps_detected"] = len(new_gaps)
    return state


async def _phase_generate(state: PipelineState, opts: PipelineOptions, adapter: Any, fmt: Any) -> PipelineState:
    from skill_gen.core.generation.generator import generate_skills_with_llm
    from skill_gen.core.generation.registry import build_registry, write_registry

    skills = await generate_skills_with_llm(state.profile, opts.provider_config)
    for skill in skills:
        adapter.write_skill(skill, state.workspace_root)
    registry = build_registry(
        skills,
        workspace_root=str(state.workspace_root),
        agent_format=fmt,
        output_root=state.workspace_root,
    )
    write_registry(registry, adapter, state.workspace_root)
    state.skills = skills
    state.registry = registry
    state.phases[PhaseName.GENERATE].metrics["skills_generated"] = len(skills)
    return state


async def _phase_validate(state: PipelineState, opts: PipelineOptions, adapter: Any, fmt: Any) -> PipelineState:
    from skill_gen.core.validation.gate import apply_validation_to_registry, partition_by_gate
    from skill_gen.core.validation.static_validator import validate_skills
    from skill_gen.core.generation.registry import write_registry

    validation_result = await validate_skills(
        state.skills, profile=state.profile, workspace_root=state.workspace_root
    )
    allowed, blocked = partition_by_gate(state.skills, validation_result)
    state.registry = apply_validation_to_registry(state.registry, validation_result)
    write_registry(state.registry, adapter, state.workspace_root)
    state.skills = allowed
    state.phases[PhaseName.VALIDATE].metrics.update({
        "allowed": len(allowed),
        "blocked": len(blocked),
        "overall": validation_result.overall,
    })
    return state


async def _phase_refine(state: PipelineState, opts: PipelineOptions, adapter: Any, fmt: Any) -> PipelineState:
    from skill_gen.core.refinement.critique_loop import run_critique_loop
    from skill_gen.core.refinement.registry_updater import update_registry_from_history

    histories, refined = await run_critique_loop(
        state.skills,
        max_iterations=opts.max_refine_iterations,
        provider=opts.provider_config,
    )
    state.registry = update_registry_from_history(state.registry, histories)
    state.skills = refined
    state.phases[PhaseName.REFINE].metrics["refined_skills"] = len(refined)
    return state


async def _phase_coverage(state: PipelineState, opts: PipelineOptions, adapter: Any, fmt: Any) -> PipelineState:
    from skill_gen.core.coverage.assessor import assess_coverage_with_llm, regenerate_blocked_skills
    from skill_gen.core.generation.registry import write_registry

    state.registry = await regenerate_blocked_skills(
        state.registry, state.profile, state.workspace_root, opts.provider_config
    )
    write_registry(state.registry, adapter, state.workspace_root)
    coverage_report = await assess_coverage_with_llm(state.profile, state.registry, opts.provider_config)
    state.coverage_report = coverage_report
    state.phases[PhaseName.COVERAGE].metrics.update({
        "coverage_ratio": coverage_report.coverage_ratio,
        "gaps": len(coverage_report.gaps),
    })
    return state


async def _phase_compose(state: PipelineState, opts: PipelineOptions, adapter: Any, fmt: Any) -> PipelineState:
    if opts.skip_compose:
        state.mark_skipped(PhaseName.COMPOSE)
        return state

    valid_count = sum(1 for s in state.registry.skills if s.validation_status != "ERROR")
    if valid_count < 2:
        logger.info("compose_skipped_insufficient_skills", valid_count=valid_count)
        state.mark_skipped(PhaseName.COMPOSE)
        return state

    from skill_gen.agents.composer_agent import run_composer_agent
    from skill_gen.core.generation.registry import build_registry, write_registry

    composition = await run_composer_agent(
        state.registry, state.profile, provider=opts.provider_config
    )
    for workflow in composition.workflows:
        adapter.write_skill(workflow, state.workspace_root)
    if composition.workflows:
        workflow_registry = build_registry(
            composition.workflows,
            workspace_root=str(state.workspace_root),
            agent_format=fmt,
            output_root=state.workspace_root,
        )
        state.registry.skills.extend(workflow_registry.skills)
        state.registry.skill_count = len(state.registry.skills)
        write_registry(state.registry, adapter, state.workspace_root)

    state.phases[PhaseName.COMPOSE].metrics["workflows_composed"] = len(composition.workflows)
    return state


# Registry mapping PhaseName → async handler
_PHASE_HANDLERS = {
    PhaseName.INVESTIGATE: _phase_investigate,
    PhaseName.INTERVIEW: _phase_interview,
    PhaseName.GENERATE: _phase_generate,
    PhaseName.VALIDATE: _phase_validate,
    PhaseName.REFINE: _phase_refine,
    PhaseName.COVERAGE: _phase_coverage,
    PhaseName.COMPOSE: _phase_compose,
}


# ---------------------------------------------------------------------------
# Disk hydration for --from-phase resuming
# ---------------------------------------------------------------------------

async def _hydrate_skipped_phases(
    state: PipelineState,
    skipped: list[PhaseName],
    workspace_root: Path,
    adapter: Any,
) -> PipelineState:
    """Re-hydrate state from disk for phases that will be skipped due to --from-phase."""
    profile_path = workspace_root / "workspace-profile.json"

    # Profile is needed by every phase after investigate
    if PhaseName.INVESTIGATE in skipped or PhaseName.INTERVIEW in skipped:
        if profile_path.exists():
            from skill_gen.models.workspace_profile import WorkspaceProfile
            state.profile = WorkspaceProfile.model_validate_json(profile_path.read_text())

    # Skills/registry are needed by every phase after generate
    if PhaseName.GENERATE in skipped:
        if state.profile is not None:
            from skill_gen.core.generation.generator import generate_skills_from_profile
            from skill_gen.models.registry import SkillRegistry
            from skill_gen.core.generation.registry import build_registry
            from skill_gen.models.registry import AgentFormat

            state.skills = generate_skills_from_profile(state.profile)
            registry_path = adapter.get_registry_path(workspace_root)
            if registry_path.exists():
                state.registry = SkillRegistry.model_validate_json(registry_path.read_text())
            else:
                state.registry = build_registry(
                    state.skills,
                    workspace_root=str(workspace_root),
                    agent_format=AgentFormat.VSCODE,
                    output_root=workspace_root,
                )

    # Mark skipped phases so metrics are correct
    for phase in skipped:
        state.mark_skipped(phase)

    return state
