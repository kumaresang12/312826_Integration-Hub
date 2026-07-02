# Module — `src/reinvention_ai_integration_hub/tenantconfig`

_Domain hint: `Multi-tenant configuration management / tenant onboarding for an AI integration platform`_

## Responsibility

Provides the tenant configuration persistence layer for the integration hub, defining an abstract `DatabaseAdapter` interface for CRUD operations on tenant configs and offering multiple implementations: an AWS RDS PostgreSQL adapter (`AWSRDSPostgresAdapter`) backed by SQLAlchemy ORM models (`TenantConfigTable`, `AgentRegistryTable`), and a JSON-file-based `MockConfigAdapter` for testing. A factory function (`get_database_adapter`) selects the appropriate implementation based on the `DATABASE_ADAPTER_TYPE` environment variable, enabling swap-in of storage backends without changing callers. The graph indicates this module is currently isolated (no tracked fan-in/out), suggesting it is consumed dynamically or via runtime configuration rather than static imports.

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

## Collaborators

- `models.tenant_config`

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

See also: [Modules index](index.md) — every module in this run.
