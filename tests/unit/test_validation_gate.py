"""Tests for validation gate (FR-027)."""
import pytest
from skill_gen.models.skill import SkillFile, SkillType
from skill_gen.models.validation import ValidationResult, ValidationIssue, ValidationSeverity, ValidationIssueType
from skill_gen.core.validation.gate import partition_by_gate


def _make_skill(name: str) -> SkillFile:
    return SkillFile(
        skill_type=SkillType.SCRIPT_WRAPPER, name=name,
        description="Test", commands=["echo hello"],
        body="# Test\n```bash\necho hello\n```",
    )


def test_blocked_skill_not_in_allowed():
    skills = [_make_skill("good-skill"), _make_skill("bad-skill")]
    result = ValidationResult(
        overall="FAIL",
        issues=[
            ValidationIssue(
                issue_type=ValidationIssueType.PATH_NOT_FOUND,
                severity=ValidationSeverity.ERROR,
                skill_name="bad-skill",
                field="commands",
                message="Path not found",
            )
        ],
        skills_checked=2,
    )
    allowed, blocked = partition_by_gate(skills, result)
    assert any(s.name == "bad-skill" for s in blocked)
    assert not any(s.name == "bad-skill" for s in allowed)


def test_clean_skill_in_allowed():
    skills = [_make_skill("good-skill"), _make_skill("bad-skill")]
    result = ValidationResult(
        overall="FAIL",
        issues=[
            ValidationIssue(
                issue_type=ValidationIssueType.PATH_NOT_FOUND,
                severity=ValidationSeverity.ERROR,
                skill_name="bad-skill",
                field="commands",
                message="Path not found",
            )
        ],
        skills_checked=2,
    )
    allowed, blocked = partition_by_gate(skills, result)
    assert any(s.name == "good-skill" for s in allowed)
    assert not any(s.name == "good-skill" for s in blocked)


def test_warning_skill_not_blocked():
    skills = [_make_skill("warn-skill")]
    result = ValidationResult(
        overall="WARN",
        issues=[
            ValidationIssue(
                issue_type=ValidationIssueType.INVALID_REGEX,
                severity=ValidationSeverity.WARNING,
                skill_name="warn-skill",
                field="commands",
                message="Invalid regex",
            )
        ],
        skills_checked=1,
    )
    allowed, blocked = partition_by_gate(skills, result)
    assert any(s.name == "warn-skill" for s in allowed)
    assert len(blocked) == 0
