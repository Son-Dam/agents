"""UNRESOLVED_TOKEN rule — checks {{TOKEN}} in body has matching CredentialRef."""
from __future__ import annotations
import re
from skill_gen.models.skill import SkillFile
from skill_gen.models.validation import ValidationIssue, ValidationSeverity, ValidationIssueType

_TOKEN_RE = re.compile(r'\{\{([A-Z_][A-Z0-9_]*)\}\}')


def check_tokens(skill: SkillFile) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    cred_placeholders = {ref.placeholder for ref in skill.credential_refs}

    for match in _TOKEN_RE.finditer(skill.body):
        token = match.group(1)
        if token not in cred_placeholders:
            issues.append(ValidationIssue(
                issue_type=ValidationIssueType.UNRESOLVED_TOKEN,
                severity=ValidationSeverity.ERROR,
                skill_name=skill.name,
                field="body",
                message=f"Token '{{{{{token}}}}}' in body has no matching CredentialRef",
                suggested_fix=(
                    f"Add a CredentialRef with placeholder='{token}' or remove the token"
                ),
            ))

    return issues
