"""Critique-refine loop — max 2 iterations, early exit when all skills clean."""
from __future__ import annotations
from skill_gen.models.skill import SkillFile
from skill_gen.models.critique import CritiqueReport, CritiqueIssue, RefinementHistory, FieldChange
from skill_gen.models.provider import ProviderConfig


async def _call_critic_agent(
    skills: list[SkillFile], iteration: int, provider: ProviderConfig | None = None
) -> CritiqueReport:
    from skill_gen.agents.critic_agent import run_critic_agent
    return await run_critic_agent(skills, iteration=iteration, provider=provider)


async def _call_refiner_agent(
    skills: list[SkillFile], issues: list[CritiqueIssue], provider: ProviderConfig | None = None
) -> list[SkillFile]:
    from skill_gen.agents.refiner_agent import run_refiner_agent
    return await run_refiner_agent(skills, issues, provider=provider)


async def run_critique_loop(
    skills: list[SkillFile],
    max_iterations: int = 2,
    provider: ProviderConfig | None = None,
) -> tuple[list[RefinementHistory], list[SkillFile]]:
    """
    Run critique → refine cycle.
    Returns (histories, final_skills).
    """
    current_skills = list(skills)
    histories: dict[str, RefinementHistory] = {
        s.name: RefinementHistory(skill_name=s.name, total_iterations=0)
        for s in skills
    }

    for iteration in range(1, max_iterations + 1):
        report = await _call_critic_agent(current_skills, iteration, provider)

        # Check for early exit: all skills clean
        if not report.issues:
            break

        # Group issues by skill
        issues_by_skill: dict[str, list[CritiqueIssue]] = {}
        for issue in report.issues:
            issues_by_skill.setdefault(issue.skill_name, []).append(issue)

        # Only refine skills with issues
        skills_to_refine = [s for s in current_skills if s.name in issues_by_skill]
        if not skills_to_refine:
            break

        refined = await _call_refiner_agent(skills_to_refine, report.issues, provider)

        # Update skills and record history
        refined_by_name = {s.name: s for s in refined}
        new_skills = []
        for skill in current_skills:
            if skill.name in refined_by_name:
                new_skill = refined_by_name[skill.name]
                h = histories[skill.name]
                h.total_iterations = iteration
                # Record any description change
                if new_skill.description != skill.description:
                    h.changes.append(FieldChange(
                        field="description",
                        original=skill.description,
                        refined=new_skill.description,
                        motivated_by=issues_by_skill[skill.name][0].issue_type.value,
                    ))
                new_skills.append(new_skill)
            else:
                new_skills.append(skill)
        current_skills = new_skills

        # Store remaining issues for skills not fully resolved
        for skill_name, issues in issues_by_skill.items():
            if skill_name in histories:
                histories[skill_name].remaining_issues = issues

    return list(histories.values()), current_skills
