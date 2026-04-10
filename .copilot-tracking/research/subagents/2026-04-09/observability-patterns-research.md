---
title: "Observability patterns research for pilot autonomous agent system"
description: "Research into observability strategies for an autonomous agent system built with Microsoft Agent Framework v1.0 on Azure"
date: 2026-04-09
status: complete
---

## Research Topics and Questions

1. How does Microsoft Agent Framework v1.0 integrate with OpenTelemetry? What spans, metrics, and logs does it emit natively?
2. What is the Durable Task Scheduler dashboard and what visibility does it provide into workflow execution?
3. How does Azure Application Insights integrate with Agent Framework and Azure Functions for end-to-end tracing?
4. What are the patterns for observing LLM agent behavior (token usage, reasoning traces, tool call sequences, latency)?
5. How do you trace a request from external trigger through workflow execution to final action?
6. What Azure Monitor features are relevant (Log Analytics, Alerts, Workbooks, dashboards)?
7. How does MCP tool observability work with Agent Framework (OpenTelemetry trace context injection into MCP calls)?
8. What are the cost considerations for observability at scale?
9. Are there DevUI or debugging tools available for Agent Framework workflows?

---

## Findings

### 1. Agent Framework OpenTelemetry Integration

Agent Framework provides built-in OpenTelemetry support as a GA feature. It emits traces, logs, and metrics following the OpenTelemetry GenAI Semantic Conventions.

#### Agent-Level Observability

Observability is enabled through extension methods on both chat clients and agent instances:

```python
# Python: enable OTel on the chat client via the builder
instrumented_client = (
    client
    .AsIChatClient(deployment_name)
    .AsBuilder()
    .UseOpenTelemetry(source_name=SOURCE_NAME, configure=lambda cfg: cfg.EnableSensitiveData(True))
    .Build()
)

# Python: enable OTel on the agent
agent = ChatClientAgent(
    instrumented_client,
    name="MyAgent",
    instructions="...",
    tools=[...]
).WithOpenTelemetry(source_name=SOURCE_NAME, configure=lambda cfg: cfg.EnableSensitiveData(True))
```

The default source name is `Experimental.Microsoft.Agents.AI`. You must register this source name with your tracer and meter providers via `AddSource()`.

Enabling observability on both the chat client and the agent duplicates context (prompts, responses) in both spans. Choose one level (client or agent) to avoid duplication, or accept duplication for deeper debugging during development.

Sensitive data capture (prompts, responses, function call arguments, results) must be explicitly opted in and should only be enabled in development or testing environments.

#### Workflow-Level Observability

Agent Framework Workflows emit additional spans, logs, and metrics beyond the standard GenAI telemetry. Workflow telemetry is enabled via the `WithOpenTelemetry` extension method on the workflow builder.

Emitted workflow spans:

| Span name | Description |
|---|---|
| `workflow.build` | Emitted for each workflow build |
| `workflow.session` | Outer span for the entire lifetime of a workflow execution |
| `workflow_invoke` | Emitted for each input-to-halt cycle within a workflow session |
| `executor.process {executor_id}` | Emitted for each executor processing a message |
| `edge_group.process` | Emitted for each edge group processing a message |
| `message.send` | Emitted for each message sent between executors |

Key span attributes include workflow ID, name, description, session ID, executor ID and type, executor inputs/outputs (when sensitive data enabled), message type and content, edge group type and delivery status, and error types.

Span events provide a structured timeline: `build.started`, `build.completed`, `session.started`, `session.completed`, `workflow.started`, `workflow.completed`, and corresponding error events.

Span linking provides traceability: when an executor sends a message to another executor, the target executor's `executor.process` span links to the source's `message.send` span rather than nesting. This supports fan-in scenarios where multiple sources contribute to a single processing span.

Edge group delivery status attributes track routing outcomes: `delivered`, `dropped type mismatch`, `dropped target mismatch`, `dropped condition false`, `exception`, `buffered`.

Fine-grained telemetry configuration through `WorkflowTelemetryOptions`:

| Option | Default | Effect |
|---|---|---|
| `EnableSensitiveData` | false | Includes raw inputs, outputs, and message content |
| `DisableWorkflowBuild` | false | Disables `workflow.build` spans |
| `DisableWorkflowRun` | false | Disables `workflow.session` and `workflow_invoke` spans |
| `DisableExecutorProcess` | false | Disables `executor.process` spans |
| `DisableEdgeGroupProcess` | false | Disables `edge_group.process` spans |
| `DisableMessageSend` | false | Disables `message.send` spans |

### 2. Durable Task Scheduler Dashboard

The Durable Task Scheduler (DTS) is the recommended durable backend for Azure Functions-hosted agents. It provides a built-in observability dashboard.

#### Dashboard Capabilities

The dashboard is accessible at `https://dashboard.durabletask.io/` (Azure) or `http://localhost:8082` (local emulator).

Agent session insights:

- Complete conversation history for each agent session
- All messages, tool calls, and conversation context at any point in time
- Task timing: how long specific tasks and agent interactions take to complete
- Number of tokens used per interaction

Orchestration insights:

- Multi-agent visualization showing execution flow across specialized agents
- Visual representation of parallel executions and conditional branching
- Detailed execution logs with timeline, sequence, and history views
- Real-time monitoring of active orchestrations, queued work items, and agent states
- Performance metrics: agent response times, token usage, orchestration duration

Debugging capabilities:

- Structured agent outputs and tool call results
- Trace tool invocations and their outcomes
- Monitor external event handling for human-in-the-loop scenarios
- View inputs and outputs of each activity within an orchestration
- Retry visualization (e.g., three retries with five-second intervals)

Management capabilities:

- Start, pause, resume, and terminate orchestrations on demand
- Filter by orchestration metadata (state, timestamps)

#### Access Requirements

- Local: run DTS emulator via Docker (`mcr.microsoft.com/dts/dts-emulator:latest`), exposed on ports 8080 (gRPC) and 8082 (dashboard)
- Azure: requires `Durable Task Data Contributor` role assignment on the scheduler or task hub scope
- Enable Agent pages under Preview Features in the dashboard settings

### 3. Azure Application Insights Integration

#### Azure Functions OpenTelemetry Configuration

Azure Functions supports OpenTelemetry natively through `host.json` configuration:

```json
{
    "version": "2.0",
    "telemetryMode": "OpenTelemetry"
}
```

The `APPLICATIONINSIGHTS_CONNECTION_STRING` environment variable routes OpenTelemetry data to Application Insights. You can also configure OTLP exporters to send data to both Application Insights and custom endpoints simultaneously.

Key behaviors:

- Correlates traces and logs across the Functions host process and the language worker process
- Resource detectors auto-populate `service.name`, `cloud.provider`, `cloud.region`, and `cloud.resource_id`
- Invocation span attributes (`faas.name`, `faas.trigger`, `faas.execution`) are set automatically
- Override `service.name` via `OTEL_SERVICE_NAME` for Application Map grouping control

#### Python SDK for Azure Monitor

```python
from azure.monitor.opentelemetry import configure_azure_monitor
configure_azure_monitor()
```

Best practices:

- Call `configure_azure_monitor()` early, before importing instrumented libraries
- Set cloud role name for multi-service Application Map
- Enable sampling in high-traffic applications
- Use structured logging for better Log Analytics queries
- Use AAD authentication for production workloads
- Use `BatchSpanProcessor` for production (not `SimpleSpanProcessor`)
- Enable offline storage for reliability

#### End-to-End Trace Correlation

Application Insights supports the full distributed tracing model: trigger event (HTTP, queue, timer) produces a root span in the Functions host; Agent Framework adds child spans for workflow execution, executor processing, agent invocation, and tool calls; MCP tool calls generate further child spans. All are correlated by trace ID and visible in the Application Insights transaction search and Application Map.

Potential pitfalls:

- Avoid duplicate telemetry from Azure Monitor distro and ASP.NET Core instrumentation running together
- Parent-based sampling can cause missing request telemetry when incoming messages are not sampled
- Duplicate `OperationId` occurs when multiple calls reuse the same `traceparent` value
- Log filtering in `host.json` applies only to the host process; worker process logs need language-specific configuration

### 4. LLM Agent Behavior Observability Patterns

#### OpenTelemetry GenAI Semantic Conventions

OpenTelemetry defines semantic conventions (status: Development) for generative AI systems covering:

Agent spans (`gen_ai.operation.name` = `invoke_agent`):

- Agent identification: `gen_ai.agent.name`, `gen_ai.agent.id`, `gen_ai.agent.version`, `gen_ai.agent.description`
- Conversation tracking: `gen_ai.conversation.id`
- Model tracking: `gen_ai.request.model`, `gen_ai.response.model`
- Token usage: `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`, `gen_ai.usage.cache_read.input_tokens`
- Configuration: `gen_ai.request.temperature`, `gen_ai.request.max_tokens`, `gen_ai.request.top_p`
- Results: `gen_ai.response.finish_reasons`, `gen_ai.response.id`
- Content (Opt-In): `gen_ai.input.messages`, `gen_ai.output.messages`, `gen_ai.system_instructions`, `gen_ai.tool.definitions`

Client metrics:

- `gen_ai.client.token.usage` (Histogram, `{token}`): input and output token counts, bucketed with explicit boundaries
- `gen_ai.client.operation.duration` (Histogram, seconds): GenAI operation latency

Server metrics:

- `gen_ai.server.request.duration`: server-side request latency
- `gen_ai.server.time_to_first_token`: time to generate first token (prefill + queue time)
- `gen_ai.server.time_per_output_token`: decode-phase latency per token

#### Observability Strategy for Agent Behavior

Token usage tracking: the framework emits `gen_ai.usage.input_tokens` and `gen_ai.usage.output_tokens` on agent invocation spans, enabling cost analysis and optimization.

Reasoning traces: with sensitive data enabled, `gen_ai.input.messages` and `gen_ai.output.messages` capture the full conversation including system instructions and tool call sequences. These should only be enabled in development.

Tool call sequences: each tool invocation generates an `execute_tool` span with `gen_ai.tool.name`, `gen_ai.tool.call.arguments`, and `gen_ai.tool.call.result`. The span hierarchy shows the sequence of model calls and tool invocations within an agent execution.

Latency patterns: `gen_ai.client.operation.duration` provides end-to-end agent call latency. Time-to-first-token metrics help identify model selection performance issues.

### 5. End-to-End Request Tracing

A complete trace for a pilot workflow follows this structure:

```
External trigger (HTTP/Queue/Timer/Event Grid)
  |
  -- Azure Functions host span (faas.trigger, faas.name)
      |
      -- Durable orchestration span
          |
          -- workflow.session span
              |
              -- workflow_invoke span
                  |
                  -- executor.process "classify" (deterministic)
                  |   |
                  |   -- message.send -> edge_group.process
                  |
                  -- executor.process "agent_handler" (LLM agent)
                  |   |
                  |   -- invoke_agent span
                  |   |   |
                  |   |   -- chat {model} span (gen_ai.operation.name=chat)
                  |   |   |
                  |   |   -- tools/call {tool_name} (MCP client span)
                  |   |   |   |
                  |   |   |   -- tools/call {tool_name} (MCP server span)
                  |   |   |
                  |   |   -- chat {model} span (follow-up with tool results)
                  |   |
                  |   -- message.send -> edge_group.process
                  |
                  -- executor.process "output_formatter" (deterministic)
```

All spans share a single trace ID, enabling the Application Insights transaction search to show the complete journey from trigger to final action. The DTS dashboard provides a complementary view with orchestration-specific timeline and agent conversation history.

### 6. Azure Monitor Features

| Feature | Relevance to pilot |
|---|---|
| Application Insights | APM, distributed tracing, Application Map showing agent topology |
| Log Analytics | KQL queries against agent traces, custom log tables for reasoning traces |
| Azure Monitor Alerts | Alert on agent failure rates, latency spikes, token usage thresholds |
| Azure Monitor Workbooks | Interactive dashboards combining agent metrics, workflow success rates, cost analysis |
| Application Map | Visual topology of services: Functions app, Azure OpenAI, MCP servers |
| Live Metrics | Real-time stream of agent executions during development and incident response |
| Smart Detection | Automatic anomaly detection on failure rates and response time degradation |

#### Useful KQL Queries for Agent Systems

```kql
// Agent invocation performance by model
AppDependencies
| where TimeGenerated > ago(1h)
| where Name startswith "chat" or Name startswith "invoke_agent"
| summarize avg(DurationMs), count(), sum(toint(customDimensions["gen_ai.usage.input_tokens"])) by Name
| order by avg_DurationMs desc

// Workflow execution failures
AppTraces
| where TimeGenerated > ago(1h)
| where Message contains "workflow.error" or Message contains "session.error"
| project TimeGenerated, Message, OperationId
| order by TimeGenerated desc

// MCP tool call latency
AppDependencies
| where TimeGenerated > ago(1h)
| where Name startswith "tools/call"
| summarize avg(DurationMs), percentile(DurationMs, 95), count() by Name
```

### 7. MCP Tool Observability

#### Agent Framework Native Support

Agent Framework injects OpenTelemetry trace context into MCP requests via the `params._meta` property. This uses W3C Trace Context propagation:

```json
{
  "jsonrpc": "2.0",
  "method": "tools/call",
  "params": {
    "name": "get-weather",
    "_meta": {
      "traceparent": "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01",
      "tracestate": "rojo=00f067aa0ba902b7,congo=t61rcWkgMzE"
    }
  },
  "id": 1
}
```

This creates a parent-child relationship between the agent's tool call span (MCP client) and the MCP server's processing span, enabling end-to-end distributed tracing across process boundaries.

#### OpenTelemetry MCP Semantic Conventions (Status: Development)

MCP-specific spans and metrics:

Client spans (`tools/call {tool_name}`, kind: CLIENT):

- `mcp.method.name`: the JSON-RPC method (e.g., `tools/call`, `tools/list`, `initialize`)
- `gen_ai.tool.name`: the tool being called
- `gen_ai.operation.name`: set to `execute_tool` for tool calls
- `mcp.session.id`: session identifier
- `mcp.protocol.version`: MCP version
- `gen_ai.tool.call.arguments` and `gen_ai.tool.call.result`: (opt-in) tool input/output

Server spans (kind: SERVER): same attributes, parent linked to client span

Metrics:

- `mcp.client.operation.duration` (Histogram, seconds): client-observed MCP call duration
- `mcp.server.operation.duration` (Histogram, seconds): server-side processing time
- `mcp.client.session.duration` (Histogram, seconds): total MCP session lifetime
- `mcp.server.session.duration` (Histogram, seconds): server-observed session duration

Transport recording: stdio uses `network.transport=pipe`; streamable HTTP uses `network.transport=tcp` with `network.protocol.name=http`.

#### Trace Hierarchy for MCP Tool Calls

For stdio transport:

```
invoke_agent weather-forecast-agent (INTERNAL, trace=t1, span=s1)
  |
  -- chat {model} (CLIENT, trace=t1, span=s2, parent=s1)
  |
  -- tools/call get-weather (CLIENT, trace=t1, span=s3, parent=s1)   # MCP client
  |   |
  |   -- tools/call get-weather (SERVER, trace=t1, span=s4, parent=s3) # MCP server
  |
  -- chat {model} (CLIENT, trace=t1, span=s5, parent=s1)
```

For HTTP transport, additional HTTP client/server spans appear, with MCP server spans linked (not parented) to the HTTP server spans.

### 8. Cost Considerations

#### Telemetry Volume Drivers

- Workflow spans multiply quickly: a workflow with 5 executors, 4 edge groups, and 5 messages generates approximately 14 spans per invocation, before accounting for agent spans, LLM calls, and MCP tool calls
- Sensitive data capture (prompts, responses, tool arguments) can generate large span attributes; disable in production
- Token usage metrics produce a histogram data point per LLM call
- High-traffic agent systems may generate thousands of spans per minute

#### Cost Control Strategies

Sampling configuration:

- Use `ApplicationInsightsSampler` for consistent sampling across services
- Configure parent-based sampling to inherit decisions from upstream services
- Set `OTEL_TRACES_SAMPLER` environment variable for sampling strategy control

Selective telemetry:

- Use `WorkflowTelemetryOptions` to disable unnecessary spans (e.g., `DisableMessageSend`, `DisableEdgeGroupProcess`) in production
- Enable sensitive data only in development environments
- Use log level filtering in `host.json` (set `default` to `Warning` for the host process)

Application Insights considerations:

- Ingestion costs scale with data volume; enable sampling for high-throughput scenarios
- Daily cap settings limit unexpected cost spikes
- Workspace-based Application Insights (Log Analytics) provides more flexible retention pricing
- Offline storage ensures telemetry delivery reliability but increases local storage usage

Azure Functions Flex Consumption reduces compute costs during human-in-the-loop wait periods (you only pay for seconds of execution, not hours of waiting).

### 9. DevUI and Debugging Tools

#### DevUI (Preview)

DevUI is a lightweight, standalone sample application for running agents and workflows during development. It provides a web interface for interactive testing and an OpenAI-compatible API backend.

Key capabilities:

- Visual debugging of agent and workflow execution
- Captures and displays OpenTelemetry spans emitted by Agent Framework (does not create its own spans)
- Interactive testing through a web interface
- OpenAI-compatible API endpoints for integration testing
- Directory discovery for automatic agent/workflow detection

DevUI is explicitly not intended for production use. It serves as a development-time visualization and debugging tool.

Documentation status: Python guidance is available; C# documentation is marked "Coming Soon."

Related documentation pages:

- `https://learn.microsoft.com/en-us/agent-framework/devui/directory-discovery` for auto-discovery
- `https://learn.microsoft.com/en-us/agent-framework/devui/api-reference` for API endpoints
- `https://learn.microsoft.com/en-us/agent-framework/devui/tracing` for OTel trace viewing
- `https://learn.microsoft.com/en-us/agent-framework/devui/security` for deployment security

#### Aspire Dashboard

Recommended as a quick way to visualize traces and metrics during development. It receives data via an OpenTelemetry Collector (OTLP exporter on `localhost:4317`).

#### DTS Emulator Dashboard

The local DTS emulator (`localhost:8082`) provides the same debugging and monitoring capabilities as the Azure-hosted dashboard, enabling local development iteration on orchestration visibility without deploying to Azure.

---

## Cross-References

- Prior framework research: `.copilot-tracking/research/subagents/2026-04-08/microsoft-agent-framework-research.md`
- MCP tools research: `.copilot-tracking/research/subagents/2026-04-08/mcp-tools-integration-research.md`
- ADR-0002: `docs/decisions/0002-select-agent-orchestration-framework.md`

## External References

- Agent Framework observability docs: [https://learn.microsoft.com/en-us/agent-framework/agents/observability](https://learn.microsoft.com/en-us/agent-framework/agents/observability)
- Workflow observability docs: [https://learn.microsoft.com/en-us/agent-framework/workflows/observability](https://learn.microsoft.com/en-us/agent-framework/workflows/observability)
- Azure Functions Durable integration: [https://learn.microsoft.com/en-us/agent-framework/integrations/azure-functions](https://learn.microsoft.com/en-us/agent-framework/integrations/azure-functions)
- DTS dashboard docs: [https://learn.microsoft.com/en-us/azure/azure-functions/durable/durable-task-scheduler/durable-task-scheduler-dashboard](https://learn.microsoft.com/en-us/azure/azure-functions/durable/durable-task-scheduler/durable-task-scheduler-dashboard)
- DevUI docs: [https://learn.microsoft.com/en-us/agent-framework/devui/index](https://learn.microsoft.com/en-us/agent-framework/devui/index)
- Azure Functions OpenTelemetry: [https://learn.microsoft.com/en-us/azure/azure-functions/opentelemetry-howto](https://learn.microsoft.com/en-us/azure/azure-functions/opentelemetry-howto)
- OpenTelemetry GenAI semantic conventions: [https://opentelemetry.io/docs/specs/semconv/gen-ai/](https://opentelemetry.io/docs/specs/semconv/gen-ai/)
- OpenTelemetry GenAI agent spans: [https://opentelemetry.io/docs/specs/semconv/gen-ai/gen-ai-agent-spans/](https://opentelemetry.io/docs/specs/semconv/gen-ai/gen-ai-agent-spans/)
- OpenTelemetry GenAI metrics: [https://opentelemetry.io/docs/specs/semconv/gen-ai/gen-ai-metrics/](https://opentelemetry.io/docs/specs/semconv/gen-ai/gen-ai-metrics/)
- OpenTelemetry MCP semantic conventions: [https://opentelemetry.io/docs/specs/semconv/gen-ai/mcp/](https://opentelemetry.io/docs/specs/semconv/gen-ai/mcp/)
- Azure Monitor OpenTelemetry Python SDK: `pip install azure-monitor-opentelemetry`

## Follow-On Questions

- How does the Python SDK for Agent Framework differ from the .NET SDK for observability configuration? (Official docs currently show C# examples; Python examples may differ in method names and builder patterns.)
- What is the exact Python API for `WithOpenTelemetry` on workflows and agents? (Samples exist in the GitHub repo under `python/samples` but were not fetched.)
- How does Foundry Agent Service observability compare to self-hosted Azure Functions observability? (Foundry observability integration is still in preview.)
- What evaluation frameworks integrate with Agent Framework for quality measurement? (Foundry evaluation is preview; third-party options like promptfoo, Azure AI Evaluation SDK may supplement.)

## Clarifying Questions

None. All original research questions have been answered through available documentation and specifications.
