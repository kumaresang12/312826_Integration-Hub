# Module — `src/reinvention_ai_integration_hub/repositories`

_Domain hint: `AI agent integration hub — persistence layer for multi-tenant agent registry, tenant configuration, and workflow orchestration state`_

## Responsibility

Provides the data access layer for the integration hub, implementing repository patterns that abstract persistence for agent registry entries, tenant configurations, and workflow state. Supports dual-mode operation (mock JSON files or PostgreSQL/SQLAlchemy backends) and defines a `WorkflowRepository` protocol alongside a concrete `SQLAlchemyWorkflowRepository`. Encapsulates CRUD operations and filtering logic so higher-level services can access domain entities without coupling to storage details.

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
| `src/reinvention_ai_integration_hub/repositories/__init__.py` | This file serves as the package initializer for the repositories module, aggregating repository i… | `agent_registry_repository`, `tenant_config_repository` |
| `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py` | This file implements a repository pattern for managing agent registry data, providing CRUD operat… | `AgentRegistryRepository`, `_record_to_agent` |
| `src/reinvention_ai_integration_hub/repositories/sqlalchemy_workflow_repository.py` | Provides a SQLAlchemy-based repository implementation for persisting and retrieving Workflow obje… | `WorkflowORM`, `SQLAlchemyWorkflowRepository` |
| `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py` | This file implements a repository pattern for managing tenant configuration data, providing a cle… | `TenantConfigRepository` |
| `src/reinvention_ai_integration_hub/repositories/workflow_repository.py` | Defines the WorkflowRepository protocol interface for persisting and retrieving Workflow objects.… | `WorkflowRepository` |

---

See also: [Modules index](index.md) — every module in this run.
