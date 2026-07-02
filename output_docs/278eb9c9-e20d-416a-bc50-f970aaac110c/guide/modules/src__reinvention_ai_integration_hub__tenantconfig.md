# Module — `src/reinvention_ai_integration_hub/tenantconfig`

_Domain hint: `Multi-tenant configuration management / persistence for an AI integration hub`_

## Responsibility

Provides the tenant configuration persistence layer for the integration hub, defining a `DatabaseAdapter` abstract interface with CRUD operations over tenant configs and offering two implementations: an `AWSRDSPostgresAdapter` backed by SQLAlchemy models (`TenantConfigTable`, `AgentRegistryTable`) against AWS RDS PostgreSQL, and a `MockConfigAdapter` using local JSON files for tests/dev. A `get_database_adapter` factory selects the appropriate implementation based on environment configuration, and the `database` module manages SQLAlchemy session lifecycle (`get_db`, `init_db`).

## Public surface

- `DatabaseAdapter`
- `AWSRDSPostgresAdapter`
- `MockConfigAdapter`
- `get_database_adapter`
- `TenantConfigTable`
- `AgentRegistryTable`
- `get_db`
- `init_db`

## Collaborators

- `models.tenant_config`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/tenantconfig/__init__.py` | This file serves as the package initializer for the tenantconfig module, exposing the main compon… | `adapter`, `aws_rds_postgres`, `database` |
| `src/reinvention_ai_integration_hub/tenantconfig/adapter.py` | Defines an abstract base class (DatabaseAdapter) that specifies the interface for database adapte… | `DatabaseAdapter` |
| `src/reinvention_ai_integration_hub/tenantconfig/aws_rds_postgres.py` | This file implements an AWS RDS PostgreSQL adapter for tenant configuration management, providing… | `AWSRDSPostgresAdapter` |
| `src/reinvention_ai_integration_hub/tenantconfig/database.py` | Defines SQLAlchemy ORM models and database utilities for tenant configuration and agent registry… | `TenantConfigTable`, `AgentRegistryTable`, `get_db`, … (+1) |
| `src/reinvention_ai_integration_hub/tenantconfig/factory.py` | This file provides a factory function that creates and returns the appropriate database adapter i… | `get_database_adapter` |
| `src/reinvention_ai_integration_hub/tenantconfig/mock_adapter.py` | Provides a mock implementation of the DatabaseAdapter interface that reads and writes tenant conf… | `MockConfigAdapter` |

---

See also: [Modules index](index.md) — every module in this run.
