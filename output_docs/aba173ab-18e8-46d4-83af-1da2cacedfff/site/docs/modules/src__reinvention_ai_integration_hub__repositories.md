# Module — `src/reinvention_ai_integration_hub/repositories`

_Domain hint: `Multi-tenant AI agent integration and workflow orchestration persistence`_

## Responsibility

Provides the data access layer for the integration hub, encapsulating persistence operations for agent registry entries, tenant configurations, and workflows. Supports multiple storage backends including PostgreSQL (via SQLAlchemy and a database adapter factory) and mock JSON file storage for agents. Defines an abstract `WorkflowRepository` protocol with a concrete SQLAlchemy implementation, and exposes CRUD-style methods for querying agents by ID, tenant, type, provider, and tags, managing lifecycle activation, and creating/updating tenant configs. This module is currently isolated in the dependency graph but is designed as the persistence boundary between domain models and storage infrastructure.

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
| `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py` | Provides a repository layer for managing agent registry data, supporting both PostgreSQL database… | `AgentRegistryRepository`, `_record_to_agent` |
| `src/reinvention_ai_integration_hub/repositories/sqlalchemy_workflow_repository.py` | Implements a PostgreSQL-backed repository for persisting and retrieving Workflow objects using SQ… | `WorkflowORM`, `SQLAlchemyWorkflowRepository` |
| `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py` | This file implements a repository pattern for tenant configuration management, providing an abstr… | `TenantConfigRepository` |
| `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py` | This file implements a repository pattern for tenant configuration management, providing an abstr… | `TenantConfigRepository` |
| `src/reinvention_ai_integration_hub/repositories/workflow_repository.py` | Defines the abstract repository interface (protocol) for workflow persistence operations. This fi… | `WorkflowRepository` |

---

See also: [Modules index](index.md) — every module in this run.
