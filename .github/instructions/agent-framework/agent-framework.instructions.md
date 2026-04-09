---
description: "Microsoft Agent Framework v1.0 conventions and patterns for the pilot project"
applyTo: "**/*.py"
---

# Agent Framework Instructions

These conventions govern how the pilot project uses Microsoft Agent Framework v1.0 (PyPI: `agent-framework`). The framework separates deterministic Workflows from LLM-driven Agents as first-class primitives.

## Deterministic-First Principle

If you can write a function to handle the task, do that instead of using an AI agent. Reserve LLM-driven agents for tasks requiring reasoning, natural language understanding, or open-ended decision-making.

| Use case                                      | Approach   |
|-----------------------------------------------|------------|
| Well-defined steps with explicit control       | Workflow   |
| Open-ended or conversational task              | Agent      |
| Data validation, transformation, routing       | Workflow   |
| Summarization, classification requiring NLU    | Agent      |
| Multiple agents or functions must coordinate   | Workflow   |

## Workflows

Workflows use graph-based execution with typed Executors and conditional Edges.

### Executors

* Keep each executor focused on a single responsibility
* Use pure functions (no LLM) for deterministic executors: validation, transformation, formatting, routing
* Return typed Pydantic models from executors for downstream type safety
* Use `ctx.yield_output()` to provide workflow results to callers

```python
from agent_framework import Executor, ExecutorContext

class ClassifyTriggerExecutor(Executor):
    async def execute(self, ctx: ExecutorContext) -> DetectionResult:
        event = ctx.input
        # Deterministic classification: no LLM needed
        if event.severity == "critical":
            return DetectionResult(route="immediate_action", confidence=1.0)
        return DetectionResult(route="queue_for_review", confidence=1.0)
```

### Edges and Routing

* Use switch-case edge groups for deterministic one-of-N routing
* Define edge conditions based on typed executor outputs, not raw strings
* Add a default edge for unexpected routing values to prevent silent failures

```python
from agent_framework import WorkflowBuilder

workflow = (
    WorkflowBuilder()
    .add_executor("classify", ClassifyTriggerExecutor())
    .add_executor("immediate", ImmediateActionExecutor())
    .add_executor("review", QueueForReviewExecutor())
    .add_switch_edge("classify", {
        "immediate_action": "immediate",
        "queue_for_review": "review",
    })
    .build()
)
```

### Checkpointing

* Enable checkpointing for workflows triggered by queues, timers, or events
* Use checkpointing to survive Azure Functions restarts on long-running workflows
* Test checkpoint serialization for all custom Pydantic models passed between executors

## Agents

Use agents when the task requires LLM reasoning. Configure agents with narrow instructions and explicit tool sets.

### Agent Configuration

* Write agent instructions as concise system prompts focused on the specific task
* Provide only the tools the agent needs; avoid giving agents broad tool access
* Use service connectors for model provider abstraction (Azure OpenAI primary)
* Set temperature and other model parameters appropriate to the task (lower for deterministic-style tasks)

```python
from agent_framework import AIAgent

agent = AIAgent(
    model="gpt-4o",
    instructions="You classify support tickets into categories. Respond with only the category name.",
    tools=[lookup_knowledge_base],
)
```

### Multi-Agent Orchestration

* Prefer sequential orchestration when agent outputs feed subsequent agents
* Use concurrent orchestration only when agent tasks are independent
* Apply handoff patterns when context or specialization changes between stages
* Keep orchestration logic in Workflows; agents should not call other agents directly

## MCP Tools

MCP tools provide external system interactions. The framework supports stdio, HTTP, and WebSocket transports.

### Tool Design

* Define MCP tools with clear, typed input and output schemas
* Validate inputs at the tool boundary before executing external calls
* Include OpenTelemetry context propagation for distributed tracing
* Set appropriate approval modes: use `always_require` for destructive or costly operations

```python
from agent_framework import MCPStdioTool

mcp_tool = MCPStdioTool(
    command="npx",
    args=["-y", "@azure/devops-mcp-server"],
    approval_mode="always_require",
)
tools = await mcp_tool.load_tools()
```

### Tool Selection

* Use deterministic tool invocation in Workflow Executors when the tool and parameters are known at design time
* Use LLM-selected tool invocation in Agents when the tool choice depends on runtime context
* Wrap frequently used tool invocations in typed helper functions for reuse across executors

## Azure Functions Integration

### Triggers

* Use queue triggers for asynchronous event processing
* Use timer triggers for scheduled maintenance and polling workflows
* Use HTTP triggers for webhook-driven activation
* Use Event Grid triggers for Azure resource event reactions

### Durable Functions

* Use Durable Functions orchestrators for workflows requiring long-running state
* Keep activity functions idempotent for safe retry behavior
* Use the Durable Task Scheduler dashboard for operational visibility

## Observability

* Instrument all executors and agents with OpenTelemetry spans
* Include `correlation_id` in all log entries and telemetry for end-to-end tracing
* Use structured logging (`structlog` or `logging` with JSON formatters)
* Export telemetry to Azure Monitor and Application Insights

```python
from opentelemetry import trace

tracer = trace.get_tracer(__name__)

class ProcessEventExecutor(Executor):
    async def execute(self, ctx: ExecutorContext) -> ProcessResult:
        with tracer.start_as_current_span("process_event") as span:
            span.set_attribute("event.type", ctx.input.event_type)
            span.set_attribute("correlation_id", ctx.input.correlation_id)
            return await self._process(ctx.input)
```

## Testing Agent Framework Components

* Test deterministic executors with unit tests: provide typed input, assert typed output
* Test edge routing independently by verifying routing decisions for each executor output
* Mock LLM responses when testing agents: assert prompt construction and tool invocation sequences
* Use integration tests for full workflow execution with checkpointing enabled
* Test MCP tool interactions against local stubs or recorded responses
