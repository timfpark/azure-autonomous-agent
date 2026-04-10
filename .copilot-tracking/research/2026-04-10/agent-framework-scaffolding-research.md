<!-- markdownlint-disable-file -->
# Task Research: Agent Framework Scaffolding

Research the basic scaffolding needed to set up Microsoft Agent Framework v1.0 in the pilot project. The scaffolding should enable running an agent workflow from the command line for testing, and include a README.md describing how to get started.

## Task Implementation Requests

* Set up the Python project structure with `pyproject.toml` for Microsoft Agent Framework v1.0
* Create a mixed workflow with both deterministic executors (pure Python) and LLM-driven agent executors
* Implement switch-case routing from a deterministic classifier to either a deterministic handler or an LLM agent
* Create a CLI runner script to execute the workflow for local testing
* Create a README.md documenting project setup, installation, and how to run the agent

## Scope and Success Criteria

* Scope: Project scaffolding (pyproject.toml, source layout, CLI entry point, README) with a mixed deterministic+LLM workflow. Excludes Azure Functions deployment, MCP tools, and evaluation tooling.
* Assumptions:
  * Python 3.12+ as per project conventions
  * `uv` for dependency management as per python.instructions.md
  * Microsoft Agent Framework v1.0 from PyPI (`agent-framework`)
  * Async-native patterns throughout
  * Pydantic models for data validation
* Success Criteria:
  * Working `pyproject.toml` with pinned Agent Framework dependency
  * Source layout following project conventions (one module per bounded domain)
  * Mixed workflow with deterministic classifier, switch-case routing, deterministic handler, and LLM agent executor
  * CLI entry point that runs the workflow and displays output
  * README.md with setup instructions, prerequisites, and usage
  * All code follows project instruction files (agent-framework.instructions.md, python.instructions.md)

## Outline

1. Key Discoveries (SDK API corrections, mixed workflow patterns, project structure, CLI patterns)
2. Technical Scenario: Scaffolding approach with mixed workflow (selected)
3. Data flow: deterministic → agent → deterministic routing
4. Considered Alternatives
5. Proposed file tree with code examples
6. README structure

## Potential Next Research

* Update `.github/instructions/agent-framework/agent-framework.instructions.md` to match actual SDK API (the current file uses incorrect class names and method signatures)
* Research Azure Functions project structure integration timing (initial scaffolding vs later)
* Research DevUI entity discovery patterns for compatibility with the chosen project layout
* Investigate `agent-framework-core` vs `agent-framework` meta-package dependency tree
* Research checkpointing behavior with `AgentExecutor` in Azure Durable Functions
* Investigate `context_mode` options (`"full"`, `"last_agent"`, `"custom"`) for multi-agent chaining

## Research Executed

### File Analysis

* docs/decisions/0002-select-agent-orchestration-framework.md — ADR selecting Agent Framework v1.0; confirmation section defines proof-of-concept scope
* docs/decisions/0003-define-event-driven-architecture.md — ADR defining event-driven architecture; confirms Flex Consumption Azure Functions target
* .github/instructions/agent-framework/agent-framework.instructions.md — Framework coding conventions (contains API inaccuracies — see Key Discoveries)
* .github/instructions/python/python.instructions.md — Python coding conventions (ruff, uv, Pydantic, pytest-asyncio, src layout implied)
* .copilot-tracking/research/subagents/2026-04-08/microsoft-agent-framework-research.md — Prior deep-dive research on framework capabilities

### Code Search Results

* No existing Python source files in the repository — greenfield project
* Existing directories: `.github/`, `docs/`, `.copilot-tracking/`

### External Research

* PyPI `agent-framework` v1.0.1: `.copilot-tracking/research/subagents/2026-04-10/agent-framework-python-api-research.md`
  * Findings: Package confirmed at v1.0.1, Python 3.10+, MIT license. Sub-packages: `agent-framework-core`, `agent-framework-foundry`, `agent-framework-orchestrations`, `agent-framework-declarative`, `agent-framework-devui`
    * Source: [PyPI - agent-framework](https://pypi.org/project/agent-framework/)
* Agent Framework Python samples: `.copilot-tracking/research/subagents/2026-04-10/agent-framework-python-api-research.md`
  * Findings: `python/samples/01-get-started/05_first_workflow.py` provides minimal no-LLM workflow example. All samples use `asyncio.run(main())` pattern.
    * Source: [GitHub - microsoft/agent-framework](https://github.com/microsoft/agent-framework)
* Project scaffolding with uv: `.copilot-tracking/research/subagents/2026-04-10/python-project-scaffolding-research.md`
  * Findings: `uv init --package` generates src layout by default. `[dependency-groups]` (PEP 735) replaces legacy `[tool.uv.dev-dependencies]`.
    * Source: [uv documentation](https://docs.astral.sh/uv/)
* CLI runner patterns: `.copilot-tracking/research/subagents/2026-04-10/cli-runner-research.md`
  * Findings: argparse recommended (built-in, used by Agent Framework samples and DevUI). DevUI is separate preview package `agent-framework-devui`.
    * Source: [Agent Framework DevUI docs](https://learn.microsoft.com/en-us/agent-framework/)

* Mixed workflow patterns: `.copilot-tracking/research/subagents/2026-04-10/mixed-workflow-research.md`
  * Findings: `Agent(client=chat_client, instructions=..., name=...)` constructor (NOT `AIAgent(model=...)`). `AgentExecutor` wraps agents for workflow use. Data flows as `str → deterministic executor → AgentExecutorRequest → AgentExecutor → AgentExecutorResponse → deterministic post-processor`. Switch-case routing on typed Pydantic models. `OpenAIChatClient` supports Azure OpenAI with credential or API key auth.
    * Source: [GitHub samples](https://github.com/microsoft/agent-framework) — `step2_agents_in_a_workflow.py`, `switch_case_edge_group.py`, `custom_agent_executors.py`

### Project Conventions

* Standards referenced: agent-framework.instructions.md, python.instructions.md, copilot-instructions.md
* Instructions followed: Deterministic-first design, async patterns, Pydantic models, uv for dependencies, ruff for formatting, one module per bounded domain

---

## Key Discoveries

### 1. SDK API Differs from Project Instruction File

**Critical finding:** The project's `.github/instructions/agent-framework/agent-framework.instructions.md` contains API examples that do not match the actual Agent Framework v1.0.1 Python SDK. All scaffolding code must use the real API, and the instruction file should be updated separately.

| Instruction File (Incorrect) | Actual SDK (Correct) |
|---|---|
| `ExecutorContext` | `WorkflowContext` |
| `AIAgent` | `Agent` |
| `WorkflowBuilder()` then `.add_executor("name", inst)` | `WorkflowBuilder(start_executor=inst)` then `.add_edge(source, target)` |
| `.add_switch_edge("source", {"key": "target"})` | `.add_switch_case_edge_group(source, [Case(...), Default(...)])` |
| `MCPStdioTool` | Correct (confirmed) |

Evidence: `.copilot-tracking/research/subagents/2026-04-10/agent-framework-python-api-research.md` — verified against PyPI, GitHub source, and official docs

### 2. Pure Deterministic Workflows Require No LLM Configuration

Agent Framework workflows run without any model provider when all executors are deterministic Python code. Only `Agent` instances require a chat client. This is ideal for initial scaffolding — the first workflow can demonstrate the framework pattern without requiring Azure OpenAI credentials.

Evidence: `python/samples/01-get-started/05_first_workflow.py` — runs `UpperCase → ReverseText` with zero LLM config

### 3. Correct Agent Framework Python Import Structure

All core classes import from `agent_framework`:

```python
from agent_framework import (
    Executor,
    WorkflowBuilder,
    WorkflowContext,
    WorkflowRunResult,
    handler,
    executor,
    Case,
    Default,
)
```

Service connectors are in sub-modules:

```python
from agent_framework.openai import OpenAIChatClient       # included in core
from agent_framework.foundry import FoundryChatClient      # requires agent-framework-foundry
from agent_framework.orchestrations import SequentialBuilder  # requires agent-framework-orchestrations
```

### 4. Dual Workflow Execution Modes

```python
# Non-streaming: returns WorkflowRunResult
result = await workflow.run("input")
outputs = result.get_outputs()

# Streaming: yields WorkflowEvent objects
async for event in workflow.run("input", stream=True):
    if event.type == "output":
        print(event.data)
```

Event types: `executor_invoked`, `executor_completed`, `executor_failed`, `output`, `superstep_started`, `superstep_completed`, `request_info`, `agent_response`

### 5. WorkflowContext Generic Parameters

`WorkflowContext[T_Out, T_W_Out]` controls what an executor can emit:

* `WorkflowContext[str]` — can `send_message(str)` to downstream executors
* `WorkflowContext[str, int]` — can send `str` messages AND yield `int` workflow outputs
* `WorkflowContext[Never, str]` — can only yield `str` outputs (final executor pattern)

### 6. Project Layout: src Layout with uv

`uv init --package` generates a src layout by default. This is appropriate because the project uses `[project.scripts]` entry points and will deploy to Azure Functions.

### 7. CLI Pattern: argparse with asyncio.run()

All Agent Framework Python samples use `asyncio.run(main())`. argparse is built-in and used by the framework's own DevUI CLI. No extra dependencies needed.

### 8. DevUI as Optional Development Tool

`agent-framework-devui` (preview, separate package) provides a browser-based testing UI. Discovers workflows from directory structure. Can be added as a dev dependency for interactive testing alongside the CLI runner.

### 9. Agent Class Requires a Chat Client Instance (Not a Model String)

The `Agent` constructor takes `client=` (a `SupportsChatGetResponse` instance like `OpenAIChatClient`), NOT a model string. The project instruction file's `AIAgent(model="gpt-4o")` pattern does not exist in the Python SDK.

```python
# CORRECT v1.0 API
from agent_framework import Agent
from agent_framework.openai import OpenAIChatClient

client = OpenAIChatClient(model="gpt-4o")
agent = Agent(client=client, instructions="...", name="my_agent")
```

Constructor parameters: `client` (required), `instructions`, `name`, `tools`, `default_options`, `id`, `description`, `context_providers`, `middleware`.

Convenience shortcut: `client.as_agent(instructions="...", tools=[...])`.

Evidence: `.copilot-tracking/research/subagents/2026-04-10/mixed-workflow-research.md` — verified against `python/packages/core/agent_framework/_agents.py` lines 1678-1711

### 10. AgentExecutor Wraps Agents for Workflow Use

`AgentExecutor(agent)` wraps an `Agent` for use in a `WorkflowBuilder` graph. `WorkflowBuilder` auto-wraps agents when passed directly, but explicit `AgentExecutor` is needed for switch-case routing and custom configuration.

Input types accepted: `AgentExecutorRequest`, `AgentExecutorResponse`, `str`, `Message`, `list[Message]`

Output: `AgentExecutorResponse` with `.agent_response.text` for the LLM's text output and `.full_conversation` for message history.

Evidence: `python/packages/core/agent_framework/_workflows/_agent_executor.py` lines 86-190

### 11. Mixed Workflow Data Flow Pattern

The canonical pattern for deterministic → agent → deterministic flow:

```text
str (input)
  → deterministic executor (classifies, creates AgentExecutorRequest)
  → AgentExecutor (runs LLM, produces AgentExecutorResponse)
  → deterministic executor (receives AgentExecutorResponse, parses .agent_response.text)
  → switch-case routing or yield_output()
```

Key message types at each boundary:

| From | To | Message Type |
|---|---|---|
| Deterministic | AgentExecutor | `AgentExecutorRequest(messages=[Message(...)], should_respond=True)` |
| AgentExecutor | Deterministic | `AgentExecutorResponse` — access text via `.agent_response.text` |
| Deterministic | Deterministic | Any typed object (Pydantic model, dataclass, str) |

**Gotcha**: Sending an arbitrary Pydantic model to `AgentExecutor` fails — it only accepts the types listed above. A pre-processing executor must convert domain models to `AgentExecutorRequest`.

Evidence: `.copilot-tracking/research/subagents/2026-04-10/mixed-workflow-research.md` — analyzed `switch_case_edge_group.py` sample

### 12. Structured Agent Output via response_format

Use `default_options={"response_format": PydanticModel}` to get structured JSON from the LLM conforming to a schema:

```python
class AnalysisResult(BaseModel):
    summary: str
    suggested_action: str

agent = Agent(
    client=client,
    instructions="Analyze the ticket. Return JSON.",
    default_options={"response_format": AnalysisResult},
)
```

The downstream executor parses with `PydanticModel.model_validate_json(response.agent_response.text)`.

### 13. OpenAIChatClient Supports Both OpenAI and Azure OpenAI

```python
from agent_framework.openai import OpenAIChatClient

# Azure OpenAI with credential
client = OpenAIChatClient(
    model="my-deployment",
    azure_endpoint="https://my-resource.openai.azure.com",
    credential=AzureCliCredential(),
)

# Azure OpenAI with API key (env vars)
# AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY, AZURE_OPENAI_MODEL
client = OpenAIChatClient()

# OpenAI direct
client = OpenAIChatClient(model="gpt-4o", api_key="sk-...")
```

Routing priority: explicit `azure_endpoint`/`credential` → `OPENAI_API_KEY` → `AZURE_OPENAI_*` env vars.

Azure identity types supported: `AzureCliCredential` (dev), `DefaultAzureCredential`, `ManagedIdentityCredential` (production). Import from `azure.identity.aio`.

### 14. Workflow Shared State via ctx.set_state/get_state

Executors can share data without passing through message edges:

```python
ctx.set_state("correlation_id", "abc-123")
value = ctx.get_state("correlation_id")  # "abc-123"
```

State persists across the workflow run. Useful for correlation IDs, original input preservation, and metadata that shouldn't flow through typed message edges.

---

## Technical Scenarios

### Scenario: Basic Scaffolding with Mixed Deterministic + LLM Workflow

Set up the pilot project with a minimal but extensible structure that demonstrates the Agent Framework workflow pattern using both deterministic executors (pure Python) and LLM-driven agent executors in the same workflow graph.

**Requirements:**

* `pyproject.toml` with Agent Framework and dev tooling dependencies
* src layout (`src/pilot/`) following project conventions
* Mixed workflow: deterministic classifier → switch-case → deterministic handler OR LLM agent
* Deterministic workflow variant runs without Azure OpenAI credentials
* LLM workflow variant requires Azure OpenAI (or OpenAI) credentials
* CLI entry point runnable via `uv run pilot "input message"`
* README.md with setup and usage instructions

**Preferred Approach: Minimal Extensible Scaffolding with Mixed Workflow**

Start with the core project structure and a single triage workflow that classifies input deterministically, then routes to either a deterministic handler or an LLM agent via switch-case edges. This delivers the proof-of-concept pattern from ADR-0002 (deterministic classification → route to deterministic handler or LLM agent) while establishing the framework conventions.

The workflow has two operational modes:
1. **Deterministic-only** (no credentials needed): high/low severity routes to deterministic handlers
2. **Mixed with LLM** (Azure OpenAI required): unknown severity routes to an LLM agent for analysis

```text
autonomous-agent/
├── .github/                          # (existing)
├── .copilot-tracking/                # (existing)
├── docs/                             # (existing)
├── src/
│   └── pilot/
│       ├── __init__.py               # Package metadata
│       ├── __main__.py               # python -m pilot support
│       ├── cli.py                    # CLI entry point (console_scripts target)
│       ├── config.py                 # Pydantic BaseSettings
│       ├── workflows/
│       │   ├── __init__.py
│       │   └── triage.py             # Triage workflow (classify → route → handle/analyze)
│       └── common/
│           ├── __init__.py
│           └── exceptions.py         # Base exception hierarchy
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   └── workflows/
│       ├── __init__.py
│       └── test_triage.py
├── pyproject.toml
├── README.md
├── .python-version
├── .env.example
└── .gitignore
```

```mermaid
graph LR
    CLI[CLI Entry Point] --> WF[Triage Workflow]
    WF --> CL[ClassifyExecutor<br/>Deterministic]
    CL -->|high| HA[HandleAlertExecutor<br/>Deterministic]
    CL -->|low| HL[HandleLogExecutor<br/>Deterministic]
    CL -->|unknown| PREP[PrepareForAgentExecutor<br/>Deterministic]
    PREP --> AGENT[AnalyzerAgent<br/>LLM AgentExecutor]
    AGENT --> POST[FinalizeExecutor<br/>Deterministic]
    HA --> OUT[Workflow Output]
    HL --> OUT
    POST --> OUT
```

**Implementation Details:**

The triage workflow demonstrates key Agent Framework patterns:

1. **Executor with @handler decorator** — typed input/output via `WorkflowContext`
2. **Switch-case edge group** — deterministic routing based on classified result
3. **Pydantic models** — `TriggerEvent` and `ClassificationResult` for type safety
4. **AgentExecutor** — LLM agent wrapped for workflow use with `AgentExecutorRequest`/`AgentExecutorResponse`
5. **Structured agent output** — `default_options={"response_format": PydanticModel}` for typed LLM responses
6. **Streaming output** — CLI displays workflow events in real-time

pyproject.toml (key sections):

```toml
[project]
name = "pilot"
version = "0.1.0"
description = "Autonomous agent system using Microsoft Agent Framework"
requires-python = ">=3.12"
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

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
```

Triage workflow — deterministic classifier:

```python
from agent_framework import Executor, WorkflowContext, handler
from pydantic import BaseModel

class ClassificationResult(BaseModel):
    route: str
    confidence: float

class ClassifyExecutor(Executor):
    def __init__(self) -> None:
        super().__init__(id="classify")

    @handler
    async def classify(self, message: str, ctx: WorkflowContext[ClassificationResult]) -> None:
        lower = message.lower()
        if any(kw in lower for kw in ["critical", "error", "down", "outage"]):
            result = ClassificationResult(route="high", confidence=1.0)
        elif any(kw in lower for kw in ["warning", "slow", "degraded"]):
            result = ClassificationResult(route="low", confidence=0.8)
        else:
            result = ClassificationResult(route="unknown", confidence=0.5)
        await ctx.send_message(result)
```

Deterministic handler (high severity):

```python
from agent_framework import executor, WorkflowContext
from typing_extensions import Never

@executor(id="handle_alert")
async def handle_alert(
    classification: ClassificationResult,
    ctx: WorkflowContext[Never, str],
) -> None:
    await ctx.yield_output(
        f"ALERT: High-severity event classified with confidence {classification.confidence}. "
        f"Immediate action required."
    )
```

Pre-processor for LLM agent (converts typed model to AgentExecutorRequest):

```python
from agent_framework import AgentExecutorRequest, Message, executor, WorkflowContext

@executor(id="prepare_for_agent")
async def prepare_for_agent(
    classification: ClassificationResult,
    ctx: WorkflowContext[AgentExecutorRequest],
) -> None:
    prompt = (
        f"Analyze this event and suggest an appropriate action.\n"
        f"Classification: {classification.route}\n"
        f"Confidence: {classification.confidence}"
    )
    await ctx.send_message(
        AgentExecutorRequest(
            messages=[Message("user", contents=[prompt])],
            should_respond=True,
        )
    )
```

Post-processor for LLM agent output:

```python
from agent_framework import AgentExecutorResponse, executor, WorkflowContext
from typing_extensions import Never

class AnalysisResult(BaseModel):
    summary: str
    suggested_action: str

@executor(id="finalize_response")
async def finalize_response(
    response: AgentExecutorResponse,
    ctx: WorkflowContext[Never, str],
) -> None:
    parsed = AnalysisResult.model_validate_json(response.agent_response.text)
    await ctx.yield_output(
        f"Analysis: {parsed.summary}\nAction: {parsed.suggested_action}"
    )
```

LLM agent creation:

```python
from agent_framework import Agent, AgentExecutor
from agent_framework.openai import OpenAIChatClient

def create_analyzer_agent() -> AgentExecutor:
    client = OpenAIChatClient()  # auto-resolves from AZURE_OPENAI_* or OPENAI_* env vars
    agent = Agent(
        client=client,
        instructions=(
            "You are an operations analyst. Analyze events and suggest actions. "
            "Return JSON with 'summary' and 'suggested_action' fields."
        ),
        name="analyzer",
        default_options={"response_format": AnalysisResult},
    )
    return AgentExecutor(agent)
```

Switch-case routing (mixed workflow assembly):

```python
from agent_framework import WorkflowBuilder, Case, Default

def create_triage_workflow():
    classify = ClassifyExecutor()
    analyzer = create_analyzer_agent()

    return (
        WorkflowBuilder(start_executor=classify)
        .add_switch_case_edge_group(
            classify,
            [
                Case(condition=lambda r: r.route == "high", target=handle_alert),
                Case(condition=lambda r: r.route == "unknown", target=prepare_for_agent),
                Default(target=handle_log),
            ],
        )
        .add_edge(prepare_for_agent, analyzer)
        .add_edge(analyzer, finalize_response)
        .build()
    )
```

CLI entry point:

```python
import argparse
import asyncio

from pilot.workflows.triage import create_triage_workflow

async def run_workflow(message: str, *, verbose: bool = False) -> None:
    workflow = create_triage_workflow()
    async for event in workflow.run(message, stream=True):
        if verbose:
            print(f"[{event.type}] {event.executor_id}: {event.data}")
        elif event.type == "output":
            print(event.data)

def main() -> None:
    parser = argparse.ArgumentParser(description="Pilot autonomous agent system")
    parser.add_argument("message", help="Input message or trigger data")
    parser.add_argument("-v", "--verbose", action="store_true", help="Show all workflow events")
    args = parser.parse_args()
    asyncio.run(run_workflow(args.message, verbose=args.verbose))
```

#### Considered Alternatives

**Alternative A: Full domain module scaffolding**

Create all domain modules (`triggers/`, `classifiers/`, `handlers/`, `agents/`, `workflows/`, `common/`) with models.py and executors.py in each. Rejected because most modules would be empty stubs. Over-engineering the initial scaffolding violates the project principle of building what is needed now. Domain modules should be added as implementation progresses.

**Alternative B: Flat layout without src directory**

Use `pilot/` at the project root instead of `src/pilot/`. Rejected because the project uses `[project.scripts]` entry points and will deploy to Azure Functions — both scenarios benefit from the import isolation that src layout provides. `uv init --package` generates src layout by default.

**Alternative C: Click/Typer CLI framework**

Use click or typer for richer CLI features (command groups, auto-help). Rejected because argparse is sufficient for a testing CLI, adds no dependencies, and matches the Agent Framework's own samples and DevUI CLI pattern.

**Alternative D: Start with Azure Functions structure**

Include `function_app.py`, `host.json`, `local.settings.json` from the start. Rejected because the immediate goal is running workflows from the command line. Azure Functions hosting is a separate concern per ADR-0003 and should be scaffolded when that proof-of-concept begins.

**Alternative E: DevUI-only (no CLI)**

Use DevUI as the sole testing interface. Rejected because DevUI is a preview feature, requires a separate package, and a CLI runner provides faster iteration for development. DevUI can be added as an optional dev dependency later.

---

## README Structure

The README.md should follow these principles:

1. Get the reader running in under 5 commands
2. State prerequisites clearly before setup instructions
3. Every code block should be copy-pasteable
4. Reference ADRs for architectural context
5. Include development workflow (format, lint, test)
6. Project structure with brief descriptions

Sections:

1. Project title and one-line description
2. Prerequisites (Python 3.12+, uv)
3. Quick Start (clone, install, run)
4. Project Structure (file tree with annotations)
5. Usage (CLI examples with different inputs)
6. Development (format, lint, test commands)
7. Architecture (deterministic-first principle, ADR links)

---

## Implementation Checklist

Files to create:

1. `pyproject.toml` — project metadata, dependencies, tool config
2. `.python-version` — pin Python version for uv
3. `src/pilot/__init__.py` — package initialization
4. `src/pilot/__main__.py` — `python -m pilot` support
5. `src/pilot/cli.py` — CLI entry point with argparse
6. `src/pilot/config.py` — Pydantic BaseSettings
7. `src/pilot/workflows/__init__.py` — workflows package
8. `src/pilot/workflows/triage.py` — triage workflow with deterministic executors
9. `src/pilot/common/__init__.py` — common utilities package
10. `src/pilot/common/exceptions.py` — base exception hierarchy
11. `tests/__init__.py` — test package
12. `tests/conftest.py` — shared fixtures
13. `tests/workflows/__init__.py` — workflow tests package
14. `tests/workflows/test_triage.py` — triage workflow tests
15. `README.md` — project documentation
16. `.env.example` — example environment variables
17. `.gitignore` — updated for Python/uv project
