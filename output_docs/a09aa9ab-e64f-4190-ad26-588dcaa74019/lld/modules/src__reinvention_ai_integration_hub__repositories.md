# Module — `src/reinvention_ai_integration_hub/repositories` (LLD)

The `src/reinvention_ai_integration_hub/repositories` module implements the repository pattern for the integration hub's persistence layer, isolating all CRUD operations behind abstract interfaces. It exposes five symbols in its public surface: `AgentRegistryRepository`, `TenantConfigRepository`, and the workflow-related trio of `WorkflowRepository`, `SQLAlchemyWorkflowRepository`, and `WorkflowORM`. These abstractions allow the application to swap between production PostgreSQL storage (via SQLAlchemy) and mock or JSON-backed implementations for testing, ensuring that domain logic elsewhere never directly couples to ORM concerns or database schemata.

This module exhibits zero fan-in and zero fan-out, which signals it sits at the persistence boundary with no other modules depending on it. Instead, it draws on five collaborators—`models.agent_registry`, `models.tenant_config`, `models.planning` for domain entities, plus `tenantconfig.database` and `tenantconfig.factory` for connection management—and translates between those domain types and storage representations. The `WorkflowORM` class handles SQLAlchemy mapping for workflow objects, while `SQLAlchemyWorkflowRepository` fulfills the abstract `WorkflowRepository` contract. Notably, the substrate lists no dependent modules, suggesting that higher-level service or orchestration layers may be locating these repositories through dependency injection rather than static imports, or that fan-in metrics are computed at a different granularity.

For a detailed file inventory and line-by-line responsibilities within this module, consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/repositories`.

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
| `src/reinvention_ai_integration_hub/repositories/__init__.py` | This file serves as the package initializer for the repositories module, organizing and exposing… | `agent_registry_repository`, `tenant_config_repository` |
| `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py` | This file provides a repository layer for managing agent registry operations, supporting both Pos… | `AgentRegistryRepository` |
| `src/reinvention_ai_integration_hub/repositories/sqlalchemy_workflow_repository.py` | Provides a SQLAlchemy-based repository implementation for persisting and retrieving Workflow doma… | `WorkflowORM`, `SQLAlchemyWorkflowRepository` |
| `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py` | Provides a repository interface for managing tenant configuration data, abstracting database oper… | `TenantConfigRepository` |
| `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py` | Provides a repository interface for managing tenant configuration data, abstracting database oper… | `TenantConfigRepository` |
| `src/reinvention_ai_integration_hub/repositories/workflow_repository.py` | Defines an abstract repository interface for persisting and retrieving Workflow objects from the… | `WorkflowRepository` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__repositories.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
