"""
Database Adapter Factory
Creates appropriate database adapter based on configuration.

When MOCK_CONFIG=true, uses MockConfigAdapter (reads from local JSON files).
Otherwise, uses the DB adapter specified by DB_ADAPTER_TYPE.
"""

import os
import logging
from typing import Optional

from tenantconfig.adapter import DatabaseAdapter

logger = logging.getLogger(__name__)


def get_database_adapter(adapter_type: Optional[str] = None) -> DatabaseAdapter:
    """
    Factory function to get appropriate database adapter.

    If MOCK_CONFIG env var is 'true', returns MockConfigAdapter regardless of adapter_type.
    Otherwise creates the DB adapter based on DB_ADAPTER_TYPE env var.

    Args:
        adapter_type: Type of adapter ('aws_rds_postgres', 'mock', ...)
                     If None, reads from environment variables
    Returns:
        DatabaseAdapter instance
    Raises:
        ValueError: If adapter_type is not supported
    """
    # Check for mock mode first
    mock_config = os.getenv("MOCK_CONFIG", "false").lower().strip() == "true"

    if mock_config or adapter_type == "mock":
        from tenantconfig.mock_adapter import MockConfigAdapter

        logger.info("MOCK_CONFIG=true — Creating MockConfigAdapter (local JSON files)")
        return MockConfigAdapter()

    if adapter_type is None:
        adapter_type = os.getenv("DB_ADAPTER_TYPE", "aws_rds_postgres")
    adapter_type = adapter_type.lower()
    if adapter_type == "aws_rds_postgres":
        from tenantconfig.aws_rds_postgres import AWSRDSPostgresAdapter

        logger.info("Creating AWS RDS PostgreSQL adapter")
        return AWSRDSPostgresAdapter()
    else:
        raise ValueError(f"Unsupported adapter type: {adapter_type}")
