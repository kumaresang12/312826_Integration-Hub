# Module — `src/reinvention_ai_integration_hub/tenantconfig` (LLD)

The `src/reinvention_ai_integration_hub/tenantconfig` module owns the tenant configuration persistence layer for the AI integration hub, exposing a clean `DatabaseAdapter` abstract interface that decouples the rest of the system from storage implementation details. Its public surface exports the adapter interface, two concrete implementations (`AWSRDSPostgresAdapter` for production RDS PostgreSQL via SQLAlchemy, `MockConfigAdapter` for local JSON-backed dev/test scenarios), a `get_database_adapter` factory that selects the appropriate backend, and the ORM models `TenantConfigTable` and `AgentRegistryTable` along with session helpers `get_db` and `init_db`. Zero fan-in and zero fan-out indicate this module is a leaf in the dependency graph—other parts of the system depend on it, but it relies only on the external `models.tenant_config` collaborator for domain objects rather than any internal modules.

The adapter abstraction means upstream callers never couple directly to SQLAlchemy or file I/O; they interact exclusively with `DatabaseAdapter` methods for CRUD operations over tenant configs. The factory's environment-driven selection (`aws_rds_postgres.py` vs. `mock_adapter.py`) allows seamless switching between PostgreSQL in production and lightweight JSON files during tests, which reduces the side-effect surface during validation runs. The `database.py` module consolidates all SQLAlchemy engine and session lifecycle concerns (`init_db`, `get_db`), keeping that complexity out of the adapter implementations themselves.

For a complete file-level manifest and purpose statements within this module, consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/tenantconfig`.

_Domain hint: `Multi-tenant configuration management / persistence for an AI integration hub`_

## Responsibility

Provides the tenant configuration persistence layer for the integration hub, defining a `DatabaseAdapter` abstract interface with CRUD operations over tenant configs and offering two implementations: an `AWSRDSPostgresAdapter` backed by SQLAlchemy models (`TenantConfigTable`, `AgentRegistryTable`) against AWS RDS PostgreSQL, and a `MockConfigAdapter` using local JSON files for tests/dev. A `get_database_adapter` factory selects the appropriate implementation based on environment configuration, and the `database` module manages SQLAlchemy session lifecycle (`get_db`, `init_db`).

## At a glance

| Dimension | Value |
|---|---|
| Files | 6 |
| Public surface | 8 symbol(s) |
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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__tenantconfig.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
