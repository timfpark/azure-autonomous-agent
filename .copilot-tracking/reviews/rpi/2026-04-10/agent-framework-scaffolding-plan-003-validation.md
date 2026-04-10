<!-- markdownlint-disable-file -->
# RPI Validation: Phase 3 — Triage Workflow

**Plan**: agent-framework-scaffolding-plan.instructions.md
**Changes log**: agent-framework-scaffolding-changes.md
**Research**: agent-framework-scaffolding-research.md
**Phase**: 3 (Triage Workflow)
**Validation date**: 2026-04-10
**Status**: Passed

## Steps Validated

| Step | Description | Status |
|------|-------------|--------|
| 3.1 | Create `src/pilot/workflows/__init__.py` | Pass |
| 3.2 | Create `src/pilot/workflows/triage.py` | Pass |

## Validation Points

### 1. Correct Agent Framework v1.0.1 API Usage

**Status: Pass**

All imports and API calls use the correct v1.0.1 SDK surface as documented in `agent-framework-python-api-research.md` and `mixed-workflow-research.md`.

| API Element | Expected (v1.0.1) | Found in Implementation | Status |
|---|---|---|---|
| Context type | `WorkflowContext` | `WorkflowContext` ([triage.py](src/pilot/workflows/triage.py#L29)) | Pass |
| Agent class | `Agent` | `Agent` ([triage.py](src/pilot/workflows/triage.py#L21)) | Pass |
| Builder pattern | `WorkflowBuilder(start_executor=)` | `WorkflowBuilder(start_executor=classify)` ([triage.py](src/pilot/workflows/triage.py#L213)) | Pass |
| Routing | `Case`/`Default` | `add_switch_case_edge_group(classify, [Case(...), Default(...)])` ([triage.py](src/pilot/workflows/triage.py#L214-L219)) | Pass |
| Agent wrapping | `AgentExecutor(agent)` | `AgentExecutor(agent)` ([triage.py](src/pilot/workflows/triage.py#L156)) | Pass |
| Executor decorator | `@executor(id=...)` | `@executor(id="handle_alert")` ([triage.py](src/pilot/workflows/triage.py#L62)) | Pass |
| Handler decorator | `@handler` on Executor method | `@handler` on `classify` method ([triage.py](src/pilot/workflows/triage.py#L58)) | Pass |
| Chat client | `OpenAIChatClient()` | `OpenAIChatClient()` ([triage.py](src/pilot/workflows/triage.py#L138)) | Pass |
| Agent constructor | `Agent(client=, instructions=, name=)` | `Agent(client=client, instructions=..., name="analyzer")` ([triage.py](src/pilot/workflows/triage.py#L142)) | Pass |

No outdated API patterns (`ExecutorContext`, `AIAgent`, `.add_executor()`, `.add_switch_edge()`) are present.

### 2. Deterministic-First Principle (ADR-0002)

**Status: Pass**

The workflow implements deterministic-first routing:

* `ClassifyExecutor` — deterministic keyword classification, no LLM ([triage.py](src/pilot/workflows/triage.py#L55-L68))
* `handle_alert` — deterministic response for high-severity events ([triage.py](src/pilot/workflows/triage.py#L71-L79))
* `handle_log` — deterministic response for low-severity events ([triage.py](src/pilot/workflows/triage.py#L82-L90))
* LLM agent reserved only for "unknown" classification route ([triage.py](src/pilot/workflows/triage.py#L128-L156))

Two of three routes (high/low) are fully deterministic. The LLM path is used only when deterministic classification produces an "unknown" result, consistent with ADR-0002's principle: "if you can write a function to handle the task, do that instead of using an AI agent."

### 3. Pydantic Models for Typed Data Flow

**Status: Pass**

* `ClassificationResult(BaseModel)` — typed classification output with `route`, `confidence`, `original_message` ([triage.py](src/pilot/workflows/triage.py#L43-L47))
* `AnalysisResult(BaseModel)` — typed LLM output schema with `summary`, `suggested_action` ([triage.py](src/pilot/workflows/triage.py#L50-L54))
* `ClassificationResult` flows between executors via `ctx.send_message(result)` ([triage.py](src/pilot/workflows/triage.py#L67))
* `AnalysisResult` used as `response_format` for structured agent output ([triage.py](src/pilot/workflows/triage.py#L153))
* `AnalysisResult.model_validate_json()` used to parse agent response ([triage.py](src/pilot/workflows/triage.py#L119))

### 4. Graceful Fallback When LLM Credentials Missing

**Status: Pass**

`create_triage_workflow()` wraps `create_analyzer_agent()` in try/except ([triage.py](src/pilot/workflows/triage.py#L200-L223)):

* On success: builds full workflow graph with agent path
* On failure: builds alternate workflow graph with `agent_unavailable` fallback executor that yields a "manual review" notice
* Deterministic paths (high/low severity) work in both cases
* Changes log confirms CLI validation: `uv run pilot "Something happened"` produces fallback notice without credentials

### 5. Switch-Case Routing with Case/Default Pattern

**Status: Pass**

Routing implemented with `add_switch_case_edge_group()` ([triage.py](src/pilot/workflows/triage.py#L214-L219)):

```
ClassifyExecutor
    ├─ Case(route="high")    → handle_alert
    ├─ Case(route="unknown") → prepare_for_agent → AgentExecutor → finalize_response
    └─ Default               → handle_log
```

* Custom `_route_matches()` predicate matches `ClassificationResult.route` values ([triage.py](src/pilot/workflows/triage.py#L161-L167))
* `Default` catches all unmatched routes (including "low"), preventing silent failures per agent-framework.instructions.md
* Fallback graph substitutes `agent_unavailable` for `prepare_for_agent` when credentials are absent

### 6. Agent Wrapping with AgentExecutor

**Status: Pass**

`create_analyzer_agent()` explicitly wraps `Agent` in `AgentExecutor` ([triage.py](src/pilot/workflows/triage.py#L156)):

```python
return AgentExecutor(agent)
```

This follows the documented pattern from `mixed-workflow-research.md`: explicit `AgentExecutor` is required for switch-case routing and custom configuration. The function also:

* Uses `OpenAIChatClient()` with auto-resolution from env vars ([triage.py](src/pilot/workflows/triage.py#L138))
* Raises `ConfigurationError` with a helpful message on credential failure ([triage.py](src/pilot/workflows/triage.py#L139-L143))
* Sets `default_options={"response_format": AnalysisResult}` for structured output ([triage.py](src/pilot/workflows/triage.py#L153))

### 7. Type Annotations on All Functions

**Status: Partial**

All executor functions and handlers have full parameter and return type annotations. Two functions are missing return type annotations:

* `_route_matches(expected: str)` — missing return type, should be `Callable[[Any], bool]` ([triage.py](src/pilot/workflows/triage.py#L161))
* `create_triage_workflow()` — missing return type ([triage.py](src/pilot/workflows/triage.py#L183))

See findings M-01 and M-02 below.

## Step 3.1 Detailed Comparison

### File: `src/pilot/workflows/__init__.py`

| Attribute | Plan | Implementation | Match |
|---|---|---|---|
| Content | `"""Workflow definitions for the pilot agent system."""` | `"""Workflow definitions for the pilot agent system."""` | Exact |
| File exists | Required | Confirmed | Pass |

**Step status: Pass**

## Step 3.2 Detailed Comparison

### Plan Components vs Implementation

| Plan Component | Implementation | Status |
|---|---|---|
| 1. Pydantic models (`ClassificationResult`, `AnalysisResult`) | Both present with correct fields | Pass |
| 2. Deterministic executors (`ClassifyExecutor`, `handle_alert`, `handle_log`) | All three present with correct logic | Pass |
| 3. Agent bridge executors (`prepare_for_agent`, `finalize_response`) | Both present with correct data flow | Pass |
| 4. LLM agent factory (`create_analyzer_agent`) | Present with `AgentExecutor` wrapping and `ConfigurationError` | Pass |
| 5. Workflow assembly (`create_triage_workflow`) | Present with switch-case routing and graceful fallback | Pass |

### Documented Deviations Applied

| Deviation | Description | Evidence | Assessment |
|---|---|---|---|
| DD-06 | `from typing import Never` instead of `from typing_extensions import Never` | [triage.py](src/pilot/workflows/triage.py#L17) | Correct — Python 3.12+ includes `Never` in stdlib; ruff UP035 flags `typing_extensions` import |
| DD-04 | Eager agent construction with graceful fallback instead of lazy initialization | [triage.py](src/pilot/workflows/triage.py#L200-L223) | Correct — deterministic paths work without credentials |

**Step status: Pass**

## Findings

### Minor Findings

**M-01: Missing return type annotation on `_route_matches`**

* Severity: Minor
* Standard: python.instructions.md — "Annotate all function signatures (parameters and return types)"
* Evidence: [triage.py](src/pilot/workflows/triage.py#L161) — `def _route_matches(expected: str):` has no return type
* Expected: `def _route_matches(expected: str) -> Callable[[Any], bool]:`
* Mitigating: Private helper (underscore prefix), inner function has return annotation (`-> bool`)

**M-02: Missing return type annotation on `create_triage_workflow`**

* Severity: Minor
* Standard: python.instructions.md — "Annotate all function signatures (parameters and return types)"
* Evidence: [triage.py](src/pilot/workflows/triage.py#L183) — `def create_triage_workflow():` has no return type
* Expected: `def create_triage_workflow() -> Workflow:` (importing `Workflow` from `agent_framework`)
* Mitigating: Return type is inferrable from `WorkflowBuilder(...).build()` call

**M-03: Misleading comment about lazy agent construction**

* Severity: Minor
* Category: Documentation accuracy
* Evidence: [triage.py](src/pilot/workflows/triage.py#L199) — Comment: "Lazy agent construction: only fails when the unknown route is triggered"
* Actual behavior: Agent construction is attempted eagerly at workflow build time; if it fails, an alternative workflow graph is built. The agent does NOT fail lazily when the unknown route is triggered — it fails (or succeeds) at `create_triage_workflow()` call time.
* Impact: Could mislead developers about the actual initialization timing

## Coverage Assessment

### Phase 3 Plan Coverage

* **Plan items checked**: 2 of 2 steps (100%)
* **Plan items passing**: 2 of 2 (100%)
* **Validation points checked**: 7 of 7 (100%)
* **Validation points fully passing**: 6 of 7 (86%)
* **Validation points partially passing**: 1 of 7 (14% — type annotations)

### Findings Summary

| Severity | Count |
|----------|-------|
| Critical | 0 |
| Major | 0 |
| Minor | 3 |
| **Total** | **3** |

All 3 minor findings are style/documentation gaps. No missing functionality or specification deviations were identified.

### Files Verified

| File | Exists | Content Matches Plan |
|------|--------|---------------------|
| src/pilot/workflows/__init__.py | Yes | Exact match |
| src/pilot/workflows/triage.py | Yes | Match (with documented deviations DD-04, DD-06) |

### Cross-Reference Verification

* Changes log lists both files as "Added" — confirmed present in workspace
* Changes log describes: "Mixed deterministic+LLM triage workflow with ClassifyExecutor, handle_alert, handle_log, prepare_for_agent, finalize_response, create_analyzer_agent, create_triage_workflow with graceful agent fallback" — all components verified in implementation
* Tests in `tests/workflows/test_triage.py` (Phase 5) cover deterministic components from this phase — 9 tests pass per changes log validation summary
