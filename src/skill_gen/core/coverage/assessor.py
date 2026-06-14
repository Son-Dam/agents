"""Coverage assessor — deterministic gap detection + FR-039 ERROR-blocked re-generation."""
from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from skill_gen.models.provider import ProviderConfig
from skill_gen.models.workspace_profile import WorkspaceProfile
from skill_gen.models.registry import SkillRegistry
from skill_gen.models.coverage import CoverageReport, CoverageGap, CoverageGapPriority


async def regenerate_blocked_skills(
    registry: SkillRegistry,
    profile: WorkspaceProfile,
    workspace_root: Path,
    provider: ProviderConfig | None = None,
) -> SkillRegistry:
    """FR-039: re-attempt generation once for ERROR-blocked skills.

    For each registry entry marked ``validation_status == "ERROR"``, the skill
    is re-generated and re-validated a single time. If it still fails with an
    ERROR, the entry is marked ``generation_status = "FAILED"`` (no further
    retry). If it now passes, the entry's status is upgraded to ``"PASS"``.
    Returns a new registry (does not mutate the input).
    """
    blocked = [e for e in registry.skills if e.validation_status == "ERROR"]
    if not blocked:
        return registry

    from skill_gen.core.generation.generator import generate_skills_with_llm
    from skill_gen.core.validation.gate import partition_by_gate
    from skill_gen.core.validation.static_validator import validate_skills

    regenerated = {s.name: s for s in await generate_skills_with_llm(profile, provider)}

    updated = registry.model_copy(deep=True)
    for entry in updated.skills:
        if entry.validation_status != "ERROR":
            continue
        skill = regenerated.get(entry.name)
        if skill is None:
            # Nothing to regenerate from — the capability cannot be recovered.
            entry.generation_status = "FAILED"
            continue
        result = await validate_skills([skill], profile=profile, workspace_root=workspace_root)
        _, still_blocked = partition_by_gate([skill], result)
        if still_blocked:
            entry.generation_status = "FAILED"
        else:
            entry.validation_status = "PASS"
            entry.validation_warnings = []

    return updated


async def assess_coverage_with_llm(
    profile: WorkspaceProfile,
    registry: SkillRegistry,
    provider: ProviderConfig | None,
) -> CoverageReport:
    """Deterministic coverage plus LLM-inferred gaps (deduped).

    Falls back to the deterministic report when no provider credentials are
    available, keeping the coverage flow offline-friendly.
    """
    report = assess_coverage(profile, registry)

    from skill_gen.utils.provider_factory import llm_available

    if not llm_available(provider):
        return report

    from skill_gen.agents.coverage_agent import run_coverage_agent

    llm_report = await run_coverage_agent(profile, registry, provider=provider)
    if llm_report is None:
        return report

    known = {(g.suggested_skill_name or g.description).lower() for g in report.gaps}
    for gap in llm_report.gaps:
        key = (gap.suggested_skill_name or gap.description).lower()
        if key not in known:
            report.gaps.append(gap)
            known.add(key)

    return report


def assess_coverage(
    profile: WorkspaceProfile,
    registry: SkillRegistry,
) -> CoverageReport:
    """
    Deterministic coverage check:
    - Profile script IDs not in any SkillRegistryEntry.source_profile_ids → HIGH gap
    - Profile databases/logs/cloud not represented in registry → MEDIUM gap
    Returns CoverageReport.
    """
    now = datetime.now(timezone.utc)
    gaps: list[CoverageGap] = []
    gap_id = 0

    # Collect all source_profile_ids covered by the registry
    covered_ids: set[str] = set()
    for entry in registry.skills:
        covered_ids.update(getattr(entry, "source_profile_ids", []))

    # Check scripts
    total_capabilities = len(profile.existing_scripts)
    covered_capabilities = 0

    for script in profile.existing_scripts:
        if script.id in covered_ids:
            covered_capabilities += 1
        else:
            gap_id += 1
            gaps.append(CoverageGap(
                id=f"cov-gap-{gap_id:03d}",
                description=f"No skill found for script '{script.name}' ({script.command})",
                priority=CoverageGapPriority.HIGH,
                evidence=[script.source],
                suggested_skill_name=f"script-{script.name.lower().replace(' ', '-')}",
            ))

    # Check databases (MEDIUM if no skill covers them)
    for db in profile.databases:
        if db.id not in covered_ids:
            total_capabilities += 1
            gap_id += 1
            gaps.append(CoverageGap(
                id=f"cov-gap-{gap_id:03d}",
                description=f"No skill for database '{db.id}' ({db.db_type.value})",
                priority=CoverageGapPriority.MEDIUM,
                evidence=db.detection_evidence,
                suggested_skill_name=f"db-query-{db.id}",
            ))
        else:
            covered_capabilities += 1
            total_capabilities += 1

    # Check cloud providers (LOW gap if no skill)
    for cp in profile.cloud_providers:
        cp_id = f"cp-{cp.provider_type.value}"
        if cp_id not in covered_ids:
            total_capabilities += 1
            gap_id += 1
            gaps.append(CoverageGap(
                id=f"cov-gap-{gap_id:03d}",
                description=f"No skill for cloud provider '{cp.provider_type.value}'",
                priority=CoverageGapPriority.LOW,
                evidence=cp.detection_evidence,
                suggested_skill_name=f"cloud-{cp.provider_type.value}",
            ))
        else:
            covered_capabilities += 1
            total_capabilities += 1

    # Also add ERROR-blocked skills as HIGH gaps (FR-039)
    for entry in registry.skills:
        if entry.validation_status == "ERROR":
            gap_id += 1
            gaps.append(CoverageGap(
                id=f"cov-gap-{gap_id:03d}",
                description=f"Skill '{entry.name}' was blocked by validation errors (FR-039)",
                priority=CoverageGapPriority.HIGH,
                evidence=[entry.file_path],
                suggested_skill_name=entry.name,
            ))

    coverage_ratio = covered_capabilities / total_capabilities if total_capabilities > 0 else 1.0

    return CoverageReport(
        run_at=now,
        profile_capabilities_count=total_capabilities,
        skills_count=len(registry.skills),
        coverage_ratio=coverage_ratio,
        gaps=gaps,
        auto_generated_count=0,
    )
