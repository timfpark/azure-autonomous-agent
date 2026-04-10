---
title: "Autonomous Agent"
description: "Autonomous agent system that receives business triggers and takes actions to resolve problems"
---

Autonomous agent system that receives business triggers and takes actions to resolve problems. Built on Microsoft Agent Framework v1.0 with a deterministic-first architecture: well-defined events are handled by code, while open-ended situations are routed to an LLM agent.

## Prerequisites

- Python 3.12 or later
- [uv](https://docs.astral.sh/uv/) package manager
- Azure OpenAI or OpenAI API credentials (optional, required only for the LLM agent path)

## Quick Start

```bash
uv sync
cp .env.example .env       # edit .env to add LLM credentials (optional)
uv run autonomous-agent "Server is down — critical outage"
```

Deterministic paths (high and low severity) work without any credentials. The LLM path requires Azure OpenAI or OpenAI credentials configured in `.env`.

## Project Structure

```text
src/autonomous_agent/
├── __init__.py              # Package metadata
├── __main__.py              # python -m autonomous_agent support
├── cli.py                   # Argparse CLI entry point
├── config.py                # Pydantic settings (env var loading)
├── common/
│   ├── __init__.py
│   └── exceptions.py        # Domain exception hierarchy
└── workflows/
    ├── __init__.py
    └── triage.py             # Triage workflow (classify → route → handle)
docs/decisions/               # Architecture Decision Records (MADR 4.0.0)
pyproject.toml                # Project metadata, dependencies, tool config
.env.example                  # Template for environment variables
```

## Usage

The `autonomous-agent` CLI accepts a message string and runs it through the triage workflow.

### High severity (deterministic)

```bash
uv run autonomous-agent "Server is down — critical outage"
```

Events containing keywords like "critical", "error", "down", "outage", or "crash" route to the alert handler.

### Low severity (deterministic)

```bash
uv run autonomous-agent "Slow response times observed"
```

Events containing keywords like "warning", "slow", "degraded", or "latency" route to the log handler.

### Unknown severity (LLM or fallback)

```bash
uv run autonomous-agent "Something unusual happened"
```

Events that don't match known patterns route to the LLM analyzer agent. When no LLM credentials are configured, the workflow produces a fallback notice indicating the event requires manual review.

### Verbose mode

```bash
uv run autonomous-agent -v "Server error"
```

The `-v` flag shows all workflow events, including intermediate executor outputs and routing decisions.

## Development

```bash
uv run ruff format src/          # Format code
uv run ruff check src/           # Lint
uv run ruff check --fix src/     # Lint with auto-fix
uv run pytest                    # Run tests
```

## Architecture

The system follows a deterministic-first principle: use code for well-defined tasks and reserve LLM agents for open-ended reasoning.

The triage workflow classifies incoming events by keyword matching and routes them through a switch-case graph:

```text
ClassifyExecutor
    ├── route="high"    → handle_alert (deterministic)
    ├── route="unknown" → prepare_for_agent → AnalyzerAgent → finalize_response
    └── default         → handle_log (deterministic)
```

The LLM agent is constructed lazily. If credentials are missing, deterministic paths continue to work while the unknown path returns a fallback notice.

For architectural context, see the decision records in `docs/decisions/`:

- [ADR-0002: Select agent orchestration framework](docs/decisions/0002-select-agent-orchestration-framework.md)
- [ADR-0003: Define event-driven architecture](docs/decisions/0003-define-event-driven-architecture.md)
