# Sequence flow — `GET` `/v1/agents`

_Source: `tests/agent_registry_app.py:133` · Framework: `fastapi` · Handler: `tests/agent_registry_app.py::get_all_agents`_

8 rendered call-graph hop(s) from `get_all_agents` (flow has 20 raw step(s) at depths up to 4; 6 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.50.

**Participants:** Client → API → fn: get_all_agents → Module: tests → Database → fn: _get_session → fn: _TCPKeepaliveAdapter → Domain

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_get_all_agents as fn: get_all_agents
    participant Module_tests as Module: tests
    participant Database as Database
    participant fn__get_session as fn: _get_session
    participant fn__TCPKeepaliveAdapter as fn: _TCPKeepaliveAdapter
    participant Domain as Domain

    Client->>API: GET /v1/agents
    fn_get_all_agents->>Module_tests: agents() (?)
    fn_get_all_agents->>Module_tests: provider() (?)
    fn_get_all_agents->>Module_tests: get_agents_by_type() (?)
    fn_get_all_agents->>Module_tests: get_agents_by_provider() (?)
    Database->>fn__get_session: _get_session()
    Database->>fn__get_session: _get_session()
    fn__get_session->>fn__TCPKeepaliveAdapter: _TCPKeepaliveAdapter()
    Database->>Domain: AgentRegistry()
    API-->>Client: response

    %% confidence per step: [0.5, 0.5, 0.5, 0.5, 0.85, 0.85, 0.7, 0.7]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `tests/agent_registry_app.py::get_all_agents` | `get` | `tests` | no | 0.50 | `tests/agent_registry_app.py:133` |
| 2 | 1 | `tests/agent_registry_app.py::get_all_agents` | `tests/agent_registry_app.py::get_all_agents` | `tests` | yes | 1.00 | `tests/agent_registry_app.py:134` |
| 3 | 1 | `tests/agent_registry_app.py::get_all_agents` | `agents` | `tests` | no | 0.50 | `tests/agent_registry_app.py:143` |
| 4 | 1 | `tests/agent_registry_app.py::get_all_agents` | `type` | `tests` | no | 0.50 | `tests/agent_registry_app.py:144` |
| 5 | 1 | `tests/agent_registry_app.py::get_all_agents` | `provider` | `tests` | no | 0.50 | `tests/agent_registry_app.py:145` |
| 6 | 1 | `tests/agent_registry_app.py::get_all_agents` | `get_agents_by_type` | `tests` | no | 0.50 | `tests/agent_registry_app.py:149` |
| 7 | 1 | `tests/agent_registry_app.py::get_all_agents` | `get_agents_by_provider` | `tests` | no | 0.50 | `tests/agent_registry_app.py:151` |
| 8 | 1 | `tests/agent_registry_app.py::get_all_agents` | `tests/agent_registry_app.py::get_all_agents` | `tests` | yes | 1.00 | `tests/agent_registry_app.py:153` |
| 9 | 1 | `tests/agent_registry_app.py::get_all_agents` | `error` | `tests` | no | 0.50 | `tests/agent_registry_app.py:158` |
| 10 | 1 | `tests/agent_registry_app.py::get_all_agents` | `HTTPException` | `tests` | no | 0.50 | `tests/agent_registry_app.py:159` |
| 11 | 2 | `src/execution_service/repositories/agent_registry_repository.py::AgentRegistryRepository.get_agents_by_type` | `src/execution_service/executor/activity.py::_get_session` | `src` | yes | 0.85 | `src/execution_service/repositories/agent_registry_repository.py:298` |
| 12 | 2 | `src/execution_service/repositories/agent_registry_repository.py::AgentRegistryRepository.get_agents_by_type` | `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py::_record_to_agent` | `src` | yes | 0.85 | `src/execution_service/repositories/agent_registry_repository.py:312` |
| 13 | 2 | `src/execution_service/repositories/agent_registry_repository.py::AgentRegistryRepository.get_agents_by_provider` | `src/execution_service/executor/activity.py::_get_session` | `src` | yes | 0.85 | `src/execution_service/repositories/agent_registry_repository.py:339` |
| 14 | 2 | `src/execution_service/repositories/agent_registry_repository.py::AgentRegistryRepository.get_agents_by_provider` | `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py::_record_to_agent` | `src` | yes | 0.85 | `src/execution_service/repositories/agent_registry_repository.py:353` |
| 15 | 3 | `src/execution_service/executor/activity.py::_get_session` | `src/execution_service/executor/activity.py::_get_session` | `src` | yes | 0.70 | `src/execution_service/executor/activity.py:81` |
| 16 | 3 | `src/execution_service/executor/activity.py::_get_session` | `src/execution_service/executor/activity.py::_TCPKeepaliveAdapter` | `src` | yes | 0.70 | `src/execution_service/executor/activity.py:95` |
| 17 | 3 | `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py::_record_to_agent` | `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py::_record_to_agent` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py:29` |
| 18 | 3 | `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py::_record_to_agent` | `src/reinvention_ai_integration_hub/models/agent_registry.py::AgentRegistry` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py:39` |
| 19 | 4 | `src/execution_service/executor/activity.py::_TCPKeepaliveAdapter` | `src/execution_service/executor/activity.py::_TCPKeepaliveAdapter` | `src` | yes | 0.55 | `src/execution_service/executor/activity.py:54` |
| 20 | 4 | `src/reinvention_ai_integration_hub/models/agent_registry.py::AgentRegistry` | `src/reinvention_ai_integration_hub/models/agent_registry.py::AgentRegistry` | `src` | yes | 0.55 | `src/reinvention_ai_integration_hub/models/agent_registry.py:109` |

---

See also: [API reference](../../api-reference/routes/get__v1_agents.md) — request / response schema, parameters, and OpenAPI fragment.
