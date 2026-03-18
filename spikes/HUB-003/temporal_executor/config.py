"""
Temporal configuration for journey executor.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class TemporalConfig:
    """Configuration for Temporal connection."""
    host: str = "localhost"
    port: int = 7233
    namespace: str = "default"
    task_queue: str = "journey-executor"
    workflow_timeout: int = 3600  # 1 hour default
    activity_timeout: int = 300   # 5 minutes default
    retry_policy_max_attempts: int = 3
    
    @classmethod
    def from_env(cls) -> "TemporalConfig":
        """Create config from environment variables."""
        import os
        return cls(
            host=os.getenv("TEMPORAL_HOST", "localhost"),
            port=int(os.getenv("TEMPORAL_PORT", "7233")),
            namespace=os.getenv("TEMPORAL_NAMESPACE", "default"),
            task_queue=os.getenv("TEMPORAL_TASK_QUEUE", "journey-executor"),
            workflow_timeout=int(os.getenv("TEMPORAL_WORKFLOW_TIMEOUT", "3600")),
            activity_timeout=int(os.getenv("TEMPORAL_ACTIVITY_TIMEOUT", "300")),
        )