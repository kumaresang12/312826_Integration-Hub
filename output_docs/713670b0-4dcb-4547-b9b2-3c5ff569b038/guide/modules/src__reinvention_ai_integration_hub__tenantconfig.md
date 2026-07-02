# Module — `src/reinvention_ai_integration_hub/tenantconfig`

_Domain hint: `Multi-tenant SaaS configuration management / tenant provisioning`_

## Responsibility

Provides the tenant configuration persistence layer for the integration hub, defining an abstract `DatabaseAdapter` contract and concrete implementations for both AWS RDS PostgreSQL (via SQLAlchemy ORM) and a file-based mock used in testing/development. Includes SQLAlchemy models (`TenantConfigTable`, `AgentRegistryTable`), session management (`get_db`, `init_db`, `SessionLocal`, `Base`), and a factory (`get_database_adapter`) that selects the appropriate adapter based on environment configuration. This module appears to be isolated in the current dependency graph, exposing its adapter abstraction as the entry point for other modules that need to perform CRUD on tenant configs and agent registrations.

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
| `src/reinvention_ai_integration_hub/tenantconfig/__init__.py` | This file serves as the package initializer for the tenantconfig module, which handles tenant con… | `adapter`, `aws_rds_postgres`, `database` |
| `src/reinvention_ai_integration_hub/tenantconfig/adapter.py` | Defines an abstract base class (DatabaseAdapter) that establishes the interface contract for data… | `DatabaseAdapter` |
| `src/reinvention_ai_integration_hub/tenantconfig/aws_rds_postgres.py` | Implements an AWS RDS PostgreSQL adapter for managing tenant configurations, providing CRUD opera… | `AWSRDSPostgresAdapter` |
| `src/reinvention_ai_integration_hub/tenantconfig/database.py` | This file defines the database layer for tenant configuration and agent registry management. It p… | `TenantConfigTable`, `AgentRegistryTable`, `get_db`, … (+3) |
| `src/reinvention_ai_integration_hub/tenantconfig/factory.py` | This file implements a factory pattern for creating database adapter instances. It determines whi… | `get_database_adapter` |
| `src/reinvention_ai_integration_hub/tenantconfig/mock_adapter.py` | Provides a mock implementation of the tenant configuration database adapter that reads and writes… | `MockConfigAdapter` |

---

See also: [Modules index](index.md) — every module in this run.
