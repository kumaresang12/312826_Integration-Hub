# Module — `db_configration`

_Domain hint: `Integration Hub — database provisioning and tenant/agent registry infrastructure`_

## Responsibility

Provisions and initializes the Integration Hub PostgreSQL database. Defines the schema for tenant configuration (`ih_tenant_configs`) and agent registry (`agent_registry`) tables, and provides a standalone setup script that loads environment configuration, verifies dependencies, creates the database if absent, applies the schema, and optionally seeds sample data from JSON files. This module is isolated in the dependency graph and functions as a one-shot bootstrap/administrative utility rather than a runtime dependency of other modules.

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

See also: [Modules index](index.md) — every module in this run.
