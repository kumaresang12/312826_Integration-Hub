# Module — `src/execution_service/repositories` (LLD)

The `src/execution_service/repositories` module forms the data-access layer for the execution service, exposing `AgentRegistryRepository` and `TenantConfigRepository` as its public surface. Both repositories encapsulate persistence operations—agent registry CRUD (lookup by tenant, type, provider, or tags; create/update/list) and tenant configuration access—while hiding the choice of backing store. `AgentRegistryRepository` supports both PostgreSQL and a mock JSON file mode, a trade-off that simplifies local development but introduces two code paths that must remain semantically equivalent. `TenantConfigRepository` delegates to an adapter pattern (`tenantconfig.database`, `tenantconfig.factory`), centralizing tenant configuration retrieval without coupling callers to schema details.

The module shows zero fan-in and zero fan-out in the dependency graph, signaling that it lives in isolation from other execution service modules. Its four collaborators—`models.agent_registry`, `models.tenant_config`, `tenantconfig.database`, and `tenantconfig.factory`—are all model or infrastructure concerns, keeping the repository layer cleanly separated from business logic. This isolation is intentional: repositories are leaf modules that absorb side-effect surface, allowing higher layers to remain testable and free of direct database coupling.

For the complete file inventory and per-file purpose statements inside this module, consult the **Codebase Guide** entry for `src/execution_service/repositories`.

_Domain hint: `Multi-tenant AI agent execution / configuration management`_

## Responsibility

Provides the data-access layer for the execution service, encapsulating persistence operations for agent registry entries and tenant configuration records. Supports both PostgreSQL-backed storage and a mock JSON file mode for agents, and abstracts tenant config storage behind an adapter/factory pattern. Exposes CRUD operations (lookup by ID, tenant, type, provider, tags; create/update/list) to callers within the execution service.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 2 symbol(s) |
| Collaborators | 4 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `AgentRegistryRepository`
- `TenantConfigRepository`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/repositories/__init__.py` | This is an initialization file for the repositories package within the execution_service module.… | — |
| `src/execution_service/repositories/agent_registry_repository.py` | Provides a repository for managing agent registry operations, supporting both database-backed (Po… | `AgentRegistryRepository`, `_record_to_agent` |
| `src/execution_service/repositories/tenant_config_repository.py` | Provides a repository layer for tenant configuration operations, abstracting database access thro… | `TenantConfigRepository` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__repositories.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
