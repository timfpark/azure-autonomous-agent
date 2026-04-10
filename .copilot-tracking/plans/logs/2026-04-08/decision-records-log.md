<!-- markdownlint-disable-file -->
# Planning Log: Architecture Decision Records for Agent System

## Discrepancy Log

Gaps and differences identified between research findings and the implementation plan.

### Unaddressed Research Items

* DR-01: Testing strategies for non-deterministic agent behaviors
  * Source: .copilot-tracking/research/subagents/2026-04-08/agent-architecture-patterns-research.md (Lines 650-700)
  * Reason: Out of scope for decision records; this is an implementation concern, not an architecture decision
  * Impact: low

* DR-02: Durable execution framework comparison (Temporal, Inngest, Hatchet vs Durable Functions)
  * Source: .copilot-tracking/research/subagents/2026-04-08/agent-architecture-patterns-research.md (Lines 700-710)
  * Reason: Azure Durable Functions is the natural choice given the Agent Framework + Azure alignment; comparison is unnecessary unless team has existing investment in Temporal/Inngest
  * Impact: low

* DR-03: Cost optimization strategies for multi-agent systems (model routing, caching, prompt optimization)
  * Source: .copilot-tracking/research/subagents/2026-04-08/agent-architecture-patterns-research.md (Lines 710-715)
  * Reason: Implementation-level concern; architecture ADR establishes the deterministic-first pattern that inherently reduces LLM costs. Detailed cost optimization is a follow-on topic.
  * Impact: medium

* DR-04: Memory systems (short-term, long-term, episodic) integration with agent state management
  * Source: .copilot-tracking/research/subagents/2026-04-08/agent-architecture-patterns-research.md (Lines 715-720)
  * Reason: Agent Framework provides pluggable memory providers (In-Memory, Cosmos DB, Redis, Mem0). The architecture ADR documents state management at the Durable Functions level; detailed memory architecture is a follow-on decision.
  * Impact: medium

* DR-05: Agent Framework declarative YAML vs code-defined workflows
  * Source: .copilot-tracking/research/subagents/2026-04-08/microsoft-agent-framework-research.md (Lines 300-320)
  * Reason: Implementation decision, not architecture decision. Both approaches work within the four-layer architecture.
  * Impact: low

### Plan Deviations from Research

* DD-01: Agent Framework newness risk accepted without requiring LangGraph fallback plan
  * Research recommends: LangGraph as strong second choice with proven production track record
  * Plan implements: Agent Framework as sole recommendation with PoC validation as mitigation
  * Rationale: Creating a formal fallback plan adds complexity without clear benefit. The PoC confirmation step in ADR-0002 provides the decision gate. If PoC reveals showstoppers, a new ADR can supersede this one and select LangGraph.

* DD-02: ADR status set to "proposed" for ADR-0002 and ADR-0003 rather than "accepted"
  * Research recommends: no specific guidance on initial status
  * Plan implements: "proposed" status because the team has not yet reviewed or accepted these decisions
  * Rationale: Setting "accepted" would be premature; the team should review and accept. ADR-0001 (format convention) can be "accepted" because using MADR format is a low-risk convention.

* DD-03: Phase 3 marked parallelizable despite soft dependency on Phase 2
  * Research recommends: no specific guidance
  * Plan implements: Phase 3 (ADR-0003) marked `parallelizable: true` alongside Phase 2 (ADR-0002), though ADR-0003 cross-references ADR-0002 in its Context section
  * Rationale: ADR-0003's content derives entirely from research documents, not from ADR-0002's output. The cross-reference ("see ADR-0002") is a static link verified in Phase 4, Step 4.2. Parallel authoring is safe because neither ADR's content depends on the other's text.

## Implementation Paths Considered

### Selected: MADR 4.0.0 with three ADRs

* Approach: Create three sequential ADRs (meta, framework, architecture) using MADR 4.0.0 template with YAML frontmatter
* Rationale: MADR provides the structured options comparison needed for both framework selection and architecture decisions. Three ADRs maintains the "one decision per ADR" principle.
* Evidence: .copilot-tracking/research/subagents/2026-04-08/adr-conventions-research.md (Lines 100-200)

### IP-01: Nygard minimal template

* Approach: Use Michael Nygard's original minimal format (Context, Decision, Consequences) for all ADRs
* Trade-offs: simpler and faster to write, but lacks structured options comparison needed for framework evaluation
* Rejection rationale: Both ADRs require explicit alternatives analysis with pros/cons, which is not part of the Nygard template

### IP-02: Combined single ADR

* Approach: Create one ADR covering both framework selection and architecture in a single document
* Trade-offs: fewer files, but violates the one-decision-per-ADR principle and makes future superseding difficult
* Rejection rationale: Framework and architecture are distinct decisions. The architecture depends on the framework choice. Separating them enables independent evolution.

### IP-03: Skip meta-ADR, create only two ADRs

* Approach: Skip ADR-0001 and create only the framework and architecture ADRs
* Trade-offs: less overhead, but no documented convention for future ADR authors
* Rejection rationale: ADR best practice recommends the first ADR document the decision to use ADRs. This is low effort and establishes the convention.

## User Decisions

Decisions recorded from user input during implementation.

* ID-01: Python selected as implementation language
  * Rationale: User specified Python during implementation phase
  * Impact: Resolves open question #1 from research; WI-03 (language selection ADR) is no longer needed
  * Applied to: ADR-0002 (Context, Consequences, Confirmation, More Information), ADR-0003 (Context, More Information)

* ID-02: Agent evaluation integrated as cross-cutting concern
  * Rationale: User requested evaluation mechanisms be included in the architecture
  * Impact: Added evaluation as decision driver in both ADRs, evaluation pipeline in ADR-0003 Layer 4, "Evaluate continuously" as 7th design principle, evaluation metrics in Confirmation sections
  * Applied to: ADR-0002 (Decision Drivers, Confirmation, pros/cons), ADR-0003 (Decision Drivers, Consequences, Confirmation, design principles, Layer 4, Option 1 and Option 2 pros/cons)

Items identified during planning that fall outside current scope.

* WI-01: Architecture fitness function implementation — Define automated tests that validate the architecture remains aligned with ADR-0003 principles (medium priority)
  * Source: ADR-0003 Confirmation section
  * Dependency: PoC implementation

* WI-02: ADR for MCP server selection and inventory — Document which specific MCP servers the system will integrate with and their deployment model (medium priority)
  * Source: Open question #4 in research document
  * Dependency: Business domain requirements clarification

* WI-03: ADR for language selection (.NET vs Python) — Document the language choice based on team skills, SDK maturity, and ecosystem needs (high priority)
  * Source: Open question #1 in research document
  * Dependency: Team skills assessment

* WI-04: ADR for deployment model (self-hosted vs Foundry Agent Service) — Document whether to use Azure Functions directly or Foundry's managed agent hosting (medium priority)
  * Source: Open question #3 in research document
  * Dependency: ADR-0002 acceptance, Foundry Agent Service GA status

* WI-05: Agent memory and state management ADR — Document the approach for agent memory (conversation history, persistent state, vector retrieval) beyond Durable Functions checkpointing (low priority)
  * Source: DR-04 unaddressed research item
  * Dependency: ADR-0003 acceptance, PoC findings
