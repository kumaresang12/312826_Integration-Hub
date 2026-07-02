# Module — `db_configration` (LLD)

The `db_configration` module carries full responsibility for database initialization and schema provisioning in the Integration Hub, exposing ten setup-oriented symbols including `create_database_if_not_exists`, `run_schema`, and `load_sample_data`. With zero fan-in and zero fan-out, it operates as an isolated leaf module—no other module depends on it, and it imports nothing from the wider codebase. This design reflects its role as a one-time provisioning script: engineers run `setup_database.py` against a PostgreSQL instance to create the `ih_tenant_configs` and `agent_registry` tables from `schema.sql`, then exit. The public surface reads like a command-line utility API rather than a library interface, which is appropriate for infrastructure bootstrapping but means the schema definitions and connection logic live outside the runtime service layer.

Because the module has no collaborators, changes to tenant configuration semantics or agent metadata will require manually synchronizing `schema.sql` with whatever ORM or query layer the rest of the system uses—there is no shared type contract enforcing consistency. The standalone design keeps database setup decoupled from application startup, but engineers onboarding should understand that schema evolution must be coordinated by hand across this provisioning module and the service modules that query these tables at runtime.

For the two files inside this module and their individual purposes, see the **Codebase Guide** entry for `db_configration`.

_Domain hint: `Database provisioning / infrastructure setup for a multi-tenant Integration Hub`_

## Responsibility

Provides the database initialization layer for the Integration Hub, defining the PostgreSQL schema (tenant configurations and agent registry) and a standalone setup utility that bootstraps the database from a DATABASE_URL, applies schema.sql, and optionally seeds sample data from JSON. Operates as an isolated module with no in-repo dependencies, intended to be run as a one-time provisioning step.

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
| `db_configration/schema.sql` | Defines the Integration Hub database schema with two main tables: ih_tenant_configs for storing t… | `ih_tenant_configs`, `agent_registry` |
| `db_configration/setup_database.py` | This file provides a database setup utility for PostgreSQL. It loads environment variables, parse… | `load_env_file`, `get_db_config`, `check_dependencies`, … (+5) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/db_configration.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
