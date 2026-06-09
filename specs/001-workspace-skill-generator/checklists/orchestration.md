# Multi-Agent Orchestration Checklist: Workspace Skill Generator

**Purpose**: Unit-test the quality of requirements covering multi-agent orchestration, inter-phase agent handoffs, context management across the 7-phase pipeline, and LLM provider extensibility.
**Created**: 2026-06-10
**Feature**: [spec.md](../spec.md) | [plan.md](../plan.md) | [research.md](../research.md)

---

## Requirement Completeness — Pipeline Orchestration

- [ ] CHK001 - Are requirements defined for what the `skill-gen run` orchestrator does beyond listing phase order — specifically, how it sequences and coordinates the 7 phases? [Gap, Plan §Summary]
- [x] CHK002 - Is a recovery or continuation requirement defined for when any middle phase fails (e.g., if `generate` fails, does orchestration abort, skip, or attempt partial output)? [Gap, Spec §FR-023] — ✅ FR-036 added: abort + preserve prior output + resume via `--from-phase`
- [ ] CHK003 - Is the persistence mechanism for inter-phase state (how `InvestigationResult` or `InterviewResult` survive between `investigate` and `generate` in a single `run` invocation) specified? [Gap]
- [ ] CHK004 - Are requirements defined for partial pipeline re-entry — e.g., re-running from `--from-phase generate` without re-running investigation on an unchanged codebase? [Gap, Spec Clarification §merge-diff]
- [ ] CHK005 - Is the phase execution model (sequential, parallelizable sub-phases, synchronous blocking) documented as a requirement rather than left as an implementation detail? [Clarity, Gap]
- [ ] CHK006 - Are timeout requirements defined for every phase, or only the investigation phase? The spec defines a 60-second limit for investigation (SC-003) but is silent on generate, critique, compose. [Completeness, Spec §SC-003, Gap]

---

## Requirement Completeness — Agent Handoff Contracts

- [x] CHK007 - Are all 7 inter-phase typed contracts (`InvestigationResult`, `InterviewResult`, `GenerationResult`, `ValidationResult`, `CritiqueReport`, `RefinementResult`, `CoverageReport`) documented as named spec entities with required fields? [Completeness, Spec §Key Entities vs Plan §agents/] — ✅ Added to data-model.md §Agent Output Contracts
- [x] CHK008 - Is the required behavior when `response.value` is `None` (structured output parse failure from MAF agent) defined as a requirement? The spec defines `CritiqueReport` as an entity but does not specify what the pipeline must do on malformed LLM output. [Gap, Spec §FR-023] — ✅ FR-037 added: log raw response, retry 3×, exit with STRUCTURED_OUTPUT_PARSE_FAILURE
- [x] CHK009 - Are retry requirements for transient LLM call failures (network errors, HTTP 5xx, rate-limit 429) defined per agent or per pipeline phase? [Gap] — ✅ FR-037 added: 3 retries with exponential backoff; 429 respects Retry-After
- [x] CHK010 - Is the handoff behavior from `interview` → `generate` when the developer interrupts mid-interview (Ctrl+C or `--non-interactive`) explicitly specified — does generation proceed with partial answers, abort, or prompt confirmation? [Gap, Spec §FR-008, FR-011] — ✅ FR-038 added: persist partial answers, mark gaps deferred, proceed with generation; registry annotated with `context_completeness: partial`
- [x] CHK011 - Is the batch vs. per-skill handoff strategy from `generate` → `validate` specified: does the validator receive all generated skills atomically or one-at-a-time? This affects uniqueness-check requirements (FR-025e). [Clarity, Spec §FR-025] — ✅ FR-025 clarified: validator receives all skills as a single atomic batch
- [x] CHK012 - Is the handoff from `critique_loop` to `coverage` after max 2 iterations unambiguously specified — specifically, are skills with unresolved ERROR-severity issues (not just warnings) passed to coverage, or blocked? [Ambiguity, Spec §FR-029, FR-030, FR-032] — ✅ FR-039 added: blocked skills treated as uncovered capabilities → HIGH-priority coverage gaps → one re-generation attempt; if re-gen also fails → `generation_status: FAILED` in registry, no further retry
- [ ] CHK013 - When `GitHubCopilotAgent` is used as the optional investigation path (returns `str`, not a typed model), is the string-to-`InvestigationResult` parsing and validation contract defined as a requirement? [Gap, Plan §Decision 9]
- [ ] CHK014 - Is the handoff contract for coverage-triggered re-generation (FR-034: HIGH-priority gap triggers a new generation run) specified — does the new skill re-enter the full validate → refine cycle or a lighter path? [Clarity, Spec §FR-034]

---

## Requirement Completeness — Context Management

- [ ] CHK015 - Is the lifecycle of `WorkspaceProfile` as the shared context object (created in investigate, enriched in interview, read by generate/critique/coverage) documented as an explicit requirement or contract? [Gap, Spec §Key Entities]
- [ ] CHK016 - Is the in-memory vs. file-based context passing strategy between phases specified as a requirement, or is it left entirely to implementation? The spec mentions `workspace-profile.json` persistence (FR-011) but not whether that file is the live inter-phase contract. [Clarity, Spec §FR-011]
- [ ] CHK017 - Are context provider requirements for each MAF agent defined — specifically, what codebase context (full profile, subset, file handles) is injected into each of the 7 agents? [Gap, Plan §Decision 2]
- [ ] CHK018 - Are multi-turn session requirements for the interview agent defined — specifically, the maximum number of turns, what constitutes session expiry, and how unfinished sessions are persisted for resumption? [Completeness, Spec §FR-009]
- [ ] CHK019 - Is the "changed file" definition for merge & diff re-investigation quantified — is it based on file modification time, git diff, content hash, or another mechanism? Without this, the re-run behavior requirement (Spec Clarification) is ambiguous. [Clarity, Ambiguity, Spec Clarifications §merge-diff]
- [ ] CHK020 - Are contradiction-handling requirements defined for when developer interview answers conflict with investigation findings (e.g., developer says "logs in /var/log/app" but investigation found `/opt/service/logs`)? [Gap, Spec §Edge Cases]
- [ ] CHK021 - Is the context scope of the critic agent specified — does the critic receive only the skill set, or also the `WorkspaceProfile` for validating command correctness against the detected tech stack? [Ambiguity, Spec §FR-028]
- [ ] CHK022 - In a monorepo, is the context boundary between services defined — does each service's skill generation run with its own scoped profile slice, or does the full cross-service profile get passed to each agent? [Gap, Spec Clarifications §monorepo]
- [ ] CHK023 - Are requirements defined for what context the refiner agent receives — does it receive the original generated skill, the critic's issues, AND the workspace profile, or only the critique report? [Gap, Spec §FR-029]

---

## Requirement Completeness — LLM Provider Extensibility

- [x] CHK024 - Is there a requirement for pluggable LLM provider support beyond GitHub Models? The plan documents GitHub Models as the primary provider but FR-001 through FR-034 do not mention provider extensibility as a functional requirement. [Gap] — ✅ FR-035 added to spec.md
- [x] CHK025 - Is a provider configuration scheme (e.g., `SKILL_GEN_PROVIDER=azure_openai`, per-agent model override via config file) defined anywhere in the spec or plan? Without this, the "open to adding new LLM provider" intent has no requirements backing. [Gap] — ✅ FR-035 defines `SKILL_GEN_PROVIDER` env var + `ProviderConfig`
- [x] CHK026 - Are per-provider authentication requirements documented as separate concerns — specifically, what env vars, credential flows, or config each supported provider requires? [Gap, Research §Decision 10] — ✅ `ProviderConfig.api_key_env` defined in data-model.md §Provider Configuration
- [ ] CHK027 - Is fallback/failover provider behavior (when GitHub Models rate limit is hit, fall back to OpenAI direct) defined as a requirement, or only mentioned in research? [Gap, Research §Decision 9 — mentions fallback but no FR covers it]
- [ ] CHK028 - Are per-agent model override requirements defined — can a user configure `critic: anthropic/claude-sonnet-4` while keeping `investigation: openai/gpt-4o-mini`? Without this, provider extensibility is provider-level only, not model-level. [Gap]
- [ ] CHK029 - Is the `skill-gen auth` subcommand required to support multiple provider auth flows, or is it specified as GitHub-only? If GitHub-only, is that limitation documented as a known constraint? [Clarity, Contracts §cli.md]
- [ ] CHK030 - Are requirements defined for local/self-hosted model providers (e.g., Ollama via OpenAI-compatible endpoint) to serve users without cloud subscriptions or with data privacy constraints? [Gap, Research §Decision 9 mentions Ollama as v2]

---

## Requirement Clarity & Measurability

- [ ] CHK031 - Can "90% task-skill match accuracy" (SC-006) be objectively verified — is a measurement methodology (test set, evaluation harness, sample size) defined anywhere, or is the metric stated without a verification path? [Measurability, Spec §SC-006]
- [ ] CHK032 - Is "correct agent selection" in FR-028a quantified — what is the threshold for a description being "specific enough"? Without a measurable threshold, the critic agent's output cannot be deterministically accepted or rejected. [Clarity, Ambiguity, Spec §FR-028]
- [ ] CHK033 - Is "trigger phrase uniqueness" (FR-028b) defined with a specific similarity metric or match algorithm — exact string match, semantic similarity above a threshold, or stemming-based overlap? [Clarity, Spec §FR-028]
- [ ] CHK034 - Is the requirement that the interview phase produces a "complete" workspace profile (FR-011) measurable — what constitutes completeness? [Measurability, Spec §FR-011]

---

## Scenario Coverage — Exception & Recovery Flows

- [ ] CHK035 - Are requirements defined for the scenario where the LLM provider is fully unavailable (not just rate-limited) during a pipeline run — must the framework preserve the partial state and allow resumption? [Gap, Exception Flow]
- [ ] CHK036 - Are requirements defined for the scenario where the critic agent and refiner agent enter a disagreement loop (refiner applies fix, critic re-raises same issue in iteration 2) — beyond "terminate at 2 iterations," is there a requirement to surface this disagreement explicitly? [Gap, Spec §FR-029, FR-030]
- [ ] CHK037 - Are requirements defined for stale context — if the developer modifies the workspace between `skill-gen investigate` and `skill-gen generate` (run step-by-step, not via `run`), is there a requirement to detect and warn about profile staleness? [Gap, Edge Case]
- [ ] CHK038 - Is there a requirement covering pipeline behavior when the coverage assessor's targeted re-generation (FR-034) itself produces a skill that fails validation — can this create an infinite loop, and is there a depth limit requirement? [Gap, Spec §FR-034]

---

## Notes

- Check items off as completed: `[x]`
- `[Gap]` = requirement is absent and should be added to spec
- `[Ambiguity]` = requirement exists but is underspecified; needs clarification
- `[Conflict]` = two requirements are contradictory; needs resolution
- `[Measurability]` = requirement cannot be objectively verified without additional criteria
- Items prefixed with `[Spec §X]` reference existing spec sections for cross-check
