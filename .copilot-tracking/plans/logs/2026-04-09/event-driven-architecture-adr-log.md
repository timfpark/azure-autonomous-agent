<!-- markdownlint-disable-file -->
# Planning Log: Event-Driven Architecture Decision Record (ADR-0003)

## Discrepancy Log

Gaps and differences identified between research findings and the implementation plan.

### Unaddressed Research Items

* DR-01: Python Durable Functions SDK v2 patterns for Agent Framework integration
  * Source: .copilot-tracking/research/subagents/2026-04-09/event-driven-triggers-research.md (Follow-On Questions, item 1) and .copilot-tracking/research/subagents/2026-04-09/workflow-execution-research.md (Follow-On Questions, item 3)
  * Reason: The ADR documents the architecture decision at the service level. Python SDK syntax verification is a proof-of-concept concern, not an architecture decision.
  * Impact: medium (affects implementation feasibility; mitigated by PoC validation in Confirmation section)

* DR-02: Foundry agent evaluation GA timeline
  * Source: .copilot-tracking/research/subagents/2026-04-09/agent-evaluation-research.md (Key Discovery 10)
  * Reason: The timeline is unknown and outside the team's control. The dual-track evaluation approach mitigates this uncertainty.
  * Impact: low (dual-track approach handles both preview and GA scenarios)

* DR-03: Cost modeling for Flex Consumption vs Premium plan
  * Source: .copilot-tracking/research/subagents/2026-04-09/event-driven-triggers-research.md (Follow-On Questions, item 5)
  * Reason: Cost modeling requires expected trigger volumes and patterns, which are not yet defined. The ADR documents the migration path from Flex Consumption to Premium.
  * Impact: medium (cost projections depend on workload assumptions not yet available)

* DR-04: Event Grid event schemas for specific Azure resource events
  * Source: .copilot-tracking/research/subagents/2026-04-09/event-driven-triggers-research.md (Follow-On Questions, item 3)
  * Reason: Schema details are implementation-level concerns. The ADR documents Event Grid as the event routing layer without prescribing specific event schemas.
  * Impact: low

* DR-05: Workflow versioning strategies for production deployments
  * Source: .copilot-tracking/research/subagents/2026-04-09/workflow-execution-research.md (section 6, "Open Gap")
  * Reason: Agent Framework v1.0 has no documented versioning patterns. The ADR notes this as a neutral consequence and open question. Resolution requires more framework maturity.
  * Impact: medium (affects production deployment strategy)

* DR-06: Local development workflow with DTS emulator, DevUI, and Aspire Dashboard
  * Source: .copilot-tracking/research/subagents/2026-04-09/observability-patterns-research.md (Follow-Up Research, item 4)
  * Reason: Developer experience is an implementation concern. The ADR documents the three-tier observability approach. Local development workflow is a proof-of-concept activity.
  * Impact: low

* DR-07: Synthetic data generation for agent evaluation datasets
  * Source: .copilot-tracking/research/subagents/2026-04-09/agent-evaluation-research.md (Recommended Follow-Up, item 2)
  * Reason: Dataset creation is an implementation activity that follows the architecture decision. The ADR establishes that offline evaluation requires benchmark datasets.
  * Impact: low (prerequisite for evaluation, not for architecture decision)

* DR-08: ADR-0002 line references in details file were invalid (resolved)
  * Source: Plan Validator finding, 2026-04-09
  * Reason: Details file referenced Lines 147-175 for ADR-0002 sections, but the file is 138 lines. Corrected to Lines 108-136 matching actual section locations.
  * Impact: none (resolved during planning)

* DR-09: Plan-to-details line references for Phase 2 were wrong (resolved)
  * Source: Plan Validator finding, 2026-04-09
  * Reason: Plan referenced Lines 192-240 for Phase 2 details. Corrected to Lines 262-321 matching actual section locations.
  * Impact: none (resolved during planning)

* DR-10: Workflow pattern breadth not surfaced in ADR
  * Source: Plan Validator finding, 2026-04-09 (Key Discovery 10: Pregel/BSP model, ten workflow patterns)
  * Reason: Workflow pattern details are implementation-level concerns. The ADR covers the execution model at the architecture level through the Durable Functions + Agent Framework composition.
  * Impact: low

* DR-11: Human-in-the-loop not addressed in ADR
  * Source: Plan Validator finding, 2026-04-09 (workflow-execution-research.md, section 5)
  * Reason: Human-in-the-loop is a workflow pattern detail, not an architecture selection criterion. The architecture supports it through Durable Functions WaitForExternalEvent and Agent Framework RequestPort.
  * Impact: low

* DR-08: Line number cross-references within the details file for ADR-0002 sections are inaccurate
  * Source: .copilot-tracking/details/2026-04-09/event-driven-architecture-adr-details.md (Context references in Step 1.1 and Step 2.1)
  * Reason: Details file references ADR-0002 Lines 147-157 (Cross-references), 169-175 (Open questions), 165-167 (Resolved questions), and 147-149 (Cross-references). ADR-0002 is 138 lines total. Actual locations: Cross-references at line 108, Open questions at line 128, Resolved questions at line 124.
  * Impact: major (all referenced lines exceed the file length, making them impossible to navigate; implementer cannot locate edit targets)

* DR-09: Plan-to-details file line number cross-references are inaccurate for Phase 2
  * Source: .copilot-tracking/plans/2026-04-09/event-driven-architecture-adr-plan.instructions.md (Steps 2.1, 2.2)
  * Reason: Plan Step 2.1 references details "Lines 192-230" but Phase 2 Step 2.1 actually starts at line 262. Plan Step 2.2 references "Lines 232-240" but Step 2.2 actually starts at line 300. Line numbers likely shifted after content additions without updating cross-references.
  * Impact: medium (implementer would be directed to the wrong section of the details file; navigable by heading search as a workaround)

* DR-10: Workflow pattern breadth (Key Discovery 10) not surfaced in ADR decision drivers or consequences
  * Source: .copilot-tracking/research/2026-04-09/event-driven-agent-architecture-research.md (Key Discovery 10)
  * Reason: The ADR focuses on architecture-level service selections. Individual workflow patterns (sequential, conditional, fan-out, fan-in, loops, sub-workflows, Pregel/BSP model) are implementation details covered by Agent Framework documentation and research references.
  * Impact: low (not an architecture decision; covered by research references in More Information)

* DR-11: Human-in-the-loop workflow patterns not addressed in ADR plan
  * Source: .copilot-tracking/research/subagents/2026-04-09/workflow-execution-research.md (human-in-the-loop)
  * Reason: Human-in-the-loop is a workflow execution pattern, not an architecture-level infrastructure decision. The ADR scope covers the architectural services and integration patterns, not individual workflow capabilities.
  * Impact: low (deferred to implementation; no architecture impact)

### Plan Deviations from Research

* DD-01: ADR scope covers four architectural concerns in a single decision record
  * Research recommends: no specific guidance on scope per ADR
  * Plan implements: a single ADR covering triggers, execution, observability, and evaluation as one cohesive architecture decision
  * Rationale: These four concerns are interdependent (observability depends on the execution model; evaluation depends on observability data). Splitting them into four separate ADRs would fragment a single architectural decision and create cross-referencing complexity. The "one decision per ADR" principle applies to the decision (the architecture), not to the number of components.

* DD-02: Four considered options instead of researching each concern separately
  * Research recommends: the research document analyzes three scenarios independently, each with their own alternatives
  * Plan implements: four holistic architecture options that bundle trigger, execution, observability, and evaluation choices together
  * Rationale: The considered options represent complete architectural approaches, not mix-and-match component selections. Evaluating options per-component would produce a combinatorial explosion of alternatives. The holistic approach reflects how teams actually choose architectures.

* DD-03: DeepEval included as a co-primary evaluation tool alongside Azure AI Evaluation SDK
  * Research recommends: DeepEval as "strongest open-source complement" with Azure AI Evaluation SDK as primary
  * Plan implements: DeepEval as a co-primary tool in a dual-track strategy, not a fallback
  * Rationale: DeepEval fills a specific gap (CI/CD integration) that Azure AI Evaluation SDK does not address. Calling it a complement understates its role. The dual-track approach uses each tool for its strength: DeepEval for offline CI/CD, Azure AI Evaluation for online production evaluation.

## Implementation Paths Considered

### Selected: Single ADR covering end-to-end architecture

* Approach: Create one ADR-0003 documenting the event-driven architecture across triggers, execution, observability, and evaluation as a single cohesive decision
* Rationale: The four concerns are tightly coupled. The trigger model determines the execution model; the execution model determines the observability model; the observability data feeds the evaluation model. One ADR captures these dependencies naturally.
* Evidence: .copilot-tracking/research/2026-04-09/event-driven-agent-architecture-research.md (Technical Scenarios section shows the interconnected flow)

### IP-01: Four separate ADRs (one per concern)

* Approach: Create ADR-0003 (triggers), ADR-0004 (execution), ADR-0005 (observability), ADR-0006 (evaluation) as independent decisions
* Trade-offs: each ADR is more focused and easier to supersede independently, but introduces heavy cross-referencing and fragments what is a single architectural decision
* Rejection rationale: the concerns are interdependent, not independent. Changing the trigger model affects the execution, observability, and evaluation models. A single ADR better represents the actual decision surface.

### IP-02: Two ADRs (infrastructure + quality)

* Approach: Create ADR-0003 covering triggers and execution, ADR-0004 covering observability and evaluation
* Trade-offs: cleaner separation between infrastructure concerns and quality concerns, but still fragments the decision
* Rejection rationale: observability is an infrastructure concern that spans both groups. The Durable Task Scheduler dashboard is part of the execution infrastructure and part of the observability strategy. Splitting creates an artificial boundary.

### IP-03: Defer evaluation to a separate future ADR

* Approach: Create ADR-0003 covering triggers, execution, and observability only. Defer evaluation to a future ADR when Foundry agent evaluation reaches GA.
* Trade-offs: simpler ADR-0003, but evaluation is a stated user requirement and the tooling is available (even if preview)
* Rejection rationale: the user explicitly requested evaluation as part of this architecture. Deferring it contradicts the stated requirement. The dual-track approach handles the preview-period risk.

## Suggested Follow-On Work

Items identified during planning that fall outside current scope.

* WI-01: Proof-of-concept implementation of the event-driven architecture — Build the PoC described in ADR-0003's Confirmation section to validate the architecture, Python SDK patterns, and developer experience (high priority)
  * Source: ADR-0003 Confirmation section
  * Dependency: ADR-0003 completion

* WI-02: Cost modeling for event-driven architecture — Project costs for Flex Consumption with always-ready instances at expected trigger volumes, compare with Premium plan (medium priority)
  * Source: DR-03 (this log)
  * Dependency: expected trigger volume and pattern definition

* WI-03: MCP server inventory ADR — Document which external systems require MCP servers, evaluate existing servers, and define the deployment model (medium priority)
  * Source: ADR-0002 and ADR-0003 open questions
  * Dependency: business domain requirements clarification

* WI-04: Event schema standardization — Define CloudEvents extensions and custom attributes for agent trigger events (low priority)
  * Source: ADR-0003 open questions
  * Dependency: WI-01 (PoC reveals schema needs)

* WI-05: Workflow versioning strategy — Research and document production deployment patterns for handling in-flight orchestrations when workflow definitions change (medium priority)
  * Source: DR-05 (this log) and workflow-execution-research.md
  * Dependency: Agent Framework maturity (may require framework updates)

* WI-06: Evaluation benchmark dataset creation — Create or generate benchmark datasets of business triggers with known-correct responses for offline evaluation (medium priority)
  * Source: DR-07 (this log)
  * Dependency: WI-01 (PoC defines the agent's domain)
