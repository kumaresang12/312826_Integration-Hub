-- =========================================
-- Integration Hub Database Schema
-- =========================================
-- This file contains ONLY table definitions.
-- Sample data is loaded from config/ directory JSON files.
-- See: config/sample_tenant_configs.json and config/sample_agents.json
-- =========================================

-- Table: ih_tenant_configs
-- Stores tenant-specific configuration including LiteLLM proxy settings
CREATE TABLE IF NOT EXISTS ih_tenant_configs (
    tenant_id VARCHAR(100) PRIMARY KEY,           -- Unique ID like "ihtenant1"
    tenant_name VARCHAR(255) NOT NULL,            -- Display name
    litellm_proxy_url VARCHAR(500) NOT NULL,      -- LiteLLM proxy endpoint
    litellm_api_key VARCHAR(255) NOT NULL,        -- API key for auth
    llm_cache_config JSONB,                        -- Single JSON object for all LLM cache settings
    mcp_server_urls TEXT NOT NULL,                -- Comma-separated MCP URLs
    enable_fallback_agent BOOLEAN DEFAULT true,   -- Enable fallback agent for unmatched steps
    fallback_agent_id VARCHAR(100),
    
    -- Secondary agents configuration (A2A matching)
    enable_secondary_agents BOOLEAN DEFAULT true, -- Include secondary agent options in workflow matches
    max_secondary_agents INTEGER DEFAULT 3,       -- Maximum number of secondary agents to include per step
    
    -- Agentic workflow settings (RIAI-937)
    agentic_mode_enabled BOOLEAN DEFAULT true,    -- Enable agentic orchestration
    max_agentic_iterations INTEGER DEFAULT 10,    -- Max tool execution loop iterations
    tools_requiring_approval TEXT DEFAULT '["journey.run", "journey.delete", "email.send"]',  -- Tools requiring approval (JSON array)

    -- Model selection (RIAI-2581)
    -- Optional tenant-level model allowlist. When set, only these model IDs are
    -- served by GET /v1/models and accepted for generation. NULL = use LiteLLM proxy list.
    allowed_models TEXT DEFAULT NULL              -- JSON array of model ID strings, e.g. '["bedrock-claude-sonnet-4-5"]'
);

-- Create index for fast tenant lookup (improves query performance)
CREATE INDEX IF NOT EXISTS idx_tenant_configs_tenant_id 
    ON ih_tenant_configs(tenant_id);

COMMENT ON TABLE ih_tenant_configs IS 'Tenant configuration including LiteLLM proxy URLs and API keys';
COMMENT ON COLUMN ih_tenant_configs.tenant_id IS 'Unique identifier for the tenant';
COMMENT ON COLUMN ih_tenant_configs.litellm_proxy_url IS 'Base URL of the LiteLLM proxy server';
COMMENT ON COLUMN ih_tenant_configs.litellm_api_key IS 'API key for authenticating with LiteLLM proxy';
COMMENT ON COLUMN ih_tenant_configs.llm_cache_config IS 'Single JSON object containing tenant LLM cache settings';
COMMENT ON COLUMN ih_tenant_configs.mcp_server_urls IS 'JSON array of MCP server URLs (e.g., ["http://mcp1:8080", "http://mcp2:8080"])';
COMMENT ON COLUMN ih_tenant_configs.enable_fallback_agent IS 'Whether to enable automatic fallback to universal agent when matching fails';
COMMENT ON COLUMN ih_tenant_configs.fallback_agent_id IS 'Specific agent ID to use as fallback when enable_fallback_agent is true';
COMMENT ON COLUMN ih_tenant_configs.enable_secondary_agents IS 'Whether to include secondary agent options in workflow match results';
COMMENT ON COLUMN ih_tenant_configs.max_secondary_agents IS 'Maximum number of secondary agents to include per workflow step';
COMMENT ON COLUMN ih_tenant_configs.agentic_mode_enabled IS 'Whether to enable agentic orchestration with tool execution loop';
COMMENT ON COLUMN ih_tenant_configs.max_agentic_iterations IS 'Maximum number of iterations in the agentic tool execution loop';
COMMENT ON COLUMN ih_tenant_configs.tools_requiring_approval IS 'JSON array of tool names that require user approval before execution';

-- =========================================
-- Agent Registry Table
-- =========================================
-- Stores metadata about agents including their capabilities, connection details,
-- and skill mappings for the agent matching system.

-- Create the agent registry table
CREATE TABLE IF NOT EXISTS agent_registry (
    -- Core Identity
    agent_id VARCHAR(100) PRIMARY KEY,            -- Unique agent identifier (e.g., 'aws-bedrock-001')
    tenant_id VARCHAR(100) NOT NULL,              -- Tenant identifier (references ih_tenant_configs.tenant_id)
    agent_name VARCHAR(255) NOT NULL,             -- Agent name
    display_name VARCHAR(255),                    -- Display name for UI presentation
    agent_type VARCHAR(50) NOT NULL,              -- Type: 'hyperscalar', 'framework', or 'a2a'
    provider VARCHAR(100) NOT NULL,               -- Provider: 'aws_bedrock', 'azure_ai_foundry', 'vertex_ai', 'langgraph', 'crewai'
    url VARCHAR(500),                             -- Agent URL for direct access
    protocol_version VARCHAR(50),                 -- Protocol version (e.g., '1.0')
    
    -- Agent Card (A2A Protocol)
    -- Based on: https://github.com/google/A2A agent card specification
    agent_card JSONB,                             -- A2A Agent Card with name, description, skills, endpoints
    
    -- Runtime Configuration
    runtime JSONB,                                -- Complete runtime configuration including http_config, input_schema, output_schema
    
    -- Capabilities & Skills
    skills JSONB,                                 -- List of agent skills/capabilities for A2A discovery
    supported_input_modes TEXT[],                 -- Supported input modes: 'text', 'image', 'audio', 'video', 'file'
    supported_output_modes TEXT[],                -- Supported output modes: 'text', 'image', 'audio', 'file'
    
    -- Metadata
    description TEXT,                             -- Human-readable description of the agent
    version VARCHAR(50) DEFAULT '1.0.0',          -- Agent version
    tags TEXT[],                                  -- Tags for categorization and discovery
    dependencies TEXT[],                          -- agent_ids that must be assigned to a preceding step before this agent can be used
    agent_metadata JSONB DEFAULT '{}',            -- Additional metadata as JSON (renamed to avoid SQLAlchemy conflict)
    marketplace_info JSONB,                       -- Marketplace metadata (optional)
    
    -- Status & Lifecycle
    status VARCHAR(50) DEFAULT 'active',          -- Agent status: 'active', 'inactive', 'maintenance'
    is_active BOOLEAN DEFAULT true,
    enabled BOOLEAN DEFAULT true,                 -- Whether the agent is currently active
    registered_at TIMESTAMP,                      -- Timestamp when agent was registered
    last_executed_at TIMESTAMP,                   -- Timestamp of last execution
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create index for fast agent lookup
CREATE INDEX IF NOT EXISTS idx_agent_registry_agent_id 
    ON agent_registry(agent_id);

-- Create index for tenant-based agent lookup
CREATE INDEX IF NOT EXISTS idx_agent_registry_tenant_id 
    ON agent_registry(tenant_id);

-- Create index for filtering by provider
CREATE INDEX IF NOT EXISTS idx_agent_registry_provider 
    ON agent_registry(provider);

-- Create index for filtering by type
CREATE INDEX IF NOT EXISTS idx_agent_registry_type 
    ON agent_registry(agent_type);

-- Create GIN index for skills JSONB search
CREATE INDEX IF NOT EXISTS idx_agent_registry_skills 
    ON agent_registry USING GIN (skills);

-- Create GIN index for tags array search
CREATE INDEX IF NOT EXISTS idx_agent_registry_tags 
    ON agent_registry USING GIN (tags);

-- Comments for documentation
COMMENT ON TABLE agent_registry IS 'Registry of all available agents with their capabilities and connection details';
COMMENT ON COLUMN agent_registry.agent_id IS 'Unique identifier for the agent (e.g., single-agent-001)';
COMMENT ON COLUMN agent_registry.tenant_id IS 'Tenant identifier - agents are scoped to a tenant for multi-tenancy';
COMMENT ON COLUMN agent_registry.display_name IS 'Display name for UI presentation';
COMMENT ON COLUMN agent_registry.url IS 'Agent URL for direct access';
COMMENT ON COLUMN agent_registry.protocol_version IS 'Protocol version (e.g., 1.0)';
COMMENT ON COLUMN agent_registry.agent_card IS 'JSONB containing detailed agent information including capabilities, requirements, and metadata';
COMMENT ON COLUMN agent_registry.runtime IS 'Complete runtime configuration including http_config, input_schema, output_schema';
COMMENT ON COLUMN agent_registry.skills IS 'JSONB array of skill objects [{skill_id, skill_name, category, proficiency_level}]';
COMMENT ON COLUMN agent_registry.tags IS 'Array of tags for categorization (e.g., ["universal", "demo", "multimodal"])';
COMMENT ON COLUMN agent_registry.agent_metadata IS 'Additional metadata as JSON';
COMMENT ON COLUMN agent_registry.status IS 'Agent status: active, inactive, maintenance';
COMMENT ON COLUMN agent_registry.registered_at IS 'Timestamp when agent was registered';
COMMENT ON COLUMN agent_registry.last_executed_at IS 'Timestamp of last execution';
COMMENT ON COLUMN agent_registry.supported_input_modes IS 'Array of supported input modes (text, image, audio, video)';
COMMENT ON COLUMN agent_registry.supported_output_modes IS 'Array of supported output modes (text, image, audio, video)';

-- ============================================================================
-- Context Builder configuration (tenant-level settings)
-- One row per tenant. The ordered retrieval sources live in
-- ih_context_builder_sources so they can be toggled/reordered independently.
-- ============================================================================
CREATE TABLE IF NOT EXISTS ih_context_builder_configs (
    tenant_id VARCHAR PRIMARY KEY,                 -- Tenant this config belongs to
    enabled BOOLEAN NOT NULL DEFAULT true,         -- Global Context Builder kill-switch
    retrieval_strategy VARCHAR NOT NULL DEFAULT 'priority', -- priority | union | sequential_fallback
    max_context_chars INTEGER NOT NULL DEFAULT 30000,       -- Hard cap on injected context
    fallback_to_llm_only BOOLEAN NOT NULL DEFAULT true,     -- Proceed without context on failure
    retrieval_triggers JSONB,                      -- Per-phase on/off map
    project_context JSONB,                          -- Project-level context block
    chat_context JSONB,                             -- Chat-level context block
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- Context Builder retrieval sources (one row per source)
-- ============================================================================
CREATE TABLE IF NOT EXISTS ih_context_builder_sources (
    id VARCHAR PRIMARY KEY,                         -- Unique source row id (uuid)
    tenant_id VARCHAR NOT NULL,                     -- Tenant grouping
    name VARCHAR NOT NULL,                          -- Source name (method1, arc, sap_delivery)
    enabled BOOLEAN NOT NULL DEFAULT true,          -- Toggle this source alone
    priority INTEGER NOT NULL DEFAULT 1,            -- Lower = higher priority
    ask_mode BOOLEAN NOT NULL DEFAULT false,        -- Ask Mode only source
    event_source VARCHAR,                           -- SSE journey_source label (SAP, ARC)
    requires_synthesis BOOLEAN NOT NULL DEFAULT false, -- Append synthesizer instructions
    applicable_phases TEXT[],                       -- Journey phases this source applies to
    enterprise_memory JSONB NOT NULL,               -- EM connection descriptor
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_ctx_builder_source_tenant_name UNIQUE (tenant_id, name)
);

-- Index for tenant-based lookup + priority ordering
CREATE INDEX IF NOT EXISTS idx_ctx_builder_sources_tenant_id
    ON ih_context_builder_sources(tenant_id);

-- Comments for documentation
COMMENT ON TABLE ih_context_builder_configs IS 'Tenant-level Context Builder settings (one row per tenant)';
COMMENT ON TABLE ih_context_builder_sources IS 'Ordered Context Builder retrieval sources (one row per source)';
COMMENT ON COLUMN ih_context_builder_sources.enterprise_memory IS 'Self-contained Enterprise Memory connection descriptor (base_url, similarity_percentage, ${VAR} placeholders, etc.)';