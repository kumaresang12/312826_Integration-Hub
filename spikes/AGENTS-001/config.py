"""Configuration management for the Agent."""
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Configuration class for AWS Bedrock and agent settings."""
    
    # AWS Configuration
    AWS_ACCESS_KEY_ID: str = os.getenv("AWS_ACCESS_KEY_ID", "")
    AWS_SECRET_ACCESS_KEY: str = os.getenv("AWS_SECRET_ACCESS_KEY", "")
    AWS_REGION: str = os.getenv("AWS_REGION", "us-east-1")
    
    # Model Configuration
    MODEL_ID: str = os.getenv("MODEL_ID", "us.anthropic.claude-sonnet-4-5-20250929-v1:0")
    MAX_TOKENS: int = int(os.getenv("MAX_TOKENS", "16384"))
    TEMPERATURE: float = float(os.getenv("TEMPERATURE", "0.7"))
    
    # Agent Type Configuration
    # Supported: ui_developer, developer, tester, business_analyst, architect, scrum_master, ux_expert, coding_agent, deployment_agent
    AGENT_TYPE: str = os.getenv("AGENT_TYPE", "")
    AGENT_SKILLS_PATH: str = os.getenv("AGENT_SKILLS_PATH", "./skills/agents")
    
    # Output Format: md (default), html, both
    OUTPUT_FORMAT: str = os.getenv("OUTPUT_FORMAT", "md").lower().strip()
    
    # Build Configuration (Coding Agent)
    BUILD_MAX_TOKENS: int = int(os.getenv("BUILD_MAX_TOKENS", "65536"))
    BUILDS_BASE_DIR: str = os.getenv("BUILDS_BASE_DIR", "./builds")
    S3_BUCKET_NAME: str = os.getenv("S3_BUCKET_NAME", "")
    S3_BUILDS_PREFIX: str = os.getenv("S3_BUILDS_PREFIX", "builds")
    
    # GitLab Push Configuration (optional — set GITLAB_ENABLED=true to activate)
    GITLAB_ENABLED: bool = os.getenv("GITLAB_ENABLED", "false").lower() == "true"
    GITLAB_URL: str = os.getenv("GITLAB_URL", "https://gitlab.com")
    GITLAB_PAT: str = os.getenv("GITLAB_PAT", "")
    GITLAB_NAMESPACE: str = os.getenv("GITLAB_NAMESPACE", "")
    GITLAB_DEFAULT_BRANCH: str = os.getenv("GITLAB_DEFAULT_BRANCH", "main")

    # Deployment target: "lambda" (default, no Docker needed) or "ecs" (requires Docker + CodeBuild)
    DEPLOY_TARGET: str = os.getenv("DEPLOY_TARGET", "lambda").lower().strip()

    # Lambda Deployment Configuration (default deploy target)
    LAMBDA_FUNCTION_NAME: str = os.getenv("LAMBDA_FUNCTION_NAME", "")
    LAMBDA_ROLE_ARN: str = os.getenv("LAMBDA_ROLE_ARN", "")  # auto-created if blank
    LAMBDA_RUNTIME: str = os.getenv("LAMBDA_RUNTIME", "python3.11")
    LAMBDA_MEMORY: int = int(os.getenv("LAMBDA_MEMORY", "512"))
    LAMBDA_TIMEOUT: int = int(os.getenv("LAMBDA_TIMEOUT", "30"))

    # ECS Deployment Configuration (set DEPLOY_TARGET=ecs to use)
    ECS_CLUSTER_NAME: str = os.getenv("ECS_CLUSTER_NAME", "")
    ECS_SERVICE_NAME: str = os.getenv("ECS_SERVICE_NAME", "")
    ECR_REPO_URI: str = os.getenv("ECR_REPO_URI", "")
    ECS_TASK_FAMILY: str = os.getenv("ECS_TASK_FAMILY", "")
    ECS_SUBNETS: str = os.getenv("ECS_SUBNETS", "")
    ECS_SECURITY_GROUPS: str = os.getenv("ECS_SECURITY_GROUPS", "")
    ECS_EXECUTION_ROLE_ARN: str = os.getenv("ECS_EXECUTION_ROLE_ARN", "")
    ECS_TASK_ROLE_ARN: str = os.getenv("ECS_TASK_ROLE_ARN", "")
    
    # Timeout Configuration (seconds)
    # Code generation can take several minutes for large apps — default 600 s (10 min)
    BEDROCK_READ_TIMEOUT: int = int(os.getenv("BEDROCK_READ_TIMEOUT", "600"))
    BEDROCK_CONNECT_TIMEOUT: int = int(os.getenv("BEDROCK_CONNECT_TIMEOUT", "10"))
    UVICORN_TIMEOUT_KEEP_ALIVE: int = int(os.getenv("UVICORN_TIMEOUT_KEEP_ALIVE", "120"))
    
    @classmethod
    def validate(cls) -> bool:
        """Validate that required configuration is present."""
        if not cls.AWS_ACCESS_KEY_ID or not cls.AWS_SECRET_ACCESS_KEY:
            raise ValueError(
                "AWS credentials not found. Please set AWS_ACCESS_KEY_ID and "
                "AWS_SECRET_ACCESS_KEY in .env file"
            )
        return True
