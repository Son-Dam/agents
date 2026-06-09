"""Tests for ValidationIssue and ValidationResult."""
import pytest
from datetime import datetime, timezone
from skill_gen.models.validation import (
    ValidationIssue, ValidationResult, ValidationSeverity, ValidationIssueType,
)


def test_validation_severity_enum():
    assert ValidationSeverity.ERROR == "error"
    assert ValidationSeverity.WARNING == "warning"
    assert ValidationSeverity.CONFLICT == "conflict"


def test_validation_result_pass():
    result = ValidationResult(
        run_at=datetime.now(timezone.utc),
        skills_checked=3,
        issues=[],
        auto_fixed_count=0,
        pass_count=3,
        warn_count=0,
        error_count=0,
        overall="PASS",
    )
    assert result.overall == "PASS"


def test_validation_result_warn():
    issue = ValidationIssue(
        severity=ValidationSeverity.WARNING,
        issue_type=ValidationIssueType.REGEX_INVALID,
        skill_name="extract-errors",
        field="commands[0]",
        message="Invalid regex pattern",
    )
    result = ValidationResult(
        run_at=datetime.now(timezone.utc),
        skills_checked=1,
        issues=[issue],
        auto_fixed_count=0,
        pass_count=0,
        warn_count=1,
        error_count=0,
        overall="WARN",
    )
    assert result.overall == "WARN"
    assert len(result.issues) == 1


def test_validation_result_fail():
    issue = ValidationIssue(
        severity=ValidationSeverity.ERROR,
        issue_type=ValidationIssueType.PATH_NOT_FOUND,
        skill_name="query-db",
        field="commands[0]",
        message="Path /nonexistent does not exist",
    )
    result = ValidationResult(
        run_at=datetime.now(timezone.utc),
        skills_checked=1,
        issues=[issue],
        auto_fixed_count=0,
        pass_count=0,
        warn_count=0,
        error_count=1,
        overall="FAIL",
    )
    assert result.overall == "FAIL"
    assert result.error_count == 1
