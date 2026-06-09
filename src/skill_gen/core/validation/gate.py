"""Validation gate — partitions skills into allowed and blocked based on ERROR issues."""
from __future__ import annotations
from skill_gen.models.skill import SkillFile
from skill_gen.models.validation import ValidationResult, ValidationSeverity


def partition_by_gate(
    skills: list[SkillFile],
    result: ValidationResult,
) -> tuple[list[SkillFile], list[SkillFile]]:
    """
    Returns (allowed, blocked):
    - blocked: skills with ≥1 ERROR-severity issue
    - allowed: all others
    """
    blocked_names = {
        issue.skill_name
        for issue in result.issues
        if issue.severity == ValidationSeverity.ERROR
    }
    allowed = [s for s in skills if s.name not in blocked_names]
    blocked = [s for s in skills if s.name in blocked_names]
    return allowed, blocked
