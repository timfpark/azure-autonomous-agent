<!-- markdownlint-disable-file -->
# Release Changes: Architecture Decision Records for Agent System

**Related Plan**: decision-records-plan.instructions.md
**Implementation Date**: 2026-04-08

## Summary

Create three architecture decision records documenting MADR format adoption, Microsoft Agent Framework v1.0 selection (with Python as implementation language), and deterministic-first autonomous agent architecture (with agent evaluation mechanisms).

## Changes

### Added

* docs/decisions/0001-record-architecture-decisions.md — meta-ADR establishing MADR 4.0.0 as the decision record format, status: accepted
* docs/decisions/0002-select-agent-orchestration-framework.md — framework selection ADR choosing Microsoft Agent Framework v1.0, with Python as implementation language, agent evaluation as decision driver, status: proposed
* docs/decisions/0003-deterministic-first-agent-architecture.md — architecture ADR adopting deterministic-first four-layer architecture with evaluation pipeline as cross-cutting concern, status: proposed

### Modified

### Removed

## Additional or Deviating Changes

* Python language choice integrated into ADR-0002 and ADR-0003 (Context, Consequences, More Information sections)
  * User specified Python as implementation language during implementation, resolving the open question from the planning phase
* Agent evaluation mechanisms integrated across both ADRs
  * User requested evaluation capabilities be included in the architecture
  * ADR-0002 adds evaluation as a decision driver and notes Foundry evaluation capabilities (preview) in Agent Framework pros/cons
  * ADR-0003 adds evaluation pipeline as a cross-cutting concern in Layer 4, "Evaluate continuously" as the 7th design principle, and evaluation metrics in the Confirmation section (output quality scores, classification accuracy, cost per resolution, LLM routing ratio)
* WI-03 (language selection ADR) from planning log is now resolved; Python is documented directly in ADR-0002 and ADR-0003

## Release Summary

Three architecture decision records created in docs/decisions/ following MADR 4.0.0 format:

Files created: 3 (all new)
* docs/decisions/0001-record-architecture-decisions.md (4.2 KB) — establishes MADR format convention
* docs/decisions/0002-select-agent-orchestration-framework.md (10.8 KB) — selects Microsoft Agent Framework v1.0 with 4 alternatives evaluated
* docs/decisions/0003-deterministic-first-agent-architecture.md (12.5 KB) — adopts deterministic-first four-layer architecture with 3 alternatives evaluated

Files modified: 0
Files removed: 0

All files validated: no em dashes, no bolded-prefix list items, no H1 headings, proper YAML frontmatter, correct cross-references between ADRs, Python and evaluation integrated per user request.
