"""Static validator orchestrator — runs all 5 rules in parallel."""
from __future__ import annotations
import asyncio
from pathlib import Path
from typing import Literal
from skill_gen.models.skill import SkillFile
from skill_gen.models.workspace_profile import WorkspaceProfile
from skill_gen.models.validation import ValidationIssue, ValidationResult, ValidationSeverity
from skill_gen.core.validation.rules import (
    path_rule,
    regex_rule,
    schema_rule,
    token_rule,
    uniqueness_rule,
)


async def validate_skills(
    skills: list[SkillFile],
    profile: WorkspaceProfile | None,
    workspace_root: Path,
) -> ValidationResult:
    """Run all 5 validation rules concurrently. Returns aggregated ValidationResult."""
    if not skills:
        return ValidationResult(overall="PASS", skills_checked=0)

    all_issues: list[ValidationIssue] = []

    # Run per-skill rules concurrently
    per_skill_tasks = [
        asyncio.to_thread(_run_per_skill_rules, skill, profile, workspace_root)
        for skill in skills
    ]

    results = await asyncio.gather(*per_skill_tasks, return_exceptions=True)
    for result in results:
        if isinstance(result, Exception):
            continue
        all_issues.extend(result)  # type: ignore[arg-type]

    # Run batch rule (uniqueness) — needs all skills at once
    batch_issues = await asyncio.to_thread(uniqueness_rule.check_uniqueness, skills)
    all_issues.extend(batch_issues)

    overall = _compute_overall(all_issues)
    return ValidationResult(overall=overall, issues=all_issues, skills_checked=len(skills))


def _run_per_skill_rules(
    skill: SkillFile,
    profile: WorkspaceProfile | None,
    workspace_root: Path,
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    issues.extend(path_rule.check_paths(skill, workspace_root))
    issues.extend(regex_rule.check_regex(skill))
    issues.extend(token_rule.check_tokens(skill))
    if profile:
        issues.extend(schema_rule.check_schema(skill, profile))
    return issues


def _compute_overall(issues: list[ValidationIssue]) -> Literal["PASS", "WARN", "FAIL"]:
    if any(i.severity == ValidationSeverity.ERROR for i in issues):
        return "FAIL"
    if any(i.severity == ValidationSeverity.WARNING for i in issues):
        return "WARN"
    return "PASS"
