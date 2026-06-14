"""Tests for validation gate (FR-027)."""
import pytest
from datetime import datetime, timezone
from skill_gen.models.skill import SkillFile, SkillType
from skill_gen.models.validation import ValidationResult, ValidationIssue, ValidationSeverity, ValidationIssueType
from skill_gen.models.registry import SkillRegistry, SkillRegistryEntry, AgentFormat
from skill_gen.core.validation.gate import partition_by_gate, apply_validation_to_registry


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


def _make_registry(*names: str) -> SkillRegistry:
    entries = [
        SkillRegistryEntry(
            name=n, description=f"Skill {n}", skill_type=SkillType.SCRIPT_WRAPPER,
            file_path=f"/skills/{n}/SKILL.md",
        )
        for n in names
    ]
    return SkillRegistry(
        workspace_root="/tmp", generated_at=datetime.now(timezone.utc),
        agent_format=AgentFormat.VSCODE, skill_count=len(entries), skills=entries,
    )


def test_apply_validation_sets_error_status():
    """A skill with an ERROR issue gets validation_status=ERROR + warnings (C1)."""
    registry = _make_registry("good", "bad")
    result = ValidationResult(
        overall="FAIL",
        issues=[
            ValidationIssue(
                issue_type=ValidationIssueType.PATH_NOT_FOUND,
                severity=ValidationSeverity.ERROR,
                skill_name="bad", field="commands", message="Path not found",
            )
        ],
        skills_checked=2,
    )
    updated = apply_validation_to_registry(registry, result)
    bad = next(e for e in updated.skills if e.name == "bad")
    good = next(e for e in updated.skills if e.name == "good")
    assert bad.validation_status == "ERROR"
    assert any("path_not_found" in w for w in bad.validation_warnings)
    assert good.validation_status == "PASS"
    assert good.validation_warnings == []


def test_apply_validation_sets_warn_status():
    """A skill with only a WARNING issue gets validation_status=WARN (C1)."""
    registry = _make_registry("warn")
    result = ValidationResult(
        overall="WARN",
        issues=[
            ValidationIssue(
                issue_type=ValidationIssueType.INVALID_REGEX,
                severity=ValidationSeverity.WARNING,
                skill_name="warn", field="commands", message="Invalid regex",
            )
        ],
        skills_checked=1,
    )
    updated = apply_validation_to_registry(registry, result)
    entry = updated.skills[0]
    assert entry.validation_status == "WARN"
    assert len(entry.validation_warnings) == 1


def test_apply_validation_does_not_mutate_input():
    """The helper returns a new registry, leaving the original untouched (C1)."""
    registry = _make_registry("bad")
    result = ValidationResult(
        overall="FAIL",
        issues=[
            ValidationIssue(
                issue_type=ValidationIssueType.PATH_NOT_FOUND,
                severity=ValidationSeverity.ERROR,
                skill_name="bad", field="commands", message="x",
            )
        ],
        skills_checked=1,
    )
    apply_validation_to_registry(registry, result)
    assert registry.skills[0].validation_status == "PASS"  # default, unchanged

