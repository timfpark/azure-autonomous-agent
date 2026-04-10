<!-- markdownlint-disable-file -->
# Implementation Details: Event-Driven Architecture Decision Record (ADR-0003)

## Context Reference

Sources: .copilot-tracking/research/2026-04-09/event-driven-agent-architecture-research.md, .copilot-tracking/research/subagents/2026-04-09/event-driven-triggers-research.md, .copilot-tracking/research/subagents/2026-04-09/observability-patterns-research.md, .copilot-tracking/research/subagents/2026-04-09/agent-evaluation-research.md, .copilot-tracking/research/subagents/2026-04-09/workflow-execution-research.md, docs/decisions/0001-record-architecture-decisions.md, docs/decisions/0002-select-agent-orchestration-framework.md

## Implementation Phase 1: Create ADR-0003

<!-- parallelizable: false -->

### Step 1.1: Create `docs/decisions/0003-define-event-driven-architecture.md`

Create the decision record following MADR 4.0.0 template. The ADR documents the end-to-end event-driven architecture spanning four concerns: event ingestion and triggers, workflow execution, observability, and agent evaluation.

Files:
* docs/decisions/0003-define-event-driven-architecture.md — new file, MADR 4.0.0 format

#### YAML Frontmatter

```yaml
---
title: "Define event-driven architecture for autonomous agent system"
description: "Establish the end-to-end architecture for event-driven trigger ingestion, workflow execution, observability, and agent evaluation"
status: proposed
date: 2026-04-09
decision-makers: team
ms.topic: concept
---
```

No H1 heading follows the frontmatter. Start with H2 "Context and Problem Statement".

#### Context and Problem Statement

Frame the problem: ADR-0002 selected Microsoft Agent Framework v1.0 as the orchestration layer, but left the surrounding architecture unspecified. The system needs:

* A trigger mechanism to receive external business events (webhooks, queues, timers, resource events)
* A workflow execution model to process those events using deterministic executors and LLM agents
* Observability to provide visibility into the full execution lifecycle
* Evaluation to measure agent quality and detect regressions using real-world work

Reference ADR-0002 as prior context. Note the open questions from ADR-0002 that this decision resolves.

Evidence:
* ADR-0002 open questions about Azure infrastructure, deployment model, evaluation tooling
* Research: event-driven-agent-architecture-research.md, Key Discoveries 1-10

#### Decision Drivers

Seven decision drivers, each traceable to research or user requirements:

1. Event-driven activation: the system must react to external events across multiple trigger types (webhooks, message queues, timers, Event Grid) without manual intervention
   * Source: user request for "triggered by an external event"
   * Evidence: event-driven-triggers-research.md, section 1

2. Durable workflow execution: workflows must survive infrastructure restarts, support long-running processes, and checkpoint state at executor boundaries
   * Source: Agent Framework instructions (checkpointing guidance)
   * Evidence: workflow-execution-research.md, sections 4 and 7

3. Deterministic-first processing: deterministic code paths handle classification, validation, and routing; LLM agents handle only open-ended reasoning
   * Source: ADR-0002 decision drivers, agent-framework.instructions.md
   * Evidence: workflow-execution-research.md, section 2

4. End-to-end observability: distributed tracing must cover the full path from trigger through workflow execution, agent reasoning, and MCP tool calls
   * Source: user request for "observability of that process"
   * Evidence: observability-patterns-research.md, sections 1 and 5

5. Agent evaluation: the system must measure agent performance with real-world work, detect regressions, and support both offline and online evaluation
   * Source: user request for "evaluation of how the agent is performing"
   * Evidence: agent-evaluation-research.md, sections 2 and 7

6. Scale-to-zero economics: the system should consume no compute resources when idle, with costs proportional to actual event processing
   * Source: ADR-0002 open question on deployment model
   * Evidence: event-driven-triggers-research.md, section 6

7. Azure-native integration: architecture components should leverage Azure services natively to minimize operational overhead and integration friction
   * Source: ADR-0002 decision drivers (Azure alignment)
   * Evidence: event-driven-triggers-research.md, sections 1-4

#### Considered Options

Four options, each representing a distinct architectural approach:

1. Azure-native event-driven architecture (Event Grid + Service Bus + Flex Consumption Azure Functions + Durable Functions with DTS + OTel/Application Insights + Azure AI Evaluation with DeepEval)
2. Simplified direct-trigger architecture (Azure Functions direct triggers + Durable Functions with Azure Storage backend + Application Insights only + Azure AI Evaluation only)
3. Container-hosted architecture (Azure Container Apps + Dapr + Event Grid + custom observability + custom evaluation)
4. Minimal viable architecture (Azure Functions HTTP triggers + in-process Agent Framework workflows + Application Insights + pytest-only evaluation)

#### Decision Outcome

Chosen option: "Azure-native event-driven architecture", because it provides the most complete coverage of all four architectural concerns (triggers, execution, observability, evaluation) using Azure-native services with the Agent Framework's documented integration patterns. Event Grid decouples event producers from the agent system. Service Bus provides reliable message delivery with dead-lettering and duplicate detection. Flex Consumption Azure Functions with Durable Functions (Durable Task Scheduler backend) deliver scale-to-zero hosting with durable state management. OpenTelemetry with Application Insights provides automatic end-to-end trace correlation. The dual-track evaluation approach (Azure AI Evaluation SDK for online, DeepEval for CI/CD) covers the Foundry preview-period risk.

##### Consequences

Good consequences (each traceable to research):

* Good, because Event Grid decouples event producers from agent workflows, enabling new event sources via configuration rather than code changes
  * Evidence: event-driven-triggers-research.md, Key Discovery 4
* Good, because Service Bus provides dead-letter queues, duplicate detection, and FIFO ordering for reliable trigger processing
  * Evidence: event-driven-triggers-research.md, Key Discovery 3 (section 4)
* Good, because Flex Consumption Azure Functions provide pay-per-execution pricing with scale-to-zero and up to 1,000 instances
  * Evidence: event-driven-triggers-research.md, Key Discovery 1 (section 6)
* Good, because Durable Task Scheduler provides push-based work dispatch, built-in monitoring dashboard, and local Docker emulator
  * Evidence: event-driven-triggers-research.md, Key Discovery 2
* Good, because OpenTelemetry traces correlate automatically from trigger through workflow, agent, and MCP tool calls with a single trace ID
  * Evidence: observability-patterns-research.md, Key Discovery (sections 1 and 5)
* Good, because three complementary observability tools (DevUI, DTS dashboard, Application Insights) serve development, orchestration, and production needs at different lifecycle stages
  * Evidence: observability-patterns-research.md, Key Discovery (section 9)
* Good, because dual-track evaluation (Azure AI Evaluation for online, DeepEval for CI/CD) mitigates Foundry preview-period risk while providing both production monitoring and pre-production quality gates
  * Evidence: agent-evaluation-research.md, Key Discovery 10
* Good, because custom agents on Azure Functions can register with Foundry for continuous evaluation without running on Foundry Agent Service
  * Evidence: agent-evaluation-research.md, Key Discovery 4

Bad consequences:

* Bad, because the architecture introduces six Azure services (Event Grid, Service Bus, Azure Functions, Durable Functions, DTS, Application Insights) plus two evaluation tools, increasing operational surface area
* Bad, because Durable Task Scheduler has payload limits (1 MB for inputs/outputs, external events, entity state) that constrain large message processing
  * Evidence: event-driven-triggers-research.md, section 2 (DTS limitations)
* Bad, because Agent Framework's Durable Functions integration is documented primarily for .NET; Python API patterns need verification
  * Evidence: workflow-execution-research.md, section 7 (Python SDK maturity)
* Bad, because Foundry agent evaluation features remain in preview, requiring the dual-track approach as risk mitigation
  * Evidence: agent-evaluation-research.md, Key Discovery 10

Neutral consequences:

* Neutral, because cold start latency (1-5s for Python) is negligible compared to LLM API call latency (100ms-10s) but remains visible in traces
  * Evidence: event-driven-triggers-research.md, Key Discovery 7
* Neutral, because workflow versioning lacks documented patterns in Agent Framework v1.0; fresh instances per request provide state isolation as a mitigation
  * Evidence: workflow-execution-research.md, section 6

##### Confirmation

Build a proof-of-concept that implements the full event flow: (1) publish a test event to Event Grid, (2) route through Service Bus to an Azure Functions trigger, (3) start a Durable Functions orchestration with DTS backend, (4) execute an Agent Framework Workflow with at least one deterministic executor and one LLM agent, (5) verify end-to-end trace visibility in Application Insights, (6) run an evaluation pass with both Azure AI Evaluation SDK and DeepEval against the agent output. Validate the local development experience using the DTS emulator, DevUI, and the Aspire Dashboard. Verify Python SDK parity for Durable Functions integration with Agent Framework.

#### Pros and Cons of the Options

##### Option 1: Azure-native event-driven architecture

The full architecture using Event Grid as event router, Service Bus for reliable message delivery, Flex Consumption Azure Functions for serverless hosting, Durable Functions with DTS for durable orchestration, OpenTelemetry/Application Insights for observability, and Azure AI Evaluation SDK with DeepEval for evaluation.

* Good, because every component has a GA Azure service or documented Agent Framework integration pattern
* Good, because Event Grid supports system events (Azure resources), custom events, and partner events with advanced filtering and push delivery
* Good, because Service Bus topics and subscriptions enable fan-out delivery of a single event to multiple agent workflows
* Good, because Flex Consumption per-function scaling allows trigger functions and activity functions to scale independently
* Good, because DTS dashboard provides agent-specific visibility: conversation history, token usage, orchestration timelines, and retry patterns
* Good, because MCP tool calls are traced end-to-end via W3C Trace Context injection into MCP params._meta
* Good, because evaluation can target different component types: pytest for deterministic executors, LLM-as-judge for agents, scenario-based for workflows
* Bad, because six Azure services increase provisioning and configuration complexity
* Bad, because DTS has a maximum payload size of 1 MB, constraining large event payloads
* Bad, because Event Grid push delivery has a 24-hour retry window, after which undeliverable events are dead-lettered

##### Option 2: Simplified direct-trigger architecture

Azure Functions with direct triggers (HTTP, Queue Storage, Timer), Durable Functions with the older Azure Storage backend, Application Insights for observability, and Azure AI Evaluation SDK only for evaluation.

* Good, because fewer Azure services reduce operational complexity (no Event Grid, no Service Bus, no DTS)
* Good, because Azure Storage backend for Durable Functions has a longer production track record than DTS
* Good, because the direct-trigger model is conceptually simpler and faster to stand up
* Bad, because direct triggers tightly couple event producers to the agent system; adding new sources requires code changes
* Bad, because Storage Queue triggers lack dead-letter queues, duplicate detection, and FIFO ordering
* Bad, because Azure Storage backend uses polling (higher latency) instead of DTS push-based dispatch
* Bad, because no DTS dashboard means orchestration visibility is limited to Application Insights traces
* Bad, because Azure AI Evaluation SDK agent features are preview-only, with no CI/CD fallback

##### Option 3: Container-hosted architecture

Azure Container Apps hosting with Dapr for pub/sub and state management, Event Grid for event routing, custom OpenTelemetry pipeline, and custom evaluation infrastructure.

* Good, because containers allow custom dependencies, GPU compute for local LLM inference, and multi-language support
* Good, because Dapr provides service-to-service communication and pub/sub abstraction
* Good, because container hosting offers more control over runtime environments
* Bad, because container management adds operational overhead beyond serverless
* Bad, because Agent Framework's Azure Functions integration is not available on Container Apps without custom adaptation
* Bad, because Dapr's pub/sub overlaps with (rather than complements) Agent Framework's workflow orchestration
* Bad, because custom evaluation infrastructure requires engineering effort for features Azure AI Evaluation provides
* Bad, because no scale-to-zero by default unless explicitly configured with min replicas

##### Option 4: Minimal viable architecture

Azure Functions with HTTP triggers only, in-process Agent Framework workflows (no Durable Functions), Application Insights, and pytest-based evaluation only.

* Good, because minimal service count reduces initial setup and cost
* Good, because in-process workflows avoid Durable Functions complexity
* Good, because pytest evaluation is familiar and requires no Azure evaluation infrastructure
* Bad, because HTTP-only triggers require all event sources to call the agent system directly (no event routing)
* Bad, because no durable execution means workflows cannot survive host restarts or handle long-running processes
* Bad, because no checkpointing means failed workflows must restart from the beginning
* Bad, because pytest evaluation provides no production traffic evaluation or continuous monitoring
* Bad, because this architecture cannot scale to handle multiple trigger patterns or complex orchestrations

#### More Information

##### Cross-references

* [ADR-0001](0001-record-architecture-decisions.md) establishes the MADR 4.0.0 format used in this record
* [ADR-0002](0002-select-agent-orchestration-framework.md) selects Microsoft Agent Framework v1.0 as the orchestration layer; this ADR defines the surrounding architecture

##### Research sources

* Primary research with architecture scenarios: .copilot-tracking/research/2026-04-09/event-driven-agent-architecture-research.md
* Event-driven trigger patterns: .copilot-tracking/research/subagents/2026-04-09/event-driven-triggers-research.md
* Observability patterns: .copilot-tracking/research/subagents/2026-04-09/observability-patterns-research.md
* Agent evaluation approaches: .copilot-tracking/research/subagents/2026-04-09/agent-evaluation-research.md
* Workflow execution patterns: .copilot-tracking/research/subagents/2026-04-09/workflow-execution-research.md

##### External references

* Azure Event Grid: https://learn.microsoft.com/en-us/azure/event-grid/overview
* Azure Service Bus: https://learn.microsoft.com/en-us/azure/service-bus-messaging/service-bus-messaging-overview
* Flex Consumption plan: https://learn.microsoft.com/en-us/azure/azure-functions/flex-consumption-plan
* Durable Task Scheduler: https://learn.microsoft.com/en-us/azure/durable-task/scheduler/durable-task-scheduler
* Agent Framework observability: https://learn.microsoft.com/en-us/agent-framework/workflows/observability
* Azure AI Evaluation SDK: https://learn.microsoft.com/en-us/azure/foundry-classic/how-to/develop/agent-evaluate-sdk
* OpenTelemetry GenAI semantic conventions: https://opentelemetry.io/docs/specs/semconv/gen-ai/

##### Resolved questions

* Azure infrastructure provisioning: Event Grid, Service Bus, Flex Consumption Azure Functions, Durable Task Scheduler, and Application Insights form the core infrastructure. Provisioning uses Azure infrastructure-as-code (Bicep or Terraform).
* Deployment model: Flex Consumption Azure Functions with Durable Task Scheduler backend. Migrate to Premium plan if latency SLAs tighten, or Container Apps if custom container requirements emerge.
* Evaluation tooling timeline: Foundry agent evaluation remains in preview. Dual-track approach uses Azure AI Evaluation SDK for online evaluation (using available preview features) and DeepEval for offline CI/CD evaluation. Reassess when Foundry agent evaluation reaches GA.

##### Open questions

* MCP server inventory: which external systems require MCP servers, and do suitable servers exist or need to be built?
* Event schema standardization: what CloudEvents extensions or custom attributes should agent trigger events carry?
* Cost projections: what are the projected costs for the selected architecture at expected trigger volumes?
* Workflow versioning strategy: how should in-flight orchestrations be handled during deployment with workflow definition changes?

##### Discrepancy notes

* DD-01: Architecture complexity. Six Azure services plus two evaluation tools create a significant operational surface. Mitigated by each service being managed/serverless, reducing operational burden compared to self-hosted equivalents. Reassess if operational overhead exceeds expectations.
* DD-02: Python SDK maturity for Durable Functions integration. Documentation is C#-heavy for DTS-backed Agent Framework patterns. Mitigated by proof-of-concept validation of Python SDK patterns before production use.
* DD-03: Foundry evaluation preview status. Agent-specific evaluation features (IntentResolution, ToolCallAccuracy, TaskAdherence evaluators and continuous evaluation rules) are in preview without SLA. Mitigated by dual-track approach with DeepEval as the stable offline alternative.

Discrepancy references:
* DD-01 addresses the operational complexity trade-off
* DD-02 addresses DR-01 from the planning log
* DD-03 addresses DR-02 from the planning log

Success criteria:
* ADR-0003 is a valid MADR 4.0.0 document with all required sections
* All considered options have evidence-based pros and cons
* All consequences trace to specific research findings
* Cross-references to ADR-0001 and ADR-0002 are present and accurate
* No em dashes, no bolded-prefix lists, no H1 heading below frontmatter

Context references:
* docs/decisions/0001-record-architecture-decisions.md (Lines 1-12) — YAML frontmatter pattern
* docs/decisions/0002-select-agent-orchestration-framework.md (Lines 1-12) — YAML frontmatter pattern
* docs/decisions/0002-select-agent-orchestration-framework.md (Lines 108-110) — Cross-references section
* docs/decisions/0002-select-agent-orchestration-framework.md (Lines 128-136) — Open questions section

Dependencies:
* Research documents must be complete (verified: all four subagent documents are status complete)
* ADR-0001 and ADR-0002 must exist (verified: both present in docs/decisions/)

## Implementation Phase 2: Update ADR-0002 resolved questions

<!-- parallelizable: false -->

### Step 2.1: Move resolved open questions in ADR-0002

Three of the five open questions in ADR-0002 are now resolved by the architecture decision in ADR-0003. Move them from "Open questions" to "Resolved questions".

Files:
* docs/decisions/0002-select-agent-orchestration-framework.md — modify existing file

Questions to resolve:

1. "Azure infrastructure provisioning: which Azure services (Durable Functions plan, Event Grid, Service Bus) are available and how will they be provisioned?"
   * Resolution: ADR-0003 selects Event Grid, Service Bus, Flex Consumption Azure Functions, Durable Task Scheduler, and Application Insights. Provisioning via infrastructure-as-code.

2. "Deployment model: containerized Azure Functions, Azure Container Apps, or Foundry hosted agents?"
   * Resolution: ADR-0003 selects Flex Consumption Azure Functions with Durable Task Scheduler backend. Migration paths documented for Premium plan and Container Apps.

3. "Evaluation tooling timeline: when will Foundry evaluation features reach GA, and are interim evaluation approaches needed?"
   * Resolution: ADR-0003 selects dual-track evaluation: Azure AI Evaluation SDK (preview, online) and DeepEval (stable, CI/CD). Reassess when Foundry agent evaluation reaches GA.

Questions remaining open:

4. "MCP server inventory: which external systems require MCP servers, and do suitable servers already exist?"
   * Remains open: requires business domain requirements clarification

5. "Adoption risk mitigation: which Agent Framework preview features (if any) are acceptable for initial development?"
   * Remains open: to be evaluated during proof-of-concept

Success criteria:
* Three open questions moved to "Resolved questions" section with resolution text referencing ADR-0003
* Two open questions remain in "Open questions" section unchanged
* No other content in ADR-0002 is modified

Context references:
* docs/decisions/0002-select-agent-orchestration-framework.md (Lines 128-136) — current Open questions section
* docs/decisions/0002-select-agent-orchestration-framework.md (Lines 124-126) — current Resolved questions section

Dependencies:
* ADR-0003 must be created first (Phase 1 dependency)

### Step 2.2: Add cross-reference from ADR-0002 to ADR-0003

Add ADR-0003 to the cross-references section in ADR-0002's More Information.

Files:
* docs/decisions/0002-select-agent-orchestration-framework.md — modify existing file

Add the following line after the existing ADR-0001 cross-reference:

```markdown
* [ADR-0003](0003-define-event-driven-architecture.md) defines the event-driven architecture surrounding this framework selection
```

Success criteria:
* Cross-reference line is present in the Cross-references subsection of More Information
* Link target matches the actual filename of ADR-0003

Context references:
* docs/decisions/0002-select-agent-orchestration-framework.md (Lines 108-110) — current Cross-references section

Dependencies:
* Step 2.1 completion (same file, sequential edits)

## Implementation Phase 3: Validation

<!-- parallelizable: false -->

### Step 3.1: Verify ADR-0003 follows MADR 4.0.0 structure

Check that all required MADR 4.0.0 sections are present in the correct order:
* YAML frontmatter with title, description, status, date, decision-makers, ms.topic
* Context and Problem Statement (H2)
* Decision Drivers (H2)
* Considered Options (H2)
* Decision Outcome (H2) with Consequences (H3) and Confirmation (H3)
* Pros and Cons of the Options (H2) with one subsection per option
* More Information (H2) with Cross-references, Research sources, External references, Resolved questions, Open questions, Discrepancy notes

### Step 3.2: Verify cross-references between ADRs

* ADR-0003 More Information references ADR-0001 and ADR-0002
* ADR-0002 More Information references ADR-0003 (added in Phase 2)
* All relative links (`0001-...md`, `0002-...md`, `0003-...md`) use correct filenames

### Step 3.3: Verify evidence traceability

* Each decision driver has a Source and Evidence annotation in the details file
* Each consequence has a research reference
* Each considered option has evidence-based pros/cons

### Step 3.4: Verify markdown and writing style compliance

Run the following checks:
* `grep -n '—' docs/decisions/0003-*.md` — should return no results (no em dashes)
* `grep -n '^\* \*\*' docs/decisions/0003-*.md` — should return no results (no bolded-prefix items)
* `grep -n '^# ' docs/decisions/0003-*.md | grep -v '^.*:1:'` — should return no results (no H1 below line 1, but line 1 should be frontmatter `---`)
* Verify heading hierarchy: H2/H3/H4 progression without skips

### Step 3.5: Fix minor validation issues

Iterate on any discovered issues from Steps 3.1-3.4. Apply fixes directly when corrections are straightforward.

### Step 3.6: Report blocking issues

When validation failures require changes beyond minor fixes:
* Document the issues and affected files
* Provide the user with next steps
* Recommend additional research and planning rather than inline fixes

## Dependencies

* Research documents in .copilot-tracking/research/2026-04-09/ (completed)
* Existing ADR-0001 and ADR-0002 in docs/decisions/

## Success Criteria

* ADR-0003 created with all MADR 4.0.0 sections and valid YAML frontmatter
* ADR-0002 updated with resolved questions and cross-reference to ADR-0003
* All cross-references between ADRs are bidirectional and accurate
* No markdown or writing style violations in created/modified files
