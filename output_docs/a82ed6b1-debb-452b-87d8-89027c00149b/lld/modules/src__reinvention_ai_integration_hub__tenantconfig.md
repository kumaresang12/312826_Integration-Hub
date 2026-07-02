# Module — `src/reinvention_ai_integration_hub/tenantconfig` (LLD)

The `src/reinvention_ai_integration_hub/tenantconfig` module owns the persistence layer for tenant configuration and agent registry data in the AI integration hub. It defines an abstract `DatabaseAdapter` interface that enforces a uniform contract for CRUD operations, then provides two concrete implementations: `AWSRDSPostgresAdapter` (backed by SQLAlchemy ORM models `TenantConfigTable` and `AgentRegistryTable`) for production use against PostgreSQL, and `MockConfigAdapter` (file-based JSON) for isolated testing. The factory function `get_database_adapter` selects the implementation at runtime by reading the `DATABASE_ADAPTER_TYPE` environment variable, decoupling callers from storage details and enabling clean swaps between backends without changing upstream code.

The public surface exports both the abstract interface and all concrete adapters, plus SQLAlchemy session primitives (`SessionLocal`, `engine`, `Base`) and database lifecycle helpers (`init_db`, `get_db`). However, the substrate shows zero fan-in and zero fan-out—no statically tracked modules import this one, and it imports nothing beyond the ORM models collaborator `models.tenant_config`. This topology suggests the module is consumed via dynamic lookup (environment-driven factory) or runtime configuration injection rather than compile-time imports, which can obscure call chains during code navigation and complicate static analysis of the dependency graph.

For a detailed file-by-file breakdown of the six source files in this module—including `adapter.py`, `aws_rds_postgres.py`, `database.py`, `factory.py`, and `mock_adapter.py`—consult the Codebase Guide entry for `tenantconfig`.

_Domain hint: `Multi-tenant configuration management / tenant onboarding for an AI integration platform`_

## Responsibility

Provides the tenant configuration persistence layer for the integration hub, defining an abstract `DatabaseAdapter` interface for CRUD operations on tenant configs and offering multiple implementations: an AWS RDS PostgreSQL adapter (`AWSRDSPostgresAdapter`) backed by SQLAlchemy ORM models (`TenantConfigTable`, `AgentRegistryTable`), and a JSON-file-based `MockConfigAdapter` for testing. A factory function (`get_database_adapter`) selects the appropriate implementation based on the `DATABASE_ADAPTER_TYPE` environment variable, enabling swap-in of storage backends without changing callers. The graph indicates this module is currently isolated (no tracked fan-in/out), suggesting it is consumed dynamically or via runtime configuration rather than static imports.

## At a glance

| Dimension | Value |
|---|---|
| Files | 6 |
| Public surface | 11 symbol(s) |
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
- `Base`
- `SessionLocal`
- `engine`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/tenantconfig/__init__.py` | This is the tenantconfig package initializer that consolidates and re-exports tenant configuratio… | `adapter`, `aws_rds_postgres`, `database` |
| `src/reinvention_ai_integration_hub/tenantconfig/adapter.py` | Defines an abstract base class (DatabaseAdapter) that specifies the interface for database adapte… | `DatabaseAdapter` |
| `src/reinvention_ai_integration_hub/tenantconfig/aws_rds_postgres.py` | Provides an AWS RDS PostgreSQL implementation of the DatabaseAdapter interface for managing tenan… | `AWSRDSPostgresAdapter` |
| `src/reinvention_ai_integration_hub/tenantconfig/database.py` | Defines SQLAlchemy ORM models and database session management for tenant configuration and agent… | `TenantConfigTable`, `AgentRegistryTable`, `get_db`, … (+4) |
| `src/reinvention_ai_integration_hub/tenantconfig/factory.py` | This file provides a factory function for creating database adapter instances based on environmen… | `get_database_adapter` |
| `src/reinvention_ai_integration_hub/tenantconfig/mock_adapter.py` | Provides a mock implementation of the DatabaseAdapter interface that reads and writes tenant conf… | `MockConfigAdapter` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__tenantconfig.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
