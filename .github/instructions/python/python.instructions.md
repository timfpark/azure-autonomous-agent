---
description: "Python coding conventions and standards for the autonomous-agent project"
applyTo: "**/*.py"
---

# Python Instructions

These conventions apply to all Python source files in the autonomous-agent project. The project targets Python 3.12+ and uses async patterns throughout.

## Code Style

- Format with `ruff format` (Black-compatible defaults, 120 character line length)
- Lint with `ruff check` using the project configuration
- Sort imports with `ruff check --select I` (isort-compatible)
- Use trailing commas in multi-line collections, function signatures, and call sites

## Type Annotations

- Annotate all function signatures (parameters and return types)
- Use built-in generics (`list[str]`, `dict[str, Any]`) over `typing` module equivalents
- Use `X | None` union syntax over `Optional[X]`
- Use `from __future__ import annotations` when forward references are needed
- Apply `typing.TypeAlias` for complex type expressions

```python
def process_trigger(event: QueueMessage, context: FunctionContext) -> TriggerResult:
    ...

type AgentResponse = dict[str, str | list[str]]
```

## Async Patterns

- Use `async def` for all I/O-bound operations (the Agent Framework is async-native)
- Prefer `asyncio.gather()` for concurrent independent operations
- Use `async for` when consuming streaming responses from agents or workflows
- Never mix sync and async I/O in the same call chain; propagate async upward

```python
async def handle_event(event: TriggerEvent) -> ActionResult:
    classification = classify_event(event)  # deterministic, sync is fine
    result = await execute_workflow(classification)  # framework call, must be async
    return result
```

## Data Models

- Use Pydantic `BaseModel` for all structured data: API payloads, inter-executor messages, configuration
- Define models in a dedicated `models.py` or `models/` package per domain module
- Use `model_validator` for cross-field validation and `field_validator` for single-field rules
- Prefer `model_dump()` over manual dict construction

```python
from pydantic import BaseModel, Field

class TriggerEvent(BaseModel):
    source: str
    event_type: str
    payload: dict[str, Any]
    correlation_id: str = Field(default_factory=lambda: str(uuid4()))
```

## Error Handling

- Define domain-specific exception hierarchies rooted in a project base exception
- Use structured logging with correlation IDs for traceability
- Let framework-level errors (Agent Framework, Azure Functions) propagate unless recovery logic exists
- Validate inputs at system boundaries (API entry points, queue handlers, MCP tool inputs)

## Testing

- Use `pytest` with `pytest-asyncio` for async test support
- Name test files `test_<module>.py` alongside or mirroring the source structure
- Use fixtures for shared setup; prefer factory fixtures over complex parametrize chains
- Mock external services (Azure, LLM providers) at the client boundary, not deep in implementation

```python
@pytest.mark.asyncio
async def test_deterministic_classifier():
    event = TriggerEvent(source="queue", event_type="alert", payload={"severity": "high"})
    result = classify_event(event)
    assert result.route == "deterministic_handler"
```

## Project Structure Conventions

- One module per bounded domain (triggers, classifiers, handlers, agents)
- Keep `__init__.py` files minimal: re-export public API only
- Place shared utilities in a `common/` or `shared/` package
- Configuration lives in environment variables loaded through Pydantic `BaseSettings`

## Dependencies

- Pin all dependencies in `pyproject.toml` with exact or compatible versions
- Use `uv` or `pip-compile` for reproducible lock files
- Separate dev dependencies (`[project.optional-dependencies]` or `[tool.uv.dev-dependencies]`)
