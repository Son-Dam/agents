"""Tests for db_parser — detects databases and table names."""
import pytest
from pathlib import Path
from skill_gen.core.investigation.parsers.db_parser import (
    parse_migration_sql, detect_db_from_env,
)
from skill_gen.models.workspace_profile import DatabaseComponent, DatabaseType

FIXTURES = Path(__file__).parent.parent / "fixtures" / "sample_repo"


def test_parse_migration_sql_extracts_tables():
    db = parse_migration_sql(FIXTURES / "migrations" / "0001_initial.sql")
    assert db is not None
    assert "users" in db.table_names
    assert "orders" in db.table_names


def test_detect_db_from_env_postgresql():
    env_vars = {"DATABASE_URL": "postgresql://user:pass@localhost:5432/mydb"}
    db = detect_db_from_env(env_vars)
    assert db is not None
    assert db.db_type == DatabaseType.POSTGRESQL
    assert db.connection_env_var == "DATABASE_URL"


def test_detect_db_from_env_none_when_no_db():
    result = detect_db_from_env({"PORT": "8080"})
    assert result is None
