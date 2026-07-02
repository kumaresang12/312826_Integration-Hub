# Multi-tenant AI agent orchestration and workflow execution — an 'Integration Hub / Journey Builder' that plans, matches, and durably executes agentic journeys across LLM providers, MCP tools, and enterprise SaaS connectors (Salesforce, ServiceNow, Zendesk), with ITSM remediation and enterprise-knowledge chat as primary use cases Documentation — Data model (narrative)

The top-20 most-referenced domain entities and how they relate. Different framing from the technical [`reference/data-model.md`](../reference/data-model.md) page — that one shows every entity and every field; this one is the narrative version designed for a non-technical reader: only the entities other entities depend on, only the relations between them.

```mermaid
erDiagram
  A2AAgentCard {
    str name
    str description
    Optionalstr agentId
  }
  A2AAgentSkill {
    str id
    str name
    Optionalstr description
  }
  A2ATask {
    str id
    str agentId
    TaskState state
  }
  JourneyStep {
    str id
    str name
    Optionalstr description
  }
  JourneyStep {
    str id
    str name
    Literaltaskhuman kind
  }
  NormalizedStep {
    str step_id
    str step_number
    str name
  }
  StepResult {
    str step_id
    ExecutionStatus status
    strNone output
  }
  TaskMessage {
    str role
    Any content
    datetime timestamp
  }
  ChatMessage {
    str role
    strlistdictstrAnyNone content
    strNone name
  }
  EnterpriseMemorySourceConfig {
    str base_url
    str tenant_id
    str classification_context
  }
  Plan {
    str name
    str description
    ListStep steps
  }
  Plan {
    str id
    str rationale
    listPlanPhase phases
  }
  PlanStep {
    str id
    strNone step_number
    str step_name
  }
  ProjectContextConfig {
    bool enabled
    EnterpriseMemorySourceConfig enterprise_memory
  }
  ProjectDocument {
    str ingestion_id
  }
  TaskArtifact {
    str id
    Optionalstr name
    str mimeType
  }
  ToolCall {
    str id
    str type
    dictstrAny function
  }
  ValidationResult {
    ValidationSeverity severity
    strMachinereadableegREGISTRY_MIS code
    strHumanreadableexplanation message
  }
  A2AAgentCapabilities {
    bool streaming
    bool pushNotifications
    bool stateTransitionHistory
  }
  A2AAgentProvider {
    str organization
    Optionalstr url
  }
  A2AAgentCard }o--|| A2AAgentProvider : "provider"
  A2AAgentCard }o--|| A2AAgentCapabilities : "capabilities"
  A2AAgentCard ||--o{ A2AAgentSkill : "skills"
  A2ATask ||--o{ TaskMessage : "messages"
  A2ATask ||--o{ TaskArtifact : "artifacts"
  ChatMessage ||--o{ ToolCall : "tool_calls"
  Plan ||--o{ ValidationResult : "validation_results"
  PlanStep ||--o{ ValidationResult : "validation_results"
  ProjectContextConfig }o--|| EnterpriseMemorySourceConfig : "enterprise_memory"
```

_Top-20 narrative slice. The full diagram across every entity ships on the [technical reference page](../reference/data-model.md)._

## Top entities (by reference count)

_20 of 139 entities shown — the rest live on the technical reference page._

| Entity | Fields | References | Source |
|---|---|---|---|
| `A2AAgentCard` | 18 | 4 | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:204` |
| `A2AAgentSkill` | 7 | 3 | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:99` |
| `A2ATask` | 10 | 3 | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:343` |
| `JourneyStep` | 5 | 3 | `spikes/HUB-002/mcp-server/schemas.py:15` |
| `JourneyStep` | 10 | 3 | `spikes/HUB-003/compiler/models.py:38` |
| `NormalizedStep` | 19 | 3 | `src/execution_service/executor/models.py:64` |
| `StepResult` | 10 | 3 | `src/execution_service/executor/models.py:213` |
| `TaskMessage` | 4 | 3 | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:335` |
| `ChatMessage` | 6 | 2 | `src/reinvention_ai_integration_hub/models/chat_completion.py:107` |
| `EnterpriseMemorySourceConfig` | 10 | 2 | `src/reinvention_ai_integration_hub/models/context_builder.py:65` |
| `Plan` | 5 | 2 | `spikes/HUB-001/backend/app/schemas/plan_schema.py:48` |
| `Plan` | 6 | 2 | `src/reinvention_ai_integration_hub/models/planning.py:97` |
| `PlanStep` | 11 | 2 | `src/reinvention_ai_integration_hub/models/planning.py:64` |
| `ProjectContextConfig` | 2 | 2 | `src/reinvention_ai_integration_hub/models/context_builder.py:229` |
| `ProjectDocument` | 1 | 2 | `src/reinvention_ai_integration_hub/models/context_builder.py:355` |
| `TaskArtifact` | 5 | 2 | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:326` |
| `ToolCall` | 3 | 2 | `src/reinvention_ai_integration_hub/models/chat_completion.py:75` |
| `ValidationResult` | 4 | 2 | `src/reinvention_ai_integration_hub/models/planning.py:55` |
| `A2AAgentCapabilities` | 5 | 1 | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:139` |
| `A2AAgentProvider` | 2 | 1 | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:88` |
