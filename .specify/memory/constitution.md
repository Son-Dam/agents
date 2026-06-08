<!--
SYNC IMPACT REPORT
==================
Version change: N/A (initial) → 1.0.0
Bump rationale: MINOR — initial creation; all sections added from template.

Added sections:
  - Core Principles (I–V, all new)
  - Technical Standards (new)
  - Development Workflow (new)
  - Governance (new)

Modified principles: N/A (initial creation)
Removed sections: N/A

Templates reviewed:
  - .specify/templates/plan-template.md     ✅ Constitution Check is generic; no update needed
  - .specify/templates/spec-template.md     ✅ No constitution-specific content; no update needed
  - .specify/templates/tasks-template.md    ✅ No constitution-specific content; no update needed

Deferred items: None — all placeholders resolved.
-->

# Agents Constitution

## Core Principles

### I. Agent-First Design
Every feature MUST be implemented as a composable, self-contained agent capability.
Agents MUST have a single, clearly-stated purpose; organizational-only agents without
functional behavior are prohibited. Each agent MUST be independently testable and
documented with explicit descriptions of its inputs, outputs, and intended context.

### II. Explicit Tool Contracts
Every agent MUST define explicit contracts for all tool calls: structured JSON
parameters for inputs, well-typed outputs, and documented error responses.
Silent failures are prohibited — all errors MUST surface as structured, actionable
responses that callers can reason about.

### III. Test-First (NON-NEGOTIABLE)
TDD is mandatory: tests MUST be written and user-approved before any implementation
begins. The Red-Green-Refactor cycle MUST be strictly enforced. No implementation
code may be merged without a corresponding failing test that was written first.

### IV. Observability
Structured logging is required for all agent operations. Tool call traces MUST be
capturable for debugging. All known failure modes MUST be documented; unhandled
error paths are not acceptable in production code.

### V. Simplicity
YAGNI principles apply at all times. Start with the simplest solution that satisfies
current requirements. Every abstraction layer or added complexity MUST be justified
by a concrete, existing requirement — not speculative future needs.

## Technical Standards

**AI Integration**: GitHub Copilot (primary)
**Scripting**: PowerShell (`.specify/scripts/powershell/`)
**Workflow Tooling**: Spec Kit v0.8.14
**Agent Definitions**: `.github/agents/` (Markdown, Copilot agent mode)
**Prompt Templates**: `.github/prompts/`
**Feature Specs**: `specs/`

All tooling changes that affect the Spec Kit workflow MUST be reflected in the
relevant `.specify/templates/` files.

## Development Workflow

Features MUST follow the full Spec Kit lifecycle in order:

1. `/speckit.specify` — author the feature specification
2. `/speckit.clarify` — resolve ambiguities before design
3. `/speckit.plan` — produce research and design artifacts
4. `/speckit.tasks` — generate a dependency-ordered task list
5. `/speckit.implement` — execute tasks

Skipping lifecycle stages is not permitted without documented justification recorded
in the feature spec. Constitution gates in `plan.md` MUST be verified before Phase 0
research and re-checked after Phase 1 design.

## Governance

This constitution supersedes all other development practices and conventions.
Amendments MUST be documented with a version bump following semantic versioning:

- **MAJOR**: Removal or redefinition of an existing principle
- **MINOR**: Addition of new principles or material expansion of existing guidance
- **PATCH**: Clarifications, wording fixes, or non-semantic refinements

All pull requests MUST verify compliance against the active constitution principles.
Complexity violations MUST be recorded in the plan's Complexity Tracking table with
justification. A constitution review SHOULD be performed at each MAJOR version bump.

**Version**: 1.0.0 | **Ratified**: 2026-06-08 | **Last Amended**: 2026-06-08
