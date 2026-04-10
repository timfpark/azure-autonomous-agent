# Microsoft Agent Framework Deep Dive

## Research Topics and Questions

1. What is the "Microsoft Agent Framework"? Is it a specific product/SDK or a marketing umbrella?
2. Current state and maturity: GA vs preview, latest releases and versions
3. Architecture and capabilities: multi-agent orchestration, tool calling, deterministic routing, event/trigger-based activation
4. MCP (Model Context Protocol) support: native support, tool integration
5. Deterministic code paths: mixing deterministic logic with LLM-driven agent reasoning
6. Trigger mechanisms: how workflows get triggered, event-driven support
7. Production readiness: observability, reliability, error handling, state management
8. Limitations and gaps

---

## 1. Microsoft Agent Ecosystem Overview

### What is the "Microsoft Agent Framework"?

**Microsoft Agent Framework is a specific, open-source SDK** — not merely a marketing umbrella. It is the **unified successor** to both **Semantic Kernel** and **AutoGen**, created by the same teams at Microsoft. It reached **Version 1.0 (GA) on April 3, 2026** for both .NET and Python.

The framework combines:

- **AutoGen's** simple agent abstractions and multi-agent orchestration patterns (originally from Microsoft Research)
- **Semantic Kernel's** enterprise-grade features: session-based state management, type safety, middleware/filters, telemetry, and extensive model/embedding support

### Key Products in the Microsoft Agent Ecosystem

| Product/SDK | What It Is | Status (as of Apr 2026) | Relationship to Agent Framework |
|---|---|---|---|
| **Microsoft Agent Framework** | Unified open-source SDK for building, orchestrating, and deploying AI agents | **v1.0 GA** (.NET + Python) | The primary SDK — successor to SK + AutoGen |
| **Semantic Kernel** | AI orchestration SDK for plugins, functions, memory, embeddings | Stable (being superseded) | Predecessor. Migration guides available. Process Framework remains experimental |
| **AutoGen** | Multi-agent research framework from MSR | Stable (v0.7.5), being superseded | Predecessor. Migration guides available |
| **Microsoft Foundry Agent Service** | Fully managed Azure platform for hosting, deploying, and scaling AI agents | GA (some features in preview) | Cloud hosting platform; Agent Framework runs on it |
| **Semantic Kernel Agent Framework** | Agent-building layer within SK ecosystem | Stable | Being folded into Microsoft Agent Framework |
| **SK Process Framework** | Event-driven business process automation within SK | **Experimental** | Separate from Agent Framework; remains in SK |

### Ecosystem Relationship Diagram

```
Microsoft Agent Framework (v1.0 GA)
├── Agents (single agent abstraction)
│   ├── Service Connectors (Foundry, Azure OpenAI, OpenAI, Anthropic, Bedrock, Gemini, Ollama)
│   ├── Function Tools, MCP Tools, Code Interpreter, Web Search, File Search
│   ├── Middleware Pipeline
│   ├── Memory & Context Providers
│   └── Agent Skills
├── Workflows (graph-based orchestration)
│   ├── Executors & Edges (type-safe routing)
│   ├── Orchestration Patterns (Sequential, Concurrent, Handoff, Group Chat, Magentic-One)
│   ├── Checkpointing & Hydration
│   └── Human-in-the-Loop
├── Integrations
│   ├── MCP (Model Context Protocol)
│   ├── A2A (Agent-to-Agent protocol, v1.0 coming soon)
│   ├── AG-UI / CopilotKit / ChatKit (preview)
│   ├── Azure Functions / Durable Tasks
│   └── Microsoft Foundry Hosted Agents
└── Declarative Agents (YAML-based definition)

Microsoft Foundry Agent Service (Azure)
├── Prompt Agents (no-code, GA)
├── Workflow Agents (preview)
├── Hosted Agents (preview) — runs Agent Framework, LangGraph, custom code
├── Identity, Security, Observability, Publishing
└── Tool Catalog (including MCP servers)
```

---

## 2. Current State and Maturity

### Microsoft Agent Framework v1.0 (Released April 3, 2026)

- **Packages:**
  - Python: `pip install agent-framework` (PyPI: `agent-framework`)
  - .NET: `dotnet add package Microsoft.Agents.AI` (NuGet: `Microsoft.Agents.AI`)
- **License:** MIT (fully open source)
- **GitHub:** `github.com/microsoft/agent-framework`
- **Documentation:** `learn.microsoft.com/en-us/agent-framework/`

### GA (Stable) Features in v1.0

- Single Agent and Service Connectors (Foundry, Azure OpenAI, OpenAI, Anthropic Claude, Amazon Bedrock, Google Gemini, Ollama)
- Middleware Hooks (content safety, logging, compliance, custom logic)
- Agent Memory and Context Providers (conversational history, persistent key-value, vector retrieval; backends: Foundry, Mem0, Redis, Neo4j, custom)
- Agent Workflows (graph-based engine, checkpointing, hydration)
- Multi-Agent Orchestration (sequential, concurrent, handoff, group chat, Magentic-One)
- Declarative Agents and Workflows (YAML)
- MCP support (tool discovery and invocation)
- Migration Assistants (from Semantic Kernel and AutoGen)

### Preview Features in v1.0

- DevUI (browser-based local debugger)
- Foundry Hosted Agent Integration (run as managed services or Azure Durable Functions)
- Foundry Tools, Memory, Observability and Evaluations integration
- AG-UI / CopilotKit / ChatKit adapters
- Agent Skills (portable, reusable domain capability packages)
- GitHub Copilot SDK and Claude Code SDK integrations
- Agent Harness (shell, filesystem, messaging loop for coding agents)
- A2A protocol (v1.0 support coming soon)
- Cosmos DB Chat History Provider

### Predecessor Status

| SDK | Latest Version | Status |
|---|---|---|
| AutoGen | v0.7.5 (stable) | Active but migration to Agent Framework encouraged |
| Semantic Kernel | Stable | Active with continued support, migration guides available |
| SK Process Framework | Experimental | Still in Semantic Kernel; not yet GA |

---

## 3. Architecture and Capabilities

### Agent Architecture

All agents derive from a common base class `AIAgent`, providing a consistent interface. The runtime execution model coordinates:

1. User interaction
2. Model inference
3. Tool execution in a **deterministic loop**

Agent types:

- **ChatClientAgent** — wraps any `IChatClient` implementation (Microsoft.Extensions.AI interface)
- **Custom agents** — subclass `AIAgent` for full control
- **Remote agent proxies** — A2A protocol proxies

### Multi-Agent Orchestration

Built-in orchestration patterns (all support streaming, checkpointing, human-in-the-loop, pause/resume):

| Pattern | Description |
|---|---|
| **Sequential** | Agents execute in order; output of one feeds the next |
| **Concurrent** | Agents execute in parallel; results converge |
| **Handoff** | One agent hands off to another based on context |
| **Group Chat** | Multiple agents collaborate in conversation |
| **Magentic-One** | Research-originated pattern from Microsoft Research |

### Workflow Engine

Workflows are **graph-based** and distinct from agents:

- **Executors** — individual processing units (agents or custom logic)
- **Edges** — connections with conditional routing based on message content
- **Events** — lifecycle, executor, and custom events for observability
- **WorkflowBuilder** — composes executors and edges into a directed graph
- **Supersteps** — manages execution cycles
- **Streaming and non-streaming** modes supported

Key workflow features:

- **Type Safety** — strong typing ensures messages flow correctly between components
- **Conditional Routing** — edges can include conditions for deterministic one-of-N routing
- **Parallel Processing** — fan-out to parallel steps and converge results
- **Checkpointing** — save workflow state for recovery and resumption of long-running processes
- **Human-in-the-Loop** — external request/response patterns for approvals

### Deterministic Routing Example (Switch-Case)

From the GitHub repo sample `switch_case_edge_group.py`:

```
Demonstrate deterministic one-of-N routing with switch-case edges:
- Persist input in workflow state
- Validate agent JSON with Pydantic models for robust parsing
- Keep executor responsibilities narrow
- Transform model output to a typed DetectionResult, then route based on that type
- Use ctx.yield_output() to provide workflow results
```

### Tool Calling

Supported tool types:

| Tool Type | Description |
|---|---|
| Function Tools | Custom code agents can call during conversations |
| Tool Approval | Human-in-the-loop approval for tool invocations |
| Code Interpreter | Sandboxed code execution |
| File Search | Search uploaded files |
| Web Search | Search the web |
| Hosted MCP Tools | MCP servers hosted by Microsoft Foundry |
| Local MCP Tools | MCP servers running locally or on custom servers |

Provider support matrix covers: Chat Completion, Responses, Assistants, Anthropic, Foundry Agent, Bedrock, Ollama — with varying tool support per provider.

---

## 4. MCP (Model Context Protocol) Support

### Native MCP Support

Agent Framework has **deep, native MCP support** in both .NET and Python:

#### Python MCP Implementation

The `agent_framework/_mcp.py` module provides:

- `MCPTool` base class with lifecycle management
- `MCPStdioTool` — for stdio-based MCP servers
- `MCPStreamableHTTPTool` — for HTTP-based MCP servers
- `MCPWebsocketTool` — for WebSocket-based MCP servers
- Tool discovery (`load_tools()`) and prompt loading (`load_prompts()`)
- Approval mode determination (`always_require`, `never_require`)
- OpenTelemetry trace context injection into MCP requests
- Sampling callback support

#### .NET MCP Implementation

- `IMcpToolHandler` interface for abstracted MCP tool invocation
- `DefaultMcpToolHandler` — uses MCP C# SDK with per-server authentication
- `InvokeMcpToolExecutor` — executor for MCP tools within declarative workflows, with approval flows
- Support for streamable HTTP transport with authenticated connections

#### MCP Integration Patterns

1. **Agent uses MCP tools** — agents can discover and invoke MCP server tools at runtime
2. **Agent exposed as MCP tool** — agents can be exposed as MCP tools via Azure Functions
3. **Workflow invokes MCP tools** — declarative workflows can call MCP tools with approval gating
4. **Workflow exposed as MCP tool** — entire workflows can be exposed as MCP endpoints

#### Foundry Agent Service MCP Support

- Built-in catalog of remote MCP servers (e.g., Azure DevOps MCP Server in preview)
- Add MCP servers from the Foundry portal "Add Tools" catalog
- Per-tool scoping to control which actions agents can perform
- Managed authentication including service-managed credentials and OBO

#### Code Example — Local MCP Tool (.NET)

```csharp
// Connect to an MCP server
McpClient mcpClient = await McpClient.CreateAsync(new McpClientOptions {
    Endpoint = new Uri("https://learn.microsoft.com/api/mcp"),
    Name = "Microsoft Learn MCP",
});

// List available tools
IList<McpClientTool> mcpTools = await mcpClient.ListToolsAsync();

// Provide MCP tools to an agent
AIAgent agent = new AIProjectClient(endpoint, credential)
    .AsAIAgent(model: "gpt-5.4-mini", instructions: "...", tools: wrappedTools);
```

---

## 5. Deterministic Code Paths

### Mixing Deterministic Logic with LLM Reasoning

Agent Framework explicitly supports mixing **deterministic (code-defined) logic** with **LLM-driven reasoning** through several mechanisms:

#### 1. Workflows vs Agents (Clear Separation)

| Use Case | Approach |
|---|---|
| Open-ended or conversational task | Agent (LLM-driven) |
| Well-defined steps and explicit control | Workflow (deterministic) |
| Single LLM call (possibly with tools) | Agent |
| Multiple agents/functions must coordinate | Workflow |

> "If you can write a function to handle the task, do that instead of using an AI agent." — Official docs

#### 2. Workflow Executors as Deterministic Code

Executors in workflows can be:

- Pure code/functions (no LLM involvement) — e.g., TranslateText, FormatOutput, LookupOrder, EnrichOrder
- AI agents (LLM-driven)
- Mixed — code executor validates/transforms agent output before routing

#### 3. Conditional Edges for Deterministic Routing

Edges between executors support conditions:

- **Switch-case edge groups** — deterministic one-of-N routing based on typed output
- **Conditional edges** — route based on message content or type
- **Default edges** — fallback routing

#### 4. Middleware Pipeline

Middleware hooks intercept agent behavior at every stage:

- Content safety filters
- Logging
- Compliance policies
- Custom transformation logic

All without modifying agent prompts — purely deterministic code.

#### 5. Declarative YAML Definitions

Define agents, instructions, tools, memory config, and orchestration topology in version-controlled YAML files.

---

## 6. Trigger Mechanisms

### How Workflows Get Triggered

#### Programmatic Invocation

```python
workflow = SequentialBuilder(participants=[writer, reviewer]).build()
async for event in workflow.run("input prompt", stream=True):
    if event.type == "output":
        outputs.append(event.data)
```

#### Azure Functions / Durable Tasks

- Agent Framework integrates with **Azure Durable Functions** for hosting
- Agents and workflows can be triggered via HTTP endpoints
- MCP tool triggers (`[McpToolTrigger]`) — workflows triggered by MCP-compatible clients

#### MCP Tool Triggers

From the Azure Functions integration:

```csharp
// Automatically generates a remote MCP endpoint at /runtime/webhooks/mcp
builder.AddWorkflow(workflow, exposeMcpToolTrigger: true);
```

#### Agent-as-MCP-Tool

Agents can be exposed as MCP tools, enabling other agents or external systems to trigger them.

#### Human-in-the-Loop Triggers

- `ExternalInputRequest` / `ExternalInputResponse` — workflow pauses and waits for human input
- Tool approval flows — workflow pauses for approval before executing sensitive tools

#### Event-Driven Architecture

- Workflows emit events at lifecycle, executor, and custom levels
- Events provide observability and can drive external integrations
- The `Events` system in workflows enables monitoring and reacting to execution states

### Foundry Agent Service Triggers

- Portal-based invocation
- SDK/REST API invocation
- Published agent endpoints (stable URLs)
- Microsoft Teams and M365 Copilot distribution

---

## 7. Production Readiness Assessment

### Observability

| Capability | Status | Details |
|---|---|---|
| OpenTelemetry | GA | Full OpenTelemetry-powered tracing through middleware |
| Agent Tracing | GA (Foundry) | Every model call, tool invocation, and decision traced |
| Application Insights | GA (Foundry) | End-to-end integration |
| DevUI | Preview | Browser-based local debugger for execution visualization |
| Evaluation | Preview | Quality measurement and regression detection |
| Monitoring Dashboards | Preview | Performance and reliability tracking |

### Reliability and State Management

| Feature | Status | Details |
|---|---|---|
| Checkpointing | GA | Save workflow states for recovery and resumption |
| Hydration | GA | Long-running processes survive interruptions |
| Background Responses | GA | Offload long-running operations, client stays responsive |
| Session Management | GA | Multi-turn conversation state management |
| Pluggable Memory | GA | Conversational history, persistent KV, vector retrieval |
| Chat History Providers | GA (In-Memory), Preview (Cosmos DB) | Customizable storage backends |
| Durable Tasks | Preview | Azure Durable Functions for durable agent execution |

### Error Handling

- Middleware pipeline for intercepting and handling errors
- Content safety filters (built-in)
- Tool approval flows for gating dangerous operations
- RBAC and identity management (via Microsoft Entra)
- Virtual network isolation options

### Security

- Microsoft Entra identity per agent
- RBAC for agent creation, invocation, and management
- Content filters for prompt injection mitigation (including cross-prompt injection / XPIA)
- Virtual network isolation (prompt and workflow agents)
- Bring-your-own resources (storage, search, Cosmos DB)

### Multi-Provider Support

First-party service connectors: Microsoft Foundry, Azure OpenAI, OpenAI, Anthropic Claude, Amazon Bedrock, Google Gemini, Ollama, and any `IChatClient` implementation.

---

## 8. Limitations and Gaps

### Known Limitations

1. **A2A Protocol** — v1.0 support "coming soon" but not yet GA. Current support is at preview level. Cross-runtime agent collaboration is possible but API may change.

2. **Java/JavaScript SDKs** — Version 1.0 is only available for **.NET and Python**. Java and JavaScript support is not yet available (a commenter noted anticipation for Java/.js).

3. **SK Process Framework** — Remains **experimental** in Semantic Kernel. Not yet integrated into Agent Framework. Event-driven business process automation is a gap if you need the Process Framework's specific model.

4. **Hosted Agents** — Still in **public preview** in Foundry Agent Service. Private networking not supported for hosted agents during preview.

5. **Several Features Still in Preview:**
   - DevUI debugger
   - Agent Skills
   - AG-UI / CopilotKit / ChatKit adapters
   - GitHub Copilot SDK and Claude Code SDK integrations
   - Agent Harness
   - Cosmos DB Chat History Provider
   - Neo4j GraphRAG Provider
   - Foundry Tools/Memory/Observability integration

6. **Third-Party System Risks** — Microsoft explicitly disclaims responsibility for third-party MCP servers, agents, and non-Azure models. Users must implement their own responsible AI mitigations.

7. **Migration Burden** — Teams currently on Semantic Kernel or AutoGen need to migrate. Migration assistants and guides exist, but this is still effort for existing codebases.

8. **Workflow Agents in Foundry** — Preview status. The visual builder for workflows in Foundry portal is not yet GA.

9. **Memory Providers** — Limited out-of-box options (In-Memory GA, Cosmos DB preview, Mem0, Redis, Neo4j). Custom memory stores require implementation.

10. **Declarative YAML** — While GA, the YAML schema for declarative agents/workflows may still be evolving. Limited documentation on complex declarative patterns.

---

## Feature Comparison Table

| Feature | Agent Framework v1.0 | AutoGen v0.7.5 | Semantic Kernel (Stable) | Foundry Agent Service |
|---|---|---|---|---|
| **Status** | GA | Stable (predecessor) | Stable (predecessor) | GA (some features preview) |
| **Languages** | .NET, Python | Python | .NET, Python, Java | REST API, SDKs (Python, C#, JS, Java) |
| **Single Agent** | ✅ GA | ✅ | ✅ | ✅ GA |
| **Multi-Agent Orchestration** | ✅ GA (5 patterns) | ✅ (AgentChat) | ✅ (Agent Framework layer) | Preview (Workflow Agents) |
| **Graph-Based Workflows** | ✅ GA | ❌ (event-driven core) | ❌ (Process Framework experimental) | Preview |
| **MCP Support** | ✅ GA (native) | ✅ (McpWorkbench extension) | Partial | ✅ (hosted MCP servers) |
| **A2A Protocol** | Preview | ❌ | ❌ | ❌ |
| **Function Tools** | ✅ GA | ✅ | ✅ (Plugins) | ✅ |
| **Middleware/Filters** | ✅ GA | ❌ | ✅ (Filters) | ❌ (built-in safety only) |
| **Declarative (YAML)** | ✅ GA | ❌ | ❌ | ✅ (Foundry portal) |
| **Checkpointing** | ✅ GA | ❌ | ❌ | ✅ (managed) |
| **Human-in-the-Loop** | ✅ GA | ✅ | ❌ | ✅ |
| **Observability (OTel)** | ✅ GA | ❌ | ✅ | ✅ GA |
| **Azure Functions Hosting** | Preview | ❌ | ❌ | N/A (managed) |
| **Agent Skills** | Preview | ❌ | ❌ | ❌ |
| **Model Providers** | 7+ first-party | OpenAI-focused | Multi-provider | Foundry catalog |
| **License** | MIT | Apache 2.0 | MIT | Azure service |

---

## Code Examples

### Basic Agent (Python)

```python
import asyncio
from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient
from azure.identity import AzureCliCredential

agent = Agent(
    client=FoundryChatClient(
        project_endpoint="https://your-project.services.ai.azure.com",
        model="gpt-5.3",
        credential=AzureCliCredential(),
    ),
    name="HelloAgent",
    instructions="You are a friendly assistant."
)
print(asyncio.run(agent.run("Write a haiku about shipping 1.0.")))
```

### Sequential Multi-Agent Workflow (Python)

```python
import asyncio
from typing import cast
from agent_framework import Agent, Message
from agent_framework.foundry import FoundryChatClient
from agent_framework.orchestrations import SequentialBuilder
from azure.identity import AzureCliCredential

async def main() -> None:
    client = FoundryChatClient(credential=AzureCliCredential())

    writer = Agent(client=client,
        instructions="You are a concise copywriter.",
        name="writer")
    reviewer = Agent(client=client,
        instructions="You are a thoughtful reviewer.",
        name="reviewer")

    workflow = SequentialBuilder(participants=[writer, reviewer]).build()
    outputs: list[list[Message]] = []
    async for event in workflow.run("Write a tagline.", stream=True):
        if event.type == "output":
            outputs.append(cast(list[Message], event.data))
    if outputs:
        for msg in outputs[-1]:
            print(f"[{msg.author_name or 'user'}]: {msg.text}")

if __name__ == "__main__":
    asyncio.run(main())
```

### Basic Agent (.NET)

```csharp
using Microsoft.Agents.AI;
using Azure.Identity;
using Azure.AI.Projects;

AIAgent agent = new AIProjectClient(
        new Uri("https://your-project.services.ai.azure.com/api/projects/your-project"),
        new AzureCliCredential())
    .AsAIAgent(model: "gpt-5.4-mini",
        instructions: "You are a friendly assistant.");

Console.WriteLine(await agent.RunAsync("What is the largest city in France?"));
```

### Agent Composition (Agent as Tool)

```csharp
AIAgent weatherAgent = client.AsAIAgent(
    model: "gpt-4o-mini",
    instructions: "You answer questions about the weather.",
    name: "WeatherAgent",
    tools: [AIFunctionFactory.Create(GetWeather)]);

AIAgent agent = client.AsAIAgent(
    model: "gpt-4o-mini",
    instructions: "You are a helpful assistant.",
    tools: [weatherAgent.AsAIFunction()]);

Console.WriteLine(await agent.RunAsync("What is the weather in Amsterdam?"));
```

---

## Source URLs

- https://learn.microsoft.com/en-us/agent-framework/ — Agent Framework documentation hub
- https://learn.microsoft.com/en-us/agent-framework/overview/ — Agent Framework overview
- https://learn.microsoft.com/en-us/agent-framework/agents/ — Agent types documentation
- https://learn.microsoft.com/en-us/agent-framework/agents/tools/ — Tools overview
- https://learn.microsoft.com/en-us/agent-framework/workflows/ — Workflows documentation
- https://learn.microsoft.com/en-us/agent-framework/integrations/ — Integrations overview
- https://devblogs.microsoft.com/agent-framework/microsoft-agent-framework-version-1-0/ — v1.0 announcement (Apr 3, 2026)
- https://devblogs.microsoft.com/agent-framework/migrate-your-semantic-kernel-and-autogen-projects-to-microsoft-agent-framework-release-candidate/ — RC migration guide (Feb 19, 2026)
- https://devblogs.microsoft.com/agent-framework/ — Microsoft Agent Framework blog
- https://learn.microsoft.com/en-us/azure/foundry/agents/overview — Foundry Agent Service overview
- https://learn.microsoft.com/en-us/semantic-kernel/ — Semantic Kernel documentation
- https://learn.microsoft.com/en-us/semantic-kernel/frameworks/agent/ — SK Agent Framework
- https://learn.microsoft.com/en-us/semantic-kernel/frameworks/process/process-framework — SK Process Framework
- https://microsoft.github.io/autogen/stable/ — AutoGen documentation
- https://github.com/microsoft/agent-framework — Agent Framework GitHub repo

---

## Follow-On Questions (Directly Relevant)

1. What are the specific middleware hook points and how does the middleware pipeline execute? (deeper architecture)
2. How does checkpointing/hydration work across Azure Durable Functions vs in-process execution?
3. What is the exact YAML schema for declarative workflows?
4. What are the performance benchmarks for multi-agent orchestration patterns?
5. How does the A2A protocol implementation work for cross-runtime agent communication?

## Clarifying Questions

1. Are you targeting .NET, Python, or both for your implementation?
2. Do you need Foundry Agent Service (managed Azure hosting) or self-hosted deployment?
3. Is the SK Process Framework (event-driven business processes) relevant to your use case, or are Agent Framework Workflows sufficient?
