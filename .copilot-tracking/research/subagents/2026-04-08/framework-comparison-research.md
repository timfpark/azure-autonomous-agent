# Framework Comparison: Agent Orchestration for Deterministic-First Autonomous Systems

## Research Topics and Questions

1. Which agent orchestration framework best fits a deterministic-first, trigger-based autonomous system?
2. How do Microsoft Agent Framework, LangGraph, Custom Orchestrator, and Semantic Kernel compare across evaluation criteria?
3. What are the risks, tradeoffs, and production-readiness considerations for each?

---

## System Requirements Summary

- **Trigger-based**: Activated by business events (webhooks, queues, schedules)
- **Deterministic-first**: Code paths wherever possible, LLM as fallback
- **Skills + MCP tools**: MCP for external integrations, skills for domain logic
- **Autonomous output**: Results without human intervention (HITL for critical decisions)
- **Production-grade**: Observable, testable, reliable

---

## Framework Analysis

### A. Microsoft Agent Framework v1.0 (GA April 2026)

**What it is:** Unified open-source SDK (MIT license) succeeding Semantic Kernel + AutoGen. Combines AutoGen's simple agent abstractions with SK's enterprise features plus graph-based workflows.

**Key Architecture:**
- **Two distinct primitives**: Agents (LLM-driven) and Workflows (deterministic, graph-based)
- **Executors**: Processing units that can be custom code OR AI agents
- **Edges**: Direct, conditional, switch-case, fan-out/fan-in with type-safe routing
- **WorkflowBuilder**: Composes executors and edges into a directed graph with superstep execution

**Deterministic-First Fit: EXCELLENT**
- Explicit philosophy: "If you can write a function to handle the task, do that instead of using an AI agent"
- Executors can be pure code (no LLM) — just receive typed messages, do work, output typed messages
- Function-based executors: `Func<string, string> fn = s => s.ToUpper(); var exec = fn.BindExecutor("name");`
- Conditional routing via code predicates, not LLM decisions
- Switch-case edges for deterministic N-way routing
- LLM agents only introduced where needed, wrapped as executors in the same graph

**MCP Integration: EXCELLENT (Native)**
- Hosted MCP Tools: MCP servers hosted by Microsoft Foundry
- Local MCP Tools: MCP servers running locally or on custom servers
- Transport support: stdio, HTTP (streamable), WebSocket
- Tool discovery via `load_tools()`, prompt loading via `load_prompts()`
- OpenTelemetry trace context injection into MCP requests
- Agents can BE MCP tools (bidirectional)
- Approval mode: `always_require`, `never_require` for human-gated tool calls
- Provider support: nearly all providers support local MCP tools

**Trigger/Event Support: EXCELLENT**
- Azure Functions (Durable) integration: HTTP, timer, queue, blob, event triggers
- Durable agents: persist state automatically, resume after failures, scale on demand
- Durable orchestrations: deterministic multi-agent workflows with reliable execution
- External event pattern: `WaitForExternalEvent` for human-in-the-loop with timeout
- Flex Consumption plan: scale to 0, pay only for compute used
- Azure Functions triggers cover all common business event sources

**Production Readiness: EXCELLENT**
- Checkpointing and hydration for workflow state persistence
- Durable Task Scheduler with built-in observability dashboard
- Agent session insights: conversation history, timing, token usage
- Orchestration insights: multi-agent visualization, execution history, performance metrics
- OpenTelemetry integration for distributed tracing
- Middleware pipeline for logging, content safety, compliance
- Type safety with compile-time validation (C# source generators, Native AOT)
- Error handling: retry policies, error recovery from checkpoints

**Complexity: MODERATE**
- .NET and Python SDKs
- Graph-based workflow model is intuitive once learned
- Concepts: Executors, Edges, WorkflowBuilder — relatively few core concepts
- Azure Functions hosting adds infrastructure complexity
- NuGet/PyPI packages still marked `--prerelease` in some cases

**Ecosystem/Community: STRONG**
- Microsoft-backed, GA v1.0
- Built by the same teams that created Semantic Kernel and AutoGen
- Official docs at learn.microsoft.com
- GitHub samples for all workflow patterns
- Migration guides from SK and AutoGen

**Azure Alignment: EXCELLENT**
- First-class Azure Functions integration
- Azure Foundry Agent Service for managed hosting
- Durable Task Scheduler (Azure managed)
- Azure Identity, Azure OpenAI, Cosmos DB integrations
- Azure DevOps MCP Server (preview)

**Maturity/Risk: LOW-MODERATE**
- v1.0 GA since April 3, 2026
- Some features still in Preview (DevUI, Foundry integrations, AG-UI, Agent Skills)
- Brand new GA — potential for rapid evolution and minor breaking changes
- Migration from SK/AutoGen means community is transitioning

**Pros:**
- Strongest deterministic-first design philosophy of all options
- Native MCP with deep integration (both client and server)
- Production-grade Azure Functions + Durable Tasks for trigger-based activation
- Built-in observability dashboard and OpenTelemetry
- Type-safe routing with compile-time validation
- Explicit separation of LLM-driven vs code-driven logic
- Human-in-the-loop with external events, timeout, and zero-cost waiting

**Cons:**
- Very new (GA 2 weeks ago) — limited real-world production track record
- Some features still Preview/experimental
- Stronger .NET support; Python parity is catching up
- Learning curve for teams not familiar with graph-based workflow concepts
- Azure-centric for production deployment (Durable Functions, Foundry)

---

### B. LangGraph (LangChain)

**What it is:** Low-level orchestration framework and runtime for building stateful, long-running agents. Graph-based state machine. Python and JavaScript. Backed by LangChain Inc.

**Key Architecture:**
- **StateGraph**: Define typed state, add nodes (functions) and edges (including conditional)
- **Nodes**: Functions that receive state, perform work, return state updates
- **Conditional edges**: `add_conditional_edges(source, router_fn, path_map)` for branching
- **Pregel execution model**: Inspired by Google Pregel for graph computation
- **Checkpointer**: Pluggable persistence backends (memory, SQLite, Postgres)

**Deterministic-First Fit: GOOD**
- Nodes can be pure Python functions — no LLM required
- Conditional edges use plain Python routing functions: `def router(state): return "node_a" if state["x"] else "node_b"`
- State transitions are explicit and code-defined
- However, the framework's primary design paradigm is LLM-agent-centric (ReAct loops, tool calling)
- Deterministic routing is supported but not the primary advertised use case
- The `tools_condition` helper is the default pattern, routing based on whether LLM made tool calls

**MCP Integration: GOOD (SDK-level)**
- LangGraph's runtime supports MCP tools via `langchain_mcp` or direct MCP SDK integration
- Built-in MCP tool types in test suite: `{"type": "mcp", "server_label": ..., "server_url": ...}`
- `ServerRuntime` supports MCP tool initialization during execution context
- Not as deeply integrated as Agent Framework — MCP is one tool type, not a core abstraction
- Community-driven MCP adapters available

**Trigger/Event Support: MODERATE**
- LangGraph itself is a library, not a runtime — no built-in trigger system
- Must be paired with external trigger mechanisms (FastAPI, Azure Functions, AWS Lambda, etc.)
- LangGraph Platform / LangGraph Cloud provides deployment with API endpoints
- No native queue, timer, or webhook trigger support — you build these yourself
- Background task execution via LangGraph Platform's cron and webhook support

**Production Readiness: GOOD**
- Durable execution with checkpointing (sync, async, exit modes)
- Human-in-the-loop via `interrupt()` function and `Command` primitive
- LangSmith integration for tracing, debugging, and evaluation
- Three durability modes: `exit`, `async`, `sync` (trade performance vs consistency)
- State recovery from last checkpoint on failures
- Multiple checkpointer backends: InMemory, SQLite, Postgres
- Streaming support with multiple stream modes

**Complexity: MODERATE**
- Python-first (JS/TS available but less mature)
- StateGraph API is relatively intuitive
- State management via TypedDict with annotated reducers can be complex
- Debugging durable execution requires understanding replay semantics
- LangChain ecosystem dependency (can be used standalone, but many examples use LangChain)

**Ecosystem/Community: EXCELLENT**
- Very large community (LangChain ecosystem)
- Extensive documentation, tutorials, how-to guides
- Active development with frequent releases
- LangChain Academy courses
- Strong open-source contributor base
- Commercial backing (LangChain Inc.)

**Azure Alignment: MODERATE**
- No native Azure integration — cloud-agnostic
- Can run on Azure VMs, Azure Functions, AKS, etc.
- Azure OpenAI supported through LangChain's Azure connectors
- No special Azure service integrations

**Maturity/Risk: LOW-MODERATE**
- Mature and widely used in production
- Stable API with versioned releases
- Breaking changes have occurred between versions
- LangChain's rapid evolution can create dependency churn
- LangGraph Cloud is commercial and adds vendor lock-in risk

**Pros:**
- Mature, battle-tested in production at scale (Klarna, Uber, JP Morgan)
- Excellent community and documentation
- Flexible graph-based model supports both deterministic and LLM-driven flows
- Strong durable execution with multiple durability modes
- Cloud-agnostic — runs anywhere
- LangSmith provides excellent observability
- Python-first is good for rapid iteration

**Cons:**
- Trigger-based activation not built-in — requires external infrastructure
- MCP support is present but not as deeply integrated
- LLM-centric design — deterministic-first requires going against the grain
- LangChain dependency ecosystem adds complexity and potential churn
- No native Azure service integrations
- LangSmith (observability) is a paid commercial product

---

### C. Custom Orchestrator (Lightweight)

**What it is:** Build a custom workflow engine using standard patterns — FastAPI/Azure Functions + state machine + MCP SDK + direct LLM calls. Maximum control, minimum abstraction.

**Key Architecture:**
- Custom state machine (e.g., Python `transitions` library, or hand-rolled)
- FastAPI or Azure Functions for HTTP/trigger handling
- Azure SDK MCP client for MCP tool integration
- Direct LLM calls via Azure OpenAI SDK or `openai` Python package
- Custom persistence (Cosmos DB, PostgreSQL, Redis)

**Deterministic-First Fit: EXCELLENT**
- 100% control over code paths — deterministic by default
- LLM calls are explicit, opt-in decisions at specific points
- No framework abstractions to work around
- State machine transitions are pure code
- Every step is testable as a unit

**MCP Integration: GOOD (Manual)**
- Use official MCP Python SDK (`mcp` package) directly
- Full control over transport, authentication, tool selection
- No framework integration layer — you build the bridge yourself
- More code to write but no abstraction mismatches
- Can implement custom caching, retry, and error handling

**Trigger/Event Support: EXCELLENT**
- Azure Functions: native queue, timer, HTTP, blob, Event Grid, Service Bus triggers
- FastAPI: webhook endpoints with full control
- Can combine multiple trigger sources in a single application
- No framework constraints on trigger patterns

**Production Readiness: VARIES (Must Build)**
- Observability: must integrate OpenTelemetry, Application Insights manually
- Checkpointing: must build state persistence (Cosmos DB, PostgreSQL)
- Error handling: must implement retry, dead-letter, circuit-breaker patterns
- Logging: must configure structured logging
- Testing: full control but must build test infrastructure
- The quality ceiling is high but the floor is low

**Complexity: HIGH (Initial), LOW (Ongoing)**
- High upfront effort to build orchestration primitives
- But resulting system is exactly what you need — no unnecessary abstractions
- Maintenance burden is proportional to system complexity
- No framework upgrade churn or breaking changes to track
- Team must own the full stack

**Ecosystem/Community: MINIMAL**
- No framework-specific community
- Relies on general Python/Azure ecosystem knowledge
- Must assemble patterns from multiple sources
- Documentation is what you write yourself

**Azure Alignment: EXCELLENT**
- Direct Azure SDK usage — no framework intermediary
- Azure Functions, Azure Service Bus, Azure Event Grid, Cosmos DB — all first-class
- Azure Identity for authentication
- Azure Monitor / Application Insights for observability

**Maturity/Risk: MODERATE**
- Risk of reinventing wheels
- Risk of building an under-engineered solution
- No framework upgrade risk — you control the evolution
- Requires strong engineering discipline
- No migration path from/to established frameworks

**Pros:**
- Maximum control and flexibility
- Deterministic by nature — no LLM-centric framework to work around
- No framework dependency churn or breaking changes
- Exactly the abstractions you need, no more
- Direct Azure SDK integration
- Every component independently testable

**Cons:**
- High upfront engineering effort
- Must build checkpointing, error recovery, observability from scratch
- No community-validated patterns — higher risk of subtle bugs
- Harder to onboard new team members (no standard framework knowledge)
- May end up building a poor version of what frameworks already provide
- No migration path if requirements grow beyond initial design

---

### D. Semantic Kernel (Direct, without Agent Framework)

**What it is:** Established AI orchestration SDK with plugins, functions, memory, and embeddings. Includes experimental Process Framework for event-driven workflows. .NET, Python, Java.

**Key Architecture:**
- **Kernel**: Central orchestration object managing plugins, functions, services
- **Plugins**: Collections of functions (native code + LLM prompts)
- **Process Framework**: Event-driven business process automation (experimental)
  - Steps: activities with defined inputs/outputs
  - Processes: collections of steps for business goals
  - Patterns: sequence types dictating step execution

**Deterministic-First Fit: GOOD**
- Native functions (plugins) are pure code — no LLM required
- Kernel can invoke functions without any AI service
- Process Framework steps use Kernel Functions (which can be non-AI)
- However, the primary design identity is AI-first orchestration
- Deterministic workflows require using the Process Framework, which is experimental

**MCP Integration: LIMITED**
- Semantic Kernel has basic MCP support through community plugins
- Not as deeply integrated as Agent Framework
- Function calling is the primary tool abstraction
- MCP servers can be wrapped as SK native functions, but it's manual work

**Trigger/Event Support: MODERATE**
- Process Framework is event-driven with metadata-triggered actions
- Can host in Azure Functions for external triggers
- No built-in trigger infrastructure
- Process Framework provides internal event routing between steps

**Production Readiness: GOOD**
- Established enterprise features: filters, observability (OpenTelemetry), security
- Production-proven in enterprise deployments
- Memory and vector store connectors for RAG
- BUT Process Framework is experimental and subject to change

**Complexity: MODERATE**
- Well-documented core concepts (Kernel, Plugin, Function)
- Process Framework adds complexity with experimental APIs
- Multiple SDKs (.NET, Python, Java) with varying feature parity
- Plugin system is intuitive for function composition

**Ecosystem/Community: STRONG**
- Large, established community
- Microsoft-backed with active development
- Extensive documentation and samples
- NuGet/PyPI packages well-established
- However: Microsoft explicitly positions Agent Framework as successor

**Azure Alignment: GOOD**
- Azure OpenAI, Azure AI Search, Cosmos DB connectors
- Azure Identity integration
- But Agent Framework is now the recommended Azure path

**Maturity/Risk: MODERATE-HIGH**
- Core SDK is mature and stable
- Process Framework is EXPERIMENTAL — breaking changes likely
- Microsoft is actively migrating users to Agent Framework
- Long-term investment risk: resources shifting to Agent Framework
- Migration guide available for transitioning to Agent Framework

**Pros:**
- Mature, proven core SDK
- Rich plugin ecosystem
- Good enterprise features (filters, telemetry, security)
- Multiple language support (.NET, Python, Java)
- Well-understood concepts

**Cons:**
- Process Framework (needed for workflows) is experimental
- Being superseded by Agent Framework — long-term investment risk
- MCP support is limited compared to Agent Framework
- No native trigger/activation infrastructure
- Microsoft's resources and focus are shifting to Agent Framework
- Deterministic workflow capabilities are in the experimental Process Framework

---

## Feature Comparison Matrix

| Criterion | Agent Framework v1.0 | LangGraph | Custom Orchestrator | Semantic Kernel |
|---|---|---|---|---|
| **Deterministic-First** | ★★★★★ Explicit design | ★★★☆☆ Supported, not primary | ★★★★★ By nature | ★★★☆☆ Via experimental Process Framework |
| **MCP Integration** | ★★★★★ Native, deep | ★★★☆☆ SDK-level | ★★★☆☆ Manual | ★★☆☆☆ Limited |
| **Trigger/Event Support** | ★★★★★ Azure Functions native | ★★☆☆☆ Must build externally | ★★★★★ Direct Azure Functions | ★★★☆☆ Process Framework events + external |
| **Production Readiness** | ★★★★☆ Strong (new) | ★★★★☆ Proven (LangSmith $) | ★★★☆☆ Must build | ★★★★☆ Mature core, experimental workflows |
| **Observability** | ★★★★★ DTS Dashboard + OTel | ★★★★☆ LangSmith (commercial) | ★★★☆☆ Must build | ★★★★☆ OTel + filters |
| **Checkpointing** | ★★★★★ Built-in, durable | ★★★★★ Multiple backends | ★★☆☆☆ Must build | ★★★☆☆ Experimental |
| **Human-in-the-Loop** | ★★★★★ Events + timeout + 0-cost wait | ★★★★☆ Interrupt + Command | ★★★☆☆ Must build | ★★★☆☆ Experimental |
| **Complexity** | ★★★★☆ Moderate, good DX | ★★★☆☆ Moderate, LangChain deps | ★★☆☆☆ High initial effort | ★★★★☆ Familiar but dual frameworks |
| **Community** | ★★★☆☆ New but Microsoft-backed | ★★★★★ Large, active | ★☆☆☆☆ Minimal | ★★★★☆ Established |
| **Azure Integration** | ★★★★★ First-class | ★★☆☆☆ Manual | ★★★★★ Direct SDK | ★★★★☆ Good connectors |
| **Maturity** | ★★★☆☆ GA April 2026, new | ★★★★☆ Battle-tested | ★★★★☆ Own-pace evolution | ★★★★☆ Core mature, workflows experimental |
| **Risk** | ★★★☆☆ New GA, rapid evolution | ★★★★☆ Stable, LangChain dep churn | ★★★☆☆ Engineering risk | ★★☆☆☆ Being superseded |

---

## Architecture Sketches

### A. Microsoft Agent Framework Architecture

```
Trigger Layer (Azure Functions)
├── HTTP Trigger (webhooks)
├── Queue Trigger (Service Bus / Storage Queue)
├── Timer Trigger (schedules)
└── Event Grid Trigger (events)
        │
        ▼
Durable Functions Orchestration
├── ConfigureDurableAgents(options => options.AddAIAgent(...))
│
├── Orchestration Function
│   ├── Step 1: DeterministicExecutor (code-only: validate, parse, enrich)
│   ├── Step 2: ConditionalEdge → route by data (not LLM)
│   │   ├── Path A: CodeExecutor (deterministic processing)
│   │   └── Path B: AgentExecutor (LLM fallback for ambiguity)
│   ├── Step 3: MCP Tool Executor (external integrations)
│   ├── Step 4: OutputExecutor (yield results)
│   └── Checkpoint at each step
│
├── State: Durable Task Scheduler persistence
├── Observability: DTS Dashboard + OpenTelemetry
└── HITL: WaitForExternalEvent with timeout
```

### B. LangGraph Architecture

```
External Trigger Infrastructure (you build this)
├── FastAPI endpoint / Azure Function / AWS Lambda
│
├── LangGraph StateGraph
│   ├── Node: validate_input (deterministic)
│   ├── Conditional Edge: route_by_data(state) → "process" | "llm_fallback"
│   │   ├── Node: process (deterministic code)
│   │   └── Node: llm_fallback (LLM call)
│   ├── Node: call_mcp_tools (via langchain_mcp)
│   ├── Node: format_output (deterministic)
│   └── Checkpointer: PostgresSaver / InMemorySaver
│
├── State: TypedDict with annotated reducers
├── Observability: LangSmith (SaaS) + custom callbacks
└── HITL: interrupt() + Command(resume=...)
```

### C. Custom Orchestrator Architecture

```
Trigger Layer (Azure Functions / FastAPI)
├── HTTP Trigger / Queue Trigger / Timer Trigger
│
├── Custom State Machine
│   ├── State: Cosmos DB / PostgreSQL
│   ├── Transition: validate_input → route
│   ├── Transition: route → process (deterministic)
│   ├── Transition: route → llm_analyze (LLM fallback)
│   ├── Transition: process → call_mcp_tools
│   │   └── MCP SDK: mcp.ClientSession
│   ├── Transition: call_mcp_tools → emit_output
│   └── Error handling: retry + dead-letter
│
├── Observability: Application Insights + OpenTelemetry (manual)
└── HITL: Custom approval queue (Service Bus)
```

### D. Semantic Kernel Architecture

```
External Trigger (Azure Functions / custom)
│
├── Semantic Kernel
│   ├── Kernel: central orchestration
│   ├── Plugin: DomainSkills (native functions)
│   ├── Plugin: MCPWrapper (manual MCP integration)
│   │
│   ├── Process Framework (experimental)
│   │   ├── Step: ValidateInput (Kernel Function)
│   │   ├── Step: Route (event-driven, code logic)
│   │   ├── Step: Process (native function)
│   │   ├── Step: LLMFallback (AI function)
│   │   └── Step: EmitOutput
│   │
│   └── Events: step-to-step metadata routing
│
├── Observability: OpenTelemetry + filters
└── State: custom persistence
```

---

## Recommendation

### Recommended Framework: Microsoft Agent Framework v1.0

**Rationale (evidence-based):**

1. **Best deterministic-first alignment.** The framework is explicitly designed with the philosophy "if you can write a function, do that instead of an agent." Executors can be pure code, and conditional/switch-case edges provide deterministic routing without LLM involvement. No other framework makes this separation as clean.

2. **Deepest MCP integration.** Native support for both consuming MCP tools (stdio, HTTP, WebSocket) and exposing agents/workflows as MCP tools. Built-in tool discovery, approval modes, and OpenTelemetry tracing into MCP requests. LangGraph has SDK-level support; the others require manual integration.

3. **Best trigger-based activation story.** Azure Functions (Durable) integration is first-class — HTTP, queue, timer, event triggers with automatic state persistence, checkpointing, and the Durable Task Scheduler. This exactly matches the "triggered by business events" requirement.

4. **Production observability built-in.** The Durable Task Scheduler dashboard provides conversation history, execution visualization, timing metrics — out of the box. Combined with OpenTelemetry, this provides deep observability without additional SaaS costs (unlike LangSmith).

5. **Human-in-the-loop with zero-cost waiting.** `WaitForExternalEvent` with timeout on Flex Consumption means you pay nothing while waiting for human approval, and the workflow survives indefinitely.

6. **GA status with Microsoft backing.** v1.0 GA with MIT license, Microsoft engineering team support, and clear migration paths from SK and AutoGen.

### Risk Mitigation for Agent Framework

| Risk | Mitigation |
|---|---|
| Very new (2 weeks GA) | Start with well-documented patterns (conditional edges, durable agents). Monitor GitHub issues. |
| Preview features | Use only GA features for critical paths. Isolate preview features behind feature flags. |
| Python parity | .NET has stronger support currently. If Python-only, evaluate thoroughly or consider LangGraph as backup. |
| Azure lock-in | In-process execution mode (no Azure Functions) available for local/non-Azure deployment. |
| Rapid evolution | Pin package versions. Monitor release notes. |

### Second Choice: LangGraph

If the team is Python-only and prefers cloud-agnostic deployment, LangGraph is the strong second choice. Its mature ecosystem and battle-tested production track record compensate for weaker trigger and MCP integration. You would need to build trigger infrastructure and deeper MCP integration independently.

### Why Not Custom Orchestrator

While a custom orchestrator provides maximum control, it requires building checkpointing, error recovery, observability, and state management from scratch. These are exactly the production-grade features that Agent Framework provides out of the box. The engineering effort is better spent on domain logic.

### Why Not Semantic Kernel (Direct)

SK's core is stable but its workflow capability (Process Framework) is experimental and Microsoft is actively migrating the ecosystem to Agent Framework. Investing in SK for new projects creates migration debt. If already using SK, the migration guide provides a clear path to Agent Framework.

---

## Risk Analysis Summary

| Framework | Primary Risk | Severity | Likelihood |
|---|---|---|---|
| **Agent Framework** | New GA, limited production track record | Medium | Medium |
| **Agent Framework** | Python SDK less mature than .NET | Medium | High (for Python teams) |
| **LangGraph** | Must build trigger infrastructure | Medium | Certain |
| **LangGraph** | LangChain ecosystem churn | Low | Medium |
| **Custom** | Under-engineering production concerns | High | Medium |
| **Custom** | Excessive engineering effort | High | Certain |
| **Semantic Kernel** | Being superseded, experimental workflows | High | High |

---

## Follow-On Questions

1. **Language preference**: Is the team primarily .NET or Python? Agent Framework's .NET SDK is more mature.
2. **Existing Azure infrastructure**: What Azure services are already in use? This affects integration complexity.
3. **Timeline**: How soon is the first production deployment? Agent Framework's newness may be a concern for very tight timelines.
4. **MCP server inventory**: Which specific MCP servers will the system integrate with? This may affect framework choice.

---

## References

- Microsoft Agent Framework Overview: https://learn.microsoft.com/en-us/agent-framework/overview/
- Agent Framework Workflows: https://learn.microsoft.com/en-us/agent-framework/workflows/
- Agent Framework Edges (Conditional, Switch-Case, Fan-out): https://learn.microsoft.com/en-us/agent-framework/workflows/edges
- Agent Framework Executors: https://learn.microsoft.com/en-us/agent-framework/workflows/executors
- Agent Framework Tools (MCP): https://learn.microsoft.com/en-us/agent-framework/agents/tools/
- Agent Framework Azure Functions (Durable): https://learn.microsoft.com/en-us/agent-framework/integrations/azure-functions
- Agent Framework Integrations: https://learn.microsoft.com/en-us/agent-framework/integrations/
- LangGraph Overview: https://docs.langchain.com/oss/python/langgraph/overview
- LangGraph Durable Execution: https://docs.langchain.com/oss/python/langgraph/durable-execution
- LangGraph GitHub: https://github.com/langchain-ai/langgraph
- Semantic Kernel Documentation: https://learn.microsoft.com/en-us/semantic-kernel/
- SK Process Framework: https://learn.microsoft.com/en-us/semantic-kernel/frameworks/process/process-framework
- Prior research: `.copilot-tracking/research/subagents/2026-04-08/microsoft-agent-framework-research.md`
