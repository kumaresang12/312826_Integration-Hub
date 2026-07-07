# Module — `src/reinvention_ai_integration_hub/tenantconfig` (LLD)

The `src/reinvention_ai_integration_hub/tenantconfig` module owns tenant configuration persistence for the AI integration hub, exposing a polymorphic adapter interface that shields consumers from the choice between AWS RDS PostgreSQL in production and JSON-file-backed storage for local development. Its public surface consists of ten symbols: the abstract `DatabaseAdapter` and two concrete implementations (`AWSRDSPostgresAdapter`, `MockConfigAdapter`), SQLAlchemy ORM entities (`TenantConfigTable`, `AgentRegistryTable`, `Base`, `SessionLocal`), database lifecycle helpers (`get_db`, `init_db`), and a factory function `get_database_adapter` that selects the appropriate backend from environment variables. This design isolates the side-effect surface—file I/O in the mock, PostgreSQL connections in production—behind a single abstraction, allowing upstream modules to remain agnostic to deployment context.

Notably, this module has zero fan-in and zero fan-out within the codebase; it depends on no other internal modules and no internal modules depend on it directly, though it does reference the external `models.tenant_config` collaborator for schema definitions. This suggests it may serve as a leaf module or that its consumers lie outside the current repository boundary, perhaps in a microservices layer or Lambda handlers that import it as a library. The absence of degraded files and a well-defined public surface indicate stable, maintainable design.

For a complete file listing and per-file responsibilities within `src/reinvention_ai_integration_hub/tenantconfig`, consult the **Codebase Guide** entry for this module.

_Domain hint: `Multi-tenant SaaS configuration management / tenant onboarding for an AI integration platform`_

## Responsibility

Provides tenant configuration persistence for the integration hub, defining an abstract `DatabaseAdapter` interface and concrete implementations for AWS RDS PostgreSQL (production) and JSON-file-backed storage (testing/development). Manages SQLAlchemy ORM models (`TenantConfigTable`, `AgentRegistryTable`), session lifecycle, and exposes a factory that selects the appropriate adapter based on environment configuration. Handles CRUD operations for tenant configs and agent registry entries with JSON serialization and backwards compatibility handling.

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
- `TenantConfigTable`
- `AgentRegistryTable`
- `get_db`
- `init_db`
- `SessionLocal`
- `Base`
- `get_database_adapter`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/tenantconfig/__init__.py` | This file serves as the package initializer for the tenantconfig module, aggregating and re-expor… | `adapter`, `aws_rds_postgres`, `database` |
| `src/reinvention_ai_integration_hub/tenantconfig/adapter.py` | Defines an abstract base class (DatabaseAdapter) that specifies the interface for database adapte… | `DatabaseAdapter` |
| `src/reinvention_ai_integration_hub/tenantconfig/aws_rds_postgres.py` | Implements AWS RDS PostgreSQL adapter for tenant configuration management, providing database ope… | `AWSRDSPostgresAdapter` |
| `src/reinvention_ai_integration_hub/tenantconfig/database.py` | This file defines the database schema and session management for tenant configurations and agent… | `TenantConfigTable`, `AgentRegistryTable`, `get_db`, … (+3) |
| `src/reinvention_ai_integration_hub/tenantconfig/factory.py` | This file provides a factory function for creating database adapter instances based on environmen… | `get_database_adapter` |
| `src/reinvention_ai_integration_hub/tenantconfig/mock_adapter.py` | Provides a mock implementation of the DatabaseAdapter interface that reads and writes tenant conf… | `MockConfigAdapter` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__tenantconfig.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
