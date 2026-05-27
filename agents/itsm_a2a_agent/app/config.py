"""Configuration settings for ITSM A2A Agent."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Agent Configuration
    agent_port: int = 8082
    agent_id: str = "itsm-a2a-001"
    agent_name: str = "ITSM A2A Agent"
    agent_version: str = "1.0.0"
    
    # ServiceNow Configuration
    servicenow_instance_url: str
    servicenow_username: str
    servicenow_password: str
    
    # LiteLLM Configuration
    llm_api_url: str = "http://localhost:4000"
    llm_api_key: str = ""
    llm_model: str = "bedrock-claude-sonnet-4-5"
    llm_temperature: float = 0.0
    llm_max_tokens: int = 4096
    llm_timeout: int = 300
    
    # Optional GitHub Configuration
    github_token: str = ""
    
    # Task Storage
    task_storage_path: str = "./data/tasks.json"
    
    # HITL Configuration
    hitl_summary_timeout: int = 300  # 5 minutes
    hitl_resolution_timeout: int = 300  # 5 minutes
    hitl_incident_not_found_timeout: int = 60  # 1 minute
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )


# Global settings instance
settings = Settings()
