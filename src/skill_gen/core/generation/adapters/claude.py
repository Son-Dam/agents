"""Claude Code output adapter."""
from __future__ import annotations
from pathlib import Path
from skill_gen.core.generation.adapters.base import OutputAdapter
from skill_gen.models.skill import SkillFile


def _safe_name(name: str) -> str:
    """Sanitize a name for use as a filesystem path component."""
    import re
    name = name.lower()
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '-', name)
    name = name.replace(" ", "-").replace("_", "-")
    name = re.sub(r'-{2,}', '-', name).strip('-')
    return name or "unnamed"


class ClaudeAdapter(OutputAdapter):
    """Writes skills to .claude/skills/{service}/{name}/SKILL.md"""

    def get_output_path(self, skill: SkillFile, output_root: Path) -> Path:
        parts = [".claude", "skills"]
        if skill.service_name:
            parts.append(_safe_name(skill.service_name))
        parts.append(_safe_name(skill.name))
        parts.append("SKILL.md")
        return output_root.joinpath(*parts)

    def get_registry_path(self, output_root: Path) -> Path:
        return output_root / ".claude" / "skills" / "skill-registry.json"

    def write_skill(self, skill: SkillFile, output_root: Path) -> Path:
        out_path = self.get_output_path(skill, output_root)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(self.format_skill_content(skill), encoding="utf-8")
        return out_path

    def format_skill_content(self, skill: SkillFile) -> str:
        lines = [
            "---",
            f"name: {skill.name}",
            f"description: {skill.description}",
            f"skill_type: {skill.skill_type.value}",
        ]
        if skill.triggers:
            lines.append("when_to_use:")
            for t in skill.triggers:
                lines.append(f"  - {t}")
        lines.append("---")
        lines.append("")
        lines.append(skill.body)
        return "\n".join(lines)
