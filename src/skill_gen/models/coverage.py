from __future__ import annotations
from datetime import datetime
from enum import Enum
from pydantic import BaseModel


class CoverageGapPriority(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class CoverageGap(BaseModel):
    id: str
    description: str
    priority: CoverageGapPriority
    evidence: list[str] = []
    suggested_skill_name: str | None = None
    auto_generated: bool = False
    generated_skill_name: str | None = None


class CoverageReport(BaseModel):
    run_at: datetime
    profile_capabilities_count: int
    skills_count: int
    coverage_ratio: float
    gaps: list[CoverageGap] = []
    auto_generated_count: int = 0
