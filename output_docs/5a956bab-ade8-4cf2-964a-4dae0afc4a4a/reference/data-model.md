# Multi-tenant AI agent orchestration and workflow execution — an 'Integration Hub / Journey Builder' that plans, matches, and durably executes agentic journeys across LLM providers, MCP tools, and enterprise SaaS connectors (Salesforce, ServiceNow, Zendesk), with ITSM remediation and enterprise-knowledge chat as primary use cases Documentation — Data Model

139 entities (3 persisted, 132 transient, 4 unknown) across 23 module(s); 105 typed relations across all entities.

Each row links to a per-entity page with a focused ER diagram, a fields table, inbound/outbound relations, and the API routes that reference the entity in their request or response schemas.

## Global ER diagram

Entities with typed fields. Edges derived from ORM relations (SQLAlchemy `relationship`, Django `ForeignKey/OneToOne/ManyToMany`, TypeORM `@ManyToOne/@OneToMany/...`) plus type-annotation inference; fallback to `*_id` naming convention for plain columns.

```mermaid
erDiagram
  A2AAgentCard {
    string name
    string description
    string agentId
    string version
    string supportedInterfaces
    string url
    string provider
    string capabilities
    string skills
    string securitySchemes
    string security
    string defaultInputModes
    string defaultOutputModes
    string iconUrl
    string documentationUrl
    string signatures
  }
  A2AAgentSkill {
    string id
    string name
    string description
    string tags
    string examples
    string inputModes
    string outputModes
  }
  A2ATask {
    string id
    string agentId
    string state
    string stateHistory
    string messages
    string artifacts
    string metadata
    date createdAt
    date updatedAt
    string completedAt
  }
  AgentDiscoveryResult {
    string agents
    int total
    string query
  }
  AgentMatch {
    string agent_card
    string match_score
    string matched_skills
    string justification
    string score_breakdown
  }
  AgenticMetadata {
    string state
    string conversation_id
    int turn_count
    string message
    string pending_tool_calls
    string selected_tool_call_id
    string execution_payload
    string tool_activity
    string workflow_id
  }
  ChatCompletionChoice {
    int index
    string message
    string finish_reason
  }
  ChatCompletionRequest {
    string model
    string messages
    string temperature
    string top_p
    string n
    string stream
    string stop
    string max_tokens
    string presence_penalty
    string frequency_penalty
    string user
    string documents
    string chat_id
    string conversation_id
    string tool_choice
    boolean agentic_mode
  }
  ChatCompletionResponse {
    string id
    string object
    int created
    string model
    string choices
    string usage
    string agentic_metadata
  }
  ChatMessage {
    string role
    string content
    string name
    string tool_calls
    string tool_call_id
    string provider_specific_fields
  }
  CompiledJourney {
    string id
    string name
    string version
    string type
    string description
    string entry_step_id
    string steps_by_id
    string edges
    string metadata
  }
  ContextBuilderConfig {
    boolean enabled
    string retrieval_strategy
    int max_context_chars
    boolean fallback_to_llm_only
    string retrieval_triggers
    string context_sources
    string project_context
    string chat_context
  }
  ContextSourceConfig {
    string name
    boolean enabled
    boolean ask_mode
    int priority
    string applicable_phases
    boolean requires_synthesis
    string skill
    string event_source
    string enterprise_memory
  }
  ConversationSummary {
    string summary
    string recent_messages
    string current_prompt
  }
  DelegatedTask {
    string task_id
    string agent_id
    string agent_card
    string requirements
    string state
    string state_history
    string messages
    string artifacts
    string error
    date created_at
    date updated_at
    string completed_at
  }
  EnterpriseMemorySourceConfig {
    string base_url
    string tenant_id
    string classification_context
    string language
    string auth_audience
    int similarity_percentage
    int chunk_limit
    int timeout
    boolean method_one_retrieval
    boolean arc_retrieval
  }
  EventContext {
    string schema_version
    string tenant_id
    string region
    string trace_id
    string user_id
    string run_id
    string step_id
    string actor_type
    string workflow_id
    string connector_id
    string tool_id
    string artifact_id
    string memory_id
    string asset_id
    string document_id
    string status
  }
  JourneyStep {
    string id
    string name
    string description
    string action
    string config
  }
  JourneyStep {
    string id
    string name
    string kind
    string tool
    string params
    string next
    string on_error
    string conditions
    string loop
    string human
  }
  KafkaEvent {
    string event_id
    string event_type
    string event_category
    string sub_topic
    date event_time
    string schema_version
    string tenant_id
    string region
    string trace_id
    string run_id
    string user_id
    string actor_type
    string step_id
    string workflow_id
    string connector_id
    string tool_id
  }
  MCPProviderFields {
    string mcp_list_tools
    string mcp_tool_calls
    string mcp_call_results
  }
  MCPToolCallResult {
    string tool_call_id
    string result
    string name
  }
  NormalizedStep {
    string step_id
    string step_number
    string name
    string description
    string matched_agent_id
    string matched_agent_name
    string matched_agent_provider
    string justification
    string phase
    string phase_description
    string sub_phase
    string sub_phase_description
    string depends_on
    boolean is_parallelizable
    string tool_metadata
    string agent_metadata
  }
  Plan {
    string name
    string description
    string steps
    string metadata
    string journey_id
  }
  Plan {
    string id
    string rationale
    string phases
    string validation_results
    boolean has_hard_errors
    date created_at
  }
  PlanPhase {
    string phase_name
    string phase_description
    string sub_phases
    string steps
  }
  PlanStep {
    string id
    string step_number
    string step_name
    string step_description
    string tool_id
    string connector_id
    string depends_on
    string inputs
    string outputs
    boolean is_parallelizable
    string validation_results
  }
  ProjectContextConfig {
    boolean enabled
    string enterprise_memory
  }
  ProjectDocument {
    string ingestion_id
  }
  SkillMatchResult {
    string agent
    string matchedSkills
    string matchScore
  }
  Step {
    string id
    string name
    string description
    string action
    string config
  }
  StepAgentMatch {
    string step
    string agent
    string agent_match
    string ranked_agents
    string skills
    string justification
  }
  StepContext {
    string step
    string agent
    string tenant_id
    string execution_id
    string previous_results
    string caller_token
    string metadata
  }
  StepEvent {
    string type
    string step
    string result
    date timestamp
    string message
    string execution_summary
    string total_steps
    string workflow_id
    string hitl_context
  }
  StepResult {
    string step_id
    string status
    string output
    string error
    string output_data
    int duration_ms
    string agent_used
    string metadata
    string started_at
    string completed_at
  }
  TaskArtifact {
    string id
    string name
    string mimeType
    string data
    string metadata
  }
  TaskMessage {
    string role
    string content
    date timestamp
    string metadata
  }
  TenantConfig {
    string tenant_id
    string tenant_name
    string litellm_proxy_url
    string litellm_api_key
    string semantic_cache_embedding_model
    string llm_cache_config
    string LOG_LEVEL
    string LLM_CACHE_ENABLED
    string LLM_SEMANTIC_CACHE_ENABLED
    string LLM_SEMANTIC_CACHE_INDEX
    string LLM_SEMANTIC_CACHE_DISTANCE_THRESHOLD
    string LLM_SEMANTIC_CACHE_MIN_TEXT_LEN
    string LLM_SEMANTIC_DEBUG_TOP_K
    string LLM_SEMANTIC_EMBEDDING_TIMEOUT_SECONDS
    string LLM_CACHE_TTL_SECONDS
    string REDIS_URL
  }
  ToolCall {
    string id
    string type
    string function
  }
  ToolOption {
    string tool_call_id
    string tool_name
    string description
    string arguments
    string confidence
    boolean requires_approval
  }
  EventContext }o--|| Step : step_id
  KafkaEvent }o--|| Step : step_id
  Plan ||--o{ Step : steps
  CompiledJourney }o--|| JourneyStep : steps_by_id
  NormalizedStep }o--|| Step : step_id
  StepResult }o--|| Step : step_id
  StepEvent }o--|| NormalizedStep : step
  StepEvent }o--|| StepResult : result
  StepContext }o--|| NormalizedStep : step
  StepContext ||--o{ StepResult : previous_results
  AgentMatch }o--|| A2AAgentCard : agent_card
  AgentMatch ||--o{ A2AAgentSkill : matched_skills
  DelegatedTask }o--|| A2AAgentCard : agent_card
  DelegatedTask ||--o{ TaskMessage : messages
  DelegatedTask ||--o{ TaskArtifact : artifacts
  SkillMatchResult }o--|| A2AAgentCard : agent
  SkillMatchResult ||--o{ A2AAgentSkill : matchedSkills
  A2AAgentCard ||--o{ A2AAgentSkill : skills
  A2ATask ||--o{ TaskMessage : messages
  A2ATask ||--o{ TaskArtifact : artifacts
  AgentDiscoveryResult ||--o{ A2AAgentCard : agents
  ToolOption }o--|| ToolCall : tool_call_id
  AgenticMetadata ||--o{ ToolOption : pending_tool_calls
  MCPToolCallResult }o--|| ToolCall : tool_call_id
  MCPProviderFields ||--o{ ToolCall : mcp_tool_calls
  MCPProviderFields ||--o{ MCPToolCallResult : mcp_call_results
  ChatMessage ||--o{ ToolCall : tool_calls
  ChatMessage }o--|| ToolCall : tool_call_id
  ChatMessage }o--|| MCPProviderFields : provider_specific_fields
  ChatCompletionRequest ||--o{ ChatMessage : messages
  ChatCompletionRequest }o--|| ConversationSummary : conversation_summary
  ChatCompletionChoice }o--|| ChatMessage : message
  ChatCompletionResponse ||--o{ ChatCompletionChoice : choices
  ChatCompletionResponse }o--|| AgenticMetadata : agentic_metadata
  ContextSourceConfig }o--|| EnterpriseMemorySourceConfig : enterprise_memory
  ProjectContextConfig }o--|| EnterpriseMemorySourceConfig : enterprise_memory
  ContextBuilderConfig ||--o{ ContextSourceConfig : context_sources
  ContextBuilderConfig }o--|| ProjectContextConfig : project_context
  ContextBuilderConfig }o--|| ProjectContextConfig : chat_context
  PlanPhase ||--o{ PlanStep : steps
  Plan ||--o{ PlanPhase : phases
```

## event-library/src/event_library

| Entity | Persisted | Fields (first few) | Relations | Source |
|---|---|---|---|---|
| [EventContext](../data-model/eventcontext.md) | 🧱 no | `schema_version`, `tenant_id`, `region`, `trace_id`, `user_id`, `run_id`, … (14 more) | 0 | `event-library/src/event_library/event_service.py:24` |
| [KafkaEvent](../data-model/kafkaevent.md) | 🧱 no | `event_id`, `event_type`, `event_category`, `sub_topic`, `event_time`, `schema_version`, … (19 more) | 2 | `event-library/src/event_library/event_service.py:58` |
| [Settings](../data-model/settings.md) | ? | `KAFKA_BOOTSTRAP_SERVERS`, `KAFKA_TOPIC_PREFIX` | 0 | `event-library/src/event_library/config.py:4` |

## spikes/HUB-001/backend/app/core

| Entity | Persisted | Fields (first few) | Relations | Source |
|---|---|---|---|---|
| [Settings](../data-model/settings__spikes_hub_001_backend_app_core_config.md) | ? | `BACKEND_URL`, `ART_MCP_URL`, `GENWIZARD_MCP_URL`, `SYNOPS_MCP_URL`, `KAFKA_BOOTSTRAP_SERVERS`, `SCHEMA_REGISTRY_URL`, … (1 more) | 0 | `spikes/HUB-001/backend/app/core/config.py:8` |

## spikes/HUB-001/backend/app/schemas

| Entity | Persisted | Fields (first few) | Relations | Source |
|---|---|---|---|---|
| [BaseEvent](../data-model/baseevent.md) | 🧱 no | `event_type`, `timestamp`, `correlation_ids`, `payload` | 2 | `spikes/HUB-001/backend/app/schemas/events.py:38` |
| [CorrelationIds](../data-model/correlationids.md) | 🧱 no | `tenant_id`, `journey_id`, `workflow_run_id`, `trace_id` | 0 | `spikes/HUB-001/backend/app/schemas/events.py:10` |
| [Plan](../data-model/plan.md) | 🧱 no | `name`, `description`, `steps`, `metadata`, `journey_id` | 2 | `spikes/HUB-001/backend/app/schemas/plan_schema.py:48` |
| [PlanMetadata](../data-model/planmetadata.md) | 🧱 no | `version`, `author`, `created`, `schema_version` | 0 | `spikes/HUB-001/backend/app/schemas/plan_schema.py:30` |
| [Step](../data-model/step.md) | 🧱 no | `id`, `name`, `description`, `action`, `config` | 0 | `spikes/HUB-001/backend/app/schemas/plan_schema.py:8` |

## spikes/HUB-002/mcp-server

| Entity | Persisted | Fields (first few) | Relations | Source |
|---|---|---|---|---|
| [CompileResponse](../data-model/compileresponse.md) | 🧱 no | `journeyId`, `status`, `message`, `stepCount` | 0 | `spikes/HUB-002/mcp-server/schemas.py:47` |
| [JourneyDefinition](../data-model/journeydefinition.md) | 🧱 no | `name`, `description`, `steps`, `metadata` | 1 | `spikes/HUB-002/mcp-server/schemas.py:24` |
| [JourneyStep](../data-model/journeystep.md) | 🧱 no | `id`, `name`, `description`, `action`, `config` | 0 | `spikes/HUB-002/mcp-server/schemas.py:15` |
| [ProgressNotification](../data-model/progressnotification.md) | 🧱 no | `runId`, `progress`, `currentStep`, `currentStepName`, `message`, `timestamp` | 0 | `spikes/HUB-002/mcp-server/schemas.py:98` |
| [RunResponse](../data-model/runresponse.md) | 🧱 no | `runId`, `journeyId`, `status`, `message`, `sessionId` | 1 | `spikes/HUB-002/mcp-server/schemas.py:70` |
| [StatusResponse](../data-model/statusresponse.md) | 🧱 no | `runId`, `journeyId`, `status`, `progress`, `currentStep`, `currentStepName`, … (5 more) | 1 | `spikes/HUB-002/mcp-server/schemas.py:79` |

## spikes/HUB-002/rest-api

| Entity | Persisted | Fields (first few) | Relations | Source |
|---|---|---|---|---|
| [RunJourneyRequest](../data-model/runjourneyrequest.md) | 🧱 no | `journeyId`, `sessionId` | 0 | `spikes/HUB-002/rest-api/server.py:32` |

## spikes/HUB-003/compiler

| Entity | Persisted | Fields (first few) | Relations | Source |
|---|---|---|---|---|
| [CompiledJourney](../data-model/compiledjourney.md) | 🧱 no | `id`, `name`, `version`, `type`, `description`, `entry_step_id`, … (3 more) | 2 | `spikes/HUB-003/compiler/models.py:83` |
| [Edge](../data-model/edge.md) | 🧱 no | `source`, `target`, `condition`, `label` | 0 | `spikes/HUB-003/compiler/models.py:75` |
| [JourneyManifest](../data-model/journeymanifest.md) | 🧱 no | `id`, `name`, `version`, `description`, `type`, `inputs`, … (4 more) | 1 | `spikes/HUB-003/compiler/models.py:52` |
| [JourneyStep](../data-model/journeystep__spikes_hub_003_compiler_models.md) | 🧱 no | `id`, `name`, `kind`, `tool`, `params`, `next`, … (4 more) | 3 | `spikes/HUB-003/compiler/models.py:38` |
| [StepConditions](../data-model/stepconditions.md) | 🧱 no | `on_success`, `on_failure`, `switch` | 0 | `spikes/HUB-003/compiler/models.py:14` |
| [StepHuman](../data-model/stephuman.md) | 🧱 no | `role`, `approvalType`, `timeout`, `fallback`, `formSchema` | 0 | `spikes/HUB-003/compiler/models.py:29` |
| [StepLoop](../data-model/steploop.md) | 🧱 no | `mode`, `condition`, `collection`, `maxIterations` | 0 | `spikes/HUB-003/compiler/models.py:21` |

## spikes/HUB-003/temporal_executor

| Entity | Persisted | Fields (first few) | Relations | Source |
|---|---|---|---|---|
| [TemporalConfig](../data-model/temporalconfig.md) | 🧱 no | `host`, `port`, `namespace`, `task_queue`, `workflow_timeout`, `activity_timeout`, … (1 more) | 0 | `spikes/HUB-003/temporal_executor/config.py:9` |

## spikes/HUB-004

| Entity | Persisted | Fields (first few) | Relations | Source |
|---|---|---|---|---|
| [KafkaConfig](../data-model/kafkaconfig.md) | ? | `KAFKA_BOOTSTRAP_SERVERS`, `SCHEMA_REGISTRY_URL`, `MANIFEST_EVENTS_TOPIC`, `CONSUMER_GROUP_ID`, `KAFKA_ENABLED` | 0 | `spikes/HUB-004/config.py:8` |

## spikes/SHARED-001/api

| Entity | Persisted | Fields (first few) | Relations | Source |
|---|---|---|---|---|
| [TenantDataRequest](../data-model/tenantdatarequest.md) | 🧱 no | `tenant_id`, `region` | 0 | `spikes/SHARED-001/api/main.py:22` |
| [TenantDataResponse](../data-model/tenantdataresponse.md) | 🧱 no | `success`, `tenant_id`, `region`, `data`, `error` | 0 | `spikes/SHARED-001/api/main.py:28` |

## spikes/SHARED-002/services/hub

| Entity | Persisted | Fields (first few) | Relations | Source |
|---|---|---|---|---|
| [JourneyRequest](../data-model/journeyrequest.md) | 🧱 no | `tenant_id`, `action`, `payload` | 0 | `spikes/SHARED-002/services/hub/main.py:14` |

## spikes/SHARED-002/services/memory

| Entity | Persisted | Fields (first few) | Relations | Source |
|---|---|---|---|---|
| [StoreRequest](../data-model/storerequest.md) | 🧱 no | `tenant_id`, `action`, `payload` | 0 | `spikes/SHARED-002/services/memory/main.py:14` |

## src/execution_service/executor

| Entity | Persisted | Fields (first few) | Relations | Source |
|---|---|---|---|---|
| [ExecutionResult](../data-model/executionresult.md) | 🧱 no | `status`, `steps`, `total_duration_ms`, `steps_completed`, `steps_failed`, `steps_skipped`, … (4 more) | 2 | `src/execution_service/executor/models.py:399` |
| [HITLDecision](../data-model/hitldecision.md) | 🧱 no | `step_id`, `decision`, `approved_by`, `comment`, `timestamp` | 0 | `src/execution_service/executor/models.py:314` |
| [HITLStepConfig](../data-model/hitlstepconfig.md) | 🧱 no | `requires_approval`, `approval_mode`, `approval_timeout_hours`, `prompt` | 0 | `src/execution_service/executor/models.py:295` |
| [HITLToolResponse](../data-model/hitltoolresponse.md) | 🧱 no | `execution_id`, `step_id`, `tool_name`, `tool_index`, `scenario`, `selected_value`, … (8 more) | 0 | `src/execution_service/executor/models.py:330` |
| [NormalizedPlan](../data-model/normalizedplan.md) | 🧱 no | `steps`, `metadata` | 1 | `src/execution_service/executor/models.py:129` |
| [NormalizedStep](../data-model/normalizedstep.md) | 🧱 no | `step_id`, `step_number`, `name`, `description`, `matched_agent_id`, `matched_agent_name`, … (13 more) | 0 | `src/execution_service/executor/models.py:64` |
| [ResolvedAgent](../data-model/resolvedagent.md) | 🧱 no | `agent_id`, `agent_name`, `agent_type`, `provider`, `url`, `agent_card`, … (11 more) | 0 | `src/execution_service/executor/models.py:150` |
| [StepContext](../data-model/stepcontext.md) | 🧱 no | `step`, `agent`, `tenant_id`, `execution_id`, `previous_results`, `caller_token`, … (1 more) | 3 | `src/execution_service/executor/models.py:426` |
| [StepEvent](../data-model/stepevent.md) | 🧱 no | `type`, `step`, `result`, `timestamp`, `message`, `execution_summary`, … (3 more) | 3 | `src/execution_service/executor/models.py:237` |
| [StepResult](../data-model/stepresult.md) | 🧱 no | `step_id`, `status`, `output`, `error`, `output_data`, `duration_ms`, … (4 more) | 1 | `src/execution_service/executor/models.py:213` |

## src/execution_service/models

| Entity | Persisted | Fields (first few) | Relations | Source |
|---|---|---|---|---|
| [CancelJourneyResponse](../data-model/canceljourneyresponse.md) | 🧱 no | `status`, `journey_id`, `action` | 0 | `src/execution_service/models/responses.py:64` |
| [CreateJourneyRequest](../data-model/createjourneyrequest.md) | 🧱 no | `phases`, `metadata` | 0 | `src/execution_service/models/requests.py:10` |
| [CreateJourneyResponse](../data-model/createjourneyresponse.md) | 🧱 no | `journey_id`, `status`, `created_at` | 0 | `src/execution_service/models/responses.py:11` |
| [ExecuteJourneyRequest](../data-model/executejourneyrequest.md) | 🧱 no | `phase_ids`, `step_ids`, `presigned_urls`, `conversation_summary` | 0 | `src/execution_service/models/requests.py:47` |
| [JourneyPayloadResponse](../data-model/journeypayloadresponse.md) | 🧱 no | `journey_id`, `payload`, `created_at`, `updated_at` | 0 | `src/execution_service/models/responses.py:41` |
| [JourneyStateResponse](../data-model/journeystateresponse.md) | 🧱 no | `journey_id`, `status`, `current_step`, `steps_completed`, `steps_failed`, `steps_skipped`, … (4 more) | 0 | `src/execution_service/models/responses.py:26` |
| [SendInputResponse](../data-model/sendinputresponse.md) | 🧱 no | `status`, `journey_id`, `signal`, `step_id` | 0 | `src/execution_service/models/responses.py:72` |
| [SendJourneyInputRequest](../data-model/sendjourneyinputrequest.md) | 🧱 no | `signal`, `step_id`, `comment`, `payload` | 0 | `src/execution_service/models/requests.py:75` |
| [StepResultResponse](../data-model/stepresultresponse.md) | 🧱 no | `step_id`, `status`, `output`, `error`, `duration_ms`, `agent_used`, … (3 more) | 0 | `src/execution_service/models/responses.py:50` |
| [UpdateJourneyRequest](../data-model/updatejourneyrequest.md) | 🧱 no | `phases`, `metadata` | 0 | `src/execution_service/models/requests.py:30` |
| [UpdateJourneyResponse](../data-model/updatejourneyresponse.md) | 🧱 no | `journey_id`, `status` | 0 | `src/execution_service/models/responses.py:19` |
| [UpdateStepOutputRequest](../data-model/updatestepoutputrequest.md) | 🧱 no | `output` | 0 | `src/execution_service/models/requests.py:93` |

## src/reinvention_ai_integration_hub/agent_matching

| Entity | Persisted | Fields (first few) | Relations | Source |
|---|---|---|---|---|
| [HybridAgentMatcherResult](../data-model/hybridagentmatcherresult.md) | 🧱 no | `matches`, `raw_llm_response`, `inferred_skills_map` | 1 | `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py:125` |
| [RankedAgent](../data-model/rankedagent.md) | 🧱 no | `agent`, `agent_match`, `score` | 0 | `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py:98` |
| [StepAgentMatch](../data-model/stepagentmatch.md) | 🧱 no | `step`, `agent`, `agent_match`, `ranked_agents`, `skills`, `justification` | 2 | `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py:107` |
| [WorkflowStep](../data-model/workflowstep.md) | 🧱 no | `phase`, `phase_description`, `sub_phase`, `sub_phase_description`, `step_number`, `name`, … (4 more) | 0 | `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py:31` |

## src/reinvention_ai_integration_hub/agent_matching/a2a

| Entity | Persisted | Fields (first few) | Relations | Source |
|---|---|---|---|---|
| [AgentMatch](../data-model/agentmatch.md) | 🧱 no | `agent_card`, `match_score`, `matched_skills`, `justification`, `score_breakdown` | 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:120` |
| [DelegatedTask](../data-model/delegatedtask.md) | 🧱 no | `task_id`, `agent_id`, `agent_card`, `requirements`, `state`, `state_history`, … (6 more) | 5 | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:136` |
| [SkillMatchRequest](../data-model/skillmatchrequest.md) | 🧱 no | `skills`, `inputModes`, `outputModes`, `requireAll` | 0 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:435` |
| [SkillMatchResult](../data-model/skillmatchresult.md) | 🧱 no | `agent`, `matchedSkills`, `matchScore` | 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:443` |
| [TaskRequirements](../data-model/taskrequirements.md) | 🧱 no | `description`, `required_skills`, `preferred_skills`, `input_modes`, `output_modes`, `requires_streaming`, … (8 more) | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:76` |

## src/reinvention_ai_integration_hub/auth

| Entity | Persisted | Fields (first few) | Relations | Source |
|---|---|---|---|---|
| [TokenClaims](../data-model/tokenclaims.md) | 🧱 no | `realm_id`, `user_id`, `token_str`, `raw` | 0 | `src/reinvention_ai_integration_hub/auth/dependency.py:44` |

## src/reinvention_ai_integration_hub/helpers

| Entity | Persisted | Fields (first few) | Relations | Source |
|---|---|---|---|---|
| [MetadataContext](../data-model/metadatacontext.md) | 🧱 no | `tenant_id`, `transaction_id`, `product_caller`, `model`, `session_id`, `custom_fields` | 0 | `src/reinvention_ai_integration_hub/helpers/metadata_builder.py:12` |
| [StreamContext](../data-model/streamcontext.md) | 🧱 no | `tenant_id`, `transaction_id`, `product_caller`, `model`, `chat_id`, `session_id`, … (18 more) | 0 | `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py:122` |

## src/reinvention_ai_integration_hub/models

| Entity | Persisted | Fields (first few) | Relations | Source |
|---|---|---|---|---|
| [A2AAgentCapabilities](../data-model/a2aagentcapabilities.md) | 🧱 no | `streaming`, `pushNotifications`, `stateTransitionHistory`, `extendedAgentCard`, `extensions` | 0 | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:139` |
| [A2AAgentCard](../data-model/a2aagentcard.md) | 🧱 no | `name`, `description`, `agentId`, `version`, `supportedInterfaces`, `url`, … (12 more) | 6 | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:204` |
| [A2AAgentProvider](../data-model/a2aagentprovider.md) | 🧱 no | `organization`, `url` | 0 | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:88` |
| [A2AAgentSkill](../data-model/a2aagentskill.md) | 🧱 no | `id`, `name`, `description`, `tags`, `examples`, `inputModes`, … (1 more) | 0 | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:99` |
| [A2ATask](../data-model/a2atask.md) | 🧱 no | `id`, `agentId`, `state`, `stateHistory`, `messages`, `artifacts`, … (4 more) | 3 | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:343` |
| [AccuracyResult](../data-model/accuracyresult.md) | 🧱 no | `score`, `reasoning`, `issues` | 0 | `src/reinvention_ai_integration_hub/models/evaluation.py:27` |
| [AgentCapabilities](../data-model/agentcapabilities.md) | 🧱 no | `streaming`, `pushNotifications`, `stateTransitionHistory` | 0 | `src/reinvention_ai_integration_hub/models/agent_registry.py:62` |
| [AgentCard](../data-model/agentcard.md) | 🧱 no | `name`, `description`, `url`, `version`, `documentationUrl`, `capabilities`, … (2 more) | 1 | `src/reinvention_ai_integration_hub/models/agent_registry.py:74` |
| [AgentCardSignature](../data-model/agentcardsignature.md) | 🧱 no | `algorithm`, `keyId`, `signature` | 0 | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:192` |
| [AgentDiscoveryQuery](../data-model/agentdiscoveryquery.md) | 🧱 no | `skill`, `tags`, `inputModes`, `outputModes`, `capabilities`, `provider` | 0 | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:431` |
| [AgentDiscoveryResult](../data-model/agentdiscoveryresult.md) | 🧱 no | `agents`, `total`, `query` | 2 | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:444` |
| [AgentRegistry](../data-model/agentregistry.md) | 🧱 no | `agent_id`, `tenant_id`, `agent_name`, `display_name`, `agent_type`, `provider`, … (20 more) | 2 | `src/reinvention_ai_integration_hub/models/agent_registry.py:109` |
| [AgentRegistryCreate](../data-model/agentregistrycreate.md) | 🧱 no | `agent_id`, `tenant_id`, `agent_name`, `display_name`, `agent_type`, `provider`, … (17 more) | 2 | `src/reinvention_ai_integration_hub/models/agent_registry.py:192` |
| [AgentRegistryUpdate](../data-model/agentregistryupdate.md) | 🧱 no | `tenant_id`, `agent_name`, `display_name`, `agent_type`, `provider`, `url`, … (14 more) | 2 | `src/reinvention_ai_integration_hub/models/agent_registry.py:249` |
| [AgentSkill](../data-model/agentskill.md) | 🧱 no | `id`, `name`, `description` | 0 | `src/reinvention_ai_integration_hub/models/agent_registry.py:54` |
| [AgentUploadResponse](../data-model/agentuploadresponse.md) | 🧱 no | `agent_id`, `agent_name`, `status`, `message`, `agent_card_fetched` | 0 | `src/reinvention_ai_integration_hub/models/agent_registry.py:297` |
| [AgenticMetadata](../data-model/agenticmetadata.md) | 🧱 no | `state`, `conversation_id`, `turn_count`, `message`, `pending_tool_calls`, `selected_tool_call_id`, … (3 more) | 2 | `src/reinvention_ai_integration_hub/models/chat_completion.py:40` |
| [AskModeConfig](../data-model/askmodeconfig.md) | 🧱 no | `enabled`, `general_source`, `workflow_source` | 0 | `src/reinvention_ai_integration_hub/models/tenant_config.py:9` |
| [AskModeResult](../data-model/askmoderesult.md) | 🧱 no | `formatted_context`, `has_context`, `search_attempted`, `avg_similarity`, `max_similarity`, `total_chunks`, … (4 more) | 0 | `src/reinvention_ai_integration_hub/models/context_builder.py:577` |
| [CancelTaskRequest](../data-model/canceltaskrequest.md) | 🧱 no | `taskId`, `reason` | 0 | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:413` |
| [CancelTaskResponse](../data-model/canceltaskresponse.md) | 🧱 no | `success`, `task`, `error` | 1 | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:419` |
| [ChatCompletionChoice](../data-model/chatcompletionchoice.md) | 🧱 no | `index`, `message`, `finish_reason` | 1 | `src/reinvention_ai_integration_hub/models/chat_completion.py:329` |
| [ChatCompletionRequest](../data-model/chatcompletionrequest.md) | 🧱 no | `model`, `messages`, `temperature`, `top_p`, `n`, `stream`, … (20 more) | 3 | `src/reinvention_ai_integration_hub/models/chat_completion.py:201` |
| [ChatCompletionResponse](../data-model/chatcompletionresponse.md) | 🧱 no | `id`, `object`, `created`, `model`, `choices`, `usage`, … (1 more) | 3 | `src/reinvention_ai_integration_hub/models/chat_completion.py:345` |
| [ChatCompletionUsage](../data-model/chatcompletionusage.md) | 🧱 no | `prompt_tokens`, `completion_tokens`, `total_tokens` | 0 | `src/reinvention_ai_integration_hub/models/chat_completion.py:337` |
| [ChatContext](../data-model/chatcontext.md) | 🧱 no | `documents` | 1 | `src/reinvention_ai_integration_hub/models/context_builder.py:533` |
| [ChatMessage](../data-model/chatmessage.md) | 🧱 no | `role`, `content`, `name`, `tool_calls`, `tool_call_id`, `provider_specific_fields` | 2 | `src/reinvention_ai_integration_hub/models/chat_completion.py:107` |
| [ContextBuildResult](../data-model/contextbuildresult.md) | 🧱 no | `formatted_context`, `has_sa_plan`, `selected_sa`, `sa_plan`, `condensed_sa_plan`, `method_one_retrieval`, … (1 more) | 0 | `src/reinvention_ai_integration_hub/models/context_builder.py:565` |
| [ContextBuilderConfig](../data-model/contextbuilderconfig.md) | 🧱 no | `enabled`, `retrieval_strategy`, `max_context_chars`, `fallback_to_llm_only`, `retrieval_triggers`, `context_sources`, … (2 more) | 5 | `src/reinvention_ai_integration_hub/models/context_builder.py:248` |
| [ContextSourceConfig](../data-model/contextsourceconfig.md) | 🧱 no | `name`, `enabled`, `ask_mode`, `priority`, `applicable_phases`, `requires_synthesis`, … (3 more) | 2 | `src/reinvention_ai_integration_hub/models/context_builder.py:122` |
| [ConversationSummary](../data-model/conversationsummary.md) | 🧱 no | `summary`, `recent_messages`, `current_prompt` | 1 | `src/reinvention_ai_integration_hub/models/chat_completion.py:160` |
| [ConversationSummaryPrompt](../data-model/conversationsummaryprompt.md) | 🧱 no | `role`, `content` | 0 | `src/reinvention_ai_integration_hub/models/chat_completion.py:153` |
| [CreateWorkflowRequest](../data-model/createworkflowrequest.md) | 🧱 no | `goal` | 0 | `src/reinvention_ai_integration_hub/models/planning.py:151` |
| [DocumentReference](../data-model/documentreference.md) | 🧱 no | `ingestion_id`, `document_name`, `document_type` | 0 | `src/reinvention_ai_integration_hub/models/chat_completion.py:140` |
| [EnterpriseMemorySourceConfig](../data-model/enterprisememorysourceconfig.md) | 🧱 no | `base_url`, `tenant_id`, `classification_context`, `language`, `auth_audience`, `similarity_percentage`, … (4 more) | 0 | `src/reinvention_ai_integration_hub/models/context_builder.py:65` |
| [EvaluationResult](../data-model/evaluationresult.md) | 🧱 no | `chat_id`, `phase`, `status`, `faithfulness`, `accuracy`, `created_at`, … (2 more) | 4 | `src/reinvention_ai_integration_hub/models/evaluation.py:33` |
| [ExecuteRequest](../data-model/executerequest.md) | 🧱 no | `workflow_id`, `step_selection` | 0 | `src/reinvention_ai_integration_hub/models/execute_request.py:10` |
| [FaithfulnessResult](../data-model/faithfulnessresult.md) | 🧱 no | `score`, `reasoning`, `verdict` | 0 | `src/reinvention_ai_integration_hub/models/evaluation.py:21` |
| [GetTaskRequest](../data-model/gettaskrequest.md) | 🧱 no | `taskId` | 0 | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:403` |
| [GetTaskResponse](../data-model/gettaskresponse.md) | 🧱 no | `task` | 1 | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:408` |
| [LlmCacheConfig](../data-model/llmcacheconfig.md) | 🧱 no | `semantic_cache_embedding_model`, `LOG_LEVEL`, `LLM_CACHE_ENABLED`, `LLM_SEMANTIC_CACHE_ENABLED`, `LLM_SEMANTIC_CACHE_INDEX`, `LLM_SEMANTIC_CACHE_DISTANCE_THRESHOLD`, … (12 more) | 0 | `src/reinvention_ai_integration_hub/models/tenant_config.py:66` |
| [MCPProviderFields](../data-model/mcpproviderfields.md) | 🧱 no | `mcp_list_tools`, `mcp_tool_calls`, `mcp_call_results` | 2 | `src/reinvention_ai_integration_hub/models/chat_completion.py:93` |
| [MCPToolCallResult](../data-model/mcptoolcallresult.md) | 🧱 no | `tool_call_id`, `result`, `name` | 0 | `src/reinvention_ai_integration_hub/models/chat_completion.py:83` |
| [Plan](../data-model/plan__src_reinvention_ai_integration_hub_models_planning.md) | 🧱 no | `id`, `rationale`, `phases`, `validation_results`, `has_hard_errors`, `created_at` | 2 | `src/reinvention_ai_integration_hub/models/planning.py:97` |
| [PlanPhase](../data-model/planphase.md) | 🧱 no | `phase_name`, `phase_description`, `sub_phases`, `steps` | 2 | `src/reinvention_ai_integration_hub/models/planning.py:88` |
| [PlanStep](../data-model/planstep.md) | 🧱 no | `id`, `step_number`, `step_name`, `step_description`, `tool_id`, `connector_id`, … (5 more) | 1 | `src/reinvention_ai_integration_hub/models/planning.py:64` |
| [PlanSubPhase](../data-model/plansubphase.md) | 🧱 no | `sub_phase_name`, `sub_phase_description`, `steps` | 1 | `src/reinvention_ai_integration_hub/models/planning.py:80` |
| [ProjectContext](../data-model/projectcontext.md) | 🧱 no | `project_name`, `project_id`, `project_description`, `client`, `industry`, `documents`, … (8 more) | 1 | `src/reinvention_ai_integration_hub/models/context_builder.py:364` |
| [ProjectContextConfig](../data-model/projectcontextconfig.md) | 🧱 no | `enabled`, `enterprise_memory` | 1 | `src/reinvention_ai_integration_hub/models/context_builder.py:229` |
| [ProjectDocument](../data-model/projectdocument.md) | 🧱 no | `ingestion_id` | 0 | `src/reinvention_ai_integration_hub/models/context_builder.py:355` |
| [RetrievalTriggers](../data-model/retrievaltriggers.md) | 🧱 no | `indicative_journey`, `context_gathering`, `refined_journey`, `replan` | 0 | `src/reinvention_ai_integration_hub/models/context_builder.py:192` |
| [RetrievedContext](../data-model/retrievedcontext.md) | 🧱 no | `source_name`, `classification_context`, `chunks`, `total_results`, `search_query`, `requires_synthesis`, … (6 more) | 0 | `src/reinvention_ai_integration_hub/models/context_builder.py:546` |
| [RuntimeConfig](../data-model/runtimeconfig.md) | 🧱 no | `type`, `protocol`, `http_config`, `input_schema`, `output_schema` | 0 | `src/reinvention_ai_integration_hub/models/agent_registry.py:91` |
| [SecurityScheme](../data-model/securityscheme.md) | 🧱 no | `type`, `description`, `name`, `in_`, `scheme`, `bearer_format`, … (2 more) | 2 | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:60` |
| [SendMessageRequest](../data-model/sendmessagerequest.md) | 🧱 no | `taskId`, `message`, `metadata` | 1 | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:391` |
| [SendMessageResponse](../data-model/sendmessageresponse.md) | 🧱 no | `task` | 1 | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:398` |
| [SupportedInterface](../data-model/supportedinterface.md) | 🧱 no | `url`, `protocolBinding`, `protocolVersion` | 1 | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:171` |
| [TaskArtifact](../data-model/taskartifact.md) | 🧱 no | `id`, `name`, `mimeType`, `data`, `metadata` | 0 | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:326` |
| [TaskMessage](../data-model/taskmessage.md) | 🧱 no | `role`, `content`, `timestamp`, `metadata` | 0 | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:335` |
| [TenantConfig](../data-model/tenantconfig.md) | 🧱 no | `tenant_id`, `tenant_name`, `litellm_proxy_url`, `litellm_api_key`, `semantic_cache_embedding_model`, `llm_cache_config`, … (29 more) | 3 | `src/reinvention_ai_integration_hub/models/tenant_config.py:144` |
| [ToolCall](../data-model/toolcall.md) | 🧱 no | `id`, `type`, `function` | 0 | `src/reinvention_ai_integration_hub/models/chat_completion.py:75` |
| [ToolOption](../data-model/tooloption.md) | 🧱 no | `tool_call_id`, `tool_name`, `description`, `arguments`, `confidence`, `requires_approval` | 0 | `src/reinvention_ai_integration_hub/models/chat_completion.py:25` |
| [ValidationResult](../data-model/validationresult.md) | 🧱 no | `severity`, `code`, `message`, `step_id` | 1 | `src/reinvention_ai_integration_hub/models/planning.py:55` |
| [Workflow](../data-model/workflow.md) | 🧱 no | `id`, `tenant_id`, `goal`, `state`, `plan`, `pending_questions_xml`, … (7 more) | 2 | `src/reinvention_ai_integration_hub/models/planning.py:120` |
| [WorkflowAskModeConfig](../data-model/workflowaskmodeconfig.md) | 🧱 no | `enabled`, `source_type`, `source_config`, `model`, `max_context_chars` | 0 | `src/reinvention_ai_integration_hub/models/tenant_config.py:29` |
| [WorkflowResponse](../data-model/workflowresponse.md) | 🧱 no | `workflow_id`, `state`, `plan`, `message` | 2 | `src/reinvention_ai_integration_hub/models/planning.py:155` |

## src/reinvention_ai_integration_hub/repositories

| Entity | Persisted | Fields (first few) | Relations | Source |
|---|---|---|---|---|
| [WorkflowORM](../data-model/workfloworm.md) | 📦 yes | `id`, `tenant_id`, `goal`, `state`, `plan`, `pending_questions_xml`, … (7 more) | 0 | `src/reinvention_ai_integration_hub/repositories/sqlalchemy_workflow_repository.py:24` |

## src/reinvention_ai_integration_hub/routers

| Entity | Persisted | Fields (first few) | Relations | Source |
|---|---|---|---|---|
| [AgentStatusUpdate](../data-model/agentstatusupdate.md) | 🧱 no | `is_active`, `enabled` | 0 | `src/reinvention_ai_integration_hub/routers/agents.py:19` |

## src/reinvention_ai_integration_hub/services

| Entity | Persisted | Fields (first few) | Relations | Source |
|---|---|---|---|---|
| [DocumentContent](../data-model/documentcontent.md) | 🧱 no | `ingestion_id`, `document_name`, `document_type`, `content`, `metadata` | 0 | `src/reinvention_ai_integration_hub/services/document_retrieval_service.py:27` |
| [ExecutionIntentResult](../data-model/executionintentresult.md) | 🧱 no | `should_execute`, `phases`, `step_ids` | 0 | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:31` |
| [UnifiedIntentResult](../data-model/unifiedintentresult.md) | 🧱 no | `intent`, `phases`, `step_ids` | 0 | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:40` |
| [UnifiedRoutingResult](../data-model/unifiedroutingresult.md) | 🧱 no | `intent`, `phases`, `step_ids` | 0 | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:105` |
| [_TenantCacheSettings](../data-model/tenantcachesettings.md) | 🧱 no | `enabled`, `default_ttl_seconds`, `key_prefix`, `redis_url`, `semantic_enabled`, `semantic_distance_threshold`, … (10 more) | 0 | `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py:47` |

## src/reinvention_ai_integration_hub/services/litellm_service

| Entity | Persisted | Fields (first few) | Relations | Source |
|---|---|---|---|---|
| [Config](../data-model/config.md) | ? | `SDK_API_KEYS`, `PROXY_URL`, `PROXY_API_KEY`, `PROXY_TIMEOUT`, `DEFAULT_MODEL`, `DEFAULT_TEMPERATURE`, … (3 more) | 0 | `src/reinvention_ai_integration_hub/services/litellm_service/config.py:9` |

## src/reinvention_ai_integration_hub/tenantconfig

| Entity | Persisted | Fields (first few) | Relations | Source |
|---|---|---|---|---|
| [AgentRegistryTable](../data-model/agentregistrytable.md) | 📦 yes | `agent_id`, `tenant_id`, `agent_name`, `display_name`, `agent_type`, `provider`, … (21 more) | 0 | `src/reinvention_ai_integration_hub/tenantconfig/database.py:95` |
| [TenantConfigTable](../data-model/tenantconfigtable.md) | 📦 yes | `tenant_id`, `tenant_name`, `litellm_proxy_url`, `litellm_api_key`, `llm_cache_config`, `mcp_server_urls`, … (9 more) | 0 | `src/reinvention_ai_integration_hub/tenantconfig/database.py:47` |
