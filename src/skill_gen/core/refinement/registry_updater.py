"""Post-refinement registry updater (FR-030)."""
from __future__ import annotations
from skill_gen.models.critique import RefinementHistory
from skill_gen.models.registry import SkillRegistry


def update_registry_from_history(
    registry: SkillRegistry,
    histories: list[RefinementHistory],
) -> SkillRegistry:
    """
    Update SkillRegistryEntry fields from RefinementHistory:
    - refinement_iterations
    - validation_warnings (from remaining_issues)
    Returns a new registry (does not mutate input).
    """
    updated = registry.model_copy(deep=True)
    history_by_name = {h.skill_name: h for h in histories}

    for entry in updated.skills:
        h = history_by_name.get(entry.name)
        if h is None:
            continue
        entry.refinement_iterations = h.total_iterations
        entry.validation_warnings = [
            f"{issue.issue_type.value}: {issue.description}"
            for issue in h.remaining_issues
        ]

    return updated
