"""Detect databases from migration files and environment variables."""
from __future__ import annotations
import re
from pathlib import Path
from skill_gen.models.workspace_profile import DatabaseComponent, DatabaseType

_DB_ENV_PATTERNS = {
    DatabaseType.POSTGRESQL: re.compile(r'postgresql|postgres', re.I),
    DatabaseType.MYSQL: re.compile(r'mysql', re.I),
    DatabaseType.MONGODB: re.compile(r'mongodb|mongo', re.I),
    DatabaseType.REDIS: re.compile(r'redis', re.I),
    DatabaseType.SQLITE: re.compile(r'sqlite', re.I),
}

_DB_ENV_VAR_NAMES = re.compile(
    r'(DATABASE_URL|DB_URL|MONGODB_URI|MONGO_URL|REDIS_URL|MYSQL_URL|DATABASE_DSN)', re.I
)


def parse_migration_sql(path: Path) -> DatabaseComponent | None:
    if not path.exists():
        return None
    try:
        content = path.read_text(encoding="utf-8")
    except Exception:
        return None

    table_names = re.findall(r'CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?(\w+)', content, re.I)

    if not table_names:
        return None

    return DatabaseComponent(
        id="migration-db",
        db_type=DatabaseType.POSTGRESQL,  # assume PostgreSQL for SQL migrations
        table_names=list(dict.fromkeys(table_names)),  # deduplicate preserving order
        detection_evidence=[str(path)],
    )


def detect_db_from_env(env_vars: dict[str, str]) -> DatabaseComponent | None:
    for key, value in env_vars.items():
        if not _DB_ENV_VAR_NAMES.search(key):
            continue
        for db_type, pattern in _DB_ENV_PATTERNS.items():
            if pattern.search(value) or pattern.search(key):
                return DatabaseComponent(
                    id=f"env-{db_type.value}",
                    db_type=db_type,
                    connection_env_var=key,
                    detection_evidence=[f"env var {key}"],
                )
    return None
