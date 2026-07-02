# Module — `src/execution_service/repositories`

_Domain hint: `Multi-tenant agent execution and configuration management`_

## Responsibility

Provides the data access layer for the execution_service, encapsulating persistence operations for agent registry entries and tenant configurations. Supports dual-mode storage (PostgreSQL via database adapters and mock JSON file-based storage) for agent configurations, and delegates tenant config CRUD to a database adapter obtained through a factory. Acts as an isolated module with no direct intra-project dependencies in the graph, exposing repository classes that higher-level services can consume.

## Public surface

- `AgentRegistryRepository`
- `TenantConfigRepository`
- `_record_to_agent`

## Collaborators

- `models.agent_registry`
- `models.tenant_config`
- `tenantconfig.database`
- `tenantconfig.factory`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/repositories/__init__.py` | This is an initialization file for the repositories package within the execution_service module.… | — |
| `src/execution_service/repositories/agent_registry_repository.py` | This file implements a repository for managing agent registry operations, providing CRUD function… | `AgentRegistryRepository`, `_record_to_agent` |
| `src/execution_service/repositories/tenant_config_repository.py` | This file provides a repository class for managing tenant configuration data in the database. It… | `TenantConfigRepository` |

---

See also: [Modules index](index.md) — every module in this run.
