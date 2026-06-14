"""Tests for static validation rules."""
import pytest
import re
from pathlib import Path
from skill_gen.models.skill import SkillFile, SkillType, CredentialRef
from skill_gen.models.validation import ValidationIssue, ValidationSeverity, ValidationIssueType
from skill_gen.models.workspace_profile import (
    WorkspaceProfile, TechStack, DatabaseComponent, DatabaseType, InvestigationStatus,
)
from datetime import datetime, timezone

# --------------- helpers ---------------

def _make_skill(**kwargs) -> SkillFile:
    defaults = dict(
        skill_type=SkillType.SCRIPT_WRAPPER,
        name="test-skill",
        description="Test skill",
        commands=["echo hello"],
        body="# Test\n```bash\necho hello\n```",
    )
    defaults.update(kwargs)
    return SkillFile(**defaults)


def _make_profile_with_tables(tables: list[str]) -> WorkspaceProfile:
    now = datetime.now(timezone.utc)
    return WorkspaceProfile(
        generated_at=now, last_updated_at=now, workspace_root="/tmp/test",
        tech_stack=TechStack(detection_confidence=0.9),
        investigation_status=InvestigationStatus.COMPLETE,
        databases=[DatabaseComponent(
            id="main-db", db_type=DatabaseType.POSTGRESQL,
            connection_env_var="DATABASE_URL",
            table_names=tables, detection_evidence=[],
        )],
    )


# --------------- path_rule tests (T054) ---------------

class TestPathRule:
    def test_error_on_nonexistent_path(self, tmp_path):
        from skill_gen.core.validation.rules.path_rule import check_paths
        skill = _make_skill(commands=["grep ERROR /absolutely/nonexistent/path.log"])
        issues = check_paths(skill, workspace_root=tmp_path)
        assert any(i.issue_type == ValidationIssueType.PATH_NOT_FOUND
                   and i.severity == ValidationSeverity.ERROR for i in issues)

    def test_pass_on_relative_or_env_path(self, tmp_path):
        from skill_gen.core.validation.rules.path_rule import check_paths
        skill = _make_skill(commands=["grep ERROR $LOG_FILE"])
        issues = check_paths(skill, workspace_root=tmp_path)
        # $VAR paths are not validated (they're runtime values)
        path_errors = [i for i in issues if i.issue_type == ValidationIssueType.PATH_NOT_FOUND]
        assert len(path_errors) == 0

    def test_pass_on_existing_file(self, tmp_path):
        from skill_gen.core.validation.rules.path_rule import check_paths
        log_file = tmp_path / "app.log"
        log_file.write_text("log content")
        skill = _make_skill(commands=[f"grep ERROR {log_file}"])
        issues = check_paths(skill, workspace_root=tmp_path)
        path_errors = [i for i in issues if i.issue_type == ValidationIssueType.PATH_NOT_FOUND]
        assert len(path_errors) == 0

    def test_pass_on_var_log_paths(self, tmp_path):
        """F1: /var/log/... paths should not be flagged as false positives."""
        from skill_gen.core.validation.rules.path_rule import check_paths
        skill = _make_skill(commands=["grep ERROR /var/log/app.log | tail -50"])
        issues = check_paths(skill, workspace_root=tmp_path)
        path_errors = [i for i in issues if i.issue_type == ValidationIssueType.PATH_NOT_FOUND]
        assert len(path_errors) == 0

    def test_pass_on_tmp_paths(self, tmp_path):
        """F1: /tmp/... paths should not be flagged as false positives."""
        from skill_gen.core.validation.rules.path_rule import check_paths
        skill = _make_skill(commands=["cat /tmp/build.log"])
        issues = check_paths(skill, workspace_root=tmp_path)
        path_errors = [i for i in issues if i.issue_type == ValidationIssueType.PATH_NOT_FOUND]
        assert len(path_errors) == 0


# --------------- regex_rule tests (T055) ---------------

class TestRegexRule:
    def test_warning_on_invalid_regex(self, tmp_path):
        from skill_gen.core.validation.rules.regex_rule import check_regex
        skill = _make_skill(
            commands=["grep -n '(unclosed[bracket' /var/log/app.log"],
            body="# Skill\n```bash\ngrep -n '(unclosed[bracket' /var/log/app.log\n```",
        )
        issues = check_regex(skill)
        assert any(i.issue_type == ValidationIssueType.INVALID_REGEX for i in issues)

    def test_pass_on_valid_regex(self, tmp_path):
        from skill_gen.core.validation.rules.regex_rule import check_regex
        skill = _make_skill(commands=["grep -n 'ERROR\\|WARNING\\|FATAL' /var/log/app.log"])
        issues = check_regex(skill)
        regex_issues = [i for i in issues if i.issue_type == ValidationIssueType.INVALID_REGEX]
        assert len(regex_issues) == 0


# --------------- schema_rule tests (T056) ---------------

class TestSchemaRule:
    def test_warning_when_table_not_in_profile(self):
        from skill_gen.core.validation.rules.schema_rule import check_schema
        profile = _make_profile_with_tables(["users", "orders"])
        skill = _make_skill(
            commands=["psql $DB -c 'SELECT * FROM nonexistent_table'"],
            body="# Q\n```bash\nSELECT * FROM nonexistent_table\n```",
        )
        issues = check_schema(skill, profile)
        assert any(i.issue_type == ValidationIssueType.SCHEMA_MISMATCH for i in issues)

    def test_pass_when_table_in_profile(self):
        from skill_gen.core.validation.rules.schema_rule import check_schema
        profile = _make_profile_with_tables(["users", "orders"])
        skill = _make_skill(
            commands=["psql $DB -c 'SELECT COUNT(*) FROM users'"],
            body="# Q\n```bash\nSELECT * FROM users\n```",
        )
        issues = check_schema(skill, profile)
        schema_issues = [i for i in issues if i.issue_type == ValidationIssueType.SCHEMA_MISMATCH]
        assert len(schema_issues) == 0


# --------------- token_rule tests (T057) ---------------

class TestTokenRule:
    def test_error_when_token_has_no_credential_ref(self):
        from skill_gen.core.validation.rules.token_rule import check_tokens
        skill = _make_skill(
            body="Use {{API_SECRET_KEY}} to authenticate.\n```bash\necho hello\n```",
            credential_refs=[],
        )
        issues = check_tokens(skill)
        assert any(i.issue_type == ValidationIssueType.UNRESOLVED_TOKEN for i in issues)

    def test_pass_when_token_has_matching_credential_ref(self):
        from skill_gen.core.validation.rules.token_rule import check_tokens
        skill = _make_skill(
            body="Use {{API_SECRET_KEY}} to authenticate.\n```bash\necho hello\n```",
            credential_refs=[CredentialRef(placeholder="API_SECRET_KEY", source="env")],
        )
        issues = check_tokens(skill)
        token_issues = [i for i in issues if i.issue_type == ValidationIssueType.UNRESOLVED_TOKEN]
        assert len(token_issues) == 0


# --------------- uniqueness_rule tests (T058) ---------------

class TestUniquenessRule:
    def test_conflict_when_two_skills_share_name(self):
        from skill_gen.core.validation.rules.uniqueness_rule import check_uniqueness
        skills = [
            _make_skill(name="duplicate-name"),
            _make_skill(name="duplicate-name"),
        ]
        issues = check_uniqueness(skills)
        assert any(i.issue_type == ValidationIssueType.DUPLICATE_NAME for i in issues)

    def test_pass_when_all_names_unique(self):
        from skill_gen.core.validation.rules.uniqueness_rule import check_uniqueness
        skills = [_make_skill(name="skill-a"), _make_skill(name="skill-b")]
        issues = check_uniqueness(skills)
        uniqueness_issues = [i for i in issues if i.issue_type == ValidationIssueType.DUPLICATE_NAME]
        assert len(uniqueness_issues) == 0
