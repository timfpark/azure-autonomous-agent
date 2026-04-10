<!-- markdownlint-disable-file -->
# Implementation Details: Architecture Decision Records for Agent System

## Context Reference

Sources: .copilot-tracking/research/2026-04-08/autonomous-agent-system-research.md, .copilot-tracking/research/subagents/2026-04-08/adr-conventions-research.md, .copilot-tracking/research/subagents/2026-04-08/microsoft-agent-framework-research.md, .copilot-tracking/research/subagents/2026-04-08/framework-comparison-research.md, .copilot-tracking/research/subagents/2026-04-08/agent-architecture-patterns-research.md, .copilot-tracking/research/subagents/2026-04-08/mcp-tools-integration-research.md

## Implementation Phase 1: Establish ADR conventions

<!-- parallelizable: false -->

### Step 1.1: Create meta-ADR `docs/decisions/0001-record-architecture-decisions.md`

Create the first ADR documenting the decision to use MADR 4.0.0 format for architecture decision records. This meta-ADR establishes the convention for all subsequent ADRs in the project.

Files:

* docs/decisions/0001-record-architecture-decisions.md — new file

Content specification:

* YAML frontmatter: `title: "Record architecture decisions"`, `description: "Adopt MADR format for documenting architecture decisions"`, `status: accepted`, `date: 2026-04-08`, `decision-makers: team` (placeholder)
* No H1 heading (frontmatter has title per markdown.instructions.md MD025/MD041)
* Context: greenfield project, need to capture decisions for future reference, multiple stakeholders
* Decision drivers: structured options comparison, version-controlled with code, machine-readable metadata, industry adoption
* Considered options: (1) MADR 4.0.0, (2) Nygard minimal template, (3) No formal ADRs
* Decision outcome: MADR 4.0.0 because it provides structured options analysis with YAML metadata
* Consequences: Good — consistent format, tooling support, structured comparison. Bad — overhead per decision, learning curve for team
* Confirmation: all subsequent ADRs follow this format; periodic review of ADR utility
* More Information: link to MADR 4.0.0 spec, Nygard blog post

Success criteria:

* File exists with valid YAML frontmatter
* Follows MADR 4.0.0 section structure
* Passes markdownlint checks

Context references:

* .copilot-tracking/research/subagents/2026-04-08/adr-conventions-research.md (Lines 1-50) — MADR vs Nygard comparison
* .copilot-tracking/research/subagents/2026-04-08/adr-conventions-research.md (Lines 230-275) — Template A and Template B

Dependencies:

* None — first file created

## Implementation Phase 2: Create framework selection ADR

<!-- parallelizable: true -->

### Step 2.1: Create `docs/decisions/0002-select-agent-orchestration-framework.md`

Create the framework selection ADR documenting the decision to use Microsoft Agent Framework v1.0 as the orchestration layer for the autonomous agent system.

Files:

* docs/decisions/0002-select-agent-orchestration-framework.md — new file

Content specification:

* YAML frontmatter: `title: "Select agent orchestration framework"`, `description: "Choose Microsoft Agent Framework v1.0 as the orchestration layer for the autonomous agent system"`, `status: proposed`, `date: 2026-04-08`, `decision-makers: team` (placeholder)
* No H1 heading (frontmatter has title per markdown.instructions.md)

**Context and Problem Statement section:**

We are building an autonomous agent system that, based on business triggers, takes actions to resolve problems. The system must use deterministic code wherever possible, falling back to LLM-driven reasoning and MCP tools when deterministic approaches are insufficient. We need an orchestration framework to coordinate these components.

**Decision Drivers:**

* Deterministic-first design: the framework must treat deterministic code paths as the primary execution mode, not an afterthought
* Native MCP support: the framework must integrate MCP tools for external system interactions (both deterministic and LLM-selected invocation)
* Trigger-based activation: the framework must support event-driven activation via webhooks, message queues, timers, and event grids
* Production readiness: observability (OpenTelemetry), checkpointing, state persistence, error recovery, and human-in-the-loop must be available
* Azure alignment: the team operates in the Azure ecosystem; native Azure service integration reduces friction
* Maturity and risk: the framework must be GA with manageable adoption risk

**Considered Options:**

1. Microsoft Agent Framework v1.0
2. LangGraph (LangChain)
3. Custom orchestrator
4. Semantic Kernel (direct)

**Decision Outcome:**

Chosen option: "Microsoft Agent Framework v1.0", because it is the only evaluated framework that explicitly separates deterministic Workflows (graph-based executors + conditional edges) from LLM-driven Agents as first-class primitives. It provides native MCP support (stdio, HTTP, WebSocket), first-class Azure Functions/Durable Functions integration for trigger-based activation, and production features (OpenTelemetry, checkpointing, middleware) in a single GA SDK.

**Consequences:**

* Good, because deterministic executors and LLM agents are composable in the same workflow graph
* Good, because native MCP support enables both deterministic and LLM-selected tool invocation without third-party adapters
* Good, because Azure Durable Functions provide checkpointing, state persistence, and scale-to-zero for trigger-based workflows
* Good, because OpenTelemetry and Durable Task Scheduler dashboard provide observability without commercial add-ons
* Bad, because the framework reached GA only on April 3, 2026, with limited real-world production track record
* Bad, because some features (DevUI, Agent Skills, Foundry hosted agents) remain in preview
* Bad, because .NET SDK is more mature than Python; Python-first teams may encounter SDK gaps
* Neutral, because migration from AutoGen or Semantic Kernel is supported but requires effort for teams on those predecessors

**Confirmation:**

Build a proof-of-concept workflow using Agent Framework + Azure Durable Functions that: (1) receives a queue trigger, (2) classifies the input deterministically, (3) routes to either a deterministic handler or an LLM agent with MCP tools, (4) produces output. Evaluate DX, operational model, and gaps. Review framework maturity quarterly.

**Pros and Cons of the Options:**

For each framework, document evidence-based pros/cons using data from framework-comparison-research.md with the feature comparison matrix:

Source data for the feature comparison matrix:

* .copilot-tracking/research/subagents/2026-04-08/framework-comparison-research.md (Lines 200-250) — full comparison matrix
* .copilot-tracking/research/subagents/2026-04-08/microsoft-agent-framework-research.md (Lines 400-460) — cross-framework feature table

Agent Framework pros/cons:

* Good, because explicit "if you can write a function, do that instead of an agent" design philosophy
* Good, because Workflows use typed Executors + Edges with switch-case routing for deterministic flows
* Good, because native MCP support covers stdio, HTTP, and WebSocket transports with tool approval flows
* Good, because Azure Durable Functions provide trigger infrastructure (HTTP, queue, timer, Event Grid) with checkpointing
* Good, because multi-provider support covers Azure OpenAI, OpenAI, Anthropic, Bedrock, Gemini, Ollama
* Bad, because GA only 5 days (as of 2026-04-08); limited real-world production track record
* Bad, because only .NET and Python; no Java or JavaScript SDK
* Bad, because several features remain in preview (DevUI, Agent Skills, AG-UI, Foundry integration)

LangGraph pros/cons:

* Good, because battle-tested in production at Klarna, Uber, JP Morgan
* Good, because large community with extensive documentation
* Good, because flexible graph-based model supports both deterministic and LLM flows
* Good, because strong durable execution with multiple checkpointer backends
* Bad, because trigger-based activation not built-in; requires external infrastructure
* Bad, because MCP support is SDK-level, not native; community-driven adapters
* Bad, because LLM-centric design paradigm; deterministic-first goes against the grain
* Bad, because LangSmith observability is a paid commercial product

Custom orchestrator pros/cons:

* Good, because maximum control and flexibility; deterministic by nature
* Good, because no framework dependency churn or breaking changes
* Good, because direct Azure SDK integration without framework intermediary
* Bad, because must build checkpointing, error recovery, observability from scratch
* Bad, because no community-validated patterns; higher risk of subtle bugs
* Bad, because high upfront engineering effort

Semantic Kernel pros/cons:

* Good, because mature core SDK with rich plugin ecosystem
* Good, because enterprise features (filters, telemetry, security) are proven
* Good, because Java SDK available (Agent Framework lacks Java)
* Bad, because Process Framework (needed for workflows) is experimental
* Bad, because being superseded by Agent Framework; resources shifting
* Bad, because MCP support is limited compared to Agent Framework
* Bad, because starting new projects on SK creates migration debt

**More Information:**

Link to research documents, Agent Framework documentation, framework comparison. Reference ADR-0001. Note open questions (language choice, Azure infrastructure, deployment model, MCP server inventory, timeline).

Discrepancy references:

* DD-01: Agent Framework newness risk (plan proceeds despite limited production track record; mitigated by PoC and version pinning)

Success criteria:

* All four frameworks evaluated with evidence-based pros/cons
* Decision outcome traces to decision drivers
* Confirmation section defines a concrete validation strategy
* Open questions documented in More Information

Context references:

* .copilot-tracking/research/subagents/2026-04-08/framework-comparison-research.md (Lines 1-450) — full framework comparison
* .copilot-tracking/research/subagents/2026-04-08/microsoft-agent-framework-research.md (Lines 1-600) — Agent Framework deep dive
* .copilot-tracking/research/2026-04-08/autonomous-agent-system-research.md (Lines 140-180) — key discovery #2 on Agent Framework fit

Dependencies:

* Step 1.1 completion (ADR-0001 establishes the format convention)

## Implementation Phase 3: Create architecture ADR

<!-- parallelizable: true -->

### Step 3.1: Create `docs/decisions/0003-deterministic-first-agent-architecture.md`

Create the architecture ADR documenting the deterministic-first workflow architecture with MCP tools and skills layer.

Files:

* docs/decisions/0003-deterministic-first-agent-architecture.md — new file

Content specification:

* YAML frontmatter: `title: "Adopt deterministic-first agent architecture"`, `description: "Design a four-layer autonomous agent system using deterministic workflows with LLM agent fallback, MCP tools, and progressive skill disclosure"`, `status: proposed`, `date: 2026-04-08`, `decision-makers: team` (placeholder)
* No H1 heading (frontmatter has title per markdown.instructions.md)

**Context and Problem Statement section:**

We need an architecture for an autonomous agent system that receives business triggers and resolves problems without human intervention. The system must prioritize deterministic code for predictability and cost control, escalating to LLM reasoning only when inputs are ambiguous or require dynamic multi-step reasoning. External system integrations use MCP (Model Context Protocol) tools. The orchestration framework is Microsoft Agent Framework v1.0 (see ADR-0002).

**Decision Drivers:**

* Predictability and cost: deterministic code paths are cheaper, faster, and produce consistent outputs
* Reliability: trigger-based systems must handle failures gracefully with checkpointing and retry
* Extensibility: new business problems and external integrations should be addable without modifying the core workflow
* Observability: every execution path (deterministic or agentic) must be traceable end-to-end
* Testability: deterministic components must be unit-testable; agentic components must have evaluation criteria
* Context efficiency: the system must support many skills and tools without exhausting LLM context windows

**Considered Options:**

1. Deterministic-first four-layer architecture (trigger → workflow → tools/skills → output)
2. Agent-first architecture (LLM agent drives all decisions with tool access)
3. Pure deterministic pipeline (no LLM involvement)

**Decision Outcome:**

Chosen option: "Deterministic-first four-layer architecture", because it maximizes predictability and cost efficiency for known patterns while preserving the ability to handle novel or complex inputs through LLM agents. The four layers (trigger, workflow engine, tool/skill, cross-cutting) provide clear separation of concerns and independently testable components.

**Consequences:**

* Good, because known business patterns are handled by fast, cheap, testable deterministic code
* Good, because LLM usage is scoped to genuinely complex cases, controlling cost and reducing error surface
* Good, because MCP tools are callable both deterministically (for known operations) and via LLM (for ambiguous cases)
* Good, because progressive skill disclosure prevents context window saturation while supporting many domain skills
* Good, because checkpointing at every executor boundary enables recovery from failures
* Bad, because maintaining both deterministic and agentic code paths increases system complexity
* Bad, because the classification step must be accurate; misrouting can send simple cases to the expensive LLM path
* Bad, because new business patterns require a decision about deterministic handler vs. agent capability
* Neutral, because the architecture depends on Microsoft Agent Framework v1.0 (see ADR-0002 for framework risk)

**Confirmation:**

Implement the PoC from ADR-0002 confirmation using this four-layer architecture. Measure: (1) percentage of triggers resolved deterministically vs. by LLM, (2) cost per resolution, (3) mean time to resolution, (4) classification accuracy. Review architecture quarterly against these metrics.

**Pros and Cons of the Options:**

Option 1: Deterministic-first four-layer architecture

Describe the four layers:
1. Trigger layer: Azure Functions (HTTP, queue, timer, Event Grid) activate the workflow
2. Workflow engine: Agent Framework Workflows with deterministic executors for parsing, classification, and known-pattern handling; LLM agent executor (Plan-and-Execute) for complex/ambiguous cases; conditional edges for deterministic routing
3. Tool and skill layer: MCP tools for external integrations (deterministic call_tool() or LLM-selected); Skills with progressive disclosure for domain knowledge; Function tools for validators, transformers, formatters
4. Cross-cutting: OpenTelemetry + DTS Dashboard for observability; Durable Functions for checkpointing; middleware for safety/logging; Entra ID for identity

Include the execution flow description: trigger → parse/classify (deterministic) → conditional edge (switch-case, deterministic) → deterministic handler OR LLM agent → validate/output (deterministic)

Key design principles:
1. Deterministic by default: every executor starts as pure code; add LLM only when measurably better
2. Classification as gatekeeper: first executor classifies and routes deterministically
3. Programmatic gates between steps: validate LLM outputs with deterministic code before proceeding
4. MCP for external integrations: all external system interactions via MCP, callable both ways
5. Skills for domain knowledge: progressive disclosure pattern prevents context bloat
6. Checkpoint everything: Durable Functions checkpointing at every executor boundary

Pros:
* Good, because deterministic handlers are unit-testable, fast, and predictable
* Good, because LLM agents are isolated to specific executors, limiting blast radius
* Good, because MCP tools provide a standardized, reusable integration layer
* Good, because Plan-and-Execute reasoning is faster and cheaper than ReAct for multi-step tasks
* Good, because progressive skill disclosure scales to many domain skills without context degradation
* Neutral, because classification accuracy directly affects cost efficiency (tunable)
* Bad, because maintaining two execution modes (deterministic and agentic) adds complexity
* Bad, because deterministic handlers require upfront analysis of business patterns

Option 2: Agent-first architecture

An LLM agent is the primary decision-maker for all triggers. The agent has access to all tools and skills, decides what to do for every input.

Pros:
* Good, because simpler architecture with a single execution mode
* Good, because handles novel inputs without explicit routing logic
* Good, because faster to build initially (no classification or deterministic handlers needed)
* Bad, because every trigger invokes the LLM, increasing cost significantly
* Bad, because LLM reasoning introduces non-determinism on inputs that could be handled deterministically
* Bad, because context window fills quickly with many tools and skills
* Bad, because harder to unit-test LLM-driven flows
* Bad, because error compounding in multi-step LLM reasoning reduces reliability

Option 3: Pure deterministic pipeline

No LLM involvement. All business patterns are pre-coded as deterministic handlers. Unknown inputs are rejected or queued for human review.

Pros:
* Good, because fully predictable, testable, and cheap to run
* Good, because no LLM API dependency or costs
* Good, because standard software engineering practices apply
* Bad, because cannot handle novel or ambiguous inputs
* Bad, because every new business pattern requires code changes and deployment
* Bad, because loses the ability to reason over unstructured text
* Bad, because human review queue creates a bottleneck for complex cases

**More Information:**

Include architecture diagram reference from primary research document. Link to research documents for pattern evidence. Reference ADR-0001 (format) and ADR-0002 (framework selection). Link to Anthropic "Building effective agents" for deterministic-first principles. Link to LLMCompiler and Plan-and-Execute research papers for reasoning pattern evidence.

Document open questions: language choice (.NET vs Python), deployment model (self-hosted vs Foundry), MCP server inventory, classification approach (rule-based vs lightweight ML).

Discrepancy references:

* DR-01: Testing strategies for non-deterministic agent behaviors not yet researched
* DD-01: Agent Framework newness risk carries through from ADR-0002

Success criteria:

* All three architecture options evaluated with evidence-based pros/cons
* Four-layer architecture described with clear layer responsibilities
* Key design principles documented with rationale
* Confirmation section defines measurable success metrics
* Cross-references to ADR-0001 and ADR-0002

Context references:

* .copilot-tracking/research/2026-04-08/autonomous-agent-system-research.md (Lines 100-300) — architecture reference, execution flow, implementation details
* .copilot-tracking/research/subagents/2026-04-08/agent-architecture-patterns-research.md (Lines 1-150) — deterministic-first decision framework, hybrid architecture pattern
* .copilot-tracking/research/subagents/2026-04-08/agent-architecture-patterns-research.md (Lines 200-400) — orchestration patterns, reasoning patterns comparison
* .copilot-tracking/research/subagents/2026-04-08/mcp-tools-integration-research.md (Lines 200-400) — deterministic MCP invocation, MCP vs native tool calling
* .copilot-tracking/research/subagents/2026-04-08/agent-architecture-patterns-research.md (Lines 500-650) — reliability patterns, state management

Dependencies:

* Step 1.1 completion (ADR-0001 establishes format)
* Step 2.1 completion (ADR-0002 establishes framework choice referenced in context)

## Implementation Phase 4: Validation

<!-- parallelizable: false -->

### Step 4.1: Verify ADR format compliance

Verify all three files exist and conform to MADR 4.0.0 format:

* YAML frontmatter with required fields (title, description, status, date, decision-makers)
* No H1 heading when frontmatter contains title
* MADR section structure (Context and Problem Statement, Decision Drivers, Considered Options, Decision Outcome, Consequences, Confirmation, Pros and Cons, More Information)
* Proper heading hierarchy (no skipped levels)

Validation commands:

* Visual inspection of file structure
* Verify frontmatter fields present

### Step 4.2: Verify cross-references

Check that ADR cross-references are accurate:

* ADR-0002 More Information references ADR-0001
* ADR-0003 More Information references ADR-0001 and ADR-0002
* ADR-0003 Context references ADR-0002 for framework decision

### Step 4.3: Verify evidence traceability

Confirm each decision driver and pros/cons claim can be traced to a specific research document finding.

### Step 4.4: Fix minor validation issues

Iterate on formatting errors, missing sections, or broken cross-references.

### Step 4.5: Report blocking issues

If validation reveals issues requiring additional research (e.g., missing evidence for a claim), document and report rather than fabricating content.

## Dependencies

* Research documents in .copilot-tracking/research/ (all completed)
* hve-core markdown and writing style instructions

## Success Criteria

* Three ADR files in docs/decisions/ following MADR 4.0.0 format
* ADR-0002 documents framework selection with 4 alternatives and evidence-based evaluation
* ADR-0003 documents four-layer architecture with 3 alternatives and design principles
* All files have valid YAML frontmatter
* Cross-references between ADRs are correct
* Writing style follows hve-core conventions (no em dashes, no bolded-prefix lists, no hedging)
