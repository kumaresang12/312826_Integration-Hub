# Module — `src/reinvention_ai_integration_hub/repositories` (LLD)

The `src/reinvention_ai_integration_hub/repositories` module serves as the data access layer for the integration hub, isolating persistence concerns behind repository abstractions for agent registry entries, tenant configurations, and workflows. It exposes five symbols on its public surface: `AgentRegistryRepository`, `TenantConfigRepository`, `WorkflowRepository` (a protocol), `SQLAlchemyWorkflowRepository` (the concrete implementation), and `WorkflowORM`. This module depends on five collaborators—`models.agent_registry`, `models.tenant_config`, `models.planning`, `tenantconfig.database`, and `tenantconfig.factory`—coupling it to domain models and the tenant-scoped database adapter, but it shows zero fan-in and fan-out to other modules, indicating that higher layers are not yet wired through this abstraction or that repository consumption happens via direct imports rather than through a composition root.

The repository classes abstract two storage backends: PostgreSQL via SQLAlchemy (used by `SQLAlchemyWorkflowRepository`) and a JSON-file mock mode suitable for development. The protocol-based design in `workflow_repository.py` allows callers to depend on the `WorkflowRepository` interface while substituting implementations at runtime. Because fan-in is zero, no other modules currently list `repositories` as a dependency, suggesting that services or use-case layers either import repository classes directly or instantiate them inline, which can disperse side-effect surfaces and complicate testing.

For a file-level breakdown of `agent_registry_repository.py`, `sqlalchemy_workflow_repository.py`, `tenant_config_repository.py`, `workflow_repository.py`, and the package `__init__.py`, consult the Codebase Guide entry for this module.

_Domain hint: `AI agent orchestration / multi-tenant integration hub persistence`_

## Responsibility

Provides the data access layer for the integration hub, encapsulating persistence operations for agent registry entries, tenant configurations, and workflows. It abstracts storage backends behind repository classes — supporting PostgreSQL via SQLAlchemy and a database adapter pattern, as well as a JSON-file mock mode for development — and defines a `WorkflowRepository` protocol that concrete implementations (e.g. `SQLAlchemyWorkflowRepository`) fulfill.

## At a glance

| Dimension | Value |
|---|---|
| Files | 5 |
| Public surface | 5 symbol(s) |
| Collaborators | 5 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `AgentRegistryRepository`
- `TenantConfigRepository`
- `WorkflowRepository`
- `SQLAlchemyWorkflowRepository`
- `WorkflowORM`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/repositories/__init__.py` | This file serves as the package initializer for the repositories module, exposing the core reposi… | `AgentRegistryRepository`, `TenantConfigRepository` |
| `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py` | This file implements the AgentRegistryRepository, a data access layer that manages agent registry… | `AgentRegistryRepository`, `_record_to_agent` |
| `src/reinvention_ai_integration_hub/repositories/sqlalchemy_workflow_repository.py` | Provides a SQLAlchemy-based repository implementation for persisting and retrieving Workflow obje… | `WorkflowORM`, `SQLAlchemyWorkflowRepository` |
| `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py` | This file provides a repository interface for managing tenant configuration data, abstracting CRU… | `TenantConfigRepository` |
| `src/reinvention_ai_integration_hub/repositories/workflow_repository.py` | Defines an abstract repository protocol interface for workflow persistence operations. This file… | `WorkflowRepository` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__repositories.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
