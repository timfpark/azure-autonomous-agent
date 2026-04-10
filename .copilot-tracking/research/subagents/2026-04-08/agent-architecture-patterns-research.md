# Agent Architecture Patterns Research

## Research Topics & Questions

1. Deterministic-first agent patterns — decision framework for deterministic vs. agentic
2. Trigger-based agent activation — event-driven agent systems
3. Agent orchestration patterns — single vs. multi-agent, pipelines, state machines
4. Tool/skill architecture — registry, routing, selection patterns
5. ReAct, Plan-and-Execute, and other reasoning patterns
6. Reliability and error handling — production guardrails
7. State management — long-running business processes

---

## 1. Deterministic-First Agent Patterns

### Key Distinction: Workflows vs. Agents

Anthropic draws a critical architectural distinction (source: Anthropic "Building effective agents"):

- **Workflows**: LLMs and tools orchestrated through **predefined code paths**. Predictable, consistent, lower cost.
- **Agents**: LLMs **dynamically direct their own processes** and tool usage. Flexible, higher cost, potential for compounding errors.

> "We recommend finding the simplest solution possible, and only increasing complexity when needed. This might mean not building agentic systems at all."

### Decision Framework: When to Use Deterministic vs. Agentic

```
┌─────────────────────────────────────────────────────────────────────────┐
│                    DETERMINISTIC-FIRST DECISION TREE                    │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  Can the task be decomposed into fixed, known steps?                    │
│    YES → Use deterministic workflow (prompt chain, routing, pipeline)   │
│    NO  → Continue...                                                    │
│                                                                         │
│  Are the subtasks predictable at design time?                           │
│    YES → Use parallelization or orchestrator-workers workflow           │
│    NO  → Continue...                                                    │
│                                                                         │
│  Does the task require dynamic, model-driven decision-making?           │
│    YES → Use an agent with appropriate guardrails                       │
│    NO  → Optimize single LLM call with retrieval + in-context examples │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

### Deterministic-First Design Principles

1. **Start simple**: Optimized single LLM calls with retrieval and in-context examples are often enough.
2. **Add complexity only when measurably better**: Each layer of agentic behavior should demonstrably improve outcomes.
3. **Workflows for well-defined tasks**: When steps are known, use predefined code paths—they are cheaper, faster, and more predictable.
4. **Agents for open-ended problems**: Only when you cannot predict the required number of steps or hardcode a fixed path.
5. **Deterministic routing as gatekeeper**: Use classification (LLM or traditional ML) to route inputs to specialized deterministic handlers. Only escalate to agentic processing when the deterministic handler cannot resolve.
6. **Programmatic checks as gates**: Between workflow steps, insert validation logic that ensures the process stays on track before proceeding.

### Hybrid Architecture Pattern

```
                     ┌──────────────┐
     Input ────────► │  Classifier  │ (deterministic or lightweight LLM)
                     └──────┬───────┘
                            │
              ┌─────────────┼─────────────┐
              ▼             ▼             ▼
     ┌──────────────┐ ┌──────────┐ ┌────────────┐
     │ Deterministic│ │ Workflow │ │   Agent    │
     │   Handler    │ │ (chains) │ │  (dynamic) │
     └──────────────┘ └──────────┘ └────────────┘
       Known paths     Fixed steps   Open-ended
       Rule-based      LLM-assisted  LLM-directed
```

---

## 2. Trigger-Based Agent Activation

### Event-Driven Agent Patterns

LlamaIndex Workflows provide a mature model for event-driven agent activation:

- **Event-Step Architecture**: Application divided into Steps triggered by Events. Steps emit Events that trigger further Steps.
- **StartEvent / StopEvent**: Special framework events for entry and exit points.
- **Custom Events**: User-defined Pydantic models carry typed data between steps.
- **Async-first**: Workflows are built around async execution, integrating naturally with FastAPI, message queues, and webhooks.

### Integration Patterns for Business Triggers

| Trigger Type | Pattern | Integration |
|---|---|---|
| **Webhooks** | HTTP endpoint → StartEvent → Workflow | FastAPI/Flask receives webhook, emits StartEvent |
| **Message Queues** | Consumer → StartEvent → Workflow | Kafka/RabbitMQ/SQS consumer wraps message into StartEvent |
| **Scheduled** | Cron/scheduler → StartEvent → Workflow | APScheduler / CloudWatch Events / Celery Beat |
| **Database CDC** | Change Data Capture → Event → Workflow | Debezium / DynamoDB Streams trigger agent |
| **File Watch** | File system event → StartEvent → Workflow | watchdog / S3 notifications |
| **API Poll** | Polling loop → conditional StartEvent | Periodic check with change detection |

### Event-Driven Architecture

```
  ┌─────────────┐     ┌──────────────┐     ┌─────────────────┐
  │  Webhook /   │────►│  Event Bus   │────►│  Agent Router   │
  │  Queue /     │     │  (typed      │     │  (deterministic │
  │  Schedule    │     │   events)    │     │   dispatch)     │
  └─────────────┘     └──────────────┘     └────────┬────────┘
                                                     │
                                        ┌────────────┼────────────┐
                                        ▼            ▼            ▼
                                   ┌─────────┐ ┌─────────┐ ┌──────────┐
                                   │ Handler │ │Workflow │ │  Agent   │
                                   │ (determ)│ │ (chain) │ │ (dynamic)│
                                   └─────────┘ └─────────┘ └──────────┘
```

### LlamaIndex Workflow Example (Event-Driven)

```python
from workflows import Workflow, step
from workflows.events import Event, StartEvent, StopEvent

class OrderEvent(Event):
    order_id: str
    order_data: dict

class AnalysisResult(Event):
    risk_score: float
    recommendation: str

class OrderProcessingWorkflow(Workflow):
    @step
    async def classify_order(self, ev: StartEvent) -> OrderEvent | StopEvent:
        # Deterministic classification first
        if ev.order_data["amount"] < 100:
            return StopEvent(result="auto_approved")
        return OrderEvent(order_id=ev.order_id, order_data=ev.order_data)

    @step
    async def analyze_order(self, ev: OrderEvent) -> StopEvent:
        # LLM-assisted analysis only for complex cases
        ...
```

---

## 3. Agent Orchestration Patterns

### Taxonomy of Orchestration Patterns

#### 3.1 Single Agent (ReAct Loop)

The simplest pattern—one LLM in a tool-use loop.

- **Structure**: LLM → tool call → observation → LLM → ... → final answer
- **Pros**: Simple, easy to debug, low overhead
- **Cons**: One LLM call per tool invocation, no explicit planning, context window fills quickly
- **Best for**: Simple tasks with few steps, well-constrained tool sets

#### 3.2 Prompt Chaining (Sequential Workflow)

Task decomposed into a fixed sequence of LLM calls with programmatic gates between them.

- **Structure**: LLM₁ → gate → LLM₂ → gate → LLM₃
- **Pros**: Higher accuracy through focused subtasks, deterministic flow, easy to validate
- **Cons**: Higher latency (serial), inflexible to dynamic requirements
- **Best for**: Known multi-step tasks (generate → translate, outline → validate → write)

#### 3.3 Routing (Classifier-Dispatch)

Input classified and routed to specialized handlers.

- **Structure**: Classifier → { Handler_A | Handler_B | Handler_C }
- **Pros**: Separation of concerns, specialized prompts per category, cost optimization (route easy tasks to smaller models)
- **Cons**: Requires accurate classification, rigid categories
- **Best for**: Customer support (types of queries), model tier selection

#### 3.4 Parallelization (Fan-out / Fan-in)

Multiple LLMs work simultaneously. Two variants:
- **Sectioning**: Independent subtasks run in parallel
- **Voting**: Same task run multiple times for confidence

- **Pros**: Lower latency, multiple perspectives, better quality through focused attention
- **Cons**: Higher cost (multiple LLM calls), aggregation logic needed
- **Best for**: Guardrails (content + response in parallel), eval, code review

#### 3.5 Orchestrator-Workers

Central LLM dynamically breaks down tasks and delegates to workers.

- **Structure**: Orchestrator LLM → { Worker₁, Worker₂, ... WorkerN } → Synthesizer
- **Pros**: Flexible subtask creation, handles unpredictable decomposition
- **Cons**: Orchestrator is a bottleneck, higher complexity
- **Best for**: Multi-file code changes, multi-source search

#### 3.6 Evaluator-Optimizer (Self-Refinement Loop)

One LLM generates, another evaluates, looping until quality threshold met.

- **Structure**: Generator → Evaluator → (feedback loop) → Final output
- **Pros**: Iterative quality improvement, clear evaluation criteria
- **Cons**: Multiple rounds of LLM calls, latency
- **Best for**: Translation, complex writing, iterative search

#### 3.7 Multi-Agent with Subagents (Context Isolation)

Main agent delegates to specialized subagents that run in isolated context windows.

- **Structure**: Main Agent → { Subagent₁(isolated ctx), Subagent₂(isolated ctx) }
- **Pros**: Context preservation (avoids "context rot"), specialization, parallelization, multi-model
- **Cons**: Higher complexity, coordination overhead
- **Best for**: Complex research tasks, multi-domain problems

Source: LangChain Deep Agents architecture. Research from Chroma on "context rot" shows models degrade as context fills. Subagents return only summaries to the main agent.

#### 3.8 Plan-and-Execute

Explicit planning step followed by execution of each sub-step.

- **Structure**: Planner LLM → [Step₁, Step₂, ..., StepN] → Executor(s) → Re-planner → Final
- **Pros**: Faster (avoids LLM call per action), cheaper (smaller models for execution), better quality (explicit reasoning)
- **Cons**: Plan may be wrong, re-planning adds complexity
- **Best for**: Multi-step tasks requiring many tool invocations

### Orchestration Pattern Selection Guide

```
┌────────────────────────────────────────────────────────┐
│           ORCHESTRATION PATTERN SELECTION               │
├────────────────────────────────────────────────────────┤
│                                                         │
│  Fixed sequence of steps?                               │
│    → Prompt Chaining                                    │
│                                                         │
│  Input needs classification first?                      │
│    → Routing                                            │
│                                                         │
│  Independent subtasks possible?                         │
│    → Parallelization (sectioning)                       │
│                                                         │
│  Need confidence on important decisions?                │
│    → Parallelization (voting)                           │
│                                                         │
│  Subtasks unknown at design time?                       │
│    → Orchestrator-Workers                               │
│                                                         │
│  Clear evaluation criteria + iterative improvement?     │
│    → Evaluator-Optimizer                                │
│                                                         │
│  Many tool calls filling context?                       │
│    → Multi-Agent with Subagents                         │
│                                                         │
│  Multi-step with many tools, speed/cost matters?        │
│    → Plan-and-Execute                                   │
│                                                         │
│  Fully open-ended, unpredictable steps?                 │
│    → Autonomous Agent (ReAct loop)                      │
│                                                         │
└────────────────────────────────────────────────────────┘
```

---

## 4. Tool/Skill Architecture

### Tool Design Principles (Anthropic ACI — Agent-Computer Interface)

Anthropic recommends investing as much effort in Agent-Computer Interface (ACI) design as in Human-Computer Interface (HCI):

1. **Clear documentation**: Include example usage, edge cases, input format requirements, and boundaries from other tools.
2. **Obvious naming**: Parameter names and descriptions should be self-explanatory—"like writing a great docstring for a junior developer."
3. **Poka-yoke (error-proofing)**: Design tool arguments so mistakes are hard to make (e.g., require absolute file paths instead of relative).
4. **Natural format**: Keep tool input/output formats close to what models have seen in training data. Avoid overhead like line counting or JSON string-escaping.
5. **Give thinking room**: Allow the model enough tokens to reason before committing to a structured response.
6. **Test extensively**: Run many example inputs to find model mistakes and iterate on tool definitions.

### Pattern A: Static Tool Registry (Deterministic Routing)

```python
# Tools registered at startup; routing is deterministic
TOOL_REGISTRY = {
    "get_order": get_order_handler,
    "refund_order": refund_order_handler,
    "search_knowledge_base": search_kb_handler,
}

def route_tool_call(tool_name: str, args: dict):
    handler = TOOL_REGISTRY.get(tool_name)
    if not handler:
        raise ToolNotFoundError(tool_name)
    return handler(**args)
```

- **Pros**: Fast, predictable, no LLM needed for routing
- **Cons**: Inflexible, requires known tool names at call time

### Pattern B: LLM-Selected Tools (Function Calling)

The LLM receives tool definitions and selects which tool(s) to call based on context.

- **Pros**: Flexible, handles ambiguous requests, can chain tools
- **Cons**: LLM may select wrong tool, higher latency, cost

### Pattern C: Progressive Disclosure (Skills Pattern)

From LangChain Deep Agents:

- **Skill descriptions** are pre-loaded into context (lightweight).
- **Full SKILL.md instructions** are loaded only when the agent decides the skill is relevant.
- Avoids token bloat from loading all instructions upfront.
- Skills are shareable files (not code), so they work across agents and teams.

```
.deepagents/skills/
├── deploy/SKILL.md          # Name + description in context
├── review-pr/SKILL.md       # Full body loaded on demand
└── data-analysis/SKILL.md
```

### Pattern D: Hybrid Tool Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    TOOL RESOLUTION                       │
│                                                         │
│  1. Check deterministic router (exact match)            │
│     → If matched, execute directly (no LLM needed)      │
│                                                         │
│  2. Check skill registry (description match)            │
│     → If matched, load SKILL.md, follow instructions    │
│                                                         │
│  3. Fall back to LLM tool selection                     │
│     → LLM picks from available tools via function call  │
│                                                         │
│  4. If no tool found, return to user for clarification  │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

---

## 5. Reasoning Patterns

### 5.1 ReAct (Reasoning + Acting)

Source: Yao et al. (2022), "ReAct: Synergizing Reasoning and Acting in Language Models"

- **Pattern**: Interleave reasoning traces (Thought) with actions (Act) and observations (Observe) in a loop.
- **Key insight**: Reasoning traces = plan and track progress; Actions = interface with external sources for grounding.
- **Overcomes**: Hallucination in chain-of-thought (no grounding) and blind action (no reasoning).
- **Results**: Outperforms both chain-of-thought only and action-only baselines. On HotpotQA and Fever, reduces hallucination. On ALFWorld and WebShop, +34% and +10% success rate over RL/IL baselines.

```
Thought: I need to find who won the 2024 Super Bowl
Act: Search("2024 Super Bowl winner")
Observe: The Kansas City Chiefs won Super Bowl LVIII
Thought: Now I need to find their quarterback
Act: Search("Kansas City Chiefs quarterback 2024")
Observe: Patrick Mahomes
Thought: I have the answer
Act: Finish("Patrick Mahomes")
```

**Pros**: Interpretable, self-correcting, grounded in observations
**Cons**: One LLM call per step, no upfront planning, may take suboptimal paths

### 5.2 Plan-and-Execute

Source: LangChain blog, Wang et al. "Plan-and-Solve Prompting," BabyAGI

- **Pattern**: Planner generates full multi-step plan → Executor runs each step (possibly with a lighter LLM) → Re-planner adjusts if needed.
- **Key advantages over ReAct**:
  - Faster (executor doesn't need full LLM for each step)
  - Cheaper (smaller models for execution)
  - Better quality (explicit full-task reasoning)

### 5.3 ReWOO (Reasoning Without Observations)

Source: Xu et al. (2023)

- **Pattern**: Planner generates a full plan with variable references (E1, E2, ...) → Worker executes tasks sequentially, substituting variables → Solver synthesizes final answer.
- **Key innovation**: Variable assignment allows tasks to reference prior outputs without re-planning.
- **Pros**: Focused context per task (only input + variable values)
- **Cons**: Still sequential execution

### 5.4 LLMCompiler

Source: Kim et al. (2023)

- **Pattern**: Planner streams a DAG of tasks with dependencies → Task Fetching Unit schedules/executes tasks as dependencies resolve → Joiner decides to respond or re-plan.
- **Key innovations**:
  - Streamed DAG output (planner streams, parser eagerly yields tasks)
  - Parallel execution (tasks run as soon as dependencies met)
  - Variable assignment in DAG for inter-task data flow
- **Claims 3.6x speedup** over sequential approaches.

### 5.5 Evaluator-Optimizer (Self-Refinement)

- **Pattern**: Generate → Evaluate → Refine loop until quality criteria met.
- **Best for**: Tasks where LLM output benefits from iterative critique (translation, complex writing, comprehensive search).

### Reasoning Pattern Comparison

| Pattern | Planning | Execution | Parallelism | Cost | Latency | Best For |
|---|---|---|---|---|---|---|
| ReAct | Per-step | Serial | None | High | High | Simple tool tasks |
| Plan-Execute | Upfront | Serial | None | Medium | Medium | Multi-step known tools |
| ReWOO | Upfront + vars | Serial | None | Low | Medium | Variable-dependent chains |
| LLMCompiler | Upfront DAG | Parallel | Yes | Low | Low | High-throughput tool tasks |
| Self-Refine | None | Iterative | None | Medium | High | Quality-critical output |

---

## 6. Reliability and Error Handling

### Production Guardrail Patterns

#### 6.1 Parallel Guardrails (Anthropic Pattern)

Run content screening in parallel with the main agent response. Separate LLM instance for guardrails performs better than overloading the main LLM.

```
                    ┌──────────────────┐
     Input ────────►│ Guardrail LLM    │──── Block if unsafe
        │           └──────────────────┘
        │
        └──────────►┌──────────────────┐
                    │ Main Agent LLM   │──── Response
                    └──────────────────┘
```

#### 6.2 Programmatic Gates Between Steps

Insert deterministic validation between workflow steps:
- Schema validation on LLM outputs
- Business rule checks
- Confidence thresholds
- Output format validation

#### 6.3 Maximum Iteration Limits

For autonomous agents, set hard caps on iteration count to prevent runaway loops and cost explosions.

#### 6.4 Human-in-the-Loop Checkpoints

Agents pause for human review at critical decision points:
- Before executing irreversible actions (payments, deletions, deployments)
- When confidence is below threshold
- At predefined checkpoints in long-running workflows

LlamaIndex Workflows support this via interactive, stateful runs with human input collection.

#### 6.5 Self-Healing Pipeline (LangChain Production Pattern)

Source: LangChain "How My Agents Self-Heal in Production"

A fully automated detection-triage-fix loop for production agent deployments:

1. **Deploy** → GitHub Action triggers monitoring
2. **Detect** → Collect error logs, normalize into error signatures, compare against 7-day baseline using Poisson model
3. **Triage** → Triage agent classifies changed files (runtime, prompt, config, test, docs), establishes causal links between diff and error
4. **Fix** → Coding agent (Open SWE) investigates, writes fix, opens PR
5. **Review** → Human reviews and merges

Key techniques:
- **Error signature normalization**: regex-strip UUIDs, timestamps, numeric strings → bucket similar errors
- **Poisson-based anomaly detection**: statistical test (p < 0.05) against baseline error rate per signature
- **Causal attribution**: triage agent must find concrete link between diff line and observed error
- **Fix-forward vs. rollback**: severity-based decision on whether to patch or rollback

#### 6.6 Retry and Fallback Strategies

| Strategy | When to Use |
|---|---|
| **Retry with same prompt** | Transient API failures, rate limits |
| **Retry with modified prompt** | LLM output format errors, missing fields |
| **Fallback to alternative LLM** | Primary model degraded, cost optimization |
| **Fallback to deterministic handler** | LLM consistently fails on this input type |
| **Human escalation** | All automated paths exhausted |

#### 6.7 Sandbox Execution

- Run agent tool calls in sandboxed environments (containers, VMs)
- Validate tool outputs before applying to production systems
- Use dry-run modes for destructive operations

---

## 7. State Management

### State Management Approaches

#### 7.1 Graph-Based State (LangGraph Pattern)

LangGraph models agent state as a typed state object that flows through graph nodes:
- State is a typed dictionary or Pydantic model
- Each node receives state, modifies it, passes to next node
- Persistence via checkpointing enables resume after interruptions
- Supports human-in-the-loop by pausing at checkpoints

#### 7.2 Event-Driven State (LlamaIndex Workflows)

LlamaIndex Workflows manage state through:
- **Events as state carriers**: Typed Pydantic events carry data between steps
- **Context object**: Global workflow state accessible by all steps
- **Checkpointing**: `WorkflowCheckpointer` saves/restores workflow state at step boundaries
- **Durable execution**: Integration with DBOS for workflows that survive process restarts

#### 7.3 External State Store

For long-running business processes:
- **Database-backed**: Store agent state in PostgreSQL/DynamoDB with versioning
- **Redis/cache**: Fast access for short-lived agent sessions
- **Event sourcing**: Record all state transitions as events for audit and replay

#### 7.4 State Management for Long-Running Processes

| Concern | Solution |
|---|---|
| **Process restarts** | Checkpoint/durable execution (DBOS, Temporal) |
| **Multi-step resume** | Persist step index + accumulated results |
| **Concurrent access** | Optimistic locking or event sourcing |
| **Audit trail** | Event log of all state transitions |
| **Timeout handling** | Per-step and overall workflow timeouts |
| **Partial failure** | Compensating transactions, saga pattern |

### AutoGen State Pattern (Message-Based)

Microsoft AutoGen manages state through message passing:
- **Topic-based pub/sub**: Agents subscribe to typed topics
- **Direct messaging**: Agents communicate via `AgentId` with request/response
- **Runtime manages lifecycle**: Agent instances created on-demand when messages arrive
- State is implicit in the conversation history and agent memory

---

## Architecture Reference Diagram

```
┌────────────────────────────────────────────────────────────────────────┐
│                     AUTONOMOUS AGENT SYSTEM                            │
├────────────────────────────────────────────────────────────────────────┤
│                                                                        │
│  ┌─────────────┐    ┌──────────────────────────────────────────────┐  │
│  │  TRIGGERS    │    │           AGENT ROUTER                       │  │
│  │             │    │  ┌────────────────────────────────────────┐  │  │
│  │ • Webhooks  │───►│  │ Deterministic Classification           │  │  │
│  │ • Queues    │    │  │  ├─ Known pattern → Deterministic path │  │  │
│  │ • Schedule  │    │  │  ├─ Workflow match → Workflow engine   │  │  │
│  │ • CDC       │    │  │  └─ Unknown → Agent (LLM-directed)    │  │  │
│  │ • API       │    │  └────────────────────────────────────────┘  │  │
│  └─────────────┘    └──────────────┬───────────────────────────────┘  │
│                                    │                                   │
│                     ┌──────────────┼──────────────┐                   │
│                     ▼              ▼              ▼                   │
│              ┌────────────┐ ┌───────────┐ ┌─────────────┐            │
│              │DETERMINISTIC│ │ WORKFLOW  │ │   AGENT     │            │
│              │  HANDLER   │ │  ENGINE   │ │   ENGINE    │            │
│              │            │ │           │ │             │            │
│              │ Rules      │ │ Chains    │ │ ReAct/P&E   │            │
│              │ Templates  │ │ Routing   │ │ Tool select │            │
│              │ Lookups    │ │ Parallel  │ │ Reasoning   │            │
│              └────────────┘ │ Gates     │ │ Subagents   │            │
│                             └───────────┘ └──────┬──────┘            │
│                                                   │                   │
│  ┌────────────────────────────────────────────────┼────────────────┐  │
│  │                    TOOL / SKILL LAYER           │                │  │
│  │                                                 ▼                │  │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐      │  │
│  │  │ Tool Registry│  │ Skill Store  │  │ LLM Tool Select  │      │  │
│  │  │ (deterministic│  │ (progressive │  │ (function calling │      │  │
│  │  │  dispatch)   │  │  disclosure) │  │  fallback)       │      │  │
│  │  └──────────────┘  └──────────────┘  └──────────────────┘      │  │
│  └────────────────────────────────────────────────────────────────┘  │
│                                                                        │
│  ┌────────────────────────────────────────────────────────────────┐  │
│  │                    CROSS-CUTTING CONCERNS                       │  │
│  │                                                                  │  │
│  │  State Management │ Guardrails │ Human-in-Loop │ Observability  │  │
│  │  Checkpointing    │ Retry/Fallback │ Audit Log │ Error Handling │  │
│  └────────────────────────────────────────────────────────────────┘  │
│                                                                        │
└────────────────────────────────────────────────────────────────────────┘
```

---

## Follow-On Questions

1. What are the performance benchmarks for different reasoning patterns (ReAct vs Plan-and-Execute vs LLMCompiler) in business domain tasks?
2. How do frameworks like Temporal, Inngest, or Hatchet compare to LlamaIndex DBOS for durable agent workflow execution?
3. What are the cost optimization strategies for multi-agent systems (model routing, caching, prompt optimization)?
4. How do memory systems (short-term, long-term, episodic) integrate with agent state management?
5. What are the testing strategies for non-deterministic agent behaviors?

---

## References

1. Anthropic. "Building effective agents." 2024-12-19.
   https://www.anthropic.com/engineering/building-effective-agents
2. LangChain. "LangGraph documentation."
   https://langchain-ai.github.io/langgraph/
3. LlamaIndex. "Workflows documentation."
   https://developers.llamaindex.ai/python/llamaagents/workflows
4. LlamaIndex. "Framework documentation."
   https://developers.llamaindex.ai/python/framework/
5. Yao et al. "ReAct: Synergizing Reasoning and Acting in Language Models." 2022.
   https://react-lm.github.io/ / https://arxiv.org/abs/2210.03629
6. Wang et al. "Plan-and-Solve Prompting." 2023.
   https://arxiv.org/abs/2305.04091
7. Xu et al. "ReWOO: Decoupling Reasoning from Observations for Efficient Augmented Language Models." 2023.
   https://arxiv.org/abs/2305.18323
8. Kim et al. "LLMCompiler: An LLM Compiler for Parallel Function Calling." 2023.
   https://arxiv.org/abs/2312.04511
9. LangChain. "Plan-and-Execute Agents." 2024-02-13.
   https://blog.langchain.com/planning-agents
10. LangChain. "Building Multi-Agent Applications with Deep Agents." 2026-01-21.
    https://blog.langchain.com/building-multi-agent-applications-with-deep-agents/
11. LangChain. "How My Agents Self-Heal in Production." 2026-04-03.
    https://blog.langchain.com/production-agents-self-heal/
12. Microsoft. "AutoGen Design Patterns."
    https://microsoft.github.io/autogen/stable/user-guide/core-user-guide/design-patterns/intro.html
13. Nakajima, Y. "BabyAGI."
    https://github.com/yoheinakajima/babyagi
