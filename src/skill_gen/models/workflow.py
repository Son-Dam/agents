"""Pipeline state and phase models for the skill-gen workflow service."""
from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class PhaseName(str, Enum):
    """The seven phases executed by the full pipeline."""
    INVESTIGATE = "investigate"
    INTERVIEW = "interview"
    GENERATE = "generate"
    VALIDATE = "validate"
    REFINE = "refine"
    COVERAGE = "coverage"
    COMPOSE = "compose"


class PhaseStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    SKIPPED = "skipped"


class PhaseResult(BaseModel):
    """Runtime result for a single pipeline phase."""
    phase: PhaseName
    status: PhaseStatus = PhaseStatus.PENDING
    started_at: datetime | None = None
    finished_at: datetime | None = None
    error: str | None = None
    # Arbitrary phase-specific metrics stored as a simple dict to avoid coupling.
    metrics: dict[str, Any] = Field(default_factory=dict)


class PipelineState(BaseModel):
    """Top-level runtime state shared across all pipeline phases.

    Passed through each phase so phases can read outputs from prior phases
    without global variables.  All heavy data objects (profiles, skills, etc.)
    are stored as typed fields below and left as ``None`` until the corresponding
    phase populates them.
    """

    workspace_root: Path
    run_id: str = ""
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    # Phase tracking
    phases: dict[PhaseName, PhaseResult] = Field(default_factory=dict)

    # Phase outputs — typed as Any to avoid circular imports; callers cast as needed.
    profile: Any = None          # WorkspaceProfile
    skills: list[Any] = Field(default_factory=list)          # list[SkillFile]
    registry: Any = None         # SkillRegistry
    coverage_report: Any = None  # CoverageReport

    def phase_result(self, phase: PhaseName) -> PhaseResult:
        """Return (creating if missing) the result entry for *phase*."""
        if phase not in self.phases:
            self.phases[phase] = PhaseResult(phase=phase)
        return self.phases[phase]

    def mark_running(self, phase: PhaseName) -> PhaseResult:
        r = self.phase_result(phase)
        r.status = PhaseStatus.RUNNING
        r.started_at = datetime.now(timezone.utc)
        return r

    def mark_succeeded(self, phase: PhaseName, **metrics: Any) -> PhaseResult:
        r = self.phase_result(phase)
        r.status = PhaseStatus.SUCCEEDED
        r.finished_at = datetime.now(timezone.utc)
        r.metrics.update(metrics)
        return r

    def mark_failed(self, phase: PhaseName, error: str) -> PhaseResult:
        r = self.phase_result(phase)
        r.status = PhaseStatus.FAILED
        r.finished_at = datetime.now(timezone.utc)
        r.error = error
        return r

    def mark_skipped(self, phase: PhaseName) -> PhaseResult:
        r = self.phase_result(phase)
        r.status = PhaseStatus.SKIPPED
        return r
