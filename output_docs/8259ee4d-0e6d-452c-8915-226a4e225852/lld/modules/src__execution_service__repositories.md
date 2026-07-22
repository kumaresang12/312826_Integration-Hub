# Module — `src/execution_service/repositories` (LLD)

The `src/execution_service/repositories` module serves as the data access layer for agent registry entities, abstracting persistence behind `AgentRegistryRepository`, which can operate against either a PostgreSQL database (via `tenantconfig.database`) or a mock JSON file store. It exposes CRUD and query operations—lookups by ID, tenant, type, provider, and tags—plus lifecycle actions like activate and deactivate, pulling its domain model from `models.agent_registry`. With two collaborators and a single exported symbol, the public surface is deliberately narrow, but the module currently shows zero fan-in and zero fan-out in the dependency graph, suggesting it may be instantiated dynamically or have not-yet-mapped callers; expect either lazy wiring at a composition root or incomplete static analysis.

The repository pattern here isolates the execution service from direct database coupling, a standard trade-off that simplifies testing and multi-tenancy switching at the cost of an additional abstraction layer. Because no dependent modules are recorded, engineers reading this should verify call sites in runtime traces or integration tests to understand how `AgentRegistryRepository` is actually consumed. For the full file inventory and line-level details, consult the Codebase Guide entry for `src/execution_service/repositories`, which enumerates `agent_registry_repository.py` and any ancillary definitions inside this single-file module.

_Domain hint: `Agent registry / configuration management for an execution service`_

## Responsibility

Provides data access for agent registry entities, abstracting persistence behind a repository that can operate against either a PostgreSQL database or a mock JSON file store. Supports CRUD and query operations for agent configurations, including lookups by ID, tenant, type, provider, and tags, plus lifecycle actions like activate/deactivate. Currently isolated in the module graph with no recorded fan-in or fan-out.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 1 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `AgentRegistryRepository`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/repositories/agent_registry_repository.py` | This file provides a repository for managing agent registry operations, supporting both database… | `AgentRegistryRepository`, `_record_to_agent`, `_dict_to_agent` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__repositories.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
