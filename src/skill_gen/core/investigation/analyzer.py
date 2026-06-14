"""Investigation analyzer — orchestrates all parsers to build WorkspaceProfile."""
from __future__ import annotations
import asyncio
from datetime import datetime, timezone
from pathlib import Path
from skill_gen.models.provider import ProviderConfig
from skill_gen.models.workspace_profile import (
    WorkspaceProfile, TechStack, InvestigationStatus,
    DatabaseComponent, LogSource, CloudProvider, ScriptEntry,
)
from skill_gen.core.investigation.parsers import (
    package_parser, ci_parser, db_parser, log_parser, cloud_parser,
)


async def analyze_workspace(
    workspace_root: Path,
    timeout_seconds: int = 60,
    provider: ProviderConfig | None = None,
) -> WorkspaceProfile:
    """Run all parsers concurrently and assemble a WorkspaceProfile.

    When ``provider`` is supplied and credentials are available, the LLM
    investigation agent supplements the deterministic profile (best-effort).
    """
    now = datetime.now(timezone.utc)

    try:
        profile = await asyncio.wait_for(
            _run_analysis(workspace_root),
            timeout=timeout_seconds,
        )
        profile.investigation_status = InvestigationStatus.COMPLETE
    except asyncio.TimeoutError:
        profile = WorkspaceProfile(
            generated_at=now,
            last_updated_at=now,
            workspace_root=workspace_root,
            tech_stack=TechStack(detection_confidence=0.0),
            investigation_status=InvestigationStatus.PARTIAL,
            notes=["Investigation timed out — partial results only"],
        )

    profile = await enrich_profile_with_llm(profile, provider)
    return profile


async def enrich_profile_with_llm(
    profile: WorkspaceProfile,
    provider: ProviderConfig | None,
) -> WorkspaceProfile:
    """Supplement the deterministic profile with LLM-inferred insights.

    No-op (returns the profile unchanged) when no provider credentials are
    available, so the deterministic path stays offline-friendly.
    """
    from skill_gen.utils.provider_factory import llm_available

    if not llm_available(provider):
        return profile

    from skill_gen.agents.investigation_agent import run_investigation_agent

    result = await run_investigation_agent(profile, provider=provider)

    # Fill in script purposes the parsers could not infer.
    if result.inferred_script_purposes:
        for script in profile.existing_scripts:
            if not script.purpose and script.id in result.inferred_script_purposes:
                script.purpose = result.inferred_script_purposes[script.id]

    # Record architectural observations + service boundaries as profile notes.
    for note in result.tech_stack_notes:
        if note not in profile.notes:
            profile.notes.append(note)
    for boundary in result.inferred_service_boundaries:
        marker = f"inferred service boundary: {boundary}"
        if marker not in profile.notes:
            profile.notes.append(marker)

    return profile



async def _run_analysis(workspace_root: Path) -> WorkspaceProfile:
    now = datetime.now(timezone.utc)

    tasks = await asyncio.gather(
        asyncio.to_thread(_parse_packages, workspace_root),
        asyncio.to_thread(_parse_ci, workspace_root),
        asyncio.to_thread(_parse_db, workspace_root),
        asyncio.to_thread(_parse_logs, workspace_root),
        asyncio.to_thread(_parse_cloud, workspace_root),
        return_exceptions=True,
    )

    all_scripts: list[ScriptEntry] = []
    all_databases: list[DatabaseComponent] = []
    all_log_sources: list[LogSource] = []
    all_cloud: list[CloudProvider] = []
    detected_tech: TechStack | None = None

    pkg_result, ci_result, db_result, log_result, cloud_result = tasks

    if not isinstance(pkg_result, Exception) and pkg_result:
        tech, scripts = pkg_result
        if tech:
            detected_tech = tech
        all_scripts.extend(scripts)

    if not isinstance(ci_result, Exception) and ci_result:
        all_scripts.extend(ci_result)

    if not isinstance(db_result, Exception) and db_result:
        dbs, more_scripts = db_result
        all_databases.extend(dbs)
        all_scripts.extend(more_scripts)

    if not isinstance(log_result, Exception) and log_result:
        all_log_sources.extend(log_result)

    if not isinstance(cloud_result, Exception) and cloud_result:
        all_cloud.extend(cloud_result)

    return WorkspaceProfile(
        generated_at=now,
        last_updated_at=now,
        workspace_root=workspace_root,
        tech_stack=detected_tech or TechStack(detection_confidence=0.0),
        existing_scripts=all_scripts,
        databases=all_databases,
        log_sources=all_log_sources,
        cloud_providers=all_cloud,
        investigation_status=InvestigationStatus.COMPLETE,
    )


def _parse_packages(root: Path) -> tuple[TechStack | None, list[ScriptEntry]]:
    scripts: list[ScriptEntry] = []
    tech: TechStack | None = None

    pkg_result = package_parser.parse_package_json(root / "package.json")
    if pkg_result:
        tech, pkg_scripts = pkg_result
        scripts.extend(pkg_scripts)

    py_result = package_parser.parse_pyproject_toml(root / "pyproject.toml")
    if py_result:
        py_tech, py_scripts = py_result
        tech = py_tech if tech is None else tech
        scripts.extend(py_scripts)

    req_result = package_parser.parse_requirements_txt(root / "requirements.txt")
    if req_result and tech is None:
        tech = req_result

    return tech, scripts


def _parse_ci(root: Path) -> list[ScriptEntry]:
    scripts: list[ScriptEntry] = []

    workflows_dir = root / ".github" / "workflows"
    if workflows_dir.exists():
        for yaml_file in workflows_dir.glob("*.yml"):
            scripts.extend(ci_parser.parse_github_actions(yaml_file))
        for yaml_file in workflows_dir.glob("*.yaml"):
            scripts.extend(ci_parser.parse_github_actions(yaml_file))

    scripts.extend(ci_parser.parse_makefile(root / "Makefile"))

    return scripts


def _parse_db(root: Path) -> tuple[list[DatabaseComponent], list[ScriptEntry]]:
    dbs: list[DatabaseComponent] = []
    scripts: list[ScriptEntry] = []

    migrations_dir = root / "migrations"
    if migrations_dir.exists():
        for sql_file in migrations_dir.glob("*.sql"):
            db = db_parser.parse_migration_sql(sql_file)
            if db:
                dbs.append(db)

    env_path = root / ".env.example"
    if not env_path.exists():
        env_path = root / ".env"
    env_vars = cloud_parser.parse_env_file(env_path)
    db = db_parser.detect_db_from_env(env_vars)
    if db and not any(d.connection_env_var == db.connection_env_var for d in dbs):
        dbs.append(db)

    return dbs, scripts


def _parse_logs(root: Path) -> list[LogSource]:
    sources: list[LogSource] = []

    env_path = root / ".env.example"
    if not env_path.exists():
        env_path = root / ".env"
    env_vars = cloud_parser.parse_env_file(env_path)
    sources.extend(log_parser.detect_log_from_env(env_vars))
    sources.extend(log_parser.detect_structlog_config(root / "pyproject.toml"))

    return sources


def _parse_cloud(root: Path) -> list[CloudProvider]:
    env_path = root / ".env.example"
    if not env_path.exists():
        env_path = root / ".env"
    env_vars = cloud_parser.parse_env_file(env_path)
    return cloud_parser.detect_cloud_from_env(env_vars)
