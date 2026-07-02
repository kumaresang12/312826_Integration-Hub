# Module — `src/execution_service/repositories`

_Domain hint: `Multi-tenant AI agent execution / configuration management`_

## Responsibility

Provides the data-access layer for the execution service, encapsulating persistence operations for agent registry entries and tenant configuration records. Supports both PostgreSQL-backed storage and a mock JSON file mode for agents, and abstracts tenant config storage behind an adapter/factory pattern. Exposes CRUD operations (lookup by ID, tenant, type, provider, tags; create/update/list) to callers within the execution service.

## Public surface

- `AgentRegistryRepository`
- `TenantConfigRepository`

## Collaborators

- `models.agent_registry`
- `models.tenant_config`
- `tenantconfig.database`
- `tenantconfig.factory`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/repositories/__init__.py` | This is an initialization file for the repositories package within the execution_service module.… | — |
| `src/execution_service/repositories/agent_registry_repository.py` | Provides a repository for managing agent registry operations, supporting both database-backed (Po… | `AgentRegistryRepository`, `_record_to_agent` |
| `src/execution_service/repositories/tenant_config_repository.py` | Provides a repository layer for tenant configuration operations, abstracting database access thro… | `TenantConfigRepository` |

---

See also: [Modules index](index.md) — every module in this run.
