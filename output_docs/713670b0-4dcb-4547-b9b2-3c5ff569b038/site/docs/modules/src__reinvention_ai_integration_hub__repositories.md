# Module — `src/reinvention_ai_integration_hub/repositories`

_Domain hint: `AI agent integration hub / multi-tenant workflow orchestration persistence`_

## Responsibility

Provides the data access layer for the integration hub, encapsulating persistence of agent registrations, tenant configurations, and workflow entities. Supports both mock/JSON-file storage and production database backends (PostgreSQL via direct queries and SQLAlchemy ORM), and defines a `WorkflowRepository` protocol to decouple storage implementations from callers. This module is currently isolated in the dependency graph but is intended to be consumed by service and orchestration layers needing CRUD on agents, tenants, and workflows.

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
| `src/reinvention_ai_integration_hub/repositories/__init__.py` | This file serves as the package initializer for the repositories module, exposing repository clas… | `AgentRegistryRepository`, `TenantConfigRepository` |
| `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py` | Provides a repository layer for managing agent registry operations, supporting both mock mode (JS… | `AgentRegistryRepository`, `_record_to_agent` |
| `src/reinvention_ai_integration_hub/repositories/sqlalchemy_workflow_repository.py` | Provides a SQLAlchemy-based repository implementation for persisting and retrieving Workflow obje… | `WorkflowORM`, `SQLAlchemyWorkflowRepository` |
| `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py` | This file implements a repository pattern for managing tenant configuration data, providing CRUD… | `TenantConfigRepository` |
| `src/reinvention_ai_integration_hub/repositories/workflow_repository.py` | Defines a protocol interface (WorkflowRepository) for persisting and retrieving Workflow objects.… | `WorkflowRepository` |

---

See also: [Modules index](index.md) — every module in this run.
