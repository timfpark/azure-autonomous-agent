<!-- markdownlint-disable-file -->
# Task Research: Autonomous Agent System Architecture

Design the high-level architecture for an autonomous agent system that, based on a trigger, takes actions to resolve a particular business problem. The system should utilize deterministic code wherever possible, drawing on a set of skills and MCP tools where deterministic approaches are insufficient, to produce output autonomously. Evaluate Microsoft Agent Framework as a potential orchestrator.

## Task Implementation Requests

* Define the high-level architecture for a trigger-based autonomous agent system
* Evaluate Microsoft Agent Framework (v1.0 GA, April 3 2026) as the orchestration layer
* Design a pattern that prioritizes deterministic code paths, falling back to LLM-driven skills and MCP tools
* Identify the right mix of deterministic vs. agentic components
* Recommend an implementation approach with concrete examples

## Scope and Success Criteria

* Scope: High-level system architecture, orchestration framework selection, integration patterns for deterministic code + LLM skills + MCP tools. Excludes specific business domain logic.
* Assumptions:
  * The system will run in a cloud environment (likely Azure)
  * Python or .NET are acceptable implementation languages
  * The system needs to be production-grade (observable, testable, reliable)
  * MCP (Model Context Protocol) tools are a requirement for external integrations
* Success Criteria:
  * Clear architectural pattern identified for trigger → reasoning → action → output flow
  * Microsoft Agent Framework evaluated with evidence-based recommendation
  * Deterministic-first pattern documented with fallback to agentic reasoning
  * At least 3 alternative approaches evaluated
  * Concrete examples and references provided

## Outline

1. Key Discoveries (Architecture Patterns, Framework Analysis, MCP Integration)
2. Technical Scenario: Selected Approach (Microsoft Agent Framework)
3. Technical Scenario: Architecture Reference
4. Considered Alternatives (LangGraph, Custom Orchestrator, Semantic Kernel)
5. Open Questions and Next Steps

## Research Executed

### File Analysis

* No existing codebase — greenfield project
* docs/decisions/ — empty, available for architecture decision records
* docs/design/ — empty, available for design documents

### External Research

* **Microsoft Agent Framework**: Fetched and analyzed learn.microsoft.com/en-us/agent-framework/, devblogs.microsoft.com, GitHub repo
  * Findings: v1.0 GA April 3, 2026. Unified successor to Semantic Kernel + AutoGen. Native MCP, graph-based Workflows, multi-agent orchestration.
  * Source: .copilot-tracking/research/subagents/2026-04-08/microsoft-agent-framework-research.md
* **Agent Architecture Patterns**: Fetched and analyzed Anthropic "Building effective agents", LangGraph docs, LlamaIndex Workflows, academic papers
  * Findings: 8 orchestration patterns documented. Deterministic-first decision framework. Plan-and-Execute outperforms ReAct for multi-step tasks.
  * Source: .copilot-tracking/research/subagents/2026-04-08/agent-architecture-patterns-research.md
* **MCP Tools & Integration**: Fetched and analyzed modelcontextprotocol.io, spec, SDKs (Python, TypeScript, C#)
  * Findings: Production-ready standard (111+ clients). Three official SDKs. Tools are deterministically callable (JSON-RPC 2.0). C# SDK bridges to Microsoft.Extensions.AI.
  * Source: .copilot-tracking/research/subagents/2026-04-08/mcp-tools-integration-research.md
* **Framework Comparison**: Evaluated Agent Framework vs LangGraph vs Custom vs Semantic Kernel
  * Findings: Agent Framework strongest fit for deterministic-first, trigger-based systems with MCP. LangGraph strong second for Python-only/cloud-agnostic teams.
  * Source: .copilot-tracking/research/subagents/2026-04-08/framework-comparison-research.md

### Project Conventions

* No existing conventions — greenfield project

---

## Key Discoveries

### 1. Deterministic-First Is a Design Philosophy, Not a Limitation

The strongest finding across all research sources is a converging consensus: **start with deterministic code and add LLM reasoning only where it measurably improves outcomes**.

Anthropic's "Building effective agents" guide draws the key distinction:

- **Workflows**: LLMs and tools orchestrated through predefined code paths. Predictable, lower cost.
- **Agents**: LLMs dynamically direct their own processes and tool usage. Flexible, higher cost, potential for compounding errors.

> "We recommend finding the simplest solution possible, and only increasing complexity when needed."

Microsoft Agent Framework v1.0 codifies this as a first-class principle:

> "If you can write a function to handle the task, do that instead of using an AI agent."

**Decision Framework — When to use LLM vs. deterministic code:**

| Scenario | Approach |
|---|---|
| Steps are known and fixed at design time | Deterministic workflow |
| Input requires classification before processing | Deterministic classifier (or lightweight LLM) → route to handler |
| Task requires understanding unstructured text | LLM agent |
| Task requires dynamic, multi-step reasoning | LLM agent with Plan-and-Execute pattern |
| Output can be validated programmatically | Deterministic gate after LLM step |
| External system interaction with known API | Deterministic MCP tool call |
| External system interaction requiring judgment | LLM-selected MCP tool call |

### 2. Microsoft Agent Framework v1.0 Is a Strong Fit

Microsoft Agent Framework reached v1.0 GA on April 3, 2026. It is the **unified successor** to both Semantic Kernel and AutoGen, combining AutoGen's agent abstractions with SK's enterprise features.

**Why it fits this use case:**

* **Explicit deterministic/agentic separation**: Workflows (graph-based, deterministic) vs. Agents (LLM-driven) are distinct primitives. Executors in workflows can be pure code OR AI agents.
* **Native MCP support**: Agents can consume MCP servers (stdio, HTTP, WebSocket) and be exposed as MCP tools. Tool discovery, approval flows, and OpenTelemetry tracing are built-in.
* **Azure Functions integration**: Durable Functions for trigger-based activation (HTTP, queue, timer, Event Grid). Checkpointing, state persistence, and scale-to-zero out of the box.
* **Production features**: OpenTelemetry, middleware pipeline, content safety, checkpointing, human-in-the-loop with zero-cost waiting.
* **Multi-provider support**: Azure OpenAI, OpenAI, Anthropic, Bedrock, Gemini, Ollama — any `IChatClient` works.

**Key limitation**: GA only since April 3, 2026 — limited real-world production track record. Mitigate by using only GA features on critical paths and pinning package versions.

### 3. MCP Tools Are Deterministically Callable

A critical discovery: **MCP tools do not require an LLM to invoke**. The protocol is pure JSON-RPC 2.0. Any code can call `tools/call` directly. This enables a hybrid pattern where deterministic code invokes MCP tools for known operations, and LLMs select MCP tools only for ambiguous cases.

Three official SDKs exist: Python (`mcp`), TypeScript (`@modelcontextprotocol/server`), and C# (`ModelContextProtocol`). The C# SDK uniquely bridges to `Microsoft.Extensions.AI` — `McpClientTool` extends `AIFunction`, enabling seamless use both programmatically and via `IChatClient`.

### 4. Plan-and-Execute Outperforms ReAct for Business Tasks

For multi-step business problem solving, **Plan-and-Execute** reasoning outperforms simple ReAct loops:

- Faster (avoids LLM call per action)
- Cheaper (smaller models for execution steps)
- Better quality (explicit full-task reasoning upfront)
- LLMCompiler variant adds parallel execution for 3.6× speedup

### 5. Progressive Skill Disclosure Solves Context Bloat

The "Skills pattern" (from LangChain Deep Agents) loads lightweight skill descriptions into context and fetches full instructions only when needed. This prevents context window saturation and enables a large skill library without performance degradation.

---

## Technical Scenarios

### Scenario: Trigger-Based Autonomous Agent System

**Description**: An autonomous system that receives business triggers, resolves them using deterministic logic where possible and LLM reasoning where necessary, leveraging MCP tools for external integrations, and produces output without human intervention.

**Requirements:**

* Event-driven activation (webhooks, queues, schedules)
* Deterministic processing for known patterns
* LLM fallback for ambiguous or unstructured inputs
* MCP tools for external system integration
* Checkpointing for reliability
* Observability and audit trail
* Human-in-the-loop for critical decisions

**Preferred Approach: Microsoft Agent Framework v1.0 with Deterministic-First Workflow Architecture**

### Architecture Reference

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│                    AUTONOMOUS AGENT SYSTEM                                   │
│                                                                              │
│  ┌────────────────────────────────────────────────────────────────────────┐  │
│  │  TRIGGER LAYER (Azure Functions)                                       │  │
│  │  ┌─────────┐ ┌──────────┐ ┌──────────┐ ┌────────────┐                │  │
│  │  │  HTTP   │ │  Queue   │ │  Timer   │ │ Event Grid │                │  │
│  │  │ webhook │ │ message  │ │ schedule │ │   event    │                │  │
│  │  └────┬────┘ └────┬─────┘ └────┬─────┘ └─────┬──────┘                │  │
│  │       └───────────┴────────────┴──────────────┘                       │  │
│  └───────────────────────────┬────────────────────────────────────────────┘  │
│                              ▼                                               │
│  ┌────────────────────────────────────────────────────────────────────────┐  │
│  │  WORKFLOW ENGINE (Agent Framework Workflows + Durable Functions)       │  │
│  │                                                                        │  │
│  │  ┌──────────────┐    ┌─────────────────┐    ┌──────────────────┐      │  │
│  │  │  Executor 1  │    │  Conditional     │    │   Executor 2     │      │  │
│  │  │  PARSE &     │───►│  Edge            │───►│   DETERMINISTIC  │      │  │
│  │  │  CLASSIFY    │    │  (switch-case)   │    │   HANDLER        │      │  │
│  │  │  (code only) │    │  (code only)     │    │   (code only)    │      │  │
│  │  └──────────────┘    └────────┬─────────┘    └──────────────────┘      │  │
│  │                               │                                        │  │
│  │                               │ (only when classification = "complex") │  │
│  │                               ▼                                        │  │
│  │                     ┌──────────────────┐                               │  │
│  │                     │   Executor 3     │                               │  │
│  │                     │   LLM AGENT      │                               │  │
│  │                     │   (Plan & Exec)  │                               │  │
│  │                     │   + MCP Tools    │                               │  │
│  │                     └────────┬─────────┘                               │  │
│  │                              │                                         │  │
│  │                              ▼                                         │  │
│  │                     ┌──────────────────┐                               │  │
│  │                     │   Executor 4     │                               │  │
│  │                     │   VALIDATE &     │                               │  │
│  │                     │   OUTPUT         │                               │  │
│  │                     │   (code only)    │                               │  │
│  │                     └──────────────────┘                               │  │
│  │                                                                        │  │
│  │  Checkpointing at every executor boundary                              │  │
│  │  Human-in-the-loop via WaitForExternalEvent                            │  │
│  └────────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
│  ┌────────────────────────────────────────────────────────────────────────┐  │
│  │  TOOL & SKILL LAYER                                                    │  │
│  │                                                                        │  │
│  │  ┌──────────────────┐  ┌──────────────────┐  ┌─────────────────────┐  │  │
│  │  │  MCP Tools       │  │  Skills           │  │  Function Tools     │  │  │
│  │  │  (external)      │  │  (progressive     │  │  (inline code)      │  │  │
│  │  │                  │  │   disclosure)     │  │                     │  │  │
│  │  │  • Deterministic │  │  • Description →  │  │  • Validators       │  │  │
│  │  │    call_tool()   │  │    load on demand │  │  • Transformers     │  │  │
│  │  │  • LLM-selected  │  │  • Domain skills  │  │  • Formatters       │  │  │
│  │  │    via agent     │  │  • Reusable       │  │  • Business rules   │  │  │
│  │  └──────────────────┘  └──────────────────┘  └─────────────────────┘  │  │
│  └────────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
│  ┌────────────────────────────────────────────────────────────────────────┐  │
│  │  CROSS-CUTTING CONCERNS                                                │  │
│  │                                                                        │  │
│  │  Observability (OTel + DTS Dashboard)  │  Middleware (safety, logging) │  │
│  │  State Management (Durable Functions)  │  Error Handling (retry, DLQ)  │  │
│  │  Audit Trail (event log)               │  Identity (Entra ID)          │  │
│  └────────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```

### Execution Flow

```mermaid
flowchart TD
    T[Business Trigger] --> P[Executor 1: Parse & Classify<br/>deterministic code]
    P --> R{Conditional Edge<br/>switch-case routing}
    R -->|known pattern| D[Executor 2: Deterministic Handler<br/>rules, templates, lookups]
    R -->|complex/ambiguous| A[Executor 3: LLM Agent<br/>Plan-and-Execute reasoning]
    A --> MCP[MCP Tools<br/>external integrations]
    A --> SK[Skills<br/>domain capabilities]
    D --> V[Executor 4: Validate & Output<br/>deterministic code]
    MCP --> V
    SK --> V
    V --> O[Output]

    style P fill:#2d5016,color:#fff
    style R fill:#2d5016,color:#fff
    style D fill:#2d5016,color:#fff
    style V fill:#2d5016,color:#fff
    style A fill:#4a1942,color:#fff
    style MCP fill:#1a3a5c,color:#fff
    style SK fill:#1a3a5c,color:#fff
```

Green = deterministic code. Purple = LLM-driven. Blue = external tools/skills.

### Implementation Details

**1. Trigger Layer** — Azure Functions with Durable Functions extension:

```python
# Azure Function trigger → Durable Functions orchestration
import azure.functions as func
import azure.durable_functions as df

app = func.FunctionApp()

@app.queue_trigger(arg_name="msg", queue_name="business-events")
@df.durable_client_input(client_name="client")
async def trigger_handler(msg: func.QueueMessage, client: df.DurableOrchestrationClient):
    event_data = msg.get_json()
    instance_id = await client.start_new("resolve_business_problem", client_input=event_data)
```

**2. Workflow Definition** — Agent Framework Workflow with deterministic executors:

```python
from agent_framework import Agent
from agent_framework.workflows import WorkflowBuilder

# Pure code executor — no LLM involved
def parse_and_classify(input_data: dict) -> dict:
    """Deterministic classification of the business event."""
    event_type = input_data.get("type")
    if event_type in KNOWN_PATTERNS:
        return {"route": "deterministic", "handler": KNOWN_PATTERNS[event_type], "data": input_data}
    return {"route": "agent", "data": input_data}

# Pure code executor — deterministic resolution
def deterministic_handler(classified: dict) -> dict:
    """Handle known patterns with rules, templates, lookups."""
    handler_fn = classified["handler"]
    return handler_fn(classified["data"])

# LLM agent executor — only for complex/ambiguous cases
agent = Agent(
    client=chat_client,
    name="ProblemResolver",
    instructions="You resolve business problems step by step...",
    tools=[*mcp_tools, *skill_tools],  # MCP + skills available
)

# Compose the workflow
workflow = (
    WorkflowBuilder()
    .add_executor("classify", parse_and_classify)
    .add_executor("deterministic", deterministic_handler)
    .add_executor("agent", agent)
    .add_executor("validate", validate_and_output)
    .add_edge("classify", "deterministic", condition=lambda msg: msg["route"] == "deterministic")
    .add_edge("classify", "agent", condition=lambda msg: msg["route"] == "agent")
    .add_edge("deterministic", "validate")
    .add_edge("agent", "validate")
    .build()
)
```

**3. MCP Tool Integration** — Deterministic + LLM-selected:

```python
from mcp.client.stdio import stdio_client
from mcp import ClientSession, StdioServerParameters

# Deterministic MCP call — no LLM decision needed
async def get_customer_data(customer_id: str) -> dict:
    server_params = StdioServerParameters(command="python", args=["crm_mcp_server.py"])
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool("get_customer", arguments={"id": customer_id})
            return result

# LLM-selected MCP tools — agent decides which tool to use
from agent_framework._mcp import MCPStdioTool

crm_tools = MCPStdioTool(command="python", args=["crm_mcp_server.py"])
await crm_tools.load_tools()  # Discover available tools

agent = Agent(
    client=chat_client,
    instructions="Resolve the customer issue using available tools...",
    tools=crm_tools.tools,  # LLM selects from discovered tools
)
```

**4. Skills Layer** — Progressive disclosure pattern:

```python
SKILL_REGISTRY = {
    "refund-processing": {
        "description": "Process customer refunds across payment systems",
        "skill_path": "skills/refund-processing/SKILL.md",
    },
    "order-investigation": {
        "description": "Investigate order issues and determine resolution",
        "skill_path": "skills/order-investigation/SKILL.md",
    },
}

# Lightweight descriptions included in agent context
# Full SKILL.md loaded only when agent selects the skill
```

### Key Design Principles

1. **Deterministic by default**: Every executor starts as pure code. Only introduce an LLM agent when the task cannot be solved deterministically.
2. **Classification as gatekeeper**: The first executor classifies the input and routes deterministically. Only unrecognized or complex patterns go to the LLM agent.
3. **Programmatic gates between steps**: Validate LLM outputs with deterministic code before proceeding.
4. **MCP for external integrations**: Use MCP tools for all external system interactions — callable both deterministically and via LLM.
5. **Skills for domain knowledge**: Package domain expertise as skills with progressive disclosure.
6. **Checkpoint everything**: Use Durable Functions checkpointing at every executor boundary for reliability.

#### Considered Alternatives

### Alternative A: LangGraph

**Summary**: Graph-based state machine framework from LangChain. Mature, widely deployed (Klarna, Uber, JP Morgan). Python-first.

**Why not selected**:

- Trigger-based activation must be built externally — no native Azure Functions integration
- MCP support exists but is not as deeply integrated (community-driven adapters)
- Primary design paradigm is LLM-agent-centric; deterministic-first requires going against the grain
- LangSmith observability is a paid commercial product
- LangChain dependency ecosystem adds complexity and potential churn

**When to prefer LangGraph instead**:

- Python-only team with no Azure investment
- Cloud-agnostic requirement (AWS, GCP)
- Need for a battle-tested framework with extensive production track record
- Team already experienced with LangChain ecosystem

| Criterion | Agent Framework v1.0 | LangGraph |
|---|---|---|
| Deterministic-first | Explicit design philosophy | Supported but not primary |
| MCP integration | Native, deep | SDK-level, community adapters |
| Trigger support | Azure Functions native | Must build externally |
| Observability | OTel + DTS Dashboard (free) | LangSmith (commercial) |
| Checkpointing | Built-in, durable | Multiple backends |
| Maturity | GA April 2026 (new) | Battle-tested |
| Community | New, Microsoft-backed | Large, active |

### Alternative B: Custom Orchestrator

**Summary**: Build a custom workflow engine with FastAPI/Azure Functions + state machine + MCP SDK + direct LLM calls.

**Why not selected**:

- Must re-implement checkpointing, error recovery, observability, and state management
- No community-validated patterns — higher risk of subtle bugs
- Higher upfront engineering effort with no clear advantage over Agent Framework
- Harder to onboard new team members

**When to prefer a custom orchestrator**:

- Very unusual requirements that no framework satisfies
- Team has deep experience building workflow engines
- Need for absolute control over every abstraction layer

### Alternative C: Semantic Kernel (Direct)

**Summary**: Established AI orchestration SDK with plugins, functions, and experimental Process Framework.

**Why not selected**:

- Process Framework (needed for workflows) is experimental — breaking changes likely
- Being actively superseded by Agent Framework; Microsoft's resources are shifting
- MCP support is limited compared to Agent Framework
- Starting new projects on SK creates migration debt

**When to prefer Semantic Kernel**:

- Team already has a large Semantic Kernel codebase
- Need for Java SDK (Agent Framework only supports .NET and Python)
- Strongly prefer mature, stable APIs over new GA releases

---

## Open Questions for Team Decision

1. **Language choice**: .NET or Python? Agent Framework's .NET SDK is more mature, but Python is catching up. Decision affects MCP SDK choice and ecosystem.
2. **Azure infrastructure**: What Azure services are already in use? More existing services = lower friction for Durable Functions, Foundry, etc.
3. **Deployment model**: Self-hosted (Azure Functions) vs. managed (Foundry Agent Service, still preview)?
4. **MCP server inventory**: Which specific external systems need MCP integration? This affects whether deterministic or LLM-selected MCP calling is primary.
5. **Timeline**: Tight timelines may favor LangGraph's more mature ecosystem over Agent Framework's new GA.

## Potential Next Research

* Prototype a single trigger-based workflow end-to-end with Agent Framework + Azure Functions
  * Reasoning: Validate the DX and operational model before committing
  * Reference: learn.microsoft.com/en-us/agent-framework/workflows/
* Inventory specific MCP servers needed and verify compatibility
  * Reasoning: Ensure required external integrations are feasible
  * Reference: github.com/modelcontextprotocol/servers
* Deep-dive on Agent Framework Python SDK vs .NET SDK maturity gaps
  * Reasoning: Language choice affects implementation timeline
  * Reference: .copilot-tracking/research/subagents/2026-04-08/microsoft-agent-framework-research.md
* Research Agent Framework declarative YAML workflows vs. code-defined
  * Reasoning: YAML may simplify simpler workflow paths
  * Reference: learn.microsoft.com/en-us/agent-framework/workflows/
* Evaluate testing strategies for non-deterministic agent behaviors
  * Reasoning: Production reliability requires testable agent logic
  * Reference: .copilot-tracking/research/subagents/2026-04-08/agent-architecture-patterns-research.md
