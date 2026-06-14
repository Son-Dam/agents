"""Merge InterviewAnswer objects into WorkspaceProfile."""
from __future__ import annotations
from skill_gen.models.workspace_profile import (
    WorkspaceProfile, WorkspaceGap, InterviewAnswer, GapCategory,
)


def apply_answers(
    profile: WorkspaceProfile,
    answers: list[InterviewAnswer],
    defer_unanswered: bool = False,
) -> WorkspaceProfile:
    """
    Apply answers to profile:
    - Writes each answer value into its target profile field (by gap category + target_id).
    - Sets gap.resolved=True + answer.applied_to_profile=True for each matched gap.
    - If defer_unanswered=True, marks all remaining unresolved gaps as deferred=True.
    Returns a new (not mutated) profile with answers merged.
    """
    updated = profile.model_copy(deep=True)

    gap_by_id = {g.id: g for g in updated.gaps}

    updated_answers: list[InterviewAnswer] = []
    for answer in answers:
        answer_copy = answer.model_copy()
        if answer.gap_id in gap_by_id:
            gap = gap_by_id[answer.gap_id]
            applied = _apply_answer_to_field(updated, gap, answer.answer)
            gap.resolved = True
            gap.resolved_by = answer.id
            answer_copy.applied_to_profile = applied
        updated_answers.append(answer_copy)

    # Merge with existing answers (preserve pre-existing ones)
    existing_ids = {a.id for a in updated.interview_answers}
    for answer in updated_answers:
        if answer.id not in existing_ids:
            updated.interview_answers.append(answer)
        else:
            for i, ea in enumerate(updated.interview_answers):
                if ea.id == answer.id:
                    updated.interview_answers[i] = answer
                    break

    if defer_unanswered:
        for gap in updated.gaps:
            if not gap.resolved:
                gap.deferred = True

    return updated


def _apply_answer_to_field(
    profile: WorkspaceProfile,
    gap: WorkspaceGap,
    answer: str,
) -> bool:
    """Write the answer value into the profile entity targeted by the gap.

    Returns True if a concrete field was updated, False otherwise (e.g. an
    answer with no clear target field, which still resolves the gap).
    """
    value = answer.strip()
    if not value:
        return False

    if gap.category == GapCategory.DB_CONNECTION_MISSING:
        for db in profile.databases:
            if db.id == gap.target_id:
                db.connection_env_var = value
                return True
    elif gap.category == GapCategory.LOG_PATH_AMBIGUOUS:
        for log in profile.log_sources:
            if log.id == gap.target_id:
                if value not in log.file_paths:
                    log.file_paths.append(value)
                return True
    elif gap.category == GapCategory.CLOUD_PROJECT_UNKNOWN:
        for cp in profile.cloud_providers:
            if f"cp-{cp.provider_type.value}" == gap.target_id:
                cp.project_id = value
                return True
    elif gap.category == GapCategory.SCRIPT_PURPOSE_UNCLEAR:
        for script in profile.existing_scripts:
            if script.id == gap.target_id:
                script.purpose = value
                return True

    return False
