from __future__ import annotations
from enum import Enum
from typing import Literal
from pydantic import BaseModel


class CritiqueIssueType(str, Enum):
    DESCRIPTION_VAGUE = "description_vague"
    TRIGGER_OVERLAP = "trigger_overlap"
    COMMAND_NOT_IDIOMATIC = "command_not_idiomatic"
    METADATA_INCOMPLETE = "metadata_incomplete"
    SKILL_TOO_BROAD = "skill_too_broad"


class CritiqueIssue(BaseModel):
    skill_name: str
    issue_type: CritiqueIssueType
    description: str
    suggested_fix: str
    severity: Literal["must_fix", "should_fix", "consider"]


class CritiqueReport(BaseModel):
    iteration: int
    skills_reviewed: int
    issues: list[CritiqueIssue] = []
    clean_skills: list[str] = []


class FieldChange(BaseModel):
    field: str
    original: str
    refined: str
    motivated_by: str  # CritiqueIssueType value


class RefinementHistory(BaseModel):
    skill_name: str
    total_iterations: int
    changes: list[FieldChange] = []
    remaining_issues: list[CritiqueIssue] = []


class RefinementResult(BaseModel):
    """Alias kept for compatibility — actual structured output from refiner agent is in agent_contracts.py."""
    skill_name: str
    changes: list[FieldChange] = []
