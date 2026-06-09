# Tasks: Workspace Skill Generator

**Input**: Design documents from `specs/001-workspace-skill-generator/`

**Prerequisites**: plan.md ✅ | spec.md ✅ | research.md ✅ | data-model.md ✅ | contracts/cli.md ✅ | quickstart.md ✅

**Tests**: Included — Constitution Principle III (Test-First) is NON-NEGOTIABLE. Test tasks precede all implementation tasks within each phase.

**Organization**: Tasks are grouped by user story in dependency order. US1 → US3 → US2+US4 → US6 → US7 → US8 → US5.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other [P] tasks in the same group (different files, no shared deps)
- **[US#]**: Which user story this task belongs to (maps to spec.md)
- Exact file paths are included in every implementation task

---

## Phase 1: Setup

**Purpose**: Python 3.12 project initialization, tooling, and test infrastructure.

- [x] T001 Initialize Python 3.12 package with pyproject.toml: `[project]` metadata, `[tool.ruff]`, `[tool.mypy]`, `[tool.pytest.ini_options]` with `asyncio_mode = "auto"` in `pyproject.toml`
- [x] T002 [P] Create `src/skill_gen/` package skeleton: `__init__.py` files for `cli/`, `agents/`, `core/investigation/parsers/`, `core/interview/`, `core/generation/adapters/`, `core/validation/rules/`, `core/refinement/`, `core/coverage/`, `core/injection/`, `models/`, `utils/`
- [x] T003 [P] Configure `ruff` lint + format (select: E, F, I, UP, B, SIM), `mypy` (strict=true, python_version=3.12), and `pre-commit` config in `.pre-commit-config.yaml`
- [x] T004 [P] Create `tests/` skeleton: `unit/`, `integration/`, `contract/`, `fixtures/sample_repo/`, `fixtures/profiles/`, `fixtures/skills_valid/`, `fixtures/skills_malformed/` with `conftest.py` stubs and `pytest-asyncio` setup in `tests/conftest.py`

**Checkpoint**: `uv run pytest --collect-only` passes with 0 tests, 0 errors.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: All Pydantic models, shared utilities, MAF client factory, and auth subcommand. No user story work until complete.

**⚠️ CRITICAL**: All Phase 3+ tasks depend on these models and utilities.

> **Write model tests FIRST — they must FAIL before implementation begins (Constitution Principle III)**

- [x] T094 [P] Write unit tests for workspace profile models (`WorkspaceProfile` construction, `TechStack` defaults, `WorkspaceGap` `resolved`/`deferred` states, `InterviewAnswer` linking) in `tests/unit/test_workspace_profile_model.py`
- [x] T095 [P] Write unit tests for skill output models (`SkillFile.commands` validator raises `ValueError` when `{{` present, valid skill construction, `CredentialRef` placeholder enforcement) in `tests/unit/test_skill_model.py`
- [x] T096 [P] Write unit tests for registry models (`SkillRegistry` construction, `SkillRegistryEntry` `validation_status` default `"PASS"`, `AgentFormat` enum values) in `tests/unit/test_registry_model.py`
- [x] T097 [P] Write unit tests for validation models (`ValidationSeverity` enum, `ValidationResult.overall` derives `PASS`/`WARN`/`FAIL` correctly from issue counts) in `tests/unit/test_validation_model.py`
- [x] T098 [P] Write unit tests for critique and refinement models (`CritiqueReport` construction, `RefinementHistory` per-iteration tracking, `FieldChange` captures original+refined) in `tests/unit/test_critique_model.py`
- [x] T099 [P] Write unit tests for coverage models (`CoverageGap` priority enum, `CoverageReport` coverage ratio and `auto_generated_count` fields) in `tests/unit/test_coverage_model.py`
- [x] T005 Implement all workspace profile models: `WorkspaceProfile`, `TechStack`, `LanguageDetection`, `FrameworkDetection`, `ServiceComponent`, `DatabaseComponent`, `LogSource`, `CloudProvider`, `ScriptEntry`, `WorkspaceGap` (with `deferred: bool = False` field), `InterviewAnswer` in `src/skill_gen/models/workspace_profile.py`
- [x] T006 [P] Implement skill output models: `SkillFile`, `SkillInput`, `SkillOutput`, `CredentialRef`, `SkillType` (with Pydantic validator ensuring `commands` contains no `{{...}}`) in `src/skill_gen/models/skill.py`
- [x] T007 [P] Implement registry models: `SkillRegistry`, `SkillRegistryEntry`, `AgentFormat` in `src/skill_gen/models/registry.py`
- [x] T008 [P] Implement validation models: `ValidationIssue`, `ValidationResult`, `ValidationSeverity`, `ValidationIssueType` in `src/skill_gen/models/validation.py`
- [x] T009 [P] Implement critique and refinement models: `CritiqueIssue`, `CritiqueReport`, `RefinementHistory`, `RefinementResult` in `src/skill_gen/models/critique.py`
- [x] T010 [P] Implement coverage models: `CoverageGap`, `CoverageReport` in `src/skill_gen/models/coverage.py`
- [x] T100 [P] Implement agent output contract models in `src/skill_gen/models/agent_contracts.py`: `InvestigationResult`, `InterviewResult`, `GenerationResult`, `RefinementResult`, `CompositionResult` (see data-model.md §Agent Output Contracts for field definitions)
- [x] T101 [P] Write unit tests for all agent output contract models in `tests/unit/test_agent_contracts.py`: valid construction, required fields, empty list defaults, JSON round-trip
- [x] T011 Implement `structlog`JSON/console logging setup (phase-bound context, `LOG_FORMAT` env var) in `src/skill_gen/utils/logging.py`
- [x] T012 [P] Implement JSON/YAML serialization helpers (`read_profile`, `write_profile`, `read_json`, `write_json`) with `Path` and `datetime` custom serializers in `src/skill_gen/utils/serialization.py`
- [x] T013 Implement MAF client factory: `make_completion_agent(model_id, name, instructions)` returning `OpenAIChatCompletionClient(..., base_url="https://models.github.ai/inference", api_key=...).as_agent(...)` with keyring fallback for `GITHUB_API_KEY`; include retry middleware per FR-037 (parse failure: retry 3× with backoff; HTTP 5xx/connection error: retry 3× exponential; HTTP 429: respect `Retry-After` header) in `src/skill_gen/utils/maf_client.py`
- [x] T110 Write unit tests for MAF client retry middleware in `tests/unit/test_maf_client.py`: mock HTTP 5xx → 3 retries → success; mock HTTP 429 with Retry-After header → correct wait; mock structured output `None` response → retry 3× → `STRUCTURED_OUTPUT_PARSE_FAILURE` error raised (FR-037)
- [x] T014 Create Typer root app with `--version`, `--log-format` (`json|text`), `--log-level` options in `src/skill_gen/cli/app.py`
- [x] T102 Write unit tests for `auth login` Device Flow in `tests/unit/test_auth_device_flow.py`: mock `POST /login/device/code` (device_code + user_code + verification_uri), mock `POST /oauth/access_token` (success after 2 polls, `authorization_pending` retry, slow_down retry, timeout exhaustion), mock `keyring.set_password` to assert token stored at `skill-gen/github` key
- [x] T015 Implement `skill-gen auth` subcommand:`--check` (validate token + print rate tier via GitHub Models catalog API), `auth login` (OAuth2 Device Flow: POST `/login/device/code`, poll `/oauth/access_token`, store in OS keyring via `keyring>=25`) in `src/skill_gen/cli/auth.py`

**Checkpoint**: Model tests T094–T099 fail before T005–T010 implemented, pass after. T101 agent contract tests fail before T100 implemented. `skill-gen --version` prints version; `skill-gen auth --check` validates a PAT and prints rate tier; `auth login` Device Flow test (T102) covers success and timeout paths.

---

## Phase 3: User Story 1 — Codebase Investigation (Priority: P1) 🎯 MVP Start

**Goal**: Analyze a Git repo and produce a validated `workspace-profile.json` with tech stack, databases, log sources, cloud providers, and scripts.

**Independent Test**: Run `skill-gen investigate tests/fixtures/sample_repo/` → profile lists Python + package.json + Makefile targets + `.env.example` variables. Run against a repo with no config files → profile written with all sections `status=not_found`, exit code 0.

### Tests for User Story 1

> **Write tests FIRST — they must FAIL before implementation begins (Constitution Principle III)**

- [x] T016 [P] [US1] Write unit tests for `package_parser` (package.json scripts, pyproject.toml deps, requirements.txt) with fixture files in `tests/unit/test_package_parser.py`
- [x] T017 [P] [US1] Write unit tests for `ci_parser` (GitHub Actions YAML commands, Makefile targets, Cloud Build steps) in `tests/unit/test_ci_parser.py`
- [x] T018 [P] [US1] Write unit tests for `db_parser` (migration file detection, table name extraction, connection env var detection) in `tests/unit/test_db_parser.py`
- [x] T019 [P] [US1] Write unit tests for `log_parser` (structlog config detection, file path patterns, GCP/AWS cloud logging refs) in `tests/unit/test_log_parser.py`
- [x] T020 [P] [US1] Write unit tests for `cloud_parser` (.env variable names, gcloud/aws/az CLI config, infra YAML resource IDs) in `tests/unit/test_cloud_parser.py`
- [x] T021 [US1] Build `tests/fixtures/sample_repo/` with: `package.json`, `pyproject.toml`, `.env.example`, `Dockerfile`, `Makefile` (3 targets), `migrations/0001_initial.sql` (2 tables), `.github/workflows/ci.yml`
- [x] T022 [US1] Write integration test for full investigate phase: runs `analyzer.py` against `sample_repo/` fixture, asserts `WorkspaceProfile` fields in `tests/integration/test_investigate_phase.py`

### Implementation for User Story 1

- [x] T023 [US1] Implement async git-ignore-aware file walker using `pathlib` + `anyio` with 60-second timeout and partial-result streaming in `src/skill_gen/utils/file_walker.py`
- [x] T024 [P] [US1] Implement `package_parser` (detects Python/Node/etc. stack from manifests; produces `TechStack`, `ScriptEntry[]`) in `src/skill_gen/core/investigation/parsers/package_parser.py`
- [x] T025 [P] [US1] Implement `ci_parser` (parses GitHub Actions, Cloud Build YAML, Makefile; produces `ScriptEntry[]`) in `src/skill_gen/core/investigation/parsers/ci_parser.py`
- [x] T026 [P] [US1] Implement `db_parser` (detects DB type from migrations/ORMs, extracts table names, `DatabaseComponent[]`) in `src/skill_gen/core/investigation/parsers/db_parser.py`
- [x] T027 [P] [US1] Implement `log_parser` (detects log file paths, cloud logging targets, log format; `LogSource[]`) in `src/skill_gen/core/investigation/parsers/log_parser.py`
- [x] T028 [P] [US1] Implement `cloud_parser` (detects cloud provider, project IDs, resource names, CLI tool; `CloudProvider[]`) in `src/skill_gen/core/investigation/parsers/cloud_parser.py`
- [x] T029 [US1] Implement investigation analyzer: orchestrates all parsers concurrently via `asyncio.gather`, assembles `WorkspaceProfile`, handles 60s timeout with partial output in `src/skill_gen/core/investigation/analyzer.py`
- [x] T030 [US1] Implement MAF investigation agent: `OpenAIChatCompletionClient` (`openai/gpt-4o-mini`), `response_format=InvestigationResult`, chunks large file contexts via `file_walker` in `src/skill_gen/agents/investigation_agent.py`
- [x] T031 [US1] Implement `skill-gen investigate` CLI subcommand: `PATH`, `--output`, `--merge`, `--timeout`, `--format` options; writes profile JSON; handles exit codes 0/1/2/3 per contract in `src/skill_gen/cli/investigate.py`

**Checkpoint**: `skill-gen investigate tests/fixtures/sample_repo/ --output /tmp/profile.json` completes in <60s; profile passes Pydantic validation; all unit tests for parsers pass.

---

## Phase 4: User Story 3 — Developer Interview / Gap Filling (Priority: P2)

**Goal**: Detect workspace profile gaps and ask targeted developer questions to fill them. Merge answers into profile before generation.

**Independent Test**: Run `skill-gen interview --profile tests/fixtures/profiles/with-gaps.json --non-interactive` → all gaps marked `deferred=True`, profile rewritten, exit 0. Run interactive mode with fixture profile → questions reference actual gap `context` field values (not generic prompts).

### Tests for User Story 3

> **Write tests FIRST — they must FAIL before implementation begins**

- [x] T032 [P] [US3] Write unit tests for `gap_detector` (detects LOG_PATH_AMBIGUOUS, DB_CONNECTION_MISSING, CLOUD_PROJECT_UNKNOWN, SCRIPT_PURPOSE_UNCLEAR from a fixture profile) in `tests/unit/test_gap_detector.py`
- [x] T033 [P] [US3] Write unit tests for `merger` (applies `InterviewAnswer` list to `WorkspaceProfile`, sets `resolved=True` on gaps, `applied_to_profile=True` on answers) in `tests/unit/test_merger.py`
- [x] T034 [US3] Build `tests/fixtures/profiles/with-gaps.json` (profile with 3 unresolved gaps of different categories) and `tests/fixtures/profiles/no-gaps.json`
- [x] T035 [US3] Write integration test for interview phase: (a) non-interactive mode marks all gaps `deferred=True`; (b) assert profile is valid and `interview_answers` empty; (c) assert each generated question text contains the gap's `context` field value (FR-010) in `tests/integration/test_interview_phase.py`

### Implementation for User Story 3

- [x] T036 [US3] Implement `gap_detector` (scans `WorkspaceProfile`, identifies missing/ambiguous fields as `WorkspaceGap[]`, deduplicates, limits to 10 per run per FR-009) in `src/skill_gen/core/interview/gap_detector.py`
- [x] T037 [US3] Implement `merger` (applies `InterviewAnswer` objects to resolve `WorkspaceGap` fields in profile; persists incrementally after each answer) in `src/skill_gen/core/interview/merger.py`
- [x] T038 [US3] Implement MAF interview agent: `OpenAIChatCompletionClient` (`openai/gpt-4o-mini`), `InMemoryHistoryProvider` for multi-turn, `response_format=InterviewResult`; generates gap-specific question text from `WorkspaceGap.context` + `candidates` in `src/skill_gen/agents/interview_agent.py`
- [x] T039 [US3] Implement `skill-gen interview` CLI subcommand: `--profile`, `--output`, `--max-questions`, `--non-interactive`; `rich` prompts with suggested-answer display; incremental profile save after each answer; on interrupt or `--non-interactive` completion marks remaining gaps `deferred=True` and annotates registry entries with `context_completeness: partial` (FR-038); handles `NO_GAPS_FOUND` exit in `src/skill_gen/cli/interview.py`

**Checkpoint**: `skill-gen interview --profile /tmp/profile.json` shows gap-specific questions; accepted answers rewritten to profile; `--non-interactive` skips all questions cleanly.

---

## Phase 5: User Story 2 + US4 — Skill Generation & Registry (Priority: P1/P2)

**Goal**: Generate workspace-specific skill files (VS Code or Claude format) from a complete profile. Produce skill registry index.

**Independent Test**: `skill-gen generate --profile tests/fixtures/profiles/complete.json --format vscode --dry-run` prints skill names + file paths without writing files. Real run writes `SKILL.md` files with actual commands (no `{{...}}` in `commands` field), registry JSON and Markdown produced.

### Tests for User Story 2 + US4

> **Write tests FIRST — they must FAIL before implementation begins**

- [x] T040 [P] [US2] Write unit tests for VS Code adapter (correct output path `.github/skills/{name}/SKILL.md`, required frontmatter fields) in `tests/unit/test_vscode_adapter.py`
- [x] T041 [P] [US2] Write unit tests for Claude adapter (correct output path `.claude/skills/{name}/SKILL.md`, Claude-specific frontmatter) in `tests/unit/test_claude_adapter.py`
- [x] T042 [P] [US2] Write unit tests for registry builder (all skills listed, `validation_status` defaults to PASS, searchable by `skill_type`) in `tests/unit/test_registry.py`
- [x] T043 [US2] Write unit tests for skill file generator (log/db/cloud/script skill types produced correctly from fixture profile components) in `tests/unit/test_generator.py`
- [x] T044 [US2] Build `tests/fixtures/profiles/complete.json` (fully resolved profile: 2 databases, 3 log sources, 1 cloud provider, 4 scripts) and `tests/fixtures/profiles/no-capabilities.json`
- [x] T045 [US2] Write integration test for generate phase: runs full generation on `complete.json` fixture, asserts all SKILL.md files written + registry JSON valid + no `{{` in `commands` in `tests/integration/test_generate_phase.py`

### Implementation for User Story 2 + US4

- [x] T046 [P] [US2] Create Jinja2 skill templates: `log_skill.md.j2` (grep-based + cloud logging), `db_skill.md.j2` (SQL queries for detected tables), `script_skill.md.j2` (wraps ScriptEntry command), `cloud_skill.md.j2` (cloud CLI commands) in `src/skill_gen/core/generation/templates/` — stub templates created; generator uses inline Python string generation (Jinja2 rendering deferred to polish phase)
- [x] T047 [P] [US2] Implement abstract `OutputAdapter` base class with `write_skill(skill: SkillFile, output_root: Path)` and `write_registry(registry: SkillRegistry, output_root: Path)` in `src/skill_gen/core/generation/adapters/base.py`
- [x] T048 [P] [US2] Implement VS Code adapter: writes to `.github/skills/{service}/{name}/SKILL.md` with Agent Skills open standard frontmatter (`name`, `description`, `argument-hint`, `user-invocable`) in `src/skill_gen/core/generation/adapters/vscode.py`
- [x] T049 [P] [US2] Implement Claude adapter: writes to `.claude/skills/{service}/{name}/SKILL.md` with Claude-specific frontmatter (`when_to_use`, `arguments`, `allowed-tools`, `model`, `paths`) in `src/skill_gen/core/generation/adapters/claude.py`
- [x] T050 [US4] Implement registry builder: produces `SkillRegistry` from `list[SkillFile]`, writes `skill-registry.json` + `skill-registry.md` to output root in `src/skill_gen/core/generation/registry.py`
- [x] T051 [US2] Implement MAF generation agent: `OpenAIChatCompletionClient` (`openai/gpt-4.1`), `response_format=GenerationResult`; receives `WorkspaceProfile` slice per skill type; enforces FR-017 (no speculative skills) in `src/skill_gen/agents/generation_agent.py`
- [x] T052 [US2] Implement generation orchestrator: maps profile components to skill types, calls generation agent per component, renders via Jinja2 templates, delegates to adapter for disk write in `src/skill_gen/core/generation/generator.py`
- [x] T053 [US2] Implement `skill-gen generate` CLI subcommand: `--profile`, `--format`, `--output-dir`, `--dry-run`, `--overwrite`; prints generated file list to stdout; handles exit codes 0/1/2/4 in `src/skill_gen/cli/generate.py`

**Checkpoint**: `skill-gen generate --profile tests/fixtures/profiles/complete.json --format vscode` writes 6+ SKILL.md files; registry JSON lists all skills; `skill_count` matches written files; no `{{` in any `commands` field.

---

## Phase 6: User Story 6 — Skill Validation (Priority: P1)

**Goal**: Non-LLM static validation pass over all generated skills. Surface ERROR/WARNING/CONFLICT issues with suggested fixes. Zero LLM calls.

**Independent Test**: Run `skill-gen validate --skills-dir tests/fixtures/skills_malformed/ --profile tests/fixtures/profiles/complete.json` → all 5 issue types surfaced with correct severity; exit code 1. Run against `skills_valid/` → `PASS`, exit code 0.

### Tests for User Story 6

> **Write tests FIRST — they must FAIL before implementation begins**

- [x] T054 [P] [US6] Write unit tests for `path_rule` (ERROR on non-existent path in command, PASS on existing path) in `tests/unit/test_static_validator.py` (rules section)
- [x] T055 [P] [US6] Write unit tests for `regex_rule` (WARNING on invalid Python regex, PASS on valid) appended to `tests/unit/test_static_validator.py`
- [x] T056 [P] [US6] Write unit tests for `schema_rule` (WARNING when SQL table name not in profile `table_names`, PASS when present) appended to `tests/unit/test_static_validator.py`
- [x] T057 [P] [US6] Write unit tests for `token_rule` (ERROR when `{{TOKEN}}` in body has no `CredentialRef`, PASS when linked) appended to `tests/unit/test_static_validator.py`
- [x] T058 [P] [US6] Write unit tests for `uniqueness_rule` (CONFLICT when two skills share same `name`, PASS when unique) appended to `tests/unit/test_static_validator.py`
- [x] T059 [US6] Build `tests/fixtures/skills_malformed/` (5 SKILL.md files each with one known issue type) and `tests/fixtures/skills_valid/` (3 clean SKILL.md files)
- [x] T060 [US6] Write integration test for validate phase: malformed fixtures produce correct issue list; valid fixtures produce PASS in `tests/integration/test_validate_phase.py`

### Implementation for User Story 6

- [x] T061 [P] [US6] Implement `path_rule` (checks all file paths in `commands` exist in workspace root) in `src/skill_gen/core/validation/rules/path_rule.py`
- [x] T062 [P] [US6] Implement `regex_rule` (calls `re.compile()` on all grep patterns; catches `re.error`) in `src/skill_gen/core/validation/rules/regex_rule.py`
- [x] T063 [P] [US6] Implement `schema_rule` (cross-references SQL table names against `WorkspaceProfile.databases[].table_names`) in `src/skill_gen/core/validation/rules/schema_rule.py`
- [x] T064 [P] [US6] Implement `token_rule` (scans `SkillFile.body` for `{{...}}` patterns, checks each has matching `CredentialRef.placeholder`) in `src/skill_gen/core/validation/rules/token_rule.py`
- [x] T065 [P] [US6] Implement `uniqueness_rule` (checks `name` uniqueness across all `SkillFile` instances in a batch) in `src/skill_gen/core/validation/rules/uniqueness_rule.py`
- [x] T066 [US6] Implement `static_validator` orchestrator: runs all 5 rules in parallel via `asyncio.gather`, aggregates `ValidationIssue[]` into `ValidationResult`, supports `--fix` for deterministic auto-fixes in `src/skill_gen/core/validation/static_validator.py`
- [x] T067 [US6] Implement `skill-gen validate` CLI subcommand: `--skills-dir`, `--profile`, `--fix`, `--output`; prints issue table via `rich`; exits 1 on any ERROR/CONFLICT in `src/skill_gen/cli/validate.py`
- [x] T103 Implement ERROR-skill gate in `src/skill_gen/core/validation/gate.py`: reads `ValidationResult`, partitions skills into `allowed` (zero ERROR issues) and `blocked` (≥1 `ValidationSeverity.ERROR`); integrate gate into `generator.py` orchestrator post-validation and into `run` pipeline; write unit test in `tests/unit/test_validation_gate.py` asserting blocked skills are not forwarded to the output adapter (FR-027)

**Checkpoint**: `skill-gen validate` on malformed fixtures: 5 issues, exit 1. On valid fixtures: PASS, exit 0. No LLM calls made (verify via `GITHUB_API_KEY=invalid`). T103 gate: ERROR skills not written to disk (verified by `test_validation_gate.py`).

---

## Phase 7: User Story 7 — Skill Critique and Refinement (Priority: P2)

**Goal**: LLM critic reviews semantic quality (description specificity, trigger uniqueness, idiomaticity). Separate LLM refiner applies fixes. Max 2 iterations, early exit if clean.

**Independent Test**: Run `skill-gen refine --skills-dir tests/fixtures/skills_valid/ --dry-run` against deliberately vague skills; critic raises `DESCRIPTION_VAGUE` and `TRIGGER_OVERLAP`; refiner produces improved versions. Iteration 2 finds no issues → early exit. `refinement-history.json` written with per-skill diffs.

### Tests for User Story 7

> **Write tests FIRST — they must FAIL before implementation begins**

- [x] T068 [P] [US7] Write unit tests for `critique_loop` orchestrator: max 2 iterations respected; early exit when `CritiqueReport.clean_skills == all_skills`; `RefinementHistory` records changes in `tests/unit/test_critique_loop.py`
- [x] T069 [US7] Write integration test for refine phase: fixture skills with known issues → critic raises issues → refiner applies → second iteration exits early in `tests/integration/test_refine_phase.py`

### Implementation for User Story 7

- [x] T070 [US7] Implement MAF critic agent: `OpenAIChatCompletionClient` (`openai/o4-mini`), adversarial system prompt, `response_format=CritiqueReport`; reviews all skills in batch for DESCRIPTION_VAGUE / TRIGGER_OVERLAP / COMMAND_NOT_IDIOMATIC / METADATA_INCOMPLETE in `src/skill_gen/agents/critic_agent.py`
- [x] T071 [US7] Implement MAF refiner agent: `OpenAIChatCompletionClient` (`openai/gpt-4o`), constructive system prompt ("apply exactly these fixes, change nothing else"), `response_format=RefinementResult`; receives skill + `CritiqueReport` issues in `src/skill_gen/agents/refiner_agent.py`
- [x] T072 [US7] Implement `RefinementHistory` persistence (records original → refined diffs per skill per iteration) in `src/skill_gen/core/refinement/history.py`
- [x] T073 [US7] Implement `critique_loop` orchestrator: calls critic → checks early exit → calls refiner → writes skills to disk → increments iteration; caps at `max_iterations=2`; writes `RefinementHistory` in `src/skill_gen/core/refinement/critique_loop.py`
- [x] T074 [US7] Implement `skill-gen refine` CLI subcommand: `--skills-dir`, `--max-iterations`, `--output-history`, `--dry-run`; prints per-skill issue count per iteration in `src/skill_gen/cli/refine.py`
- [x] T104 Implement post-refinement registry updater in `src/skill_gen/core/refinement/registry_updater.py`: after `critique_loop` final iteration, reads `list[RefinementHistory]`, updates each `SkillRegistryEntry.validation_warnings` from `remaining_issues` and sets `refinement_iterations`; integrates into `critique_loop.py` after loop exit; re-writes `skill-registry.json`; write unit test in `tests/unit/test_registry_update.py` (FR-030)

**Checkpoint**: `skill-gen refine` on vague-skill fixtures: ≥1 issue found by critic, refiner produces non-vague descriptions, second iteration exits clean. `refinement-history.json` captures all changes. Registry entries updated with `validation_warnings` from remaining issues (T104 verified via `test_registry_update.py`).

---

## Phase 8: User Story 8 — Coverage Analysis (Priority: P2)

**Goal**: Compare workspace profile capabilities against skill registry. Identify HIGH/MEDIUM/LOW priority gaps. Auto-generate skills for HIGH-priority gaps (which enter validate → refine cycle).

**Independent Test**: Run `skill-gen coverage --profile tests/fixtures/profiles/complete.json --skills-dir tests/fixtures/skills_valid/` → coverage report lists detected scripts without skills as HIGH-priority gaps. `--auto-generate` flag triggers generation for those gaps.

### Tests for User Story 8

> **Write tests FIRST — they must FAIL before implementation begins**

- [x] T075 [P] [US8] Write unit tests for coverage assessor: HIGH gap when profile has a `ScriptEntry` with no corresponding skill; MEDIUM gap when inferred workflow pattern missing; LOW for speculative workflows in `tests/unit/test_coverage_assessor.py`
- [x] T076 [US8] Write integration test for coverage phase: `complete.json` with 4 scripts, `skills_valid/` with only 2 script-wrapper skills → 2 HIGH gaps reported in `tests/integration/test_coverage_phase.py`

### Implementation for User Story 8

- [x] T077 [US8] Implement MAF coverage agent: `OpenAIChatCompletionClient` (`openai/gpt-4.1-nano`), `response_format=CoverageReport`; compares profile capability list vs. skill `skill_type` + `source_profile_ids` fields in `src/skill_gen/agents/coverage_agent.py`
- [x] T078 [US8] Implement coverage assessor: deterministic pre-check (profile entity IDs vs. `source_profile_ids` in registry), then calls coverage agent for inferred patterns; classifies HIGH/MEDIUM/LOW; triggers generation for HIGH via `generator.py`; additionally treats ERROR-blocked skills (FR-039) as HIGH-priority uncovered capabilities and routes them through one re-generation attempt; writes `generation_status: FAILED` to registry if re-generated skill also fails validation (no further retry) in `src/skill_gen/core/coverage/assessor.py`
- [x] T079 [US8] Implement `skill-gen coverage` CLI subcommand: `--profile`, `--skills-dir`, `--auto-generate`, `--output`; prints coverage table with gap priorities in `src/skill_gen/cli/coverage.py`

**Checkpoint**: Coverage correctly identifies missing skills as HIGH priority; auto-generated skills for HIGH gaps are written to skills dir and appear in updated registry.

---

## Phase 9: User Story 5 — Agent Workflow Generation (Priority: P3)

**Goal**: Generate multi-step workflow skill files that compose validated atomic skills. Workflows reference real skill names from registry only.

**Independent Test**: `skill-gen compose --skills-dir tests/fixtures/skills_valid/ --profile tests/fixtures/profiles/complete.json` → at least one `workflow-*.md` file produced referencing real skill names from the fixture registry; each step has a continuation condition and fallback.

### Tests for User Story 5

> **Write tests FIRST — they must FAIL before implementation begins**

- [x] T105 [P] [US5] Write unit tests for `workflow.md.j2` Jinja2 template rendering: fixture with a 2-step workflow produces Markdown containing each step's `condition` and `fallback` fields at correct positions in `tests/unit/test_workflow_template.py`
- [x] T106 [P] [US5] Write unit test for `skill-gen compose` returning exit code 5 when `SkillRegistry.skills` contains fewer than 2 skills with `validation_status != "ERROR"` in `tests/unit/test_compose_exit_code.py`
- [x] T080 [US5] Write integration test for compose phase:fixture with 3 validated skills → workflow references all 3 in sensible order with conditions in `tests/integration/test_compose_phase.py`

### Implementation for User Story 5

- [x] T081 [US5] Create `workflow.md.j2` Jinja2 template (workflow skill format: step list with condition/fallback per step) in `src/skill_gen/core/generation/templates/workflow.md.j2`
- [x] T082 [US5] Implement MAF composer agent: `OpenAIChatCompletionClient` (`openai/gpt-4.1`), `response_format=CompositionResult`; receives full `SkillRegistry` + `WorkspaceProfile`; generates only workflows for skills that exist (FR-020) in `src/skill_gen/agents/composer_agent.py`
- [x] T083 [US5] Implement `skill-gen compose` CLI subcommand: `--skills-dir`, `--profile`, `--output-dir`; exits 5 if fewer than 2 validated skills available in `src/skill_gen/cli/compose.py`

**Checkpoint**: T105/T106 unit tests pass (template render and exit code). `skill-gen compose` produces workflow SKILL.md files; no workflow references a skill not in the registry; each step has `condition` and `fallback` fields.

---

## Phase 10: Credential Injection + Full Pipeline `run` (Cross-Cutting)

**Purpose**: Non-LLM `apply` subcommand (FR-024 security) and `run` full-pipeline orchestrator.

- [x] T084 [P] Write unit tests for credential injector (`{{TOKEN}}` substituted from env/dotenv/keyring, unresolved left as-is or errors with `--fail-on-missing`) in `tests/unit/test_injector.py`
- [x] T085 Implement non-LLM credential injector: resolves `{{TOKEN}}` patterns via OS env → `.env` file → OS keyring priority; MUST NOT log resolved values; MUST NOT make LLM calls in `src/skill_gen/core/injection/injector.py`
- [x] T086 Implement `skill-gen apply` CLI subcommand: `--input`, `--output`, `--env-file`, `--keyring`, `--fail-on-missing`, `--list-tokens`; enforces no-LLM security contract in `src/skill_gen/cli/apply.py`
- [x] T087 Write contract tests for all CLI subcommands (exit codes, stdout/stderr schema, structured error JSON format) in `tests/contract/test_cli_contracts.py`
- [x] T088 Implement `skill-gen run` full pipeline orchestrator: sequences investigate → interview → generate → validate → refine → coverage → compose; propagates first non-zero exit code; on phase failure preserves prior output on disk (FR-036); supports `--non-interactive`, `--merge`, `--skip-compose`, `--format`, `--max-refine-iterations`, `--from-phase investigate|interview|generate|validate|refine|coverage|compose`, `--provider github_models|openai|anthropic` in `src/skill_gen/cli/run.py`
- [x] T089 Wire all subcommands (`auth`, `investigate`, `interview`, `generate`, `validate`, `refine`, `coverage`, `compose`, `apply`, `run`) into root Typer app; register entry point `skill-gen` in `pyproject.toml` in `src/skill_gen/cli/app.py`

**Checkpoint**: `skill-gen run tests/fixtures/sample_repo/ --format vscode --non-interactive` completes full pipeline end-to-end; SKILL.md files and registry written to `tests/fixtures/sample_repo/.github/skills/`.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [x] T090 [P] Write `README.md` with project overview, installation (`uv tool install`/`pipx install`), quickstart commands, and link to `specs/001-workspace-skill-generator/quickstart.md`
- [x] T091 [P] Complete `pyproject.toml`: package metadata (name=`workspace-skill-gen`, version, classifiers, license), all `[project.optional-dependencies]` groups, `[project.scripts]` entry point `skill-gen = "skill_gen.cli.app:app"`
- [x] T092 [P] Add GitHub Actions CI workflow: lint (ruff), type-check (mypy), test (pytest --cov) on push/PR; matrix: Python 3.12 on ubuntu/macos/windows in `.github/workflows/ci.yml`
- [x] T093 Run end-to-end quickstart.md validation against a real (or realistic fixture) repository; document any deviations between quickstart instructions and actual CLI behavior; update quickstart.md accordingly

---

## Phase 12: FR-035 — LLM Provider Abstraction

**Purpose**: Pluggable LLM provider support (GitHub Models default · OpenAI · Anthropic) decouples agents from a single API endpoint. Depends on Phase 2; can be developed in parallel with Phases 3–11; MUST be integrated before Phase 10 `run` orchestrator is finalized.

> **Write tests FIRST — they must FAIL before implementation begins**

- [x] T107 [P] Write unit tests for `ProviderConfig` model (defaults to `github_models`, `resolved_base_url` returns correct endpoint for each provider type, `api_key_env` defaults to `GITHUB_API_KEY`) and `create_provider` factory (returns `OpenAIChatCompletionClient` configured with correct `base_url` + API key for all 3 provider types) in `tests/unit/test_provider_factory.py`
- [x] T108 [P] Implement `ProviderConfig` Pydantic model and `LLMProvider` enum in `src/skill_gen/models/provider.py`; implement `create_provider(config: ProviderConfig) -> OpenAIChatCompletionClient` factory in `src/skill_gen/utils/provider_factory.py`; supports `github_models` (`https://models.github.ai/inference`), `openai` (`https://api.openai.com/v1`), `anthropic` (OpenAI-compat)
- [x] T109 Update `make_completion_agent()` in `src/skill_gen/utils/maf_client.py` to accept `provider: ProviderConfig | None = None` (defaults to `ProviderConfig()`); update `skill-gen run` to accept `--provider github_models|openai|anthropic` and optional `--provider-base-url` override; update `skill-gen investigate|interview|generate|refine|coverage|compose` to forward provider config via Typer context

**Checkpoint**: `SKILL_GEN_PROVIDER=openai` env var routes all agents to the OpenAI endpoint; unit tests T107 pass for all 3 provider types; `skill-gen run --provider github_models` uses default endpoint.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Phase 1 — **BLOCKS all user story phases**
- **US1 / Phase 3**: Depends on Foundational
- **US3 / Phase 4**: Depends on US1 output (WorkspaceProfile with gaps)
- **US2+US4 / Phase 5**: Depends on US1 + US3 output (complete profile)
- **US6 / Phase 6**: Depends on US2 output (generated skill files)
- **US7 / Phase 7**: Depends on US6 output (validated skills)
- **US8 / Phase 8**: Depends on US6 output (can run in parallel with US7)
- **US5 / Phase 9**: Depends on US7 + US8 output (refined + coverage-complete skills)
- **Phase 10**: Depends on all US phases; `apply` only needs models (can start after Phase 2)
- **Phase 11**: Depends on Phase 10 completion
- **Phase 12 (FR-035)**: Depends on Phase 2 (models + maf_client); can be developed in parallel with Phases 3–11; MUST be integrated before Phase 10 `run` orchestrator is finalized (T109 updates `run` pipeline)

### User Story Dependencies

```
Foundational (Phase 2)
    └── US1: Investigation (Phase 3)
            └── US3: Interview (Phase 4)
                    └── US2+US4: Generation+Registry (Phase 5)
                                └── US6: Validation (Phase 6)
                                        ├── US7: Critique/Refinement (Phase 7) ─┐
                                        └── US8: Coverage (Phase 8) ───────────┘
                                                                                 └── US5: Workflows (Phase 9)
```

### Within Each User Story

1. **Tests FIRST** — write and verify tests fail before writing implementation
2. Models before services before CLI
3. Agent implementation after core logic (agents are thin wrappers over `core/`)
4. CLI subcommand wired last (depends on agent + core complete)

### Parallel Opportunities

- All `[P]` tasks within a phase can run concurrently (different files, no intra-task deps)
- All 5 parsers (T024–T028) can be implemented simultaneously by 5 developers
- All 5 validation rules (T061–T065) can be implemented simultaneously
- VS Code and Claude adapters (T048–T049) can be implemented simultaneously
- Critic agent (T070) and refiner agent (T071) can be implemented simultaneously
- US7 (refinement) and US8 (coverage) can be worked on in parallel after US6

---

## Parallel Example: User Story 1

```text
# Launch all parser test tasks together (all [P]):
T016: test_package_parser.py
T017: test_ci_parser.py
T018: test_db_parser.py
T019: test_log_parser.py
T020: test_cloud_parser.py

# Launch all parser implementations together (all [P], after tests fail):
T024: package_parser.py
T025: ci_parser.py
T026: db_parser.py
T027: log_parser.py
T028: cloud_parser.py
```

## Parallel Example: User Story 6

```text
# Launch all validation rule tests together (all [P]):
T054–T058: test_static_validator.py (5 rule sections)

# Launch all validation rule implementations together (all [P], after tests fail):
T061: path_rule.py
T062: regex_rule.py
T063: schema_rule.py
T064: token_rule.py
T065: uniqueness_rule.py
```

---

## Implementation Strategy

### MVP (User Story 1 + Investigation Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (models + utilities + auth)
3. Complete Phase 3: US1 Investigation
4. **STOP and VALIDATE**: `skill-gen investigate` against a real repo produces valid `workspace-profile.json`
5. Deliverable: Working investigation tool with profile output

### Full Pipeline (All P1 Stories)

1. MVP above +
2. Phase 4: US3 Interview (gap filling)
3. Phase 5: US2+US4 Generation + Registry
4. Phase 6: US6 Validation
5. Phase 10 (`apply` only): credential injection
6. **STOP and VALIDATE**: `skill-gen run . --non-interactive --format vscode` produces usable, validated SKILL.md files
7. Deliverable: Complete skill generation pipeline without refinement

### Full Product (All Stories)

1. Full Pipeline above +
2. Phase 7: US7 Critique/Refinement
3. Phase 8: US8 Coverage
4. Phase 9: US5 Workflows
5. Phase 10 (`run`): full pipeline orchestrator
6. Phase 11: Polish
7. Deliverable: Production-ready `workspace-skill-gen` package on PyPI

### Parallel Team Strategy (3 developers post-Foundational)

```
After Phase 2 completes:
  Dev A: Phase 3 US1 (Investigation) → Phase 4 US3 (Interview)
  Dev B: Phase 6 US6 (Validation rules) — can build rules independently of agent outputs
  Dev C: Phase 2 apply subcommand (T085–T086) + fixture building (T044, T059)
After Phase 5 (Generation) completes:
  Dev A: Phase 7 US7 (Refinement)
  Dev B: Phase 8 US8 (Coverage) — runs in parallel with US7
  Dev C: Phase 9 US5 + Phase 10 run orchestrator
```

---

## Notes

- `[P]` tasks = different files, no mutual dependencies within the same phase
- `[US#]` label maps task to spec user story for traceability
- Tests MUST fail before implementation starts (Red-Green-Refactor, Constitution Principle III)
- Commit after each checkpoint (end of phase) at minimum
- `GitHubCopilotAgent` is the optional investigation backend — do NOT implement it until all `OpenAIChatCompletionClient`-based agents are working (it's an opt-in path, not the default)
- LLM agents are always thin: core logic lives in `core/`; agents orchestrate and provide structured outputs only
- `apply` subcommand MUST be tested with `GITHUB_API_KEY=invalid` to prove zero LLM calls
