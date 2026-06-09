"""VS Code Copilot Agent Skills output adapter."""
from __future__ import annotations
from pathlib import Path
from skill_gen.core.generation.adapters.base import OutputAdapter
from skill_gen.models.skill import SkillFile


def _safe_name(name: str) -> str:
    """Sanitize a name for use as a filesystem path component."""
    import re
    name = name.lower()
    # Replace characters invalid in Windows/Linux paths
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '-', name)
    name = name.replace(" ", "-").replace("_", "-")
    # Collapse multiple dashes and strip trailing dashes
    name = re.sub(r'-{2,}', '-', name).strip('-')
    return name or "unnamed"


class VSCodeAdapter(OutputAdapter):
    """Writes skills to .github/skills/{service}/{name}/SKILL.md"""

    def get_output_path(self, skill: SkillFile, output_root: Path) -> Path:
        parts = [".github", "skills"]
        if skill.service_name:
            parts.append(_safe_name(skill.service_name))
        parts.append(_safe_name(skill.name))
        parts.append("SKILL.md")
        return output_root.joinpath(*parts)

    def get_registry_path(self, output_root: Path) -> Path:
        return output_root / ".github" / "skills" / "skill-registry.json"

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
        ]
        if skill.triggers:
            lines.append(f"triggers: [{', '.join(skill.triggers)}]")
        if skill.inputs:
            lines.append("inputs:")
            for inp in skill.inputs:
                lines.append(f"  - name: {inp.name}")
                lines.append(f"    description: {inp.description}")
        lines.append("---")
        lines.append("")
        lines.append(skill.body)
        return "\n".join(lines)
