# Module — `db_configration` (LLD)

The `db_configration` module sits at the infrastructure layer, providing database provisioning and schema definition for the Integration Hub's PostgreSQL backend. It exposes a public surface of ten symbols—including `ih_tenant_configs` and `agent_registry` table definitions, plus orchestration functions like `load_env_file`, `get_db_config`, `create_database_if_not_exists`, and `run_schema`—all packaged into a standalone bootstrap script. With zero fan-in and zero fan-out, this module operates entirely outside the runtime dependency graph; no other module imports it, and it imports nothing from the application code. That isolation is intentional: `setup_database.py` is a DevOps utility invoked at deployment time to verify dependencies, test the connection, apply `schema.sql`, and seed sample data from JSON files.

Because the module has no dependent modules, changes here cannot break runtime imports or trigger cascading test failures. The risk surface is confined to database migrations and environment misconfiguration. The schema defines two core tables: `ih_tenant_configs` for multi-tenant configuration and `agent_registry` for agent metadata and capabilities. Reviewers should note that any breaking schema change will require coordination with runtime consumers of these tables, even though those consumers lie outside the module graph captured here.

For the file-level breakdown of `schema.sql` and `setup_database.py`, see the **Codebase Guide** entry for `db_configration`.

_Domain hint: `Database provisioning / infrastructure setup for a multi-tenant Integration Hub with an agent registry`_

## Responsibility

Provides database provisioning and schema definition for the Integration Hub's PostgreSQL backend. Defines the SQL schema (`ih_tenant_configs` for tenant configurations and `agent_registry` for agent metadata/capabilities) and supplies a setup script that loads environment variables, verifies dependencies, tests the connection, creates the database if absent, applies the schema, and seeds sample data from JSON files. This module is isolated in the dependency graph — it operates as a standalone bootstrap/DevOps utility rather than being imported by runtime code.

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
| `db_configration/schema.sql` | SQL schema file that defines the database structure for Integration Hub, establishing tables for… | `ih_tenant_configs`, `agent_registry` |
| `db_configration/setup_database.py` | This file is responsible for setting up and configuring a PostgreSQL database for the application… | `load_env_file`, `get_db_config`, `check_dependencies`, … (+5) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/db_configration.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
