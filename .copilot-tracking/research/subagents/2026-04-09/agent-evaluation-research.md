<!-- markdownlint-disable-file -->
# Agent Evaluation Research

## Research Topics and Questions

1. What is Microsoft Foundry and how does it integrate with Agent Framework for agent evaluation? What is the current status (GA vs preview)?
2. What evaluation approaches exist for autonomous agents? (online evaluation in production, offline evaluation with test datasets, human-in-the-loop review)
3. How do you measure agent quality for business task completion? (success rate, accuracy, latency, cost, user satisfaction)
4. What is the role of LLM-as-judge patterns for evaluating agent outputs?
5. How can telemetry data from OpenTelemetry be used for evaluation? (mining production traces for quality signals)
6. What are regression detection patterns for agents? (detecting when agent performance degrades)
7. How does evaluation work with deterministic vs LLM-driven components?
8. What open-source evaluation frameworks exist? (promptflow evaluation, ragas, deepeval, custom metrics)
9. How do you build an evaluation pipeline that runs continuously on production data?
10. What is the relationship between observability and evaluation? How do they complement each other?

---

## 1. Microsoft Foundry and Agent Framework Evaluation Integration

### What is Microsoft Foundry?

Microsoft Foundry (formerly Azure AI Foundry / Azure AI Studio) is Microsoft's managed Azure platform for building, deploying, and operating AI agents. It provides:

* A portal for agent development, deployment, and monitoring
* Agent Service for hosting and scaling AI agents
* An evaluation SDK and built-in evaluator catalog
* Observability via Application Insights integration
* Control plane for managing agent lifecycle

### Foundry Evaluation SDK

The Azure AI Evaluation SDK (`pip install azure-ai-evaluation`) provides programmatic evaluation capabilities. It is the primary Microsoft tool for evaluating AI agents and applications.

**Current status (as of April 2026):**

* The Azure AI Evaluation SDK and evaluators are **generally available** for model and dataset evaluation
* Agent evaluation features remain in **public preview** (no SLA, not recommended for production workloads)
* The Foundry portal evaluation wizard is in preview
* Continuous evaluation rules are in preview
* Custom evaluators (code-based and prompt-based) are in preview

### Agent Framework Integration

Agent Framework v1.0 lists "Foundry Tools, Memory, Observability and Evaluations integration" as a **preview feature**. The integration works through:

* `AIAgentConverter` class converts Agent Framework thread data into evaluation-compatible formats
* Converter support for both Foundry Agent Service agents and Semantic Kernel agents
* OpenAI-style agent message schema for evaluating agents built outside Foundry
* Results can be logged to Foundry projects for visualization and comparison

### Built-in Agentic Evaluators

Three evaluators are designed specifically for agent workflows:

| Evaluator                    | What It Measures                                                    | Input Requirements                                |
|------------------------------|---------------------------------------------------------------------|---------------------------------------------------|
| `IntentResolutionEvaluator`  | Whether the agent correctly identifies the user's intent            | query (required), response (required)             |
| `ToolCallAccuracyEvaluator`  | Whether the agent made correct function/tool calls                  | query (required), tool_calls or response, tool_definitions (required) |
| `TaskAdherenceEvaluator`     | Whether the agent's final response adheres to assigned tasks        | query (required), response (required)             |

All agentic evaluators output:

* A numerical score (1-5 Likert scale)
* A pass/fail result based on a configurable threshold (default: 3)
* A reason explaining the score

### Additional Quality Evaluators Applicable to Agents

| Category                | Evaluators                                                                                     |
|-------------------------|------------------------------------------------------------------------------------------------|
| General quality         | CoherenceEvaluator, FluencyEvaluator, RelevanceEvaluator                                       |
| RAG quality             | GroundednessEvaluator, GroundednessProEvaluator, RetrievalEvaluator, ResponseCompletenessEvaluator |
| NLP metrics             | SimilarityEvaluator, F1ScoreEvaluator, RougeScoreEvaluator, BleuScoreEvaluator                 |
| Safety                  | ViolenceEvaluator, SexualEvaluator, SelfHarmEvaluator, HateUnfairnessEvaluator                 |
| Security                | IndirectAttackEvaluator, ProtectedMaterialEvaluator, CodeVulnerabilityEvaluator                |
| Azure OpenAI graders    | AzureOpenAILabelGrader, AzureOpenAIStringCheckGrader, AzureOpenAIGrader                        |

Source: <https://learn.microsoft.com/en-us/azure/foundry-classic/how-to/develop/evaluate-sdk>
Source: <https://learn.microsoft.com/en-us/azure/foundry-classic/how-to/develop/agent-evaluate-sdk>

---

## 2. Evaluation Approaches for Autonomous Agents

### Three-Stage Lifecycle Model

Microsoft Foundry documents a three-stage AI application lifecycle for evaluation:

**Stage 1: Base Model Selection**

* Compare models on quality, task performance, ethical considerations, safety profiles
* Use Foundry benchmark for comparing models on public datasets or custom data
* Evaluate specific model endpoints with the Azure AI Evaluation SDK

**Stage 2: Pre-production Evaluation (Offline)**

* Evaluate with test datasets using quality, safety, or custom evaluators
* Use the Foundry portal evaluation wizard or SDK
* AI red teaming agent (PyRIT framework) for adversarial testing
* Generate synthetic and simulated data for edge case testing
* Validate task adherence, groundedness, relevance, and safety

**Stage 3: Post-production Monitoring (Online)**

* Continuous evaluation on sampled production traffic
* Scheduled evaluation against benchmark test datasets to detect drift
* Scheduled red teaming for ongoing adversarial testing
* Azure Monitor alerts for quality threshold failures
* Real-time dashboards for operational metrics

### Evaluation Data Formats

* **Single-turn**: query-response pairs in JSONL format
* **Conversation (multi-turn)**: messages array with role, content, and context
* **Agent messages**: OpenAI-style message list with system, user, assistant, and tool roles, including tool calls and results

Source: <https://learn.microsoft.com/en-us/azure/foundry/concepts/observability>

---

## 3. Measuring Agent Quality for Business Task Completion

### Operational Metrics

| Metric          | Description                                              | Source                     |
|-----------------|----------------------------------------------------------|----------------------------|
| Run success rate | Percentage of agent runs completing successfully         | Application Insights       |
| Latency          | Response time for agent runs                             | OpenTelemetry spans        |
| Token usage      | Token counts for agent traffic                           | Model API telemetry        |
| Error rate       | Rate of failed runs, timeouts, or exceptions             | Application Insights       |
| Cost per run     | Token cost + compute cost per agent execution            | Usage tracking             |

### Quality Metrics (LLM-as-judge)

* Intent resolution: did the agent understand what was asked? (1-5 scale)
* Tool call accuracy: did the agent call the right tools with right parameters? (1-5 scale)
* Task adherence: did the agent follow its instructions and complete the task? (1-5 scale)
* Groundedness: is the response supported by retrieved evidence? (1-5 scale)
* Relevance: is the response relevant to the query? (1-5 scale)

### Business-Specific Metrics (Custom Evaluators)

For autonomous business agents, custom evaluators are needed:

* **Task completion rate**: did the agent resolve the business trigger?
* **Action correctness**: did the agent take the right actions?
* **Time to resolution**: how quickly was the problem resolved?
* **Escalation rate**: how often did the agent require human intervention?
* **Business outcome accuracy**: did the agent produce the correct business result?
* **Side effect safety**: did the agent avoid unintended consequences?

These can be implemented as:

* **Code-based evaluators**: Python `grade()` functions for deterministic checks (format validation, keyword matching, rule-based scoring). Returns float 0.0-1.0.
* **Prompt-based evaluators**: LLM judge prompts for subjective quality assessments (tone, completeness, domain-specific accuracy). Returns ordinal (1-5), continuous, or binary scores.

Source: <https://learn.microsoft.com/en-us/azure/foundry/concepts/evaluation-evaluators/custom-evaluators>

---

## 4. LLM-as-Judge Patterns

### How It Works

LLM-as-judge uses a GPT model as a scoring judge. The Azure AI Evaluation SDK requires a GPT model (`gpt-4`, `gpt-4o`, `gpt-4o-mini`) configured as `model_config`. The judge evaluates each sample against a rubric and returns a score with reasoning.

**Key characteristics:**

* Chain-of-thought reasoning generates explanations for scores
* `max_token` for evaluation generation ranges from 800 (most evaluators) to 3000 (`ToolCallAccuracyEvaluator`)
* Supports both reasoning models (o3-mini, o-series) and non-reasoning models
* Reasoning models recommended for complex evaluation requiring refined judgment

### Patterns in the Azure AI Evaluation SDK

1. **Built-in LLM judges**: Pre-defined prompts with structured rubrics (IntentResolution, TaskAdherence, ToolCallAccuracy, etc.)
2. **Custom prompt-based evaluators**: User-defined judge prompts with template variables (`{{response}}`, `{{query}}`) and configurable scoring (ordinal, continuous, binary)
3. **Azure OpenAI graders**: Graders using Azure OpenAI API with custom templates for label, string check, text similarity, and general grading

### DeepEval Framework Patterns

DeepEval implements several LLM-as-judge techniques:

* **G-Eval**: Research-backed approach that generates evaluation steps, then uses those steps with test case data for scoring. Best for subjective criteria like correctness, coherence, tone.
* **DAG (Deep Acyclic Graph)**: Decision-tree based LLM-as-judge for objective or mixed criteria. Makes deterministic scores possible by using multiple confined LLM calls.
* **QAG (Question-Answer Generation)**: Generates questions from the context, then checks if the response answers them correctly.

### Best Practices for LLM-as-Judge

* Use strong models (GPT-4o, o3-mini) for the judge to reduce scoring variability
* Open-source judge prompts for transparency (Azure AI Evaluation SDK does this)
* Customize definitions and grading rubrics to your domain specifics
* Limit metrics to 2-3 generic system-specific + 1-2 custom use-case-specific
* Use referenceless metrics for production evaluation (no ground truth needed)
* Use reference-based metrics for offline evaluation (ground truth available)

Source: <https://deepeval.com/docs/metrics-introduction>
Source: <https://learn.microsoft.com/en-us/azure/foundry-classic/how-to/develop/evaluate-sdk>

---

## 5. OpenTelemetry Telemetry for Evaluation

### Tracing Architecture in Foundry

Microsoft Foundry uses OpenTelemetry semantic conventions for distributed tracing. Traces are stored in Azure Monitor Application Insights.

**What tracing captures:**

* User inputs and agent outputs
* Tool usage (tool calls, arguments, results)
* Token consumption
* Duration and latency signals
* Agent planning and reasoning steps
* Agent-to-agent interactions (multi-agent orchestration)

### Multi-Agent Semantic Conventions

Microsoft (with Cisco Outshift) introduced OpenTelemetry semantic conventions for multi-agent systems, integrated into:

* Microsoft Agent Framework
* LangChain / LangGraph
* OpenAI Agents SDK

Key span types for agents:

| Span Type      | Name                         | Purpose                                                     |
|----------------|------------------------------|-------------------------------------------------------------|
| Span           | `execute_task`               | Task planning and event propagation                         |
| Child Span     | `agent_to_agent_interaction` | Communication between agents                                |
| Child Span     | `agent.state.management`     | Context and memory management                               |
| Child Span     | `agent_planning`             | Agent's internal planning steps                             |
| Child Span     | `agent orchestration`        | Agent-to-agent orchestration                                |
| Attribute      | `tool.call.arguments`        | Arguments passed during tool invocation                     |
| Attribute      | `tool.call.results`          | Results returned by tools                                   |
| Event          | `Evaluation`                 | Structured evaluation of agent performance and decisions    |

### Using Traces for Evaluation

* **Correlate evaluation run IDs with trace data** to analyze quality and performance in a unified view
* **Mine production traces** for quality signals by querying Application Insights with KQL
* **Sample production traffic** for continuous evaluation (configurable sample rate)
* Traces provide the raw data (inputs, outputs, tool calls) that evaluators need to score

### Best Practices

* Use consistent span attributes across all agents and tools
* Correlate evaluation run IDs with traces
* Redact sensitive content from telemetry
* Treat trace data as production telemetry with appropriate access controls and retention

Source: <https://learn.microsoft.com/en-us/azure/foundry/observability/concepts/trace-agent-concept>

---

## 6. Regression Detection Patterns

### Foundry Dashboard Metrics

The Agent Monitoring Dashboard provides charts for:

* Token usage trends over time
* Latency trends
* Run success rate trends
* Evaluation metric scores over time
* Red teaming scan results

**Regression signals:**

* Run success rate below 95% warrants investigation
* Latency above 10 seconds may indicate throttling, complex tool calls, or network issues
* Evaluation scores declining over time indicate quality regression
* Failed red team scans indicate security risks

### Scheduled Evaluation for Drift Detection

* Run evaluations on a schedule against fixed benchmark test datasets
* Compare results across runs to detect systematic drift
* Alert when evaluation scores drop below thresholds

### Continuous Evaluation Rules

Foundry supports continuous evaluation rules (SDK-based):

```python
from azure.ai.projects.models import (
    EvaluationRule,
    ContinuousEvaluationRuleAction,
    EvaluationRuleFilter,
    EvaluationRuleEventType,
)

continuous_eval_rule = project_client.evaluation_rules.create_or_update(
    id="my-continuous-eval-rule",
    evaluation_rule=EvaluationRule(
        display_name="Quality Check",
        action=ContinuousEvaluationRuleAction(
            eval_id=eval_object.id,
            max_hourly_runs=100
        ),
        event_type=EvaluationRuleEventType.RESPONSE_COMPLETED,
        filter=EvaluationRuleFilter(agent_name=agent.name),
        enabled=True,
    ),
)
```

Continuous evaluation fires on `RESPONSE_COMPLETED` events, running the specified evaluators on sampled agent responses.

### DeepEval Regression Testing

DeepEval provides regression testing by comparing test runs:

* Green rows: LLM has shown improvement on specific test cases
* Red rows: areas of regression
* Side-by-side test case comparison across runs
* Integrates with CI/CD via `deepeval test run`

Source: <https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/how-to-monitor-agents-dashboard>

---

## 7. Evaluation for Deterministic vs LLM-Driven Components

### Deterministic Components (Workflow Executors)

For deterministic executors (validation, transformation, routing, formatting):

* **Standard software testing applies**: unit tests, integration tests, property-based tests
* **Assertions on output correctness**: exact match, schema validation, constraint satisfaction
* **Code-based evaluators** in Foundry: Python `grade()` functions for rule-based checks
* **No LLM judge needed**: outputs are predictable and can be verified programmatically
* Metrics: correctness rate, execution time, error rate

### LLM-Driven Components (Agents)

For LLM agents (classification, reasoning, summarization, action selection):

* **LLM-as-judge evaluators**: IntentResolution, TaskAdherence, ToolCallAccuracy
* **Reference-based evaluation (offline)**: compare against ground truth datasets
* **Referenceless evaluation (online)**: score quality without ground truth
* **Prompt-based custom evaluators**: domain-specific quality checks
* Metrics: quality scores, consistency, safety scores, cost efficiency

### Composite Evaluation Strategy

For the pilot system's mixed deterministic-LLM architecture:

* Test deterministic executors with standard unit/integration tests (pytest)
* Test LLM agents with evaluation datasets and LLM-as-judge metrics
* Test end-to-end workflows with scenario-based evaluation (full trigger-to-output flows)
* Monitor both component types in production with OpenTelemetry
* Apply different evaluation frequencies: deterministic on every change (CI), LLM on scheduled cadence + continuous sampling

---

## 8. Open-Source Evaluation Frameworks

### Azure AI Evaluation SDK

* **Package**: `pip install azure-ai-evaluation`
* **Status**: GA for model/dataset evaluation; agent evaluation in preview
* **Strengths**: Native Azure integration, built-in agentic evaluators, Foundry portal visualization, continuous evaluation rules, converter support for multiple agent frameworks
* **Limitations**: Preview status for agent features, requires Azure infrastructure
* **Best for**: Teams already on Azure with Foundry projects

### DeepEval

* **Package**: `pip install deepeval`
* **Status**: Stable open-source (MIT license), active development (50+ metrics)
* **Strengths**: Pytest integration (`deepeval test run`), CI/CD native, 50+ metrics, component-level evaluation via tracing, G-Eval and DAG LLM-as-judge patterns, custom metric templates, production monitoring via Confident AI
* **Limitations**: Cloud features (Confident AI) are commercial, primarily focused on LLM evaluation (less agent-specific)
* **Agent metrics**: ToolCorrectnessMetric, ConversationCompletenessMetric, custom G-Eval/DAG metrics
* **Best for**: Teams wanting pytest-native evaluation with CI/CD integration

### RAGAS

* **Package**: `pip install ragas`
* **Status**: Stable open-source (Apache-2.0 license)
* **Strengths**: RAG-specific evaluation metrics (answer relevancy, faithfulness, context precision/recall), well-documented, widely adopted
* **Limitations**: Primarily RAG-focused, less coverage for general agent workflows
* **Best for**: RAG pipeline evaluation, can complement agent-specific evaluators

### PromptFlow Evaluation (Azure AI)

* **Status**: Integrated into Azure AI Evaluation SDK
* **Strengths**: Flow-based evaluation with prompt engineering, Azure DevOps integration
* **Limitations**: Being folded into the broader Azure AI Evaluation SDK
* **Best for**: Teams using PromptFlow for prompt engineering

### Comparison for Pilot Project

| Criterion                      | Azure AI Evaluation   | DeepEval              | RAGAS                 |
|--------------------------------|-----------------------|-----------------------|-----------------------|
| Agent-specific evaluators      | Yes (preview)         | Partial               | No                    |
| LLM-as-judge                   | Yes                   | Yes                   | Yes                   |
| Custom evaluators              | Yes (code + prompt)   | Yes (G-Eval, DAG)     | Yes                   |
| CI/CD integration              | Manual                | Pytest native         | Manual                |
| Production monitoring          | Yes (Foundry)         | Yes (Confident AI)    | No                    |
| Azure native                   | Yes                   | No                    | No                    |
| Open-source prompts            | Yes                   | Yes                   | Yes                   |
| Cost                           | Free SDK + Azure cost | Free + paid cloud     | Free                  |

---

## 9. Continuous Evaluation Pipeline on Production Data

### Architecture Pattern

```text
Production Agent Traffic
    |
    v
OpenTelemetry Traces --> Application Insights
    |
    v
Continuous Evaluation Rules (Foundry)
    |-- On RESPONSE_COMPLETED event
    |-- Sampled at configurable rate
    |-- Max hourly runs limit (default 100)
    |
    v
Built-in + Custom Evaluators
    |
    v
Evaluation Results --> Foundry Portal Dashboard
    |                   |
    v                   v
Azure Monitor Alerts    Comparison & Regression Reports
```

### Implementation Steps

1. **Instrument agent with OpenTelemetry**: Emit traces with semantic conventions for gen-AI
2. **Connect Application Insights**: Link Foundry project to Application Insights resource
3. **Define evaluators**: Select built-in evaluators and create custom evaluators for domain-specific quality
4. **Create evaluation objects**: Define what evaluators run and their configuration
5. **Create continuous evaluation rules**: Fire evaluators on `RESPONSE_COMPLETED` events, filtered by agent name
6. **Configure scheduled evaluations**: Run benchmark datasets on a schedule for drift detection
7. **Set up alerts**: Configure Azure Monitor alerts for score thresholds, latency, error rates
8. **Review dashboard**: Use Foundry's Agent Monitoring Dashboard for operational and quality metrics

### For Custom Agents (Outside Foundry Agent Service)

Foundry can monitor agents not running on the platform:

1. Register your custom agent in Foundry via the control plane
2. Instrument the agent with OpenTelemetry semantic conventions for gen-AI
3. Send telemetry to the same Application Insights instance as the Foundry project
4. Continuous evaluation features become available for the custom agent

This is directly relevant to the pilot project, which runs agents on Azure Functions rather than Foundry Agent Service.

Source: <https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/how-to-monitor-agents-dashboard>

---

## 10. Relationship Between Observability and Evaluation

### Microsoft Foundry's Three Pillars

Microsoft Foundry defines three core capabilities as complementary:

1. **Tracing**: Captures execution flow (inputs, outputs, tool calls, reasoning steps, latencies). Built on OpenTelemetry. Answers "what happened?"
2. **Evaluation**: Measures quality, safety, and reliability of responses throughout lifecycle. Uses LLM-as-judge and code-based metrics. Answers "how good was it?"
3. **Monitoring**: Tracks operational metrics (token usage, latency, success rates, quality scores) in production. Integrated with Azure Monitor. Answers "is it getting worse?"

### How They Complement Each Other

* **Observability provides the data, evaluation interprets it**: Traces capture raw inputs/outputs/tool calls; evaluators score the quality of those interactions
* **Evaluation results become monitoring signals**: Quality scores from evaluators are tracked over time in dashboards and alert on degradation
* **Tracing enables debugging evaluation failures**: When an evaluator flags a low score, traces show exactly which step caused the issue
* **Monitoring triggers re-evaluation**: When operational metrics degrade (latency spikes, error rate increase), scheduled evaluations can verify whether quality has also declined

### Unified View

The Foundry Agent Monitoring Dashboard combines:

* Operational metrics (latency, token usage, success rate)
* Evaluation scores (quality and safety metrics from continuous evaluation)
* Red teaming results (security scan outcomes)

All data flows through Application Insights, enabling KQL queries that join operational telemetry with evaluation scores for unified analysis.

---

## Key Discoveries Summary

1. **Azure AI Evaluation SDK is the primary evaluation tool**: GA for model/dataset evaluation, preview for agent-specific features. Install: `pip install azure-ai-evaluation`.

2. **Three agentic evaluators exist**: IntentResolution, ToolCallAccuracy, TaskAdherence. All use LLM-as-judge with 1-5 scoring and pass/fail thresholds.

3. **Foundry supports continuous evaluation on production traffic**: Rules fire on agent response completion events, running evaluators at a configurable sample rate. Available via SDK.

4. **Custom agents can use Foundry monitoring**: Register the agent in Foundry, instrument with OpenTelemetry gen-AI semantic conventions, send telemetry to Application Insights. This enables continuous evaluation for agents running on Azure Functions.

5. **Custom evaluators cover both deterministic and LLM patterns**: Code-based evaluators (Python `grade()` functions) for rule-based checks; prompt-based evaluators (LLM judge prompts) for subjective quality. Both can be added to the Foundry evaluator catalog.

6. **DeepEval is the strongest open-source alternative**: Pytest-native, CI/CD integration, 50+ metrics, component-level tracing, G-Eval/DAG patterns. Complements Azure AI Evaluation for offline testing.

7. **OpenTelemetry multi-agent semantic conventions are standardized**: Microsoft + Cisco collaboration. Integrated into Agent Framework, LangChain, OpenAI Agents SDK. Provides the data substrate for both monitoring and evaluation.

8. **Evaluation strategy should differ by component type**: Deterministic executors use standard tests; LLM agents use LLM-as-judge evaluators; end-to-end workflows use scenario-based evaluation.

9. **Regression detection combines scheduled evaluation + continuous monitoring**: Fixed benchmark datasets on a schedule detect systemic drift; continuous evaluation catches acute quality drops; alerts notify on threshold violations.

10. **Evaluation tooling is still maturing**: Agent evaluation in Foundry remains preview, the Foundry portal is evolving (classic vs new portal), and the evaluation SDK is under active development. An interim strategy using both Foundry preview features and open-source tools (DeepEval) reduces risk.

---

## Research Sources

### Microsoft Documentation

* Azure AI Evaluation SDK: <https://learn.microsoft.com/en-us/azure/foundry-classic/how-to/develop/evaluate-sdk>
* Agent evaluation (preview): <https://learn.microsoft.com/en-us/azure/foundry-classic/how-to/develop/agent-evaluate-sdk>
* Observability in generative AI: <https://learn.microsoft.com/en-us/azure/foundry/concepts/observability>
* Agent tracing overview: <https://learn.microsoft.com/en-us/azure/foundry/observability/concepts/trace-agent-concept>
* Agent Monitoring Dashboard: <https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/how-to-monitor-agents-dashboard>
* Custom evaluators (preview): <https://learn.microsoft.com/en-us/azure/foundry/concepts/evaluation-evaluators/custom-evaluators>

### Open-Source Frameworks

* DeepEval documentation: <https://deepeval.com/docs/getting-started>
* DeepEval metrics introduction: <https://deepeval.com/docs/metrics-introduction>

### Workspace References

* ADR-0002 (framework selection): `docs/decisions/0002-select-agent-orchestration-framework.md`
* Agent Framework deep dive: `.copilot-tracking/research/subagents/2026-04-08/microsoft-agent-framework-research.md`
* Primary research: `.copilot-tracking/research/2026-04-08/autonomous-agent-system-research.md`
* Agent Framework instructions: `.github/instructions/agent-framework/agent-framework.instructions.md`

---

## Clarifying Questions

1. **Production vs development evaluation priority**: Should the evaluation strategy initially focus on offline (pre-production) evaluation or online (production) evaluation, or both in parallel?
2. **Foundry project availability**: Does the team have access to a Microsoft Foundry project? This determines whether Foundry's continuous evaluation and dashboard features are available immediately.
3. **Evaluation scope**: Should evaluation cover the full end-to-end trigger-to-output workflow, or should it initially focus on individual agent components?
4. **Ground truth availability**: For offline evaluation, are there existing datasets of business triggers with known-correct responses, or do these need to be created?
5. **Safety evaluation requirements**: Are content safety evaluations (violence, hate, etc.) relevant for this business agent use case, or should evaluation focus entirely on task quality and correctness?
