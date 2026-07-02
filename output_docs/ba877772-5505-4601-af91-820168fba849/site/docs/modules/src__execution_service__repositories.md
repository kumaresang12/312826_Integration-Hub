# Module — `src/execution_service/repositories`

_Domain hint: `Multi-tenant AI agent execution / configuration management`_

## Responsibility

Provides the data-access layer for the execution service, encapsulating persistence operations for agent registry entries and tenant configurations. `AgentRegistryRepository` supports dual-mode storage (JSON file mock and PostgreSQL) with CRUD, filtered lookups (by ID, tenant, type, provider, tags), and soft-delete via activation flags. `TenantConfigRepository` wraps a database adapter obtained via a factory to manage tenant config records and enumerate tenant IDs. The module is currently isolated in the dependency graph with no observed intra-project consumers.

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
| `src/execution_service/repositories/__init__.py` | This is an empty init file that marks the repositories directory as a Python package, allowing ot… | — |
| `src/execution_service/repositories/agent_registry_repository.py` | Provides a repository class for managing agent registry operations, supporting both mock file-bas… | `AgentRegistryRepository`, `_record_to_agent` |
| `src/execution_service/repositories/tenant_config_repository.py` | This file provides a repository layer for tenant configuration data access operations. It wraps a… | `TenantConfigRepository` |

---

See also: [Modules index](index.md) — every module in this run.
