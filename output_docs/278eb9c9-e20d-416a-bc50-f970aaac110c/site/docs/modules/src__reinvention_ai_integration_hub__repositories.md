# Module — `src/reinvention_ai_integration_hub/repositories`

_Domain hint: `AI agent orchestration and multi-tenant integration platform persistence layer`_

## Responsibility

Provides the data access layer for the integration hub, encapsulating persistence operations for agent registries, tenant configurations, and workflows. It offers repository implementations backed by PostgreSQL (via SQLAlchemy and a `tenantconfig` database adapter) with fallback support for mock JSON file storage, and defines the `WorkflowRepository` protocol as an abstraction for workflow persistence. The module centralizes CRUD logic and ORM-to-domain-model translation, isolating higher-level business logic from database concerns.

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
| `src/reinvention_ai_integration_hub/repositories/__init__.py` | This file serves as the package initializer for the repositories module, which consolidates datab… | `AgentRegistryRepository`, `TenantConfigRepository` |
| `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py` | This file provides a repository implementation for managing agent registry data, supporting both… | `AgentRegistryRepository`, `_record_to_agent` |
| `src/reinvention_ai_integration_hub/repositories/sqlalchemy_workflow_repository.py` | This file implements a SQLAlchemy-based repository for persisting and retrieving Workflow domain… | `WorkflowORM`, `SQLAlchemyWorkflowRepository` |
| `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py` | This file implements a repository layer for managing tenant configuration data, providing CRUD op… | `TenantConfigRepository` |
| `src/reinvention_ai_integration_hub/repositories/workflow_repository.py` | Defines the WorkflowRepository protocol interface that establishes the contract for persistence o… | `WorkflowRepository` |

---

See also: [Modules index](index.md) — every module in this run.
