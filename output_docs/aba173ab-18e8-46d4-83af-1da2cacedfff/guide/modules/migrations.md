# Module — `migrations`

_Domain hint: `Database schema migration / DevOps tooling`_

## Responsibility

Provides the Alembic database migration infrastructure for the project, including the environment configuration (`env.py`) that supports both offline SQL generation and online migration application, a Mako template for scaffolding new migration scripts, and documentation for migration workflows. It bootstraps Alembic against the application's database configuration to manage schema changes and seed data across environments. This module is isolated in the dependency graph and operates as a standalone tooling layer invoked via the Alembic CLI.

## Public surface

- `run_migrations_offline`
- `run_migrations_online`
- `script.py.mako`

## Collaborators

- `reinvention_ai_integration_hub.tenantconfig.database`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/README.md` | Documents the Alembic database migration system and provides instructions for creating, applying,… | `Migration files in migrations/versions/`, `Documentation on migration workflows` |
| `migrations/env.py` | This is an Alembic migration environment configuration file that sets up and runs database migrat… | `run_migrations_offline`, `run_migrations_online` |
| `migrations/script.py.mako` | This is a Mako template file used by Alembic to generate new database migration scripts. It provi… | — |

---

See also: [Modules index](index.md) — every module in this run.
