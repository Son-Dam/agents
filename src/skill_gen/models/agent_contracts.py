"""Inter-phase agent output contracts — all 5 MAF agent result types."""
from __future__ import annotations
from pydantic import BaseModel
from skill_gen.models.skill import SkillFile
from skill_gen.models.critique import CritiqueIssue, FieldChange


class InvestigationResult(BaseModel):
    inferred_service_boundaries: list[str] = []
    inferred_script_purposes: dict[str, str] = {}
    tech_stack_notes: list[str] = []
    confidence_overrides: dict[str, float] = {}


class InterviewResult(BaseModel):
    gap_id: str
    question_text: str
    answer_options: list[str] = []
    default_answer: str | None = None
    skip_if_answered: list[str] = []


class GenerationResult(BaseModel):
    skills: list[SkillFile] = []
    skipped_capabilities: list[str] = []
    generation_notes: list[str] = []


class RefinementResult(BaseModel):
    skill_name: str
    refined_skill: SkillFile
    applied_fixes: list[str] = []
    unchanged_fields: list[str] = []
    refiner_notes: str | None = None


class CompositionResult(BaseModel):
    workflows: list[SkillFile] = []
    skipped_patterns: list[str] = []
    composition_notes: list[str] = []
