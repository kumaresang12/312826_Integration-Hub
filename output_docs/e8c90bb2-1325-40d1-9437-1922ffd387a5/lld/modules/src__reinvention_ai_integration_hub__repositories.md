# Module — `src/reinvention_ai_integration_hub/repositories` (LLD)

The `src/reinvention_ai_integration_hub/repositories` module isolates all persistence concerns behind a clean repository pattern, exposing five public symbols—`AgentRegistryRepository`, `TenantConfigRepository`, `WorkflowRepository`, `SQLAlchemyWorkflowRepository`, and `WorkflowORM`—that decouple domain logic from storage mechanics. It collaborates with `models.agent_registry`, `models.tenant_config`, and `models.planning` for entity definitions, while leaning on `tenantconfig.database` and `tenantconfig.factory` for connection pooling and session lifecycle. This layering ensures that consumers interact with domain objects without knowledge of JSON file fallbacks versus PostgreSQL persistence. The module's dual-mode support (mock files for development, SQLAlchemy for production) is a deliberate trade-off: it simplifies local iteration but introduces a branch that must be tested separately.

The public surface maintains a protocol-first design—`WorkflowRepository` declares the contract while `SQLAlchemyWorkflowRepository` delivers the concrete implementation—allowing test doubles or alternative backends to be introduced without modifying upstream callers. Zero fan-in from other modules signals that no sibling packages import these repositories directly; coupling flows through service layers or composition roots not yet visible in this slice. Zero fan-out equally suggests that the repositories live at a boundary, depending only on their immediate collaborators for models and tenant configuration infrastructure. For file-level details, including the `__init__.py` aggregation and each repository's CRUD methods, consult the Codebase Guide entry for this module.

_Domain hint: `AI agent integration hub — persistence layer for multi-tenant agent registry, tenant configuration, and workflow orchestration state`_

## Responsibility

Provides the data access layer for the integration hub, implementing repository patterns that abstract persistence for agent registry entries, tenant configurations, and workflow state. Supports dual-mode operation (mock JSON files or PostgreSQL/SQLAlchemy backends) and defines a `WorkflowRepository` protocol alongside a concrete `SQLAlchemyWorkflowRepository`. Encapsulates CRUD operations and filtering logic so higher-level services can access domain entities without coupling to storage details.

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
| `src/reinvention_ai_integration_hub/repositories/__init__.py` | This file serves as the package initializer for the repositories module, aggregating repository i… | `agent_registry_repository`, `tenant_config_repository` |
| `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py` | This file implements a repository pattern for managing agent registry data, providing CRUD operat… | `AgentRegistryRepository`, `_record_to_agent` |
| `src/reinvention_ai_integration_hub/repositories/sqlalchemy_workflow_repository.py` | Provides a SQLAlchemy-based repository implementation for persisting and retrieving Workflow obje… | `WorkflowORM`, `SQLAlchemyWorkflowRepository` |
| `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py` | This file implements a repository pattern for managing tenant configuration data, providing a cle… | `TenantConfigRepository` |
| `src/reinvention_ai_integration_hub/repositories/workflow_repository.py` | Defines the WorkflowRepository protocol interface for persisting and retrieving Workflow objects.… | `WorkflowRepository` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__repositories.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
