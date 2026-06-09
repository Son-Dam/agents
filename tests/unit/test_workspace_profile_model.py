"""Tests for WorkspaceProfile and all sub-entities."""
import pytest
from datetime import datetime, timezone
from pathlib import Path
from skill_gen.models.workspace_profile import (
    WorkspaceProfile, TechStack, LanguageDetection, FrameworkDetection,
    ServiceComponent, DatabaseComponent, LogSource, CloudProvider,
    ScriptEntry, WorkspaceGap, InterviewAnswer, GapCategory,
    InvestigationStatus, DatabaseType, CloudProviderType,
)


def test_workspace_profile_construction():
    profile = WorkspaceProfile(
        generated_at=datetime.now(timezone.utc),
        last_updated_at=datetime.now(timezone.utc),
        workspace_root=Path("/tmp/my-repo"),
        tech_stack=TechStack(detection_confidence=0.9),
        investigation_status=InvestigationStatus.COMPLETE,
    )
    assert profile.schema_version == "1.0"
    assert profile.services == []
    assert profile.gaps == []


def test_workspace_gap_resolved_state():
    gap = WorkspaceGap(
        id="gap-log-001",
        category=GapCategory.LOG_PATH_AMBIGUOUS,
        description="Multiple log paths found",
        context="Found /var/log/app and /opt/service/logs",
    )
    assert gap.resolved is False
    assert gap.deferred is False
    gap.resolved = True
    assert gap.resolved is True


def test_workspace_gap_deferred_state():
    gap = WorkspaceGap(
        id="gap-db-001",
        category=GapCategory.DB_CONNECTION_MISSING,
        description="No DB connection found",
        context="Database detected but no env var",
        deferred=True,
    )
    assert gap.deferred is True
    assert gap.resolved is False


def test_tech_stack_defaults():
    stack = TechStack(detection_confidence=0.8)
    assert stack.languages == []
    assert stack.frameworks == []
    assert stack.runtimes == []


def test_interview_answer_linking():
    answer = InterviewAnswer(
        id="answer-001",
        gap_id="gap-log-001",
        question="Which log file is primary?",
        answer="/var/log/app/app.log",
        answered_at=datetime.now(timezone.utc),
    )
    assert answer.applied_to_profile is False
    assert answer.gap_id == "gap-log-001"
