from __future__ import annotations
from datetime import datetime
from enum import Enum
from typing import Literal
from pydantic import BaseModel
from skill_gen.models.skill import SkillType, SkillInput, SkillOutput


class AgentFormat(str, Enum):
    VSCODE = "vscode"
    CLAUDE = "claude"


class SkillRegistryEntry(BaseModel):
    name: str
    description: str
    skill_type: SkillType
    file_path: str
    service_name: str | None = None
    inputs: list[SkillInput] = []
    outputs: list[SkillOutput] = []
    triggers: list[str] = []
    has_credentials: bool = False
    source_profile_ids: list[str] = []
    validation_status: Literal["PASS", "WARN", "ERROR"] = "PASS"
    validation_warnings: list[str] = []
    refinement_iterations: int = 0
    coverage_gaps: list[str] = []
    context_completeness: Literal["full", "partial"] = "full"
    generation_status: Literal["ok", "FAILED"] = "ok"


class SkillRegistry(BaseModel):
    schema_version: str = "1.0"
    workspace_root: str
    generated_at: datetime
    agent_format: AgentFormat
    skill_count: int
    skills: list[SkillRegistryEntry] = []
