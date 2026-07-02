# Module — `src/execution_service/repositories` (LLD)

The `src/execution_service/repositories` module implements the data access layer for multi-tenant agent execution, exposing `AgentRegistryRepository` and `TenantConfigRepository` as its primary public surface alongside a helper `_record_to_agent` conversion function. Both repositories support dual-mode persistence: agent registry entries can be stored either in PostgreSQL (via `tenantconfig.database` adapters) or in a mock JSON file-based fallback, while tenant configuration CRUD unconditionally delegates to a database adapter obtained through `tenantconfig.factory`. This design isolates storage concerns from higher-level execution logic but introduces a dependency on external `models` packages (`models.agent_registry`, `models.tenant_config`) for domain entities, coupling the repository layer to those shared data structures.

The module exhibits zero fan-in and zero fan-out within the captured dependency graph, indicating it has no intra-project dependents or dependencies on sibling modules in `execution_service`. This suggests either that the repositories are consumed by services outside the analyzed scope or that the consumption pattern hasn't been captured—consumers would typically sit in an orchestration or application layer that routes requests to these repositories. The absence of graph neighbors makes it difficult to assess whether this module represents a clean architectural boundary or whether it's an orphaned component awaiting integration.

For the three files implementing these repositories and their package initialization, consult the **Codebase Guide** entry for `src/execution_service/repositories`, which enumerates each file's purpose and internal structure.

_Domain hint: `Multi-tenant agent execution and configuration management`_

## Responsibility

Provides the data access layer for the execution_service, encapsulating persistence operations for agent registry entries and tenant configurations. Supports dual-mode storage (PostgreSQL via database adapters and mock JSON file-based storage) for agent configurations, and delegates tenant config CRUD to a database adapter obtained through a factory. Acts as an isolated module with no direct intra-project dependencies in the graph, exposing repository classes that higher-level services can consume.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 3 symbol(s) |
| Collaborators | 4 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `AgentRegistryRepository`
- `TenantConfigRepository`
- `_record_to_agent`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/repositories/__init__.py` | This is an initialization file for the repositories package within the execution_service module.… | — |
| `src/execution_service/repositories/agent_registry_repository.py` | This file implements a repository for managing agent registry operations, providing CRUD function… | `AgentRegistryRepository`, `_record_to_agent` |
| `src/execution_service/repositories/tenant_config_repository.py` | This file provides a repository class for managing tenant configuration data in the database. It… | `TenantConfigRepository` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__repositories.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
