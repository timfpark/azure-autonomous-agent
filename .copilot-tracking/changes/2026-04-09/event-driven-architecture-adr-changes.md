<!-- markdownlint-disable-file -->
# Release Changes: Event-Driven Architecture Decision Record (ADR-0003)

**Related Plan**: event-driven-architecture-adr-plan.instructions.md
**Implementation Date**: 2026-04-09

## Summary

Create ADR-0003 documenting the event-driven architecture for the autonomous agent system, covering trigger ingestion, workflow execution, observability, and agent evaluation. Update ADR-0002 to resolve open questions addressed by this architecture decision and add bidirectional cross-references.

## Changes

### Added

* docs/decisions/0003-define-event-driven-architecture.md - ADR-0003 documenting event-driven architecture with four considered options (Azure-native, simplified, container-hosted, minimal), selecting Azure-native event-driven architecture (Event Grid + Service Bus + Flex Consumption + DTS + OTel/AppInsights + Azure AI Evaluation + DeepEval)

### Modified

* docs/decisions/0002-select-agent-orchestration-framework.md - Moved 3 open questions (Azure infrastructure, deployment model, evaluation tooling) to resolved questions with ADR-0003 references; added cross-reference to ADR-0003 in More Information

### Removed

## Additional or Deviating Changes

## Release Summary

Two files affected: 1 created, 1 modified, 0 removed.

Created files:
* docs/decisions/0003-define-event-driven-architecture.md (163 lines): ADR-0003 documenting the event-driven architecture decision with MADR 4.0.0 format, four considered options, evidence-based pros/cons, and comprehensive More Information section

Modified files:
* docs/decisions/0002-select-agent-orchestration-framework.md: Added cross-reference to ADR-0003; moved 3 open questions to resolved questions with ADR-0003 resolution text (4 resolved, 2 open remaining)

No dependency or infrastructure changes. No deployment notes.
