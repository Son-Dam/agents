"""Tests for agent output contract models."""
import pytest
from skill_gen.models.agent_contracts import (
    InvestigationResult, InterviewResult, GenerationResult,
    RefinementResult, CompositionResult,
)
from skill_gen.models.skill import SkillFile, SkillType


def test_investigation_result_defaults():
    r = InvestigationResult()
    assert r.inferred_service_boundaries == []
    assert r.inferred_script_purposes == {}


def test_interview_result_required_fields():
    r = InterviewResult(
        gap_id="gap-log-001",
        question_text="Which log file is primary?",
    )
    assert r.gap_id == "gap-log-001"
    assert r.answer_options == []
    assert r.default_answer is None


def test_generation_result_empty():
    r = GenerationResult()
    assert r.skills == []
    assert r.skipped_capabilities == []


def _make_skill() -> SkillFile:
    return SkillFile(
        skill_type=SkillType.LOG_EXTRACTION,
        name="test-skill",
        description="test",
        commands=["echo hello"],
        body="## Test",
    )


def test_refinement_result_construction():
    skill = _make_skill()
    r = RefinementResult(
        skill_name="test-skill",
        refined_skill=skill,
    )
    assert r.applied_fixes == []
    assert r.unchanged_fields == []


def test_composition_result_defaults():
    r = CompositionResult()
    assert r.workflows == []
    assert r.skipped_patterns == []
