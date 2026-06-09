"""INVALID_REGEX rule — checks grep patterns are valid Python regexes."""
from __future__ import annotations
import re
from skill_gen.models.skill import SkillFile
from skill_gen.models.validation import ValidationIssue, ValidationSeverity, ValidationIssueType

# Match grep/egrep quoted pattern args
_GREP_PATTERN_RE = re.compile(r"grep\s+(?:-[a-zA-Z]+\s+)*['\"]([^'\"]+)['\"]")


def check_regex(skill: SkillFile) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    seen: set[str] = set()

    all_text = "\n".join(skill.commands) + "\n" + skill.body

    for match in _GREP_PATTERN_RE.finditer(all_text):
        pattern = match.group(1)
        if pattern in seen:
            continue
        seen.add(pattern)

        try:
            re.compile(pattern)
        except re.error as e:
            issues.append(ValidationIssue(
                issue_type=ValidationIssueType.INVALID_REGEX,
                severity=ValidationSeverity.WARNING,
                skill_name=skill.name,
                field="commands",
                message=f"Invalid regex pattern {pattern!r}: {e}",
                suggested_fix=f"Fix the regex pattern: {pattern!r}",
            ))

    return issues
