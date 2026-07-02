# Module — `src/reinvention_ai_integration_hub/tenantconfig` (LLD)

The `src/reinvention_ai_integration_hub/tenantconfig` module owns the tenant configuration persistence layer, exporting a `DatabaseAdapter` abstraction with two concrete implementations: `AWSRDSPostgresAdapter` (SQLAlchemy over AWS RDS) and `MockConfigAdapter` (file-based fixture for testing). Its public surface includes the adapter contract, a factory function `get_database_adapter` that selects the correct implementation from environment config, SQLAlchemy models `TenantConfigTable` and `AgentRegistryTable`, and session-management primitives (`get_db`, `init_db`, `SessionLocal`, `Base`). The single recorded collaborator—`models.tenant_config`—suggests the module depends on shared schema definitions housed elsewhere in the codebase, though the substrate shows zero fan-in and zero fan-out, indicating that either the dependency graph is incomplete or no upstream callers have yet been wired to consume this adapter.

This isolation is architecturally significant: the module functions as a prepared foundation rather than an actively integrated layer. The exported factory and adapter interface signal an intent to swap persistence backends without touching call sites, yet the absence of dependent modules means you won't find invocations by scanning import chains. When integrating tenant-config reads or writes into higher-level services, you'll rely on `get_database_adapter()` as the composition root for this subsystem. The dual-adapter design trades runtime polymorphism for testability—tests can inject `MockConfigAdapter` while production routes through RDS—but be aware that no module currently exercises this seam.

For a file-by-file breakdown of the six sources implementing the adapter pattern, ORM mappings, and mock fixtures, consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/tenantconfig`.

_Domain hint: `Multi-tenant SaaS configuration management / tenant provisioning`_

## Responsibility

Provides the tenant configuration persistence layer for the integration hub, defining an abstract `DatabaseAdapter` contract and concrete implementations for both AWS RDS PostgreSQL (via SQLAlchemy ORM) and a file-based mock used in testing/development. Includes SQLAlchemy models (`TenantConfigTable`, `AgentRegistryTable`), session management (`get_db`, `init_db`, `SessionLocal`, `Base`), and a factory (`get_database_adapter`) that selects the appropriate adapter based on environment configuration. This module appears to be isolated in the current dependency graph, exposing its adapter abstraction as the entry point for other modules that need to perform CRUD on tenant configs and agent registrations.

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
- `SessionLocal`
- `Base`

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__tenantconfig.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
