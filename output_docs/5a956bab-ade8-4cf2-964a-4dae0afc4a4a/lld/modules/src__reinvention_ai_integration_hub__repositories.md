# Module — `src/reinvention_ai_integration_hub/repositories` (LLD)

The `src/reinvention_ai_integration_hub/repositories` module implements the data access layer for multi-tenant agent orchestration, encapsulating all persistence logic behind abstract repository interfaces. It exports five symbols: `AgentRegistryRepository`, `TenantConfigRepository`, `WorkflowRepository` (the protocol), `SQLAlchemyWorkflowRepository` (the concrete PostgreSQL implementation), and `WorkflowORM` for SQLAlchemy mapping. This design isolates CRUD operations and serialization from upstream business logic, allowing the system to swap storage backends—PostgreSQL via SQLAlchemy or mock/JSON stores—without disrupting consumers.

The module's collaborators are all domain model and tenant configuration artifacts: `models.agent_registry`, `models.tenant_config`, `models.planning`, `tenantconfig.database`, and `tenantconfig.factory`. Notably, both fan-in and fan-out are zero in the module graph, which signals that this module is not called by other modules at the resolution tracked here, yet it clearly serves as the persistence foundation. This discrepancy often occurs when repositories are instantiated late in a composition root or referenced indirectly through dependency injection, obscuring their true role as a critical bottleneck for side-effect operations. The six files inside cover agent registry access (`agent_registry_repository.py`), tenant config access (`tenant_config_repository.py`), the workflow protocol (`workflow_repository.py`), and its SQLAlchemy realization (`sqlalchemy_workflow_repository.py`).

For a file-level breakdown of this module's internal structure and each repository's contract, consult the Codebase Guide entry for `src/reinvention_ai_integration_hub/repositories`.

_Domain hint: `AI agent integration hub — persistence layer for multi-tenant agent orchestration and workflow management`_

## Responsibility

Provides the data access layer for the integration hub, encapsulating persistence logic for agent registry entries, tenant configurations, and workflow domain objects. It implements the repository pattern with support for PostgreSQL (via SQLAlchemy) and mock/JSON storage backends, and defines abstract interfaces (e.g., `WorkflowRepository`) that concrete implementations like `SQLAlchemyWorkflowRepository` fulfill. This module isolates CRUD operations, ORM mapping, and serialization concerns from the rest of the application.

## At a glance

| Dimension | Value |
|---|---|
| Files | 6 |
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
| `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py` | This file provides a repository layer for tenant configuration data access operations. It wraps a… | `TenantConfigRepository` |
| `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py` | This file provides a repository layer for tenant configuration data access operations. It wraps a… | `TenantConfigRepository` |
| `src/reinvention_ai_integration_hub/repositories/workflow_repository.py` | Defines an abstract repository protocol interface for workflow persistence operations. This file… | `WorkflowRepository` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__repositories.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
