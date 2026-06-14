"""Skill file generator — maps profile components to SkillFile objects."""
from __future__ import annotations
import textwrap
from skill_gen.models.provider import ProviderConfig
from skill_gen.models.workspace_profile import (
    WorkspaceProfile, DatabaseComponent, DatabaseType, LogSource,
    CloudProvider, CloudProviderType, ScriptEntry,
)
from skill_gen.models.skill import SkillFile, SkillType, SkillInput, SkillOutput


def generate_skills_from_profile(profile: WorkspaceProfile) -> list[SkillFile]:
    """Generate SkillFile objects from a WorkspaceProfile. No LLM calls."""
    skills: list[SkillFile] = []

    for db in profile.databases:
        skill = _generate_db_skill(db)
        if skill:
            skills.append(skill)

    for log_src in profile.log_sources:
        skill = _generate_log_skill(log_src)
        if skill:
            skills.append(skill)

    for cp in profile.cloud_providers:
        skill = _generate_cloud_skill(cp)
        if skill:
            skills.append(skill)

    for script in profile.existing_scripts:
        skill = _generate_script_skill(script)
        if skill:
            skills.append(skill)

    return skills


async def generate_skills_with_llm(
    profile: WorkspaceProfile,
    provider: ProviderConfig | None,
) -> list[SkillFile]:
    """Deterministic skills plus LLM-generated supplements (deduped by name).

    Falls back to the deterministic list when no provider credentials are
    available, so the generate flow stays offline-friendly.
    """
    skills = generate_skills_from_profile(profile)

    from skill_gen.utils.provider_factory import llm_available

    if not llm_available(provider):
        return skills

    from skill_gen.agents.generation_agent import run_generation_agent

    result = await run_generation_agent(profile, provider=provider)
    existing_names = {s.name for s in skills}
    for extra in result.skills:
        if extra.name not in existing_names:
            skills.append(extra)
            existing_names.add(extra.name)

    return skills



def _generate_db_skill(db: DatabaseComponent) -> SkillFile | None:
    if db.db_type == DatabaseType.REDIS:
        cmd = "redis-cli --url $REDIS_URL ping"
        desc = "Check Redis connectivity and run Redis CLI commands"
        body = textwrap.dedent(f"""\
            # Redis CLI — {db.id}

            Connects to Redis via `$REDIS_URL` and runs CLI commands.

            ## Check Connection
            ```bash
            redis-cli --url $REDIS_URL ping
            ```

            ## List Keys
            ```bash
            redis-cli --url $REDIS_URL keys '*'
            ```
        """)
        return SkillFile(
            skill_type=SkillType.DB_QUERY,
            name=f"redis-{db.id}",
            description=desc,
            commands=[cmd],
            body=body,
            source_profile_ids=[db.id],
            triggers=["redis", "cache", "redis-cli"],
            inputs=[SkillInput(name="command", description="Redis CLI command to run", required=False)],
        )

    conn_env = db.connection_env_var or "DATABASE_URL"
    tables_str = ", ".join(db.table_names[:5]) if db.table_names else "users, orders"

    if db.db_type == DatabaseType.POSTGRESQL:
        first_table = db.table_names[0] if db.table_names else "users"
        cmd = f"psql ${conn_env} -c 'SELECT COUNT(*) FROM {first_table}'"
    elif db.db_type == DatabaseType.MYSQL:
        first_table = db.table_names[0] if db.table_names else "users"
        cmd = f"mysql $MYSQL_HOST -e 'SELECT COUNT(*) FROM {first_table}'"
    else:
        cmd = "sqlite3 $DATABASE_PATH '.tables'"

    body = textwrap.dedent(f"""\
        # Database Query — {db.db_type.value} ({db.id})

        Runs queries against the {db.db_type.value} database via `${conn_env}`.

        ## Check Tables
        Available tables: `{tables_str}`

        ## Row Count
        ```bash
        {cmd}
        ```
    """)

    return SkillFile(
        skill_type=SkillType.DB_QUERY,
        name=f"db-query-{db.id}",
        description=f"Query {db.db_type.value} database ({db.id})",
        commands=[cmd],
        body=body,
        source_profile_ids=[db.id],
        triggers=["database", "query", "sql", db.db_type.value],
        inputs=[SkillInput(name="query", description="SQL query to execute", required=False)],
    )


def _generate_log_skill(log: LogSource) -> SkillFile | None:
    if log.log_type == "cloud_logging":
        project = log.cloud_target or "PROJECT_ID"
        cmd = f"gcloud logging read 'severity>=ERROR' --project={project} --limit=50"
        body = textwrap.dedent(f"""\
            # Cloud Logging — {log.id}

            Reads logs from Google Cloud Logging for project `{project}`.

            ## Recent Errors
            ```bash
            {cmd}
            ```

            ## Tail Logs (last 1 hour)
            ```bash
            gcloud logging read 'severity>=INFO' --project={project} --freshness=1h --limit=100
            ```
        """)
        return SkillFile(
            skill_type=SkillType.CLOUD_LOG,
            name=f"cloud-logs-{log.id}",
            description=f"Read logs from Google Cloud Logging (project: {project})",
            commands=[cmd],
            body=body,
            source_profile_ids=[log.id],
            triggers=["logs", "cloud logging", "gcloud", "errors"],
        )

    if log.log_type == "file" and log.file_paths:
        log_path = log.file_paths[0]
        cmd = f"grep -n 'ERROR\\|CRITICAL\\|FATAL' {log_path} | tail -50"
        body = textwrap.dedent(f"""\
            # Log Extraction — {log.id}

            Extracts log entries from `{log_path}`.

            ## Recent Errors
            ```bash
            {cmd}
            ```

            ## Tail Logs
            ```bash
            tail -f {log_path}
            ```

            ## Search by Pattern
            ```bash
            grep -n 'PATTERN' {log_path}
            ```
        """)
        return SkillFile(
            skill_type=SkillType.LOG_EXTRACTION,
            name=f"log-extract-{log.id}",
            description=f"Extract and search log entries from {log_path}",
            commands=[cmd],
            body=body,
            source_profile_ids=[log.id],
            triggers=["logs", "errors", "grep", "tail"],
        )

    return None


def _generate_cloud_skill(cp: CloudProvider) -> SkillFile | None:
    if cp.provider_type == CloudProviderType.GCP:
        project = cp.project_id or "PROJECT_ID"
        region = cp.region or "us-central1"
        cmd = f"gcloud run services list --project={project} --region={region}"
        body = textwrap.dedent(f"""\
            # GCP Cloud Run — {project}

            Lists and manages Cloud Run services for project `{project}`.

            ## List Services
            ```bash
            {cmd}
            ```

            ## Deploy Service
            ```bash
            gcloud run deploy SERVICE_NAME --image IMAGE_URL --project={project} --region={region}
            ```
        """)
        return SkillFile(
            skill_type=SkillType.CLOUD_LOG,
            name=f"gcp-cloud-run-{project}",
            description=f"Manage GCP Cloud Run services (project: {project})",
            commands=[cmd],
            body=body,
            source_profile_ids=[f"cp-{cp.provider_type.value}"],
            triggers=["gcloud", "cloud run", "deploy", "gcp"],
        )

    if cp.provider_type == CloudProviderType.AWS:
        cmd = "aws ecs list-services --region us-east-1"
        body = textwrap.dedent(f"""\
            # AWS ECS

            Lists and manages AWS ECS services.

            ## List Services
            ```bash
            {cmd}
            ```
        """)
        return SkillFile(
            skill_type=SkillType.CLOUD_LOG,
            name="aws-ecs",
            description="Manage AWS ECS services",
            commands=[cmd],
            body=body,
            source_profile_ids=[f"cp-{cp.provider_type.value}"],
            triggers=["aws", "ecs", "deploy"],
        )

    return None


def _generate_script_skill(script: ScriptEntry) -> SkillFile | None:
    if not script.command:
        return None

    safe_name = script.name.lower().replace(" ", "-").replace("/", "-")
    purpose = script.purpose or f"Runs: {script.command}"

    body = textwrap.dedent(f"""\
        # {script.name}

        {purpose}

        ## Run
        ```bash
        {script.command}
        ```

        Source: `{script.source}`
    """)

    return SkillFile(
        skill_type=SkillType.SCRIPT_WRAPPER,
        name=f"script-{safe_name}",
        description=purpose,
        commands=[script.command],
        body=body,
        source_profile_ids=[script.id],
        triggers=[script.name.lower(), script.source.lower()],
    )
