# Module — `src/execution_service/repositories`

_Domain hint: `Agent registry / configuration management for an execution service`_

## Responsibility

Provides data access for agent registry entities, abstracting persistence behind a repository that can operate against either a PostgreSQL database or a mock JSON file store. Supports CRUD and query operations for agent configurations, including lookups by ID, tenant, type, provider, and tags, plus lifecycle actions like activate/deactivate. Currently isolated in the module graph with no recorded fan-in or fan-out.

## Public surface

- `AgentRegistryRepository`

## Collaborators

- `models.agent_registry`
- `tenantconfig.database`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/repositories/agent_registry_repository.py` | This file provides a repository for managing agent registry operations, supporting both database… | `AgentRegistryRepository`, `_record_to_agent`, `_dict_to_agent` |

---

See also: [Modules index](index.md) — every module in this run.
