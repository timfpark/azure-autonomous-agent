<!-- markdownlint-disable-file -->
# Event-Driven Trigger Architecture Research

Subagent research investigating trigger architecture patterns for the pilot autonomous agent system built on Microsoft Agent Framework v1.0 with Azure infrastructure.

## Research Topics and Questions

1. How does Azure Functions integrate with Agent Framework for trigger-based activation? What trigger bindings are available (HTTP, Queue, Timer, Event Grid, Service Bus)?
2. How does Azure Durable Functions work with Agent Framework for long-running workflows? How does checkpointing work?
3. What is Azure Event Grid and how does it fit as an event routing layer for triggering agent workflows?
4. What is the role of Azure Service Bus vs Storage Queues for message-based triggers?
5. What are the architecture patterns for event-driven agent activation? (fan-out/fan-in, event sourcing, choreography vs orchestration)
6. How do Azure Durable Functions handle scale-to-zero and cold start for agent workflows?
7. What deployment models are available? (Azure Functions Consumption, Premium, Container Apps, Kubernetes)

---

## 1. Azure Functions Trigger Integration with Agent Framework

### Trigger Bindings Available

Azure Functions provides GA trigger bindings for all required trigger types. The supported bindings table from Microsoft documentation confirms:

| Trigger Type | Python Support | Status |
|---|---|---|
| HTTP and webhooks | Trigger + Output | GA |
| Queue Storage | Trigger + Output | GA |
| Timer | Trigger | GA |
| Event Grid | Trigger + Output | GA |
| Service Bus | Trigger + Output | GA |
| Event Hubs | Trigger + Output | GA |
| Blob Storage | Trigger + Input + Output | GA |
| Model Context Protocol | Trigger + Output | GA (.NET only currently) |

The MCP trigger binding is notable: Azure Functions can now expose functions as MCP endpoints. However, this feature currently supports .NET only and is not available for Python.

### Agent Framework Integration Pattern

The Agent Framework instructions file (`agent-framework.instructions.md`) documents the integration pattern directly:

* Use queue triggers for asynchronous event processing
* Use timer triggers for scheduled maintenance and polling workflows
* Use HTTP triggers for webhook-driven activation
* Use Event Grid triggers for Azure resource event reactions
* Use Durable Functions orchestrators for workflows requiring long-running state

The integration follows a two-layer pattern:

1. Azure Functions trigger layer receives the event and starts a Durable Functions orchestration
2. The orchestration runs Agent Framework Workflows with typed Executors

Example from existing research (`autonomous-agent-system-research.md`):

```python
import azure.functions as func
import azure.durable_functions as df

app = func.FunctionApp()

@app.queue_trigger(arg_name="msg", queue_name="business-events")
@df.durable_client_input(client_name="client")
async def trigger_handler(msg: func.QueueMessage, client: df.DurableOrchestrationClient):
    event_data = msg.get_json()
    instance_id = await client.start_new("resolve_business_problem", client_input=event_data)
```

### Python v2 Programming Model

Azure Functions Python v2 uses decorator-based function definitions. The `FunctionApp` class provides decorators for each trigger type:

* `@app.route()` for HTTP triggers
* `@app.queue_trigger()` for Storage Queue triggers
* `@app.timer_trigger()` for Timer triggers
* `@app.event_grid_trigger()` for Event Grid triggers
* `@app.service_bus_queue_trigger()` for Service Bus triggers

All decorators support async functions natively, which aligns with Agent Framework's async-native design.

---

## 2. Azure Durable Functions and Checkpointing

### Programming Model

Durable Functions adds stateful orchestration to Azure Functions through four component types:

| Component | Role | Binding |
|---|---|---|
| Orchestrator | Coordinates workflow logic | Orchestration trigger |
| Activity | Performs a single unit of work | Activity trigger |
| Entity | Manages a small piece of state | Entity trigger |
| Client | Starts and manages orchestrations | Durable client binding |

Key characteristics:

* Orchestrator code must be deterministic (event sourcing and replay mechanism)
* Activities can run any code, including non-deterministic or long-running operations
* Activities guarantee at-least-once execution (must be idempotent)
* Entities manage durable state with serial operation execution
* Any trigger-based function can act as a client to start orchestrations

### Checkpointing Mechanism

The Durable Task runtime uses event sourcing and replay to manage state:

1. The orchestrator executes until it reaches an `await` on an activity, sub-orchestration, timer, or external event
2. At each await point, the runtime checkpoints the orchestrator state (serializes execution history)
3. If the function host restarts, the runtime replays the event history to rebuild the orchestrator to its last checkpoint
4. Completed activities are not re-executed during replay; their results are retrieved from the event history

This means:
* All custom Pydantic models passed between executors must be serializable
* Checkpointing happens automatically at executor boundaries
* Long-running workflows survive Azure Functions host restarts
* Human-in-the-loop patterns use `WaitForExternalEvent` with zero-cost waiting

### Durable Functions Application Patterns

The documentation describes six built-in patterns:

1. Function chaining: sequential activity execution (A then B then C)
2. Fan-out/fan-in: parallel activity execution with result aggregation
3. Async HTTP APIs: long-running operations with polling endpoints
4. Monitor: recurring process with flexible intervals
5. Human interaction: orchestration pauses, waiting for external approval
6. Aggregator (entities): stateful aggregation across events

### Durable Task Scheduler (Recommended Backend)

The Durable Task Scheduler is the recommended storage provider, replacing the older Azure Storage backend:

* Purpose-built backend-as-a-service optimized for Durable Functions
* Manages state internally without a separate storage account
* Uses a combination of in-memory and persistent storage
* Apps connect via gRPC with TLS, authenticated by identity
* Work items are pushed (not polled), reducing latency
* Supports private endpoints for VNet connectivity

Key features:

* Built-in monitoring dashboard for orchestration visibility
* Multiple task hubs for workload isolation (dev, test, prod)
* Local development emulator (Docker container)
* Autopurge retention policies for state cleanup
* RBAC-secured access

Limitations:

* Maximum payload size: 1 MB for orchestrator inputs/outputs, activity I/O, external events, entity state
* Instance ID length: 100 characters max
* Scheduler quota: 10-25 per region per subscription (depending on SKU)
* Task hub quota: 5-25 per region per subscription (depending on SKU)

Two billing SKUs:

* Dedicated: higher quotas (25 schedulers, 25 task hubs)
* Consumption: lower quotas (10 schedulers, 5 task hubs)

### Agent Framework + Durable Functions Integration

From the Agent Framework research (`microsoft-agent-framework-research.md`), the integration is documented as a preview feature:

* Agent Framework Workflows can run as Durable Functions orchestrations
* Checkpointing at every executor boundary
* Human-in-the-loop via `ExternalInputRequest` / `ExternalInputResponse`
* Tool approval flows pause workflow for human approval of sensitive operations

The Agent Framework instructions state: "Enable checkpointing for workflows triggered by queues, timers, or events" and "Use checkpointing to survive Azure Functions restarts on long-running workflows."

---

## 3. Azure Event Grid as Event Routing Layer

### Overview

Azure Event Grid is a fully managed publish-subscribe service that distributes events using HTTP and MQTT protocols. It supports CloudEvents 1.0 specification for interoperability.

### Two Core Features

1. MQTT messaging: for IoT and device-to-device communication (less relevant for pilot)
2. HTTP event distribution: push and pull delivery modes for application events

### Event Sources Relevant to Pilot

System events (built-in azure resource change notifications):

* Azure resource lifecycle events (creation, deletion, updates)
* Blob storage events (blob created, deleted)
* Azure Monitor alerts
* Azure Policy compliance changes

Custom application events:

* Applications publish custom events to Event Grid topics
* Events are routed to subscribers based on filtering rules

Partner events:

* SaaS provider events consumed through Event Grid

### Delivery Modes

Push delivery:

* Event Grid sends events to destinations (webhooks, Azure Functions, Event Hubs)
* 24-hour retry with exponential backoff
* Best for reactive, event-driven architectures
* No need for applications to poll

Pull delivery:

* Applications connect to Event Grid to consume events
* Full control over when events are consumed
* Supports private link connectivity
* Better for applications that need flow control

### Event Grid as Trigger Router for Agent Workflows

Event Grid fits as a central routing layer in the pilot architecture:

```
External System Events ──> Event Grid ──> Azure Functions (trigger) ──> Durable Functions ──> Agent Framework Workflow
Azure Resource Events  ──> Event Grid ──┘
Custom App Events      ──> Event Grid ──┘
```

Benefits:

* Decouples event producers from the agent system
* Advanced filtering: route only relevant events to specific triggers
* High throughput: millions of events per second
* CloudEvents format provides structured, typed event payloads
* Retry and dead-lettering for reliability

### Event Grid Trigger in Azure Functions

The Event Grid trigger for Azure Functions:

* Receives events pushed from Event Grid topics
* Supports CloudEvent and EventGridEvent schema
* GA for Python
* Can filter on event type, subject, or advanced filters

---

## 4. Azure Service Bus vs Storage Queues

### Storage Queues

Part of Azure Storage infrastructure:

* Message size: up to 64 KB (48 KB with Base64 encoding)
* Queue capacity: up to 5 PiB (storage account limit)
* Delivery guarantee: at-least-once
* Ordering: best-effort FIFO (not guaranteed)
* Max concurrent clients: unlimited
* Receive behavior: non-blocking
* No dead-letter queue (application-managed via DequeueCount)
* Transaction log: yes
* Cost: very low (included with storage account)

Best for:

* Simple queue semantics
* Very large queues (over 80 GB)
* Progress tracking for message processing
* Server-side transaction logging

### Service Bus Queues

Enterprise messaging service with advanced features:

* Message size: up to 256 KB (Standard) or 100 MB (Premium)
* Queue capacity: 1 GB to 80 GB
* Delivery guarantee: at-least-once (Peek & Lock) and at-most-once (Receive & Delete)
* Ordering: guaranteed FIFO (with sessions)
* Receive behavior: blocking with long polling
* Push-style API: yes
* Dead-letter queue: built-in automatic
* Duplicate detection: built-in
* Sessions and message groups: yes
* AMQP 1.0 support: yes
* Transactions: yes (atomic operations)
* Topic/subscription model: yes (publish-subscribe)

Best for:

* Guaranteed FIFO ordering
* Duplicate detection
* Dead-letter handling
* Transactional message processing
* Message sessions (ordered processing per group)
* Publish-subscribe patterns (topics/subscriptions)
* Messages larger than 64 KB

### Recommendation for Pilot

Service Bus is the stronger fit for the pilot system:

* Dead-letter queues are essential for agent workflow error handling (poison messages from failed triggers)
* FIFO ordering with sessions enables ordered event processing per business entity
* Duplicate detection prevents re-processing of the same business event
* Topics/subscriptions enable a single event to trigger multiple workflows
* Long-polling reduces latency compared to Storage Queue polling

Storage Queues may be useful as a secondary option for:

* High-volume, low-priority log or audit event buffering
* Internal queue mechanisms within Durable Functions (the Azure Storage backend uses Storage Queues internally)

### Trigger Configuration Comparison

| Feature | Storage Queue Trigger | Service Bus Trigger |
|---|---|---|
| Max batch size | 32 messages | Configurable |
| Visibility timeout | Configurable | N/A (uses lock) |
| Poison queue | After 5 dequeues (configurable) | Dead-letter queue |
| Max delivery count | Application-managed | Configurable (1-2000) |
| Message lock renewal | Manual via UpdateMessage | Automatic or manual |

---

## 5. Architecture Patterns for Event-Driven Agent Activation

### Pattern 1: Orchestration (Central Coordinator)

A Durable Functions orchestrator coordinates the entire workflow:

```
Trigger ──> Orchestrator ──> Activity A ──> Activity B ──> Activity C ──> Output
                     │──> (parallel) Activity D ──┘
```

Characteristics:

* Central control flow with explicit sequencing
* Built-in error handling, retry, and compensation
* State is managed by the orchestrator
* Ideal for agent workflows with known steps and conditional branching

This maps directly to the Agent Framework Workflow model: Executors are Activities, Edges define routing, the Orchestrator manages state.

### Pattern 2: Fan-Out/Fan-In

Multiple activities run in parallel with results aggregated:

```
Trigger ──> Orchestrator ──> [Activity A, Activity B, Activity C] (parallel) ──> Aggregate ──> Output
```

Characteristics:

* Durable Functions natively supports `task_all()` for parallel execution
* All parallel activities must complete before aggregation
* Useful for gathering data from multiple sources before agent reasoning

Application in pilot: parallel MCP tool calls to gather context from multiple external systems before routing to an LLM agent for reasoning.

### Pattern 3: Monitor (Polling Loop)

A recurring pattern that checks conditions at intervals:

```
Timer/Trigger ──> Check Condition ──> (not met) ──> Wait ──> Check Again
                                  ──> (met) ──> Take Action ──> Output
```

Characteristics:

* Durable Functions timers provide durable delays without consuming compute
* Scale-to-zero between checks
* Useful for monitoring business conditions or system health

Application in pilot: scheduled health checks, SLA monitoring, periodic data quality assessments.

### Pattern 4: Event Sourcing

All state changes are stored as an immutable sequence of events:

Characteristics:

* Durable Functions internally uses event sourcing for orchestrator replay
* Event history provides a complete audit trail
* Enables rebuilding state from events
* Naturally aligns with the observability requirement

Application in pilot: each agent decision and action is recorded as an event, enabling audit, replay, and evaluation.

### Pattern 5: Choreography (Decentralized)

Each service reacts to events independently without a central coordinator:

```
Event A ──> Service 1 ──> Event B ──> Service 2 ──> Event C ──> Service 3
```

Characteristics:

* Loose coupling between services
* Each service owns its own logic
* Harder to track overall workflow state
* More complex error handling

This pattern is less suitable for the pilot system, where the Agent Framework Orchestration provides better visibility and control.

### Pattern 6: Async HTTP API (Request-Reply)

Long-running operations return immediately with a status URL:

```
Client ──> HTTP Trigger ──> Start Orchestration ──> Return 202 + status URL
Client ──> Poll status URL ──> 200 (running) ──> ... ──> 200 (completed + result)
```

Characteristics:

* Durable Functions provides this pattern out of the box via HTTP management APIs
* Client polls for completion
* Ideal for webhook-triggered agent workflows where the caller expects a response

Application in pilot: external systems submit business triggers via webhook and poll for resolution status.

### Recommended Pattern for Pilot

The orchestration pattern (Pattern 1) with fan-out/fan-in (Pattern 2) and async HTTP (Pattern 6) is the recommended combination:

* Orchestration: central Durable Functions orchestrator coordinates Agent Framework Workflow
* Fan-out/fan-in: parallel MCP tool calls for context gathering
* Async HTTP: webhook triggers return immediately, callers poll for results
* Event sourcing: inherent in Durable Functions for audit and replay

---

## 6. Scale-to-Zero and Cold Start

### Scale-to-Zero Behavior by Plan

| Plan | Scale to Zero | Cold Start Mitigation | Max Instances |
|---|---|---|---|
| Flex Consumption | Yes | Always-ready instances (optional) | 1,000 |
| Premium | No (always warm) | Pre-warmed workers | 100 (Linux) |
| Dedicated | No (always on) | Always running | 10-30 |
| Container Apps | Yes (configurable) | Min replicas setting | 300-1,000 |
| Consumption (legacy) | Yes | Pre-warmed placeholders | 100 (Linux) |

### Flex Consumption Plan (Recommended for Pilot)

The Flex Consumption plan is the recommended serverless hosting plan, replacing the legacy Consumption plan:

* Linux only (Python requires Linux)
* Scales from 0 to 1,000 instances
* Per-function scaling: each trigger type scales independently
* Always-ready instances: pre-provisioned instances to reduce cold start latency
* Instance memory sizes: 512 MB, 2,048 MB, or 4,096 MB
* VNet integration: supported (unlike legacy Consumption plan)
* Timeout: 30 minutes default, unbounded maximum
* Billing: execution time + always-ready instance costs

Durable Functions on Flex Consumption:

* Durable Functions triggers (orchestration, activity, entity) share instances and scale together
* Azure Storage and Durable Task Scheduler are the only supported storage providers
* Blob storage trigger only supports Event Grid source

Cold start considerations for agent workflows:

* Agent workflows typically involve LLM API calls (100ms-10s) that dominate latency
* Cold start adds 1-5 seconds for Python function initialization
* Always-ready instances eliminate cold start for the trigger function
* The Durable Functions orchestrator runs on separate instances from activities
* Consider 2-4 always-ready instances for the Durable Functions scale group

### Premium Plan Alternative

For workloads requiring continuous readiness:

* Pre-warmed workers ensure no cold starts
* Higher base cost but more predictable latency
* Better for production workloads with strict SLA requirements
* VNet integration supported
* Up to 100 instances on Linux

### Container Apps Alternative

For workloads requiring custom containers:

* Deploy agent workflows as containerized function apps
* Run alongside other microservices
* GPU compute support for LLM inference (if using local models)
* Event-driven scaling with KEDA
* Min replicas setting controls cold start behavior

---

## 7. Deployment Models

### Comparison Matrix

| Feature | Flex Consumption | Premium | Dedicated | Container Apps |
|---|---|---|---|---|
| Billing model | Pay-per-execution + always-ready | Pre-warmed + execution | Fixed (App Service) | Consumption or dedicated |
| Scale to zero | Yes | No | No | Yes (configurable) |
| Max instances | 1,000 | 100 | 10-30 | 300-1,000 |
| VNet support | Yes | Yes | Yes | Yes |
| Cold start mitigation | Always-ready instances | Pre-warmed workers | Always on | Min replicas |
| Max timeout | Unbounded | Unbounded | Unbounded | Unbounded |
| Custom containers | No | Yes | Yes | Yes (required) |
| GPU support | No | No | No | Yes |
| Durable Functions | Yes | Yes | Yes | Yes |
| OS | Linux only | Linux or Windows | Linux or Windows | Linux only |
| Python 3.12 | Yes | Yes | Yes | Yes |

### Recommendation for Pilot

Flex Consumption is the recommended starting deployment model:

* Pay-per-execution aligns with event-driven, variable workload patterns
* Scale to zero reduces costs during idle periods
* Per-function scaling optimizes resource allocation
* VNet support enables secure connectivity to Azure services
* Always-ready instances provide cold start mitigation for critical triggers
* Scale to 1,000 instances handles burst workloads
* Linux-only is acceptable (required for Python)

Migration path: if latency requirements tighten or costs become unpredictable, upgrade to Premium plan. If custom container requirements emerge (local LLM hosting, specialized dependencies), migrate to Container Apps.

---

## Key Discoveries

### 1. Flex Consumption Plan Is the Recommended Serverless Host

The legacy Consumption plan is officially retired for Linux. Flex Consumption is the replacement, offering per-function scaling, VNet support, and always-ready instances. This is the correct starting point for pilot's serverless agent hosting.

### 2. Durable Task Scheduler Replaces Azure Storage as Backend

The Durable Task Scheduler is the recommended backend for Durable Functions, replacing the Azure Storage-based approach. It provides a purpose-built service with lower latency (push-based instead of polling), built-in dashboard, and managed state persistence. This reduces operational complexity.

### 3. Service Bus Is Preferred Over Storage Queues for Agent Triggers

Service Bus provides dead-letter queues, duplicate detection, FIFO ordering with sessions, and topics/subscriptions. These features are essential for reliable agent trigger processing. Storage Queues are simpler but lack the error-handling capabilities required for production agent workflows.

### 4. Event Grid Serves as Central Event Router

Event Grid decouples event producers from the agent system, supporting system events (Azure resource changes), custom application events, and partner SaaS events. Push delivery to Azure Functions triggers provides reactive, low-latency event processing with 24-hour retry and dead-lettering.

### 5. Orchestration Pattern Maps Directly to Agent Framework

The Durable Functions orchestration pattern (orchestrator + activities) maps directly to the Agent Framework Workflow model (WorkflowBuilder + Executors + Edges). The orchestrator manages state and routing, activities execute Executor logic, and checkpointing happens at every boundary.

### 6. MCP Trigger Is .NET Only

The Model Context Protocol trigger binding for Azure Functions is GA but currently supports .NET only, not Python. For the Python-based pilot system, MCP tools are consumed by agents (not exposed as triggers). Exposing agent workflows as MCP endpoints would require an HTTP trigger wrapper.

### 7. Cold Start Is Manageable for Agent Workflows

Agent workflows inherently involve LLM API calls (100ms-10s latency), which dominate the overall execution time. Cold start latency (1-5s for Python) is a small fraction of total workflow time. Always-ready instances in Flex Consumption mitigate cold start for time-critical triggers.

---

## Cross-References

### Workspace Research

* `autonomous-agent-system-research.md` in `.copilot-tracking/research/2026-04-08/`: primary architecture research with implementation details
* `microsoft-agent-framework-research.md` in `.copilot-tracking/research/subagents/2026-04-08/`: Agent Framework deep dive including Durable Functions integration details
* `event-driven-agent-architecture-research.md` in `.copilot-tracking/research/2026-04-09/`: parent research task outlining the full architecture scope
* `agent-framework.instructions.md` in `.github/instructions/agent-framework/`: project conventions for Azure Functions integration
* ADR-0002 in `docs/decisions/0002-select-agent-orchestration-framework.md`: decision record selecting Agent Framework

### External References

* Azure Functions triggers and bindings: [https://learn.microsoft.com/en-us/azure/azure-functions/functions-triggers-bindings](https://learn.microsoft.com/en-us/azure/azure-functions/functions-triggers-bindings)
* Azure Durable Functions overview: [https://learn.microsoft.com/en-us/azure/azure-functions/durable/durable-functions-overview](https://learn.microsoft.com/en-us/azure/azure-functions/durable/durable-functions-overview)
* Durable Task Scheduler: [https://learn.microsoft.com/en-us/azure/durable-task/scheduler/durable-task-scheduler](https://learn.microsoft.com/en-us/azure/durable-task/scheduler/durable-task-scheduler)
* Durable Functions programming model: [https://learn.microsoft.com/en-us/azure/durable-task/common/programming-model-overview](https://learn.microsoft.com/en-us/azure/durable-task/common/programming-model-overview)
* Azure Event Grid overview: [https://learn.microsoft.com/en-us/azure/event-grid/overview](https://learn.microsoft.com/en-us/azure/event-grid/overview)
* Storage Queues vs Service Bus Queues: [https://learn.microsoft.com/en-us/azure/service-bus-messaging/service-bus-azure-and-service-bus-queues-compared-contrasted](https://learn.microsoft.com/en-us/azure/service-bus-messaging/service-bus-azure-and-service-bus-queues-compared-contrasted)
* Azure Functions hosting options: [https://learn.microsoft.com/en-us/azure/azure-functions/functions-scale](https://learn.microsoft.com/en-us/azure/azure-functions/functions-scale)
* Flex Consumption plan: [https://learn.microsoft.com/en-us/azure/azure-functions/flex-consumption-plan](https://learn.microsoft.com/en-us/azure/azure-functions/flex-consumption-plan)

---

## Follow-On Questions

1. What are the specific Python SDK APIs for Azure Durable Functions v2 programming model? How do orchestrators, activities, and entities look in Python v2 syntax?
2. How does the Durable Task Scheduler emulator integrate with local Agent Framework development? What is the local development workflow?
3. What are the specific Event Grid event schemas for common Azure resource events that pilot would consume?
4. How does the Durable Task Scheduler dashboard integrate with Azure Monitor and Application Insights for unified observability?
5. What are the cost implications of Flex Consumption with always-ready instances vs Premium plan for a medium-scale agent workload?

---

## Clarifying Questions

1. What are the expected trigger volume and patterns? (bursts vs steady stream, events per hour/day)
2. Are there latency requirements for trigger-to-action time? (real-time, near-real-time, best-effort)
3. Which Azure resource events need to trigger agent workflows? (specific Azure services)
4. Is there a preference for Durable Task Scheduler vs Azure Storage as the Durable Functions backend?
5. Are there any existing Azure infrastructure constraints (VNet requirements, private endpoints, region preferences)?
