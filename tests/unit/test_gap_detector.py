"""Tests for gap_detector — detects profile gaps requiring developer input."""
import pytest
from skill_gen.core.interview.gap_detector import detect_gaps
from skill_gen.models.workspace_profile import (
    WorkspaceProfile, TechStack, LogSource, DatabaseComponent, DatabaseType,
    CloudProvider, CloudProviderType, ScriptEntry, GapCategory, InvestigationStatus,
)
from datetime import datetime, timezone


def _make_profile(**kwargs) -> WorkspaceProfile:
    now = datetime.now(timezone.utc)
    defaults = dict(
        generated_at=now, last_updated_at=now,
        workspace_root="/tmp/test",
        tech_stack=TechStack(detection_confidence=0.9),
        investigation_status=InvestigationStatus.COMPLETE,
    )
    defaults.update(kwargs)
    return WorkspaceProfile(**defaults)


def test_detects_log_path_ambiguous():
    profile = _make_profile(
        log_sources=[LogSource(id="log1", log_type="file", file_paths=[], detection_evidence=[])]
    )
    gaps = detect_gaps(profile)
    categories = [g.category for g in gaps]
    assert GapCategory.LOG_PATH_AMBIGUOUS in categories


def test_detects_db_connection_missing():
    profile = _make_profile(
        databases=[DatabaseComponent(id="db1", db_type=DatabaseType.POSTGRESQL,
                                     connection_env_var=None, detection_evidence=[])]
    )
    gaps = detect_gaps(profile)
    categories = [g.category for g in gaps]
    assert GapCategory.DB_CONNECTION_MISSING in categories


def test_detects_cloud_project_unknown():
    profile = _make_profile(
        cloud_providers=[CloudProvider(provider_type=CloudProviderType.GCP,
                                        project_id=None, detection_evidence=[])]
    )
    gaps = detect_gaps(profile)
    categories = [g.category for g in gaps]
    assert GapCategory.CLOUD_PROJECT_UNKNOWN in categories


def test_detects_script_purpose_unclear():
    profile = _make_profile(
        existing_scripts=[ScriptEntry(id="s1", source="Makefile", name="make x",
                                       command="./mystery.sh", purpose=None, detection_evidence=[])]
    )
    gaps = detect_gaps(profile)
    categories = [g.category for g in gaps]
    assert GapCategory.SCRIPT_PURPOSE_UNCLEAR in categories


def test_no_gaps_when_everything_resolved():
    profile = _make_profile(
        databases=[DatabaseComponent(id="db1", db_type=DatabaseType.POSTGRESQL,
                                     connection_env_var="DATABASE_URL", detection_evidence=[])],
        log_sources=[LogSource(id="log1", log_type="file", file_paths=["/var/log/app.log"],
                               detection_evidence=[])],
        cloud_providers=[CloudProvider(provider_type=CloudProviderType.GCP,
                                        project_id="my-project", detection_evidence=[])],
        existing_scripts=[ScriptEntry(id="s1", source="Makefile", name="make test",
                                       command="pytest", purpose="Run tests", detection_evidence=[])],
    )
    gaps = detect_gaps(profile)
    assert len(gaps) == 0


def test_limits_to_10_gaps():
    scripts = [ScriptEntry(id=f"s{i}", source="Makefile", name=f"make x{i}",
                           command=f"./cmd{i}.sh", purpose=None, detection_evidence=[])
               for i in range(20)]
    profile = _make_profile(existing_scripts=scripts)
    gaps = detect_gaps(profile)
    assert len(gaps) <= 10


def test_gap_context_contains_field_info():
    profile = _make_profile(
        databases=[DatabaseComponent(id="db1", db_type=DatabaseType.POSTGRESQL,
                                     connection_env_var=None, detection_evidence=[])]
    )
    gaps = detect_gaps(profile)
    db_gap = next(g for g in gaps if g.category == GapCategory.DB_CONNECTION_MISSING)
    # Context must contain useful info for the agent to generate a specific question
    assert len(db_gap.context) > 0
