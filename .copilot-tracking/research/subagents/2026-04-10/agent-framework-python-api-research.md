# Agent Framework Python SDK API Research

## Research Topics

1. PyPI package details
2. Python SDK API surface (core classes)
3. Minimal working example
4. GitHub repository samples
5. Import structure
6. Service connectors
7. Streaming vs non-streaming

## 1. PyPI Package Details

- **Package name**: `agent-framework` (meta-package), `agent-framework-core` (core only)
- **Current version**: `1.0.1` (released ~April 10, 2026)
- **Python support**: 3.10+
- **OS support**: Windows, macOS, Linux
- **Source**: [PyPI - agent-framework](https://pypi.org/project/agent-framework/)

### Installation Paths

```bash
# Full install (all sub-packages)
pip install agent-framework

# Core only (includes Azure OpenAI + OpenAI support, workflows, orchestrations)
pip install agent-framework-core

# Core + Azure AI Foundry
pip install agent-framework-foundry

# Core + Copilot Studio (preview)
pip install agent-framework-copilotstudio --pre
```

### Known Sub-packages (from PyPI and GitHub)

| Package | Purpose |
|---|---|
| `agent-framework` | Meta-package, installs everything |
| `agent-framework-core` | Core: Executor, WorkflowBuilder, Agent, chat clients |
| `agent-framework-foundry` | Azure AI Foundry integration (FoundryChatClient) |
| `agent-framework-orchestrations` | SequentialBuilder, ConcurrentBuilder, HandoffBuilder, etc. |
| `agent-framework-declarative` | YAML-defined declarative workflows (WorkflowFactory) |
| `agent-framework-copilotstudio` | Microsoft Copilot Studio integration (preview) |

## 2. Python SDK API Surface

### Core Classes and Their Import Paths

All core classes are importable from `agent_framework` (the Python module name for `agent-framework-core`):

```python
from agent_framework import (
    # Workflow building
    Executor,
    WorkflowBuilder,
    WorkflowContext,
    Workflow,
    WorkflowRunResult,

    # Decorators
    handler,              # Marks a method as a message handler on an Executor
    executor,             # Decorator to turn a function into a FunctionExecutor
    response_handler,     # For request/response patterns

    # Agents
    Agent,
    AgentExecutor,
    AgentExecutorRequest,
    AgentExecutorResponse,
    WorkflowAgent,

    # Edge types for routing
    Case,
    Default,
    Edge,
    EdgeCondition,
    SingleEdgeGroup,
    FanOutEdgeGroup,
    FanInEdgeGroup,
    SwitchCaseEdgeGroup,
    SwitchCaseEdgeGroupCase,
    SwitchCaseEdgeGroupDefault,

    # Messaging
    Message,

    # Events
    WorkflowEvent,
    WorkflowEventType,
    WorkflowRunState,
    WorkflowErrorDetails,

    # Function executor
    FunctionExecutor,

    # Checkpointing
    CheckpointStorage,
    FileCheckpointStorage,
    InMemoryCheckpointStorage,

    # Visualization
    WorkflowViz,
)
```

Service-specific imports:

```python
# Azure OpenAI / OpenAI chat client
from agent_framework.openai import OpenAIChatClient

# Azure AI Foundry chat client
from agent_framework.foundry import FoundryChatClient

# Orchestration patterns
from agent_framework.orchestrations import (
    SequentialBuilder,
    ConcurrentBuilder,
    HandoffBuilder,
    GroupChatBuilder,
    MagenticBuilder,
)

# Declarative workflows (YAML-based)
from agent_framework.declarative import WorkflowFactory

# DevUI server
from agent_framework.devui import serve
```

### Executor Base Class

The `Executor` class is the fundamental building block. Key characteristics:

- Requires a string `id` parameter
- Uses `@handler` decorator to register message processing methods
- Handler signature: `async def method(self, message: T, ctx: WorkflowContext[...]) -> None`
- Must have at least one `@handler` method
- Location in source: `python/packages/core/agent_framework/_workflows/_executor.py`

```python
class Executor(RequestInfoMixin, DictConvertible):
    def __init__(
        self,
        id: str,
        *,
        type: str | None = None,
        defer_discovery: bool = False,
        **_: Any,
    ) -> None: ...
```

### WorkflowContext Type Parameters

`WorkflowContext` accepts up to two generic parameters: `WorkflowContext[T_Out, T_W_Out]`

- `WorkflowContext` (no params): handler performs side effects only
- `WorkflowContext[str]`: handler can `ctx.send_message(str_value)` to downstream executors
- `WorkflowContext[str, int]`: handler can send `str` messages AND yield `int` workflow outputs
- `WorkflowContext[Never, str]`: handler cannot send messages but can yield `str` workflow outputs

Key methods on `WorkflowContext`:

| Method | Purpose |
|---|---|
| `ctx.send_message(data)` | Send a typed message to connected downstream executors |
| `ctx.yield_output(data)` | Yield a value as a workflow-level output (returned to caller) |
| `ctx.request_info(data, response_type)` | Request external input (human-in-the-loop) |
| `ctx.add_event(event)` | Emit a custom WorkflowEvent |
| `ctx.is_streaming()` | Check if workflow is running in streaming mode |

### @handler Decorator

Two modes:

1. **Introspection mode** (default) — types inferred from function signature annotations
2. **Explicit mode** — types specified via decorator parameters

```python
# Introspection mode
@handler
async def process(self, text: str, ctx: WorkflowContext[str]) -> None:
    await ctx.send_message(text.upper())

# Explicit mode
@handler(input=str, output=str)
async def process(self, text: str, ctx: WorkflowContext) -> None:
    await ctx.send_message(text.upper())

# Explicit with workflow output
@handler(input=str, output=int, workflow_output=bool)
async def process(self, text: str, ctx: WorkflowContext) -> None: ...
```

### @executor Decorator (Function-Based)

Turns a standalone async function into a `FunctionExecutor`:

```python
from agent_framework import executor, WorkflowContext
from typing_extensions import Never

@executor(id="reverse_text")
async def reverse_text(text: str, ctx: WorkflowContext[Never, str]) -> None:
    await ctx.yield_output(text[::-1])
```

### WorkflowBuilder API

Fluent builder pattern. Key methods:

```python
WorkflowBuilder(
    start_executor: Executor | SupportsAgentRun,  # Required, keyword-only
    max_iterations: int = 100,
    name: str | None = None,
    description: str | None = None,
    checkpoint_storage: CheckpointStorage | None = None,
    output_executors: list[Executor | SupportsAgentRun] | None = None,
)
```

| Method | Purpose |
|---|---|
| `.add_edge(source, target, condition=None)` | Add a direct edge between two executors |
| `.add_fan_out_edges(source, targets)` | Fan-out: one source to multiple targets (broadcast) |
| `.add_fan_in_edges(sources, target)` | Fan-in: multiple sources to one aggregator target |
| `.add_switch_case_edge_group(source, cases)` | Switch-case routing with Case/Default |
| `.add_multi_selection_edge_group(source, targets, selection_func)` | Dynamic fan-out with selector |
| `.add_chain(executors)` | Chain a sequence of executors |
| `.build()` | Validate and build an immutable `Workflow` instance |

Important: `start_executor` is a keyword-only argument to the constructor. Agents (`SupportsAgentRun`) can be passed directly and will be auto-wrapped in `AgentExecutor`.

### Workflow.run() Patterns

Two execution modes:

```python
# Non-streaming: returns WorkflowRunResult
events = await workflow.run("hello world")
outputs = events.get_outputs()        # list of yielded outputs
state = events.get_final_state()      # WorkflowRunState.IDLE

# Streaming: returns AsyncIterator[WorkflowEvent]
async for event in workflow.run("hello world", stream=True):
    if event.type == "output":
        print(event.data)
    elif event.type == "executor_invoked":
        print(f"Started: {event.executor_id}")
    elif event.type == "executor_completed":
        print(f"Done: {event.executor_id}")
```

## 3. Minimal Working Example (No LLM Required)

From `python/samples/01-get-started/05_first_workflow.py`:

```python
import asyncio

from agent_framework import (
    Executor,
    WorkflowBuilder,
    WorkflowContext,
    executor,
    handler,
)
from typing_extensions import Never


class UpperCase(Executor):
    def __init__(self, id: str):
        super().__init__(id=id)

    @handler
    async def to_upper_case(self, text: str, ctx: WorkflowContext[str]) -> None:
        """Convert input to uppercase and forward to the next node."""
        await ctx.send_message(text.upper())


@executor(id="reverse_text")
async def reverse_text(text: str, ctx: WorkflowContext[Never, str]) -> None:
    """Reverse the string and yield the final workflow output."""
    await ctx.yield_output(text[::-1])


def create_workflow():
    """Build the workflow: UpperCase -> reverse_text."""
    upper = UpperCase(id="upper_case")
    return WorkflowBuilder(start_executor=upper).add_edge(upper, reverse_text).build()


async def main() -> None:
    workflow = create_workflow()
    events = await workflow.run("hello world")
    print(f"Output: {events.get_outputs()}")        # ['DLROW OLLEH']
    print(f"Final state: {events.get_final_state()}") # WorkflowRunState.IDLE


if __name__ == "__main__":
    asyncio.run(main())
```

This example runs entirely without any LLM connection — pure deterministic Python logic.

### Streaming Variant

```python
async def main():
    workflow = create_workflow()
    async for event in workflow.run("hello world", stream=True):
        print(f"Event: {event}")
        if event.type == "output":
            print(f"Result: {event.data}")
```

## 4. GitHub Repository Samples

Repository: [github.com/microsoft/agent-framework](https://github.com/microsoft/agent-framework)

### Key Python Samples

| Path | Description |
|---|---|
| `python/samples/01-get-started/05_first_workflow.py` | Minimal workflow: UpperCase → Reverse (no LLM) |
| `python/samples/03-workflows/_start-here/step1_executors_and_edges.py` | Foundational patterns: class-based and function-based executors |
| `python/samples/03-workflows/_start-here/step2_agents_in_a_workflow.py` | Agents in a workflow (Writer → Reviewer) |
| `python/samples/03-workflows/_start-here/step3_streaming.py` | Streaming workflow events |
| `python/samples/03-workflows/control-flow/sequential_executors.py` | Sequential executor chain with streaming |
| `python/samples/03-workflows/control-flow/sequential_streaming.py` | Streaming events observation |
| `python/samples/03-workflows/control-flow/switch_case_edge_group.py` | Switch-case routing (spam detection) |
| `python/samples/03-workflows/control-flow/simple_loop.py` | Looping workflow pattern |
| `python/samples/03-workflows/control-flow/workflow_cancellation.py` | Cancelling running workflows |
| `python/samples/03-workflows/agents/custom_agent_executors.py` | Custom executors wrapping agents |
| `python/samples/03-workflows/checkpoint/` | Checkpointing and resuming workflows |
| `python/samples/03-workflows/human-in-the-loop/` | Human-in-the-loop patterns |
| `python/samples/03-workflows/orchestrations/` | Sequential, Concurrent, GroupChat orchestrations |
| `python/samples/03-workflows/declarative/` | YAML-based declarative workflows |
| `python/samples/04-hosting/azure_functions/` | Azure Functions hosting patterns |

### switch_case_edge_group.py Sample (Confirmed)

Located at `python/samples/03-workflows/control-flow/switch_case_edge_group.py`. Key imports:

```python
from agent_framework import (
    Agent,
    AgentExecutor,
    AgentExecutorRequest,
    AgentExecutorResponse,
    Case,
    Default,
    Message,
    WorkflowBuilder,
    WorkflowContext,
    executor,
)
from agent_framework.foundry import FoundryChatClient
```

Usage pattern:

```python
workflow = (
    WorkflowBuilder(start_executor=store_email)
    .add_edge(store_email, spam_detection_agent)
    .add_edge(spam_detection_agent, to_detection_result)
    .add_switch_case_edge_group(
        to_detection_result,
        [
            Case(condition=get_case("NotSpam"), target=submit_to_email_assistant),
            Case(condition=get_case("Spam"), target=handle_spam),
            Default(target=handle_uncertain),
        ],
    )
    .add_edge(submit_to_email_assistant, email_assistant_agent)
    .add_edge(email_assistant_agent, finalize_and_send)
    .build()
)
```

## 5. Complete Import Structure

### Primary Module: `agent_framework`

This is the Python module name for `agent-framework-core`. All essential workflow/agent types are re-exported from `agent_framework.__init__`:

```python
# Workflow fundamentals
from agent_framework import Executor, WorkflowBuilder, WorkflowContext, Workflow
from agent_framework import handler, executor, response_handler
from agent_framework import FunctionExecutor

# Agent types
from agent_framework import Agent, AgentExecutor, AgentExecutorRequest, AgentExecutorResponse
from agent_framework import WorkflowAgent, Message

# Edge/routing types
from agent_framework import Case, Default, Edge, EdgeCondition
from agent_framework import SingleEdgeGroup, FanOutEdgeGroup, FanInEdgeGroup
from agent_framework import SwitchCaseEdgeGroup, SwitchCaseEdgeGroupCase, SwitchCaseEdgeGroupDefault

# Events
from agent_framework import WorkflowEvent, WorkflowRunState, WorkflowEventType

# Checkpointing
from agent_framework import CheckpointStorage, FileCheckpointStorage, InMemoryCheckpointStorage

# Results
from agent_framework import WorkflowRunResult, AgentResponse, AgentResponseUpdate
```

### Service Connector Modules

```python
# OpenAI / Azure OpenAI (included in agent-framework-core)
from agent_framework.openai import OpenAIChatClient

# Azure AI Foundry (requires agent-framework-foundry)
from agent_framework.foundry import FoundryChatClient

# Orchestrations (requires agent-framework-orchestrations)
from agent_framework.orchestrations import SequentialBuilder, ConcurrentBuilder

# Declarative (requires agent-framework-declarative)
from agent_framework.declarative import WorkflowFactory
```

## 6. Service Connectors and Model Providers

### OpenAIChatClient (Built into Core)

Included with `agent-framework-core`. Supports both OpenAI and Azure OpenAI:

```python
from agent_framework.openai import OpenAIChatClient

# Auto-resolves from environment variables
client = OpenAIChatClient()

# Explicit configuration
client = OpenAIChatClient(
    api_key="...",
    azure_endpoint="...",
    model="...",
    api_version="...",
)
```

**Resolution order** (from PyPI docs):

1. Explicit Azure inputs (`credential`, `azure_endpoint`)
2. `OPENAI_API_KEY` / explicit OpenAI API-key parameters
3. Azure environment fallback (`AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`)

Environment variables:

```bash
OPENAI_API_KEY=sk-...
OPENAI_MODEL=...
AZURE_OPENAI_API_KEY=...
AZURE_OPENAI_ENDPOINT=...
AZURE_OPENAI_MODEL=...
```

### FoundryChatClient (Requires agent-framework-foundry)

For Azure AI Foundry (V2 project endpoints):

```python
from agent_framework.foundry import FoundryChatClient
from azure.identity import AzureCliCredential

client = FoundryChatClient(
    project_endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
    model=os.environ["FOUNDRY_MODEL"],
    credential=AzureCliCredential(),
)
```

### Pure Deterministic Workflows (No LLM Required)

Workflows run without any model connection when all executors are deterministic. The framework does not require an LLM client for workflow execution — only for `Agent` instances.

```python
# This works with zero model configuration
workflow = WorkflowBuilder(start_executor=my_executor).add_edge(my_executor, next_executor).build()
events = await workflow.run("input data")
```

## 7. Streaming vs Non-Streaming

### Non-Streaming (Default)

Returns a `WorkflowRunResult` after the workflow completes:

```python
events = await workflow.run("hello world")
outputs = events.get_outputs()           # list[Any]
final_state = events.get_final_state()   # WorkflowRunState.IDLE
```

### Streaming

Returns an `AsyncIterator[WorkflowEvent]` yielding events as they occur:

```python
async for event in workflow.run("hello world", stream=True):
    match event.type:
        case "executor_invoked":
            print(f"Started: {event.executor_id}")
        case "executor_completed":
            print(f"Completed: {event.executor_id}, data: {event.data}")
        case "output":
            print(f"Workflow output: {event.data}")
```

### Python Event Types (from source code and samples)

| Event Type String | Description |
|---|---|
| `"executor_invoked"` | Executor starts processing; `event.data` = input message |
| `"executor_completed"` | Executor finishes; `event.data` = sent messages + yielded outputs |
| `"executor_failed"` | Executor raised an exception |
| `"output"` | Workflow-level output (from `ctx.yield_output()`) |
| `"workflow_started"` | Workflow execution begins |
| `"workflow_error"` | Workflow encountered an error |
| `"workflow_warning"` | Workflow encountered a warning |
| `"superstep_started"` | Superstep begins |
| `"superstep_completed"` | Superstep completes |
| `"request_info"` | External info request (HITL) |
| `"agent_response"` | Agent produces output |
| `"agent_response_update"` | Agent produces a streaming update |

### WorkflowRunState Values

- `WorkflowRunState.IDLE` — workflow completed normally
- Other states exist for error/in-progress conditions

## Key Discoveries

1. **No `ExecutorContext` class exists.** The project instructions reference `ExecutorContext` but the actual class is `WorkflowContext`. The base class for executors is `Executor` (not a separate context).

2. **`WorkflowBuilder` signature differs from project instructions.** The instructions show `WorkflowBuilder()` with `.add_executor()` and `.add_switch_edge()` but the actual API uses:
   - `WorkflowBuilder(start_executor=...)` (keyword-only constructor argument)
   - `.add_edge(source, target)` (not `.add_executor()`)
   - `.add_switch_case_edge_group(source, [Case(...), Default(...)])` (not `.add_switch_edge()`)

3. **Execution model uses supersteps** (Bulk Synchronous Parallel / Pregel-inspired). All executors in a superstep run concurrently, with a synchronization barrier between supersteps.

4. **`workflow.run()` is dual-mode.** Without `stream=True` it returns `WorkflowRunResult`. With `stream=True` it returns `AsyncIterator[WorkflowEvent]`.

5. **Agents auto-wrap in workflows.** When an `Agent` or `SupportsAgentRun` is passed to `WorkflowBuilder`, it's automatically wrapped in an `AgentExecutor`.

6. **`typing_extensions.Never` is used** for the first generic parameter of `WorkflowContext` when an executor only yields workflow outputs without sending messages to downstream executors.

## Follow-on Questions

- What are the exact dependencies of `agent-framework-core`? (PyPI page did not list them explicitly)
- What is the `WorkflowAgent` class used for? (wraps a workflow to expose it as an agent)
- What are the `FunctionExecutor` constructor parameters? (alternative to `@executor` decorator)

## Clarifying Questions

1. **The project's `.github/instructions/agent-framework/agent-framework.instructions.md` uses API patterns that do not match the actual SDK.** Specifically:
   - Uses `ExecutorContext` instead of `WorkflowContext`
   - Shows `WorkflowBuilder()` without `start_executor` parameter
   - Shows `.add_executor("name", instance)` and `.add_switch_edge()` methods that don't exist
   - Shows `AIAgent` class that should be `Agent`
   - These should be updated to match the real SDK API.

## References

- [PyPI: agent-framework 1.0.1](https://pypi.org/project/agent-framework/)
- [Learn: Agent Framework Workflows Overview](https://learn.microsoft.com/en-us/agent-framework/workflows/overview)
- [Learn: Executors](https://learn.microsoft.com/en-us/agent-framework/workflows/executors)
- [Learn: Edges](https://learn.microsoft.com/en-us/agent-framework/workflows/edges)
- [Learn: Workflow Builder & Execution](https://learn.microsoft.com/en-us/agent-framework/workflows/workflows)
- [Learn: Events](https://learn.microsoft.com/en-us/agent-framework/workflows/events)
- [GitHub: Python samples](https://github.com/microsoft/agent-framework/tree/main/python/samples)
- [GitHub: WorkflowBuilder source](https://github.com/microsoft/agent-framework/tree/main/python/packages/core/agent_framework/_workflows/_workflow_builder.py)
- [GitHub: Executor source](https://github.com/microsoft/agent-framework/tree/main/python/packages/core/agent_framework/_workflows/_executor.py)
- [GitHub: __init__.py exports](https://github.com/microsoft/agent-framework/tree/main/python/packages/core/agent_framework/__init__.py)
