# Module — `src/reinvention_ai_integration_hub/tenantconfig` (LLD)

The `src/reinvention_ai_integration_hub/tenantconfig` module provides tenant configuration persistence and retrieval infrastructure for the integration hub, defining an abstract `DatabaseAdapter` interface with concrete implementations for AWS RDS PostgreSQL and a file-based mock adapter. Its public surface exposes ten symbols—including `AWSRDSPostgresAdapter`, `MockConfigAdapter`, `get_database_adapter`, and SQLAlchemy schema tables (`TenantConfigTable`, `AgentRegistryTable`)—offering a clean contract for higher-level services that need multi-tenant configuration management. The factory function `get_database_adapter` selects the appropriate adapter based on environment configuration, allowing deployments to swap persistence strategies without altering consuming code.

With zero fan-in and zero fan-out, this module is currently isolated in the dependency graph, operating as a self-contained infrastructure layer that has not yet been wired into the broader system. The single collaborator reference to `models.tenant_config` indicates a Pydantic model dependency for configuration shape, but no other modules currently depend on `tenantconfig` nor does it depend on any sibling modules. This isolation suggests either the module is under active development or its consumers exist outside the analyzed codebase boundary. The absence of degraded files and presence of a well-defined adapter abstraction position the module as a clean starting point for integrating tenant-scoped configuration into higher-level orchestration or API layers.

For a file-level breakdown of the six implementation files—including `adapter.py`, `aws_rds_postgres.py`, `factory.py`, and `mock_adapter.py`—consult the Codebase Guide entry for this module.

_Domain hint: `Multi-tenant configuration management / tenant onboarding infrastructure`_

## Responsibility

Provides tenant configuration persistence and retrieval for the integration hub. Defines an abstract `DatabaseAdapter` interface with concrete implementations for AWS RDS PostgreSQL (via SQLAlchemy ORM) and a file-based mock adapter for testing/development. Includes SQLAlchemy schema definitions (`TenantConfigTable`, `AgentRegistryTable`), session/connection management, and a factory function that selects the appropriate adapter based on environment configuration. The module is currently isolated in the dependency graph, suggesting it is a self-contained infrastructure layer intended to be consumed by higher-level services for multi-tenant configuration management.

## At a glance

| Dimension | Value |
|---|---|
| Files | 6 |
| Public surface | 10 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `DatabaseAdapter`
- `AWSRDSPostgresAdapter`
- `MockConfigAdapter`
- `get_database_adapter`
- `TenantConfigTable`
- `AgentRegistryTable`
- `get_db`
- `init_db`
- `SessionLocal`
- `Base`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/tenantconfig/__init__.py` | This file serves as the package initializer for the tenantconfig module, re-exporting key compone… | `adapter`, `aws_rds_postgres`, `database` |
| `src/reinvention_ai_integration_hub/tenantconfig/adapter.py` | Defines an abstract base class (DatabaseAdapter) that specifies the interface for database adapte… | `DatabaseAdapter` |
| `src/reinvention_ai_integration_hub/tenantconfig/aws_rds_postgres.py` | Implements an AWS RDS PostgreSQL adapter for tenant configuration storage and retrieval. This fil… | `AWSRDSPostgresAdapter` |
| `src/reinvention_ai_integration_hub/tenantconfig/database.py` | This file defines the database schema and connection management for tenant configurations and age… | `TenantConfigTable`, `AgentRegistryTable`, `get_db`, … (+3) |
| `src/reinvention_ai_integration_hub/tenantconfig/factory.py` | Factory module that provides a single function to instantiate and return the appropriate Database… | `get_database_adapter` |
| `src/reinvention_ai_integration_hub/tenantconfig/mock_adapter.py` | Implements a mock database adapter that reads and writes tenant configurations and agent registri… | `MockConfigAdapter` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__tenantconfig.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
