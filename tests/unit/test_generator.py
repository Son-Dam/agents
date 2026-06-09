"""Tests for skill file generator — produces correct skill types from profile components."""
import pytest
from pathlib import Path
from skill_gen.core.generation.generator import generate_skills_from_profile
from skill_gen.models.workspace_profile import (
    WorkspaceProfile, TechStack, DatabaseComponent, DatabaseType, LogSource,
    CloudProvider, CloudProviderType, ScriptEntry, InvestigationStatus,
)
from skill_gen.models.skill import SkillType
from datetime import datetime, timezone


def _make_profile(**kwargs) -> WorkspaceProfile:
    now = datetime.now(timezone.utc)
    defaults = dict(
        generated_at=now, last_updated_at=now, workspace_root="/tmp/test",
        tech_stack=TechStack(detection_confidence=0.9),
        investigation_status=InvestigationStatus.COMPLETE,
    )
    defaults.update(kwargs)
    return WorkspaceProfile(**defaults)


def test_generates_db_skill_for_postgres():
    profile = _make_profile(
        databases=[DatabaseComponent(id="db1", db_type=DatabaseType.POSTGRESQL,
                                     connection_env_var="DATABASE_URL",
                                     table_names=["users", "orders"], detection_evidence=[])]
    )
    skills = generate_skills_from_profile(profile)
    db_skills = [s for s in skills if s.skill_type == SkillType.DB_QUERY]
    assert len(db_skills) >= 1
    # No {{...}} in commands
    for skill in db_skills:
        for cmd in skill.commands:
            assert "{{" not in cmd


def test_generates_log_skill_for_file_log():
    profile = _make_profile(
        log_sources=[LogSource(id="log1", log_type="file",
                               file_paths=["/var/log/app.log"], detection_evidence=[])]
    )
    skills = generate_skills_from_profile(profile)
    log_skills = [s for s in skills if s.skill_type == SkillType.LOG_EXTRACTION]
    assert len(log_skills) >= 1
    # Command must reference the actual path
    assert any("/var/log/app.log" in cmd for s in log_skills for cmd in s.commands)


def test_generates_cloud_log_skill_for_gcp():
    profile = _make_profile(
        cloud_providers=[CloudProvider(provider_type=CloudProviderType.GCP,
                                        project_id="my-project-123", cli_tool="gcloud",
                                        detection_evidence=[])]
    )
    skills = generate_skills_from_profile(profile)
    cloud_skills = [s for s in skills if s.skill_type == SkillType.CLOUD_LOG]
    assert len(cloud_skills) >= 1
    assert any("gcloud" in cmd for s in cloud_skills for cmd in s.commands)


def test_generates_script_skill_for_make_target():
    profile = _make_profile(
        existing_scripts=[ScriptEntry(id="make-test", source="Makefile", name="make test",
                                       command="pytest tests/ --cov=src",
                                       purpose="Run tests", detection_evidence=[])]
    )
    skills = generate_skills_from_profile(profile)
    script_skills = [s for s in skills if s.skill_type == SkillType.SCRIPT_WRAPPER]
    assert len(script_skills) >= 1
    assert any("pytest" in cmd for s in script_skills for cmd in s.commands)


def test_no_skills_for_empty_profile():
    profile = _make_profile()
    skills = generate_skills_from_profile(profile)
    assert skills == []
