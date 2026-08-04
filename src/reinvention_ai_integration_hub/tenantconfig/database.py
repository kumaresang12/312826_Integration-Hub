"""
Tenant Configuration Module
Handles tenant configuration with PostgreSQL
"""

import os
import uuid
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
    UniqueConstraint,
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
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres123@localhost:5432/integration_hub_rak",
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
    llm_cache_config = Column(
        JSONB, nullable=True
    )  # Single JSON object for LLM cache settings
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
    # Agentic workflow settings
    agentic_mode_enabled = Column(
        Boolean, default=True, nullable=False
    )  # Enable agentic orchestration mode
    max_agentic_iterations = Column(
        Integer, default=10, nullable=False
    )  # Max iteration count for agentic loop
    tools_requiring_approval = Column(
        String, nullable=True
    )  # JSON array string of tools that require explicit approval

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
    namespace = Column(String(100), nullable=True)  # Optional logical namespace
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


class ContextBuilderConfigTable(Base):
    """
    Tenant-level Context Builder settings.

    Stores the top-level Context Builder configuration for a tenant (one row
    per tenant). The ordered list of retrieval sources is stored separately in
    :class:`ContextBuilderSourceTable` so individual sources can be toggled,
    reprioritised and queried without rewriting the whole config.
    """

    __tablename__ = "ih_context_builder_configs"

    tenant_id = Column(String, primary_key=True)
    enabled = Column(Boolean, default=True, nullable=False)  # Global kill-switch
    retrieval_strategy = Column(
        String, default="priority", nullable=False
    )  # priority | union | sequential_fallback
    max_context_chars = Column(Integer, default=30000, nullable=False)
    fallback_to_llm_only = Column(Boolean, default=True, nullable=False)
    retrieval_triggers = Column(JSONB, nullable=True)  # Per-phase on/off map
    project_context = Column(JSONB, nullable=True)  # Project-level context block
    chat_context = Column(JSONB, nullable=True)  # Chat-level context block
    ask_ai = Column(JSONB, nullable=True)  # Ask AI EM + LLM config blob
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class ContextBuilderSourceTable(Base):
    """
    A single Context Builder retrieval source (one row per source).

    Splitting sources into their own table lets each source be enabled,
    reordered (``priority``) and queried independently of the rest of the
    tenant's Context Builder config. The self-contained Enterprise Memory
    connection descriptor is kept as a JSONB blob.
    """

    __tablename__ = "ih_context_builder_sources"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False)  # Groups sources to a tenant
    name = Column(String, nullable=False)  # e.g. method1, arc, sap_delivery
    enabled = Column(Boolean, default=True, nullable=False)
    priority = Column(Integer, default=1, nullable=False)
    ask_mode = Column(Boolean, default=False, nullable=False)
    event_source = Column(String, nullable=True)  # e.g. SAP, ARC
    requires_synthesis = Column(Boolean, default=False, nullable=False)
    applicable_phases = Column(ARRAY(Text), nullable=True)  # Journey phases
    enterprise_memory = Column(JSONB, nullable=False)  # EM connection descriptor
    auth_config = Column(JSONB, nullable=True)  # Declarative auth descriptor
    request_config = Column(JSONB, nullable=True)  # Declarative request descriptor
    response_config = Column(JSONB, nullable=True)  # Declarative response mapping
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint("tenant_id", "name", name="uq_ctx_builder_source_tenant_name"),
    )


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
