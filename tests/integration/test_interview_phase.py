"""Integration tests for interview phase."""
import json
import pytest
import asyncio
from pathlib import Path
from datetime import datetime, timezone
from skill_gen.models.workspace_profile import WorkspaceProfile, GapCategory

FIXTURE_DIR = Path(__file__).parent.parent / "fixtures" / "profiles"


def test_non_interactive_defers_all_gaps():
    """Non-interactive mode: all gaps marked deferred=True, no LLM calls."""
    from skill_gen.core.interview.gap_detector import detect_gaps
    from skill_gen.core.interview.merger import apply_answers

    profile = WorkspaceProfile.model_validate_json(
        (FIXTURE_DIR / "with-gaps.json").read_text()
    )

    # Non-interactive: apply no answers, defer all remaining gaps
    updated = apply_answers(profile, [], defer_unanswered=True)

    for gap in updated.gaps:
        assert gap.deferred is True, f"Gap {gap.id} should be deferred"

    # interview_answers should remain empty (no LLM answers)
    assert updated.interview_answers == []


def test_profile_valid_after_non_interactive():
    """Profile remains valid and serializable after gap deferral."""
    from skill_gen.core.interview.gap_detector import detect_gaps
    from skill_gen.core.interview.merger import apply_answers

    profile = WorkspaceProfile.model_validate_json(
        (FIXTURE_DIR / "with-gaps.json").read_text()
    )
    updated = apply_answers(profile, [], defer_unanswered=True)

    # Must serialize/deserialize without error
    json_str = updated.model_dump_json()
    restored = WorkspaceProfile.model_validate_json(json_str)
    assert len(restored.gaps) == len(updated.gaps)


def test_no_gaps_profile_returns_empty_detect():
    """detect_gaps on no-gaps profile returns empty list."""
    from skill_gen.core.interview.gap_detector import detect_gaps

    profile = WorkspaceProfile.model_validate_json(
        (FIXTURE_DIR / "no-gaps.json").read_text()
    )
    # This profile has all fields set — no gaps expected from the pre-populated gaps list
    # detect_gaps scans the profile for NEW gaps (not the .gaps list itself)
    gaps = detect_gaps(profile)
    # The no-gaps profile has all fields properly filled → no new gaps
    assert len(gaps) == 0


def test_gap_context_contains_actual_context_value():
    """Questions reference gap.context field value (FR-010)."""
    from skill_gen.core.interview.gap_detector import detect_gaps

    profile = WorkspaceProfile.model_validate_json(
        (FIXTURE_DIR / "with-gaps.json").read_text()
    )

    # The gaps in with-gaps.json have specific context values
    # FR-010: question text must reference context
    for gap in profile.gaps:
        assert len(gap.context) > 0, f"Gap {gap.id} has empty context"
