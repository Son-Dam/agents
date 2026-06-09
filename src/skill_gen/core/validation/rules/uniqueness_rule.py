"""DUPLICATE_NAME rule — checks name uniqueness across all skills in a batch."""
from __future__ import annotations
from collections import Counter
from skill_gen.models.skill import SkillFile
from skill_gen.models.validation import ValidationIssue, ValidationSeverity, ValidationIssueType


def check_uniqueness(skills: list[SkillFile]) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    name_counts = Counter(s.name for s in skills)

    reported: set[str] = set()
    for skill in skills:
        if name_counts[skill.name] > 1 and skill.name not in reported:
            reported.add(skill.name)
            issues.append(ValidationIssue(
                issue_type=ValidationIssueType.DUPLICATE_NAME,
                severity=ValidationSeverity.ERROR,
                skill_name=skill.name,
                field="name",
                message=(
                    f"Skill name '{skill.name}' is not unique "
                    f"({name_counts[skill.name]} skills share this name)"
                ),
                suggested_fix="Rename skills to have unique names (e.g. add service prefix)",
            ))

    return issues
