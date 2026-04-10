"""Application configuration via environment variables."""

from pydantic import Field
from pydantic_settings import BaseSettings


class AzureOpenAISettings(BaseSettings):
    """Azure OpenAI service configuration."""

    model_config = {"env_prefix": "AZURE_OPENAI_"}

    endpoint: str | None = Field(default=None, description="Azure OpenAI endpoint URL")
    api_key: str | None = Field(default=None, description="Azure OpenAI API key")
    model: str = Field(default="gpt-4o", description="Model deployment name")


class AgentSettings(BaseSettings):
    """Root configuration for the autonomous agent system."""

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

    log_level: str = Field(default="INFO", description="Log level")
    azure_openai: AzureOpenAISettings = Field(default_factory=AzureOpenAISettings)
