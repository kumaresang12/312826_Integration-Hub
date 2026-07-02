# Module — `src/execution_service/repositories`

_Domain hint: `Agent registry / configuration management within an agent execution platform`_

## Responsibility

Provides data access for agent registry entries, exposing CRUD operations over agent configurations. Supports a dual-mode implementation: PostgreSQL-backed persistence for production and local JSON file storage for mock/testing scenarios. This module is currently isolated in the dependency graph, suggesting it is a leaf repository layer to be consumed by higher-level services within the execution_service.

## Public surface

- `AgentRegistryRepository`
- `_record_to_agent`

## Collaborators

- `models.agent_registry`
- `tenantconfig.database`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/repositories/agent_registry_repository.py` | Provides a repository class for managing agent registry operations, supporting both mock file-bas… | `AgentRegistryRepository`, `_record_to_agent` |

---

See also: [Modules index](index.md) — every module in this run.
