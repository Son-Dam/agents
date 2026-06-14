"""Validation gate — partitions skills into allowed and blocked based on ERROR issues."""
from __future__ import annotations
from skill_gen.models.skill import SkillFile
from skill_gen.models.registry import SkillRegistry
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


def apply_validation_to_registry(
    registry: SkillRegistry,
    result: ValidationResult,
) -> SkillRegistry:
    """Write per-skill validation status + warnings onto registry entries.

    Maps each skill's worst issue severity to ``validation_status``:
    ERROR → ``"ERROR"``, WARNING/CONFLICT → ``"WARN"``, none → ``"PASS"``.
    All non-info issue messages are collected into ``validation_warnings``.
    Returns a new registry (does not mutate the input).
    """
    issues_by_skill: dict[str, list] = {}
    for issue in result.issues:
        issues_by_skill.setdefault(issue.skill_name, []).append(issue)

    updated = registry.model_copy(deep=True)
    for entry in updated.skills:
        entry_issues = issues_by_skill.get(entry.name, [])
        if any(i.severity == ValidationSeverity.ERROR for i in entry_issues):
            entry.validation_status = "ERROR"
        elif entry_issues:
            entry.validation_status = "WARN"
        else:
            entry.validation_status = "PASS"
        if entry_issues:
            entry.validation_warnings = [
                f"{i.issue_type.value}: {i.message}" for i in entry_issues
            ]

    return updated

