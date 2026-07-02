# Module — `db_configration` (LLD)

The `db_configration` module sits isolated in the dependency graph with zero fan-in and zero fan-out, functioning strictly as a one-shot bootstrap utility for the Integration Hub PostgreSQL database. Its public surface exposes ten symbols—`ih_tenant_configs`, `agent_registry`, `load_env_file`, `get_db_config`, `check_dependencies`, `test_connection`, `create_database_if_not_exists`, `run_schema`, `load_sample_data`, and `main`—none of which are imported by other modules, confirming that this is an administrative composition root invoked manually during environment provisioning rather than integrated into the runtime application graph.

The module defines the schema for two tables—`ih_tenant_configs` and `agent_registry`—and orchestrates the full provisioning workflow: loading environment configuration, verifying PostgreSQL dependencies, creating the database if absent, applying `schema.sql`, and optionally seeding sample data from JSON files. With no dependency modules and no dependent modules, it operates as a leaf in both directions, making it straightforward to reason about in isolation but also signaling that any schema evolution here must be synchronized with consuming code elsewhere in the codebase through out-of-band coordination.

For the files that implement this bootstrap logic and the SQL schema they apply, see the Codebase Guide entry for `db_configration`.

_Domain hint: `Integration Hub — database provisioning and tenant/agent registry infrastructure`_

## Responsibility

Provisions and initializes the Integration Hub PostgreSQL database. Defines the schema for tenant configuration (`ih_tenant_configs`) and agent registry (`agent_registry`) tables, and provides a standalone setup script that loads environment configuration, verifies dependencies, creates the database if absent, applies the schema, and optionally seeds sample data from JSON files. This module is isolated in the dependency graph and functions as a one-shot bootstrap/administrative utility rather than a runtime dependency of other modules.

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
| `db_configration/schema.sql` | Defines the Integration Hub database schema with two tables: ih_tenant_configs for tenant-specifi… | `ih_tenant_configs`, `agent_registry` |
| `db_configration/setup_database.py` | This file is responsible for setting up a PostgreSQL database for the application. It loads confi… | `load_env_file`, `get_db_config`, `check_dependencies`, … (+5) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/db_configration.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
