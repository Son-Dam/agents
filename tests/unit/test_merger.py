"""Tests for merger — applies InterviewAnswer list to WorkspaceProfile."""
import pytest
from datetime import datetime, timezone
from skill_gen.core.interview.merger import apply_answers
from skill_gen.models.workspace_profile import (
    WorkspaceProfile, TechStack, WorkspaceGap, InterviewAnswer, GapCategory,
    InvestigationStatus,
)


def _now():
    return datetime.now(timezone.utc)


def _make_profile_with_gaps() -> WorkspaceProfile:
    return WorkspaceProfile(
        generated_at=_now(), last_updated_at=_now(),
        workspace_root="/tmp/test",
        tech_stack=TechStack(detection_confidence=0.9),
        investigation_status=InvestigationStatus.COMPLETE,
        gaps=[
            WorkspaceGap(id="gap-1", category=GapCategory.LOG_PATH_AMBIGUOUS,
                         description="Log path unclear", context="empty LOG_FILE",
                         candidates=["/var/log/app.log"]),
            WorkspaceGap(id="gap-2", category=GapCategory.DB_CONNECTION_MISSING,
                         description="DB connection missing", context="no conn env var"),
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
        InterviewAnswer(id="a1", gap_id="gap-1", question="?", answer="yes", answered_at=_now())
    ]
    updated = apply_answers(profile, answers)
    answer = next(a for a in updated.interview_answers if a.id == "a1")
    assert answer.applied_to_profile is True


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
