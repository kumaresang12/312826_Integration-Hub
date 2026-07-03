# Module — `db_configration`

_Domain hint: `Multi-tenant agent registry / database infrastructure`_

## Responsibility

Provides database bootstrap and schema definition for a multi-tenant agent orchestration system. Contains the SQL schema defining `ih_tenant_configs` (tenant-specific configuration including caching and workflow settings) and `agent_registry` (agent information with A2A protocol support) tables along with performance indexes, plus a Python setup script that loads environment configuration, creates the PostgreSQL database if missing, applies the schema, and optionally seeds sample data. Operates as an isolated administrative/DevOps module with no runtime dependencies on other modules in the codebase; typically invoked as a standalone CLI utility during deployment or local development setup.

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
| `db_configration/schema.sql` | Defines the database schema for a multi-tenant system with two main tables: ih_tenant_configs for… | `ih_tenant_configs`, `agent_registry` |
| `db_configration/setup_database.py` | This file orchestrates PostgreSQL database setup for a multi-tenant application, including enviro… | `load_env_file`, `get_db_config`, `check_dependencies`, … (+5) |

---

See also: [Modules index](index.md) — every module in this run.
