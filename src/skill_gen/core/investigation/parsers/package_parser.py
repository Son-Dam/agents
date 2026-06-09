"""Detect tech stack from package manifests."""
from __future__ import annotations
import json
import tomllib
from pathlib import Path
from skill_gen.models.workspace_profile import (
    TechStack, LanguageDetection, FrameworkDetection, ScriptEntry,
)


def parse_package_json(path: Path) -> tuple[TechStack, list[ScriptEntry]] | None:
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None

    frameworks: list[FrameworkDetection] = []
    deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}

    if "express" in deps:
        frameworks.append(FrameworkDetection(framework="Express.js", confidence=0.9, evidence=["package.json"]))
    if "react" in deps:
        frameworks.append(FrameworkDetection(framework="React", confidence=0.9, evidence=["package.json"]))
    if "next" in deps or "next.js" in str(deps):
        frameworks.append(FrameworkDetection(framework="Next.js", confidence=0.9, evidence=["package.json"]))

    tech = TechStack(
        languages=[LanguageDetection(language="JavaScript/TypeScript", confidence=0.95, evidence=["package.json"])],
        frameworks=frameworks,
        package_managers=["npm"],
        detection_confidence=0.9,
    )

    scripts: list[ScriptEntry] = []
    for name, cmd in data.get("scripts", {}).items():
        scripts.append(ScriptEntry(
            id=f"npm-{name}",
            source="package.json",
            name=f"npm run {name}",
            command=f"npm run {name}",
            purpose=f"NPM script: {cmd}",
            detection_evidence=["package.json"],
        ))

    return tech, scripts


def parse_pyproject_toml(path: Path) -> tuple[TechStack, list[ScriptEntry]] | None:
    if not path.exists():
        return None
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None

    frameworks: list[FrameworkDetection] = []
    deps_str = str(data.get("project", {}).get("dependencies", []))
    if "fastapi" in deps_str.lower():
        frameworks.append(FrameworkDetection(framework="FastAPI", confidence=0.9, evidence=["pyproject.toml"]))
    if "django" in deps_str.lower():
        frameworks.append(FrameworkDetection(framework="Django", confidence=0.9, evidence=["pyproject.toml"]))
    if "flask" in deps_str.lower():
        frameworks.append(FrameworkDetection(framework="Flask", confidence=0.9, evidence=["pyproject.toml"]))

    tech = TechStack(
        languages=[LanguageDetection(language="Python", confidence=0.99, evidence=["pyproject.toml"])],
        frameworks=frameworks,
        package_managers=["uv" if (path.parent / "uv.lock").exists() else "pip"],
        detection_confidence=0.95,
    )

    scripts: list[ScriptEntry] = []
    for name, entry in data.get("project", {}).get("scripts", {}).items():
        scripts.append(ScriptEntry(
            id=f"pyproject-{name}",
            source="pyproject.toml",
            name=name,
            command=name,
            purpose=f"Python entry point: {entry}",
            detection_evidence=["pyproject.toml"],
        ))

    return tech, scripts


def parse_requirements_txt(path: Path) -> TechStack | None:
    if not path.exists():
        return None
    try:
        path.read_text(encoding="utf-8")
    except Exception:
        return None

    return TechStack(
        languages=[LanguageDetection(language="Python", confidence=0.8, evidence=["requirements.txt"])],
        package_managers=["pip"],
        detection_confidence=0.8,
    )
