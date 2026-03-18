"""
Configuration for Temporal experiment
"""
from typing import Optional
import os


class Settings:
    """Application settings"""
    
    BACKEND_URL: Optional[str] = os.getenv("BACKEND_URL", "http://localhost:8000")
    ART_MCP_URL: str = os.getenv("ART_MCP_URL", "http://localhost:8123/mcp")
    GENWIZARD_MCP_URL: str = os.getenv("GENWIZARD_MCP_URL", "http://localhost:8124/mcp")
    SYNOPS_MCP_URL: str = os.getenv("SYNOPS_MCP_URL", "http://localhost:8125/mcp")
    
    # Kafka configuration
    KAFKA_BOOTSTRAP_SERVERS: str = os.getenv(
        "KAFKA_BOOTSTRAP_SERVERS",
        "localhost:9092"
    )
    SCHEMA_REGISTRY_URL: str = os.getenv(
        "SCHEMA_REGISTRY_URL",
        "http://localhost:8081"
    )
    KAFKA_ENABLED: bool = os.getenv("KAFKA_ENABLED", "true").lower() == "true"


settings = Settings()




