"""
Tenant Configuration Module
Provides adapter-based access to tenant configuration from AWS RDS PostgreSQL
"""

from .adapter import DatabaseAdapter
from .aws_rds_postgres import AWSRDSPostgresAdapter
from .database import get_db_session, get_db

__all__ = [
    "DatabaseAdapter",
    "AWSRDSPostgresAdapter",
    "get_db_session",
    "get_db"
]
