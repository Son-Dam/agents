"""skill-gen refine subcommand."""
from __future__ import annotations
import asyncio
from pathlib import Path
from typing import Optional
import typer

from skill_gen.cli.app import app
from skill_gen.utils.logging import get_logger

logger = get_logger(__name__)


@app.command("refine")
def refine(
    skills_dir: Path = typer.Argument(..., help="Directory containing SKILL.md files."),
    max_iterations: int = typer.Option(2, "--max-iterations", help="Max critique-refine iterations."),
    output_history: Optional[Path] = typer.Option(None, "--output-history", help="Write refinement history JSON."),
    dry_run: bool = typer.Option(False, "--dry-run", help="Print issues without writing files."),
) -> None:
    """Run LLM critique-refine loop over generated skills."""
    from skill_gen.models.skill import SkillFile, SkillType
    from skill_gen.core.refinement.critique_loop import run_critique_loop
    from skill_gen.core.refinement.history import write_history

    if not skills_dir.exists():
        typer.echo(f"Error: skills-dir {skills_dir} does not exist.", err=True)
        raise typer.Exit(2)

    # Load skills from directory
    skills: list[SkillFile] = []
    for md_file in skills_dir.rglob("SKILL.md"):
        content = md_file.read_text(encoding="utf-8")
        skills.append(SkillFile(
            skill_type=SkillType.SCRIPT_WRAPPER,
            name=md_file.parent.name,
            description="Loaded from file",
            commands=[], body=content,
        ))

    if not skills:
        typer.echo("No SKILL.md files found.")
        raise typer.Exit(0)

    histories, final_skills = asyncio.run(
        run_critique_loop(skills, max_iterations=max_iterations)
    )

    total_changes = sum(len(h.changes) for h in histories)
    typer.echo(f"Refined {len(skills)} skill(s) in ≤{max_iterations} iterations. Total changes: {total_changes}")

    if output_history:
        write_history(histories, output_history)
        typer.echo(f"History written to: {output_history}")
