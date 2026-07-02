# Module — `src/execution_service/repositories`

_Domain hint: `Multi-tenant agent execution / configuration management`_

## Responsibility

Provides the data-access (repository) layer for the execution service, encapsulating persistence logic for agent registry entries and tenant configurations. It abstracts database interactions behind repository classes, supporting both mock (local JSON) and production (PostgreSQL/AWS RDS) modes for CRUD operations, and shields upper layers from direct DB coupling.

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
| `src/execution_service/repositories/__init__.py` | This is an empty Python package initializer file that marks the 'repositories' directory as a Pyt… | — |
| `src/execution_service/repositories/agent_registry_repository.py` | This file implements the repository pattern for managing agent registry operations, providing dat… | `AgentRegistryRepository`, `_record_to_agent` |
| `src/execution_service/repositories/tenant_config_repository.py` | This file provides a repository layer for managing tenant configuration data operations. It abstr… | `TenantConfigRepository` |

---

See also: [Modules index](index.md) — every module in this run.
