# Module — `db_configration` (LLD)

The `db_configration` module is a standalone provisioning utility responsible for initializing the PostgreSQL database that backs the agent registry system. It exports a ten-symbol public surface—including `ih_tenant_configs`, `agent_registry`, `create_database_if_not_exists`, `run_schema`, and `load_sample_data`—but records zero fan-in and zero fan-out, indicating that no other module in the analyzed graph imports from it or is imported by it. This isolation is typical of setup scripts intended to run once during deployment rather than serve as a library within the runtime dependency tree.

Inside `setup_database.py`, the `main` orchestrator calls `get_db_config`, `check_dependencies`, `test_connection`, and the schema-execution functions in sequence to create the database if absent, apply the DDL from `schema.sql`, and seed initial JSON-sourced configuration rows. The schema defines two tables—`ih_tenant_configs` for per-tenant metadata and `agent_registry` for agent identity records—with their supporting indexes. Because this module sits outside the application's composition root and has no reverse dependencies, engineers modifying tenant provisioning logic can do so without triggering cascading integration tests in the runtime codebase.

For a file-level breakdown of `schema.sql` and `setup_database.py`, consult the **Codebase Guide** entry for `db_configration`.

_Domain hint: `Multi-tenant database provisioning / infrastructure setup for an agent registry system`_

## Responsibility

Provides database initialization and schema definition for a multi-tenant agent system. Contains the SQL schema defining `ih_tenant_configs` and `agent_registry` tables with their indexes, and a Python setup utility that bootstraps a PostgreSQL database — creating it if missing, executing schema DDL, and loading sample configuration data from JSON. This module is isolated (no fan-in/fan-out in the graph), functioning as a standalone provisioning/setup step run outside the main application flow.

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
| `db_configration/schema.sql` | This SQL schema file defines the database structure for a multi-tenant system. It creates two mai… | `ih_tenant_configs`, `agent_registry` |
| `db_configration/setup_database.py` | This file is a database setup utility script that orchestrates PostgreSQL database initialization… | `load_env_file`, `get_db_config`, `check_dependencies`, … (+5) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/db_configration.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
