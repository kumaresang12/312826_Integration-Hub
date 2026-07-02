# Module — `src/execution_service/repositories` (LLD)

The `src/execution_service/repositories` module delivers the data-access layer for the execution service, isolating persistence logic behind two repository classes: `AgentRegistryRepository` and `TenantConfigRepository`. `AgentRegistryRepository` offers dual-mode storage—JSON file mock for development and PostgreSQL for production—with a rich query surface that includes lookups by tenant, type, provider, and tag arrays, plus soft-delete semantics via activation flags. `TenantConfigRepository` delegates to a database adapter obtained from `tenantconfig.factory`, wrapping CRUD and tenant enumeration. The module depends on `models.agent_registry`, `models.tenant_config`, `tenantconfig.database`, and `tenantconfig.factory` to shape its contracts and delegate wire-format concerns.

Despite exposing three public symbols, the substrate shows zero fan-in: no other module in the project currently imports `AgentRegistryRepository` or `TenantConfigRepository`. This suggests the repositories may serve a future service boundary, an external API layer not captured in the scan, or that direct database access patterns still dominate elsewhere in the codebase. The absence of intra-project consumers means the module's public surface remains untested by real usage within the dependency graph, raising the risk of interface drift if domain requirements shift.

For the full file listing and per-file responsibilities, consult the Codebase Guide entry for `src/execution_service/repositories`.

_Domain hint: `Multi-tenant AI agent execution / configuration management`_

## Responsibility

Provides the data-access layer for the execution service, encapsulating persistence operations for agent registry entries and tenant configurations. `AgentRegistryRepository` supports dual-mode storage (JSON file mock and PostgreSQL) with CRUD, filtered lookups (by ID, tenant, type, provider, tags), and soft-delete via activation flags. `TenantConfigRepository` wraps a database adapter obtained via a factory to manage tenant config records and enumerate tenant IDs. The module is currently isolated in the dependency graph with no observed intra-project consumers.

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
| `src/execution_service/repositories/__init__.py` | This is an empty init file that marks the repositories directory as a Python package, allowing ot… | — |
| `src/execution_service/repositories/agent_registry_repository.py` | Provides a repository class for managing agent registry operations, supporting both mock file-bas… | `AgentRegistryRepository`, `_record_to_agent` |
| `src/execution_service/repositories/tenant_config_repository.py` | This file provides a repository layer for tenant configuration data access operations. It wraps a… | `TenantConfigRepository` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__repositories.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
