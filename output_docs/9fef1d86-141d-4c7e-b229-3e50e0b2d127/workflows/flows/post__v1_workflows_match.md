# Sequence flow — `POST` `/v1/workflows/match`

_Source: `tests/agent_registry_app.py:364` · Framework: `fastapi` · Handler: `tests/agent_registry_app.py::match_workflow`_

9 rendered call-graph hop(s) from `match_workflow` (flow has 19 raw step(s) at depths up to 4; 7 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.50.

**Participants:** Client → API → fn: match_workflow → Module: tests → Service: WorkflowMatching → Database → fn: HybridAgentMatcherError → fn: get_database_adapter → fn: MockConfigAdapter

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_match_workflow as fn: match_workflow
    participant Module_tests as Module: tests
    participant Service_WorkflowMatching as Service: WorkflowMatching
    participant Database as Database
    participant fn_HybridAgentMatcherError as fn: HybridAgentMatcherError
    participant fn_get_database_adapter as fn: get_database_adapter
    participant fn_MockConfigAdapter as fn: MockConfigAdapter

    Client->>API: POST /v1/workflows/match
    fn_match_workflow->>Module_tests: get_serialised_matches_from_json_hybrid() (?)
    fn_match_workflow->>Module_tests: getenv() (?)
    Service_WorkflowMatching->>Database: TenantConfigRepository()
    Service_WorkflowMatching->>fn_HybridAgentMatcherError: HybridAgentMatcherError()
    Service_WorkflowMatching->>fn_HybridAgentMatcherError: HybridAgentMatcherError()
    Database->>fn_get_database_adapter: get_database_adapter()
    Database->>fn_get_database_adapter: get_database_adapter()
    fn_get_database_adapter->>fn_MockConfigAdapter: MockConfigAdapter()
    fn_get_database_adapter->>fn_MockConfigAdapter: MockConfigAdapter()
    API-->>Client: response

    %% confidence per step: [0.5, 0.5, 0.85, 0.85, 0.85, 0.7, 0.7, 0.55, 0.55, 0.55]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `tests/agent_registry_app.py::match_workflow` | `post` | `tests` | no | 0.50 | `tests/agent_registry_app.py:364` |
| 2 | 1 | `tests/agent_registry_app.py::match_workflow` | `tests/agent_registry_app.py::match_workflow` | `tests` | yes | 1.00 | `tests/agent_registry_app.py:365` |
| 3 | 1 | `tests/agent_registry_app.py::match_workflow` | `Header` | `tests` | no | 0.50 | `tests/agent_registry_app.py:367` |
| 4 | 1 | `tests/agent_registry_app.py::match_workflow` | `get_serialised_matches_from_json_hybrid` | `tests` | no | 0.50 | `tests/agent_registry_app.py:380` |
| 5 | 1 | `tests/agent_registry_app.py::match_workflow` | `getenv` | `tests` | no | 0.50 | `tests/agent_registry_app.py:383` |
| 6 | 1 | `tests/agent_registry_app.py::match_workflow` | `error` | `tests` | no | 0.50 | `tests/agent_registry_app.py:386` |
| 7 | 1 | `tests/agent_registry_app.py::match_workflow` | `HTTPException` | `tests` | no | 0.50 | `tests/agent_registry_app.py:387` |
| 8 | 1 | `tests/agent_registry_app.py::match_workflow` | `error` | `tests` | no | 0.50 | `tests/agent_registry_app.py:389` |
| 9 | 1 | `tests/agent_registry_app.py::match_workflow` | `HTTPException` | `tests` | no | 0.50 | `tests/agent_registry_app.py:390` |
| 10 | 2 | `src/reinvention_ai_integration_hub/services/workflow_matching_service.py::WorkflowMatchingService.get_serialised_matches_from_json_hybrid` | `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py::TenantConfigRepository` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/services/workflow_matching_service.py:172` |
| 11 | 2 | `src/reinvention_ai_integration_hub/services/workflow_matching_service.py::WorkflowMatchingService.get_serialised_matches_from_json_hybrid` | `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py::HybridAgentMatcherError` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/services/workflow_matching_service.py:177` |
| 12 | 2 | `src/reinvention_ai_integration_hub/services/workflow_matching_service.py::WorkflowMatchingService.get_serialised_matches_from_json_hybrid` | `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py::HybridAgentMatcherError` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/services/workflow_matching_service.py:191` |
| 13 | 3 | `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py::TenantConfigRepository` | `src/reinvention_ai_integration_hub/tenantconfig/factory.py::get_database_adapter` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py:20` |
| 14 | 3 | `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py::TenantConfigRepository` | `src/reinvention_ai_integration_hub/tenantconfig/factory.py::get_database_adapter` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py:20` |
| 15 | 3 | `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py::HybridAgentMatcherError` | `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py::HybridAgentMatcherError` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py:121` |
| 16 | 4 | `src/reinvention_ai_integration_hub/tenantconfig/factory.py::get_database_adapter` | `src/reinvention_ai_integration_hub/tenantconfig/factory.py::get_database_adapter` | `src` | yes | 0.55 | `src/reinvention_ai_integration_hub/tenantconfig/factory.py:18` |
| 17 | 4 | `src/reinvention_ai_integration_hub/tenantconfig/factory.py::get_database_adapter` | `src/reinvention_ai_integration_hub/tenantconfig/mock_adapter.py::MockConfigAdapter` | `src` | yes | 0.55 | `src/reinvention_ai_integration_hub/tenantconfig/factory.py:39` |
| 18 | 4 | `src/reinvention_ai_integration_hub/tenantconfig/factory.py::get_database_adapter` | `src/reinvention_ai_integration_hub/tenantconfig/mock_adapter.py::MockConfigAdapter` | `src` | yes | 0.55 | `src/reinvention_ai_integration_hub/tenantconfig/factory.py:40` |
| 19 | 4 | `src/reinvention_ai_integration_hub/tenantconfig/factory.py::get_database_adapter` | `src/reinvention_ai_integration_hub/tenantconfig/aws_rds_postgres.py::AWSRDSPostgresAdapter` | `src` | yes | 0.55 | `src/reinvention_ai_integration_hub/tenantconfig/factory.py:49` |

---

See also: [API reference](../../api-reference/routes/post__v1_workflows_match.md) — request / response schema, parameters, and OpenAPI fragment.
