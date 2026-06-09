"""Registry builder and writer."""
from __future__ import annotations
import json
from datetime import datetime, timezone
from pathlib import Path
from skill_gen.models.skill import SkillFile
from skill_gen.models.registry import SkillRegistry, SkillRegistryEntry, AgentFormat
from skill_gen.core.generation.adapters.base import OutputAdapter


def build_registry(
    skills: list[SkillFile],
    workspace_root: str,
    agent_format: AgentFormat,
    output_root: Path,
) -> SkillRegistry:
    """Build a SkillRegistry from a list of SkillFile objects."""
    entries: list[SkillRegistryEntry] = []

    if agent_format == AgentFormat.VSCODE:
        from skill_gen.core.generation.adapters.vscode import VSCodeAdapter
        adapter: OutputAdapter = VSCodeAdapter()
    else:
        from skill_gen.core.generation.adapters.claude import ClaudeAdapter
        adapter = ClaudeAdapter()

    for skill in skills:
        file_path = str(adapter.get_output_path(skill, output_root))
        entries.append(SkillRegistryEntry(
            name=skill.name,
            description=skill.description,
            skill_type=skill.skill_type,
            file_path=file_path,
            service_name=skill.service_name,
            inputs=skill.inputs,
            outputs=skill.outputs,
            triggers=skill.triggers,
            has_credentials=len(skill.credential_refs) > 0,
        ))

    return SkillRegistry(
        workspace_root=workspace_root,
        generated_at=datetime.now(timezone.utc),
        agent_format=agent_format,
        skill_count=len(entries),
        skills=entries,
    )


def write_registry(
    registry: SkillRegistry,
    adapter: OutputAdapter,
    output_root: Path,
) -> tuple[Path, Path]:
    """Write registry.json + registry.md. Returns (json_path, md_path)."""
    json_path = adapter.get_registry_path(output_root)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(
        registry.model_dump_json(indent=2), encoding="utf-8"
    )

    md_path = json_path.with_suffix(".md")
    md_path.write_text(_build_registry_markdown(registry), encoding="utf-8")

    return json_path, md_path


def _build_registry_markdown(registry: SkillRegistry) -> str:
    lines = [
        "# Skill Registry",
        "",
        f"**Generated**: {registry.generated_at.strftime('%Y-%m-%d %H:%M UTC')}",
        f"**Format**: {registry.agent_format.value}",
        f"**Skills**: {registry.skill_count}",
        "",
        "| Name | Type | Service | Status |",
        "|------|------|---------|--------|",
    ]
    for entry in registry.skills:
        service = entry.service_name or "—"
        lines.append(f"| {entry.name} | {entry.skill_type.value} | {service} | {entry.validation_status} |")
    return "\n".join(lines)
