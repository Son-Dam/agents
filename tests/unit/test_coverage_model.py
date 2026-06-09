"""Tests for CoverageGap and CoverageReport."""
import pytest
from datetime import datetime, timezone
from skill_gen.models.coverage import (
    CoverageGap, CoverageReport, CoverageGapPriority,
)


def test_coverage_gap_priority_enum():
    assert CoverageGapPriority.HIGH == "high"
    assert CoverageGapPriority.MEDIUM == "medium"
    assert CoverageGapPriority.LOW == "low"


def test_coverage_report_fields():
    gap = CoverageGap(
        id="gap-cov-001",
        description="make deploy target has no skill",
        priority=CoverageGapPriority.HIGH,
        evidence=["ScriptEntry:makefile-deploy"],
    )
    report = CoverageReport(
        run_at=datetime.now(timezone.utc),
        profile_capabilities_count=10,
        skills_count=8,
        coverage_ratio=0.8,
        gaps=[gap],
        auto_generated_count=0,
    )
    assert report.coverage_ratio == 0.8
    assert len(report.gaps) == 1
    assert report.gaps[0].priority == CoverageGapPriority.HIGH
