# Module — `src/reinvention_ai_integration_hub/tenantconfig`

_Domain hint: `Multi-tenant SaaS configuration management / tenant onboarding for an AI integration platform`_

## Responsibility

Provides tenant configuration persistence for the integration hub, defining an abstract `DatabaseAdapter` interface and concrete implementations for AWS RDS PostgreSQL (production) and JSON-file-backed storage (testing/development). Manages SQLAlchemy ORM models (`TenantConfigTable`, `AgentRegistryTable`), session lifecycle, and exposes a factory that selects the appropriate adapter based on environment configuration. Handles CRUD operations for tenant configs and agent registry entries with JSON serialization and backwards compatibility handling.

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

## Collaborators

- `models.tenant_config`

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

See also: [Modules index](index.md) — every module in this run.
