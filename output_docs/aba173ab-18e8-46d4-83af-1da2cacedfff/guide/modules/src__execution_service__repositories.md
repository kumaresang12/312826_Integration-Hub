# Module — `src/execution_service/repositories`

_Domain hint: `Agent registry / configuration management for an AI agent execution platform`_

## Responsibility

Provides a repository layer for agent registry persistence within the execution service, exposing CRUD operations and queries over agent configurations. Supports a dual-mode backend that switches between PostgreSQL (via `tenantconfig.database`) and a JSON file-based mock store depending on environment configuration. Currently isolated in the module graph, so it is not yet wired into other modules but is intended to be consumed by execution-service components needing agent registry access.

## Public surface

- `AgentRegistryRepository`
- `_record_to_agent`

## Collaborators

- `models.agent_registry`
- `tenantconfig.database`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/repositories/agent_registry_repository.py` | This file implements a repository layer for managing agent registry data, providing CRUD operatio… | `AgentRegistryRepository`, `_record_to_agent` |

---

See also: [Modules index](index.md) — every module in this run.
