"""Tests for the triage workflow deterministic executors and routing."""

from typing import Never

from agent_framework import WorkflowBuilder, WorkflowContext, executor

from autonomous_agent.workflows.triage import (
    AnalysisResult,
    ClassificationResult,
    ClassifyExecutor,
)


class TestClassificationResult:
    """Test the ClassificationResult Pydantic model."""

    def test_create_high_severity(self) -> None:
        result = ClassificationResult(route="high", confidence=1.0, original_message="server down")
        assert result.route == "high"
        assert result.confidence == 1.0
        assert result.original_message == "server down"

    def test_create_unknown(self) -> None:
        result = ClassificationResult(route="unknown", confidence=0.5, original_message="something happened")
        assert result.route == "unknown"


class TestAnalysisResult:
    """Test the AnalysisResult Pydantic model."""

    def test_create(self) -> None:
        result = AnalysisResult(summary="Test summary", suggested_action="Take action")
        assert result.summary == "Test summary"
        assert result.suggested_action == "Take action"

    def test_from_json(self) -> None:
        json_str = '{"summary": "Test", "suggested_action": "Act"}'
        result = AnalysisResult.model_validate_json(json_str)
        assert result.summary == "Test"


class TestClassifyExecutor:
    """Test the deterministic classifier executor."""

    async def test_high_severity_keywords(self) -> None:
        classify = ClassifyExecutor()
        for keyword in ["critical", "error", "down", "outage", "crash"]:
            message = f"The server has a {keyword}"
            result = await _run_classify(classify, message)
            assert result.route == "high", f"Expected 'high' for keyword '{keyword}'"
            assert result.confidence == 1.0

    async def test_low_severity_keywords(self) -> None:
        classify = ClassifyExecutor()
        for keyword in ["warning", "slow", "degraded", "latency"]:
            message = f"System showing {keyword}"
            result = await _run_classify(classify, message)
            assert result.route == "low", f"Expected 'low' for keyword '{keyword}'"
            assert result.confidence == 0.8

    async def test_unknown_classification(self) -> None:
        classify = ClassifyExecutor()
        result = await _run_classify(classify, "Something happened in the system")
        assert result.route == "unknown"
        assert result.confidence == 0.5

    async def test_case_insensitive(self) -> None:
        classify = ClassifyExecutor()
        result = await _run_classify(classify, "CRITICAL ERROR in production")
        assert result.route == "high"

    async def test_preserves_original_message(self) -> None:
        classify = ClassifyExecutor()
        original = "Server crashed at 3am"
        result = await _run_classify(classify, original)
        assert result.original_message == original


async def _run_classify(classify_executor: ClassifyExecutor, message: str) -> ClassificationResult:
    """Run the classify executor within a minimal workflow and capture its output.

    Uses the Agent Framework's WorkflowBuilder to run the executor
    within a minimal workflow, capturing the sent message.
    """
    captured: list[ClassificationResult] = []

    @executor(id="capture")
    async def capture(result: ClassificationResult, ctx: WorkflowContext[Never, ClassificationResult]) -> None:
        captured.append(result)
        await ctx.yield_output(result)

    workflow = WorkflowBuilder(start_executor=classify_executor).add_edge(classify_executor, capture).build()
    events = await workflow.run(message)
    outputs = events.get_outputs()
    assert len(outputs) == 1
    return outputs[0]
