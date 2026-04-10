---
title: "RPI Validation: Phase 6 — README"
description: "Validation of Phase 6 implementation against the agent-framework-scaffolding plan"
ms.date: 2026-04-10
---

## Validation Summary

| Field | Value |
|---|---|
| Plan | agent-framework-scaffolding-plan.instructions.md |
| Phase | 6: README |
| Status | **Passed** |
| Steps validated | 1 |
| Findings | 0 critical, 0 major, 1 minor |

## Step 6.1: Create `README.md` with required sections

**Status**: Pass

### Plan Requirements

The plan requires a README with seven sections and five quality criteria:

1. Project title and one-line description
2. Prerequisites (Python 3.12+, uv, Azure OpenAI optional)
3. Quick Start (4 or fewer commands)
4. Project Structure (file tree with annotations)
5. Usage (CLI examples for high, low, unknown routes; verbose mode)
6. Development (format, lint, test commands)
7. Architecture (deterministic-first principle, ADR links, workflow diagram)

Quality criteria from the details:

- Get the reader running in under 5 commands
- State prerequisites before setup instructions
- Every code block is copy-pasteable
- Reference ADRs for architectural context
- Include development workflow

### Section-by-Section Verification

| Section | Status | Evidence |
|---|---|---|
| Title and description | Pass | [README.md](README.md#L1-L7): YAML frontmatter title "Pilot" + description paragraph |
| Prerequisites | Pass | [README.md](README.md#L9-L13): Python 3.12+, uv, Azure OpenAI (optional) |
| Quick Start | Pass | [README.md](README.md#L15-L23): 3 commands (`uv sync`, `cp .env.example .env`, `uv run pilot ...`) |
| Project Structure | Pass | [README.md](README.md#L27-L42): annotated file tree |
| Usage | Pass | [README.md](README.md#L44-L77): high, low, unknown severity, verbose mode |
| Development | Pass | [README.md](README.md#L79-L85): format, lint, lint-fix, test commands |
| Architecture | Pass | [README.md](README.md#L87-L103): deterministic-first, workflow graph, ADR links |

### Quality Criteria Verification

| Criterion | Status | Evidence |
|---|---|---|
| Running in under 5 commands | Pass | Quick Start has 3 commands |
| Prerequisites before setup | Pass | Prerequisites section precedes Quick Start |
| Copy-pasteable code blocks | Pass | All blocks use fenced code with `bash` language |
| ADR references | Pass | Links to ADR-0002 and ADR-0003 at [README.md](README.md#L101-L102) |
| Development workflow | Pass | Format, lint, test commands at [README.md](README.md#L79-L85) |

### Findings

#### Minor: Development commands omit `tests/` directory for ruff

The Development section at [README.md](README.md#L80-L83) shows:

```bash
uv run ruff format src/
uv run ruff check src/
```

The plan details (line 919) and Phase 7 validation commands specify `src/ tests/`:

```bash
uv run ruff format src/ tests/
uv run ruff check src/ tests/
```

Developers following the README commands will not lint or format test files. This could allow test code to drift from project style standards over time.

**Severity**: Minor
**Impact**: Test files might not be formatted or linted when developers follow README instructions. CI or Phase 7 validation catches this, but the README should be self-sufficient.
**Recommendation**: Add `tests/` to the ruff commands in the Development section.

### Cross-References

| Standard | Compliance |
|---|---|
| markdown.instructions.md: YAML frontmatter | Pass: `title` and `description` fields present |
| markdown.instructions.md: no H1 with frontmatter title | Pass: starts with H2 "Prerequisites" |
| Plan success criteria: copy-pasteable setup instructions | Pass |
| Plan success criteria: README.md provides setup instructions | Pass |
| Changes log: README.md listed under Added | Pass |
