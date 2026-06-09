# Implementation Plan: Workspace Skill Generator

**Branch**: `001-workspace-skill-generator` | **Date**: 2026-06-09 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workspace-skill-generator/spec.md`

## Summary

Build a CLI tool (`skill-gen`) that analyzes a Git repository, interviews the developer about gaps, and generates workspace-specific agent skill files (VS Code Copilot and/or Claude Code format) containing real, runnable commands — no placeholders. The tool runs as a **5-phase MAF pipeline**: investigate → interview → generate → validate+refine → coverage+compose. The validate phase runs a non-LLM static checker followed by an LLM critic/refiner loop (≤2 iterations). The coverage phase fills gaps and composes workflows. A separate non-LLM `apply` subcommand handles credential injection. Skill files follow the Agent Skills open standard (`agentskills.io`).

**Language**: Python 3.12 | **Framework**: Microsoft Agent Framework (MAF) Python | **CLI**: Typer 0.12+ | **LLM Provider**: GitHub Models API (`https://models.github.ai/inference`) — uses GitHub Copilot AI credits via `GITHUB_API_KEY`

## Technical Context

**Language/Version**: Python 3.12 (tomllib stdlib, pathlib, ast stdlib; decisive win over C# for LLM agent ecosystem and file parsing velocity)

**Primary Dependencies**:
- `agent-framework` — MAF core; base `Agent` class, context providers, `InMemoryHistoryProvider`
- `agent-framework-openai` — `OpenAIChatCompletionClient` (structured outputs) and `OpenAIChatClient` (Responses API + hosted tools); connect to GitHub Models endpoint
- `agent-framework-github-copilot` — `GitHubCopilotAgent`; optional shell/file-access path for investigation phase (requires Copilot CLI installed)
- `typer>=0.12` — CLI subcommands with auto-generated `--help` and shell completion
- `pydantic>=2` — data models for WorkspaceProfile, SkillFile, SkillRegistry, all inter-phase contracts
- `python-dotenv` — .env file loading for credential injection
- `keyring>=25` — OS-native credential store (macOS Keychain, Windows Credential Locker, Linux Secret Service)
- `jinja2` — skill file templating
- `pyyaml` — YAML config parsing (CI/CD files, cloud config)
- `structlog` — structured JSON logging (FR-022)
- `rich` — terminal output for interview Q&A
- `anyio>=4.0` — async file I/O primitives for `file_walker.py` (transitive MAF dep; used directly)

**LLM Provider**: GitHub Models API (`https://models.github.ai/inference`) via MAF `OpenAIChatCompletionClient`. Uses GitHub Copilot AI credits; no separate Anthropic/OpenAI billing required. Authentication via `GITHUB_API_KEY` env var (GitHub PAT with `models:read` scope, or `GITHUB_TOKEN` in Actions). `skill-gen auth login` implements OAuth2 Device Flow for first-time setup.

**Per-agent model assignment** (optimised for Copilot Pro daily budget: 50 high-tier + 150 low-tier requests/day):

| Agent | GitHub Model | Tier | Rationale |
|-------|-------------|------|-----------|
| Investigation | `openai/gpt-4o-mini` | Low | Fast, cheap, excellent code analysis; 150/day |
| Interview | `openai/gpt-4o-mini` | Low | Structured dialogue; low tier sufficient |
| Generation | `openai/gpt-4.1` | High | 1M context window for long file contexts; 50/day |
| Critic | `openai/o4-mini` | Special | o-series reasoning for adversarial critique; 12/day |
| Refiner | `openai/gpt-4o` | High | Coherent multi-step improvement; shares high-tier budget |
| Coverage | `openai/gpt-4.1-nano` | Low | JSON-structured gap detection; cheapest tier |
| Composer | `openai/gpt-4.1` | High | Long workflow output; shares high-tier budget |

**Storage**: Files — workspace profile persisted as JSON (`workspace-profile.json`), skill files as Markdown in configurable output directory

**Testing**: `pytest` + `pytest-asyncio` (for async MAF agents); `pytest-cov` for coverage

**Target Platform**: Developer workstations + CI environments (Linux, macOS, Windows); distributed via PyPI + `uv tool install` / `pipx install`

**Project Type**: CLI tool + library

**Performance Goals**: Investigation phase ≤60 seconds on codebases under 10,000 files (SC-003); streaming partial results if threshold approached

**Constraints**: Read-only during investigation (FR-007); LLM agents never receive raw secret values (FR-024); no speculative skill generation (FR-017)

**Scale/Scope**: Single Git repository root per run (v1); monorepo sub-directory segmentation supported; ≤10 interview questions per run

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-checked after Phase 1 design below.*

| Principle | Gate | Status | Notes |
|-----------|------|--------|-------|
| **I. Agent-First Design** | Each phase must be a composable, independently-invokable agent with single stated purpose | ✅ PASS | All 7 phases/sub-phases are independently invokable CLI subcommands backed by separate agents: `investigate`, `interview`, `generate`, `validate` (static), `critique` (LLM), `refine` (LLM), `coverage`, `compose` |
| **II. Explicit Tool Contracts** | Every agent must define structured inputs, typed outputs, and documented error responses | ✅ PASS | MAF `OpenAIChatCompletionClient` `response_format` outputs (`InvestigationResult`, `InterviewResult`, `GenerationResult`, `ValidationResult`, `CritiqueReport`, `RefinementResult`, `CoverageReport`, `CompositionResult`) are all Pydantic models; `response.value` delivers typed instances; CLI contracts in `contracts/cli.md` |
| **III. Test-First (NON-NEGOTIABLE)** | Tests written before implementation; Red-Green-Refactor enforced | ✅ PASS | Task list will enforce test-first sequence; no implementation task begins without a preceding test-writing task |
| **IV. Observability** | Structured logging for all operations; all failure modes documented | ✅ PASS | `structlog` with JSON output (FR-022); per-phase log context; all parser failure modes are `LogSource(type=NOT_FOUND)` states — never silent |
| **V. Simplicity** | YAGNI; every abstraction justified by current requirements | ✅ PASS | No speculative skill types; no multi-repo federation; no credential rotation; v1 ships 2 output adapters (VS Code + Claude) only because both are required by spec |

**Post-Phase 1 Re-check**: No new abstractions introduced that weren't required by the spec. Adapter pattern for output formats is justified by FR-012 (multi-format required). Jinja2 templating is justified by FR-012/FR-013 (real commands + structured metadata). All other design choices map 1:1 to functional requirements.

**No violations. Complexity Tracking table not required.**

## Project Structure

### Documentation (this feature)

```text
specs/001-workspace-skill-generator/
├── plan.md              # This file
├── research.md          # Phase 0 research decisions
├── data-model.md        # Entity definitions and relationships
├── quickstart.md        # Setup and first-run guide
├── contracts/
│   └── cli.md           # CLI subcommand contracts
└── tasks.md             # Generated by /speckit.tasks (not yet created)
```

### Source Code (repository root)

```text
src/skill_gen/
├── __init__.py
├── cli/
│   ├── __init__.py
│   ├── app.py                  # Typer root app; registers all subcommands
│   ├── investigate.py          # skill-gen investigate [PATH]
│   ├── interview.py            # skill-gen interview [--profile]
│   ├── generate.py             # skill-gen generate [--format vscode|claude]
│   ├── validate.py             # skill-gen validate [--skills-dir]  (non-LLM)
│   ├── refine.py               # skill-gen refine [--max-iterations 2]
│   ├── coverage.py             # skill-gen coverage [--profile] [--skills-dir]
│   ├── compose.py              # skill-gen compose [--skills-dir]
│   ├── apply.py                # skill-gen apply [--env-file]  (NON-LLM, no agents)
│   └── run.py                  # skill-gen run (full pipeline shortcut: phases 1-7)
├── agents/
│   ├── __init__.py
│   ├── investigation_agent.py  # MAF OpenAIChatCompletionClient; output: InvestigationResult
│   ├── interview_agent.py      # MAF OpenAIChatCompletionClient; output: InterviewResult
│   ├── generation_agent.py     # MAF OpenAIChatCompletionClient; output: GenerationResult
│   ├── critic_agent.py         # MAF OpenAIChatCompletionClient; output: CritiqueReport (adversarial reviewer)
│   ├── refiner_agent.py        # MAF OpenAIChatCompletionClient; output: RefinementResult (applies critic fixes)
│   ├── coverage_agent.py       # MAF OpenAIChatCompletionClient; output: CoverageReport (finds missing skills)
│   └── composer_agent.py       # MAF OpenAIChatCompletionClient; output: CompositionResult (workflow generation)
├── core/
│   ├── __init__.py
│   ├── investigation/
│   │   ├── __init__.py
│   │   ├── analyzer.py         # Orchestrates all parsers; produces WorkspaceProfile
│   │   └── parsers/
│   │       ├── __init__.py
│   │       ├── package_parser.py   # package.json, pyproject.toml, requirements.txt
│   │       ├── ci_parser.py        # GitHub Actions, Cloud Build, Makefile
│   │       ├── db_parser.py        # Migration files, schema definitions
│   │       ├── log_parser.py       # Log config, cloud logging references
│   │       └── cloud_parser.py     # .env files, infra YAML, cloud SDK config
│   ├── interview/
│   │   ├── __init__.py
│   │   ├── gap_detector.py     # Identifies WorkspaceGaps from profile
│   │   └── merger.py           # Merges interview answers into profile
│   ├── generation/
│   │   ├── __init__.py
│   │   ├── generator.py        # Orchestrates skill file generation
│   │   ├── registry.py         # Produces SkillRegistry index
│   │   ├── adapters/
│   │   │   ├── __init__.py
│   │   │   ├── base.py         # Abstract OutputAdapter
│   │   │   ├── vscode.py       # Writes .github/skills/ (agentskills.io format)
│   │   │   └── claude.py       # Writes .claude/skills/ (Claude Code format)
│   │   └── templates/
│   │       ├── log_skill.md.j2
│   │       ├── db_skill.md.j2
│   │       ├── script_skill.md.j2
│   │       ├── cloud_skill.md.j2
│   │       └── workflow.md.j2
│   ├── validation/
│   │   ├── __init__.py
│   │   ├── static_validator.py # NON-LLM: paths, regex, table names, tokens, uniqueness
│   │   └── rules/
│   │       ├── __init__.py
│   │       ├── path_rule.py        # File path existence check
│   │       ├── regex_rule.py       # Grep/regex pattern syntax check
│   │       ├── schema_rule.py      # SQL table name cross-reference
│   │       ├── token_rule.py       # {{TOKEN}} → CredentialRef coverage
│   │       └── uniqueness_rule.py  # Skill name uniqueness across registry
│   ├── refinement/
│   │   ├── __init__.py
│   │   ├── critique_loop.py    # Orchestrates critic→refiner up to max_iterations
│   │   └── history.py          # RefinementHistory persistence
│   ├── coverage/
│   │   ├── __init__.py
│   │   └── assessor.py         # Compares profile capabilities vs skill set
│   └── injection/
│       ├── __init__.py
│       └── injector.py         # Non-LLM {{TOKEN}} substitution; no LLM
├── models/
│   ├── __init__.py
│   ├── workspace_profile.py    # WorkspaceProfile, all sub-entities
│   ├── skill.py                # SkillFile, SkillMetadata, CredentialRef
│   ├── registry.py             # SkillRegistry, SkillRegistryEntry
│   ├── validation.py           # ValidationIssue, ValidationResult
│   ├── critique.py             # CritiqueIssue, CritiqueReport, RefinementHistory
│   ├── coverage.py             # CoverageGap, CoverageReport
│   ├── agent_contracts.py      # InvestigationResult, InterviewResult, GenerationResult, RefinementResult, CompositionResult
│   └── provider.py             # ProviderConfig, LLMProvider (FR-035)
└── utils/
    ├── __init__.py
    ├── file_walker.py          # Async glob + pathlib; respects .gitignore
    ├── logging.py              # structlog JSON setup
    ├── serialization.py        # JSON/YAML read-write helpers
    ├── maf_client.py           # MAF client factory (make_completion_agent)
    └── provider_factory.py     # LLM provider factory; create_provider(ProviderConfig) (FR-035)

tests/
├── unit/
│   ├── test_package_parser.py
│   ├── test_ci_parser.py
│   ├── test_db_parser.py
│   ├── test_log_parser.py
│   ├── test_cloud_parser.py
│   ├── test_gap_detector.py
│   ├── test_merger.py
│   ├── test_generator.py
│   ├── test_registry.py
│   ├── test_static_validator.py  # All 5 validation rules
│   ├── test_critique_loop.py     # Max iterations, early exit
│   ├── test_coverage_assessor.py
│   ├── test_injector.py
│   ├── test_vscode_adapter.py
│   └── test_claude_adapter.py
├── integration/
│   ├── test_investigate_phase.py
│   ├── test_interview_phase.py
│   ├── test_generate_phase.py
│   ├── test_validate_phase.py
│   ├── test_refine_phase.py      # End-to-end critic→refiner loop
│   ├── test_coverage_phase.py
│   └── test_compose_phase.py
├── contract/
│   └── test_cli_contracts.py
└── fixtures/
    ├── sample_repo/              # Minimal fixture repo for parser testing
    ├── profiles/                 # Pre-built WorkspaceProfile JSON fixtures
    ├── skills_valid/             # Skills that should pass static validation
    └── skills_malformed/         # Skills with known errors for validator testing

pyproject.toml
README.md
.pre-commit-config.yaml
```

**Structure Decision**: Single Python package (`skill_gen`) with clear layer separation: `cli/` (entry points) → `agents/` (LLM orchestration via MAF) → `core/` (deterministic logic: parsing, gap detection, generation) → `models/` (Pydantic schemas) → `utils/` (cross-cutting). The LLM agents are thin wrappers that call into `core/` — this keeps all parsers and generators fully testable without LLM mocks.

## Complexity Tracking

No violations — no table required. All design decisions map directly to stated functional requirements.
