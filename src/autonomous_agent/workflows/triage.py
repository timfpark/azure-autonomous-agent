"""Triage workflow: classify events and route to deterministic handlers or LLM agent.

This workflow demonstrates the deterministic-first pattern from ADR-0002:
- Deterministic classification of input events
- Switch-case routing based on classification
- Deterministic handlers for well-defined cases (high/low severity)
- LLM agent for open-ended analysis (unknown severity)

The LLM agent path requires Azure OpenAI or OpenAI credentials.
Deterministic paths work without any credentials.
"""

from __future__ import annotations

import logging
from typing import Any, Never

from agent_framework import (
    Agent,
    AgentExecutor,
    AgentExecutorRequest,
    AgentExecutorResponse,
    Case,
    Default,
    Executor,
    Message,
    WorkflowBuilder,
    WorkflowContext,
    executor,
    handler,
)
from agent_framework.openai import OpenAIChatClient
from pydantic import BaseModel

logger = logging.getLogger(__name__)


# --- Pydantic models ---


class ClassificationResult(BaseModel):
    """Result of deterministic event classification."""

    route: str
    confidence: float
    original_message: str


class AnalysisResult(BaseModel):
    """Structured output from the LLM analyzer agent."""

    summary: str
    suggested_action: str


# --- Deterministic executors ---


class ClassifyExecutor(Executor):
    """Deterministic classifier — routes events by keyword matching."""

    def __init__(self) -> None:
        super().__init__(id="classify")

    @handler
    async def classify(self, message: str, ctx: WorkflowContext[ClassificationResult]) -> None:
        lower = message.lower()
        if any(keyword in lower for keyword in ["critical", "error", "down", "outage", "crash"]):
            result = ClassificationResult(route="high", confidence=1.0, original_message=message)
        elif any(keyword in lower for keyword in ["warning", "slow", "degraded", "latency"]):
            result = ClassificationResult(route="low", confidence=0.8, original_message=message)
        else:
            result = ClassificationResult(route="unknown", confidence=0.5, original_message=message)
        await ctx.send_message(result)


@executor(id="handle_alert")
async def handle_alert(
    classification: ClassificationResult,
    ctx: WorkflowContext[Never, str],
) -> None:
    """Handle high-severity events with immediate alert."""
    await ctx.yield_output(
        f"ALERT: High-severity event detected (confidence: {classification.confidence}). "
        f"Immediate action required.\n"
        f"Event: {classification.original_message}"
    )


@executor(id="handle_log")
async def handle_log(
    classification: ClassificationResult,
    ctx: WorkflowContext[Never, str],
) -> None:
    """Handle low-severity events with logging."""
    await ctx.yield_output(
        f"LOG: Low-severity event noted (confidence: {classification.confidence}). "
        f"Monitoring continues.\n"
        f"Event: {classification.original_message}"
    )


# --- Agent bridge executors ---


@executor(id="prepare_for_agent")
async def prepare_for_agent(
    classification: ClassificationResult,
    ctx: WorkflowContext[AgentExecutorRequest],
) -> None:
    """Convert classification result to AgentExecutorRequest for the LLM agent."""
    prompt = (
        f"Analyze the following event and suggest an appropriate action.\n\n"
        f"Event: {classification.original_message}\n"
        f"Classification: {classification.route}\n"
        f"Confidence: {classification.confidence}"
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
    """Parse LLM agent output and yield final workflow result."""
    parsed = AnalysisResult.model_validate_json(response.agent_response.text)
    await ctx.yield_output(f"Analysis: {parsed.summary}\nSuggested action: {parsed.suggested_action}")


# --- LLM agent factory ---


def create_analyzer_agent() -> AgentExecutor:
    """Create the LLM-driven analyzer agent.

    Uses OpenAIChatClient which auto-resolves credentials from environment variables:
    - AZURE_OPENAI_ENDPOINT + AZURE_OPENAI_API_KEY (Azure OpenAI)
    - OPENAI_API_KEY (OpenAI direct)

    Raises ConfigurationError if no LLM credentials are available.
    """
    from autonomous_agent.common.exceptions import ConfigurationError

    try:
        client = OpenAIChatClient()
    except Exception as exc:
        raise ConfigurationError(
            "LLM credentials required for the analyzer agent. "
            "Set AZURE_OPENAI_ENDPOINT + AZURE_OPENAI_API_KEY or OPENAI_API_KEY."
        ) from exc
    agent = Agent(
        client=client,
        instructions=(
            "You are an operations analyst. Analyze the event described and suggest an appropriate action. "
            "Always respond with JSON containing 'summary' (string) and 'suggested_action' (string)."
        ),
        name="analyzer",
        default_options={"response_format": AnalysisResult},
    )
    return AgentExecutor(agent)


# --- Switch-case routing helpers ---


def _route_matches(expected: str):
    """Return a predicate that matches ClassificationResult.route."""

    def condition(message: Any) -> bool:
        return isinstance(message, ClassificationResult) and message.route == expected

    return condition


# --- Workflow assembly ---


def create_triage_workflow():
    """Build the triage workflow graph.

    The LLM agent is lazily constructed: OpenAIChatClient() is only called
    when create_analyzer_agent() is invoked. If credentials are not configured,
    the workflow still builds and deterministic paths (high/low severity) work.
    The unknown-severity path will raise ConfigurationError at runtime.

    Workflow graph:
        ClassifyExecutor
            ├─ route="high"    → handle_alert (deterministic)
            ├─ route="unknown" → prepare_for_agent → AnalyzerAgent → finalize_response
            └─ default         → handle_log (deterministic)
    """
    classify = ClassifyExecutor()

    # Lazy agent construction: only fails when the unknown route is triggered
    # This allows deterministic paths to work without LLM credentials
    try:
        analyzer = create_analyzer_agent()
    except Exception:
        # If agent creation fails, create a fallback executor for the unknown path
        @executor(id="agent_unavailable")
        async def agent_unavailable(
            classification: ClassificationResult,
            ctx: WorkflowContext[Never, str],
        ) -> None:
            await ctx.yield_output(
                f"NOTICE: LLM agent unavailable (no credentials configured). "
                f"Event requires manual review.\n"
                f"Event: {classification.original_message}"
            )

        return (
            WorkflowBuilder(start_executor=classify)
            .add_switch_case_edge_group(
                classify,
                [
                    Case(condition=_route_matches("high"), target=handle_alert),
                    Case(condition=_route_matches("unknown"), target=agent_unavailable),
                    Default(target=handle_log),
                ],
            )
            .build()
        )

    return (
        WorkflowBuilder(start_executor=classify)
        .add_switch_case_edge_group(
            classify,
            [
                Case(condition=_route_matches("high"), target=handle_alert),
                Case(condition=_route_matches("unknown"), target=prepare_for_agent),
                Default(target=handle_log),
            ],
        )
        .add_edge(prepare_for_agent, analyzer)
        .add_edge(analyzer, finalize_response)
        .build()
    )
