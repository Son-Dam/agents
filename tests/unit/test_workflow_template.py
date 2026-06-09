"""Tests for workflow.md.j2 Jinja2 template rendering."""
import pytest
from pathlib import Path
from jinja2 import Environment, FileSystemLoader


TEMPLATES_DIR = Path(__file__).parent.parent.parent / "src" / "skill_gen" / "core" / "generation" / "templates"


def test_workflow_template_renders_steps():
    env = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)))
    template = env.get_template("workflow.md.j2")

    context = {
        "name": "deploy-workflow",
        "description": "Full deployment workflow",
        "steps": [
            {"name": "Run tests", "skill": "run-tests", "condition": "on any deploy", "fallback": "abort"},
            {"name": "Deploy", "skill": "deploy-service", "condition": "tests pass", "fallback": "rollback"},
        ],
    }

    rendered = template.render(**context)

    assert "deploy-workflow" in rendered
    assert "Run tests" in rendered
    assert "Deploy" in rendered


def test_workflow_template_includes_condition_and_fallback():
    env = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)))
    template = env.get_template("workflow.md.j2")

    context = {
        "name": "test-workflow",
        "description": "Test",
        "steps": [
            {"name": "Step 1", "skill": "skill-a", "condition": "always", "fallback": "skip"},
        ],
    }

    rendered = template.render(**context)
    assert "always" in rendered or "condition" in rendered.lower()
    assert "skip" in rendered or "fallback" in rendered.lower()
