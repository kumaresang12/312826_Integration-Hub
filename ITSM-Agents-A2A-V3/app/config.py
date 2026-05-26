"""ITSM A2A Orchestrator Agent configuration."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    agent_port: int = 8082
    enterprise_memory_base_url: str = "http://localhost:8080"
    github_token: str = ""
    llm_api_url: str = "http://localhost:4000"
    llm_api_key: str = ""
    llm_model: str = "bedrock-claude-sonnet-4-5"

    # ServiceNow direct API (fallback when LiteLLM MCP is unavailable)
    servicenow_instance_url: str = "https://your-instance.service-now.com"
    servicenow_username: str = "admin"
    servicenow_password: str = ""

    # Concurrency
    uvicorn_workers: int = 2
    anyio_threads: int = 64

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


settings = Settings()
