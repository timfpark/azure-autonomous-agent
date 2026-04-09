---
title: "Define event-driven architecture for autonomous agent system"
description: "Establish the end-to-end architecture for event-driven trigger ingestion, workflow execution, observability, and agent evaluation"
status: proposed
date: 2026-04-09
decision-makers: team
ms.topic: concept
---

## Context and Problem Statement

ADR-0002 selected Microsoft Agent Framework v1.0 as the orchestration layer, but left the surrounding infrastructure architecture unspecified. Four architectural concerns remain unresolved before the system can receive real business events and act on them:

* A trigger mechanism to receive external business events (webhooks, message queues, timers, resource events) and route them to agent workflows
* A workflow execution model that processes those events using deterministic executors and LLM agents with durable state management
* An observability strategy providing end-to-end visibility from trigger receipt through agent reasoning and MCP tool calls
* An evaluation approach that measures agent quality using real-world work and detects performance regressions over time

This decision resolves three open questions from ADR-0002: Azure infrastructure provisioning, deployment model, and evaluation tooling timeline.

## Decision Drivers

* Event-driven activation: the system must react to external events across multiple trigger types (webhooks, message queues, timers, Event Grid) without manual intervention
* Durable workflow execution: workflows must survive infrastructure restarts, support long-running processes, and checkpoint state at executor boundaries
* Deterministic-first processing: deterministic code paths handle classification, validation, and routing, while LLM agents handle only open-ended reasoning tasks (as established in ADR-0002)
* End-to-end observability: distributed tracing must cover the full path from trigger through workflow execution, agent reasoning, and MCP tool calls
* Agent evaluation: the system must measure agent performance with production work, detect regressions, and support both offline and online evaluation
* Scale-to-zero economics: the system should consume no compute resources when idle, with costs proportional to actual event volume
* Azure-native integration: architecture components should leverage managed Azure services to minimize operational overhead and integration friction

## Considered Options

* Azure-native event-driven architecture (Event Grid + Service Bus + Flex Consumption Azure Functions + Durable Functions with Durable Task Scheduler + OpenTelemetry/Application Insights + Azure AI Evaluation SDK with DeepEval)
* Simplified direct-trigger architecture (Azure Functions direct triggers + Durable Functions with Azure Storage backend + Application Insights only + Azure AI Evaluation SDK only)
* Container-hosted architecture (Azure Container Apps + Dapr + Event Grid + custom observability + custom evaluation)
* Minimal viable architecture (Azure Functions HTTP triggers only + in-process workflows + Application Insights + pytest-only evaluation)

## Decision Outcome

Chosen option: "Azure-native event-driven architecture", because it provides the most complete coverage of all four architectural concerns using Azure-native services aligned with Agent Framework's documented integration patterns.

Event Grid decouples event producers from the agent system. Service Bus provides reliable message delivery with dead-lettering and duplicate detection. Flex Consumption Azure Functions with Durable Functions (Durable Task Scheduler backend) deliver scale-to-zero hosting with durable state management. OpenTelemetry with Application Insights provides automatic end-to-end trace correlation across the full execution lifecycle. The dual-track evaluation approach (Azure AI Evaluation SDK for online assessment, DeepEval for CI/CD quality gates) covers the Foundry preview-period risk.

### Consequences

* Good, because Event Grid decouples event producers from agent workflows, enabling new event sources via configuration rather than code changes
* Good, because Service Bus provides dead-letter queues, duplicate detection, and FIFO ordering for reliable trigger processing
* Good, because Flex Consumption Azure Functions provide pay-per-execution pricing with scale-to-zero and up to 1,000 instances
* Good, because Durable Task Scheduler provides push-based work dispatch, a built-in monitoring dashboard, and a local Docker emulator for development
* Good, because OpenTelemetry traces correlate automatically from trigger through workflow, agent, and MCP tool calls with a single trace ID
* Good, because three complementary observability tools (DevUI, DTS dashboard, Application Insights) serve development, orchestration, and production needs at different lifecycle stages
* Good, because dual-track evaluation (Azure AI Evaluation SDK for online, DeepEval for CI/CD) mitigates Foundry preview-period risk while providing both production monitoring and pre-production quality gates
* Good, because custom agents on Azure Functions can register with Foundry for continuous evaluation without running on Foundry Agent Service
* Bad, because the architecture introduces six Azure services (Event Grid, Service Bus, Azure Functions, Durable Functions, DTS, Application Insights) plus two evaluation tools, increasing operational surface area
* Bad, because Durable Task Scheduler has payload limits (1 MB for inputs, outputs, external events, and entity state) that constrain large message processing
* Bad, because Agent Framework's Durable Functions integration is documented primarily for .NET, and Python API patterns require verification
* Bad, because Foundry agent evaluation features remain in preview, requiring the dual-track approach as risk mitigation
* Neutral, because cold start latency (1 to 5 seconds for Python) is negligible compared to LLM API call latency (100 ms to 10 s) but remains visible in traces
* Neutral, because workflow versioning lacks documented patterns in Agent Framework v1.0; fresh instances per request provide state isolation as a partial mitigation

### Confirmation

Build a proof-of-concept that implements the full event flow: (1) publish a test event to Event Grid, (2) route through Service Bus to an Azure Functions trigger, (3) start a Durable Functions orchestration with DTS backend, (4) execute an Agent Framework Workflow with at least one deterministic executor and one LLM agent, (5) verify end-to-end trace visibility in Application Insights, (6) run an evaluation pass with both Azure AI Evaluation SDK and DeepEval against the agent output. Validate the local development experience using the DTS emulator, DevUI, and the Aspire Dashboard. Verify Python SDK parity for Durable Functions integration with Agent Framework.

## Pros and Cons of the Options

### Azure-native event-driven architecture

The full architecture using Event Grid as event router, Service Bus for reliable message delivery, Flex Consumption Azure Functions for serverless hosting, Durable Functions with DTS for durable orchestration, OpenTelemetry/Application Insights for observability, and Azure AI Evaluation SDK with DeepEval for evaluation.

* Good, because every component has a GA Azure service or a documented Agent Framework integration pattern
* Good, because Event Grid supports system events (Azure resources), custom events, and partner events with advanced filtering and push delivery
* Good, because Service Bus topics and subscriptions enable fan-out delivery of a single event to multiple agent workflows
* Good, because Flex Consumption per-function scaling allows trigger functions and activity functions to scale independently
* Good, because the DTS dashboard provides agent-specific visibility: conversation history, token usage, orchestration timelines, and retry patterns
* Good, because MCP tool calls are traced end-to-end via W3C Trace Context injection into MCP `params._meta`
* Good, because evaluation can target different component types: pytest for deterministic executors, LLM-as-judge for agents, scenario-based for workflows
* Bad, because six Azure services increase provisioning and configuration complexity
* Bad, because DTS has a maximum payload size of 1 MB, constraining large event payloads
* Bad, because Event Grid push delivery has a 24-hour retry window, after which undeliverable events are dead-lettered

### Simplified direct-trigger architecture

Azure Functions with direct triggers (HTTP, Queue Storage, Timer), Durable Functions with the older Azure Storage backend, Application Insights for observation, and Azure AI Evaluation SDK as the sole evaluation tool.

* Good, because fewer Azure services reduce operational complexity (no Event Grid, no Service Bus, no DTS)
* Good, because the Azure Storage backend for Durable Functions has a longer production track record than DTS
* Good, because the direct-trigger model is conceptually simpler and faster to stand up
* Bad, because direct triggers tightly couple event producers to the agent system; adding new sources requires code changes
* Bad, because Storage Queue triggers lack dead-letter queues, duplicate detection, and FIFO ordering
* Bad, because the Azure Storage backend uses polling (higher latency) instead of DTS push-based dispatch
* Bad, because no DTS dashboard means orchestration visibility is limited to Application Insights traces
* Bad, because Azure AI Evaluation SDK agent features are preview-only, with no CI/CD fallback

### Container-hosted architecture

Azure Container Apps hosting with Dapr for pub/sub and state management, Event Grid for event routing, custom OpenTelemetry pipeline, and custom evaluation infrastructure.

* Good, because containers allow custom dependencies, GPU compute for local LLM inference, and multi-language support
* Good, because Dapr provides service-to-service communication and pub/sub abstraction
* Good, because container hosting offers greater control over runtime environments
* Bad, because container management adds operational overhead beyond serverless
* Bad, because Agent Framework's Azure Functions integration is unavailable on Container Apps without custom adaptation
* Bad, because Dapr's pub/sub overlaps with (rather than complements) Agent Framework's workflow orchestration
* Bad, because custom evaluation infrastructure requires engineering effort that Azure AI Evaluation provides out of the box
* Bad, because no scale-to-zero by default unless explicitly configured with minimum replicas set to zero

### Minimal viable architecture

Azure Functions with HTTP triggers only, in-process Agent Framework workflows (no Durable Functions), Application Insights, and pytest-based evaluation.

* Good, because the minimal service count reduces initial setup and cost
* Good, because in-process workflows avoid Durable Functions complexity
* Good, because pytest evaluation is familiar and requires no Azure evaluation infrastructure
* Bad, because HTTP-only triggers require all event sources to call the agent system directly (no event routing layer)
* Bad, because no durable execution means workflows cannot survive host restarts or handle long-running processes
* Bad, because no checkpointing means failed workflows must restart from the beginning
* Bad, because pytest evaluation provides no production traffic evaluation or continuous monitoring
* Bad, because this architecture cannot scale to handle multiple trigger patterns or complex orchestrations

## More Information

### Cross-references

* [ADR-0001](0001-record-architecture-decisions.md) establishes the MADR 4.0.0 format used in this record
* [ADR-0002](0002-select-agent-orchestration-framework.md) selects Microsoft Agent Framework v1.0 as the orchestration layer; this ADR defines the surrounding architecture

### Research sources

* Primary research with architecture scenarios: `.copilot-tracking/research/2026-04-09/event-driven-agent-architecture-research.md`
* Event-driven trigger patterns: `.copilot-tracking/research/subagents/2026-04-09/event-driven-triggers-research.md`
* Observability patterns: `.copilot-tracking/research/subagents/2026-04-09/observability-patterns-research.md`
* Agent evaluation approaches: `.copilot-tracking/research/subagents/2026-04-09/agent-evaluation-research.md`
* Workflow execution patterns: `.copilot-tracking/research/subagents/2026-04-09/workflow-execution-research.md`

### External references

* Azure Event Grid: [https://learn.microsoft.com/en-us/azure/event-grid/overview](https://learn.microsoft.com/en-us/azure/event-grid/overview)
* Azure Service Bus: [https://learn.microsoft.com/en-us/azure/service-bus-messaging/service-bus-messaging-overview](https://learn.microsoft.com/en-us/azure/service-bus-messaging/service-bus-messaging-overview)
* Flex Consumption plan: [https://learn.microsoft.com/en-us/azure/azure-functions/flex-consumption-plan](https://learn.microsoft.com/en-us/azure/azure-functions/flex-consumption-plan)
* Durable Task Scheduler: [https://learn.microsoft.com/en-us/azure/durable-task/scheduler/durable-task-scheduler](https://learn.microsoft.com/en-us/azure/durable-task/scheduler/durable-task-scheduler)
* Agent Framework observability: [https://learn.microsoft.com/en-us/agent-framework/workflows/observability](https://learn.microsoft.com/en-us/agent-framework/workflows/observability)
* Azure AI Evaluation SDK: [https://learn.microsoft.com/en-us/azure/foundry-classic/how-to/develop/agent-evaluate-sdk](https://learn.microsoft.com/en-us/azure/foundry-classic/how-to/develop/agent-evaluate-sdk)
* OpenTelemetry GenAI semantic conventions: [https://opentelemetry.io/docs/specs/semconv/gen-ai/](https://opentelemetry.io/docs/specs/semconv/gen-ai/)

### Resolved questions

* Azure infrastructure provisioning: Event Grid, Service Bus, Flex Consumption Azure Functions, Durable Task Scheduler, and Application Insights form the core infrastructure. Provisioning uses Azure infrastructure-as-code (Bicep or Terraform).
* Deployment model: Flex Consumption Azure Functions with Durable Task Scheduler backend. Migrate to the Premium plan if latency SLAs tighten, or to Container Apps if custom container requirements emerge.
* Evaluation tooling timeline: Foundry agent evaluation remains in preview. The dual-track approach uses Azure AI Evaluation SDK for online evaluation (using available preview features) and DeepEval for offline CI/CD evaluation. Reassess when Foundry agent evaluation reaches GA.

### Open questions

* MCP server inventory: which external systems require MCP servers, and do suitable servers exist or need to be built?
* Event schema standardization: what CloudEvents extensions or custom attributes should agent trigger events carry?
* Cost projections: what are the projected costs for the selected architecture at expected trigger volumes?
* Workflow versioning strategy: how should in-flight orchestrations be handled during deployment with workflow definition changes?

### Discrepancy notes

* DD-01: Architecture complexity. Six Azure services plus two evaluation tools create a significant operational surface. Each service is managed or serverless, reducing operational burden compared to self-hosted equivalents. Reassess if operational overhead exceeds expectations.
* DD-02: Python SDK maturity for Durable Functions integration. Documentation is C#-heavy for DTS-backed Agent Framework patterns. Mitigated by proof-of-concept validation of Python SDK patterns before production use.
* DD-03: Foundry evaluation preview status. Agent-specific evaluation features (IntentResolution, ToolCallAccuracy, TaskAdherence evaluators and continuous evaluation rules) are in preview without SLA. Mitigated by the dual-track approach with DeepEval as the stable offline alternative.
