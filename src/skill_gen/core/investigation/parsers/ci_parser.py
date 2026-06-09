"""Extract commands from CI/CD pipelines and Makefiles."""
from __future__ import annotations
import re
import yaml
from pathlib import Path
from skill_gen.models.workspace_profile import ScriptEntry


def parse_github_actions(path: Path) -> list[ScriptEntry]:
    if not path.exists():
        return []
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception:
        return []

    scripts: list[ScriptEntry] = []
    jobs = data.get("jobs", {}) if data else {}

    for job_name, job in jobs.items():
        for i, step in enumerate(job.get("steps", [])):
            run_cmd = step.get("run", "")
            if run_cmd:
                step_name = step.get("name", f"{job_name}-step-{i}")
                # Take first non-empty line as the canonical command
                first_line = next((l.strip() for l in run_cmd.splitlines() if l.strip()), run_cmd.strip())
                scripts.append(ScriptEntry(
                    id=f"ci-{job_name}-{i}",
                    source="GitHub Actions",
                    name=f"ci: {step_name}",
                    command=first_line,
                    purpose=step_name,
                    detection_evidence=[str(path)],
                ))

    return scripts


def parse_makefile(path: Path) -> list[ScriptEntry]:
    if not path.exists():
        return []
    try:
        content = path.read_text(encoding="utf-8")
    except Exception:
        return []

    scripts: list[ScriptEntry] = []
    # Match target name followed by recipe lines (tab-indented)
    pattern = re.compile(r'^([a-zA-Z][a-zA-Z0-9_-]*):\s*(?:[^\n]*)?\n((?:\t[^\n]*\n?)+)', re.MULTILINE)

    for match in pattern.finditer(content):
        target = match.group(1)
        recipe = match.group(2).strip()
        # First recipe line (remove leading tab)
        first_cmd = next((l.lstrip('\t') for l in recipe.splitlines() if l.strip()), recipe)

        scripts.append(ScriptEntry(
            id=f"make-{target}",
            source="Makefile",
            name=f"make {target}",
            command=first_cmd,
            purpose=f"Make target: {target}",
            detection_evidence=[str(path)],
        ))

    return scripts
