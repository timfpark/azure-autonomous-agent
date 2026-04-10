"""Base exception hierarchy for the autonomous agent system."""


class AgentError(Exception):
    """Base exception for all autonomous-agent-specific errors."""


class WorkflowError(AgentError):
    """Error during workflow execution."""


class ConfigurationError(AgentError):
    """Error in application configuration."""
