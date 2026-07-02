# Module — `src/reinvention_ai_integration_hub/repositories` (LLD)

The `src/reinvention_ai_integration_hub/repositories` module serves as the persistence boundary for the integration hub, exposing five public symbols: `AgentRegistryRepository`, `TenantConfigRepository`, `WorkflowRepository`, `SQLAlchemyWorkflowRepository`, and `WorkflowORM`. It abstracts storage operations for agent registry entries, tenant configurations, and workflows behind CRUD-style interfaces that support multiple backends—PostgreSQL via SQLAlchemy and mock JSON file storage for agents. The module collaborates with five domain model packages (`models.agent_registry`, `models.tenant_config`, `models.planning`) and infrastructure components (`tenantconfig.database`, `tenantconfig.factory`) to translate domain entities into persistent representations. Notably, `WorkflowRepository` is defined as a protocol with a concrete `SQLAlchemyWorkflowRepository` implementation, establishing a clear substitution boundary for testing or alternate storage engines.

The substrate reveals zero fan-in and zero fan-out, indicating this module is currently isolated in the dependency graph—no other modules import its repositories, which suggests either the data access layer is being integrated into the system or consumers are bypassing it. The public surface includes lifecycle methods for activating agents, querying by tenant/type/provider/tags, and creating/updating tenant configs, all of which imply this module was designed to centralize persistence logic rather than scatter it across service or application layers. Six files implement these responsibilities, including `agent_registry_repository.py`, `sqlalchemy_workflow_repository.py`, and `workflow_repository.py`.

For file-level detail on this module's implementation, consult the Codebase Guide entry for `src/reinvention_ai_integration_hub/repositories`, which enumerates all six constituent files and their individual purposes.

_Domain hint: `Multi-tenant AI agent integration and workflow orchestration persistence`_

## Responsibility

Provides the data access layer for the integration hub, encapsulating persistence operations for agent registry entries, tenant configurations, and workflows. Supports multiple storage backends including PostgreSQL (via SQLAlchemy and a database adapter factory) and mock JSON file storage for agents. Defines an abstract `WorkflowRepository` protocol with a concrete SQLAlchemy implementation, and exposes CRUD-style methods for querying agents by ID, tenant, type, provider, and tags, managing lifecycle activation, and creating/updating tenant configs. This module is currently isolated in the dependency graph but is designed as the persistence boundary between domain models and storage infrastructure.

## At a glance

| Dimension | Value |
|---|---|
| Files | 6 |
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
| `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py` | Provides a repository layer for managing agent registry data, supporting both PostgreSQL database… | `AgentRegistryRepository`, `_record_to_agent` |
| `src/reinvention_ai_integration_hub/repositories/sqlalchemy_workflow_repository.py` | Implements a PostgreSQL-backed repository for persisting and retrieving Workflow objects using SQ… | `WorkflowORM`, `SQLAlchemyWorkflowRepository` |
| `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py` | This file implements a repository pattern for tenant configuration management, providing an abstr… | `TenantConfigRepository` |
| `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py` | This file implements a repository pattern for tenant configuration management, providing an abstr… | `TenantConfigRepository` |
| `src/reinvention_ai_integration_hub/repositories/workflow_repository.py` | Defines the abstract repository interface (protocol) for workflow persistence operations. This fi… | `WorkflowRepository` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__repositories.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
