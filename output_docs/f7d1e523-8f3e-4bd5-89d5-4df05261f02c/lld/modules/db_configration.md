# Module — `db_configration` (LLD)

The `db_configration` module sits at the infrastructure foundation, providing database bootstrap and schema definition for a multi-tenant agent orchestration system. It exposes a ten-symbol public surface—including `ih_tenant_configs` and `agent_registry` table definitions, plus administrative functions like `create_database_if_not_exists`, `run_schema`, and `load_sample_data`—yet records zero fan-in and zero fan-out, signaling its nature as a standalone deployment artifact rather than a runtime dependency. The `setup_database.py` script loads environment configuration, provisions the PostgreSQL database if absent, applies the schema from `schema.sql`, and optionally seeds sample data; teams typically invoke this as a CLI utility during CI pipelines or local developer onboarding, not from application code.

Because no other modules depend on `db_configration` at compile or import time, any schema changes propagate through the database tier rather than through Python imports—a desirable decoupling that keeps schema evolution outside the application's dependency graph. The module defines tenant-specific caching and workflow settings in `ih_tenant_configs` alongside agent information with A2A protocol support in `agent_registry`, both backed by performance indexes; however, runtime queries against these tables will originate from service modules that connect via connection strings, not via direct Python imports from this directory. This zero-coupling footprint makes `db_configration` a pure leaf module in the DevOps sense, though its schema contract remains critical to any module that reads or writes tenant or agent metadata.

For the complete file inventory and per-file responsibilities within `db_configration`, consult the Codebase Guide entry for this module.

_Domain hint: `Multi-tenant agent registry / database infrastructure`_

## Responsibility

Provides database bootstrap and schema definition for a multi-tenant agent orchestration system. Contains the SQL schema defining `ih_tenant_configs` (tenant-specific configuration including caching and workflow settings) and `agent_registry` (agent information with A2A protocol support) tables along with performance indexes, plus a Python setup script that loads environment configuration, creates the PostgreSQL database if missing, applies the schema, and optionally seeds sample data. Operates as an isolated administrative/DevOps module with no runtime dependencies on other modules in the codebase; typically invoked as a standalone CLI utility during deployment or local development setup.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 10 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `ih_tenant_configs`
- `agent_registry`
- `load_env_file`
- `get_db_config`
- `check_dependencies`
- `test_connection`
- `create_database_if_not_exists`
- `run_schema`
- `load_sample_data`
- `main`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `db_configration/schema.sql` | Defines the database schema for a multi-tenant system with two main tables: ih_tenant_configs for… | `ih_tenant_configs`, `agent_registry` |
| `db_configration/setup_database.py` | This file orchestrates PostgreSQL database setup for a multi-tenant application, including enviro… | `load_env_file`, `get_db_config`, `check_dependencies`, … (+5) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/db_configration.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
