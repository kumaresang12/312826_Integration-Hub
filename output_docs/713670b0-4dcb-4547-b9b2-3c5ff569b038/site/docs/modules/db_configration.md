# Module — `db_configration`

_Domain hint: `Multi-tenant database provisioning / infrastructure setup for an agent registry system`_

## Responsibility

Provides database initialization and schema definition for a multi-tenant agent system. Contains the SQL schema defining `ih_tenant_configs` and `agent_registry` tables with their indexes, and a Python setup utility that bootstraps a PostgreSQL database — creating it if missing, executing schema DDL, and loading sample configuration data from JSON. This module is isolated (no fan-in/fan-out in the graph), functioning as a standalone provisioning/setup step run outside the main application flow.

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

See also: [Modules index](index.md) — every module in this run.
