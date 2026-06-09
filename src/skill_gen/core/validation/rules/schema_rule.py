"""SCHEMA_MISMATCH rule — cross-references SQL table names against profile."""
from __future__ import annotations
import re
from skill_gen.models.skill import SkillFile
from skill_gen.models.workspace_profile import WorkspaceProfile
from skill_gen.models.validation import ValidationIssue, ValidationSeverity, ValidationIssueType

# Match table names from SQL FROM clauses
_TABLE_RE = re.compile(r'\bFROM\s+([a-zA-Z_][a-zA-Z0-9_]*)', re.I)


def check_schema(skill: SkillFile, profile: WorkspaceProfile) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []

    # Collect known table names from profile
    known_tables: set[str] = set()
    for db in profile.databases:
        known_tables.update(t.lower() for t in db.table_names)

    if not known_tables:
        return []  # No schema info — can't validate

    all_text = "\n".join(skill.commands) + "\n" + skill.body
    seen: set[str] = set()

    for match in _TABLE_RE.finditer(all_text):
        table = match.group(1).lower()
        if table in seen:
            continue
        seen.add(table)

        if table not in known_tables:
            issues.append(ValidationIssue(
                issue_type=ValidationIssueType.SCHEMA_MISMATCH,
                severity=ValidationSeverity.WARNING,
                skill_name=skill.name,
                field="commands",
                message=f"Table '{table}' not found in workspace profile schema",
                suggested_fix=f"Known tables: {', '.join(sorted(known_tables))}",
            ))

    return issues
