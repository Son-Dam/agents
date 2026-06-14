"""PATH_NOT_FOUND rule — checks absolute file paths in commands exist."""
from __future__ import annotations
import re
from pathlib import Path
from skill_gen.models.skill import SkillFile
from skill_gen.models.validation import ValidationIssue, ValidationSeverity, ValidationIssueType

# Match absolute paths not starting with $ (env vars are runtime values)
_ABS_PATH_RE = re.compile(r'(?<!\$)(/[^\s\'"`;|&>]+)')

# Well-known system / runtime paths — skip static existence check.
# These paths are valid shell targets but may not exist on the developer's
# machine during code generation (e.g., /var/log/app.log on a macOS dev box).
_SYSTEM_PREFIXES = (
    "/usr/", "/bin/", "/sbin/", "/lib/",
    "/etc/", "/dev/", "/proc/", "/sys/",
    "/var/", "/tmp/", "/opt/", "/home/",
    "/run/", "/mnt/", "/media/", "/data/",
)


def check_paths(skill: SkillFile, workspace_root: Path) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    seen: set[str] = set()

    for cmd in skill.commands:
        for match in _ABS_PATH_RE.finditer(cmd):
            path_str = match.group(1)
            if path_str in seen:
                continue
            seen.add(path_str)

            # Skip well-known system paths
            if any(path_str.startswith(prefix) for prefix in _SYSTEM_PREFIXES):
                continue

            if not Path(path_str).exists():
                issues.append(ValidationIssue(
                    issue_type=ValidationIssueType.PATH_NOT_FOUND,
                    severity=ValidationSeverity.ERROR,
                    skill_name=skill.name,
                    field="commands",
                    message=f"Path not found: {path_str!r}",
                    suggested_fix=(
                        f"Verify path exists or use an environment variable instead of {path_str!r}"
                    ),
                ))

    return issues
