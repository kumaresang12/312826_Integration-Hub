# Module — `src/execution_service/repositories` (LLD)

The `src/execution_service/repositories` module serves as the persistence layer for agent registry data within the execution service, exposing `AgentRegistryRepository` and a private `_record_to_agent` mapper as its public surface. It implements a dual-mode backend strategy, routing to either PostgreSQL through `tenantconfig.database` or a JSON file mock depending on runtime configuration, which trades production durability against local development convenience. The module currently exhibits zero fan-in and zero fan-out—no other modules depend on it, and it depends on no sibling modules—indicating it has been prepared but not yet integrated into the execution service's call graph. This isolation means architects reviewing module wiring should expect pending composition work to connect this repository to service-layer consumers.

The repository collaborates with `models.agent_registry` for domain entities and `tenantconfig.database` for connection management, but the absence of dependent modules suggests the execution service may still be using an alternative data access pattern or that this repository represents a refactoring in progress. A single file, `agent_registry_repository.py`, implements the entire module, keeping the surface small and focused. For the complete file listing and line-level details, consult the Codebase Guide entry for `src/execution_service/repositories`.

_Domain hint: `Agent registry / configuration management for an AI agent execution platform`_

## Responsibility

Provides a repository layer for agent registry persistence within the execution service, exposing CRUD operations and queries over agent configurations. Supports a dual-mode backend that switches between PostgreSQL (via `tenantconfig.database`) and a JSON file-based mock store depending on environment configuration. Currently isolated in the module graph, so it is not yet wired into other modules but is intended to be consumed by execution-service components needing agent registry access.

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
| `src/execution_service/repositories/agent_registry_repository.py` | This file implements a repository layer for managing agent registry data, providing CRUD operatio… | `AgentRegistryRepository`, `_record_to_agent` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__repositories.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
