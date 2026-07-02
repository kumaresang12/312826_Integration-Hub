# Module — `db_configration`

_Domain hint: `Database provisioning and schema management for a multi-tenant Integration Hub`_

## Responsibility

Provides the database schema definition and setup tooling for the Integration Hub's PostgreSQL backend. Contains the SQL schema for tenant configurations and agent registry tables, plus a standalone CLI utility (`setup_database.py`) that loads environment configuration, verifies dependencies, creates the database if missing, applies the schema, and optionally loads sample data. This module is isolated from the rest of the codebase and is intended to be invoked as a one-time provisioning/bootstrap step rather than imported by application code.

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
| `db_configration/schema.sql` | Defines the Integration Hub database schema with tables for managing tenant configurations and ag… | `ih_tenant_configs`, `agent_registry` |
| `db_configration/setup_database.py` | This file is responsible for setting up and configuring a PostgreSQL database for the application… | `load_env_file`, `get_db_config`, `check_dependencies`, … (+5) |

---

See also: [Modules index](index.md) — every module in this run.
