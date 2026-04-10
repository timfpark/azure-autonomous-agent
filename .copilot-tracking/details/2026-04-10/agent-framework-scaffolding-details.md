<!-- markdownlint-disable-file -->
# Implementation Details: Agent Framework Scaffolding

## Context Reference

Sources: .copilot-tracking/research/2026-04-10/agent-framework-scaffolding-research.md, .copilot-tracking/research/subagents/2026-04-10/agent-framework-python-api-research.md, .copilot-tracking/research/subagents/2026-04-10/python-project-scaffolding-research.md, .copilot-tracking/research/subagents/2026-04-10/cli-runner-research.md, .copilot-tracking/research/subagents/2026-04-10/mixed-workflow-research.md

## Implementation Phase 1: Project Configuration

<!-- parallelizable: false -->

### Step 1.1: Create pyproject.toml

Create `pyproject.toml` at the workspace root with project metadata, dependencies, build system, and tool configuration.

```toml
[project]
name = "pilot"
version = "0.1.0"
description = "Autonomous agent system using Microsoft Agent Framework"
readme = "README.md"
requires-python = ">=3.12"
license = "MIT"
dependencies = [
    "agent-framework>=1.0.1,<2",
    "pydantic>=2.11,<3",
    "pydantic-settings>=2.9,<3",
    "structlog>=25.1,<26",
]

[project.scripts]
pilot = "pilot.cli:main"

[build-system]
requires = ["hatchling>=1.26"]
build-backend = "hatchling.build"

[dependency-groups]
dev = [
    "pytest>=8.3,<9",
    "pytest-asyncio>=0.25,<1",
    "ruff>=0.11,<1",
]

[tool.ruff]
line-length = 120
target-version = "py312"

[tool.ruff.lint]
select = [
    "E",      # pycodestyle errors
    "W",      # pycodestyle warnings
    "F",      # pyflakes
    "I",      # isort
    "UP",     # pyupgrade
    "B",      # flake8-bugbear
    "ASYNC",  # flake8-async
    "S",      # flake8-bandit (security)
    "RUF",    # Ruff-specific rules
]

[tool.ruff.lint.isort]
known-first-party = ["pilot"]

[tool.ruff.format]
quote-style = "double"

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
```

Files:
* pyproject.toml - New file at workspace root

Discrepancy references:
* Addresses DD-01: Uses correct `[dependency-groups]` (PEP 735) instead of legacy `[tool.uv.dev-dependencies]`

Success criteria:
* File is valid TOML
* `uv sync` resolves all dependencies

Context references:
* .copilot-tracking/research/subagents/2026-04-10/python-project-scaffolding-research.md (Lines 1-95) - pyproject.toml structure and rationale
* .github/instructions/python/python.instructions.md (Lines 5-8) - ruff format, 120 char line length

Dependencies:
* None (first step)

### Step 1.2: Create .python-version

Create `.python-version` at the workspace root to pin the Python version for uv.

```text
3.12
```

Files:
* .python-version - New file at workspace root

Success criteria:
* uv uses Python 3.12 for virtual environment creation

Context references:
* .copilot-tracking/research/subagents/2026-04-10/python-project-scaffolding-research.md (Lines 200-210) - uv uses .python-version for venv creation

Dependencies:
* None

### Step 1.3: Create .gitignore

Create `.gitignore` at the workspace root with Python, uv, and IDE entries.

```gitignore
# Python
__pycache__/
*.py[cod]
*$py.class
*.egg-info/
*.egg
dist/
build/

# Virtual environments
.venv/
venv/

# Environment
.env

# IDE
.vscode/
.idea/
*.swp
*.swo

# OS
.DS_Store
Thumbs.db

# Testing
.pytest_cache/
.coverage
htmlcov/

# Ruff
.ruff_cache/
```

Files:
* .gitignore - New file at workspace root

Success criteria:
* Git ignores `.venv/`, `.env`, `__pycache__/`, `.ruff_cache/`
* `uv.lock` is NOT ignored (committed for reproducible installs per DD-05)

Context references:
* .copilot-tracking/research/subagents/2026-04-10/python-project-scaffolding-research.md (Lines 186-197) - gitignore entries

Dependencies:
* None

### Step 1.4: Create .env.example

Create `.env.example` at the workspace root documenting required and optional environment variables.

```bash
# Azure OpenAI (required for LLM agent path)
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_API_KEY=
AZURE_OPENAI_MODEL=gpt-4o

# Alternative: OpenAI direct (for local development without Azure)
# OPENAI_API_KEY=sk-...
# OPENAI_MODEL=gpt-4o

# Observability
PILOT_LOG_LEVEL=INFO
```

Files:
* .env.example - New file at workspace root

Success criteria:
* Documents all required environment variables for LLM agent path
* Comments indicate which variables are alternatives

Context references:
* .copilot-tracking/research/subagents/2026-04-10/mixed-workflow-research.md (Lines 250-290) - OpenAIChatClient environment variable resolution
* .copilot-tracking/research/subagents/2026-04-10/python-project-scaffolding-research.md (Lines 360-410) - .env.example conventions

Dependencies:
* None

## Implementation Phase 2: Source Package Structure

<!-- parallelizable: false -->

### Step 2.1: Create src/pilot/__init__.py

Create `src/pilot/__init__.py` with package version metadata.

```python
"""Pilot: Autonomous agent system using Microsoft Agent Framework."""

__version__ = "0.1.0"
```

Files:
* src/pilot/__init__.py - New file

Success criteria:
* `from pilot import __version__` returns `"0.1.0"`

Context references:
* .copilot-tracking/research/subagents/2026-04-10/python-project-scaffolding-research.md (Lines 140-160) - Minimal __init__.py convention

Dependencies:
* Step 1.1 (pyproject.toml must exist for src layout)

### Step 2.2: Create src/pilot/__main__.py

Create `src/pilot/__main__.py` to enable `python -m pilot` invocation.

```python
"""Enable `python -m pilot` invocation."""

from pilot.cli import main

if __name__ == "__main__":
    main()
```

Files:
* src/pilot/__main__.py - New file

Success criteria:
* `uv run python -m pilot --help` shows CLI help

Context references:
* .copilot-tracking/research/subagents/2026-04-10/python-project-scaffolding-research.md (Lines 310-340) - __main__.py pattern
* .copilot-tracking/research/subagents/2026-04-10/cli-runner-research.md (Lines 1-30) - asyncio.run() bridge pattern

Dependencies:
* Step 4.1 (cli.py must exist)

### Step 2.3: Create src/pilot/config.py

Create `src/pilot/config.py` with Pydantic BaseSettings for environment-based configuration.

```python
"""Application configuration via environment variables."""

from pydantic import Field
from pydantic_settings import BaseSettings


class AzureOpenAISettings(BaseSettings):
    """Azure OpenAI service configuration."""

    model_config = {"env_prefix": "AZURE_OPENAI_"}

    endpoint: str | None = Field(default=None, description="Azure OpenAI endpoint URL")
    api_key: str | None = Field(default=None, description="Azure OpenAI API key")
    model: str = Field(default="gpt-4o", description="Model deployment name")


class PilotSettings(BaseSettings):
    """Root configuration for the pilot agent system."""

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

    log_level: str = Field(default="INFO", description="Log level")
    azure_openai: AzureOpenAISettings = Field(default_factory=AzureOpenAISettings)
```

Files:
* src/pilot/config.py - New file

Discrepancy references:
* Addresses DD-02: Uses `OpenAIChatClient` env var auto-resolution as primary; `BaseSettings` provides validation overlay and `.env` loading

Success criteria:
* `PilotSettings()` loads without error when no env vars are set (all have defaults or are optional)
* `PilotSettings()` reads from `.env` file when present

Context references:
* .copilot-tracking/research/subagents/2026-04-10/python-project-scaffolding-research.md (Lines 350-420) - Pydantic BaseSettings pattern
* .github/instructions/python/python.instructions.md (Lines 40-48) - Pydantic BaseModel conventions

Dependencies:
* Step 1.1 (pydantic-settings dependency)

### Step 2.4: Create common package

Create `src/pilot/common/__init__.py` and `src/pilot/common/exceptions.py` with base exception hierarchy.

`src/pilot/common/__init__.py`:

```python
"""Shared utilities for the pilot agent system."""
```

`src/pilot/common/exceptions.py`:

```python
"""Base exception hierarchy for the pilot agent system."""


class PilotError(Exception):
    """Base exception for all pilot-specific errors."""


class WorkflowError(PilotError):
    """Error during workflow execution."""


class ConfigurationError(PilotError):
    """Error in application configuration."""
```

Files:
* src/pilot/common/__init__.py - New file
* src/pilot/common/exceptions.py - New file

Success criteria:
* `from pilot.common.exceptions import PilotError` imports successfully
* Exception hierarchy: `PilotError` → `WorkflowError`, `ConfigurationError`

Context references:
* .github/instructions/python/python.instructions.md (Lines 55-57) - Domain-specific exception hierarchies
* .copilot-tracking/research/subagents/2026-04-10/python-project-scaffolding-research.md (Lines 165-175) - common/ package convention

Dependencies:
* Step 2.1 (parent package must exist)

## Implementation Phase 3: Triage Workflow

<!-- parallelizable: false -->

### Step 3.1: Create workflows package

Create `src/pilot/workflows/__init__.py`.

```python
"""Workflow definitions for the pilot agent system."""
```

Files:
* src/pilot/workflows/__init__.py - New file

Success criteria:
* `import pilot.workflows` succeeds

Context references:
* .copilot-tracking/research/subagents/2026-04-10/python-project-scaffolding-research.md (Lines 165-175) - One module per bounded domain

Dependencies:
* Step 2.1 (parent package must exist)

### Step 3.2: Create triage workflow

Create `src/pilot/workflows/triage.py` with the mixed deterministic+LLM triage workflow. This is the central implementation file containing:

1. Pydantic models for typed data flow (`ClassificationResult`, `AnalysisResult`)
2. Deterministic executors (`ClassifyExecutor`, `handle_alert`, `handle_log`)
3. Agent bridge executors (`prepare_for_agent`, `finalize_response`)
4. LLM agent factory (`create_analyzer_agent`)
5. Workflow assembly function (`create_triage_workflow`)

```python
"""Triage workflow: classify events and route to deterministic handlers or LLM agent.

This workflow demonstrates the deterministic-first pattern from ADR-0002:
- Deterministic classification of input events
- Switch-case routing based on classification
- Deterministic handlers for well-defined cases (high/low severity)
- LLM agent for open-ended analysis (unknown severity)

The LLM agent path requires Azure OpenAI or OpenAI credentials.
Deterministic paths work without any credentials.
"""

from __future__ import annotations

import logging
from typing import Any

from agent_framework import (
    Agent,
    AgentExecutor,
    AgentExecutorRequest,
    AgentExecutorResponse,
    Case,
    Default,
    Executor,
    Message,
    WorkflowBuilder,
    WorkflowContext,
    executor,
    handler,
)
from agent_framework.openai import OpenAIChatClient
from pydantic import BaseModel
from typing_extensions import Never

logger = logging.getLogger(__name__)


# --- Pydantic models ---


class ClassificationResult(BaseModel):
    """Result of deterministic event classification."""

    route: str
    confidence: float
    original_message: str


class AnalysisResult(BaseModel):
    """Structured output from the LLM analyzer agent."""

    summary: str
    suggested_action: str


# --- Deterministic executors ---


class ClassifyExecutor(Executor):
    """Deterministic classifier — routes events by keyword matching."""

    def __init__(self) -> None:
        super().__init__(id="classify")

    @handler
    async def classify(self, message: str, ctx: WorkflowContext[ClassificationResult]) -> None:
        lower = message.lower()
        if any(keyword in lower for keyword in ["critical", "error", "down", "outage", "crash"]):
            result = ClassificationResult(route="high", confidence=1.0, original_message=message)
        elif any(keyword in lower for keyword in ["warning", "slow", "degraded", "latency"]):
            result = ClassificationResult(route="low", confidence=0.8, original_message=message)
        else:
            result = ClassificationResult(route="unknown", confidence=0.5, original_message=message)
        await ctx.send_message(result)


@executor(id="handle_alert")
async def handle_alert(
    classification: ClassificationResult,
    ctx: WorkflowContext[Never, str],
) -> None:
    """Handle high-severity events with immediate alert."""
    await ctx.yield_output(
        f"ALERT: High-severity event detected (confidence: {classification.confidence}). "
        f"Immediate action required.\n"
        f"Event: {classification.original_message}"
    )


@executor(id="handle_log")
async def handle_log(
    classification: ClassificationResult,
    ctx: WorkflowContext[Never, str],
) -> None:
    """Handle low-severity events with logging."""
    await ctx.yield_output(
        f"LOG: Low-severity event noted (confidence: {classification.confidence}). "
        f"Monitoring continues.\n"
        f"Event: {classification.original_message}"
    )


# --- Agent bridge executors ---


@executor(id="prepare_for_agent")
async def prepare_for_agent(
    classification: ClassificationResult,
    ctx: WorkflowContext[AgentExecutorRequest],
) -> None:
    """Convert classification result to AgentExecutorRequest for the LLM agent."""
    prompt = (
        f"Analyze the following event and suggest an appropriate action.\n\n"
        f"Event: {classification.original_message}\n"
        f"Classification: {classification.route}\n"
        f"Confidence: {classification.confidence}"
    )
    await ctx.send_message(
        AgentExecutorRequest(
            messages=[Message("user", contents=[prompt])],
            should_respond=True,
        )
    )


@executor(id="finalize_response")
async def finalize_response(
    response: AgentExecutorResponse,
    ctx: WorkflowContext[Never, str],
) -> None:
    """Parse LLM agent output and yield final workflow result."""
    parsed = AnalysisResult.model_validate_json(response.agent_response.text)
    await ctx.yield_output(f"Analysis: {parsed.summary}\nSuggested action: {parsed.suggested_action}")


# --- LLM agent factory ---


def create_analyzer_agent() -> AgentExecutor:
    """Create the LLM-driven analyzer agent.

    Uses OpenAIChatClient which auto-resolves credentials from environment variables:
    - AZURE_OPENAI_ENDPOINT + AZURE_OPENAI_API_KEY (Azure OpenAI)
    - OPENAI_API_KEY (OpenAI direct)

    Raises ConfigurationError if no LLM credentials are available.
    """
    from pilot.common.exceptions import ConfigurationError

    try:
        client = OpenAIChatClient()
    except Exception as exc:
        raise ConfigurationError(
            "LLM credentials required for the analyzer agent. "
            "Set AZURE_OPENAI_ENDPOINT + AZURE_OPENAI_API_KEY or OPENAI_API_KEY."
        ) from exc
    agent = Agent(
        client=client,
        instructions=(
            "You are an operations analyst. Analyze the event described and suggest an appropriate action. "
            "Always respond with JSON containing 'summary' (string) and 'suggested_action' (string)."
        ),
        name="analyzer",
        default_options={"response_format": AnalysisResult},
    )
    return AgentExecutor(agent)


# --- Switch-case routing helpers ---


def _route_matches(expected: str):
    """Return a predicate that matches ClassificationResult.route."""

    def condition(message: Any) -> bool:
        return isinstance(message, ClassificationResult) and message.route == expected

    return condition


# --- Workflow assembly ---


def create_triage_workflow():
    """Build the triage workflow graph.

    The LLM agent is lazily constructed: OpenAIChatClient() is only called
    when create_analyzer_agent() is invoked. If credentials are not configured,
    the workflow still builds and deterministic paths (high/low severity) work.
    The unknown-severity path will raise ConfigurationError at runtime.

    Workflow graph:
        ClassifyExecutor
            ├─ route="high"    → handle_alert (deterministic)
            ├─ route="unknown" → prepare_for_agent → AnalyzerAgent → finalize_response
            └─ default         → handle_log (deterministic)
    """
    classify = ClassifyExecutor()

    # Lazy agent construction: only fails when the unknown route is triggered
    # This allows deterministic paths to work without LLM credentials
    try:
        analyzer = create_analyzer_agent()
    except Exception:
        # If agent creation fails, create a fallback executor for the unknown path
        @executor(id="agent_unavailable")
        async def agent_unavailable(
            classification: ClassificationResult,
            ctx: WorkflowContext[Never, str],
        ) -> None:
            await ctx.yield_output(
                f"NOTICE: LLM agent unavailable (no credentials configured). "
                f"Event requires manual review.\n"
                f"Event: {classification.original_message}"
            )

        return (
            WorkflowBuilder(start_executor=classify)
            .add_switch_case_edge_group(
                classify,
                [
                    Case(condition=_route_matches("high"), target=handle_alert),
                    Case(condition=_route_matches("unknown"), target=agent_unavailable),
                    Default(target=handle_log),
                ],
            )
            .build()
        )

    return (
        WorkflowBuilder(start_executor=classify)
        .add_switch_case_edge_group(
            classify,
            [
                Case(condition=_route_matches("high"), target=handle_alert),
                Case(condition=_route_matches("unknown"), target=prepare_for_agent),
                Default(target=handle_log),
            ],
        )
        .add_edge(prepare_for_agent, analyzer)
        .add_edge(analyzer, finalize_response)
        .build()
    )
```

Files:
* src/pilot/workflows/triage.py - New file (primary implementation)

Discrepancy references:
* Addresses DD-03: Uses correct v1.0.1 API (`WorkflowContext`, `Agent`, `AgentExecutor`, `WorkflowBuilder(start_executor=)`) instead of outdated instruction file patterns
* Addresses DR-01: Includes both deterministic and LLM paths per ADR-0002 confirmation criteria

Success criteria:
* `from pilot.workflows.triage import create_triage_workflow` imports without error
* Workflow with "server error" input routes to `handle_alert` (deterministic, no LLM needed)
* Workflow with "slow response" input routes to `handle_log` (deterministic, no LLM needed)
* Workflow with "something happened" input routes to `prepare_for_agent → analyzer → finalize_response` (requires LLM credentials)
* `ClassificationResult` and `AnalysisResult` are valid Pydantic models
* All executors follow single-responsibility principle

Context references:
* .copilot-tracking/research/2026-04-10/agent-framework-scaffolding-research.md (Lines 280-525) - Technical scenario with code examples
* .copilot-tracking/research/subagents/2026-04-10/mixed-workflow-research.md (Lines 380-560) - switch_case_edge_group.py sample analysis
* .copilot-tracking/research/subagents/2026-04-10/agent-framework-python-api-research.md (Lines 180-300) - Executor, WorkflowBuilder, handler API
* .github/instructions/agent-framework/agent-framework.instructions.md (Lines 10-20) - Deterministic-first principle, executor single responsibility

Dependencies:
* Step 3.1 (workflows package must exist)
* Step 2.1 (pilot package must exist)
* agent-framework PyPI package installed

## Implementation Phase 4: CLI Entry Point

<!-- parallelizable: false -->

### Step 4.1: Create CLI entry point

Create `src/pilot/cli.py` with argparse-based CLI that runs the triage workflow.

```python
"""CLI entry point for the pilot agent system."""

import argparse
import asyncio
import logging
import sys

from pilot.workflows.triage import create_triage_workflow


async def _run_workflow(message: str, *, verbose: bool = False) -> None:
    """Run the triage workflow with the given input message."""
    workflow = create_triage_workflow()

    async for event in workflow.run(message, stream=True):
        if verbose:
            print(f"[{event.type}] {event.executor_id}: {event.data}")
        elif event.type == "output":
            print(event.data)


def main() -> None:
    """Parse arguments and run the triage workflow."""
    parser = argparse.ArgumentParser(
        prog="pilot",
        description="Pilot autonomous agent system — run agent workflows from the command line",
    )
    parser.add_argument("message", help="Input message or trigger data to process")
    parser.add_argument("-v", "--verbose", action="store_true", help="Show all workflow events")
    args = parser.parse_args()

    logging.basicConfig(level=logging.WARNING)
    asyncio.run(_run_workflow(args.message, verbose=args.verbose))
```

Files:
* src/pilot/cli.py - New file

Success criteria:
* `uv run pilot --help` shows usage information
* `uv run pilot "Server error"` produces output from the handle_alert executor
* `uv run pilot -v "Server error"` shows all workflow events
* Exit code 0 on success, 1 on error

Context references:
* .copilot-tracking/research/subagents/2026-04-10/cli-runner-research.md (Lines 1-100) - asyncio.run() pattern, argparse examples
* .copilot-tracking/research/2026-04-10/agent-framework-scaffolding-research.md (Lines 490-520) - CLI code example

Dependencies:
* Step 3.2 (triage workflow must exist)

## Implementation Phase 5: Tests

<!-- parallelizable: true -->

### Step 5.1: Create test infrastructure

Create test package files.

`tests/__init__.py`:

```python
```

`tests/conftest.py`:

```python
"""Shared test fixtures for the pilot test suite."""
```

`tests/workflows/__init__.py`:

```python
```

Files:
* tests/__init__.py - New empty file
* tests/conftest.py - New file with shared fixtures
* tests/workflows/__init__.py - New empty file

Success criteria:
* pytest discovers the tests directory
* Test imports resolve correctly

Context references:
* .github/instructions/python/python.instructions.md (Lines 62-68) - pytest conventions

Dependencies:
* Step 1.1 (pytest in dev dependencies)

### Step 5.2: Create triage workflow tests

Create `tests/workflows/test_triage.py` with tests for deterministic executors and workflow routing. Tests mock the LLM agent to avoid requiring credentials in CI.

```python
"""Tests for the triage workflow deterministic executors and routing."""

from pilot.workflows.triage import (
    AnalysisResult,
    ClassificationResult,
    ClassifyExecutor,
)


class TestClassificationResult:
    """Test the ClassificationResult Pydantic model."""

    def test_create_high_severity(self) -> None:
        result = ClassificationResult(route="high", confidence=1.0, original_message="server down")
        assert result.route == "high"
        assert result.confidence == 1.0
        assert result.original_message == "server down"

    def test_create_unknown(self) -> None:
        result = ClassificationResult(route="unknown", confidence=0.5, original_message="something happened")
        assert result.route == "unknown"


class TestAnalysisResult:
    """Test the AnalysisResult Pydantic model."""

    def test_create(self) -> None:
        result = AnalysisResult(summary="Test summary", suggested_action="Take action")
        assert result.summary == "Test summary"
        assert result.suggested_action == "Take action"

    def test_from_json(self) -> None:
        json_str = '{"summary": "Test", "suggested_action": "Act"}'
        result = AnalysisResult.model_validate_json(json_str)
        assert result.summary == "Test"


class TestClassifyExecutor:
    """Test the deterministic classifier executor."""

    async def test_high_severity_keywords(self) -> None:
        classify = ClassifyExecutor()
        # Test each high-severity keyword
        for keyword in ["critical", "error", "down", "outage", "crash"]:
            message = f"The server has a {keyword}"
            result = await _run_classify(classify, message)
            assert result.route == "high", f"Expected 'high' for keyword '{keyword}'"
            assert result.confidence == 1.0

    async def test_low_severity_keywords(self) -> None:
        classify = ClassifyExecutor()
        for keyword in ["warning", "slow", "degraded", "latency"]:
            message = f"System showing {keyword}"
            result = await _run_classify(classify, message)
            assert result.route == "low", f"Expected 'low' for keyword '{keyword}'"
            assert result.confidence == 0.8

    async def test_unknown_classification(self) -> None:
        classify = ClassifyExecutor()
        result = await _run_classify(classify, "Something happened in the system")
        assert result.route == "unknown"
        assert result.confidence == 0.5

    async def test_case_insensitive(self) -> None:
        classify = ClassifyExecutor()
        result = await _run_classify(classify, "CRITICAL ERROR in production")
        assert result.route == "high"

    async def test_preserves_original_message(self) -> None:
        classify = ClassifyExecutor()
        original = "Server crashed at 3am"
        result = await _run_classify(classify, original)
        assert result.original_message == original


async def _run_classify(classify_executor: ClassifyExecutor, message: str) -> ClassificationResult:
    """Helper to run the classify executor and capture its output.

    Uses the Agent Framework's WorkflowBuilder to run the executor
    within a minimal workflow, capturing the sent message.
    """
    from agent_framework import WorkflowBuilder, WorkflowContext, executor
    from typing_extensions import Never

    captured: list[ClassificationResult] = []

    @executor(id="capture")
    async def capture(result: ClassificationResult, ctx: WorkflowContext[Never, ClassificationResult]) -> None:
        captured.append(result)
        await ctx.yield_output(result)

    workflow = WorkflowBuilder(start_executor=classify_executor).add_edge(classify_executor, capture).build()
    events = await workflow.run(message)
    outputs = events.get_outputs()
    assert len(outputs) == 1
    return outputs[0]
```

Files:
* tests/workflows/test_triage.py - New file

Success criteria:
* `uv run pytest tests/workflows/test_triage.py` passes all tests
* Tests cover all classification routes (high, low, unknown)
* Tests verify case insensitivity
* Tests verify original message preservation
* Tests run without LLM credentials (all tested paths are deterministic)

Context references:
* .github/instructions/python/python.instructions.md (Lines 62-73) - pytest, pytest-asyncio, fixture conventions
* .github/instructions/agent-framework/agent-framework.instructions.md (Lines 105-115) - Test deterministic executors with typed input/output

Dependencies:
* Step 3.2 (triage.py must exist)
* Step 5.1 (test infrastructure must exist)

## Implementation Phase 6: README

<!-- parallelizable: true -->

### Step 6.1: Create README.md

Create `README.md` at the workspace root with project documentation.

The README follows these principles from the research:
1. Get the reader running in under 5 commands
2. State prerequisites clearly before setup instructions
3. Every code block should be copy-pasteable
4. Reference ADRs for architectural context
5. Include development workflow (format, lint, test)

Sections:
1. **Pilot** — project title and one-line description
2. **Prerequisites** — Python 3.12+, uv, Azure OpenAI access (optional)
3. **Quick Start** — install, configure, run (4 commands)
4. **Project Structure** — file tree with annotations
5. **Usage** — CLI examples for deterministic and LLM paths
6. **Development** — format, lint, test commands
7. **Architecture** — deterministic-first principle, ADR links, workflow diagram

Content details:

Prerequisites section lists Python 3.12+ and uv as required. Azure OpenAI access is marked as optional (required only for the LLM agent path).

Quick Start shows:
```bash
uv sync
cp .env.example .env
# Edit .env with your Azure OpenAI credentials (optional)
uv run pilot "Server is down — critical outage"
```

Usage section shows examples for each route:
- High severity (deterministic): `uv run pilot "Server is down — critical outage"`
- Low severity (deterministic): `uv run pilot "Slow response times observed"`
- Unknown (LLM): `uv run pilot "Something unusual happened"`
- Verbose mode: `uv run pilot -v "Server error"`

Development section shows:
```bash
uv run ruff format src/ tests/
uv run ruff check src/ tests/
uv run pytest
```

Architecture section explains:
- Deterministic-first: code handles classification and routing; LLM reserved for open-ended analysis
- Links to ADR-0002 and ADR-0003
- Brief description of the triage workflow graph

Files:
* README.md - New file at workspace root

Success criteria:
* README is valid markdown
* All code blocks are copy-pasteable
* Prerequisites are complete and accurate
* Quick start gets a reader running in 4 commands or fewer
* Architecture section references both ADRs

Context references:
* .copilot-tracking/research/subagents/2026-04-10/cli-runner-research.md (Lines 180-260) - README structure proposal
* .copilot-tracking/research/2026-04-10/agent-framework-scaffolding-research.md (Lines 570-600) - README principles

Dependencies:
* None (can be written independently)

## Implementation Phase 7: Validation

<!-- parallelizable: false -->

### Step 7.1: Install dependencies with uv sync

Run `uv sync` and confirm all dependencies resolve without errors.

Validation commands:
* `uv sync` - Install all dependencies including dev group

### Step 7.2: Run full project validation

Execute all validation commands:
* `uv run ruff check src/ tests/` - Lint all source and test files
* `uv run ruff format --check src/ tests/` - Verify formatting
* `uv run pytest` - Run all tests

### Step 7.3: Run the CLI with deterministic inputs

Execute the CLI with inputs that exercise deterministic paths (no LLM credentials required):
* `uv run pilot "Server is down — critical outage"` - Should produce ALERT output
* `uv run pilot "Slow response times observed"` - Should produce LOG output
* `uv run pilot -v "Server error"` - Should show verbose workflow events

### Step 7.4: Fix minor validation issues

Iterate on lint errors, format issues, and test failures. Apply fixes directly when corrections are straightforward and isolated.

### Step 7.5: Report blocking issues

When validation failures require changes beyond minor fixes:
* Document the issues and affected files.
* Provide the user with next steps.
* Recommend additional research and planning rather than inline fixes.
* Avoid large-scale refactoring within this phase.

## Dependencies

* Python 3.12+
* uv (package manager)
* PyPI packages: agent-framework, pydantic, pydantic-settings, structlog
* Dev packages: pytest, pytest-asyncio, ruff

## Success Criteria

* `uv sync` completes without errors
* `uv run ruff check src/ tests/` passes with no errors
* `uv run ruff format --check src/ tests/` passes
* `uv run pytest` passes all tests
* `uv run pilot "Server is down"` produces deterministic alert output
* `uv run pilot "Slow response"` produces deterministic log output
* README.md is readable and instructions work as documented
