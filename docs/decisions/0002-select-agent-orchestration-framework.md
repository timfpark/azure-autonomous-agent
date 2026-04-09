---
title: "Select agent orchestration framework"
description: "Choose Microsoft Agent Framework v1.0 as the orchestration layer for the autonomous agent system"
status: proposed
date: 2026-04-08
decision-makers: team
ms.topic: concept
---

## Context and Problem Statement

We are building an autonomous agent system that receives business triggers and takes actions to resolve problems. The system must use deterministic code wherever possible, falling back to LLM-driven reasoning and MCP tools when deterministic approaches are insufficient. We need an orchestration framework to coordinate these components, manage workflow state, and integrate with Azure services.

The implementation language is Python. The framework must support or integrate well with the Python ecosystem, including agent evaluation and quality measurement tools to assess agent performance over time.

## Decision Drivers

* Deterministic-first design: the framework must treat deterministic code paths as the primary execution mode, not an afterthought
* Native MCP support: the framework must integrate MCP tools for external system interactions, supporting both deterministic and LLM-selected invocation
* Trigger-based activation: the framework must support event-driven activation via webhooks, message queues, timers, and event grids
* Production readiness: observability (OpenTelemetry), checkpointing, state persistence, error recovery, and human-in-the-loop must be available
* Azure alignment: the team operates in the Azure ecosystem, and native Azure service integration reduces friction
* Maturity and risk: the framework must be GA with manageable adoption risk
* Agent evaluation: the framework should support or integrate with evaluation and quality measurement tools to assess agent performance, detect regressions, and improve outputs over time

## Considered Options

* Microsoft Agent Framework v1.0
* LangGraph (LangChain)
* Custom orchestrator
* Semantic Kernel (direct)

## Decision Outcome

Chosen option: "Microsoft Agent Framework v1.0", because it is the only evaluated framework that explicitly separates deterministic Workflows (graph-based executors with conditional edges) from LLM-driven Agents as first-class primitives. It provides native MCP support across stdio, HTTP, and WebSocket transports, first-class Azure Functions and Durable Functions integration for trigger-based activation, and production features (OpenTelemetry, checkpointing, middleware) in a single GA SDK. Microsoft Foundry integration provides evaluation and quality measurement capabilities (preview) for assessing agent performance alongside the framework's operational tooling.

### Consequences

* Good, because deterministic executors and LLM agents are composable in the same workflow graph
* Good, because native MCP support enables both deterministic and LLM-selected tool invocation without third-party adapters
* Good, because Azure Durable Functions provide checkpointing, state persistence, and scale-to-zero for trigger-based workflows
* Good, because OpenTelemetry and the Durable Task Scheduler dashboard provide observability without commercial add-ons
* Bad, because the framework reached GA only on April 3, 2026, with a limited real-world production track record
* Bad, because some features (DevUI, Agent Skills, Foundry hosted agents, evaluation) remain in preview
* Bad, because .NET SDK is more mature than Python; Python-first teams may encounter SDK gaps in early adoption
* Neutral, because migration from AutoGen or Semantic Kernel is supported but requires effort for teams on those predecessors
* Neutral, because the Python SDK is less mature than .NET but is actively catching up, and Python is our chosen implementation language

### Confirmation

Build a proof-of-concept workflow using Agent Framework with Azure Durable Functions that: (1) receives a queue trigger, (2) classifies the input deterministically, (3) routes to either a deterministic handler or an LLM agent with MCP tools, and (4) produces output. Evaluate developer experience, the operational model, and gaps in the Python SDK. Assess the framework's evaluation and observability capabilities for measuring agent quality and detecting regressions. Review framework maturity quarterly.

## Pros and Cons of the Options

### Microsoft Agent Framework v1.0

Microsoft Agent Framework is the unified successor to both Semantic Kernel and AutoGen, combining AutoGen's agent abstractions with Semantic Kernel's enterprise features. It reached v1.0 GA on April 3, 2026, with .NET and Python SDKs under the MIT license.

* Good, because the explicit design philosophy states "if you can write a function, do that instead of an agent," making deterministic-first a core principle rather than a workaround
* Good, because Workflows use typed Executors with Edges supporting switch-case routing for deterministic one-of-N flows
* Good, because native MCP support covers stdio, HTTP, and WebSocket transports with tool approval flows and OpenTelemetry trace context injection
* Good, because Azure Durable Functions provide trigger infrastructure (HTTP, queue, timer, Event Grid) with checkpointing and scale-to-zero
* Good, because multi-provider support covers Azure OpenAI, OpenAI, Anthropic, Bedrock, Gemini, and Ollama
* Good, because Microsoft Foundry integration provides evaluation and quality measurement (preview) for assessing agent performance and detecting regressions
* Bad, because GA was released only five days ago (as of 2026-04-08) with limited real-world production evidence
* Bad, because only .NET and Python SDKs are available; no Java or JavaScript SDK exists
* Bad, because several features remain in preview: DevUI, Agent Skills, AG-UI, and Foundry tool/evaluation integration

### LangGraph (LangChain)

LangGraph is a graph-based orchestration framework for building stateful, long-running agents. It uses a Pregel-inspired execution model with Python and JavaScript SDKs, backed by LangChain Inc.

* Good, because it is battle-tested in production at Klarna, Uber, and JP Morgan
* Good, because a large community provides extensive documentation and tutorials
* Good, because the flexible graph-based model supports both deterministic and LLM-driven flows
* Good, because strong durable execution is available with multiple checkpointer backends (memory, SQLite, Postgres)
* Good, because LangSmith provides evaluation, testing, and monitoring capabilities (commercial product)
* Bad, because trigger-based activation is not built-in; external infrastructure must be assembled for webhooks, queues, and timers
* Bad, because MCP support is SDK-level through community-driven adapters, not a native integration
* Bad, because the LLM-centric design paradigm means deterministic-first usage goes against the framework's primary grain
* Bad, because LangSmith observability and evaluation are paid commercial products

### Custom orchestrator

A custom workflow engine built from standard components: Azure Functions for triggers, a state machine library for routing, MCP SDK for tool integration, and direct LLM calls via the Azure OpenAI SDK.

* Good, because it provides maximum control and flexibility with deterministic behavior by nature
* Good, because there is no framework dependency churn or breaking changes to track
* Good, because direct Azure SDK integration avoids framework intermediary abstractions
* Bad, because checkpointing, error recovery, and observability must be built from scratch
* Bad, because no community-validated patterns exist, increasing the risk of subtle bugs in orchestration logic
* Bad, because the high upfront engineering effort delays delivery of business value

### Semantic Kernel (direct)

Semantic Kernel is Microsoft's established AI orchestration SDK with plugins, functions, memory, and embeddings. It includes the experimental Process Framework for event-driven workflows, with .NET, Python, and Java SDKs.

* Good, because the mature core SDK offers a rich plugin ecosystem
* Good, because enterprise features (filters, telemetry, security) are proven in production
* Good, because a Java SDK is available, which Agent Framework currently lacks
* Bad, because the Process Framework (needed for deterministic workflows) is experimental and subject to breaking changes
* Bad, because Microsoft is actively migrating investment to Agent Framework; starting on Semantic Kernel creates future migration debt
* Bad, because MCP support is limited compared to Agent Framework, requiring manual wrapping of MCP servers as native functions
* Bad, because beginning a new project on a predecessor SDK introduces long-term strategic risk as resources shift away

## More Information

### Cross-references

* [ADR-0001](0001-record-architecture-decisions.md) establishes the MADR 4.0.0 format used in this record
* [ADR-0003](0003-define-event-driven-architecture.md) defines the event-driven architecture surrounding this framework selection

### Research sources

* Framework comparison with feature matrix: `.copilot-tracking/research/subagents/2026-04-08/framework-comparison-research.md`
* Microsoft Agent Framework v1.0 deep dive: `.copilot-tracking/research/subagents/2026-04-08/microsoft-agent-framework-research.md`
* Primary research with key discoveries: `.copilot-tracking/research/2026-04-08/autonomous-agent-system-research.md`

### External references

* Microsoft Agent Framework documentation: [https://learn.microsoft.com/en-us/agent-framework/](https://learn.microsoft.com/en-us/agent-framework/)
* Agent Framework GitHub repository: [https://github.com/microsoft/agent-framework](https://github.com/microsoft/agent-framework)
* LangGraph documentation: [https://langchain-ai.github.io/langgraph/](https://langchain-ai.github.io/langgraph/)

### Resolved questions

* Implementation language: Python has been selected. The Agent Framework Python SDK is less mature than the .NET SDK but is actively progressing toward parity. All proof-of-concept work and production implementation will target Python.
* Azure infrastructure provisioning: ADR-0003 selects Event Grid, Service Bus, Flex Consumption Azure Functions, Durable Task Scheduler, and Application Insights as core infrastructure. Provisioning via infrastructure-as-code (Bicep or Terraform).
* Deployment model: ADR-0003 selects Flex Consumption Azure Functions with Durable Task Scheduler backend. Migration paths documented for Premium plan (latency SLAs) and Container Apps (custom container requirements).
* Evaluation tooling timeline: ADR-0003 selects a dual-track approach: Azure AI Evaluation SDK for online evaluation (using available preview features) and DeepEval for offline CI/CD evaluation. Reassess when Foundry agent evaluation reaches GA.

### Open questions

* MCP server inventory: which external systems require MCP servers, and do suitable servers already exist?
* Adoption risk mitigation: which Agent Framework preview features (if any) are acceptable for initial development?

### Discrepancy notes

* DD-01: Agent Framework newness risk. We proceed despite the limited production track record, mitigated by proof-of-concept validation and version pinning. Quarterly maturity reviews will reassess this decision.
