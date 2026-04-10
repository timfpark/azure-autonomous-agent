---
applyTo: '.copilot-tracking/changes/2026-04-10/agent-framework-scaffolding-changes.md'
---
<!-- markdownlint-disable-file -->
# Implementation Plan: Agent Framework Scaffolding

## Overview

Set up the Python project scaffolding for Microsoft Agent Framework v1.0 with a mixed deterministic+LLM triage workflow, CLI runner, and README.

## Objectives

### User Requirements

* Set up the project to use Microsoft Agent Framework per ADR-0002 — Source: user request referencing docs/decisions/0002-select-agent-orchestration-framework.md
* Enable running the agent framework from the command line for testing — Source: user request
* Create a README.md describing how to get started with the project — Source: user request
* Include both deterministic (plain functions) and non-deterministic (LLM) executors in the workflow — Source: user clarification

### Derived Objectives

* Use src layout (`src/pilot/`) with `uv` and `hatchling` build backend — Derived from: python.instructions.md conventions and .copilot-tracking/research/subagents/2026-04-10/python-project-scaffolding-research.md recommending src layout for packaged projects with `[project.scripts]`
* Configure ruff, pytest-asyncio, and Pydantic per project conventions — Derived from: python.instructions.md specifying ruff format, pytest, and Pydantic BaseModel requirements
* Use correct Agent Framework v1.0.1 API (`WorkflowContext`, `Agent`, `AgentExecutor`, `WorkflowBuilder(start_executor=)`) — Derived from: .copilot-tracking/research/subagents/2026-04-10/agent-framework-python-api-research.md and mixed-workflow-research.md confirming SDK API differs from instruction file
* Create `.env.example` documenting required environment variables for Azure OpenAI — Derived from: mixed-workflow-research.md documenting `OpenAIChatClient` environment variable resolution
* Update `.gitignore` for Python/uv project — Derived from: no existing .gitignore in greenfield repository

## Context Summary

### Project Files

* .github/instructions/agent-framework/agent-framework.instructions.md - Framework conventions (contains outdated API patterns — use real SDK API instead)
* .github/instructions/python/python.instructions.md - Python conventions (ruff, uv, async, Pydantic, 120-char lines)
* .github/copilot-instructions.md - Project-level conventions (deterministic-first, async-native, typed Pydantic models)
* docs/decisions/0002-select-agent-orchestration-framework.md - ADR selecting Agent Framework v1.0
* docs/decisions/0003-define-event-driven-architecture.md - ADR defining event-driven architecture (Azure Functions target deferred)

### References

* .copilot-tracking/research/2026-04-10/agent-framework-scaffolding-research.md - Primary research document with all findings
* .copilot-tracking/research/subagents/2026-04-10/agent-framework-python-api-research.md - SDK API surface, imports, minimal examples
* .copilot-tracking/research/subagents/2026-04-10/python-project-scaffolding-research.md - pyproject.toml, src layout, uv setup
* .copilot-tracking/research/subagents/2026-04-10/cli-runner-research.md - CLI patterns, README structure, DevUI
* .copilot-tracking/research/subagents/2026-04-10/mixed-workflow-research.md - Agent constructor, AgentExecutor, OpenAIChatClient, data flow patterns

### Standards References

* .github/instructions/python/python.instructions.md — Python 3.12+, ruff, async, Pydantic, uv, pytest-asyncio
* .github/instructions/agent-framework/agent-framework.instructions.md — Deterministic-first, executor single responsibility, typed models (use correct SDK API, not the outdated examples in this file)

## Implementation Checklist

### [x] Implementation Phase 1: Project Configuration

<!-- parallelizable: false -->

* [x] Step 1.1: Create `pyproject.toml` with project metadata, dependencies, build system, and tool config
  * Details: .copilot-tracking/details/2026-04-10/agent-framework-scaffolding-details.md (Lines 11-64)
* [x] Step 1.2: Create `.python-version` file pinning Python 3.12
  * Details: .copilot-tracking/details/2026-04-10/agent-framework-scaffolding-details.md (Lines 66-76)
* [x] Step 1.3: Create `.gitignore` for Python/uv project
  * Details: .copilot-tracking/details/2026-04-10/agent-framework-scaffolding-details.md (Lines 78-100)
* [x] Step 1.4: Create `.env.example` with Azure OpenAI and OpenAI environment variables
  * Details: .copilot-tracking/details/2026-04-10/agent-framework-scaffolding-details.md (Lines 102-125)

### [x] Implementation Phase 2: Source Package Structure

<!-- parallelizable: false -->

* [x] Step 2.1: Create `src/pilot/__init__.py` with package version
  * Details: .copilot-tracking/details/2026-04-10/agent-framework-scaffolding-details.md (Lines 129-142)
* [x] Step 2.2: Create `src/pilot/__main__.py` for `python -m pilot` support
  * Details: .copilot-tracking/details/2026-04-10/agent-framework-scaffolding-details.md (Lines 144-155)
* [x] Step 2.3: Create `src/pilot/config.py` with Pydantic BaseSettings
  * Details: .copilot-tracking/details/2026-04-10/agent-framework-scaffolding-details.md (Lines 157-201)
* [x] Step 2.4: Create `src/pilot/common/__init__.py` and `src/pilot/common/exceptions.py`
  * Details: .copilot-tracking/details/2026-04-10/agent-framework-scaffolding-details.md (Lines 203-230)

### [x] Implementation Phase 3: Triage Workflow

<!-- parallelizable: false -->

* [x] Step 3.1: Create `src/pilot/workflows/__init__.py`
  * Details: .copilot-tracking/details/2026-04-10/agent-framework-scaffolding-details.md (Lines 234-243)
* [x] Step 3.2: Create `src/pilot/workflows/triage.py` with Pydantic models, deterministic executors, LLM agent executor, and workflow assembly
  * Details: .copilot-tracking/details/2026-04-10/agent-framework-scaffolding-details.md (Lines 245-402)

### [x] Implementation Phase 4: CLI Entry Point

<!-- parallelizable: false -->

* [x] Step 4.1: Create `src/pilot/cli.py` with argparse and asyncio.run() pattern
  * Details: .copilot-tracking/details/2026-04-10/agent-framework-scaffolding-details.md (Lines 406-458)

### [x] Implementation Phase 5: Tests

<!-- parallelizable: true -->

* [x] Step 5.1: Create `tests/__init__.py`, `tests/conftest.py`, and `tests/workflows/__init__.py`
  * Details: .copilot-tracking/details/2026-04-10/agent-framework-scaffolding-details.md (Lines 462-494)
* [x] Step 5.2: Create `tests/workflows/test_triage.py` with deterministic executor tests
  * Details: .copilot-tracking/details/2026-04-10/agent-framework-scaffolding-details.md (Lines 496-562)

### [x] Implementation Phase 6: README

<!-- parallelizable: true -->

* [x] Step 6.1: Create `README.md` with prerequisites, quick start, project structure, usage, development, and architecture sections
  * Details: .copilot-tracking/details/2026-04-10/agent-framework-scaffolding-details.md (Lines 566-680)

### [x] Implementation Phase 7: Validation

<!-- parallelizable: false -->

* [x] Step 7.1: Install dependencies with `uv sync`
  * Run `uv sync` and confirm all dependencies resolve
* [x] Step 7.2: Run full project validation
  * Execute lint: `uv run ruff check src/ tests/`
  * Execute format check: `uv run ruff format --check src/ tests/`
  * Execute tests: `uv run pytest`
* [x] Step 7.3: Run the CLI with a deterministic input
  * Execute: `uv run pilot "Server is down — critical outage"`
  * Verify output contains alert response
  * Execute: `uv run pilot "Slow response times observed"`
  * Verify output contains log response
* [x] Step 7.4: Fix minor validation issues
  * No issues found — all checks passed
* [x] Step 7.5: Report blocking issues
  * No blocking issues

## Planning Log

See .copilot-tracking/plans/logs/2026-04-10/agent-framework-scaffolding-log.md for discrepancy tracking, implementation paths considered, and suggested follow-on work.

## Dependencies

* Python 3.12+
* uv (package manager)
* PyPI: `agent-framework>=1.0.1,<2`
* PyPI: `pydantic>=2.11,<3`
* PyPI: `pydantic-settings>=2.9,<3`
* PyPI: `structlog>=25.1,<26`
* Dev: `pytest>=8.3,<9`, `pytest-asyncio>=0.25,<1`, `ruff>=0.11,<1`
* Azure OpenAI or OpenAI API access (for LLM agent path only; deterministic paths work without)

## Success Criteria

* `uv sync` installs all dependencies without errors — Traces to: user requirement (run from CLI)
* `uv run ruff check src/ tests/` passes with no errors — Traces to: python.instructions.md (ruff format and lint)
* `uv run ruff format --check src/ tests/` passes — Traces to: python.instructions.md (Black-compatible formatting)
* `uv run pytest` passes all tests — Traces to: python.instructions.md (pytest with pytest-asyncio)
* `uv run pilot "Server is down"` produces alert output (deterministic path, no credentials needed) — Traces to: user requirement (run from CLI, deterministic executor)
* `uv run pilot "Something happened"` produces fallback notice without credentials, or routes to LLM agent when credentials are configured — Traces to: user requirement (mixed deterministic + LLM workflow), DD-04 (graceful degradation)
* README.md provides copy-pasteable setup instructions — Traces to: user requirement (README describing how to get started)
