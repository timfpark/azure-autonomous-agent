# Workflow Execution Patterns Research

## Research Topics and Questions

1. What workflow patterns does Agent Framework support? (sequential, parallel, fan-out/fan-in, sub-workflows, conditional branching)
2. How do Workflows compose deterministic Executors with LLM Agents? What are the integration patterns?
3. How does error handling and retry work in Agent Framework Workflows? What happens when an executor or agent fails?
4. How does the Workflow state machine work? What is the execution model?
5. How do you implement human-in-the-loop patterns in Agent Framework? (approval gates, escalation)
6. What are the patterns for workflow versioning and migration when workflow definitions change?
7. How does Azure Durable Functions orchestration relate to Agent Framework Workflows? Are they the same or layered?
8. What are the limits and constraints? (execution time, state size, concurrency)
9. How do you test workflows? (unit testing executors, integration testing workflow graphs)
10. What is the middleware system in Agent Framework? How does it intercept workflow/agent execution?

---

## 1. Supported Workflow Patterns

Agent Framework Workflows use a graph-based architecture with typed Executors and Edges. The following patterns are GA in v1.0.

### Sequential (Pipeline)

Connect executors in a chain where output from one feeds the next.

```python
workflow = (
    WorkflowBuilder(start_executor=upper_case)
    .add_edge(upper_case, reverse_text)
    .build()
)
```

### Conditional Branching (If/Else)

Route messages to different executors based on runtime conditions. Condition functions receive the upstream output and return a boolean.

```python
workflow = (
    WorkflowBuilder(spam_detector)
    .add_edge(spam_detector, email_assistant, condition=lambda r: not r.is_spam)
    .add_edge(spam_detector, handle_spam, condition=lambda r: r.is_spam)
    .build()
)
```

### Switch-Case (N-Way Branching)

Route to one of N executors using `AddSwitch` (C#) or `add_switch_edge` (Python). Includes a default case for unmatched conditions. Cleaner than multiple conditional edges when routing possibilities exceed two.

```python
workflow = (
    WorkflowBuilder(classifier)
    .add_switch_edge(classifier, {
        "immediate_action": immediate_handler,
        "queue_for_review": review_handler,
    })
    .build()
)
```

### Fan-Out (Multi-Selection/Parallel)

Send messages to multiple executors simultaneously using `AddFanOutEdge`. A target selector function returns a list of target indices, enabling dynamic selection of which branches activate based on message content.

```python
builder.add_fan_out_edges(source_executor, [worker_a, worker_b, worker_c])
```

### Fan-In (Barrier Aggregation)

Collect messages from multiple sources into a single target using `AddFanInBarrierEdge`. The target executor waits until all source executors complete before proceeding.

```csharp
builder.AddFanInBarrierEdge(sources: [worker1, worker2, worker3], target: aggregator);
```

### Loops and Cycles

Executors can be connected in cycles. An exit condition determines when the loop terminates. Loops execute using the superstep model.

```python
workflow = (
    WorkflowBuilder(start_executor=guess_number)
    .add_edge(guess_number, submit_judge)
    .add_edge(submit_judge, judge_agent)
    .add_edge(judge_agent, parse_judge)
    .add_edge(parse_judge, guess_number)  # creates cycle
    .build()
)
```

### Sub-Workflows (Nested Workflows)

Workflows can be nested. A `WorkflowExecutor` wraps an inner workflow as an executor within an outer workflow. This pattern enables compositional reuse of workflow subgraphs.

```python
def _build_inner_workflow() -> WorkflowExecutor:
    # Build inner graph and wrap as executor
    ...
```

### Workflow as Agent (WorkflowAgent)

A workflow can be wrapped as an agent using `WorkflowAgent`, enabling it to be consumed by other systems (or other workflows) as if it were a single agent. This supports reflection/retry patterns where a worker generates output and a reviewer evaluates it in a loop.

---

## 2. Composing Deterministic Executors with LLM Agents

### Two Ways to Define Executors

Executors are defined in two ways in Python:

1. Class-based: subclass `Executor` and use `@handler` on async methods
2. Function-based: use the `@executor` decorator on a standalone async function

```python
# Class-based
class UpperCase(Executor):
    @handler
    async def handle(self, text: str, ctx: WorkflowContext[str]) -> None:
        await ctx.send_message(text.upper())

# Function-based
@executor(id="reverse_text")
async def reverse_text(text: str, ctx: WorkflowContext[Never, str]) -> None:
    await ctx.yield_output(text[::-1])
```

### Agents as Executors

Agents participate in workflows through `AgentExecutor`, which wraps an `AIAgent`. When an agent receives messages, it caches them and begins processing only when it receives a `TurnToken`.

```python
workflow = (
    WorkflowBuilder(agent_a)
    .add_edge(agent_a, agent_b)
    .add_edge(agent_b, agent_c)
    .build()
)
```

### Mixed Workflows (Agents and Deterministic Executors Together)

The primary composition pattern:

1. Deterministic executor validates/classifies input
2. Conditional edge routes to the appropriate handler
3. Handler may be a deterministic executor or an LLM agent
4. Downstream deterministic executor validates agent output

This follows the "deterministic-first" principle: use deterministic executors for classification, validation, transformation, and routing. Use agents only when LLM reasoning is required.

### IWorkflowContext API

Executors interact with the workflow through `IWorkflowContext` / `WorkflowContext`:

- `send_message(data)`: send typed messages to connected downstream executors
- `yield_output(data)`: produce workflow-level output returned to the caller
- `request_info(data, response_type)`: pause and wait for external input (human-in-the-loop)
- `QueueStateUpdateAsync(key, value, scopeName)` / `ReadStateAsync(key, scopeName)`: shared state access

---

## 3. Error Handling and Retry

### Error Propagation Model

When an executor raises an exception, the framework emits the following events:

- `ExecutorFailedEvent`: executor-level failure with error details
- `WorkflowErrorEvent`: workflow-level failure event

The workflow transitions to a failed state. Errors are surfaced through the event stream, allowing the caller to handle them.

```python
class FailingExecutor(Executor):
    @handler
    async def fail(self, msg: int, ctx: WorkflowContext) -> None:
        raise RuntimeError("boom")
```

When streamed:

```python
async for event in workflow.run("test", stream=True):
    if event.type == "executor_failed":
        print(f"Executor {event.executor_id} failed: {event.data}")
```

### Error Event Types

```python
WorkflowEvent.executor_failed(executor_id="...", details=WorkflowErrorDetails(...))
# details contains: error_type (str), message (str)
```

### Retry Patterns

Agent Framework does not include built-in retry at the workflow level. Retry is implemented at the executor level by the developer. Observed patterns from the codebase:

1. Wrap agent calls in try/except within the executor with a retry counter
2. On transient failure, restart the agent session and retry
3. After exhausting retries, emit a fallback result

```python
class CustomAgentExecutor(Executor):
    RETRY_COUNT = 1

    @handler
    async def handle_task(self, sample: SampleInfo, ctx: WorkflowContext) -> None:
        current_retry = 0
        while True:
            try:
                response = await self.agent.run(...)
                break
            except Exception as ex:
                if current_retry < self.RETRY_COUNT:
                    current_retry += 1
                    await self.agent.stop()
                    await self.agent.start()
                    continue
                # Return error result
                break
```

### Checkpoint-Based Recovery

Checkpoints capture workflow state at superstep boundaries. After a failure, you can restore from the last successful checkpoint and resume execution. Pending requests are re-emitted as `RequestInfoEvent` objects on restoration.

---

## 4. Workflow State Machine and Execution Model

### Superstep-Based Execution (Pregel/BSP Model)

Agent Framework uses a modified Pregel execution model, a Bulk Synchronous Parallel (BSP) approach. Execution proceeds in discrete supersteps:

1. Collect all pending messages from the previous superstep
2. Route messages to target executors based on edge definitions
3. Run all target executors concurrently within the superstep
4. Wait for all executors to complete (synchronization barrier)
5. Queue any new messages emitted by executors for the next superstep

### Synchronization Barrier

The barrier between supersteps means: if you fan out to multiple paths (one with a chain of executors, another with a single long-running executor), the chained path cannot advance until the long-running executor completes.

Workaround: consolidate sequential steps into a single executor if you need independent parallel paths that do not block each other.

### Guarantees

- Deterministic execution: given the same input, the workflow always executes in the same order
- Reliable checkpointing: state can be saved at superstep boundaries for fault tolerance
- No race conditions between supersteps: each sees a consistent view of messages

### Workflow Run States

```python
WorkflowRunState.IDLE       # Workflow completed, no pending work
WorkflowRunState.RUNNING    # Workflow actively executing
WorkflowRunState.FAILED     # Executor raised an exception
# Also: awaiting human response (idle with pending requests)
```

### Workflow Validation

The framework validates workflow graphs at build time:

- Type compatibility between connected executors
- Graph connectivity (all executors reachable from start)
- Executor binding and instantiation verification
- Duplicate edge and invalid connection detection

---

## 5. Human-in-the-Loop Patterns

### RequestPort Pattern

Executors can send requests outside the workflow and wait for responses using `RequestPort`.

```python
# Create a request port: receives NumberSignal requests, expects int responses
number_request_port = RequestPort.create(NumberSignal, int, "GuessNumber")

workflow = (
    WorkflowBuilder(number_request_port)
    .add_edge(number_request_port, judge_executor)
    .add_edge(judge_executor, number_request_port)
    .build()
)
```

When an executor sends a message to a `RequestPort`, the framework emits a `RequestInfoEvent`. External systems subscribe to these events, process requests, and send responses back using `handle.send_response(...)`.

### Tool Approval (Agent Orchestrations)

When agents use tools that require human approval, the workflow emits a `RequestInfoEvent` with a `ToolApprovalRequestContent` payload. The external system approves or rejects and the workflow resumes.

### Durable Functions Human-in-the-Loop

In Azure Durable Functions, the `WaitForExternalEvent` pattern enables long-lived pauses:

```csharp
approvalResponse = await context.WaitForExternalEvent<HumanApprovalResponse>(
    eventName: "ApprovalDecision",
    timeout: TimeSpan.FromHours(24));
```

External systems send the response via `RaiseEventAsync`. With Flex Consumption plan hosting, no compute resources are consumed during the wait period.

### Escalation

Escalation combines timeout handling with routing. If a human response is not received within the timeout, the workflow catches `OperationCanceledException` and routes to an escalation path. This is a direct code path within the orchestration function.

### Checkpoint Persistence of Pending Requests

When a checkpoint is created, pending requests are saved as part of the checkpoint state. On restore, pending requests re-emit as `RequestInfoEvent` objects, allowing the external system to capture and respond to them through the standard mechanism.

---

## 6. Workflow Versioning and Migration

### Current State

Agent Framework does not include explicit workflow versioning or migration primitives. There is no documentation on versioning strategies for changing workflow definitions.

### State Isolation as a Mitigation

The recommended pattern is to create fresh workflow instances via helper methods:

```python
def create_workflow() -> Workflow:
    upper_case = UpperCase(id="upper_case_executor")
    return WorkflowBuilder(start_executor=upper_case).add_edge(upper_case, reverse_text).build()
```

WorkflowBuilders are mutable; Workflows are immutable once built. New instances from the builder for each request ensure clean state.

### IResettableExecutor

If executor instances are shared across runs for performance or when a workflow is exposed as an agent, stateful executors must implement `IResettableExecutor` to clear stale state between runs.

### Durable Functions Versioning

Azure Durable Functions provides orchestration versioning through standard Durable Functions versioning strategies (side-by-side versioning, deployment slots). This is a separate concern from Agent Framework workflow versioning.

### Open Gap

Workflow versioning (handling in-flight workflows when the definition changes) is an open area without documented patterns in Agent Framework v1.0.

---

## 7. Azure Durable Functions and Agent Framework Relationship

### Two Distinct Orchestration Layers

Agent Framework Workflows and Azure Durable Functions orchestrations are separate but complementary:

| Layer | Purpose | Execution Model |
|---|---|---|
| Agent Framework Workflows | In-process graph-based orchestration with typed executors and edges | Superstep/BSP model |
| Azure Durable Functions | Durable, serverless orchestration with checkpointing across process restarts | Replay-based deterministic model |

### How They Compose

Azure Durable Functions provides the hosting and durability layer for Agent Framework agents and workflows:

1. Agents are registered at startup via `ConfigureDurableAgents`
2. HTTP endpoints are automatically created for agent interaction
3. Conversation state persists in the Durable Task Scheduler
4. Orchestration functions coordinate multiple `DurableAIAgent` instances

```csharp
[Function(nameof(SpamDetectionOrchestration))]
public static async Task<string> SpamDetectionOrchestration(
    [OrchestrationTrigger] TaskOrchestrationContext context)
{
    DurableAIAgent spamAgent = context.GetAgent("SpamDetectionAgent");
    AgentResponse<DetectionResult> result = await spamAgent.RunAsync<DetectionResult>(...);
    // Deterministic routing based on result
}
```

### Key Differences

- Agent Framework Workflows: in-process, graph-based, typed edges, superstep model, custom executors mix with agents
- Durable Functions Orchestrations: cross-process, replay-based, trigger-driven, human-in-the-loop with `WaitForExternalEvent`, scale-to-zero

### When to Use Each

- Use Agent Framework Workflows for in-process graph-based composition of executors and agents with typed routing
- Use Durable Functions Orchestrations when you need durable state across process restarts, trigger-based activation (HTTP, queue, timer, Event Grid), scale-to-zero, or long-lived human-in-the-loop pauses
- Combine them: Durable Functions as the hosting/durability layer, Agent Framework Workflows for the graph-based logic within

### Durable Task Scheduler

The Durable Task Scheduler (DTS) is the recommended backend, providing:

- Managed state persistence
- Built-in dashboard for observability (conversation history, orchestration timelines, performance metrics)
- Local emulator for development

---

## 8. Limits and Constraints

### Documented Constraints

Agent Framework v1.0 documentation does not publish explicit limits for execution time, state size, or concurrency. The effective limits come from the hosting environment:

- Azure Functions Consumption plan: 5-minute timeout per invocation (10 minutes on Premium)
- Azure Functions Flex Consumption plan: configurable, with scale-to-zero
- Durable Functions: no overall orchestration timeout, but individual activities have timeouts
- State size: bounded by the Durable Task Scheduler storage backend

### Concurrency Constraints

- Within a superstep, all triggered executors run concurrently
- The synchronization barrier means chained paths cannot advance independently during fan-out
- Durable Functions supports configurable concurrency for orchestrations and activities

### Python SDK Maturity

The Python SDK is less mature than .NET. Some features documented for C# may not yet be available in Python:

- Azure Durable Functions hosting integration documentation is currently C#-focused
- Some Python equivalents of C# patterns (e.g., `RequestPort`, `FanInBarrierEdge`) may have different API surfaces
- Preview features may not be available in both SDKs simultaneously

### Checkpoint Security

Checkpoint storage is a trust boundary. Never load checkpoints from untrusted sources. Loading a malicious checkpoint can execute arbitrary code.

---

## 9. Testing Workflows

### Unit Testing Executors

Executors can be tested in isolation. The framework test suite demonstrates patterns using pytest:

```python
@executor(id="upper")
async def to_upper(text: str, ctx: WorkflowContext[str]) -> None:
    result = text.upper()
    await ctx.send_message(result)

# Test within a minimal workflow
workflow = WorkflowBuilder(start_executor=to_upper).add_edge(to_upper, output_exec).build()
events = await workflow.run("hello world")
outputs = events.get_outputs()
assert outputs[0] == "DLROW OLLEH"
```

### Integration Testing Workflow Graphs

Build the complete workflow graph and run with known inputs:

```python
async def test_fan_out():
    executor_a = IncrementExecutor(id="executor_a")
    executor_b = IncrementExecutor(id="executor_b", limit=1)
    executor_c = IncrementExecutor(id="executor_c", limit=2)

    workflow = (
        WorkflowBuilder(start_executor=executor_a)
        .add_fan_out_edges(executor_a, [executor_b, executor_c])
        .build()
    )
    events = await workflow.run(NumberMessage(data=0))
    assert events.get_final_state() == WorkflowRunState.IDLE
```

### Testing Error Handling

```python
class FailingExecutor(Executor):
    @handler
    async def handle(self, message: str, ctx: WorkflowContext) -> None:
        raise ValueError("Test error")

workflow = WorkflowBuilder(start_executor=failing_executor).build()
with pytest.raises(ValueError, match="Test error"):
    async for _ in workflow.run("test input", stream=True):
        pass
```

### Testing Checkpoints

```python
async def test_workflow_with_checkpointing_enabled(simple_executor):
    # Run with checkpoint manager and verify checkpoints are created
    ...
```

### Testing Human-in-the-Loop

```python
async def test_hitl_workflow_rejection():
    # Start workflow, capture pending requests, send rejection, verify completion
    pending_requests = status.get("pendingHumanInputRequests", [])
    assert len(pending_requests) > 0
    ...
```

### Agent Sample Testing Pattern

Agent Framework uses monkeypatching of `builtins.input` to provide mock human input during tests:

```python
@pytest.mark.parametrize("sample, responses", agent_samples)
async def test_agent_samples(sample, responses, monkeypatch):
    def mock_input(prompt=""):
        return responses.pop(0) if responses else "exit"
    monkeypatch.setattr("builtins.input", mock_input)
    await sample
```

### Observability in Tests

OpenTelemetry spans are emitted during workflow execution and can be captured:

```python
async def test_workflow_error_handling_in_tracing(span_exporter):
    # Run workflow, check span events include workflow.started and workflow.error
    workflow_span = ...
    assert "workflow.error" in event_names
    assert workflow_span.status.status_code.name == "ERROR"
```

---

## 10. Middleware System

### Three Middleware Types (Agent-Level)

Middleware operates at the agent level, not the workflow level. Three types exist:

1. Agent Run middleware: intercepts all agent runs, inspecting/modifying input and output
2. Function calling middleware: intercepts tool/function calls during agent execution
3. IChatClient middleware: intercepts calls to the inference service

### Registration

Middleware is registered on an agent using the builder pattern:

```python
middleware_agent = (
    original_agent
    .as_builder()
    .use(run_func=custom_run_middleware, run_streaming_func=custom_streaming_middleware)
    .use(custom_function_calling_middleware)
    .build()
)
```

### Agent Run Middleware

Inspects and/or modifies input messages and output responses:

```python
async def custom_agent_run_middleware(messages, session, options, inner_agent, cancellation_token):
    # Pre-processing
    response = await inner_agent.run(messages, session, options, cancellation_token)
    # Post-processing
    return response
```

### Function Calling Middleware

Intercepts individual function/tool calls. Can terminate the function call loop by setting `context.Terminate = True`:

```python
async def custom_function_middleware(agent, context, next_func, cancellation_token):
    print(f"Function: {context.function.name}")
    result = await next_func(context, cancellation_token)
    print(f"Result: {result}")
    return result
```

### Use Cases for Middleware

- Content safety filtering
- Logging and audit trails
- Compliance policy enforcement
- Result transformation
- Error handling and retry wrapping
- Input/output validation

### Workflow-Level Observability (Not Middleware)

Workflows use the event system (not middleware) for observability. Events like `ExecutorInvokedEvent`, `ExecutorCompletedEvent`, `SuperStepStartedEvent`, and custom events provide workflow-level hooks.

---

## Follow-On Questions Discovered

1. What is the Python-specific API for `RequestPort` and `FanInBarrierEdge`? The documentation is C#-focused for these features.
2. How does the `WorkflowExecutor` (nested workflow) API work in Python for sub-workflow composition?
3. Is there a declarative YAML equivalent for all imperative workflow patterns?
4. What are the specific Python SDK gaps compared to the .NET SDK for workflow features?
5. How does the `TurnToken` pattern work in Python for agent executors?

---

## Key Discoveries

1. The execution model is Pregel/BSP (Bulk Synchronous Parallel) with superstep-based processing. This provides deterministic execution guarantees but introduces synchronization barriers that can limit independent parallel path advancement.

2. Agent Framework Workflows and Azure Durable Functions are two distinct orchestration layers that compose together. Workflows provide in-process graph-based execution; Durable Functions provides hosting, durability, and trigger infrastructure.

3. Error handling is event-based, not exception-based at the workflow level. Executors throw exceptions, but the framework translates these into `ExecutorFailedEvent` and `WorkflowErrorEvent`. Retry is not built-in and must be implemented at the executor level.

4. Human-in-the-loop uses `RequestPort` (custom executor workflows) and tool approval events (agent orchestrations). Durable Functions adds `WaitForExternalEvent` for long-lived pauses with scale-to-zero.

5. Workflow versioning is an open gap. No documented patterns exist for handling in-flight workflows when definitions change.

6. Testing patterns are well-established: build minimal workflow graphs with known executors, monkey-patch human input, and capture OpenTelemetry spans for observability assertions.

7. Middleware operates at the agent level (not workflow level). Workflow-level observability uses the event stream system.

8. The Python SDK for workflows mirrors the C# API but documentation skews toward C#, particularly for Azure Functions integration and advanced edge patterns.

---

## References

### Official Documentation

- Workflows overview: [https://learn.microsoft.com/en-us/agent-framework/workflows/index](https://learn.microsoft.com/en-us/agent-framework/workflows/index)
- Executors: [https://learn.microsoft.com/en-us/agent-framework/workflows/executors](https://learn.microsoft.com/en-us/agent-framework/workflows/executors)
- Edges: [https://learn.microsoft.com/en-us/agent-framework/workflows/edges](https://learn.microsoft.com/en-us/agent-framework/workflows/edges)
- Workflow Builder and Execution: [https://learn.microsoft.com/en-us/agent-framework/workflows/workflows](https://learn.microsoft.com/en-us/agent-framework/workflows/workflows)
- Events: [https://learn.microsoft.com/en-us/agent-framework/workflows/events](https://learn.microsoft.com/en-us/agent-framework/workflows/events)
- State: [https://learn.microsoft.com/en-us/agent-framework/workflows/state](https://learn.microsoft.com/en-us/agent-framework/workflows/state)
- Checkpoints: [https://learn.microsoft.com/en-us/agent-framework/workflows/checkpoints](https://learn.microsoft.com/en-us/agent-framework/workflows/checkpoints)
- Human-in-the-Loop: [https://learn.microsoft.com/en-us/agent-framework/workflows/human-in-the-loop](https://learn.microsoft.com/en-us/agent-framework/workflows/human-in-the-loop)
- Agents in Workflows: [https://learn.microsoft.com/en-us/agent-framework/workflows/agents-in-workflows](https://learn.microsoft.com/en-us/agent-framework/workflows/agents-in-workflows)
- Azure Functions (Durable): [https://learn.microsoft.com/en-us/agent-framework/integrations/azure-functions](https://learn.microsoft.com/en-us/agent-framework/integrations/azure-functions)
- Agent Middleware: [https://learn.microsoft.com/en-us/agent-framework/agents/middleware](https://learn.microsoft.com/en-us/agent-framework/agents/middleware)

### GitHub Repository

- Python workflow samples: `github.com/microsoft/agent-framework/tree/main/python/samples/03-workflows`
- Python workflow tests: `github.com/microsoft/agent-framework/tree/main/python/packages/core/tests/workflow`
- Python Azure Functions integration tests: `github.com/microsoft/agent-framework/tree/main/python/packages/azurefunctions/tests`

### Prior Research

- `.copilot-tracking/research/subagents/2026-04-08/microsoft-agent-framework-research.md`
- `.copilot-tracking/research/subagents/2026-04-08/agent-architecture-patterns-research.md`
