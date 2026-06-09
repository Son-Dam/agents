"""Tests for CritiqueIssue, CritiqueReport, RefinementHistory."""
import pytest
from skill_gen.models.critique import (
    CritiqueIssue, CritiqueReport, RefinementHistory, FieldChange,
    CritiqueIssueType,
)


def test_critique_report_construction():
    report = CritiqueReport(
        iteration=1,
        skills_reviewed=3,
        issues=[],
        clean_skills=["extract-errors", "query-db", "run-deploy"],
    )
    assert report.iteration == 1
    assert report.issues == []


def test_refinement_history_per_iteration():
    change = FieldChange(
        field="description",
        original="extracts errors",
        refined="Extracts ERROR-level entries from /var/log/app.log using grep",
        motivated_by="DESCRIPTION_VAGUE",
    )
    history = RefinementHistory(
        skill_name="extract-errors",
        total_iterations=1,
        changes=[change],
        remaining_issues=[],
    )
    assert history.total_iterations == 1
    assert history.changes[0].field == "description"
    assert history.changes[0].original == "extracts errors"
