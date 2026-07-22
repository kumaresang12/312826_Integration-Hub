# Module — `src/reinvention_ai_integration_hub/repositories` (LLD)

The `src/reinvention_ai_integration_hub/repositories` module implements the repository pattern over three domain entities: agent registry, tenant configuration, and workflows. It abstracts persistence behind protocol interfaces and provides multiple backend strategies—JSON-file mock storage and PostgreSQL for agents via `AgentRegistryRepository`, a pluggable adapter-factory pattern for tenant configs through `TenantConfigRepository`, and SQLAlchemy ORM for workflows in `SQLAlchemyWorkflowRepository`. This design isolates domain models (`models.agent_registry`, `models.tenant_config`, `models.planning`) from infrastructure concerns while allowing runtime selection of storage backends via `tenantconfig.factory` and `tenantconfig.database`.

The public surface exposes six symbols: three repository classes, the `WorkflowRepository` protocol, the `WorkflowORM` mapper, and a private converter `_record_to_agent`. Despite defining clear interfaces for the persistence layer, this module shows zero fan-in and zero fan-out in the dependency graph, indicating it has no recorded dependents within the analyzed codebase and no dependencies on sibling modules—only on domain models and tenant-config infrastructure. This suggests either the repositories are consumed dynamically (via dependency injection or runtime lookup) or the analysis scope excludes service-layer consumers. Prospective maintainers should verify whether composition roots outside the current scan boundary wire these repositories into application entry points.

For the complete file inventory and per-file purpose statements, consult the **Codebase Guide** entry for `repositories`, which enumerates all six implementation and protocol files in this module.

_Domain hint: `Data persistence / repository layer for an AI agent integration hub (multi-tenant agent registry, tenant configuration, and workflow orchestration state)`_

## Responsibility

Provides the data-access layer for the integration hub, implementing the repository pattern over domain entities (agent registry, tenant configuration, and workflows). It abstracts persistence concerns behind clean interfaces, supporting multiple backends: JSON-file mock mode and PostgreSQL for agents, pluggable adapters via a factory for tenant configs, and SQLAlchemy ORM for workflows. The `WorkflowRepository` protocol defines the contract for workflow storage, while concrete classes handle CRUD operations, filtering, and mapping between records and domain models.

## At a glance

| Dimension | Value |
|---|---|
| Files | 6 |
| Public surface | 6 symbol(s) |
| Collaborators | 5 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `AgentRegistryRepository`
- `TenantConfigRepository`
- `WorkflowRepository`
- `SQLAlchemyWorkflowRepository`
- `WorkflowORM`
- `_record_to_agent`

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__repositories.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
