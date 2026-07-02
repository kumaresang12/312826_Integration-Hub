# Module — `src/execution_service/repositories` (LLD)

The `src/execution_service/repositories` module encapsulates data access for agent registry entries, bridging persistence concerns from both `tenantconfig.database` and `models.agent_registry`. It exposes two symbols on its public surface: `AgentRegistryRepository` for CRUD operations and `_record_to_agent` for translating storage records into domain models. The dual-mode implementation—PostgreSQL for production, local JSON for testing—lives entirely within `agent_registry_repository.py`, a design that keeps infrastructure switching logic cohesive but couples the repository to both persistence strategies.

With zero fan-in and zero fan-out, this module sits as a leaf in the dependency graph, indicating it has not yet been wired into any higher-level service orchestration. The absence of dependent modules suggests either incomplete integration or that consuming code resides outside the analyzed codebase boundaries. The two collaborators remain external dependencies rather than peer modules, reinforcing the module's isolated posture within `execution_service`.

For the single file inside this module and its internal implementation details, consult the **Codebase Guide** entry for `src/execution_service/repositories`, which enumerates all constituent files and their individual purposes.

_Domain hint: `Agent registry / configuration management within an agent execution platform`_

## Responsibility

Provides data access for agent registry entries, exposing CRUD operations over agent configurations. Supports a dual-mode implementation: PostgreSQL-backed persistence for production and local JSON file storage for mock/testing scenarios. This module is currently isolated in the dependency graph, suggesting it is a leaf repository layer to be consumed by higher-level services within the execution_service.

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
| `src/execution_service/repositories/agent_registry_repository.py` | This file implements a repository for managing agent registry operations, providing CRUD function… | `AgentRegistryRepository`, `_record_to_agent` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__repositories.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
