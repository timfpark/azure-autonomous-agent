# Python Project Scaffolding Research

## Research topics

1. pyproject.toml structure for the pilot project
2. Source layout: src layout vs flat layout with uv
3. Initial directory structure proposal
4. uv setup commands for initialization
5. CLI entry point patterns for Agent Framework workflows
6. Environment configuration with Pydantic BaseSettings

## 1. pyproject.toml Structure

### Findings

The pilot project should use `uv init --package` to generate a src-layout project with a build system, then customize the pyproject.toml. Based on uv documentation and Agent Framework conventions, the recommended pyproject.toml is:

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
    "pyright>=1.1,<2",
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

[tool.pyright]
pythonVersion = "3.12"
typeCheckingMode = "basic"
```

### Key design decisions

- **Build system**: `hatchling` is the modern default recommended by PyPA. uv also supports `uv_build` as an alternative, but hatchling has broader ecosystem compatibility and is the pyproject.toml tutorial default. Either is acceptable; hatchling is more established.
- **Dependency groups (PEP 735)**: uv now uses `[dependency-groups]` (standardized in PEP 735) instead of the legacy `[tool.uv.dev-dependencies]`. The `--dev` flag maps to the `dev` group. This is the modern convention.
- **Version pinning**: Use compatible release bounds (`>=x.y,<next-major`) per the project conventions requiring pinned dependencies. The uv.lock file provides exact reproducible pins.
- **agent-framework**: PyPI package `agent-framework` v1.0.1 is the meta-package that includes `agent-framework-core` and all connectors. For lighter installs, `agent-framework-core` can be used instead. The meta-package is recommended for development mode per the Agent Framework documentation.
- **pydantic-settings**: Separate package from pydantic since v2. Required for `BaseSettings` support.
- **Ruff configuration**: 120-char line length matches the project Python conventions. Black-compatible formatting is ruff's default. The `select` list covers the rules most relevant to an async agent project.
- **pytest-asyncio `asyncio_mode = "auto"`**: Eliminates the need for `@pytest.mark.asyncio` on every test, aligning with the project convention of async-first patterns.

### Evidence

- Agent Framework PyPI page confirms package name is `agent-framework` with selective sub-packages available (`agent-framework-core`, `agent-framework-foundry`).
- Agent Framework PyPI page confirms Python 3.10+ support: "Supported Platforms: Python: 3.10+"
- uv documentation confirms `[dependency-groups]` is the current standard for dev dependencies, replacing `[tool.uv.dev-dependencies]`.
- Python instructions file: "Format with `ruff format` (Black-compatible defaults, 120 character line length)"
- Python instructions file: "Pin all dependencies in `pyproject.toml` with exact or compatible versions"
- Python instructions file: "Separate dev dependencies (`[project.optional-dependencies]` or `[tool.uv.dev-dependencies]`)" — updated to `[dependency-groups]` per current uv conventions.

## 2. Source Layout Decision

### Recommendation: src layout (`src/pilot/`)

### Rationale

**uv recommends src layout for packaged projects.** When using `uv init --package`, uv generates a src layout by default:

```
project/
├── pyproject.toml
└── src/
    └── package_name/
        └── __init__.py
```

The src layout is appropriate for the pilot project because:

1. **Package installation required**: The project defines `[project.scripts]` entry points (CLI runner) and uses `[build-system]`, which requires the project to be installed as a package. uv's documentation states: "You probably need a package if you want to: Add commands to the project, Use a src and test layout."

2. **Import isolation**: The src layout prevents accidental imports from the project root directory. Without it, `python -c "import pilot"` would work from the project root even without installation, masking import errors that would appear in deployment.

3. **Test isolation**: Tests in a separate `tests/` directory cannot accidentally import from the source tree without installation, ensuring tests validate the installed package.

4. **Modern convention**: PyPA packaging tutorial, uv documentation, and the Agent Framework's own package structure all use the src layout pattern. The Agent Framework repository uses `packages/<name>/<import_package>/` which is equivalent to a src-layout approach.

5. **Azure Functions deployment**: When deploying to Azure Functions, the src layout ensures clean packaging with `uv build --no-editable`.

### Counter-arguments for flat layout

- Simpler for scripts and small projects. uv documentation: "You probably do not need a package if you are: Writing scripts, Building a simple application, Using a flat layout."
- The pilot project is not a simple script; it is a structured application with bounded domain modules, CLI entry points, and Azure Functions deployment targets.

### Evidence

- uv creating projects documentation: "`--package` flag can be used to create a packaged application" with src layout as default.
- uv creating projects documentation: "A src layout is particularly valuable when developing libraries. It ensures that the library is isolated from any python invocations in the project root."
- Agent Framework CODING_STANDARD.md shows all packages use a structured layout with import packages separate from project roots.

## 3. Proposed Directory Structure

```
pilot/
├── .github/
│   ├── copilot-instructions.md
│   └── instructions/
│       ├── agent-framework/
│       │   └── agent-framework.instructions.md
│       └── python/
│           └── python.instructions.md
├── .copilot-tracking/
│   └── research/
├── docs/
│   ├── decisions/
│   │   └── *.md
│   └── design/
├── src/
│   └── pilot/
│       ├── __init__.py              # Package version, public API
│       ├── __main__.py              # python -m pilot support
│       ├── cli.py                   # CLI entry point (console_scripts target)
│       ├── config.py                # Pydantic BaseSettings configuration
│       ├── triggers/                # Trigger ingestion module
│       │   ├── __init__.py
│       │   └── models.py           # TriggerEvent, etc.
│       ├── classifiers/             # Event classification module
│       │   ├── __init__.py
│       │   ├── models.py           # ClassificationResult, etc.
│       │   └── executors.py        # Deterministic classifier executors
│       ├── handlers/                # Action handler module
│       │   ├── __init__.py
│       │   ├── models.py
│       │   └── executors.py        # Handler executors
│       ├── agents/                  # LLM agent definitions
│       │   ├── __init__.py
│       │   └── models.py
│       ├── workflows/               # Workflow graph definitions
│       │   ├── __init__.py
│       │   └── triage.py           # Example: triage workflow
│       └── common/                  # Shared utilities
│           ├── __init__.py
│           ├── exceptions.py        # Base exception hierarchy
│           └── observability.py     # Tracing, logging setup
├── tests/
│   ├── __init__.py
│   ├── conftest.py                  # Shared fixtures
│   ├── test_config.py
│   ├── classifiers/
│   │   └── test_executors.py
│   ├── handlers/
│   │   └── test_executors.py
│   └── workflows/
│       └── test_triage.py
├── pyproject.toml
├── README.md
├── .python-version                  # "3.12" — uv uses this for venv creation
├── .gitignore
└── .env.example                     # Example environment variables
```

### Design rationale

- **One module per bounded domain**: `triggers/`, `classifiers/`, `handlers/`, `agents/` — matches the project convention from python.instructions.md and copilot-instructions.md.
- **Shared utilities in `common/`**: Matches the convention "Place shared utilities in a `common/` or `shared/` package."
- **`models.py` per domain**: Each module has its own models.py for Pydantic models, following "Define models in a dedicated `models.py` or `models/` package per domain module."
- **`executors.py` per domain**: Workflow executors grouped by domain, keeping executor implementations close to their domain models.
- **`workflows/` directory**: Separate from executors. Workflows compose executors from multiple domains into graph-based flows.
- **`config.py` at package root**: Single configuration module using Pydantic BaseSettings, loaded from environment variables.
- **`cli.py` and `__main__.py`**: dual CLI entry points (see topic 5).
- **`tests/` mirrors `src/pilot/`**: Test structure mirrors source structure per the convention "Name test files `test_<module>.py` alongside or mirroring the source structure."
- **Minimal `__init__.py`**: Re-export public API only, per convention.

## 4. uv Setup Commands

### Initialization sequence

```bash
# Option A: Initialize from scratch with uv (recommended)
cd /path/to/project-root
uv init --package --python ">=3.12" pilot
cd pilot

# Option B: Initialize in an existing directory
cd /path/to/autonomous-agent
uv init --package --python ">=3.12" --name pilot

# Add production dependencies
uv add "agent-framework>=1.0.1,<2"
uv add "pydantic>=2.11,<3"
uv add "pydantic-settings>=2.9,<3"
uv add "structlog>=25.1,<26"

# Add dev dependencies (creates [dependency-groups] dev group)
uv add --dev "pytest>=8.3,<9"
uv add --dev "pytest-asyncio>=0.25,<1"
uv add --dev "ruff>=0.11,<1"
uv add --dev "pyright>=1.1,<2"

# Sync the environment (creates .venv and installs everything)
uv sync

# Verify installation
uv run pilot --help
uv run pytest
uv run ruff check src/
```

### Notes

- `uv init --package` creates the src layout with a build system and `[project.scripts]` entry. Without `--package`, uv creates a flat layout without a build system.
- `uv add` automatically updates `pyproject.toml` and resolves the lockfile (`uv.lock`).
- `uv add --dev` adds to `[dependency-groups] dev` (PEP 735 standard). The legacy `tool.uv.dev-dependencies` is only used when that field already exists.
- `uv sync` creates the virtual environment in `.venv/` and installs the project in editable mode by default.
- For the existing `autonomous-agent` repository, Option B is appropriate since the repo already has structure. The pyproject.toml and src/ directory would be added to the existing root.
- `--build-backend hatchling` can be specified to use hatchling instead of `uv_build` (uv's default since v0.11.6). Either works; hatchling has broader ecosystem compatibility.
- The `uv.lock` file should be committed to source control for reproducible installs.

### What uv generates

After `uv init --package`, uv creates:
- `pyproject.toml` with `[build-system]`, `[project.scripts]`, metadata
- `src/<package>/__init__.py` with a `main()` function
- `.python-version` with the Python version
- `README.md`
- `.gitignore`

## 5. CLI Entry Point Patterns

### Analysis

| Pattern | Mechanism | Use case |
|---------|-----------|----------|
| `python -m pilot` | `__main__.py` in package | Development, debugging, direct invocation |
| `pilot` CLI command | `[project.scripts]` in pyproject.toml | Installed usage, uv run, deployment |
| Standalone `run.py` | Script at project root | Quick prototyping, not recommended for structured projects |

### Recommendation: both `__main__.py` and console_scripts

Use **both** `__main__.py` and the `[project.scripts]` entry point. They should share a common implementation in `cli.py`.

```python
# src/pilot/cli.py
import asyncio
import sys

def main() -> None:
    """CLI entry point for the pilot agent system."""
    asyncio.run(_async_main())

async def _async_main() -> None:
    """Async entry point."""
    # Parse args, load config, build workflow, run
    ...


# src/pilot/__main__.py
from pilot.cli import main

if __name__ == "__main__":
    main()
```

```toml
# pyproject.toml
[project.scripts]
pilot = "pilot.cli:main"
```

### Rationale

- **`[project.scripts]` entry point** is the primary mechanism. `uv run pilot` and the installed `pilot` command both use this. This is the standard Python packaging approach and what uv generates by default for packaged applications.
- **`__main__.py`** enables `python -m pilot` and `uv run python -m pilot`, which is useful for debugging (attaching debuggers that need a module path) and as a fallback when the package is not fully installed.
- **Shared `cli.py`**: Both entry points call the same function, avoiding duplication.
- **Standalone `run.py` is not recommended**: For a packaged project with uv, it adds no value over the console_scripts entry point and creates confusion about how to run the application.

### For Agent Framework workflow testing

During development, the CLI entry point can accept arguments to run specific workflows:

```bash
uv run pilot run-workflow triage --input '{"source": "queue", "event_type": "alert"}'
uv run pilot list-workflows
```

Or for quick testing, direct script execution:

```bash
uv run python -c "
import asyncio
from pilot.workflows.triage import create_triage_workflow
asyncio.run(create_triage_workflow().run('test input'))
"
```

### Evidence

- uv packaged application documentation generates `[project.scripts]` by default.
- Agent Framework samples use `if __name__ == "__main__": asyncio.run(main())` pattern universally.
- Agent Framework sample_validation uses `__main__.py` for CLI: "CLI entry point" in `scripts/sample_validation/__main__.py`.

## 6. Environment Configuration

### Pydantic BaseSettings setup

```python
# src/pilot/config.py
from pydantic import Field
from pydantic_settings import BaseSettings


class AzureOpenAISettings(BaseSettings):
    """Azure OpenAI service configuration."""

    model_config = {"env_prefix": "AZURE_OPENAI_"}

    api_key: str = Field(description="Azure OpenAI API key")
    endpoint: str = Field(description="Azure OpenAI endpoint URL")
    model: str = Field(default="gpt-4o", description="Model deployment name")
    api_version: str = Field(default="2025-01-01-preview", description="API version")


class ObservabilitySettings(BaseSettings):
    """Observability and telemetry configuration."""

    model_config = {"env_prefix": "PILOT_"}

    log_level: str = Field(default="INFO", description="Log level")
    enable_telemetry: bool = Field(default=True, description="Enable OpenTelemetry")
    application_insights_connection_string: str | None = Field(
        default=None,
        description="Application Insights connection string",
    )


class PilotSettings(BaseSettings):
    """Root configuration for the pilot agent system."""

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

    azure_openai: AzureOpenAISettings = Field(default_factory=AzureOpenAISettings)
    observability: ObservabilitySettings = Field(default_factory=ObservabilitySettings)
```

### Required environment variables

Based on Agent Framework documentation and project ADRs:

```bash
# .env.example

# Azure OpenAI (required for LLM agents)
AZURE_OPENAI_API_KEY=
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_MODEL=gpt-4o
AZURE_OPENAI_API_VERSION=2025-01-01-preview

# Alternative: OpenAI direct (for local development)
# OPENAI_API_KEY=sk-...
# OPENAI_MODEL=gpt-4o

# Alternative: Azure AI Foundry (for Foundry-hosted models)
# FOUNDRY_PROJECT_ENDPOINT=https://your-project.services.ai.azure.com/api/projects/your-project
# FOUNDRY_MODEL=gpt-4o

# Observability
PILOT_LOG_LEVEL=INFO
PILOT_ENABLE_TELEMETRY=true
APPLICATIONINSIGHTS_CONNECTION_STRING=

# Azure Functions (when deployed)
# AzureWebJobsStorage=
# DURABLE_TASK_SCHEDULER_CONNECTION_STRING=
```

### Design rationale

- **Nested settings with `env_prefix`**: Each service gets its own settings class with a distinct prefix, preventing environment variable name collisions. The Agent Framework PyPI documentation confirms these variable names: `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_MODEL`.
- **`.env` file support**: `model_config = {"env_file": ".env"}` loads from a `.env` file at the project root, matching the Agent Framework convention: "Set as environment variables, or create a .env file at your project root."
- **Optional fields with defaults**: Non-critical settings have sensible defaults. Only API keys and endpoints are required.
- **Separate `.env.example`**: Committed to source control as documentation. The actual `.env` is gitignored.

### Agent Framework client initialization pattern

```python
from agent_framework.openai import OpenAIChatClient
from pilot.config import PilotSettings

settings = PilotSettings()

# Using settings to initialize the Agent Framework client
client = OpenAIChatClient(
    api_key=settings.azure_openai.api_key,
    azure_endpoint=settings.azure_openai.endpoint,
    model=settings.azure_openai.model,
    api_version=settings.azure_openai.api_version,
)
```

Alternatively, the Agent Framework's `OpenAIChatClient()` can auto-resolve from environment variables (it checks `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY` etc.), so explicit configuration is only needed for customization or testing.

## Follow-On Questions

1. **Azure Functions integration**: Should the scaffolding include an Azure Functions project structure (`function_app.py`, `host.json`, `local.settings.json`) from the start, or should that be added later as a separate scaffolding step?
2. **Build backend choice**: `hatchling` vs `uv_build` — hatchling is more established but uv_build is the new default from `uv init`. The project should decide which to standardize on. Both work identically for pure Python projects.

## Clarifying Questions

1. **Existing repo integration**: The `autonomous-agent` repository already has `.github/`, `docs/`, and `.copilot-tracking/` directories. Should the `src/pilot/` directory be added alongside these existing directories, or should the project be restructured?
2. **Package name**: Is `pilot` the final package name, or is `autonomous-agent` / `pilot-agent` preferred? The import name (`import pilot`) and distribution name (PyPI name) should be confirmed before scaffolding.
3. **Azure Functions timing**: Should the initial scaffolding include Azure Functions structure, or start with a standalone CLI-driven project and add Azure Functions hosting later?
