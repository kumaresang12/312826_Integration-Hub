# Module — `src/execution_service/repositories` (LLD)

The `src/execution_service/repositories` module serves as a data access layer for agent registry entries, exposing `AgentRegistryRepository` and the internal `_record_to_agent` mapper to transform persistence records into domain models from `models.agent_registry`. It collaborates with `tenantconfig.database` to perform CRUD operations over agent configurations in a dual-mode design: PostgreSQL-backed persistence for production deployments and local JSON file storage for isolated testing scenarios. With zero fan-in and zero fan-out, this repository is currently a leaf module in the dependency graph—no other modules depend on it directly, and it initiates no outbound calls beyond its two declared collaborators.

The isolation signals that higher-level orchestration services within the execution platform have not yet wired `AgentRegistryRepository` into their request flows, or that consumption happens through dynamic lookup rather than static imports captured in this scan. The public surface is minimal and scoped: the repository class and a single private conversion helper. This tight encapsulation keeps the contract small, but reviewers should verify whether the absence of dependent modules reflects incomplete integration or a deliberate staging boundary.

Consult the **Codebase Guide** entry for `src/execution_service/repositories` to see the single file, `agent_registry_repository.py`, that implements both persistence strategies and the record-to-model translation logic.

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
| `src/execution_service/repositories/agent_registry_repository.py` | Provides a repository class for managing agent registry operations, supporting both mock file-bas… | `AgentRegistryRepository`, `_record_to_agent` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__repositories.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
