<!-- markdownlint-disable-file -->
# CLI Runner Research: Running Agent Framework Workflows from the Command Line

## Research Topics and Questions

1. `asyncio.run()` pattern for bridging sync CLI to async workflow execution
2. Agent Framework Python SDK workflow execution APIs (streaming and non-streaming)
3. CLI argument patterns for a testing CLI (argparse vs click vs typer)
4. README.md structure for a Python Agent Framework project
5. DevUI integration for browser-based local development and testing
6. Logging and output patterns (structlog, OpenTelemetry console exporter, workflow events)

---

## 1. asyncio.run() Pattern

### Standard Pattern from Agent Framework Samples

Every Python sample in the Agent Framework repository follows the same pattern:

```python
import asyncio

async def main() -> None:
    # Build workflow
    workflow = WorkflowBuilder(start_executor=...).add_edge(...).build()

    # Run workflow (streaming)
    async for event in workflow.run("input", stream=True):
        if event.type == "output":
            print(event.data)

if __name__ == "__main__":
    asyncio.run(main())
```

**Evidence:** Found in all Python workflow samples:
- `python/samples/03-workflows/control-flow/sequential_executors.py`
- `python/samples/03-workflows/control-flow/simple_loop.py`
- `python/samples/03-workflows/orchestrations/magentic.py`
- `python/samples/03-workflows/declarative/student_teacher/main.py`
- `python/samples/01-get-started/05_first_workflow.py`
- `python/samples/05-end-to-end/workflow_evaluation/run_evaluation.py`

### Key Details

- `asyncio.run()` creates a new event loop, runs the coroutine, and closes the loop
- Python 3.12+ supports `asyncio.run()` directly (no need for `loop.run_until_complete()`)
- The Agent Framework is async-native; all workflow execution must be awaited
- No special setup required to bridge sync to async: `asyncio.run()` handles this

### Proposed CLI Pattern

```python
import argparse
import asyncio
import sys

from pilot.workflows.triage import create_triage_workflow


async def run_workflow(message: str, *, verbose: bool = False) -> None:
    workflow = create_triage_workflow()

    async for event in workflow.run(message, stream=True):
        if verbose:
            print(f"[{event.type}] {event.executor_id}: {event.data}")
        elif event.type == "output":
            print(event.data)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run pilot agent workflows")
    parser.add_argument("message", help="Input message or trigger data")
    parser.add_argument("-v", "--verbose", action="store_true", help="Show all workflow events")
    args = parser.parse_args()

    asyncio.run(run_workflow(args.message, verbose=args.verbose))


if __name__ == "__main__":
    main()
```

---

## 2. Agent Framework Workflow Execution

### Non-Streaming Execution

Returns a `WorkflowRunResult` after the full workflow completes:

```python
events = await workflow.run("hello world")
print(f"Output: {events.get_outputs()}")
print(f"Final state: {events.get_final_state()}")
```

**Evidence:** `python/samples/01-get-started/05_first_workflow.py` and `python/samples/03-workflows/declarative/invoke_function_tool/main.py`.

`WorkflowRunResult` API:
- `get_outputs()` — returns a list of all outputs yielded by `ctx.yield_output()`
- `get_final_state()` — returns `WorkflowRunState.IDLE` on success

### Streaming Execution

Returns an async generator of `WorkflowEvent` objects:

```python
async for event in workflow.run("hello world", stream=True):
    if event.type == "output":
        print(event.data)
```

**Evidence:** All streaming samples consistently use `workflow.run(input, stream=True)`.

### WorkflowEvent Types (Python)

From the documentation and samples, events have a `.type` string attribute:

| Event Type | Description | Key Attribute |
|---|---|---|
| `started` | Workflow execution begins | — |
| `executor_invoked` | Executor starts processing | `executor_id` |
| `executor_completed` | Executor finishes processing | `executor_id`, `data` |
| `executor_failed` | Executor encounters an error | `executor_id`, `data` |
| `superstep_started` | Superstep begins | `iteration` |
| `superstep_completed` | Superstep completes | `iteration` |
| `output` | Workflow yields output (from `ctx.yield_output()`) | `data`, `executor_id` |
| `request_info` | External input requested (human-in-the-loop) | `request_id`, `data` |

### WorkflowEvent Attributes

```python
event.type          # str: event type identifier
event.executor_id   # str | None: which executor emitted this event
event.data          # Any: payload (output data, error details, etc.)
event.request_id    # str | None: for request_info events
```

### Workflow Construction (Python)

```python
from agent_framework import Executor, WorkflowBuilder, WorkflowContext, handler

class UpperCaseExecutor(Executor):
    @handler
    async def handle(self, text: str, ctx: WorkflowContext[str, str]) -> None:
        result = text.upper()
        await ctx.send_message(result)  # Forward to connected executors

class ReverseTextExecutor(Executor):
    @handler
    async def handle(self, text: str, ctx: WorkflowContext[str, str]) -> None:
        await ctx.yield_output(text[::-1])  # Produce workflow output

# Build the workflow
upper = UpperCaseExecutor(id="upper_case")
reverse = ReverseTextExecutor(id="reverse_text")

workflow = (
    WorkflowBuilder(start_executor=upper)
    .add_edge(upper, reverse)
    .build()
)
```

### WorkflowContext API

- `ctx.send_message(data, target_id=...)` — send a typed message to a downstream executor
- `ctx.yield_output(data)` — produce workflow-level output visible to the caller
- `ctx.request_info(data, response_type)` — pause and request external input
- `ctx.set_state(key, value)` / `ctx.get_state(key)` — shared state access

### Key Design Points

- Workflows use the Pregel (Bulk Synchronous Parallel) superstep execution model
- All triggered executors within a superstep run concurrently; synchronization barrier between supersteps
- Type safety: message types are validated between connected executors at build time
- Workflows validate graph connectivity, executor binding, and type compatibility at `.build()` time

---

## 3. CLI Argument Patterns

### argparse (Recommended)

The Agent Framework samples and DevUI CLI both use `argparse` from the standard library.

**DevUI CLI example** (from `agent_framework_devui/_cli.py`):

```python
def create_cli_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="devui",
        description="Launch Agent Framework DevUI - Debug interface with OpenAI compatible API",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  devui                             # Scan current directory
  devui ./agents                    # Scan specific directory
  devui --port 8000                 # Custom port
  devui --headless                  # API only, no UI
  devui --instrumentation           # Enable OpenTelemetry instrumentation
        """,
    )
    parser.add_argument("directory", nargs="?", default=".", help="Directory to scan for entities")
    parser.add_argument("--port", "-p", type=int, default=8080, help="Port to run server on")
    return parser
```

**A2A server example** (from `python/samples/04-hosting/a2a/a2a_server.py`):

```python
def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--agent-type", required=True, choices=["policy", "invoice", "logistics"])
    parser.add_argument("--port", type=int, default=5000)
    return parser.parse_args()
```

### Recommended Arguments for Pilot CLI Runner

| Argument | Type | Description |
|---|---|---|
| `message` | positional (str) | Input message or trigger data |
| `--verbose` / `-v` | flag | Show all workflow events (executor invoked, completed, superstep events) |
| `--workflow` / `-w` | optional (str) | Select which workflow to run (default: triage) |
| `--json` | flag | Output results as JSON |
| `--trace` | flag | Enable OpenTelemetry console tracing |
| `--env-file` | optional (str) | Path to .env file for configuration |

### Why argparse Over click/typer

- Built-in to Python, no extra dependency
- Agent Framework samples and DevUI CLI both use argparse
- Project convention is to minimize dependencies (`python.instructions.md`)
- argparse is sufficient for a testing CLI; click/typer add overhead for this use case

---

## 4. README.md Structure

### Proposed Structure for Pilot Project

Based on Python project conventions, Agent Framework documentation patterns, and the project's existing ADRs:

```markdown
# Pilot

Autonomous agent system that receives business triggers and takes actions to resolve problems.

## Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) (package manager)
- Azure OpenAI access (for LLM-driven agents)
- Azure CLI (`az login` for authentication)

## Quick Start

# Clone and install
git clone <repo-url>
cd autonomous-agent
uv sync

# Configure environment
cp .env.example .env
# Edit .env with your Azure OpenAI credentials

# Run the triage workflow
uv run python -m pilot.cli "Server CPU at 95% for 10 minutes"

## Project Structure

pilot/
├── cli.py                  # CLI entry point for local testing
├── workflows/              # Workflow definitions
│   └── triage/             # Triage workflow (deterministic classification + routing)
├── executors/              # Shared deterministic executors
├── agents/                 # LLM-driven agent configurations
├── models/                 # Pydantic data models
└── common/                 # Shared utilities

## Development

# Format
uv run ruff format

# Lint
uv run ruff check

# Test
uv run pytest

# Run with verbose output
uv run python -m pilot.cli -v "Server CPU at 95%"

# Run with DevUI (browser-based testing)
uv run devui ./pilot

## Architecture

This project uses Microsoft Agent Framework v1.0 for workflow orchestration:

- **Deterministic-first**: Standard code handles classification, validation, routing
- **LLM agents**: Reserved for open-ended reasoning tasks
- **MCP tools**: External system interactions

See [Architecture Decision Records](docs/decisions/) for design rationale.
```

### Key Principles for the README

1. **Concise and actionable** — get the reader running in under 5 commands
2. **Prerequisites first** — state requirements clearly before setup instructions
3. **Working examples** — every code block should be copy-pasteable
4. **Reference ADRs** — link to decision records for architectural context
5. **Development workflow** — include format, lint, test commands
6. **No verbose explanations** — let the code and structure speak for themselves

---

## 5. DevUI Integration

### Overview

DevUI is a browser-based sample application for interactive testing of agents and workflows. It is a **preview** feature, installed separately from the core SDK.

**Status:** Preview (not intended for production use)
**Package:** `agent-framework-devui` (PyPI), installed via `pip install agent-framework-devui --pre`

### Features

- Web interface for interactive agent/workflow testing
- Directory-based auto-discovery of agents and workflows
- In-memory programmatic registration of entities
- OpenAI-compatible API backend (`/v1/responses`)
- OpenTelemetry tracing integration
- Auto-reload for development

### Launch from CLI

```bash
# Install
pip install agent-framework-devui --pre

# Launch with directory discovery
devui ./agents --port 8080

# Or with specific options
devui [directory] [options]
  --port, -p      Port (default: 8080)
  --host          Host (default: 127.0.0.1)
  --headless      API only, no UI
  --no-open       Don't automatically open browser
  --tracing       Enable OpenTelemetry tracing
  --reload        Enable auto-reload
  --mode          developer|user (default: developer)
  --auth          Enable Bearer token authentication
```

### Launch Programmatically

```python
from agent_framework.devui import serve

# Register workflow directly
serve(entities=[workflow], port=8080, auto_open=True)

# Or with directory discovery
serve(entities_dir="./agents", auto_open=True)

# With instrumentation
serve(entities=[workflow], instrumentation_enabled=True, auto_open=True)
```

### Directory Structure for Discovery

DevUI discovers agents and workflows from Python packages that export `agent` or `workflow`:

```
entities/
├── my_workflow/
│   ├── __init__.py      # Must export: workflow = WorkflowBuilder(...)...build()
│   ├── workflow.py       # Workflow implementation
│   └── .env             # Optional: environment variables
├── my_agent/
│   ├── __init__.py      # Must export: agent = Agent(...)
│   ├── agent.py         # Agent implementation
│   └── .env             # Optional: API keys, config
└── .env                 # Optional: shared environment variables
```

### Integration with Pilot Project

The pilot project can support DevUI alongside the CLI runner. Options:

1. **CLI runner for quick testing**: `python -m pilot.cli "input message"`
2. **DevUI for interactive development**: `devui ./pilot` or `python -m pilot.devui`

The same workflow object can be used by both the CLI runner and DevUI.

### OpenAI SDK Interop

DevUI exposes an OpenAI-compatible API, allowing testing with the OpenAI Python SDK:

```python
from openai import OpenAI

client = OpenAI(base_url="http://localhost:8080/v1", api_key="not-needed")
response = client.responses.create(
    metadata={"entity_id": "triage_workflow"},
    input="Server CPU at 95%",
)
print(response.output[0].content[0].text)
```

---

## 6. Logging and Output

### Agent Framework Built-in Observability

The framework provides a comprehensive observability module at `agent_framework.observability`.

#### Quick Setup for Local Development

```python
from agent_framework.observability import configure_otel_providers

# Console output for local debugging
configure_otel_providers(enable_console_exporters=True, enable_sensitive_data=True)
```

Or via environment variables:

```bash
ENABLE_INSTRUMENTATION=true
ENABLE_CONSOLE_EXPORTERS=true
ENABLE_SENSITIVE_DATA=true  # development only
```

#### Two-Step Pattern (Recommended)

For the CLI runner, the recommended approach is:

```python
from agent_framework.observability import enable_instrumentation, configure_otel_providers

# Option A: Enable instrumentation only (no exporters needed for streaming events)
enable_instrumentation(enable_sensitive_data=True)

# Option B: Full OTEL setup with console output
configure_otel_providers(enable_console_exporters=True, enable_sensitive_data=True)
```

**When to use which:**
- `enable_instrumentation()` — activates Agent Framework telemetry code paths; requires separate exporter setup
- `configure_otel_providers()` — creates exporters AND enables instrumentation in one call

### Workflow Event Streaming as Output

For a CLI runner, the workflow event stream itself provides structured output:

```python
async for event in workflow.run(message, stream=True):
    match event.type:
        case "executor_invoked":
            if verbose:
                print(f"  → {event.executor_id} started")
        case "executor_completed":
            if verbose:
                print(f"  ✓ {event.executor_id} completed")
        case "executor_failed":
            print(f"  ✗ {event.executor_id} failed: {event.data}", file=sys.stderr)
        case "output":
            print(event.data)
```

### structlog for Structured Logging

The project instructions specify structured logging with correlation IDs. structlog integrates well with both Python's logging and OpenTelemetry:

```python
import structlog

structlog.configure(
    processors=[
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.dev.ConsoleRenderer(),  # dev: colored console
        # structlog.processors.JSONRenderer(),  # prod: JSON output
    ],
)

log = structlog.get_logger()
log.info("workflow.started", workflow="triage", input=message)
```

### OpenTelemetry Console Exporter for Traces

For local development, traces can be sent to the console:

```python
from agent_framework.observability import configure_otel_providers

# Set env var: ENABLE_CONSOLE_EXPORTERS=true
# Or programmatically:
configure_otel_providers(enable_console_exporters=True)
```

This outputs spans, logs, and metrics to the console. Useful for debugging but verbose — the `--trace` CLI flag should control this.

### OTLP Exporter for Aspire Dashboard / Jaeger

For richer local trace visualization, set:

```bash
OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317
```

Works with:
- **Aspire Dashboard** (Docker: `mcr.microsoft.com/dotnet/aspire-dashboard`)
- **Jaeger** (Docker: `jaegertracing/all-in-one`)

### Recommended CLI Runner Output Strategy

| Flag | Behavior |
|---|---|
| (default) | Print only workflow `output` events |
| `--verbose` / `-v` | Print all workflow events with type labels |
| `--trace` | Enable OpenTelemetry console exporters (spans, logs, metrics) |
| `--json` | Output events as JSON lines |

---

## 7. Proposed CLI Runner Implementation

### Complete Example

```python
"""CLI runner for pilot agent workflows."""

import argparse
import asyncio
import json
import sys

from pilot.workflows.triage import create_triage_workflow


async def run_workflow(
    message: str,
    *,
    verbose: bool = False,
    trace: bool = False,
    output_json: bool = False,
) -> None:
    """Execute a workflow and stream results to stdout."""
    if trace:
        from agent_framework.observability import configure_otel_providers

        configure_otel_providers(enable_console_exporters=True, enable_sensitive_data=True)

    workflow = create_triage_workflow()

    async for event in workflow.run(message, stream=True):
        if output_json:
            print(json.dumps({"type": event.type, "executor_id": event.executor_id, "data": str(event.data)}))
        elif verbose:
            print(f"[{event.type}] {event.executor_id or 'workflow'}: {event.data}")
        elif event.type == "output":
            print(event.data)
        elif event.type == "executor_failed":
            print(f"Error in {event.executor_id}: {event.data}", file=sys.stderr)


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        prog="pilot",
        description="Run pilot agent workflows for local testing",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
Examples:
  python -m pilot.cli "Server CPU at 95%%"
  python -m pilot.cli -v "Disk full on prod-db-01"
  python -m pilot.cli --trace "Memory leak detected"
  python -m pilot.cli --json "Build failed for service-api"
""",
    )
    parser.add_argument("message", help="Input message or trigger data")
    parser.add_argument("-v", "--verbose", action="store_true", help="Show all workflow events")
    parser.add_argument("--trace", action="store_true", help="Enable OpenTelemetry console tracing")
    parser.add_argument("--json", dest="output_json", action="store_true", help="Output events as JSON lines")
    args = parser.parse_args()

    asyncio.run(run_workflow(args.message, verbose=args.verbose, trace=args.trace, output_json=args.output_json))


if __name__ == "__main__":
    main()
```

### pyproject.toml Entry Point

```toml
[project.scripts]
pilot = "pilot.cli:main"
```

This allows running as:

```bash
uv run pilot "Server CPU at 95%"
# or
uv run python -m pilot.cli "Server CPU at 95%"
```

---

## 8. Proposed README.md Outline

1. **Project title and one-line description**
2. **Prerequisites** — Python 3.12+, uv, Azure OpenAI, Azure CLI
3. **Quick start** — clone, install, configure `.env`, run first workflow (4–5 commands)
4. **Project structure** — tree view of key directories and files
5. **Usage** — CLI runner examples with different flags
6. **Development** — format (`ruff format`), lint (`ruff check`), test (`pytest`)
7. **DevUI** — how to launch the browser-based testing UI
8. **Architecture** — brief overview with links to ADRs
9. **Configuration** — environment variables table

---

## References

### External Documentation

- Agent Framework Workflows overview: [https://learn.microsoft.com/en-us/agent-framework/workflows/overview](https://learn.microsoft.com/en-us/agent-framework/workflows/overview)
- Workflow Builder & Execution: [https://learn.microsoft.com/en-us/agent-framework/workflows/workflows](https://learn.microsoft.com/en-us/agent-framework/workflows/workflows)
- Workflow Events: [https://learn.microsoft.com/en-us/agent-framework/workflows/events](https://learn.microsoft.com/en-us/agent-framework/workflows/events)
- DevUI documentation: [https://learn.microsoft.com/en-us/agent-framework/devui/index](https://learn.microsoft.com/en-us/agent-framework/devui/index)
- Agent Framework GitHub: [https://github.com/microsoft/agent-framework](https://github.com/microsoft/agent-framework)
- Python workflow samples: [https://github.com/microsoft/agent-framework/tree/main/python/samples/03-workflows](https://github.com/microsoft/agent-framework/tree/main/python/samples/03-workflows)
- Observability samples: [https://github.com/microsoft/agent-framework/tree/main/python/samples/02-agents/observability](https://github.com/microsoft/agent-framework/tree/main/python/samples/02-agents/observability)

### Project Documentation

- ADR-0002: `docs/decisions/0002-select-agent-orchestration-framework.md`
- ADR-0003: `docs/decisions/0003-define-event-driven-architecture.md`
- Agent Framework instructions: `.github/instructions/agent-framework/agent-framework.instructions.md`
- Python instructions: `.github/instructions/python/python.instructions.md`
- Prior framework research: `.copilot-tracking/research/subagents/2026-04-08/microsoft-agent-framework-research.md`
- Workflow execution research: `.copilot-tracking/research/subagents/2026-04-09/workflow-execution-research.md`

---

## Follow-On Questions

1. Which workflow should the CLI runner default to? The triage workflow from the proof-of-concept seems like the natural choice; needs confirmation.
2. Should the CLI support multi-turn / human-in-the-loop responses from stdin? The Agent Framework supports `request_info` events that pause for external input — the CLI could read from stdin when these occur.
3. Should DevUI be a required or optional dependency? It is preview status and adds FastAPI + uvicorn as transitive dependencies. Recommend optional (`[dev]` extra).
4. Should the CLI runner also support declarative YAML workflows? The `WorkflowFactory` supports loading from YAML, which would allow testing arbitrary workflow definitions.

---

## Clarifying Questions

None — all research topics addressed through documentation, source code, and sample analysis.
