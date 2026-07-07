# Module — `src/execution_service/repositories` (LLD)

The `src/execution_service/repositories` module serves as the data access layer for agent registry persistence, exporting `AgentRegistryRepository` and the helper `_record_to_agent` for transforming storage records into domain objects. It collaborates with `models.agent_registry` for entity definitions and `tenantconfig.database` for PostgreSQL connectivity, offering dual-mode storage: production database writes and a JSON file-backed mock for local testing. The repository exposes CRUD operations plus specialized lookups by tenant, type, provider, and tags, positioning itself as a complete persistence facade for agent metadata.

Despite its well-defined public surface, the module exhibits zero fan-in and zero fan-out in the module dependency graph—no other module depends on it, and it depends on no other modules within the codebase beyond the two external collaborators. This isolation suggests that `AgentRegistryRepository` is either consumed dynamically at runtime (via import introspection or plugin loading) or remains an orphan awaiting integration. Reviewers should verify whether execution orchestration consumes this repository through a non-static import path, or whether the absence of dependents signals incomplete wiring that needs resolution before production use.

For the single file composing this module and its internal structure, consult the **Codebase Guide** entry for `src/execution_service/repositories`, which enumerates `agent_registry_repository.py` and any future additions to the data layer.

_Domain hint: `Agent registry / execution orchestration data layer`_

## Responsibility

Provides data access repositories for the execution service, currently exposing `AgentRegistryRepository` which manages persistence of agent registry records. Supports dual-mode storage: PostgreSQL via `tenantconfig.database` for production and a JSON file-backed mock mode for local/testing, offering CRUD and lookup operations by ID, tenant, type, provider, and tags. This module appears isolated in the dependency graph, suggesting it is a standalone data layer not yet wired into other modules or consumed via dynamic loading.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 2 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `AgentRegistryRepository`
- `_record_to_agent`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/repositories/agent_registry_repository.py` | Provides a repository for managing agent registry operations, supporting both database-backed (Po… | `AgentRegistryRepository`, `_record_to_agent` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__repositories.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
