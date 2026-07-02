# Module — `src/reinvention_ai_integration_hub/repositories`

_Domain hint: `AI agent integration hub — persistence layer for multi-tenant agent orchestration and workflow management`_

## Responsibility

Provides the data access layer for the integration hub, encapsulating persistence logic for agent registry entries, tenant configurations, and workflow domain objects. It implements the repository pattern with support for PostgreSQL (via SQLAlchemy) and mock/JSON storage backends, and defines abstract interfaces (e.g., `WorkflowRepository`) that concrete implementations like `SQLAlchemyWorkflowRepository` fulfill. This module isolates CRUD operations, ORM mapping, and serialization concerns from the rest of the application.

## Public surface

- `AgentRegistryRepository`
- `TenantConfigRepository`
- `WorkflowRepository`
- `SQLAlchemyWorkflowRepository`
- `WorkflowORM`

## Collaborators

- `models.agent_registry`
- `models.tenant_config`
- `models.planning`
- `tenantconfig.database`
- `tenantconfig.factory`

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

See also: [Modules index](index.md) — every module in this run.
