"""Coverage assessor — deterministic gap detection + FR-039 ERROR-blocked re-generation."""
from __future__ import annotations
from datetime import datetime, timezone
from skill_gen.models.workspace_profile import WorkspaceProfile
from skill_gen.models.registry import SkillRegistry
from skill_gen.models.coverage import CoverageReport, CoverageGap, CoverageGapPriority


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
