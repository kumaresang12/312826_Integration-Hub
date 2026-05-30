"""
Tenant Configuration Module
Handles tenant configuration with PostgreSQL
"""

import os
from sqlalchemy import (
    create_engine,
    Column,
    String,
    Integer,
    Float,
    Boolean,
    DateTime,
    Text,
    ARRAY,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import logging
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

logger = logging.getLogger(__name__)

# Database URL from environment variable
# Note: os.getenv returns an empty string as-is, which breaks SQLAlchemy URL parsing.
_raw_database_url = (os.getenv("DATABASE_URL") or "").strip()
_mock_config_enabled = (os.getenv("MOCK_CONFIG") or "").strip().lower() == "true"

if _raw_database_url:
    DATABASE_URL = _raw_database_url
elif _mock_config_enabled:
    # Mock mode should not require an external DB just to import application modules.
    DATABASE_URL = "sqlite+pysqlite:///:memory:"
    logger.info(
        "DATABASE_URL not set; using in-memory sqlite because MOCK_CONFIG=true"
    )
else:
    DATABASE_URL = "postgresql://postgres:postgres123@localhost:5432/integration_hub_rak"
    logger.warning(
        "DATABASE_URL not set; falling back to default postgres URL. "
        "Set DATABASE_URL explicitly for production."
    )

# Create SQLAlchemy engine
engine = create_engine(DATABASE_URL, pool_pre_ping=True, echo=False)

# Create session maker
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for models
Base = declarative_base()


class TenantConfigTable(Base):
    """Tenant configuration table"""

    __tablename__ = "ih_tenant_configs"

    tenant_id = Column(String, primary_key=True)
    tenant_name = Column(String, nullable=False)
    litellm_proxy_url = Column(String, nullable=False)
    litellm_api_key = Column(String, nullable=True)
    mcp_server_urls = Column(String, nullable=False)  # Comma-separated URLs
    mcp_allowed_tools = Column(
        String, nullable=True
    )  # JSON array of allowed tool names (NULL = no restriction)
    enable_fallback_agent = Column(
        Boolean, default=True, nullable=False
    )  # Enable fallback agent
    fallback_agent_id = Column(
        String(100), nullable=True
    )  # Fallback agent ID when matching fails

    # Secondary agents configuration (A2A matching)
    enable_secondary_agents = Column(
        Boolean, default=True, nullable=False
    )  # Include secondary agents in matches
    max_secondary_agents = Column(
        Integer, default=3, nullable=False
    )  # Max secondary agents per step

    # Model selection (RIAI-2581)
    # NULL means fall back to LiteLLM proxy list; populated = use this allowlist
    allowed_models = Column(
        String, nullable=True
    )  # JSON array string of allowed model IDs


class AgentRegistryTable(Base):
    """
    Agent registry table for storing available agents and their configurations.
    Compatible with LiteLLM A2A Gateway protocol.
    """

    __tablename__ = "agent_registry"

    # Core Identity
    agent_id = Column(String(100), primary_key=True)
    tenant_id = Column(String(100), nullable=False)  # Tenant scoping for multi-tenancy
    agent_name = Column(String(255), nullable=False)
    display_name = Column(String(255), nullable=True)  # NEW: Display name for UI
    agent_type = Column(String(50), nullable=False)  # 'hyperscalar', 'framework', 'a2a'
    provider = Column(
        String(100), nullable=False
    )  # aws_bedrock, azure_ai_foundry, vertex_ai, langgraph, crewai
    url = Column(String(500), nullable=True)  # NEW: Agent URL
    protocol_version = Column(String(50), nullable=True)  # NEW: Protocol version

    # Agent Card (A2A Protocol)
    agent_card = Column(
        JSONB, nullable=True
    )  # A2A Agent Card with capabilities, skills, endpoints

    # Runtime Configuration
    runtime = Column(JSONB, nullable=True)  # Complete runtime configuration

    # Capabilities & Skills
    skills = Column(JSONB, nullable=True)  # Agent skills for A2A discovery
    supported_input_modes = Column(
        ARRAY(Text), nullable=True
    )  # ['text', 'image', 'audio', 'video', 'file']
    supported_output_modes = Column(
        ARRAY(Text), nullable=True
    )  # ['text', 'image', 'audio', 'file']

    # Metadata
    description = Column(Text, nullable=True)
    version = Column(String(50), default="1.0.0")
    tags = Column(ARRAY(Text), nullable=True)  # Tags for categorization
    dependencies = Column(
        ARRAY(Text), nullable=True, default=[]
    )  # agent_ids that must be assigned to a preceding step before this agent can be used
    agent_metadata = Column(
        JSONB, default={}
    )  # Additional metadata (renamed from 'metadata' to avoid SQLAlchemy conflict)
    marketplace_info = Column(
        JSONB, nullable=True, default={}
    )  # Marketplace metadata (optional)

    # Status & Lifecycle
    status = Column(String(50), default="active")  # NEW: Agent status
    is_active = Column(Boolean, default=True)
    enabled = Column(
        Boolean, default=True
    )  # Whether the agent is enabled for agent matching
    registered_at = Column(DateTime, nullable=True)  # NEW: Registration timestamp
    last_executed_at = Column(DateTime, nullable=True)  # NEW: Last execution timestamp
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


def get_db():
    """Get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_db_session():
    """Get database session"""
    return SessionLocal()


def init_db():
    """Initialize all database tables"""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created successfully")
    except Exception as e:
        logger.error(f"Error creating database tables: {str(e)}")
        raise
