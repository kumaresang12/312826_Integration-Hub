# Module — `src/reinvention_ai_integration_hub/repositories` (LLD)

The `src/reinvention_ai_integration_hub/repositories` module serves as the persistence boundary for the integration hub, exposing five production-ready repository implementations (`AgentRegistryRepository`, `TenantConfigRepository`, `SQLAlchemyWorkflowRepository`) alongside the `WorkflowRepository` protocol and its ORM companion `WorkflowORM`. This layer translates between domain models in `models.agent_registry`, `models.tenant_config`, and `models.planning` and the underlying PostgreSQL schema managed by `tenantconfig.database` and `tenantconfig.factory`. Each repository encapsulates SQL dialect details and offers a dual-mode strategy: SQLAlchemy-backed persistence for production environments and optional JSON file fallback for testing or lightweight deployments.

The public surface maintains a clean protocol-driven design—`WorkflowRepository` defines the persistence contract in `workflow_repository.py` while `SQLAlchemyWorkflowRepository` provides the concrete implementation, ensuring that callers remain decoupled from SQLAlchemy internals. Despite zero fan-in and fan-out recorded in the current snapshot, the module's five collaborators position it as a pure data-access leaf: it calls outward to models and database utilities but exposes no internal dependencies. This isolation confines side-effect surfaces (database writes, schema migrations, connection pooling) to a single namespace, simplifying reasoning about transactional boundaries and connection lifecycle for architects tracing end-to-end request flows.

For a file-level breakdown of repository implementations and the protocol definitions, consult the Codebase Guide entry for `src/reinvention_ai_integration_hub/repositories`.

_Domain hint: `AI agent orchestration and multi-tenant integration platform persistence layer`_

## Responsibility

Provides the data access layer for the integration hub, encapsulating persistence operations for agent registries, tenant configurations, and workflows. It offers repository implementations backed by PostgreSQL (via SQLAlchemy and a `tenantconfig` database adapter) with fallback support for mock JSON file storage, and defines the `WorkflowRepository` protocol as an abstraction for workflow persistence. The module centralizes CRUD logic and ORM-to-domain-model translation, isolating higher-level business logic from database concerns.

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
| `src/reinvention_ai_integration_hub/repositories/__init__.py` | This file serves as the package initializer for the repositories module, which consolidates datab… | `AgentRegistryRepository`, `TenantConfigRepository` |
| `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py` | This file provides a repository implementation for managing agent registry data, supporting both… | `AgentRegistryRepository`, `_record_to_agent` |
| `src/reinvention_ai_integration_hub/repositories/sqlalchemy_workflow_repository.py` | This file implements a SQLAlchemy-based repository for persisting and retrieving Workflow domain… | `WorkflowORM`, `SQLAlchemyWorkflowRepository` |
| `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py` | This file implements a repository layer for managing tenant configuration data, providing CRUD op… | `TenantConfigRepository` |
| `src/reinvention_ai_integration_hub/repositories/workflow_repository.py` | Defines the WorkflowRepository protocol interface that establishes the contract for persistence o… | `WorkflowRepository` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__repositories.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
