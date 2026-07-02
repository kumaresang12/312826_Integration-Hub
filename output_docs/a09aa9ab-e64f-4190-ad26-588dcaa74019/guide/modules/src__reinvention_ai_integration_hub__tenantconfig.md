# Module — `src/reinvention_ai_integration_hub/tenantconfig`

_Domain hint: `Multi-tenant configuration management / tenant onboarding infrastructure`_

## Responsibility

Provides tenant configuration persistence and retrieval for the integration hub. Defines an abstract `DatabaseAdapter` interface with concrete implementations for AWS RDS PostgreSQL (via SQLAlchemy ORM) and a file-based mock adapter for testing/development. Includes SQLAlchemy schema definitions (`TenantConfigTable`, `AgentRegistryTable`), session/connection management, and a factory function that selects the appropriate adapter based on environment configuration. The module is currently isolated in the dependency graph, suggesting it is a self-contained infrastructure layer intended to be consumed by higher-level services for multi-tenant configuration management.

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

## Collaborators

- `models.tenant_config`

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

See also: [Modules index](index.md) — every module in this run.
