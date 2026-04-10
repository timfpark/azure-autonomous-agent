<!-- markdownlint-disable-file -->
# Release Changes: Agent Framework Scaffolding

**Related Plan**: agent-framework-scaffolding-plan.instructions.md
**Implementation Date**: 2026-04-10

## Summary

Set up the Python project scaffolding for Microsoft Agent Framework v1.0 with a mixed deterministic+LLM triage workflow, CLI runner, and README.

## Changes

### Added

* pyproject.toml — Project metadata, dependencies (agent-framework, pydantic, pydantic-settings, structlog), build system (hatchling), ruff/pytest config
* .python-version — Python 3.12 pin for uv
* .gitignore — Python, venv, IDE, OS, testing, ruff entries (uv.lock NOT ignored per DD-05)
* .env.example — Azure OpenAI and OpenAI environment variable documentation
* src/pilot/__init__.py — Package initialization with `__version__ = "0.1.0"`
* src/pilot/__main__.py — `python -m pilot` support
* src/pilot/config.py — Pydantic BaseSettings with nested AzureOpenAISettings
* src/pilot/common/__init__.py — Common utilities package
* src/pilot/common/exceptions.py — Base exception hierarchy (PilotError, WorkflowError, ConfigurationError)
* src/pilot/workflows/__init__.py — Workflows package
* src/pilot/workflows/triage.py — Mixed deterministic+LLM triage workflow with ClassifyExecutor, handle_alert, handle_log, prepare_for_agent, finalize_response, create_analyzer_agent, create_triage_workflow with graceful agent fallback
* src/pilot/cli.py — CLI entry point with argparse and asyncio.run() pattern
* tests/__init__.py — Test package
* tests/conftest.py — Shared test fixtures
* tests/workflows/__init__.py — Workflow tests package
* tests/workflows/test_triage.py — 9 tests for deterministic executors: model construction, JSON parsing, keyword classification (high/low/unknown), case insensitivity, message preservation
* README.md — Full project README with prerequisites, quick start, project structure, usage, development, and architecture sections

### Modified

* pyproject.toml — Added `[tool.ruff.lint.per-file-ignores]` for S101 in test files

### Removed

## Additional or Deviating Changes

* DD-06: Used `from typing import Never` instead of `from typing_extensions import Never` per ruff UP035 (Python 3.12+ includes Never in stdlib)
* DD-07: Created minimal placeholder README.md during Phase 1 because hatchling requires the file referenced in `pyproject.toml` `readme` field to exist for `uv sync`; replaced with full README in Phase 6
* Phase 5 added `[tool.ruff.lint.per-file-ignores]` to pyproject.toml to suppress S101 (assert) in test files — standard pytest convention

## Release Summary

17 files created, 1 modified across 7 implementation phases.

**Files created (17):** pyproject.toml, .python-version, .gitignore, .env.example, README.md, src/pilot/__init__.py, src/pilot/__main__.py, src/pilot/config.py, src/pilot/common/__init__.py, src/pilot/common/exceptions.py, src/pilot/workflows/__init__.py, src/pilot/workflows/triage.py, src/pilot/cli.py, tests/__init__.py, tests/conftest.py, tests/workflows/__init__.py, tests/workflows/test_triage.py

**Files modified (1):** pyproject.toml (ruff per-file-ignores for tests)

**Dependencies:** agent-framework>=1.0.1, pydantic>=2.11, pydantic-settings>=2.9, structlog>=25.1 (runtime); pytest>=8.3, pytest-asyncio>=0.25, ruff>=0.11 (dev). 158 packages installed via uv sync.

**Key patterns established:** src layout with hatchling build, Agent Framework v1.0.1 workflow patterns (WorkflowBuilder, @handler, @executor, switch-case routing, AgentExecutor with graceful fallback), Pydantic models for typed data flow, argparse CLI with asyncio.run(), ruff lint/format config.

**Validation:** All 9 tests pass, ruff lint and format pass, CLI produces correct output for all three routes (high/low/unknown), verbose mode displays full workflow event stream.
