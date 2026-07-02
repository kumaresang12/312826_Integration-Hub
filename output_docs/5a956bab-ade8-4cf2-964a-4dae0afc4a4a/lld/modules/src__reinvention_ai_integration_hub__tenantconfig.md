# Module — `src/reinvention_ai_integration_hub/tenantconfig` (LLD)

The `src/reinvention_ai_integration_hub/tenantconfig` module owns tenant and agent configuration persistence, exposing a `DatabaseAdapter` abstraction with concrete implementations for production (AWS RDS PostgreSQL via `AWSRDSPostgresAdapter`) and local development (JSON-file-based `MockConfigAdapter`). A factory function `get_database_adapter` selects the appropriate adapter at runtime based on environment signals, decoupling the rest of the system from storage topology. The public surface includes SQLAlchemy models `TenantConfigTable` and `AgentRegistryTable`, session utilities `get_db` and `init_db`, and the `Base` declarative base—ten exported symbols in total that form the hub's configuration data-access layer.

Despite a healthy public surface, this module shows zero fan-in and zero fan-out within the analysed codebase, suggesting it is either a newly introduced capability or an orphaned layer awaiting integration. The single collaborator reference to `models.tenant_config` hints at a Pydantic schema boundary, but no other modules currently import from `tenantconfig`, nor does it depend on sibling modules. This isolation means the adapter pattern and dual-implementation strategy remain latent; reviewers should verify whether upstream application logic has yet to wire the factory into request handlers or background jobs.

For a file-level breakdown of the six implementation units—including `adapter.py` (the abstract base), `aws_rds_postgres.py`, `mock_adapter.py`, `database.py` (models and session lifecycle), `factory.py`, and the package `__init__.py`—consult the **Codebase Guide** entry for this module.

_Domain hint: `Multi-tenant SaaS configuration management for an AI integration hub`_

## Responsibility

Provides tenant configuration persistence abstraction for the integration hub, defining a `DatabaseAdapter` interface and concrete implementations for AWS RDS PostgreSQL and local JSON-file-based mocking. Manages SQLAlchemy models (`TenantConfigTable`, `AgentRegistryTable`), session lifecycle, and exposes a factory (`get_database_adapter`) that selects the appropriate adapter based on environment configuration. This module appears isolated in the current dependency graph but is designed as the tenant/agent configuration data-access layer for the broader system.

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
- `Base`
- `SessionLocal`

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__tenantconfig.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
