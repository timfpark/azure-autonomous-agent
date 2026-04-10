<!-- markdownlint-disable-file -->
# Planning Log: Agent Framework Scaffolding

## Discrepancy Log

Gaps and differences identified between research findings and the implementation plan.

### Unaddressed Research Items

* DR-01: Update `.github/instructions/agent-framework/agent-framework.instructions.md` to match actual SDK API
  * Source: .copilot-tracking/research/2026-04-10/agent-framework-scaffolding-research.md (Lines 108-120)
  * Reason: Instruction file update is a distinct task from project scaffolding. Mixing both in one implementation risks scope creep and makes the scaffolding PR harder to review.
  * Impact: medium — The instruction file contains incorrect API patterns (`ExecutorContext`, `AIAgent`, `.add_executor()`, `.add_switch_edge()`) that will mislead Copilot and developers. Scaffolding uses the correct API regardless.

* DR-02: DevUI integration as optional dev dependency
  * Source: .copilot-tracking/research/2026-04-10/agent-framework-scaffolding-research.md (Lines 165-170)
  * Reason: DevUI is a preview feature. CLI runner provides sufficient local testing for scaffolding scope. DevUI can be added in a follow-on task.
  * Impact: low — Does not affect scaffolding functionality; alternative interactive testing is available later.

* DR-03: Checkpointing and Azure Functions integration
  * Source: .copilot-tracking/research/subagents/2026-04-10/mixed-workflow-research.md (recommended next steps)
  * Reason: Azure Functions hosting is a separate concern per ADR-0003. Checkpointing makes sense when durable workflows are introduced.
  * Impact: low — Not needed for CLI-based proof-of-concept.

* DR-04: `context_mode` options for multi-agent chaining
  * Source: .copilot-tracking/research/subagents/2026-04-10/mixed-workflow-research.md (recommended next steps)
  * Reason: Single-agent workflow does not require context mode configuration. Relevant when multi-agent orchestrations are added.
  * Impact: low — Not applicable to current single-agent workflow design.

* DR-05: config.py created but not imported by CLI or workflow
  * Source: Plan Validator finding
  * Reason: `PilotSettings` establishes the configuration pattern for future use but is not needed by the initial triage workflow (which relies on `OpenAIChatClient` auto-resolution from env vars). Wiring it into `cli.py` is deferred until config-dependent features (observability, custom routing) are added.
  * Impact: low — Dead code in scaffolding. Establishes pattern without adding runtime behavior.

* DR-06: structlog dependency declared but not imported
  * Source: Plan Validator finding
  * Reason: structlog is listed in dependencies to establish the structured logging convention per python.instructions.md. Actual import and configuration will happen in WI-04 (observability scaffolding). Removing it now and re-adding later adds churn.
  * Impact: low — Unused dependency; does not affect functionality.

* DR-05: `config.py` (`PilotSettings`) created but never imported by CLI or workflow code
  * Source: Details Step 2.3 creates `src/pilot/config.py`; Steps 3.2 (`triage.py`) and 4.1 (`cli.py`) never import it
  * Reason: `OpenAIChatClient` auto-resolves credentials from environment variables, bypassing `PilotSettings`. The `.env` file loading that `PilotSettings` provides never executes because the module is never imported.
  * Impact: minor — Dead code in scaffolding. Users following `.env.example` expect `.env` to be read, but the running code never loads it via `PilotSettings`.

* DR-06: `structlog` dependency included in `pyproject.toml` but not used in any code
  * Source: Details Step 1.1 includes `structlog>=25.1,<26`; no source file imports structlog
  * Reason: The CLI and workflow code use standard library `logging`. Structlog is included for future observability work (WI-04) but is unused in the scaffolding scope.
  * Impact: minor — Unnecessary dependency in initial scaffolding; no code depends on it.

### Plan Deviations from Research

* ~~DD-01~~: Removed — documented alignment, not a deviation. Plan uses `[dependency-groups]` (PEP 735) as research recommends.

* DD-02: Simplified config.py vs full nested settings
  * Research recommends: Full nested settings with `AzureOpenAISettings`, `ObservabilitySettings`, `PilotSettings` with nested fields
  * Plan implements: Simplified `AzureOpenAISettings` and `PilotSettings` without `ObservabilitySettings`
  * Rationale: `OpenAIChatClient` auto-resolves environment variables directly. The `PilotSettings` class adds `.env` file loading and validation but remains simple. `ObservabilitySettings` is deferred until observability infrastructure (OpenTelemetry, Application Insights) is added per ADR-0003.

* ~~DD-03~~: Removed — documented alignment, not a deviation. Plan uses correct v1.0.1 SDK API as research recommends.

* DD-04: Deterministic CLI paths may fail without LLM credentials
  * Research recommends: "Pure deterministic workflows require no LLM configuration" (Key Discovery #2). Applies to workflows composed entirely of deterministic executors.
  * Plan implements: Mixed workflow that unconditionally creates `OpenAIChatClient()` during `create_triage_workflow()` assembly. Success criterion claims `uv run pilot "Server is down"` produces deterministic output without credentials.
  * Rationale: Research Key Discovery #2 applies to *purely* deterministic workflows, not to mixed workflows containing an LLM agent. The triage workflow's `create_analyzer_agent()` calls `OpenAIChatClient()` at workflow construction time regardless of which routing path will execute. If `OpenAIChatClient()` raises on construction without environment variables, all paths (including deterministic) are blocked. The try/except in `cli.py` catches this but exits with code 1, contradicting the success criterion. Resolution options: (a) lazy-initialize the agent only when the "unknown" route is taken, (b) verify that `OpenAIChatClient()` construction is lazy and does not throw without credentials, or (c) adjust success criteria to require credentials for all paths.

* DD-05: `uv.lock` ignored in `.gitignore` despite reproducibility guidance
  * Research recommends: "Use `uv` or `pip-compile` for reproducible lock files" (python.instructions.md)
  * Plan implements: `.gitignore` includes `uv.lock`, preventing the lock file from being committed
  * Rationale: For an application (not a library), the lock file should typically be committed to ensure all developers and CI use identical dependency versions. Ignoring `uv.lock` undermines the reproducibility that the lock file provides. The `uv.lock` entry should be removed from `.gitignore`.
  * Resolution: Implementation removed `uv.lock` from `.gitignore` per this deviation guidance.

* DD-06: `typing.Never` instead of `typing_extensions.Never`
  * Details file specifies: `from typing_extensions import Never`
  * Implementation uses: `from typing import Never`
  * Rationale: Python 3.12+ includes `Never` in the standard `typing` module. ruff `UP035` flags `typing_extensions.Never` as unnecessary. Using `typing.Never` follows the python.instructions.md convention of preferring built-in types.

* DD-07: Minimal README.md created as hatchling build requirement
  * Details file specifies: README.md creation in Phase 6
  * Implementation creates: Minimal placeholder README in Phase 1
  * Rationale: `pyproject.toml` declares `readme = "README.md"` and hatchling requires the file to exist for `uv sync` to succeed. Phase 6 replaces the placeholder with the full README.

## Implementation Paths Considered

### Selected: Minimal extensible scaffolding with mixed workflow

* Approach: src layout, single triage workflow with deterministic classifier + switch-case → deterministic handlers + LLM agent, CLI entry point, README
* Rationale: Delivers the ADR-0002 proof-of-concept pattern (deterministic classification → route to handler or LLM agent) with minimal code. Establishes framework conventions for future development. Deterministic paths work without credentials, reducing setup friction.
* Evidence: .copilot-tracking/research/2026-04-10/agent-framework-scaffolding-research.md (Lines 280-350)

### IP-01: Full domain module scaffolding

* Approach: Create all domain modules (triggers/, classifiers/, handlers/, agents/, workflows/, common/) with models.py and executors.py in each
* Trade-offs: Establishes complete structure upfront vs. creating mostly empty stub files. Provides clear module boundaries from day one but violates the principle of building what is needed.
* Rejection rationale: Over-engineered for initial scaffolding. Most modules would be empty. Domain modules should emerge as implementation progresses.

### IP-02: Deterministic-only workflow (no LLM)

* Approach: Only create deterministic executors; defer LLM agent integration to a later task
* Trade-offs: Simpler initial implementation, no credential requirements vs. not demonstrating the mixed workflow pattern that is the core of ADR-0002.
* Rejection rationale: User explicitly requested a mixed deterministic+LLM workflow. The ADR-0002 confirmation section requires demonstrating both deterministic handlers and LLM agents in the same workflow.

### IP-03: Start with Azure Functions

* Approach: Include Azure Functions project structure (function_app.py, host.json, local.settings.json) from the start
* Trade-offs: Gets closer to production deployment from day one vs. mixing concerns and increasing initial complexity.
* Rejection rationale: Separate concern per ADR-0003. CLI testing is the immediate goal. Azure Functions hosting will be its own scaffolding task.

## Suggested Follow-On Work

Items identified during planning that fall outside current scope.

* WI-01: Update agent-framework.instructions.md — Correct outdated API patterns (`ExecutorContext` → `WorkflowContext`, `AIAgent` → `Agent`, `WorkflowBuilder` method signatures) to match v1.0.1 SDK (high)
  * Source: DR-01
  * Dependency: This scaffolding must complete first to validate the correct patterns

* WI-02: Add DevUI as optional development tool — Install `agent-framework-devui` as dev dependency, add DevUI launch instructions to README (low)
  * Source: DR-02
  * Dependency: Scaffolding complete; DevUI discovers workflows from directory structure

* WI-03: Azure Functions scaffolding — Add `function_app.py`, `host.json`, `local.settings.json`, and Durable Functions integration per ADR-0003 (high)
  * Source: DR-03, ADR-0003 confirmation criteria
  * Dependency: This scaffolding must complete first; Azure Functions hosts the same workflows

* WI-04: Observability scaffolding — Add OpenTelemetry configuration, structlog setup, Application Insights integration per ADR-0003 (medium)
  * Source: ADR-0003 observability architecture
  * Dependency: Basic scaffolding complete; structlog already in dependencies

* WI-05: Add comprehensive test suite — Mock LLM agent tests, workflow integration tests, CLI tests (medium)
  * Source: Current tests only cover deterministic executors
  * Dependency: None beyond scaffolding
