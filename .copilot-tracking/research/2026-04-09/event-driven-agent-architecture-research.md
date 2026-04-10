<!-- markdownlint-disable-file -->

# Task Research: Event-Driven Agent Architecture with Observability and Evaluation

Research the ideal architecture for an autonomous agent system that is triggered by external events, executes workflows based on those events, provides observability into the process, and evaluates agent performance with real-world work. This research will inform ADR-0003.

## Task Implementation Requests

- Design an event-driven trigger architecture for autonomous agent activation
- Define workflow execution patterns for event-based agent processing
- Establish observability strategy for agent workflow visibility
- Define agent evaluation approach for measuring real-world performance
- Produce an architecture decision record (ADR-0003)

## Scope and Success Criteria

- Scope: End-to-end architecture from event ingestion through workflow execution, observability, and evaluation. Covers Azure-native services, Agent Framework integration, and evaluation tooling. Excludes specific MCP server implementations and individual agent logic.
- Assumptions:
  - Microsoft Agent Framework v1.0 is the orchestration layer (ADR-0002)
  - Python 3.12+ is the implementation language
  - Azure is the cloud platform
  - The system must handle multiple trigger types (webhooks, queues, timers, Event Grid)
- Success Criteria:
  - Identified viable architecture patterns for event-driven agent activation
  - Evaluated observability approaches with trade-offs
  - Evaluated agent evaluation strategies for real-world work
  - Selected a cohesive architecture with clear rationale
  - Actionable implementation guidance with examples

## Outline

1. Event-driven trigger patterns (Azure Functions, Event Grid, Service Bus)
2. Workflow execution architecture (Durable Functions, state management, checkpointing)
3. Observability strategy (OpenTelemetry, Application Insights, distributed tracing, Durable Task Scheduler dashboard)
4. Agent evaluation approaches (online evaluation, offline evaluation, Microsoft Foundry, custom telemetry-based evaluation)
5. Architecture alternatives and selection

## Potential Next Research

- Python v2 Durable Functions SDK syntax for orchestrators, activities, and entities in the decorator-based model
  - Reasoning: Current documentation is C#-heavy; Python API patterns need verification
  - Reference: `.copilot-tracking/research/subagents/2026-04-09/event-driven-triggers-research.md`
- Local development workflow with DTS emulator, DevUI, and Agent Framework
  - Reasoning: Developer experience for the full local stack is undocumented
  - Reference: `.copilot-tracking/research/subagents/2026-04-09/observability-patterns-research.md`
- Cost modeling for Flex Consumption with always-ready instances vs Premium plan
  - Reasoning: Deployment cost trade-offs depend on expected trigger volume
  - Reference: `.copilot-tracking/research/subagents/2026-04-09/event-driven-triggers-research.md`
- Synthetic data generation for agent evaluation datasets
  - Reasoning: Offline evaluation requires benchmark datasets that may not exist yet
  - Reference: `.copilot-tracking/research/subagents/2026-04-09/agent-evaluation-research.md`
- Foundry project setup requirements and evaluation feature cost model
  - Reasoning: Online evaluation depends on Foundry access and configuration
  - Reference: `.copilot-tracking/research/subagents/2026-04-09/agent-evaluation-research.md`

## Research Executed

### File Analysis

- `docs/decisions/0001-record-architecture-decisions.md`: MADR 4.0.0 format established, YAML frontmatter with status/date/decision-makers
- `docs/decisions/0002-select-agent-orchestration-framework.md`: Agent Framework v1.0 selected; open questions on Azure infrastructure, deployment model, evaluation tooling
- `.github/instructions/agent-framework/agent-framework.instructions.md`: Deterministic-first principle, Workflow/Agent separation, Executor patterns, checkpointing guidance
- `.github/instructions/python/python.instructions.md`: Python 3.12+, async-native, Pydantic models, ruff formatting

### Subagent Research

- `.copilot-tracking/research/subagents/2026-04-09/event-driven-triggers-research.md`: Azure Functions triggers, Durable Functions, Event Grid, Service Bus, deployment models (complete)
- `.copilot-tracking/research/subagents/2026-04-09/observability-patterns-research.md`: OpenTelemetry integration, DTS dashboard, Application Insights, MCP tracing, DevUI (complete)
- `.copilot-tracking/research/subagents/2026-04-09/agent-evaluation-research.md`: Azure AI Evaluation SDK, Foundry integration, DeepEval, LLM-as-judge, continuous evaluation (complete)
- `.copilot-tracking/research/subagents/2026-04-09/workflow-execution-research.md`: Workflow patterns, error handling, Pregel/BSP model, human-in-the-loop, testing (complete)

### External Research

- Azure Functions trigger bindings: all required types (HTTP, Queue, Timer, Event Grid, Service Bus) are GA for Python
  - Source: [https://learn.microsoft.com/en-us/azure/azure-functions/functions-triggers-bindings](https://learn.microsoft.com/en-us/azure/azure-functions/functions-triggers-bindings)
- Durable Task Scheduler: recommended replacement for Azure Storage backend, push-based dispatch, built-in dashboard
  - Source: [https://learn.microsoft.com/en-us/azure/durable-task/scheduler/durable-task-scheduler](https://learn.microsoft.com/en-us/azure/durable-task/scheduler/durable-task-scheduler)
- Agent Framework observability: GA OpenTelemetry support with GenAI semantic conventions, workflow-level spans
  - Source: [https://learn.microsoft.com/en-us/agent-framework/workflows/observability](https://learn.microsoft.com/en-us/agent-framework/workflows/observability)
- Azure AI Evaluation SDK: GA for model evaluation, preview for agent evaluation, three agentic evaluators
  - Source: [https://learn.microsoft.com/en-us/azure/foundry-classic/how-to/develop/agent-evaluate-sdk](https://learn.microsoft.com/en-us/azure/foundry-classic/how-to/develop/agent-evaluate-sdk)
- OpenTelemetry GenAI semantic conventions: standardized multi-agent spans and metrics
  - Source: [https://opentelemetry.io/docs/specs/semconv/gen-ai/gen-ai-agent-spans/](https://opentelemetry.io/docs/specs/semconv/gen-ai/gen-ai-agent-spans/)
- OpenTelemetry MCP semantic conventions: client/server spans for tool calls with W3C trace context
  - Source: [https://opentelemetry.io/docs/specs/semconv/gen-ai/mcp/](https://opentelemetry.io/docs/specs/semconv/gen-ai/mcp/)

### Project Conventions

- ADR-0001: MADR 4.0.0 format for decision records
- ADR-0002: Microsoft Agent Framework v1.0 selected as orchestration layer
- Agent Framework instructions: deterministic-first, Workflows for well-defined steps, Agents for open-ended tasks
- Python instructions: async-native, Pydantic models, OpenTelemetry

## Key Discoveries

### 1. Two-Layer Orchestration Model

Agent Framework Workflows and Azure Durable Functions are separate orchestration layers that compose together. Durable Functions provides hosting, durability, trigger infrastructure, and scale-to-zero. Agent Framework provides typed graph-based execution logic within Durable Functions activities. This layering is intentional and maps naturally: Durable orchestrators manage lifecycle; Agent Framework executors manage business logic.

### 2. Flex Consumption Plan Is the Recommended Serverless Host

The legacy Consumption plan is retired for Linux. Flex Consumption provides per-function scaling (up to 1,000 instances), VNet support, always-ready instances for cold start mitigation, and pay-per-execution billing. Python 3.12 is supported. Cold start (1-5s) is negligible compared to LLM API call latency (100ms-10s).

### 3. Durable Task Scheduler Is the Recommended Backend

Replaces Azure Storage as the Durable Functions backend. Push-based dispatch reduces latency. Built-in dashboard provides orchestration visibility, conversation history, token usage per interaction, and real-time monitoring. Local Docker emulator enables development without Azure.

### 4. Three Complementary Observability Tools

- DevUI (preview): development-time web interface for interactive debugging of agents and workflows
- Durable Task Scheduler dashboard (GA): orchestration-level visibility with agent session insights, timelines, and management
- Application Insights (GA): production APM with distributed tracing, alerting, Log Analytics, Application Map

### 5. End-to-End Trace Correlation Is Automatic

OpenTelemetry traces flow from Azure Functions trigger through Durable Functions orchestration, Agent Framework workflow sessions, executor processing, agent invocations, LLM calls, and MCP tool calls. All spans share a single trace ID. Agent Framework injects W3C Trace Context into MCP requests for cross-process tracing.

### 6. Evaluation Strategy Differs by Component Type

Deterministic executors use standard unit/integration tests (pytest). LLM agents use LLM-as-judge evaluators (IntentResolution, ToolCallAccuracy, TaskAdherence). End-to-end workflows use scenario-based evaluation. Both offline (benchmark datasets) and online (production traffic sampling) evaluation are needed.

### 7. Azure AI Evaluation SDK Plus DeepEval Cover the Gap

Azure AI Evaluation SDK provides native agentic evaluators (preview) and Foundry continuous evaluation. DeepEval provides pytest-native CI/CD integration with 50+ metrics. Using both covers the preview-period risk while Foundry agent evaluation matures to GA.

### 8. Service Bus Over Storage Queues for Triggers

Dead-letter queues, duplicate detection, FIFO ordering with sessions, and topics/subscriptions make Service Bus the right choice for agent trigger processing. Storage Queues lack the reliability features needed for production agent workflows.

### 9. Event Grid as Central Event Router

Decouples event producers from the agent system. Supports Azure resource events, custom application events, and partner SaaS events. Push delivery to Azure Functions triggers with 24-hour retry and dead-lettering.

### 10. Workflow Patterns Are Comprehensive

Agent Framework supports sequential, conditional, switch-case, fan-out, fan-in, loops, sub-workflows, and workflow-as-agent patterns. The Pregel/BSP execution model provides deterministic execution guarantees with synchronization barriers between supersteps.

## Technical Scenarios

### Scenario 1: Event-Driven Agent Architecture (Full Stack)

The complete architecture for receiving external events and executing agent workflows with observability and evaluation.

**Requirements:**

- External events trigger agent workflow execution
- Deterministic classification routes to appropriate handlers
- LLM agents handle open-ended reasoning tasks
- Full distributed tracing from trigger to final action
- Continuous evaluation of agent performance in production
- Scale-to-zero for cost efficiency

**Preferred Approach:**

Event Grid + Service Bus + Flex Consumption Azure Functions + Durable Functions (DTS backend) + Agent Framework Workflows + OpenTelemetry (Application Insights) + Azure AI Evaluation SDK with DeepEval

```text
.
+-- infra/                          # Azure infrastructure definitions
+-- src/
|   +-- agent/
|   |   +-- triggers/               # Azure Functions trigger handlers
|   |   |   +-- queue_trigger.py    # Service Bus queue trigger
|   |   |   +-- http_trigger.py     # Webhook HTTP trigger
|   |   |   +-- timer_trigger.py    # Scheduled timer trigger
|   |   |   +-- event_grid_trigger.py  # Event Grid trigger
|   |   +-- orchestrations/         # Durable Functions orchestrators
|   |   |   +-- resolve_problem.py  # Main orchestration function
|   |   +-- workflows/              # Agent Framework workflows
|   |   |   +-- problem_resolution.py  # Workflow graph definition
|   |   +-- executors/              # Workflow executors (deterministic + LLM)
|   |   |   +-- classify.py         # Deterministic classifier
|   |   |   +-- validate.py         # Input validation
|   |   |   +-- agent_handler.py    # LLM agent executor
|   |   |   +-- output_format.py    # Output formatting
|   |   +-- agents/                 # AI agent definitions
|   |   +-- models/                 # Pydantic data models
|   |   +-- evaluation/             # Custom evaluators
|   |   +-- observability/          # Telemetry configuration
|   +-- tests/
|       +-- unit/                   # Executor and model unit tests
|       +-- integration/            # Workflow graph integration tests
|       +-- evaluation/             # Evaluation datasets and test runs
```

```mermaid
graph TD
    subgraph "Event Sources"
        A[Webhooks] -->|HTTP| EG[Event Grid]
        B[Azure Resources] -->|System Events| EG
        C[SaaS Partners] -->|Partner Events| EG
        D[Timers] -->|Schedule| AF[Azure Functions]
    end

    subgraph "Ingestion"
        EG -->|Push| SB[Service Bus]
        SB -->|Queue Trigger| AF
    end

    subgraph "Execution (Flex Consumption)"
        AF -->|Start Orchestration| DF[Durable Functions]
        DF -->|Checkpoint/State| DTS[Durable Task Scheduler]
        DF -->|Run Workflow| WF[Agent Framework Workflow]
        WF -->|Deterministic| EX[Executors]
        WF -->|LLM Reasoning| AG[AI Agents]
        AG -->|Tool Calls| MCP[MCP Servers]
    end

    subgraph "Observability"
        WF -->|Spans/Metrics/Logs| OT[OpenTelemetry]
        OT --> AI[Application Insights]
        DTS --> DASH[DTS Dashboard]
        AI --> AM[Azure Monitor Alerts]
        AI --> WB[Workbooks/Dashboards]
    end

    subgraph "Evaluation"
        AI -->|Production Traces| CE[Continuous Evaluation]
        CE -->|Foundry Rules| FE[Azure AI Evaluation]
        BD[Benchmark Datasets] -->|Scheduled| FE
        FE -->|Scores| DASH2[Foundry Dashboard]
        FE -->|Alerts| AM
    end
```

**Implementation Details:**

The event flow follows a consistent pattern regardless of trigger type:

1. External event arrives at Event Grid (or directly via timer/HTTP)
2. Event Grid routes to the appropriate Service Bus topic/subscription based on event type filtering
3. Azure Functions Service Bus trigger activates and starts a Durable Functions orchestration
4. The orchestration runs an Agent Framework Workflow with typed executors
5. Deterministic executors classify, validate, and route the event
6. LLM agents handle open-ended reasoning with MCP tools for external actions
7. OpenTelemetry captures the full trace from trigger to completion
8. Application Insights stores traces for querying, alerting, and evaluation
9. Continuous evaluation rules score agent responses on production traffic
10. Scheduled evaluations run benchmark datasets for regression detection

#### Considered Alternatives

**Alternative A: Direct Azure Functions triggers without Event Grid**

Skip Event Grid and have each event source trigger Azure Functions directly. Simpler setup, but tightly couples producers to consumers, and adding new event sources requires code changes. Event Grid's filtering and dead-lettering provide reliability that direct triggers lack.

**Alternative B: Azure Container Apps instead of Flex Consumption**

Deploy as containerized functions on Container Apps. Provides GPU access for local LLM inference and custom container support, but adds container management complexity. Only warranted if local model hosting becomes a requirement.

**Alternative C: Premium plan instead of Flex Consumption**

Always-warm instances with no cold start. Higher base cost but more predictable latency. Appropriate if SLA requirements demand sub-second trigger response times, which is unlikely given LLM call latency dominates.

### Scenario 2: Observability Architecture

**Requirements:**

- Distributed tracing from trigger to final action
- LLM agent behavior visibility (token usage, reasoning, tool calls)
- MCP tool call tracing across process boundaries
- Production alerting on failures and performance degradation
- Development-time debugging for workflow and agent behavior
- Cost-effective at scale

**Preferred Approach:**

Three-tier observability: DevUI for development, DTS dashboard for orchestration monitoring, Application Insights for production APM.

```mermaid
graph LR
    subgraph "Development"
        D1[DevUI] -->|Interactive Debug| DEV[Developer]
        D2[DTS Emulator Dashboard] -->|Orchestration View| DEV
        D3[Aspire Dashboard] -->|OTLP Traces| DEV
    end

    subgraph "Production"
        P1[Azure Functions] -->|host.json telemetryMode: OpenTelemetry| OT[OpenTelemetry Collector]
        P2[Agent Framework] -->|GenAI Semantic Conventions| OT
        P3[MCP Servers] -->|W3C Trace Context| OT
        OT --> AI[Application Insights]
        OT --> DTS[DTS Dashboard]
    end

    subgraph "Alerting"
        AI --> LA[Log Analytics / KQL]
        AI --> AL[Azure Monitor Alerts]
        AI --> AM[Application Map]
        AI --> LM[Live Metrics]
    end
```

**Implementation Details:**

OpenTelemetry configuration in `host.json`:

```json
{
  "version": "2.0",
  "telemetryMode": "OpenTelemetry"
}
```

Python telemetry setup:

```python
from azure.monitor.opentelemetry import configure_azure_monitor

configure_azure_monitor()
```

Agent Framework workflow-level telemetry:

```python
workflow = (
    WorkflowBuilder(start_executor=classify)
    .add_switch_edge(classify, {"immediate": handler, "review": reviewer})
    .with_open_telemetry(
        source_name="pilot.workflow",
        configure=lambda cfg: cfg.enable_sensitive_data(False)
    )
    .build()
)
```

Cost control strategies for production:

- Disable `message.send` and `edge_group.process` spans via `WorkflowTelemetryOptions`
- Enable sensitive data capture only in development environments
- Configure Application Insights sampling for high-throughput scenarios
- Set daily ingestion caps to prevent cost spikes

#### Considered Alternatives

**Alternative A: Third-party observability (Datadog, New Relic, Grafana Cloud)**

Mature platforms with strong AI observability features. However, Agent Framework's native OpenTelemetry integration targets Application Insights, and using a third party introduces additional cost and integration work. OTLP export is possible but adds configuration overhead.

**Alternative B: Minimal observability (Application Insights only, no DTS dashboard)**

Reduces operational surface but loses orchestration-specific visibility. The DTS dashboard is included with the Durable Task Scheduler at no extra cost and provides agent session insights unavailable through Application Insights alone.

### Scenario 3: Agent Evaluation Architecture

**Requirements:**

- Measure agent quality for business task completion
- Detect performance regressions over time
- Support both offline (pre-production) and online (production) evaluation
- Evaluate deterministic and LLM components differently
- Integrate with CI/CD for automated quality gates

**Preferred Approach:**

Dual-track evaluation: Azure AI Evaluation SDK for Foundry-integrated online evaluation, DeepEval for pytest-native offline evaluation and CI/CD quality gates.

```mermaid
graph TD
    subgraph "Offline Evaluation (CI/CD)"
        BD[Benchmark Datasets] --> DE[DeepEval]
        DE -->|pytest| CI[CI Pipeline]
        CI -->|Quality Gate| PR[Pull Request]
        CE2[Custom Evaluators] --> DE
    end

    subgraph "Online Evaluation (Production)"
        PT[Production Traffic] -->|OpenTelemetry| AI[Application Insights]
        AI -->|RESPONSE_COMPLETED| CR[Continuous Evaluation Rules]
        CR --> AE[Azure AI Evaluation SDK]
        AE -->|IntentResolution| SC[Scores]
        AE -->|ToolCallAccuracy| SC
        AE -->|TaskAdherence| SC
        AE -->|Custom Evaluators| SC
        SC --> FD[Foundry Dashboard]
        SC --> AL[Azure Monitor Alerts]
    end

    subgraph "Regression Detection"
        SE[Scheduled Evaluation] -->|Weekly| BD
        SE -->|Compare Runs| RD[Regression Detection]
        RD -->|Alert| AL
    end
```

**Implementation Details:**

Component-specific evaluation strategy:

| Component type          | Evaluation approach              | Tools                          | Frequency                   |
| ----------------------- | -------------------------------- | ------------------------------ | --------------------------- |
| Deterministic executors | Unit tests, property-based tests | pytest                         | Every commit (CI)           |
| LLM agents              | LLM-as-judge, benchmark datasets | Azure AI Evaluation + DeepEval | Every PR + weekly scheduled |
| End-to-end workflows    | Scenario-based evaluation        | Custom evaluators              | Weekly scheduled            |
| Production traffic      | Continuous evaluation rules      | Foundry continuous evaluation  | Continuous (sampled)        |

Custom evaluator example for business task completion:

```python
from azure.ai.evaluation import CodeEvaluator

class TaskCompletionEvaluator(CodeEvaluator):
    def grade(self, *, query: str, response: str, context: str) -> float:
        # Domain-specific business logic to verify task completion
        result = parse_agent_response(response)
        if result.action_taken and result.outcome_verified:
            return 1.0
        if result.action_taken:
            return 0.5
        return 0.0
```

DeepEval CI/CD integration:

```python
import deepeval
from deepeval import assert_test
from deepeval.test_case import LLMTestCase
from deepeval.metrics import GEval

correctness = GEval(
    name="Task Correctness",
    criteria="Determine if the agent correctly resolved the business trigger",
    evaluation_params=[LLMTestCaseParams.INPUT, LLMTestCaseParams.ACTUAL_OUTPUT],
)

def test_agent_resolves_critical_alert():
    test_case = LLMTestCase(
        input="Critical: Database connection pool exhausted",
        actual_output=agent_response,
    )
    assert_test(test_case, [correctness])
```

#### Considered Alternatives

**Alternative A: Azure AI Evaluation SDK only**

Simpler single-vendor approach. However, agent evaluation features are preview, and the SDK lacks native CI/CD integration. DeepEval fills the CI/CD gap and provides a fallback if Foundry features change during preview.

**Alternative B: DeepEval only**

Strong CI/CD integration and open-source flexibility. However, lacks native Foundry dashboard integration and continuous evaluation rules for production monitoring. Would require custom infrastructure for online evaluation.

**Alternative C: Custom evaluation pipeline**

Build evaluation from scratch using OpenTelemetry traces and custom scoring functions. Maximum flexibility but high engineering effort for features that Azure AI Evaluation and DeepEval provide out of the box.
