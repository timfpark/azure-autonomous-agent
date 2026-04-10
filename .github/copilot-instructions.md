---
description: "Project-level GitHub Copilot instructions for the autonomous agent system"
applyTo: "**"
---

# Autonomous Agent

Autonomous Agent is an autonomous agent system that receives business triggers and takes actions to resolve problems. The system uses deterministic code wherever possible, falling back to LLM-driven reasoning and MCP tools when deterministic approaches are insufficient.

## Tech Stack

- Language: Python (3.12+)
- Framework: Microsoft Agent Framework v1.0 (PyPI: `agent-framework`)
- Infrastructure: Azure Functions, Azure Durable Functions
- Observability: OpenTelemetry, Azure Monitor, Application Insights
- Model providers: Azure OpenAI (primary), with multi-provider support via service connectors

## Architecture Principles

- Deterministic-first: if you can write a function to handle the task, do that instead of using an AI agent
- Workflows for well-defined steps with explicit control; Agents for open-ended or conversational tasks
- MCP tools for external system interactions, supporting both deterministic and LLM-selected invocation
- Trigger-based activation via webhooks, message queues, timers, and event grids
- Production-grade observability, checkpointing, state persistence, and error recovery

## Repository Structure

```text
docs/
  decisions/          # Architecture Decision Records (MADR 4.0.0)
  design/             # Design documents
.github/
  instructions/       # Copilot instruction files (auto-applied by glob)
  agents/             # Custom Copilot agent definitions
  prompts/            # Copilot prompt files
  skills/             # Copilot skill packages
.copilot-tracking/    # Working artifacts (research, plans, changes, reviews)
```

## Decision Records

Architecture decisions follow MADR 4.0.0 format in `docs/decisions/`. Reference existing ADRs before proposing conflicting approaches:

- [ADR-0001](docs/decisions/0001-record-architecture-decisions.md): Record architecture decisions using MADR 4.0.0
- [ADR-0002](docs/decisions/0002-select-agent-orchestration-framework.md): Select Microsoft Agent Framework v1.0 as the orchestration layer

## Conventions

- Follow existing patterns in the codebase before introducing new ones
- Keep deterministic logic in Workflow Executors; reserve Agents for tasks requiring LLM reasoning
- Use typed Pydantic models for data validation and message passing between executors
- Prefer async/await patterns throughout (the framework is async-native)
- Pin dependency versions to manage Agent Framework's early adoption risk
