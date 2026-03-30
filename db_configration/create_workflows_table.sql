-- Create workflows table for PlanningService persistence
CREATE TABLE IF NOT EXISTS workflows (
    id VARCHAR(64) PRIMARY KEY,
    tenant_id VARCHAR(100) NOT NULL,
    goal TEXT NOT NULL,
    state VARCHAR(50) NOT NULL,
    plan JSONB,
    pending_questions_xml TEXT,
    clarification_answers TEXT,
    tool_call_log JSONB DEFAULT '[]'::jsonb,
    retry_count INTEGER DEFAULT 0,
    clarification_round INTEGER DEFAULT 0,
    execution_payload JSONB,
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_workflows_tenant_id ON workflows(tenant_id);

COMMENT ON TABLE workflows IS 'Persisted workflows for the PlanningService';