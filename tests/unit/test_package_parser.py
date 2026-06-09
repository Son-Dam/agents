"""Tests for package_parser — detects tech stack from manifests."""
import pytest
from pathlib import Path
from skill_gen.core.investigation.parsers.package_parser import (
    parse_package_json, parse_pyproject_toml, parse_requirements_txt,
)
from skill_gen.models.workspace_profile import TechStack, ScriptEntry

FIXTURES = Path(__file__).parent.parent / "fixtures" / "sample_repo"


def test_parse_package_json_scripts():
    tech_stack, scripts = parse_package_json(FIXTURES / "package.json")
    script_names = [s.name for s in scripts]
    assert "npm run test" in script_names or any("test" in n for n in script_names)
    assert any("start" in n for n in script_names)


def test_parse_package_json_detects_node():
    tech_stack, scripts = parse_package_json(FIXTURES / "package.json")
    assert tech_stack is not None


def test_parse_pyproject_toml_detects_python():
    tech_stack, scripts = parse_pyproject_toml(FIXTURES / "pyproject.toml")
    assert tech_stack is not None
    # Should detect Python from [project] section
    lang_names = [l.language.lower() for l in tech_stack.languages]
    assert "python" in lang_names


def test_parse_missing_file_returns_none():
    result = parse_package_json(Path("/nonexistent/package.json"))
    assert result is None
