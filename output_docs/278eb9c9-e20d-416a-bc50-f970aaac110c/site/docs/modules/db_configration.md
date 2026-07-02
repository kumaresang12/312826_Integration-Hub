# Module — `db_configration`

_Domain hint: `Database provisioning / infrastructure setup for a multi-tenant Integration Hub with an agent registry`_

## Responsibility

Provides database provisioning and schema definition for the Integration Hub's PostgreSQL backend. Defines the SQL schema (`ih_tenant_configs` for tenant configurations and `agent_registry` for agent metadata/capabilities) and supplies a setup script that loads environment variables, verifies dependencies, tests the connection, creates the database if absent, applies the schema, and seeds sample data from JSON files. This module is isolated in the dependency graph — it operates as a standalone bootstrap/DevOps utility rather than being imported by runtime code.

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
| `db_configration/schema.sql` | SQL schema file that defines the database structure for Integration Hub, establishing tables for… | `ih_tenant_configs`, `agent_registry` |
| `db_configration/setup_database.py` | This file is responsible for setting up and configuring a PostgreSQL database for the application… | `load_env_file`, `get_db_config`, `check_dependencies`, … (+5) |

---

See also: [Modules index](index.md) — every module in this run.
