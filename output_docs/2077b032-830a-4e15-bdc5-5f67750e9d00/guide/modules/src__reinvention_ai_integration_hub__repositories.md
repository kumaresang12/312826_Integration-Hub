# Module — `src/reinvention_ai_integration_hub/repositories`

_Domain hint: `Data persistence / repository layer for an AI agent integration hub (multi-tenant agent registry, tenant configuration, and workflow orchestration state)`_

## Responsibility

Provides the data-access layer for the integration hub, implementing the repository pattern over domain entities (agent registry, tenant configuration, and workflows). It abstracts persistence concerns behind clean interfaces, supporting multiple backends: JSON-file mock mode and PostgreSQL for agents, pluggable adapters via a factory for tenant configs, and SQLAlchemy ORM for workflows. The `WorkflowRepository` protocol defines the contract for workflow storage, while concrete classes handle CRUD operations, filtering, and mapping between records and domain models.

## Public surface

- `AgentRegistryRepository`
- `TenantConfigRepository`
- `WorkflowRepository`
- `SQLAlchemyWorkflowRepository`
- `WorkflowORM`
- `_record_to_agent`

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
| `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py` | This file implements a repository pattern for managing tenant configuration data, providing a cle… | `TenantConfigRepository` |
| `src/reinvention_ai_integration_hub/repositories/workflow_repository.py` | Defines the WorkflowRepository protocol interface for persisting and retrieving Workflow objects.… | `WorkflowRepository` |

---

See also: [Modules index](index.md) — every module in this run.
