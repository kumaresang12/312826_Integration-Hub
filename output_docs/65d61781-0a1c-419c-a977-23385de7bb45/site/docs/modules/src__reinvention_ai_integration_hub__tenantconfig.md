# Module — `src/reinvention_ai_integration_hub/tenantconfig`

_Domain hint: `Multi-tenant SaaS configuration management for an AI integration hub`_

## Responsibility

Provides tenant configuration persistence abstraction for the integration hub, defining a `DatabaseAdapter` interface and concrete implementations for AWS RDS PostgreSQL and local JSON-file-based mocking. Manages SQLAlchemy models (`TenantConfigTable`, `AgentRegistryTable`), session lifecycle, and exposes a factory (`get_database_adapter`) that selects the appropriate adapter based on environment configuration. This module appears isolated in the current dependency graph but is designed as the tenant/agent configuration data-access layer for the broader system.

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

## Collaborators

- `models.tenant_config`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/tenantconfig/__init__.py` | This file serves as the package initializer for the tenantconfig module, exposing the tenant conf… | — |
| `src/reinvention_ai_integration_hub/tenantconfig/adapter.py` | This file defines an abstract base class (DatabaseAdapter) that specifies the interface for datab… | `DatabaseAdapter` |
| `src/reinvention_ai_integration_hub/tenantconfig/aws_rds_postgres.py` | This file implements an AWS RDS PostgreSQL adapter for tenant configuration management. It provid… | `AWSRDSPostgresAdapter` |
| `src/reinvention_ai_integration_hub/tenantconfig/database.py` | Defines SQLAlchemy database models and session management for tenant configuration and agent regi… | `TenantConfigTable`, `AgentRegistryTable`, `get_db`, … (+3) |
| `src/reinvention_ai_integration_hub/tenantconfig/factory.py` | This file provides a factory function for creating database adapter instances based on environmen… | `get_database_adapter` |
| `src/reinvention_ai_integration_hub/tenantconfig/mock_adapter.py` | Provides a mock implementation of the DatabaseAdapter interface that reads and writes tenant conf… | `MockConfigAdapter` |

---

See also: [Modules index](index.md) — every module in this run.
