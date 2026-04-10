# Mixed Workflow Research: Deterministic + LLM-Driven Executors

## Research Topics

1. Agent class API — Python constructor signature and parameters
2. AgentExecutor pattern — Wrapping agents for workflow use
3. Mixed workflow sample — `step2_agents_in_a_workflow.py` analysis
4. OpenAIChatClient initialization — Azure OpenAI configuration
5. Custom AgentExecutor patterns — Pre/post-processing agent output
6. Switch-case after agent output — Parsing agent text for routing
7. Complete mixed workflow example — Synthesized reference implementation

## 1. Agent Class API (Python)

### Constructor Signature

```python
from agent_framework import Agent

class Agent(AgentMiddlewareLayer, AgentTelemetryLayer, RawAgent[OptionsCoT], Generic[OptionsCoT]):
    def __init__(
        self,
        client: SupportsChatGetResponse[OptionsCoT],
        instructions: str | None = None,
        *,
        id: str | None = None,
        name: str | None = None,
        description: str | None = None,
        tools: ToolTypes | Callable[..., Any] | Sequence[ToolTypes | Callable[..., Any]] | None = None,
        default_options: OptionsCoT | None = None,
        context_providers: Sequence[ContextProvider] | None = None,
        middleware: Sequence[MiddlewareTypes] | None = None,
        require_per_service_call_history_persistence: bool = False,
        compaction_strategy: CompactionStrategy | None = None,
        tokenizer: TokenizerProtocol | None = None,
        additional_properties: MutableMapping[str, Any] | None = None,
    ) -> None:
```

Source: `python/packages/core/agent_framework/_agents.py` lines 1678-1711

### Parameter Details

| Parameter | Type | Description |
|---|---|---|
| `client` | `SupportsChatGetResponse` | **Required.** A chat client instance (`OpenAIChatClient`, `FoundryChatClient`, etc.). NOT a model string. |
| `instructions` | `str \| None` | System prompt for the agent. Positional or keyword. |
| `name` | `str \| None` | Display name for the agent. Used as executor ID when auto-wrapped by `WorkflowBuilder`. |
| `tools` | `ToolTypes \| ...` | Function tools. Can be bare functions, `FunctionTool` objects, or lists thereof. |
| `default_options` | `OptionsCoT \| None` | Provider-specific TypedDict. For structured output: `{"response_format": PydanticModel}`. |
| `id` | `str \| None` | Unique identifier, auto-generated if not provided. |
| `description` | `str \| None` | Agent description for documentation/discovery. |

### Key Insight: `client` is NOT a model string

Unlike the project's existing instruction file that shows `AIAgent(model="gpt-4o", ...)`, the v1.0 API requires a chat client instance:

```python
# INCORRECT (from outdated instructions)
agent = AIAgent(model="gpt-4o", instructions="...", tools=[...])

# CORRECT (v1.0 API)
from agent_framework import Agent
from agent_framework.openai import OpenAIChatClient

client = OpenAIChatClient(model="gpt-4o")
agent = Agent(client=client, instructions="...", tools=[...])
```

### Convenience Method: `client.as_agent()`

Chat clients provide a convenience method that creates an Agent directly:

```python
agent = OpenAIChatClient(model="gpt-4o").as_agent(
    instructions="You are a helpful assistant.",
    tools=get_weather,
)
```

Source: `python/packages/core/agent_framework/_clients.py` lines 563-652

### Structured Output via `default_options`

```python
from pydantic import BaseModel

class DetectionResult(BaseModel):
    spam_decision: Literal["NotSpam", "Spam", "Uncertain"]
    reason: str

agent = Agent(
    client=client,
    instructions="Classify emails. Always return JSON.",
    name="spam_detector",
    default_options={"response_format": DetectionResult},
)
```

## 2. AgentExecutor Pattern

### Source Location

`python/packages/core/agent_framework/_workflows/_agent_executor.py`

### AgentExecutor Constructor

```python
from agent_framework import AgentExecutor

class AgentExecutor(Executor):
    def __init__(
        self,
        agent: SupportsAgentRun,
        *,
        session: AgentSession | None = None,
        id: str | None = None,
        context_mode: Literal["full", "last_agent", "custom"] | None = None,
        context_filter: Callable[[list[Message]], list[Message]] | None = None,
    ):
```

### Auto-Wrapping by WorkflowBuilder

When you pass an `Agent` directly to `WorkflowBuilder`, it is automatically wrapped in an `AgentExecutor`. This is confirmed by the step2 sample:

```python
# Agent used directly as executor — auto-wrapped internally
workflow = WorkflowBuilder(start_executor=writer_agent).add_edge(writer_agent, reviewer_agent).build()
```

For explicit control, create `AgentExecutor` yourself:

```python
# Explicit wrapping — required when you need to control routing
spam_agent_executor = AgentExecutor(create_spam_detection_agent())
workflow = WorkflowBuilder(start_executor=store_email).add_edge(store_email, spam_agent_executor).build()
```

### AgentExecutorRequest

```python
from agent_framework import AgentExecutorRequest, Message

@dataclass
class AgentExecutorRequest:
    messages: list[Message]
    should_respond: bool = True
```

Used to send messages TO an `AgentExecutor`. The deterministic executor creates this and sends it via `ctx.send_message()`.

### AgentExecutorResponse

```python
from agent_framework import AgentExecutorResponse

@dataclass
class AgentExecutorResponse:
    executor_id: str
    agent_response: AgentResponse      # The raw agent output
    full_conversation: list[Message]    # Complete conversation context
```

Sent by `AgentExecutor` to downstream executors. Access the agent's text output via `response.agent_response.text`.

### AgentExecutor Handlers (what it accepts)

The `AgentExecutor` has multiple `@handler` methods — it can accept:

- `AgentExecutorRequest` — canonical input with messages + should_respond flag
- `AgentExecutorResponse` — chaining from another `AgentExecutor`
- `str` — plain text (auto-converted to user message)
- `Message` — single message
- `list[str | Message]` — list of messages

Source: `_agent_executor.py` lines 86-190

## 3. Mixed Workflow Sample Analysis

### `step2_agents_in_a_workflow.py`

Source: `python/samples/03-workflows/_start-here/step2_agents_in_a_workflow.py`

```python
import asyncio
import os
from typing import cast

from agent_framework import Agent, AgentResponse, WorkflowBuilder
from agent_framework.foundry import FoundryChatClient
from azure.identity import AzureCliCredential
from dotenv import load_dotenv

load_dotenv()

async def main():
    client = FoundryChatClient(
        project_endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
        model=os.environ["FOUNDRY_MODEL"],
        credential=AzureCliCredential(),
    )
    writer_agent = Agent(
        client=client,
        instructions="You are an excellent content writer...",
        name="writer",
    )
    reviewer_agent = Agent(
        client=client,
        instructions="You are an excellent content reviewer...",
        name="reviewer",
    )

    # Agents used directly as executors — auto-wrapped
    workflow = WorkflowBuilder(start_executor=writer_agent).add_edge(
        writer_agent, reviewer_agent
    ).build()

    events = await workflow.run("Create a slogan...")
    outputs = cast(list[AgentResponse], events.get_outputs())
    for output in outputs:
        print(f"{output.messages[0].author_name}: {output.text}\n")

    print("Final state:", events.get_final_state())
```

### Key Observations

- Agents can be passed directly as `start_executor=` or edge targets.
- `workflow.run(str)` accepts a plain string as input — `AgentExecutor.from_str` handles this.
- Outputs are `AgentResponse` objects (cast from generic outputs list).
- `AgentResponse.text` gives the text, `.messages` gives the full message list.

## 4. OpenAIChatClient Initialization

### Import

```python
from agent_framework.openai import OpenAIChatClient
```

Requires: `pip install agent-framework-openai`

### The `AzureOpenAI*` classes were REMOVED

The docs explicitly state: "The old Python `AzureOpenAI*` compatibility classes were removed from the current `agent_framework.azure` namespace, so migrate older code to `agent_framework.openai`."

Source: https://learn.microsoft.com/en-us/agent-framework/agents/providers/azure-openai?pivots=programming-language-python

### OpenAI Direct

```python
from agent_framework.openai import OpenAIChatClient

# Option 1: Explicit parameters
client = OpenAIChatClient(model="gpt-4o", api_key="sk-...")

# Option 2: Environment variables
# OPENAI_API_KEY=sk-...
# OPENAI_MODEL=gpt-4o (or OPENAI_CHAT_MODEL)
client = OpenAIChatClient()

# Option 3: .env file
client = OpenAIChatClient(env_file_path="path/to/.env")
```

### Azure OpenAI

```python
from agent_framework.openai import OpenAIChatClient
from azure.identity.aio import AzureCliCredential

# Option 1: Explicit parameters with Azure credential
client = OpenAIChatClient(
    model="my-deployment",
    azure_endpoint="https://my-resource.openai.azure.com",
    credential=AzureCliCredential(),
)

# Option 2: Environment variables
# AZURE_OPENAI_ENDPOINT=https://my-resource.openai.azure.com
# AZURE_OPENAI_MODEL=my-deployment (or AZURE_OPENAI_CHAT_MODEL)
# AZURE_OPENAI_API_KEY=... (for key auth)
# AZURE_OPENAI_API_VERSION=... (optional)
client = OpenAIChatClient()

# Option 3: API key auth instead of credential
client = OpenAIChatClient(
    model="my-deployment",
    azure_endpoint="https://my-resource.openai.azure.com",
    api_key="azure-api-key",
)
```

### Constructor Signature (Full)

```python
class OpenAIChatClient:
    def __init__(
        self,
        model: str | None = None,
        *,
        api_key: str | Callable[[], str | Awaitable[str]] | None = None,
        credential: AzureCredentialTypes | AzureTokenProvider | None = None,
        org_id: str | None = None,
        base_url: str | None = None,
        azure_endpoint: str | None = None,
        api_version: str | None = None,
        default_headers: Mapping[str, str] | None = None,
        async_client: AsyncOpenAI | None = None,
        instruction_role: str | None = None,
        compaction_strategy: CompactionStrategy | None = None,
        tokenizer: TokenizerProtocol | None = None,
        middleware: Sequence[ChatAndFunctionMiddlewareTypes] | None = None,
        function_invocation_configuration: FunctionInvocationConfiguration | None = None,
        additional_properties: dict[str, Any] | None = None,
        env_file_path: str | None = None,
        env_file_encoding: str | None = None,
    ) -> None:
```

Source: `python/packages/openai/agent_framework_openai/_chat_client.py` lines 2601-2614

### Routing Priority

1. Explicit `azure_endpoint` or `credential` → Azure routing
2. `OPENAI_API_KEY` present → OpenAI routing (even if `AZURE_OPENAI_*` also present)
3. Only `AZURE_OPENAI_*` vars → Azure environment fallback

### Environment Variables Reference

**OpenAI routing**: `OPENAI_API_KEY`, `OPENAI_CHAT_MODEL` / `OPENAI_MODEL`, `OPENAI_ORG_ID`, `OPENAI_BASE_URL`

**Azure routing**: `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_CHAT_MODEL` / `AZURE_OPENAI_MODEL`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_API_VERSION`

### Azure Identity Support

The `credential` parameter accepts `AzureCredentialTypes | AzureTokenProvider`, which includes:

- `AzureCliCredential` (dev)
- `DefaultAzureCredential` (flexible but use cautiously in production)
- `ManagedIdentityCredential` (production recommended)

### FoundryChatClient (Alternative for Azure AI Foundry)

```python
from agent_framework.foundry import FoundryChatClient
from azure.identity.aio import DefaultAzureCredential

client = FoundryChatClient(
    project_endpoint=os.getenv("FOUNDRY_PROJECT_ENDPOINT"),
    model=os.getenv("FOUNDRY_MODEL"),
    credential=DefaultAzureCredential(),
)
```

Environment variables: `FOUNDRY_PROJECT_ENDPOINT`, `FOUNDRY_MODEL`

### OpenAIChatCompletionClient (Chat Completions API)

Use `OpenAIChatCompletionClient` for the Chat Completions API instead of the Responses API:

```python
from agent_framework.openai import OpenAIChatCompletionClient
client = OpenAIChatCompletionClient(model="gpt-4o-mini")
```

## 5. Custom AgentExecutor Patterns

### Source: `python/samples/03-workflows/agents/custom_agent_executors.py`

Custom executors wrap agents and provide typed input/output handling:

```python
from agent_framework import Agent, Executor, Message, WorkflowBuilder, WorkflowContext, handler

class Writer(Executor):
    agent: Agent

    def __init__(self, id: str = "writer"):
        self.agent = Agent(
            client=FoundryChatClient(...),
            instructions="You are an excellent content writer...",
        )
        super().__init__(id=id)

    @handler
    async def handle(self, message: Message, ctx: WorkflowContext[list[Message], str]) -> None:
        messages: list[Message] = [message]
        response = await self.agent.run(messages)
        messages.extend(response.messages)
        await ctx.send_message(messages)


class Reviewer(Executor):
    agent: Agent

    def __init__(self, id: str = "reviewer"):
        self.agent = Agent(
            client=FoundryChatClient(...),
            instructions="You are an excellent content reviewer...",
        )
        super().__init__(id=id)

    @handler
    async def handle(self, messages: list[Message], ctx: WorkflowContext[list[Message], str]) -> None:
        response = await self.agent.run(messages)
        await ctx.yield_output(response.text)
```

### Key Patterns

- **Pre-processing**: Manipulate the `message` parameter before calling `self.agent.run()`.
- **Post-processing**: Transform `response` before calling `ctx.send_message()` or `ctx.yield_output()`.
- **Message accumulation**: Extend a messages list to build conversation context across executors.
- **Important note**: From the sample: "When an agent is passed to a workflow, the workflow wraps the agent in a more sophisticated executor."

### WorkflowContext Type Parameters

`WorkflowContext[SendType, OutputType]`:

- `SendType`: Type of messages sent via `ctx.send_message()` to downstream executors.
- `OutputType`: Type of output yielded via `ctx.yield_output()` as workflow results.
- `Never` from `typing_extensions`: Indicates the executor never sends/yields that type.

## 6. Switch-Case After Agent Output

### Source: `python/samples/03-workflows/control-flow/switch_case_edge_group.py`

This is the canonical mixed workflow sample. Full analysis:

### Imports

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
from azure.identity import AzureCliCredential
from pydantic import BaseModel
```

### Data Models

```python
class DetectionResultAgent(BaseModel):
    """Structured output from the spam detection agent."""
    spam_decision: Literal["NotSpam", "Spam", "Uncertain"]
    reason: str

class EmailResponse(BaseModel):
    """Structured output from the email assistant agent."""
    response: str

@dataclass
class DetectionResult:
    """Internal typed payload for routing."""
    spam_decision: str
    reason: str
    email_id: str
```

### Deterministic Executor: Store Email

```python
@executor(id="store_email")
async def store_email(email_text: str, ctx: WorkflowContext[AgentExecutorRequest]) -> None:
    new_email = Email(email_id=str(uuid4()), email_content=email_text)
    ctx.set_state(f"{EMAIL_STATE_PREFIX}{new_email.email_id}", new_email)
    ctx.set_state(CURRENT_EMAIL_ID_KEY, new_email.email_id)

    await ctx.send_message(
        AgentExecutorRequest(
            messages=[Message("user", contents=[new_email.email_content])],
            should_respond=True,
        )
    )
```

### Parsing Agent Output to Typed Model

```python
@executor(id="to_detection_result")
async def to_detection_result(
    response: AgentExecutorResponse,
    ctx: WorkflowContext[DetectionResult],
) -> None:
    parsed = DetectionResultAgent.model_validate_json(response.agent_response.text)
    email_id: str = ctx.get_state(CURRENT_EMAIL_ID_KEY)
    await ctx.send_message(
        DetectionResult(
            spam_decision=parsed.spam_decision,
            reason=parsed.reason,
            email_id=email_id,
        )
    )
```

**Critical insight**: The `to_detection_result` executor receives `AgentExecutorResponse`, NOT raw text. It accesses `response.agent_response.text` to get the agent's JSON output, then parses with Pydantic.

### Switch-Case Routing

```python
def get_case(expected_decision: str):
    def condition(message: Any) -> bool:
        return isinstance(message, DetectionResult) and message.spam_decision == expected_decision
    return condition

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

### Agent Creation with Structured Output

```python
def create_spam_detection_agent() -> Agent:
    return Agent(
        client=FoundryChatClient(
            project_endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
            model=os.environ["FOUNDRY_MODEL"],
            credential=AzureCliCredential(),
        ),
        instructions="...",
        name="spam_detection_agent",
        default_options={"response_format": DetectionResultAgent},
    )

spam_detection_agent = AgentExecutor(create_spam_detection_agent())
```

### Message Flow Summary

```
str (email text)
  → store_email (deterministic: stores email, creates AgentExecutorRequest)
  → spam_detection_agent (AgentExecutor: receives AgentExecutorRequest, runs LLM)
  → to_detection_result (deterministic: receives AgentExecutorResponse, parses JSON to DetectionResult)
  → switch_case_edge_group (routes on DetectionResult.spam_decision)
    → handle_spam (deterministic terminal)
    → handle_uncertain (deterministic terminal)
    → submit_to_email_assistant (deterministic: creates new AgentExecutorRequest)
      → email_assistant_agent (AgentExecutor: runs LLM)
      → finalize_and_send (deterministic terminal: parses AgentExecutorResponse, yields output)
```

## 7. Complete Mixed Workflow Example

Synthesized from all samples — a complete reference showing deterministic classifier, switch-case routing, and LLM agent:

```python
"""Mixed workflow: deterministic classifier + LLM agent with switch-case routing."""

import asyncio
import os
from dataclasses import dataclass
from typing import Any, Literal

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
from agent_framework.openai import OpenAIChatClient
from pydantic import BaseModel
from typing_extensions import Never


# --- Pydantic models for structured data ---

class TicketClassification(BaseModel):
    """Output from the deterministic classifier."""
    category: Literal["billing", "technical", "general"]
    confidence: float
    ticket_id: str


class AgentSummary(BaseModel):
    """Structured output from the LLM summarizer agent."""
    summary: str
    suggested_action: str


# --- Deterministic executors (pure Python, no LLM) ---

@executor(id="classify_ticket")
async def classify_ticket(
    ticket_text: str,
    ctx: WorkflowContext[TicketClassification],
) -> None:
    """Deterministic classifier — no LLM needed."""
    text_lower = ticket_text.lower()
    if any(kw in text_lower for kw in ["invoice", "charge", "refund", "payment"]):
        category = "billing"
    elif any(kw in text_lower for kw in ["error", "crash", "bug", "broken"]):
        category = "technical"
    else:
        category = "general"

    result = TicketClassification(
        category=category,
        confidence=1.0,
        ticket_id="TICKET-001",
    )
    await ctx.send_message(result)


def get_category_case(expected: str):
    """Factory returning a predicate for switch-case matching."""
    def condition(message: Any) -> bool:
        return isinstance(message, TicketClassification) and message.category == expected
    return condition


@executor(id="handle_billing")
async def handle_billing(
    ticket: TicketClassification,
    ctx: WorkflowContext[Never, str],
) -> None:
    """Deterministic billing handler — no LLM needed."""
    await ctx.yield_output(
        f"Billing ticket {ticket.ticket_id} routed to billing queue."
    )


@executor(id="prepare_for_agent")
async def prepare_for_agent(
    ticket: TicketClassification,
    ctx: WorkflowContext[AgentExecutorRequest],
) -> None:
    """Deterministic pre-processor: converts classification to agent request."""
    prompt = (
        f"Summarize this technical support ticket and suggest an action.\n"
        f"Ticket ID: {ticket.ticket_id}\n"
        f"Category: {ticket.category}\n"
        f"Confidence: {ticket.confidence}"
    )
    await ctx.send_message(
        AgentExecutorRequest(
            messages=[Message("user", contents=[prompt])],
            should_respond=True,
        )
    )


@executor(id="finalize_response")
async def finalize_response(
    response: AgentExecutorResponse,
    ctx: WorkflowContext[Never, str],
) -> None:
    """Post-processes agent output and yields final workflow result."""
    parsed = AgentSummary.model_validate_json(response.agent_response.text)
    await ctx.yield_output(
        f"Summary: {parsed.summary}\nAction: {parsed.suggested_action}"
    )


@executor(id="handle_general")
async def handle_general(
    ticket: TicketClassification,
    ctx: WorkflowContext[Never, str],
) -> None:
    """Deterministic general handler."""
    await ctx.yield_output(
        f"General ticket {ticket.ticket_id} acknowledged. No special routing needed."
    )


# --- Agent creation (LLM-driven) ---

def create_summarizer_agent() -> Agent:
    """Create the technical support summarizer agent."""
    client = OpenAIChatClient(
        model=os.environ.get("AZURE_OPENAI_MODEL", "gpt-4o"),
        azure_endpoint=os.environ.get("AZURE_OPENAI_ENDPOINT"),
        # credential=AzureCliCredential(),  # Or use AZURE_OPENAI_API_KEY env var
    )
    return Agent(
        client=client,
        instructions=(
            "You are a technical support summarizer. "
            "Given a support ticket, provide a concise summary and suggest an action. "
            "Always return JSON with fields 'summary' (string) and 'suggested_action' (string)."
        ),
        name="tech_summarizer",
        default_options={"response_format": AgentSummary},
    )


# --- Workflow assembly ---

async def main():
    summarizer_executor = AgentExecutor(create_summarizer_agent())

    workflow = (
        WorkflowBuilder(start_executor=classify_ticket)
        .add_switch_case_edge_group(
            classify_ticket,
            [
                Case(condition=get_category_case("billing"), target=handle_billing),
                Case(condition=get_category_case("technical"), target=prepare_for_agent),
                Default(target=handle_general),
            ],
        )
        .add_edge(prepare_for_agent, summarizer_executor)
        .add_edge(summarizer_executor, finalize_response)
        .build()
    )

    events = await workflow.run("I'm getting a crash error when opening the app after the latest update.")
    outputs = events.get_outputs()
    for output in outputs:
        print(f"Workflow output: {output}")


if __name__ == "__main__":
    asyncio.run(main())
```

## Gotchas and Critical Notes

### Message Type Mismatches

1. **Deterministic → AgentExecutor**: You MUST send `AgentExecutorRequest`, `str`, `Message`, `list[Message]`, or `AgentExecutorResponse`. The `AgentExecutor` has `@handler` methods for each of these types. Sending an arbitrary Pydantic model will fail with "no handler found."

2. **AgentExecutor → Deterministic**: The downstream executor receives `AgentExecutorResponse`, NOT raw text. You must type-annotate your handler parameter as `AgentExecutorResponse` and access `.agent_response.text`.

3. **Switch-case predicates**: The `condition` callable receives the raw message object sent by `ctx.send_message()`. It must return `bool`. Test with `isinstance()` for type safety.

### @executor Decorator vs Executor Class

The `@executor` decorator creates a function-based executor. It is equivalent to creating an `Executor` subclass with a single `@handler` method. The decorator accepts `id=` as a keyword argument:

```python
@executor(id="my_executor")
async def my_executor(input: str, ctx: WorkflowContext[str]) -> None:
    await ctx.send_message(input.upper())
```

### WorkflowBuilder API

- `WorkflowBuilder(start_executor=executor)` — sets the entry point.
- `.add_edge(source, target)` — adds a directed edge.
- `.add_switch_case_edge_group(source, [Case(...), Case(...), Default(...)])` — conditional routing.
- `.build()` — creates the `Workflow` instance.

### Running Workflows

```python
# Non-streaming
events = await workflow.run("input data")
outputs = events.get_outputs()  # list[Any]
final_state = events.get_final_state()  # WorkflowRunState

# Streaming
async for event in workflow.run("input data", stream=True):
    print(event)
```

### Agent Response Access

```python
response = await agent.run("Hello!")
response.text          # str — the text output
response.messages      # list[Message] — all messages (including tool calls)
response.messages[0].author_name  # str — the agent's name
```

### Workflow State

Executors can store and retrieve state using `ctx.set_state(key, value)` and `ctx.get_state(key)`. State persists across the workflow run, enabling data sharing between executors without passing through message edges.

## Existing Instruction File Discrepancy

The project's `agent-framework.instructions.md` shows `AIAgent(model="gpt-4o", ...)` which does not match the v1.0 Python API. The correct Python class is `Agent(client=chat_client, ...)`. The `AIAgent` class exists only in the .NET SDK.

Also, the instructions show `WorkflowBuilder().add_executor("name", instance).add_switch_edge(...)` which is not the current API. The current API uses `WorkflowBuilder(start_executor=...).add_edge(source, target).add_switch_case_edge_group(source, [...])`.

## References

- Microsoft Agent Framework Python Agent overview: https://learn.microsoft.com/en-us/agent-framework/agents/?pivots=programming-language-python
- Azure OpenAI provider guidance: https://learn.microsoft.com/en-us/agent-framework/agents/providers/azure-openai?pivots=programming-language-python
- OpenAI provider page: https://learn.microsoft.com/en-us/agent-framework/agents/providers/openai?pivots=programming-language-python
- Step 2 sample (agents in workflow): python/samples/03-workflows/_start-here/step2_agents_in_a_workflow.py
- Custom agent executors sample: python/samples/03-workflows/agents/custom_agent_executors.py
- Switch-case edge group sample: python/samples/03-workflows/control-flow/switch_case_edge_group.py
- Agent source: python/packages/core/agent_framework/_agents.py
- AgentExecutor source: python/packages/core/agent_framework/_workflows/_agent_executor.py
- OpenAIChatClient source: python/packages/openai/agent_framework_openai/_chat_client.py
- OpenAI README: python/packages/openai/README.md
- FoundryChatClient source: python/packages/foundry/agent_framework_foundry/_chat_client.py

## Follow-On Questions

1. How does checkpointing interact with `AgentExecutor` when used in Azure Durable Functions?
2. What is the exact serialization format for `AgentExecutorResponse` when checkpointing is enabled?
3. How does the `context_mode` parameter on `AgentExecutor` affect multi-agent chaining beyond the three documented modes?
