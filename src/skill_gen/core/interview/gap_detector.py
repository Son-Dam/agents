"""Detect workspace profile gaps requiring developer input."""
from __future__ import annotations
from skill_gen.models.workspace_profile import (
    WorkspaceProfile, WorkspaceGap, GapCategory,
)

_MAX_GAPS_PER_RUN = 10


def detect_gaps(profile: WorkspaceProfile) -> list[WorkspaceGap]:
    """
    Scan WorkspaceProfile for missing/ambiguous fields.
    Returns at most _MAX_GAPS_PER_RUN gaps, deduplicated.
    """
    gaps: list[WorkspaceGap] = []
    gap_id_counter = 0

    def _add_gap(
        category: GapCategory,
        description: str,
        context: str,
        candidates: list[str] | None = None,
        target_id: str | None = None,
    ) -> None:
        nonlocal gap_id_counter
        if len(gaps) >= _MAX_GAPS_PER_RUN:
            return
        gap_id_counter += 1
        gaps.append(WorkspaceGap(
            id=f"gap-detected-{gap_id_counter:03d}",
            category=category,
            description=description,
            context=context,
            candidates=list(candidates or []),
            target_id=target_id,
        ))

    # Check log sources for missing file paths
    for log in profile.log_sources:
        if log.log_type == "file" and not log.file_paths:
            _add_gap(
                GapCategory.LOG_PATH_AMBIGUOUS,
                f"Cannot determine log file path for log source '{log.id}'",
                f"Log source '{log.id}' has log_type='file' but no file_paths configured. "
                f"Detection evidence: {log.detection_evidence}",
                ["/var/log/app.log", "logs/app.log", "tmp/app.log"],
                target_id=log.id,
            )

    # Check databases for missing connection env vars
    for db in profile.databases:
        if db.connection_env_var is None:
            _add_gap(
                GapCategory.DB_CONNECTION_MISSING,
                f"Database '{db.id}' ({db.db_type.value}) has no connection env var",
                f"Database '{db.id}' of type {db.db_type.value} was detected but no "
                f"connection env var (e.g. DATABASE_URL) could be identified. "
                f"Detection evidence: {db.detection_evidence}",
                ["DATABASE_URL", "DB_URL", "DATABASE_DSN"],
                target_id=db.id,
            )

    # Check cloud providers for missing project IDs
    for cp in profile.cloud_providers:
        if cp.project_id is None:
            _add_gap(
                GapCategory.CLOUD_PROJECT_UNKNOWN,
                f"Cloud provider '{cp.provider_type.value}' has no project ID",
                f"Cloud provider {cp.provider_type.value} detected (via {cp.detection_evidence}) "
                f"but project ID could not be determined. Required for CLI commands.",
                [],
                target_id=f"cp-{cp.provider_type.value}",
            )

    # Check scripts for unclear purposes
    for script in profile.existing_scripts:
        if not script.purpose:
            _add_gap(
                GapCategory.SCRIPT_PURPOSE_UNCLEAR,
                f"Script '{script.name}' purpose is unknown",
                f"Script '{script.name}' runs command '{script.command}' (from {script.source}) "
                f"but its purpose could not be inferred. This affects skill generation quality.",
                ["build", "test", "deploy", "lint", "migrate", "seed"],
                target_id=script.id,
            )

    # Check for very low confidence tech stack
    if profile.tech_stack.detection_confidence < 0.5:
        _add_gap(
            GapCategory.TECH_STACK_UNCERTAIN,
            "Tech stack could not be determined with confidence",
            f"Tech stack detection confidence is {profile.tech_stack.detection_confidence:.0%}. "
            f"Detected languages: {[l.language for l in profile.tech_stack.languages]}",
            ["Python", "JavaScript/TypeScript", "Go", "Java", "C#"],
        )

    return gaps[:_MAX_GAPS_PER_RUN]
