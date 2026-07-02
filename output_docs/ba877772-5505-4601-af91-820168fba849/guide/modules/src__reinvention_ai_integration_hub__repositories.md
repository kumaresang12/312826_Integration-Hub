# Module — `src/reinvention_ai_integration_hub/repositories`

_Domain hint: `AI agent orchestration / multi-tenant integration hub persistence`_

## Responsibility

Provides the data access layer for the integration hub, encapsulating persistence operations for agent registry entries, tenant configurations, and workflows. It abstracts storage backends behind repository classes — supporting PostgreSQL via SQLAlchemy and a database adapter pattern, as well as a JSON-file mock mode for development — and defines a `WorkflowRepository` protocol that concrete implementations (e.g. `SQLAlchemyWorkflowRepository`) fulfill.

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
| `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py` | This file provides a repository interface for managing tenant configuration data, abstracting CRU… | `TenantConfigRepository` |
| `src/reinvention_ai_integration_hub/repositories/workflow_repository.py` | Defines an abstract repository protocol interface for workflow persistence operations. This file… | `WorkflowRepository` |

---

See also: [Modules index](index.md) — every module in this run.
