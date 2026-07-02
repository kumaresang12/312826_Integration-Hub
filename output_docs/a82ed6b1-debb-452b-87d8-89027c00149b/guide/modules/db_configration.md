# Module — `db_configration`

_Domain hint: `Database provisioning / infrastructure setup for a multi-tenant Integration Hub`_

## Responsibility

Provides the database initialization layer for the Integration Hub, defining the PostgreSQL schema (tenant configurations and agent registry) and a standalone setup utility that bootstraps the database from a DATABASE_URL, applies schema.sql, and optionally seeds sample data from JSON. Operates as an isolated module with no in-repo dependencies, intended to be run as a one-time provisioning step.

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
| `db_configration/schema.sql` | Defines the Integration Hub database schema with two main tables: ih_tenant_configs for storing t… | `ih_tenant_configs`, `agent_registry` |
| `db_configration/setup_database.py` | This file provides a database setup utility for PostgreSQL. It loads environment variables, parse… | `load_env_file`, `get_db_config`, `check_dependencies`, … (+5) |

---

See also: [Modules index](index.md) — every module in this run.
