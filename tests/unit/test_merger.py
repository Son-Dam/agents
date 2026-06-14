"""Tests for merger — applies InterviewAnswer list to WorkspaceProfile."""
import pytest
from datetime import datetime, timezone
from skill_gen.core.interview.merger import apply_answers
from skill_gen.models.workspace_profile import (
    WorkspaceProfile, TechStack, WorkspaceGap, InterviewAnswer, GapCategory,
    InvestigationStatus, DatabaseComponent, DatabaseType, LogSource,
)


def _now():
    return datetime.now(timezone.utc)


def _make_profile_with_gaps() -> WorkspaceProfile:
    return WorkspaceProfile(
        generated_at=_now(), last_updated_at=_now(),
        workspace_root="/tmp/test",
        tech_stack=TechStack(detection_confidence=0.9),
        investigation_status=InvestigationStatus.COMPLETE,
        log_sources=[LogSource(id="log-1", log_type="file", file_paths=[])],
        databases=[DatabaseComponent(id="db-1", db_type=DatabaseType.POSTGRESQL)],
        gaps=[
            WorkspaceGap(id="gap-1", category=GapCategory.LOG_PATH_AMBIGUOUS,
                         description="Log path unclear", context="empty LOG_FILE",
                         candidates=["/var/log/app.log"], target_id="log-1"),
            WorkspaceGap(id="gap-2", category=GapCategory.DB_CONNECTION_MISSING,
                         description="DB connection missing", context="no conn env var",
                         target_id="db-1"),
        ]
    )


def test_apply_answers_marks_gap_resolved():
    profile = _make_profile_with_gaps()
    answers = [
        InterviewAnswer(id="a1", gap_id="gap-1", question="Where is the log file?",
                        answer="/var/log/app.log", answered_at=_now())
    ]
    updated = apply_answers(profile, answers)
    gap = next(g for g in updated.gaps if g.id == "gap-1")
    assert gap.resolved is True


def test_apply_answers_sets_applied_to_profile():
    profile = _make_profile_with_gaps()
    answers = [
        InterviewAnswer(id="a1", gap_id="gap-1", question="?", answer="/var/log/app.log",
                        answered_at=_now())
    ]
    updated = apply_answers(profile, answers)
    answer = next(a for a in updated.interview_answers if a.id == "a1")
    assert answer.applied_to_profile is True


def test_log_path_answer_written_to_profile():
    """The answer value is actually written into log_source.file_paths (C2)."""
    profile = _make_profile_with_gaps()
    answers = [
        InterviewAnswer(id="a1", gap_id="gap-1", question="?", answer="/var/log/myapp.log",
                        answered_at=_now())
    ]
    updated = apply_answers(profile, answers)
    log = next(l for l in updated.log_sources if l.id == "log-1")
    assert "/var/log/myapp.log" in log.file_paths


def test_db_connection_answer_written_to_profile():
    """The answer value is actually written into database.connection_env_var (C2)."""
    profile = _make_profile_with_gaps()
    answers = [
        InterviewAnswer(id="a2", gap_id="gap-2", question="?", answer="DATABASE_URL",
                        answered_at=_now())
    ]
    updated = apply_answers(profile, answers)
    db = next(d for d in updated.databases if d.id == "db-1")
    assert db.connection_env_var == "DATABASE_URL"


def test_apply_does_not_mutate_input_profile():
    """apply_answers returns a new profile; the original is unchanged (C2)."""
    profile = _make_profile_with_gaps()
    answers = [
        InterviewAnswer(id="a2", gap_id="gap-2", question="?", answer="DATABASE_URL",
                        answered_at=_now())
    ]
    apply_answers(profile, answers)
    assert profile.databases[0].connection_env_var is None


def test_unanswered_gaps_remain_unresolved():
    profile = _make_profile_with_gaps()
    answers = [
        InterviewAnswer(id="a1", gap_id="gap-1", question="?", answer="yes", answered_at=_now())
    ]
    updated = apply_answers(profile, answers)
    gap2 = next(g for g in updated.gaps if g.id == "gap-2")
    assert gap2.resolved is False


def test_deferred_gaps_marked_with_deferred_flag():
    profile = _make_profile_with_gaps()
    updated = apply_answers(profile, [], defer_unanswered=True)
    for gap in updated.gaps:
        assert gap.deferred is True


def test_apply_preserves_existing_answers():
    profile = _make_profile_with_gaps()
    # Pre-add one answer
    first_answer = InterviewAnswer(id="a0", gap_id="gap-1", question="?",
                                    answer="existing", answered_at=_now(), applied_to_profile=True)
    profile.gaps[0].resolved = True
    profile.interview_answers.append(first_answer)

    new_answers = [InterviewAnswer(id="a1", gap_id="gap-2", question="?", answer="new", answered_at=_now())]
    updated = apply_answers(profile, new_answers)

    ids = [a.id for a in updated.interview_answers]
    assert "a0" in ids
    assert "a1" in ids
