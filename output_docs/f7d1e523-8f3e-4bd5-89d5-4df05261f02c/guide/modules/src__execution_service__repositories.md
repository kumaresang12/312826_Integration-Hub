# Module — `src/execution_service/repositories`

_Domain hint: `Agent registry / execution orchestration data layer`_

## Responsibility

Provides data access repositories for the execution service, currently exposing `AgentRegistryRepository` which manages persistence of agent registry records. Supports dual-mode storage: PostgreSQL via `tenantconfig.database` for production and a JSON file-backed mock mode for local/testing, offering CRUD and lookup operations by ID, tenant, type, provider, and tags. This module appears isolated in the dependency graph, suggesting it is a standalone data layer not yet wired into other modules or consumed via dynamic loading.

## Public surface

- `AgentRegistryRepository`
- `_record_to_agent`

## Collaborators

- `models.agent_registry`
- `tenantconfig.database`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/repositories/agent_registry_repository.py` | Provides a repository for managing agent registry operations, supporting both database-backed (Po… | `AgentRegistryRepository`, `_record_to_agent` |

---

See also: [Modules index](index.md) — every module in this run.
