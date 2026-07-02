# Module — `src/reinvention_ai_integration_hub/repositories` (LLD)

The `src/reinvention_ai_integration_hub/repositories` module provides the data access layer for agent registrations, tenant configurations, and workflow entities, exposing five primary symbols: `AgentRegistryRepository`, `TenantConfigRepository`, `WorkflowRepository`, `SQLAlchemyWorkflowRepository`, and `WorkflowORM`. It consumes domain models (`models.agent_registry`, `models.tenant_config`, `models.planning`) and tenant configuration infrastructure (`tenantconfig.database`, `tenantconfig.factory`) but currently exhibits zero fan-in and zero fan-out in the module dependency graph—meaning no other module yet imports from `repositories/__init__.py` at the module level. This isolation suggests the layer is scaffolded but not yet wired into service or orchestration callers that will drive CRUD operations.

The public surface reflects a dual-backend strategy: repositories support both mock JSON-file storage for testing and SQLAlchemy-backed PostgreSQL persistence for production. The `WorkflowRepository` protocol decouples storage implementations from consumers, allowing `SQLAlchemyWorkflowRepository` to be swapped transparently. The `WorkflowORM` class bridges ORM concerns for workflow entities. The absence of dependent modules indicates that service-layer consumers (which would logically depend on this module) are either not yet implemented or are importing repository classes through relative imports rather than through the module's composition root, a pattern that would bypass the dependency graph and weaken discoverability.

For a detailed file-by-file breakdown of `agent_registry_repository.py`, `sqlalchemy_workflow_repository.py`, `tenant_config_repository.py`, `workflow_repository.py`, and the package initializer, consult the Codebase Guide entry for this module.

_Domain hint: `AI agent integration hub / multi-tenant workflow orchestration persistence`_

## Responsibility

Provides the data access layer for the integration hub, encapsulating persistence of agent registrations, tenant configurations, and workflow entities. Supports both mock/JSON-file storage and production database backends (PostgreSQL via direct queries and SQLAlchemy ORM), and defines a `WorkflowRepository` protocol to decouple storage implementations from callers. This module is currently isolated in the dependency graph but is intended to be consumed by service and orchestration layers needing CRUD on agents, tenants, and workflows.

## At a glance

| Dimension | Value |
|---|---|
| Files | 5 |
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
| `src/reinvention_ai_integration_hub/repositories/__init__.py` | This file serves as the package initializer for the repositories module, exposing repository clas… | `AgentRegistryRepository`, `TenantConfigRepository` |
| `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py` | Provides a repository layer for managing agent registry operations, supporting both mock mode (JS… | `AgentRegistryRepository`, `_record_to_agent` |
| `src/reinvention_ai_integration_hub/repositories/sqlalchemy_workflow_repository.py` | Provides a SQLAlchemy-based repository implementation for persisting and retrieving Workflow obje… | `WorkflowORM`, `SQLAlchemyWorkflowRepository` |
| `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py` | This file implements a repository pattern for managing tenant configuration data, providing CRUD… | `TenantConfigRepository` |
| `src/reinvention_ai_integration_hub/repositories/workflow_repository.py` | Defines a protocol interface (WorkflowRepository) for persisting and retrieving Workflow objects.… | `WorkflowRepository` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__repositories.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
