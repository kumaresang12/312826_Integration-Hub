# Module — `db_configration` (LLD)

The `db_configration` directory provides the database schema definition and setup tooling for the Integration Hub's PostgreSQL backend, housing both the schema DDL and a standalone provisioning script. With zero fan-in and zero fan-out, this module functions as an isolated bootstrap utility—it exports ten public symbols (`load_env_file`, `get_db_config`, `create_database_if_not_exists`, `run_schema`, `load_sample_data`, and `main` among them) but is never imported by the application runtime. The schema itself defines two core tables, `ih_tenant_configs` and `agent_registry`, which anchor the multi-tenant data model.

Because no other module depends on `db_configration` and it depends on none in return, the design treats it as a one-time setup artifact rather than a library. The `setup_database.py` script orchestrates dependency checks, environment parsing, database creation, schema application, and optional sample data loading in a single CLI invocation. This isolation prevents provisioning concerns from leaking into application layers, though it also means any schema evolution must be coordinated manually—there is no migration framework present in the two files tracked here.

For the complete file inventory and per-file purpose statements within `db_configration`, consult the corresponding entry in the **Codebase Guide**.

_Domain hint: `Database provisioning and schema management for a multi-tenant Integration Hub`_

## Responsibility

Provides the database schema definition and setup tooling for the Integration Hub's PostgreSQL backend. Contains the SQL schema for tenant configurations and agent registry tables, plus a standalone CLI utility (`setup_database.py`) that loads environment configuration, verifies dependencies, creates the database if missing, applies the schema, and optionally loads sample data. This module is isolated from the rest of the codebase and is intended to be invoked as a one-time provisioning/bootstrap step rather than imported by application code.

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
| `db_configration/schema.sql` | Defines the Integration Hub database schema with tables for managing tenant configurations and ag… | `ih_tenant_configs`, `agent_registry` |
| `db_configration/setup_database.py` | This file is responsible for setting up and configuring a PostgreSQL database for the application… | `load_env_file`, `get_db_config`, `check_dependencies`, … (+5) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/db_configration.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
