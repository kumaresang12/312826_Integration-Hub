# Module — `src/execution_service/repositories` (LLD)

The `src/execution_service/repositories` module provides the data-access layer for the execution service, encapsulating all persistence logic behind two repository classes: `AgentRegistryRepository` and `TenantConfigRepository`. Both repositories abstract database interactions—supporting mock (local JSON) and production (PostgreSQL/AWS RDS) modes—so that upper layers can perform CRUD operations without direct DB coupling. The helper function `_record_to_agent` handles mapping from raw database records to domain models.

This module has zero fan-in and zero fan-out at the module level, yet it collaborates with four distinct module paths: `models.agent_registry`, `models.tenant_config`, `tenantconfig.database`, and `tenantconfig.factory`. The absence of module-level dependents suggests that either the execution service's orchestration logic imports these repositories directly (composition root pattern) or the current module graph does not yet capture intra-package edges. The collaborator set shows a clear dependency on shared domain models and tenant-scoped database infrastructure, ensuring that configuration and registry state remain consistent across execution contexts.

For a complete file-level breakdown of `agent_registry_repository.py`, `tenant_config_repository.py`, and the package initializer, consult the **Codebase Guide** entry for `src/execution_service/repositories`.

_Domain hint: `Multi-tenant agent execution / configuration management`_

## Responsibility

Provides the data-access (repository) layer for the execution service, encapsulating persistence logic for agent registry entries and tenant configurations. It abstracts database interactions behind repository classes, supporting both mock (local JSON) and production (PostgreSQL/AWS RDS) modes for CRUD operations, and shields upper layers from direct DB coupling.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 3 symbol(s) |
| Collaborators | 4 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `AgentRegistryRepository`
- `TenantConfigRepository`
- `_record_to_agent`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/repositories/__init__.py` | This is an empty Python package initializer file that marks the 'repositories' directory as a Pyt… | — |
| `src/execution_service/repositories/agent_registry_repository.py` | This file implements the repository pattern for managing agent registry operations, providing dat… | `AgentRegistryRepository`, `_record_to_agent` |
| `src/execution_service/repositories/tenant_config_repository.py` | This file provides a repository layer for managing tenant configuration data operations. It abstr… | `TenantConfigRepository` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__repositories.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
