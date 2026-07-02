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
| `src/reinvention_ai_integration_hub/repositories/__init__.py` | This file serves as the package initializer for the repositories module, exposing the core reposi… | `AgentRegistryRepository`, `TenantConfigRepository` |
| `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py` | This file implements the AgentRegistryRepository, a data access layer that manages agent registry… | `AgentRegistryRepository`, `_record_to_agent` |
| `src/reinvention_ai_integration_hub/repositories/sqlalchemy_workflow_repository.py` | Provides a SQLAlchemy-based repository implementation for persisting and retrieving Workflow obje… | `WorkflowORM`, `SQLAlchemyWorkflowRepository` |
| `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py` | This file provides a repository layer for tenant configuration data access operations. It wraps a… | `TenantConfigRepository` |
| `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py` | This file provides a repository layer for tenant configuration data access operations. It wraps a… | `TenantConfigRepository` |
| `src/reinvention_ai_integration_hub/repositories/workflow_repository.py` | Defines an abstract repository protocol interface for workflow persistence operations. This file… | `WorkflowRepository` |

---

See also: [Modules index](index.md) — every module in this run.
